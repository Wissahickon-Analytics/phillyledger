from dataclasses import replace
from datetime import date
from functools import partial

import pytest
from tests import collections_reports as reports
from tests.collections_reports import blocking, pages_of
from tests.test_positions_release import rows_of

from checkedtables.cells import Dash
from checkedtables.checks.engine import Outcome
from checkedtables.kinds import DashMeaning
from checkedtables.table import Severity
from datadesk.core.checks.series import compare_editions
from datadesk.core.context import Failed, Parsed
from datadesk.core.domain import EditionKey
from datadesk.core.periods import month_ending
from datadesk.core.tables.collections_school import TABLE
from datadesk.core.vocab import Window

PAGES = pages_of(TABLE)
version = partial(reports.version, TABLE)
parsed = partial(reports.parsed, TABLE)
checked = partial(reports.checked, TABLE)
table = partial(reports.table, TABLE)
amount = partial(reports.amount, TABLE)
deltas = partial(reports.deltas, TABLE)
JULY_2014, NOVEMBER_2015 = date(2014, 7, 31), date(2015, 11, 30)
AUGUST_2026 = date(2026, 8, 31)
JUNE_2019, JUNE_2020, JULY_2020 = date(2019, 6, 30), date(2020, 6, 30), date(2020, 7, 31)
MARCH_2020, JUNE_2025, MAY_2026 = date(2020, 3, 31), date(2025, 6, 30), date(2026, 5, 31)
PILOT = "line=payment_in_lieu_of_taxes"
MISCELLANEOUS = "line=miscellaneous_non_tax"
BOTH = "line=pilot_and_miscellaneous_non_tax"
WHOLE = [end for end in PAGES if end != NOVEMBER_2015]
TAIL = {
    "increase": "INCREASE (DECREASE)",
    "remaining": "NECESSARY TO MEET CURRENT ESTIMATE",
    "pct": "PCT CURR ESTIM COLL.",
}


def printed_rows(end: date) -> int:
    if end == JULY_2014:
        return 22
    return 15 if end < JUNE_2020 or end == JULY_2020 else 14


@pytest.mark.parametrize("end", WHOLE, ids=str)
def test_each_whole_school_fixture_parses_and_every_sum_of_it_holds(end: date) -> None:
    result = parsed(end).result
    assert isinstance(result, Parsed), result
    assert blocking(result.findings) == []
    assert len(table(end).rows) == printed_rows(end)
    edition = checked(end)
    assert blocking(edition.report.findings) == []
    assert edition.report.failures() == ()


def test_a_page_with_no_total_revenue_gives_the_rows_it_prints() -> None:
    result = parsed(NOVEMBER_2015).result
    assert isinstance(result, Failed), result
    assert {finding.code for finding in blocking(result.findings)} == {
        "missing_row",
        "dangling_parent",
    }


@pytest.mark.parametrize(
    ("end", "captions"),
    [
        (
            JULY_2014,
            {
                "prior_year_final": "JULY, 2013 TO JUNE, 2014 PRELIM",
                "budget": "FY2015 BUDGET ESTIMATE",
                "month": "MONTH OF JULY 2014",
                "month_prior": "MONTH OF JULY 2013",
                "month_increase": "INCREASE (DECREASE)",
                "fytd": "FISCAL YEAR TO DATE 2015",
                "fytd_prior": "FISCAL YEAR TO DATE 2014",
                **TAIL,
            },
        ),
        (
            date(2016, 11, 30),
            {
                "prior_year_final": "JULY, 2015 TO JUNE, 2016 FINAL",
                "budget": "FY2017 BUDGET ESTIMATE",
                "month": "MONTH OF NOVEMBER, 2016 2016",
                "month_prior": "MONTH OF NOVEMBER, 2016 2015",
                "month_increase": "INCREASE (DECREASE)",
                "fytd": "FISCAL YEAR TO DATE 2017",
                "fytd_prior": "FISCAL YEAR TO DATE 2016",
                **TAIL,
            },
        ),
        (
            date(2017, 5, 31),
            {
                "prior_year_final": "JULY, 2015 TO JUNE, 2016 FINAL",
                "budget": "FY2017 BUDGET ESTIMATE",
                "current_estimate": "May 2017 CURRENT ESTIMATES",
                "month": "MONTH OF MAY, 2017 2017",
                "month_prior": "MONTH OF MAY, 2017 2016",
                "month_increase": "INCREASE (DECREASE)",
                "fytd": "FISCAL YEAR TO DATE 2017",
                "fytd_prior": "FISCAL YEAR TO DATE 2016",
                **TAIL,
            },
        ),
        (
            date(2022, 12, 31),
            {
                "prior_year_final": "JULY, 2021 TO JUNE, 2022",
                "budget": "FY2023 ORIGINAL BUDGET",
                "revised_budget": "FY2023 REVISED BUDGET",
                "month": "MONTH OF DECEMBER 2023",
                "month_prior": "MONTH OF DECEMBER 2022",
                "month_increase": "INCREASE (DECREASE)",
                "fytd": "FISCAL YEAR TO DATE 2023",
                "fytd_prior": "FISCAL YEAR TO DATE 2022",
                **TAIL,
                "pct": "PCT TO MEET CURRENT ESTIMATE",
            },
        ),
        (
            JUNE_2025,
            {
                "budget": "FY2025 ORIGINAL BUDGET",
                "revised_budget": "FY2025 REVISED BUDGET",
                "month": "MONTH OF JUNE 2025",
                "month_prior": "MONTH OF JUNE 2024",
                "fytd_pre_accrual": "FISCAL YEAR TO DATE 2025",
                "fytd_prior_pre_accrual": "FISCAL YEAR TO DATE 2024",
                "net_accrual": "NET ACCRUALS 2025",
                "net_accrual_prior": "NET ACCRUALS 2024",
                "fytd": "FISCAL YEAR TO DATE (WITH ACCRUALS) 2025",
                "fytd_prior": "FISCAL YEAR TO DATE (WITH ACCRUALS) 2024",
                **TAIL,
            },
        ),
    ],
    ids=["to_november_2015", "cut_words", "welded_words", "pct_to_meet", "june_close"],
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
            JUNE_2025,
            ("FISCAL YEAR TO DATE", "FISCAL YEAR TO DATE (WITH ACCRUALS)"),
            {TABLE: "columns_out_of_order"},
        ),
    ],
    ids=["month_and_year_to_date", "before_and_after_accruals"],
)
def test_a_page_that_prints_two_headings_the_other_way_round_is_blocked(
    end: date, headings: tuple[str, str], found: dict[str, str]
) -> None:
    result = reports.turned(TABLE, end, headings).result
    assert isinstance(result, Parsed | Failed), result
    blocked = blocking(result.findings)
    assert {each.subject.split(":")[1]: each.code for each in blocked} == found


def test_june_2020_keys_the_misprinted_label_to_pilot() -> None:
    june = {str(row.key): row.label.text for row in table(JUNE_2020).rows}
    assert june[PILOT] == "MISCELLANEOUS NON TAX REVENUES"
    assert MISCELLANEOUS not in june
    assert amount(JUNE_2020, PILOT, "fytd") == 4578621
    assert amount(JUNE_2020, PILOT, "month_prior") == amount(JUNE_2019, PILOT, "month")


@pytest.mark.parametrize(
    ("end", "row", "label", "month"),
    [
        (JULY_2014, "cohort=current|tax=liquor_sales", "CURRENT YEAR", 4551213),
        (
            date(2016, 1, 31),
            "cohort=current|tax=liquor_sales",
            "LIQUOR SALES TAX: CURRENT",
            3958803,
        ),
        (JULY_2020, "cohort=current|tax=liquor_sales", "LIQUOR TAX: CURRENT", 1744615),
    ],
)
def test_a_line_keeps_its_key_under_each_label(end: date, row: str, label: str, month: int) -> None:
    labels = {str(each.key): each.label.text for each in table(end).rows}
    assert labels[row] == label
    assert amount(end, row, "month") == month


def test_the_line_of_two_revenues_has_a_key_of_its_own() -> None:
    july = {str(row.key) for row in table(JULY_2020).rows}
    assert {PILOT, MISCELLANEOUS} <= july and BOTH not in july
    later = {str(row.key) for row in table(MAY_2026).rows}
    assert BOTH in later and later.isdisjoint({PILOT, MISCELLANEOUS})


def held(end: date, check: str) -> set[tuple[str, str | None]]:
    results = [each for each in checked(end).report.results if each.key.check_id == check]
    assert results and {each.outcome for each in results} == {Outcome.PASS}
    return {(str(each.key.row), each.key.column) for each in results}


@pytest.mark.parametrize("end", [JULY_2014, MARCH_2020, JUNE_2025])
def test_the_sums_hold_every_dollar_the_page_makes_from_its_lines(end: date) -> None:
    dollars = {column.name for column in table(end).columns if column.printed} - {"pct"}
    taxes = ("real_estate", "school_income", "use_and_occupancy", "liquor_sales")
    totals = {f"line=total|tax={tax}" for tax in taxes}
    assert held(end, "years_add_to_tax_total") == {(row, c) for row in totals for c in dollars}
    revenue = held(end, "lines_add_to_total_revenue")
    assert revenue == {("line=total_revenue", column) for column in dollars - {"remaining"}}


def test_the_dash_of_august_2026_is_zero_by_its_one_rule() -> None:
    (rule,) = reports.context(TABLE, AUGUST_2026).cell_records.dash_rules
    dash = reports.cell(TABLE, AUGUST_2026, BOTH, "month")
    assert isinstance(dash, Dash)
    assert (dash.meaning, dash.rule_id) == (DashMeaning.ZERO, rule.id)
    assert (BOTH, "month_increase") in held(AUGUST_2026, "month_increase")
    (month,) = [
        row for row in rows_of(checked(AUGUST_2026)) if (row.row_key, row.column) == (BOTH, "month")
    ]
    assert month.value == 0


def test_the_use_and_occupancy_tax_prints_again_with_the_settlements() -> None:
    dollars = {column.name for column in table(JULY_2014).columns if column.printed} - {"pct"}
    row = "line=total_with_settlements|tax=use_and_occupancy"
    again = held(JULY_2014, "settlements_add_to_use_and_occupancy")
    assert again == {(row, column) for column in dollars - {"prior_year_final"}}


@pytest.mark.parametrize(
    ("end", "ids"),
    [
        (JULY_2014, {"month_increase", "july_month_is_fytd"}),
        (MAY_2026, {"month_increase"}),
        (JUNE_2025, {"accruals", "accruals_prior"}),
    ],
)
def test_each_era_and_month_has_the_row_checks_of_the_columns_it_prints(
    end: date, ids: set[str]
) -> None:
    always = {"fytd_increase", "remaining_budget", "percent_collected"}
    results = [each for each in checked(end).report.results if each.outcome is Outcome.PASS]
    rows = {each.key.check_id for each in results} - {
        "years_add_to_tax_total",
        "lines_add_to_total_revenue",
        "settlements_add_to_use_and_occupancy",
    }
    assert rows == always | ids
    assert {each.severity for each in results} == {Severity.BLOCK}


def test_each_change_has_the_period_of_the_columns_it_compares() -> None:
    dated = {
        row.column: (row.window, row.period_start, row.period_end)
        for row in rows_of(checked(MAY_2026))
    }
    to_date = Window.FISCAL_YTD, date(2025, 7, 1), MAY_2026
    assert dated["month_increase"] == (Window.MONTH, date(2026, 5, 1), MAY_2026)
    assert {dated[column] for column in ("increase", "remaining", "pct")} == {to_date}


def test_the_series_checks_read_the_school_reports_and_only_warn() -> None:
    (report,) = compare_editions([checked(JUNE_2019), checked(JUNE_2020)], ())
    agreed = [
        each.result
        for each in report.comparisons
        if each.result.key.column == "month_prior" and each.result.outcome is Outcome.PASS
    ]
    assert len(agreed) == 14
    assert {(each.key.check_id, each.severity) for each in agreed} == {
        ("same_subject_agrees", Severity.WARN)
    }


def test_the_month_of_a_school_june_close_is_measured_before_accruals() -> None:
    may = replace(version(MARCH_2020), edition=EditionKey(TABLE, month_ending(date(2020, 5, 31))))
    declared = deltas((may, table(MARCH_2020)), (version(JUNE_2020), table(JUNE_2020)))
    assert {cells[0].column for cells in declared.values()} == {"fytd_pre_accrual"}
