from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from functools import cache

from packages.datadesk.tests.core.editions import parsed_document
from packages.datadesk.tests.core.test_release_plan import inputs, parquet_rows, planned
from tests.test_catalog_data import fonts_of_september_2026
from tests.test_fy2007_pages import O2, O3, P1, TABLES
from tests.test_positions_checks import checked_81, table_in
from tests.test_positions_release import apart_from_june_2026
from tests.test_positions_release_plan import manifest_of
from tests.test_qcmr_names import CASH, document_of, notes, panel, repo
from tests.test_registry_data import REPO, versions

from checkedtables.cells import Amount, Reading
from checkedtables.checks.engine import Outcome
from checkedtables.table import Severity
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.checks.series import compare_editions
from datadesk.core.context import Parsed, ParsedDocument
from datadesk.core.records import records_for
from datadesk.core.release.plan import ReleasePlanned, plan_release

EDITION, JUNE = "qcmr:2026-09-30:none", "qcmr:2026-06-30:none"
REVENUE, EXPENSE, LIFECYCLE, BALANCES = CASH
RESULTS = {
    "qcmr_cash": {(Severity.BLOCK, Outcome.PASS): 168, (Severity.WARN, Outcome.PASS): 12},
    O2: {(Severity.BLOCK, Outcome.PASS): 282},
    O3: {(Severity.BLOCK, Outcome.PASS): 582, (Severity.WARN, Outcome.PASS): 99},
    P1: {(Severity.BLOCK, Outcome.PASS): 291},
}
DATASETS = tuple(RESULTS)
P1_LISTED = "Table P-1, 64 cells that this release withholds"
O3_LISTED = "Table O-3, 11 cells that each report publishes as it prints them"
ROWS = {O2: 88, O3: 244, P1: 63, REVENUE: 14, EXPENSE: 14, LIFECYCLE: 4, BALANCES: 14}


@cache
def documents() -> dict[str, ParsedDocument]:
    return {
        table: parsed_document(EDITION) if table == P1 else document_of(table, EDITION)
        for table in TABLES
    }


@cache
def checked() -> dict[str, CheckedEdition]:
    every = check_all(list(documents().values()), repo())
    return {each.dataset: each for each in every if each.version.edition.id() == EDITION}


def test_the_four_gates_of_september_2026_pass() -> None:
    assert checked().keys() == RESULTS.keys()
    for dataset, edition in checked().items():
        gate = edition.gate
        assert gate.passed, dataset
        assert (gate.findings, gate.blocking, gate.covered) == ((), (), ()), dataset
        results = Counter((each.severity, each.outcome) for each in edition.report.results)
        assert results == RESULTS[dataset], dataset
    assert {name: sum(results.values()) for name, results in RESULTS.items()} == {
        "qcmr_cash": 180,
        O2: 282,
        O3: 681,
        P1: 291,
    }


def test_the_tables_of_september_2026_have_their_rows_and_one_warning() -> None:
    findings, tables = [], {}
    for name, document in documents().items():
        assert isinstance(document.result, Parsed), name
        findings += [(name, f.severity, f.code, f.page) for f in document.result.findings]
        (tables[name],) = document.result.tables
    assert findings == [(P1, Severity.WARN, "commentary_page", 34)]
    assert {name: len(table.rows) for name, table in tables.items()} == ROWS
    version = versions()[EDITION]
    records = records_for(repo().records, version.sha256, version.edition.period)
    assert (records.readings, records.notes, records.word_sources) == ((), (), ())
    readings = {
        cell.reading
        for table in tables.values()
        for row in table.rows
        for cell in row.cells
        if isinstance(cell, Amount)
    }
    assert readings == {Reading.DIRECT}


@cache
def release() -> ReleasePlanned:
    datasets = repo().catalog.datasets
    return planned(
        plan_release(inputs(checked().values(), datasets=datasets, notes=notes(), panel=panel()))
    )


def test_notes_say_how_september_2026_was_read() -> None:
    told = {
        dataset.id: [note for note in dataset.notes if "September 30, 2026" in note]
        for dataset in manifest_of(release()).datasets
    }
    assert told == {
        "qcmr_cash": [fonts_of_september_2026("these tables")],
        **{table: [fonts_of_september_2026("this table")] for table in (O2, O3, P1)},
    }
    others = [each for each in repo().catalog.datasets if each.id not in DATASETS]
    assert [each.id for each in others] == [
        "bib_obligation_history",
        "bib_fund_statements",
        "collections_city",
        "collections_school",
        "birt_sector",
        "sales_sector",
        "wage_residency",
        "rtt",
        "wage_industry",
        "supplemental_operating",
    ]
    assert not any("September 30, 2026" in note for each in others for note in each.notes)


@cache
def counts(edition: str) -> dict[tuple[str, str], Decimal]:
    table = table_in(parsed_document(edition))
    return {
        (str(row.key), column.name): cell.printed
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if isinstance(cell, Amount)
    }


def withheld() -> set[tuple[str, str]]:
    spec = repo().catalog.dataset(P1)
    return {(str(row), column) for row, column in spec.withheld_in(versions()[EDITION].edition)}


def test_the_withheld_cells_of_p1_are_the_64_that_differ_from_june() -> None:
    apart = {(row, column) for _, row, column in apart_from_june_2026()}
    assert len(apart) == 64
    assert {column for _, column in apart} == {"prior_other", "prior_total"}
    assert withheld() == apart


def test_the_reason_of_the_withheld_cells_is_true_of_each_row() -> None:
    ours, june = counts(EDITION), counts(JUNE)
    rows = {row for row, _ in withheld()}
    short = {
        row: (ours[row, "prior_other"], june[row, "prior_other"])
        for row in rows
        if ours[row, "prior_other"] != june[row, "prior_other"]
    }
    assert short == {
        "dept=phl_dept_human_services": (1_049, 1_059),
        "line=total_all_funds": (6_446, 6_456),
    }
    assert (len(rows), len(rows - short.keys())) == (32, 30)
    for row in rows:
        assert ours[row, "prior_general"] == june[row, "actual_general"], row
        assert ours[row, "prior_total"] == ours[row, "prior_general"] + ours[row, "prior_other"], (
            row
        )
    streets = "dept=phl_dept_streets"
    assert (ours[streets, "prior_other"], june[streets, "actual_other"]) == (674, 740)
    (record,) = [
        each for each in manifest_of(release()).withheld.cells if each.editions == (EDITION,)
    ]
    assert record.dataset == P1
    said = [
        len(rows),
        len(rows) - len(short),
        *(n for pair in short.values() for n in pair),
        674,
        740,
    ]
    assert [number for number in said if f"{number:,}" not in record.reason] == []


def test_the_release_holds_no_row_of_a_withheld_cell_of_september_2026() -> None:
    rows = {(row.row_key, row.column) for row in parquet_rows(release(), P1)}
    printed = counts(EDITION).keys()
    assert (len(printed), len(withheld())) == (630, 64)
    assert rows == printed - withheld()
    assert len(rows) == 566
    listed = {
        (row, column)
        for each in manifest_of(release()).withheld.cells
        if each.dataset == P1 and EDITION in each.editions
        for row in each.rows
        for column in each.columns
    }
    assert listed == withheld()


def listed(name: str, heading: str, folder: str = "fy2027-q1") -> list[tuple[str, ...]]:
    text = (REPO / "docs/evidence" / folder / name).read_text(encoding="utf-8")
    _, found, after = text.partition(f"\n## {heading}\n")
    assert found, heading
    section, _, _ = after.partition("\n## ")
    return [
        tuple(cell.strip("`").replace("\\|", "|") for cell in line.strip("| ").split(" | "))
        for line in section.splitlines()
        if line.startswith("| `")
    ]


def number(text: str) -> Decimal:
    return Decimal(text.replace(",", ""))


@dataclass(frozen=True, slots=True)
class Difference:
    row: str
    column: str
    ours: Decimal | None
    earlier: str
    theirs: Decimal | None
    residual: Decimal | None


def compared_with_earlier(
    checked: Iterable[CheckedEdition],
) -> dict[str, tuple[int, set[Difference]]]:
    found = {}
    for report in compare_editions(tuple(checked), notes()):
        results = [each for each in report.comparisons if each.later.edition.id() == EDITION]
        assert {each.result.severity for each in results} <= {Severity.WARN}, report.dataset
        apart = [each for each in results if each.result.outcome is not Outcome.PASS]
        assert {each.result.outcome for each in apart} <= {Outcome.FAIL}, report.dataset
        found[report.dataset] = (
            len(results),
            {
                Difference(
                    str(each.result.total.row),
                    each.result.total.column,
                    each.result.total.value,
                    each.earlier.edition.id(),
                    part.value,
                    each.result.residual,
                )
                for each in apart
                for part in each.result.parts
            },
        )
    return found


def listed_differences(heading: str) -> set[Difference]:
    lines = listed("differences.md", heading)
    found = {
        Difference(row, column, number(ours), earlier, number(theirs), number(residual))
        for row, column, ours, earlier, theirs, residual, *_ in lines
    }
    assert len(found) == len(lines)
    return found


def test_the_64_listed_differences_of_p1_are_its_series_results_that_fail() -> None:
    compared = compared_with_earlier(checked_81().values())
    assert compared.keys() == {P1}
    count, apart = compared[P1]
    assert (count, len(apart)) == (189, 64)
    assert listed_differences(P1_LISTED) == apart
    june = counts(JUNE)
    a_year_early = {
        (row, column): number(told) for row, column, *_, told in listed("differences.md", P1_LISTED)
    }
    assert a_year_early == {(each.row, each.column): june[each.row, each.column] for each in apart}
