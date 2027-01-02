from itertools import pairwise

import pytest
from tests.supp_captions import Captions, printed_captions
from tests.supp_labels import as_read, labeled
from tests.supp_tables import (
    REPORTS,
    SOURCES,
    checked,
    page,
    parsed,
    report,
    statements,
    table,
)
from tests.test_bib_fund_summary import word_changed

from checkedtables.checks.engine import Outcome
from checkedtables.table import RowKey, Severity, Table
from datadesk.core.context import Parsed

GENERAL, RESERVE = "phl_fund_general", "phl_fund_budget_stabilization"
TOTAL = RowKey.of(line="total_net_revenue")
CATEGORY_TOTALS = [
    "category=taxes|line=total",
    "category=locally_generated_non_tax|line=total",
    "category=revenue_from_other_governments|line=total",
    "category=revenue_from_other_funds",
]


def child_keys(of: Table) -> list[str]:
    return [str(row.key) for row in of.children(TOTAL)]


# The reserve's statement holds one source and its total.
@pytest.mark.parametrize(
    ("year", "number", "fund", "percent"),
    [
        (2010, 15, GENERAL, "Percent Final Budget Collected"),
        (2024, 33, RESERVE, "Percent of Final Budget Collected"),
    ],
)
def test_a_page_is_read_as_it_is_labeled(year: int, number: int, fund: str, percent: str) -> None:
    of = table(number, year=year, of=SOURCES)
    assert str(of.id) == f"{SOURCES}|fund={fund}"
    assert [(each.name, each.caption) for each in of.columns] == [
        ("original", f"Original Fiscal {year} Budget Estimate"),
        ("final", f"Final Fiscal {year} Budget Estimate"),
        ("actual", f"Fiscal {year} Actual"),
        ("percent", percent),
        ("prior_actual", f"Fiscal {year - 1} Actual"),
        ("increase", "Increase (Decrease)"),
    ]
    lines = labeled(SOURCES, year, fund, (number,))
    assert as_read(of) == lines
    assert lines


def test_every_sum_and_difference_of_fy2010_holds() -> None:
    results = checked(page(15), of=SOURCES).report.results
    assert {each.outcome for each in results} == {Outcome.PASS}
    assert {each.key.check_id for each in results} == {
        "sections_add_up",
        "increase_is_actual_less_prior",
        "percent_collected",
    }


def test_the_grand_total_of_fy2010_adds_its_category_totals() -> None:
    of = table(15, of=SOURCES)
    assert child_keys(of) == CATEGORY_TOTALS
    taxes = RowKey.of(category="taxes", line="total")
    groups = [dict(row.key.parts) for row in of.children(taxes)]
    assert [each.get("tax_group") for each in groups] == [
        "general property taxes",
        "wage and earnings",
        "business taxes",
        "other taxes",
    ]


def test_a_source_whose_label_the_page_cuts_keeps_its_key() -> None:
    rentals = "category=locally_generated_non_tax|label=rentals from leased city owned properties"
    cut = parsed(word_changed(page(15), "Properties", "Proper"), of=SOURCES).tables[0]
    assert {row.label.printed: str(row.key) for row in cut.rows}[
        "Rentals from Leased City-Owned Proper"
    ] == rentals


def test_a_caption_of_another_year_blocks() -> None:
    changed = word_changed(page(15), "2009", "2008", 1)
    result = parsed(changed, of=SOURCES).result
    assert isinstance(result, Parsed)
    assert [each.code for each in result.findings if each.severity is Severity.BLOCK] == [
        "heading_mismatch"
    ]


@pytest.mark.enable_socket
def test_every_grand_total_adds_its_category_totals() -> None:
    read = {
        (of.period.end.year, fund): child_keys(statement)
        for of in REPORTS
        for fund, statement in statements(report(of), SOURCES).items()
    }
    assert read == {
        **{(year, GENERAL): CATEGORY_TOTALS for year in range(2003, 2026)},
        **{(year, RESERVE): CATEGORY_TOTALS[3:] for year in (2020, 2023, 2024, 2025)},
    }


@pytest.mark.enable_socket
def test_every_caption_names_its_period() -> None:
    texts = {
        "original": {"Original Fiscal {} Budget Estimate"},
        "final": {"Final Fiscal {} Budget Estimate"},
        "actual": {"Fiscal {} Actual"},
        "percent": {"Percent of Final Budget Collected", "Percent Final Budget Collected"},
        "prior_actual": {"Fiscal {} Actual"},
        "increase": {"Increase (Decrease)"},
    }
    assert printed_captions(SOURCES) == Captions(texts, set(), set())


@pytest.mark.enable_socket
def test_each_source_has_one_key_in_every_report() -> None:
    keys = [
        {str(row.key) for row in statements(report(of), SOURCES)[GENERAL].rows} for of in REPORTS
    ]
    changed = [
        (of.period.end.year, *sorted(later ^ earlier))
        for of, (earlier, later) in zip(REPORTS[1:], pairwise(keys), strict=True)
        if later != earlier
    ]
    tax = "category=taxes|label={} tax|tax_group=other taxes"
    assert changed == [
        (2011, tax.format("smokeless tobacco")),
        (2017, tax.format("beverage")),
    ]
