from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache

import pytest
from packages.datadesk.tests.core.editions import parsed_document, repo
from packages.datadesk.tests.fixtures.p1 import RUNS_TO_FY2026
from tests.test_obligations_checks import checked_51 as obligations_51
from tests.test_qcmr_cash import checked_51 as cash_51
from tests.test_qcmr_personal_services import checked_fixtures as personal_services_10

from checkedtables.checks.dsl import CellsEqual, FileCellSel
from checkedtables.checks.engine import Outcome
from checkedtables.table import RowKey, Severity, TableId
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.checks.series import (
    RELATION,
    Comparison,
    SeriesReport,
    compare_editions,
    cross_edition_checks,
)
from datadesk.core.records import EditionNote
from datadesk.core.vocab import Kind, Version
from datadesk.shell.report import render_series

YEAR_END = "qcmr:2022-06-30:none"
FY2023 = (
    "qcmr:2022-09-30:none",
    "qcmr:2022-12-31:none",
    "qcmr:2023-03-31:none",
    "qcmr:2023-06-30:none",
)
MDO = RowKey.of(dept="phl_dept_managing_directors_office")
TAF = RowKey.of(line="total_all_funds")
# Decision 24 and the plan note of November 28, 2026: the FY2022 year-end actual of two rows,
# as the four FY2023 editions print it in their prior-year block and as the June 2022 edition
# printed it, by (row, fund, later value, earlier value).
PRINTED = (
    (MDO, "general", 324, 311),
    (MDO, "total", 439, 426),
    (TAF, "general", 21_055, 21_042),
    (TAF, "total", 26_432, 26_419),
)
SIXTEEN = {
    (
        later,
        YEAR_END,
        "qcmr_positions",
        str(row),
        f"prior_{fund}",
        Decimal(new),
        f"actual_{fund}",
        Decimal(old),
    )
    for later in FY2023
    for row, fund, new, old in PRINTED
}
# What the relation compares on the 20 editions, by the earlier and the later column's block.
P1_BLOCKS = {
    ("actual", "prior"): (2_706, 16),
    ("prior", "prior"): (609, 0),
    ("adopted", "adopted"): (2_634, 0),
}
# The comparisons of S8-E's report, by table: cells compared and cells that differ.
WARN_COUNTS = {
    "qcmr_obligations": {"qcmr_obligations": (6_548, 228)},
    "qcmr_personal_services": {"qcmr_personal_services": (2_958, 24)},
    "qcmr_cash": {
        "qcmr_cash_balances": (2_889, 256),
        "qcmr_cash_expense": (3_150, 25),
        "qcmr_cash_lifecycle": (937, 148),
        "qcmr_cash_revenue": (3_111, 79),
    },
}


def notes() -> tuple[EditionNote, ...]:
    return tuple(note for file in repo().records.files for note in file.notes)


@cache
def every_indexed_edition() -> tuple[CheckedEdition, ...]:
    return check_all([parsed_document(run.edition) for run in RUNS_TO_FY2026], repo())


@cache
def p1_20() -> tuple[CheckedEdition, ...]:
    return tuple(each for each in every_indexed_edition() if each.parsed)


@cache
def series() -> tuple[SeriesReport, ...]:
    return compare_editions(every_indexed_edition(), notes())


@cache
def p1_series() -> SeriesReport:
    (report,) = (each for each in series() if each.dataset == "qcmr_positions")
    return report


def difference(comparison: Comparison) -> tuple[str, str, str, str, str, Decimal, str, Decimal]:
    result = comparison.result
    (part,) = result.parts
    assert result.total.value is not None and part.value is not None
    return (
        comparison.later.edition.id(),
        comparison.earlier.edition.id(),
        result.key.table.name,
        str(result.key.row),
        result.total.column,
        result.total.value,
        part.column,
        part.value,
    )


def block(column: str) -> str:
    return column.split("_")[0]


def test_the_cross_edition_check_reports_the_16_known_differences_of_table_p1() -> None:
    datasets = {each.dataset for each in every_indexed_edition()}
    assert datasets > {"qcmr_positions"}
    assert [each.dataset for each in series()] == sorted(datasets)
    report = p1_series()
    assert {each.version.edition.id() for each in p1_20()} == {
        run.edition for run in RUNS_TO_FY2026
    }
    differences = [c for c in report.comparisons if c.result.outcome is Outcome.FAIL]
    assert {difference(c) for c in differences} == SIXTEEN
    assert len(differences) == 16
    for each in differences:
        assert (each.subject.kind, each.subject.version) == (Kind.ACTUAL, Version.NONE)
        assert (each.subject.start, each.subject.end) == (None, date(2022, 6, 30))
        assert each.result.residual == 13
    blocks: Counter[tuple[str, str]] = Counter()
    failed: Counter[tuple[str, str]] = Counter()
    for each in report.comparisons:
        pair = (block(each.result.parts[0].column), block(each.result.total.column))
        blocks[pair] += 1
        failed[pair] += each.result.outcome is Outcome.FAIL
    assert {pair: (blocks[pair], failed[pair]) for pair in blocks} == P1_BLOCKS
    assert len(report.comparisons) == 5_949
    assert {c.result.outcome for c in report.comparisons} == {Outcome.PASS, Outcome.FAIL}
    assert {c.result.severity for c in report.comparisons} == {Severity.WARN}
    assert {c.result.key.check_id for c in report.comparisons} == {RELATION}
    assert not any(
        "over_under" in (c.result.total.column, c.result.parts[0].column)
        for c in report.comparisons
    )
    for each in p1_20():
        assert each.gate.passed, each.version.edition.id()
        assert RELATION not in {result.key.check_id for result in each.report.results}


def test_the_44_rows_with_no_row_of_their_key_in_the_june_before_are_not_compared_with_it() -> None:
    by_end = {each.version.edition.period.end: each for each in p1_20()}
    compared = {
        (c.later.edition.id(), c.result.key.row)
        for c in p1_series().comparisons
        if block(c.result.parts[0].column) == "actual"
    }
    lacking = []
    for end, each in sorted(by_end.items()):
        june = by_end.get(date(end.year - (end.month <= 6), 6, 30))
        if june is None or june is each:
            continue
        keys = {row.key for document in june.parsed for t in document.tables for row in t.rows}
        lacking += [
            (each.version.edition.id(), row.key)
            for document in each.parsed
            for t in document.tables
            for row in t.rows
            if row.key not in keys
        ]
    assert len(lacking) == 44
    assert compared.isdisjoint(lacking)


def test_tables_of_one_series_are_compared_though_each_edition_names_its_own(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tables = [
        (d.version, replace(t, id=TableId(t.id.name, (("year", d.version.edition.id()),))))
        for each in p1_20()
        for d in each.parsed
        for t in d.tables
    ]
    assert cross_edition_checks("qcmr_positions", tables, notes()).checks == ()
    monkeypatch.setattr("datadesk.core.checks.series.series_of", lambda table: TableId(table.name))
    checks = cross_edition_checks("qcmr_positions", tables, notes()).checks
    assert len(checks) == 5_949
    named = {version.sha256: table.id for version, table in tables}
    for check in checks:
        assert isinstance(check, CellsEqual)
        for cell in (*check.left, *check.right):
            assert isinstance(cell, FileCellSel)
            assert cell.table == named[cell.doc_sha256]


def test_the_cross_edition_checks_are_cells_equal_of_two_files_at_warn() -> None:
    tables = [(d.version, t) for each in p1_20() for d in each.parsed for t in d.tables]
    checks = cross_edition_checks("qcmr_positions", tables, notes())
    assert len(checks.checks) == 5_949
    for check in checks.checks:
        assert isinstance(check, CellsEqual)
        assert check.severity is Severity.WARN
        ((later,), (earlier,)) = (check.left, check.right)
        assert isinstance(later, FileCellSel) and isinstance(earlier, FileCellSel)
        assert later.doc_sha256 != earlier.doc_sha256
    with pytest.raises(ValueError, match="not qcmr_cash"):
        cross_edition_checks("qcmr_cash", tables, notes())


@pytest.mark.parametrize(
    "checked",
    [obligations_51, personal_services_10, cash_51],
    ids=["o2_51", "o3_10", "cash_51"],
)
def test_the_cross_edition_results_of_o2_o3_and_cash_are_warn_and_stop_no_gate(
    checked: Callable[[], dict[str, CheckedEdition]],
) -> None:
    editions = tuple(checked().values())
    (report,) = compare_editions(editions, notes())
    counts: dict[str, list[int]] = {}
    for each in report.comparisons:
        assert each.result.severity is Severity.WARN
        assert each.result.outcome in (Outcome.PASS, Outcome.FAIL)
        assert each.subject.kind is Kind.ACTUAL or each.subject.version in (
            Version.ADOPTED,
            Version.PROPOSED,
        )
        assert each.earlier.edition.period.end < each.later.edition.period.end
        tally = counts.setdefault(each.result.key.table.name, [0, 0])
        tally[0] += 1
        tally[1] += each.result.outcome is Outcome.FAIL
    assert {name: tuple(tally) for name, tally in counts.items()} == WARN_COUNTS[report.dataset]
    for each in editions:
        assert each.gate.passed, each.version.edition.id()
        assert RELATION not in {result.key.check_id for result in each.report.results}


def test_datadesk_check_prints_the_counts_and_each_difference_at_warn() -> None:
    text = render_series([p1_series()])
    lines = text.splitlines()
    assert lines[0] == (
        "qcmr_positions qcmr_positions WARN same_subject_agrees: 5949 cells compared, 16 differ"
    )
    assert len(lines) == 17
    assert all(line.startswith("  WARN qcmr:") for line in lines[1:])
    assert (
        "  WARN qcmr:2022-09-30:none dept=phl_dept_managing_directors_office prior_general 324"
        " against qcmr:2022-06-30:none actual_general 311 (actual through 2022-06-30)"
    ) in lines
