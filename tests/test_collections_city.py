from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache

import pytest
from packages.datadesk.tests.core.editions import checked_of, repo
from tests.test_collections_common import cleaned, fixture_pages
from tests.test_p1_pages import fixture_page
from tests.test_positions_release import rows_of

from checkedtables.cells import Amount, Blank, Cell, Dash
from checkedtables.checks.dsl import CellsEqual, CheckSet, ChildrenSum, ColumnSum, FileCellSel
from checkedtables.checks.engine import FailureKey, Outcome
from checkedtables.lines import group_lines
from checkedtables.table import Finding, RowKind, Severity, Table
from checkedtables.words import Document, Word
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.checks.series import compare_editions, cross_edition_checks
from datadesk.core.context import Failed, Parsed, ParsedDocument, RepoSnapshot
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, sort_versions
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.periods import month_ending
from datadesk.core.tables.collections_city import TABLE, checks_for
from datadesk.core.tables.collections_common import opens_known_row

PAGES = {end: pages for (series, end), pages in fixture_pages().items() if series == TABLE}
FEBRUARY_2016, JULY_2024 = date(2016, 2, 29), date(2024, 7, 31)
AUGUST_2026 = date(2026, 8, 31)
WHOLE = {FEBRUARY_2016: 80, JULY_2024: 92, AUGUST_2026: 94}
AUGUST_RULE = "collections_city_2026_08_31_months"
DASHED = ("month", "month_prior", "fytd", "fytd_prior", "increase")
BUDGET_AT_TOTAL_ALONE = {
    "line=total|tax=business_income_receipts",
    "block=other_taxes|line=total|tax=beverage",
    "block=local_non_tax|line=total",
}
HEADING_NOT_HELD = date(2020, 1, 31)
DEDICATED = "block=dedicated_funds|"
TAXES = "tax=wage_earnings_net_profits"


def version(end: date) -> DocumentVersion:
    sha = fixture_page(f"{TABLE}_{end:%Y_%m_%d}_p{PAGES[end][0]}").doc_sha256
    edition = EditionKey(TABLE, month_ending(end))
    return DocumentVersion(sha, edition, "1", (f"https://city.test/{end}.pdf",), "", None, None)


@cache
def snapshot() -> RepoSnapshot:
    others = [each for each in repo().index.versions if each.edition.series != TABLE]
    index = ArchiveIndex(sort_versions((*others, *map(version, PAGES))))
    return replace(repo(), index=index)


def parsed_with(end: date, repo: RepoSnapshot) -> ParsedDocument:
    pages = tuple(fixture_page(f"{TABLE}_{end:%Y_%m_%d}_p{number}") for number in PAGES[end])
    doc = Document(version(end).sha256, pages)
    job = ParseJob(doc.sha256, TABLE, ())
    return run_parse_job(job, doc, parse_context(job, repo))


@cache
def parsed(end: date) -> ParsedDocument:
    return parsed_with(end, snapshot())


@cache
def checked(end: date) -> CheckedEdition:
    (edition,) = checked_of([parsed(end)], snapshot())
    return edition


def table(end: date) -> Table:
    (only,) = parsed(end).tables
    return only


def cell(end: date, row: str, column: str) -> Cell:
    of = table(end)
    at = [each.name for each in of.columns].index(column)
    (only,) = [each for each in of.rows if str(each.key) == row]
    return only.cells[at]


def amount(end: date, row: str, column: str) -> Decimal:
    value = cell(end, row, column)
    assert isinstance(value, Amount), value
    return value.printed


def blocking(findings: Sequence[Finding]) -> list[Finding]:
    return [finding for finding in findings if finding.severity is Severity.BLOCK]


@pytest.mark.parametrize("end", [each for each in PAGES if each != HEADING_NOT_HELD], ids=str)
def test_each_city_fixture_parses(end: date) -> None:
    result = parsed(end).result
    assert isinstance(result, Parsed | Failed), result
    stops = blocking(result.findings)
    if end in WHOLE:
        assert stops == []
        assert len(table(end).rows) == WHOLE[end]
    else:
        assert {finding.code for finding in stops} <= {"missing_row", "dangling_parent"}
        assert [finding for finding in stops if finding.page is not None] == []


@pytest.mark.parametrize(
    ("end", "failures"),
    [
        (
            FEBRUARY_2016,
            {
                ("parts_add_to_totals", "line=total_tax_revenue", "budget", 5700000),
                (
                    "lines_add_to_general_fund_and_pica",
                    "line=total_general_fund_and_pica",
                    "budget",
                    5700000,
                ),
            },
        ),
        (
            JULY_2024,
            {
                ("parts_add_to_totals", "line=total_tax_revenue", "month_prior", 188954),
                ("parts_add_to_totals", "line=total_tax_revenue", "fytd_prior", 188954),
                ("parts_add_to_totals", "line=total_tax_revenue", "increase", -188954),
                (
                    "parts_add_to_totals",
                    "line=total|scope=city|tax=earnings",
                    "increase",
                    113152,
                ),
                (
                    "lines_add_to_general_fund_and_pica",
                    "line=total_general_fund_and_pica",
                    "month_prior",
                    188955,
                ),
                (
                    "lines_add_to_general_fund_and_pica",
                    "line=total_general_fund_and_pica",
                    "fytd_prior",
                    188955,
                ),
                (
                    "lines_add_to_general_fund_and_pica",
                    "line=total_general_fund_and_pica",
                    "increase",
                    -75802,
                ),
                (
                    "fytd_increase",
                    "cohort=current|scope=city|tax=earnings",
                    "increase",
                    -286349,
                ),
                ("fytd_increase", "cohort=prior|scope=city|tax=earnings", "increase", 173197),
            },
        ),
    ],
    ids=["february_2016", "july_2024"],
)
def test_the_blocking_failures_of_a_whole_report(
    end: date, failures: set[tuple[str, str, str, int]]
) -> None:
    found = {
        (failure.key.check_id, str(failure.key.row), failure.key.column, failure.residual)
        for failure in checked(end).report.failures()
        if failure.severity is Severity.BLOCK
    }
    assert found == failures


@pytest.mark.parametrize(
    ("end", "row", "column", "printed"),
    [
        (date(2020, 6, 30), f"{DEDICATED}line=hotel_fund", "month", 404248),
        (date(2025, 6, 30), f"{DEDICATED}line=hotel_taxes", "month", 8667945),
        (date(2025, 6, 30), f"{DEDICATED}line=hotel_interest", "month", 41829),
        (date(2025, 6, 30), f"{DEDICATED}line=total_hotel_fund", "month", 8709774),
        (JULY_2024, f"line=less_pica|{TAXES}", "month", 67218482),
        (JULY_2024, "line=less_pica", "month", 67218482),
        (JULY_2024, f"line=total|scope=city|{TAXES}", "month", 179006139),
    ],
)
def test_a_line_keeps_the_key_of_its_era(end: date, row: str, column: str, printed: int) -> None:
    assert amount(end, row, column) == printed


def test_a_page_opens_at_a_label_cut_at_the_width_of_its_column() -> None:
    schema = parse_context(ParseJob(version(FEBRUARY_2016).sha256, TABLE, ()), snapshot()).schema(
        TABLE
    )
    lines = group_lines(cleaned(TABLE, FEBRUARY_2016, 2))
    first = next(line.text for line in lines if opens_known_row(schema)(line))
    assert first.startswith("TOTAL PICA AND CITY EARNING 17,354,092 ")


def test_a_wrapped_label_over_an_error_word_is_published_whole_beside_its_amount() -> None:
    march = checked(date(2016, 3, 31))
    (row,) = [
        row
        for row in rows_of(march)
        if (row.row_key, row.column) == (f"line=less_pica|{TAXES}", "prior_year_final")
    ]
    assert row.label_printed == "LESS: TOTAL PICA WAGE, EARNINGS AND NET PROFITS TAX"
    assert (row.printed, row.value) == ("408,491,218", 408491218)


@pytest.mark.parametrize(
    ("end", "captions"),
    [
        (
            AUGUST_2026,
            {
                "prior_year_final": "JULY, 2025 TO JUNE, 2026 - Prelim",
                "budget": "FY2027 Adopted Budget Estimates",
                "month": "MONTH OF AUGUST 2027",
                "month_prior": "MONTH OF AUGUST 2026",
                "fytd": "FISCAL YEAR TO DATE 2027",
                "fytd_prior": "FISCAL YEAR TO DATE 2026",
                "increase": "INCREASE (DECREASE)",
                "remaining": "NECESSARY TO MEET BUDGET ESTIMATES",
                "pct": "PCT BUDGET ESTIM COLL",
            },
        ),
        (
            date(2025, 6, 30),
            {
                "budget": "FY2025 Original Budget Estimates",
                "revised_budget": "FY2025 Revised Budget Estimates",
                "month": "MONTH OF JUNE 2025",
                "month_prior": "MONTH OF JUNE 2024",
                "fytd_pre_accrual": "FISCAL YEAR TO DATE 2025",
                "fytd_prior_pre_accrual": "FISCAL YEAR TO DATE 2024",
                "net_accrual": "NET ACCRUALS 2025",
                "net_accrual_prior": "NET ACCRUALS 2024",
                "fytd": "FISCAL YEAR TO DATE (WITH ACCRUALS) 2025",
                "fytd_prior": "FISCAL YEAR TO DATE (WITH ACCRUALS) 2024",
                "increase": "INCREASE (DECREASE)",
                "remaining": "NECESSARY TO MEET BUDGET ESTIMATES",
                "pct": "PCT BUDGET ESTIM COLL",
            },
        ),
    ],
    ids=["ordinary", "june_close"],
)
def test_each_column_is_published_under_the_whole_caption_that_is_printed_over_it(
    end: date, captions: dict[str, str]
) -> None:
    assert {each.name: each.caption for each in table(end).columns if each.printed} == captions


@pytest.mark.parametrize(
    ("end", "headings", "found"),
    [
        (
            AUGUST_2026,
            ("MONTH OF AUGUST", "FISCAL YEAR TO DATE"),
            {
                "month": "heading_mismatch",
                "month_prior": "heading_mismatch",
                "fytd": "heading_mismatch",
                "fytd_prior": "heading_mismatch",
            },
        ),
        (
            date(2025, 6, 30),
            ("FISCAL YEAR TO DATE", "FISCAL YEAR TO DATE (WITH ACCRUALS)"),
            {TABLE: "columns_out_of_order"},
        ),
    ],
    ids=["month_and_year_to_date", "before_and_after_accruals"],
)
def test_a_page_that_prints_two_headings_the_other_way_round_is_blocked(
    end: date, headings: tuple[str, str], found: dict[str, str]
) -> None:
    page, *others = (fixture_page(f"{TABLE}_{end:%Y_%m_%d}_p{number}") for number in PAGES[end])

    def printed(heading: str) -> tuple[Word, ...]:
        runs = (page.words[at : at + len(heading.split())] for at in range(len(page.words)))
        return next(run for run in runs if " ".join(word.text for word in run) == heading)

    def middle(heading: tuple[Word, ...]) -> float:
        return (heading[0].box.x0 + heading[-1].box.x1) / 2

    left, right = map(printed, headings)
    by = middle(right) - middle(left)
    moves = {word.ref: by for word in left} | {word.ref: -by for word in right}

    def moved(word: Word) -> Word:
        x = moves.get(word.ref, 0)
        return replace(word, box=replace(word.box, x0=word.box.x0 + x, x1=word.box.x1 + x))

    turned = replace(page, words=tuple(map(moved, page.words)))
    job = ParseJob(page.doc_sha256, TABLE, ())
    doc = Document(page.doc_sha256, (turned, *others))
    result = run_parse_job(job, doc, parse_context(job, snapshot())).result
    assert isinstance(result, Parsed | Failed), result
    blocked = blocking(result.findings)
    assert {each.subject.split(":")[1]: each.code for each in blocked} == found
    assert {each.page for each in blocked} == {page.number}


def test_a_column_that_the_report_does_not_print_gives_no_release_row() -> None:
    assert isinstance(cell(JULY_2024, "line=total_general_fund", "revised_budget"), Blank)
    printed = {column.name for column in table(JULY_2024).columns if column.printed}
    assert "revised_budget" not in printed
    rows = rows_of(checked(JULY_2024))
    assert {row.column for row in rows} == printed
    lines = [row for row in table(JULY_2024).rows if row.kind is not RowKind.HEADING]
    assert len(rows) == len(lines) * len(printed)


def deltas(*tables: tuple[DocumentVersion, Table]) -> dict[str, tuple[FileCellSel, ...]]:
    checks = cross_edition_checks(TABLE, tables, ()).checks
    declared = [each for each in checks if each.id == "month_is_the_change_in_the_year_to_date"]
    cells: dict[str, tuple[FileCellSel, ...]] = {}
    for each in declared:
        assert isinstance(each, CellsEqual) and each.severity is Severity.WARN
        named = tuple(cell for cell in (*each.left, *each.right) if isinstance(cell, FileCellSel))
        cells[str(named[0].row)] = named
    return cells


def test_a_month_is_the_year_to_date_less_that_of_the_month_before() -> None:
    october, november = date(2016, 10, 31), date(2016, 11, 30)
    (report,) = compare_editions([checked(october), checked(november)], ())
    changes = [
        each.result
        for each in report.comparisons
        if each.result.key.check_id == "month_is_the_change_in_the_year_to_date"
    ]
    grants = f"{DEDICATED}line=grants"
    assert len(changes) == 10
    assert {str(r.key.row): r.residual for r in changes if r.outcome is Outcome.FAIL} == {
        f"{DEDICATED}line=community_development": -78395,
        grants: 78395,
        "line=total_general_fund_and_pica": 430,
        "line=total_general_fund": 430,
    }
    declared = deltas(*((version(end), table(end)) for end in (october, november)))
    assert [(c.doc_sha256, c.column) for c in declared[grants]] == [
        (version(november).sha256, "fytd"),
        (version(october).sha256, "fytd"),
        (version(november).sha256, "month"),
    ]


def test_the_month_of_a_june_close_is_measured_before_accruals() -> None:
    june = date(2024, 6, 30)
    may = replace(version(JULY_2024), edition=EditionKey(TABLE, month_ending(date(2024, 5, 31))))
    declared = deltas((may, table(JULY_2024)), (version(june), table(june)))
    assert {cells[0].column for cells in declared.values()} == {"fytd_pre_accrual"}


@pytest.mark.parametrize("later", [JULY_2024, date(2024, 8, 31)])
def test_no_month_is_measured_from_another_fiscal_year_or_over_a_missing_month(later: date) -> None:
    june = date(2024, 6, 30)
    dated = replace(version(JULY_2024), edition=EditionKey(TABLE, month_ending(later)))
    assert deltas((version(june), table(june)), (dated, table(JULY_2024))) == {}


def summed(checks: CheckSet, check_id: str) -> tuple[str, ...]:
    (check,) = [each for each in checks.checks if each.id == check_id]
    assert isinstance(check, (ChildrenSum, ColumnSum)), check
    return check.columns


@pytest.mark.parametrize(
    ("end", "holds"),
    [
        (date(2023, 6, 30), True),
        (date(2023, 7, 31), False),
        (date(2024, 6, 30), False),
        (JULY_2024, True),
    ],
)
@pytest.mark.parametrize("check_id", ["parts_add_to_totals", "lines_add_to_general_fund_and_pica"])
def test_no_sum_reads_the_increase_while_the_parking_lines_print_none(
    check_id: str, end: date, holds: bool
) -> None:
    checks = checks_for("ordinary", month_ending(end))
    assert ("increase" in summed(checks, check_id)) is holds
    assert "increase" in summed(checks, "general_fund_is_gfp_less_pica")


@pytest.mark.parametrize(
    ("era", "end", "declared"),
    [
        ("ordinary", date(2023, 6, 30), set()),
        ("ordinary", date(2023, 7, 31), {"remaining_parking", "july_month_is_fytd"}),
        ("ordinary", date(2023, 8, 31), {"remaining_parking"}),
        ("june_close", date(2020, 6, 30), {"accruals", "accruals_prior"}),
    ],
)
def test_a_check_is_declared_only_in_the_reports_that_print_what_it_reads(
    era: str, end: date, declared: set[str]
) -> None:
    some = {"remaining_parking", "july_month_is_fytd", "accruals", "accruals_prior"}
    assert {check.id for check in checks_for(era, month_ending(end)).checks} & some == declared


def outcomes(edition: CheckedEdition) -> dict[FailureKey, Outcome]:
    return {
        result.key: result.outcome
        for result in edition.report.results
        if result.severity is Severity.BLOCK
    }


def unevaluated(edition: CheckedEdition) -> set[tuple[str, str, str | None]]:
    return {
        (key.check_id, str(key.row), key.column)
        for key, outcome in outcomes(edition).items()
        if outcome is Outcome.MISSING_OPERAND
    }


def test_august_2026_passes_with_its_one_dash_rule() -> None:
    august = checked(AUGUST_2026)
    assert august.gate.passed, august.gate
    assert august.report.failures() == ()
    result = parsed(AUGUST_2026).result
    assert isinstance(result, Parsed) and result.used == {AUGUST_RULE}
    dashes = [
        (column.name, cell.rule_id)
        for row in table(AUGUST_2026).rows
        for column, cell in zip(table(AUGUST_2026).columns, row.cells, strict=True)
        if isinstance(cell, Dash)
    ]
    assert len(dashes) == 31
    assert set(dashes) == {(column, AUGUST_RULE) for column in DASHED}
    assert unevaluated(august) == {
        ("parts_add_to_totals", row, "budget") for row in BUDGET_AT_TOTAL_ALONE
    }


def test_august_2026_without_its_dash_rule() -> None:
    records = snapshot().records
    files = tuple(replace(file, dash_rules=()) for file in records.files)
    bare = replace(snapshot(), records=replace(records, files=files))
    (august,) = checked_of([parsed_with(AUGUST_2026, bare)], bare)
    totals = [f"line=total|scope=pica|tax={tax}" for tax in ("wage", "earnings", "net_profits")]
    lines = [f"block=local_non_tax|line={line}" for line in ("private_sources", "sale_of_assets")]
    lines += [f"block=local_non_tax|line={line}" for line in ("streets", "sheriff")]
    fed = {("parts_add_to_totals", row, column) for row in totals for column in DASHED}
    fed |= {("parts_add_to_totals", "block=local_non_tax|line=total", c) for c in DASHED[:4]}
    fed |= {
        ("fytd_increase", row, "increase")
        for row in (*lines, f"{DEDICATED}line=acute_care_hospital_assessment")
    }
    assert len(fed) == 24
    assert unevaluated(august) == unevaluated(checked(AUGUST_2026)) | fed
    ruled = {
        (k.check_id, str(k.row), k.column): o for k, o in outcomes(checked(AUGUST_2026)).items()
    }
    assert {ruled[each] for each in fed} == {Outcome.PASS}
