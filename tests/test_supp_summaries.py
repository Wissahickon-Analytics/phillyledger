from collections import defaultdict
from decimal import Decimal

import pytest
from tests.bib_statements import evidence
from tests.supp_captions import Captions, printed_captions
from tests.supp_labels import as_read, labeled
from tests.supp_tables import (
    ACTIVITY_SUMMARY,
    FUND_CLASSES,
    REPORTS,
    REVENUE_SUMMARY,
    REVENUES,
    checked,
    fiscal,
    page,
    parsed,
    report,
    table,
)
from tests.test_bib_fund_summary import word_changed

from checkedtables.cells import Amount
from checkedtables.checks.engine import Outcome
from checkedtables.lines import page_lines
from checkedtables.table import RowKey, Severity, Table
from datadesk.core.context import Parsed

GENERAL = "fund=phl_fund_general"
SPECIAL, ENTERPRISE = "special_revenue_funds", "enterprise_funds"
TOTAL = RowKey.of(line="total_operating_funds")
ENTERPRISE_FUNDS = {"phl_fund_water", "phl_fund_residual", "phl_fund_aviation"}


def total_of(group: str) -> RowKey:
    return RowKey.of(fund_group=group, line="total")


TOTALS = [GENERAL, str(total_of(SPECIAL)), str(total_of(ENTERPRISE))]


def child_keys(of: Table, total: RowKey) -> list[str]:
    return [str(row.key) for row in of.children(total)]


def funds(of: Table, group: str) -> list[str]:
    return [dict(row.key.parts)["fund"] for row in of.children(total_of(group))]


@pytest.mark.parametrize(
    ("name", "year", "number"),
    [(REVENUE_SUMMARY, 2025, 11), (ACTIVITY_SUMMARY, 2007, 7), (ACTIVITY_SUMMARY, 2020, 12)],
)
def test_a_page_is_read_as_it_is_labeled(name: str, year: int, number: int) -> None:
    of = table(number, year=year, of=name)
    lines = labeled(name, year, "", (number,))
    assert (str(of.id), as_read(of)) == (name, lines)
    assert lines


@pytest.mark.parametrize(
    ("name", "year", "number", "era", "captions"),
    [
        (
            REVENUE_SUMMARY,
            2025,
            11,
            "summary_revenues",
            [
                ("original", "Original Fiscal 2025 Budget Estimate"),
                ("final", "Final Fiscal 2025 Budget Estimate"),
                ("actual", "Fiscal 2025 Actual"),
                ("percent", "Percent Collected"),
                ("prior_actual", "Fiscal 2024 Actual"),
                ("increase", "Increase (Decrease)"),
            ],
        ),
        (
            ACTIVITY_SUMMARY,
            2007,
            7,
            "five",
            [
                ("original", "Original Fiscal 2007 Appropriations"),
                ("final", "Final Fiscal 2007 Appropriations"),
                ("encumbrances", "Encumbrances"),
                ("expenditures", "Expenditures"),
                ("obligations", "Fiscal 2007 Total Obligations"),
            ],
        ),
        (
            ACTIVITY_SUMMARY,
            2020,
            12,
            "seven",
            [
                ("original", "Original Appropriations"),
                ("final", "Final Appropriations"),
                ("encumbrances", "Encumbrances"),
                ("expenditures", "Expenditures"),
                ("obligations", "Total Obligations"),
                ("unencumbered", "Unencumbered Balance of Appropriations"),
                ("percent", "Percent of Total Obligations to Appropriations"),
            ],
        ),
    ],
)
def test_the_captions_of_a_page_choose_its_layout(
    name: str, year: int, number: int, era: str, captions: list[tuple[str, str]]
) -> None:
    of = table(number, year=year, of=name)
    assert (of.era, [(each.name, each.caption) for each in of.columns]) == (era, captions)


def pieces(name: str, year: int, number: int) -> dict[tuple[str, str], tuple[list[str], Decimal]]:
    """Return the words and the value of each number that a page splits into pieces."""
    words = page(number, year).words
    of = table(number, year=year, of=name)
    return {
        (str(row.key), column.name): ([words[each.index].text for each in cell.words], cell.printed)
        for row in of.rows
        for column, cell in zip(of.columns, row.cells, strict=True)
        if isinstance(cell, Amount) and len(cell.words) > 1
    }


def test_the_numbers_that_a_page_splits_are_joined_from_their_own_words() -> None:
    assert pieces(REVENUE_SUMMARY, 2025, 11) == {
        (GENERAL, "actual"): (
            ["6,5", "17", ",4", "8", "7,2", "77", ".", "7", "7"],
            Decimal("6517487277.77"),
        ),
        (GENERAL, "percent"): (["101.", "09", "%"], Decimal("101.09")),
        (GENERAL, "increase"): (
            ["4", "53", ",", "91", "3,2", "66", ".", "8", "6"],
            Decimal("453913266.86"),
        ),
        (str(TOTAL), "actual"): (
            ["11,7", "11", ",", "56", "3,92", "8", ".", "9", "1"],
            Decimal("11711563928.91"),
        ),
        (str(TOTAL), "percent"): (["92.", "25", "%"], Decimal("92.25")),
        (str(TOTAL), "increase"): (
            ["1,1", "17", ",", "20", "8,7", "46", ".", "9", "2"],
            Decimal("1117208746.92"),
        ),
    }
    assert pieces(ACTIVITY_SUMMARY, 2020, 12) == {
        ("fund=phl_fund_grants_revenue|fund_group=special_revenue_funds", "original"): (
            ["1", ",737,957,000.00"],
            Decimal(1737957000),
        )
    }


def test_the_sums_and_ratios_of_fy2025_hold_with_the_joined_numbers() -> None:
    results = checked(page(11, 2025), of=REVENUE_SUMMARY).report.results
    assert {each.outcome for each in results} == {Outcome.PASS}
    assert {(str(each.key.row), each.key.check_id) for each in results} >= {
        (GENERAL, "increase_is_actual_less_prior"),
        (GENERAL, "percent_collected"),
        (str(TOTAL), "sections_add_up"),
        (str(TOTAL), "increase_is_actual_less_prior"),
        (str(TOTAL), "percent_collected"),
    }


def test_the_grand_total_of_each_summary_adds_its_group_totals() -> None:
    for name, year, number in ((REVENUE_SUMMARY, 2025, 11), (ACTIVITY_SUMMARY, 2020, 12)):
        of = table(number, year=year, of=name)
        assert child_keys(of, TOTAL) == TOTALS
        assert funds(of, ENTERPRISE) == ["phl_fund_water", "phl_fund_residual", "phl_fund_aviation"]
    assert funds(table(12, year=2020, of=ACTIVITY_SUMMARY), SPECIAL) == [
        "phl_fund_county_liquid_fuels",
        "phl_fund_special_gasoline_tax",
        "phl_fund_healthchoices_behavioral_health",
        "phl_fund_hotel_tax",
        "phl_fund_grants_revenue",
        "phl_fund_community_development",
        "phl_fund_car_rental_tax",
        "phl_fund_housing_trust",
        "phl_fund_acute_care_hospital",
    ]


def test_the_general_fund_of_fy2020_has_its_reserve_for_a_child() -> None:
    of = table(11, year=2020, of=REVENUE_SUMMARY)
    assert child_keys(of, TOTAL) == TOTALS
    general = next(row for row in of.rows if str(row.key) == GENERAL)
    assert general.label.printed == "Total General Fund"
    assert child_keys(of, general.key) == [
        "fund=phl_fund_general|fund_group=general_fund",
        "fund=phl_fund_budget_stabilization|fund_group=general_fund",
    ]


def failures(
    name: str, year: int, number: int
) -> dict[tuple[str, str, str | None], Decimal | None]:
    results = checked(page(number, year), of=name).report.results
    return {
        (each.key.check_id, str(each.key.row), each.key.column): each.residual
        for each in results
        if each.severity is Severity.BLOCK and each.outcome is not Outcome.PASS
    }


def test_a_total_that_leaves_out_a_fund_fails_by_the_amount_of_the_fund() -> None:
    sums, special = "sections_add_up", str(total_of(SPECIAL))
    assert failures(ACTIVITY_SUMMARY, 2020, 12) == {
        (sums, special, "original"): Decimal(-1737957000)
    }
    assert failures(REVENUE_SUMMARY, 2020, 11) == {
        (sums, str(TOTAL), "original"): Decimal(-4952135000),
        (sums, str(TOTAL), "final"): Decimal(-4894710000),
        (sums, str(TOTAL), "actual"): Decimal("-4867869075.21"),
        (sums, str(TOTAL), "prior_actual"): Decimal("-4820276540.33"),
        (sums, str(TOTAL), "increase"): Decimal("-47592534.88"),
    }


def test_the_folio_and_the_mark_of_a_note_change_no_row() -> None:
    of = table(12, year=2009, of=ACTIVITY_SUMMARY)
    (row,) = (row for row in of.rows if "wage_tax_reduction" in str(row.key))
    (line,) = (line for line in page_lines(page(12, 2009)).lines if "Wage Tax" in line.text)
    assert line.words[0].text == "4"
    assert row.label.printed == "Wage Tax Reduction"
    (heading,) = (
        row
        for row in table(12, year=2012, of=ACTIVITY_SUMMARY).rows
        if str(row.key) == f"fund_group={SPECIAL}"
    )
    assert heading.label.printed == "Special Revenue Funds: (Note 1)"


def test_a_year_of_another_report_blocks() -> None:
    captions = word_changed(page(11, 2025), "2025", "2001", 1)
    title = word_changed(page(12, 2020), "2020", "2001")
    for name, changed in ((REVENUE_SUMMARY, captions), (ACTIVITY_SUMMARY, title)):
        result = parsed(changed, of=name).result
        assert isinstance(result, Parsed)
        blocks = [each.code for each in result.findings if each.severity is Severity.BLOCK]
        assert blocks == ["heading_mismatch"]


@pytest.mark.enable_socket
def test_every_grand_total_adds_its_category_totals() -> None:
    listed: dict[tuple[str, str], set[str]] = defaultdict(set)
    for line in evidence("step-12/pages.tsv"):
        listed[line["table"], line["edition"]].add(line["fund"])
    # Page 12 of FY2010 prints the Wage Tax Reduction fund, all dashes, and no schedule of it.
    listed[FUND_CLASSES, fiscal(2010).id()].add("phl_fund_wage_tax_reduction")
    for of in REPORTS:
        tables = {each.id.name: each for document in report(of).parsed for each in document.tables}
        for name, statement in ((REVENUE_SUMMARY, REVENUES), (ACTIVITY_SUMMARY, FUND_CLASSES)):
            own = tables[name]
            assert child_keys(own, TOTAL) == TOTALS, of.id()
            special, enterprise = funds(own, SPECIAL), funds(own, ENTERPRISE)
            assert set(enterprise) == ENTERPRISE_FUNDS, of.id()
            named = ["phl_fund_general", *special, *enterprise]
            assert sorted(named) == sorted(listed[statement, of.id()]), (name, of.id())


@pytest.mark.enable_socket
def test_every_caption_names_its_period() -> None:
    revenues = {
        "original": {"Original Fiscal {} Budget Estimate"},
        "final": {"Final Fiscal {} Budget Estimate"},
        "actual": {"Fiscal {} Actual"},
        "percent": {"Percent Collected"},
        "prior_actual": {"Fiscal {} Actual"},
        "increase": {"Increase (Decrease)"},
    }
    assert printed_captions(REVENUE_SUMMARY) == Captions(revenues, {"Fund"}, set(), set())
    activity = {
        "original": {"Original Fiscal {} Appropriations", "Original Appropriations"},
        "final": {"Final Fiscal {} Appropriations", "Final Appropriations"},
        "encumbrances": {"Encumbrances"},
        "expenditures": {"Expenditures"},
        "obligations": {"Total Obligations", "Fiscal {} Total Obligations"},
        "unencumbered": {"Unencumbered Balance of Appropriations"},
        "percent": {"Percent of Total Obligations to Appropriations"},
    }
    assert printed_captions(ACTIVITY_SUMMARY) == Captions(activity, {"Fund"}, set(), set())
