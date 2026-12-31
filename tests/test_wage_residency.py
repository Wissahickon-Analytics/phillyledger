from collections import Counter
from csv import DictReader
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache

import pytest
from packages.datadesk.tests.core.editions import repo
from packages.datadesk.tests.core.residency import (
    DETAIL,
    SUMMARY,
    checked,
    document,
    edition,
    parsed,
    places,
    version,
    with_text,
)
from tests.test_registry_data import REPO

from checkedtables.cells import Amount, Blank
from checkedtables.checks.engine import Outcome
from checkedtables.table import RowKey, RowKind, Severity, Table
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import Failed, Parsed
from datadesk.core.release.plan import edition_rows
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.rowschemas import schema_for
from datadesk.core.vocab import How

SHARES = ("nonresident_share", "resident_share", "combined")
DOLLARS = (
    "accounts",
    "nonresident",
    "nonresident_share",
    "resident",
    "resident_share",
    "combined",
)
CHANGES = (
    "nonresident_change",
    "nonresident_share_change",
    "resident_change",
    "resident_share_change",
)


def before(names: tuple[str, ...], years: int) -> tuple[str, ...]:
    return tuple(f"{name}_prior{years}" for name in names)


COLUMNS = {
    (2020, 1): (*SHARES, *before(SHARES, 1), *CHANGES),
    (2020, 2): (*DOLLARS, *before(DOLLARS, 1), *CHANGES),
    (2021, 1): (*SHARES, *before(SHARES, 1), *before(SHARES, 2), *CHANGES, *before(CHANGES, 1)),
    (2022, 2): (*DOLLARS, *before(DOLLARS, 1), *before(DOLLARS, 2)),
}
FILES = {2020: (1, 2), 2021: (1,), 2022: (2,), 2023: (1,)}
TOTAL = RowKey.of(line="total")
FAILING = {
    2020: {
        (SUMMARY, "lines_add_up", "combined"): 112_762,
        (SUMMARY, "lines_add_up", "combined_prior1"): -448,
        (DETAIL, "lines_add_up", "combined"): 112_762,
        (DETAIL, "lines_add_up", "combined_prior1"): -448,
        (DETAIL, "accounts_add_up", "accounts"): -11_545,
        (DETAIL, "accounts_add_up", "accounts_prior1"): -11_451,
    },
    2021: {
        (SUMMARY, "lines_add_up", "combined_prior1"): 112_762,
        (SUMMARY, "lines_add_up", "combined_prior2"): -448,
    },
    2022: {(DETAIL, "lines_add_up", "combined_prior2"): 112_762},
    2023: {},
}


@cache
def report(year: int) -> CheckedEdition:
    return checked(document(year, *FILES[year]))


def tables(year: int) -> dict[str, Table]:
    return {table.id.name: table for each in report(year).parsed for table in each.tables}


@cache
def released(year: int) -> dict[tuple[str, str, str], ReleaseRow]:
    rows = edition_rows(report(year), repo().catalog.dataset("wage_residency"), ())
    return {(row.table, row.row_key, row.column): row for row in rows}


@pytest.mark.parametrize(("year", "page"), COLUMNS)
def test_each_fixture_page_cuts_the_cells_of_its_labeled_file(year: int, page: int) -> None:
    path = REPO / "docs/evidence/labeled/wage_residency.tsv"
    with path.open(encoding="utf-8", newline="") as file:
        captions, years, *lines = (
            line
            for line in DictReader(file, delimiter="\t")
            if (line["edition"], line["page"]) == (edition(year), str(page))
        )
    built = tables(year)[SUMMARY if page == 1 else DETAIL]
    assert built.pages == (page,)
    assert tuple(column.name for column in built.columns if column.printed) == COLUMNS[year, page]
    for place, column in enumerate(built.columns, 1):
        group = years[str(place)]
        assert column.caption.startswith(f"{group} "), column
        assert captions[str(place)].endswith(column.caption.removeprefix(f"{group} ")), column
        first = released(year)[built.id.name, str(built.rows[0].key), column.name]
        assert first.value_year == int(group[:4]), column
    assert [line["row_label"] for line in lines] == [row.label.printed for row in built.rows]
    for line, row in zip(lines, built.rows, strict=True):
        for place, cell in enumerate(row.cells, 1):
            text = "" if isinstance(cell, Blank) else cell.text
            assert text.removeprefix("$").strip() == line[str(place)], (row.key, place)


@pytest.mark.parametrize("year", FILES)
def test_each_sum_passes_but_those_of_the_wrong_totals(year: int) -> None:
    results = [
        result
        for result in report(year).report.results
        if result.severity is Severity.BLOCK and result.outcome is not Outcome.PASS
    ]
    failed = [result for result in results if result.outcome is Outcome.FAIL]
    assert {result.key.row for result in failed} <= {TOTAL}
    assert {
        (result.key.table.name, result.key.check_id, result.key.column): result.residual
        for result in failed
    } == FAILING[year]
    blank = [(result.outcome, result.key.column) for result in results if result not in failed]
    assert blank == ([(Outcome.MISSING_TOTAL, "accounts")] if year == 2022 else [])
    findings = [(found.code, found.subject) for found in report(year).gate.findings]
    summary = ("no_table", f"{version(2022).sha256[:8]}:{SUMMARY}")
    assert findings == ([summary] if year == 2022 else [])


def test_the_shares_of_two_lines_of_2020_are_not_those_of_their_dollars() -> None:
    warned = {
        (str(result.key.row), result.key.column, result.outcome)
        for year in (2020, 2022)
        for result in report(year).report.results
        if result.severity is Severity.WARN and result.outcome is not Outcome.PASS
    }
    assert warned == {
        (f"industry={line}", f"{part}_share{at}", Outcome.FAIL)
        for line in ("health_and_social_services", "professional_services")
        for part in ("nonresident", "resident")
        for at in ("", "_prior2")
    }


def test_the_total_row_of_the_2022_detail_binds_its_17_values() -> None:
    table = tables(2022)[DETAIL]
    total = table.rows[-1]
    assert (total.key, total.kind) == (TOTAL, RowKind.TOTAL)
    blank, *others = total.cells
    assert isinstance(blank, Blank)
    printed = [cell.printed for cell in others if isinstance(cell, Amount)]
    assert (len(printed), printed[:5]) == (
        17,
        [
            Decimal(753_961_607),
            Decimal("33.4"),
            Decimal(1_503_932_208),
            Decimal("66.6"),
            Decimal(2_257_893_816),
        ],
    )


def test_both_tables_hold_one_list_of_lines() -> None:
    summary, detail = (
        schema_for(source, version(2020), repo().registry)
        for source in repo().rows
        if source.table in (SUMMARY, DETAIL)
    )
    assert (len(summary.rows), summary.root) == (53, TOTAL)
    assert summary.rows == detail.rows


@pytest.mark.parametrize(
    ("year", "printed", "changed", "failures"),
    [
        (
            2021,
            "69,896,560",
            "69,896,960",
            {("lines_add_up", "line=total", "combined")},
        ),
        (
            2021,
            "-9.9%",
            "-9.7%",
            {
                (
                    "nonresident_share_change",
                    "industry=manufacturing",
                    "nonresident_share_change",
                )
            },
        ),
        (
            2020,
            "33,083,179",
            "33,083,579",
            {
                ("lines_add_up", "line=total", "nonresident"),
                ("nonresident_change", "industry=construction", "nonresident_change"),
            },
        ),
        (
            2022,
            "3,340",
            "3,341",
            {("accounts_add_up", "industry=manufacturing", "accounts")},
        ),
    ],
)
def test_a_changed_cell_fails_each_sum_it_stands_in(
    year: int, printed: str, changed: str, failures: set[tuple[str, str, str]]
) -> None:
    doc = document(year, *FILES[year])
    (at,) = places(doc, printed)
    before, after = (
        {
            result.key
            for result in each.report.results
            if result.severity is Severity.BLOCK and result.outcome is Outcome.FAIL
        }
        for each in (report(year), checked(with_text(doc, {at: changed})))
    )
    assert {(key.check_id, str(key.row), key.column) for key in after - before} == failures


def test_a_page_whose_columns_are_of_other_years_blocks() -> None:
    doc = document(2022, 2)
    *_, at = places(doc, "2022")
    _, detail = parsed(with_text(doc, {at: "2023"}))
    assert isinstance(detail.result, Parsed)
    assert [(found.severity, found.code, found.page) for found in detail.result.findings] == [
        (Severity.BLOCK, "heading_mismatch", 2)
    ]


def test_a_page_under_a_title_that_no_report_prints_is_held_to_the_columns_of_the_detail() -> None:
    doc = document(2023, 1)
    (page,) = with_text(doc, {places(doc, "Summary")[0]: "Chart"}).pages
    words = tuple(replace(word, ref=replace(word.ref, page=2)) for word in page.words)
    second = replace(page, number=2, words=words)
    _, detail = parsed(replace(doc, pages=(*doc.pages, second)))
    assert isinstance(detail.result, Failed)
    assert [(found.severity, found.page) for found in detail.result.findings] == [
        (Severity.BLOCK, None)
    ]


def test_a_change_of_the_summary_is_a_part_of_the_change_in_the_combined_total() -> None:
    rows = released(2021)
    line = "industry=construction"
    combined = rows[SUMMARY, line, "combined_prior2"]
    assert (combined.value, combined.kind, combined.dims) == (72_880_062, "actual", "residency=all")
    assert (combined.period_start, combined.period_end) == (date(2019, 1, 1), date(2019, 12, 31))
    change = rows[SUMMARY, line, "nonresident_change_prior1"]
    assert (change.how, change.derived_from) == (How.DIFFERENCE, "combined_prior1,combined_prior2")
    assert (change.value, change.value_year) == (1_758_136, 2020)
    assert (change.dims, change.unit) == ("residency=nonresident", "USD")
    share = rows[SUMMARY, line, "resident_share"]
    assert (share.how, share.derived_from, share.dims) == (
        How.SHARE,
        "combined",
        "residency=resident",
    )
    moved = rows[SUMMARY, line, "resident_share_change"]
    assert (moved.how, moved.derived_from, moved.value_year, moved.unit) == (
        How.DIFFERENCE,
        "resident_share,resident_share_prior1",
        2021,
        "percent",
    )


def test_a_change_of_the_first_detail_is_of_its_own_dollars() -> None:
    rows = released(2020)
    line = "industry=construction"
    accounts, dollars = rows[DETAIL, line, "accounts"], rows[DETAIL, line, "nonresident"]
    assert (accounts.quantity, accounts.unit, accounts.dims) == ("accounts", "accounts", "")
    assert (dollars.value, dollars.dims) == (33_083_179, "residency=nonresident")
    change = rows[DETAIL, line, "nonresident_change"]
    assert (change.value, change.derived_from) == (-4_743_295, "nonresident,nonresident_prior1")
    share = rows[DETAIL, line, "nonresident_share"]
    assert (share.how, share.derived_from) == (How.RATIO, "nonresident,combined")
    assert Counter(row.table for row in rows.values()) == {SUMMARY: 530, DETAIL: 848}
