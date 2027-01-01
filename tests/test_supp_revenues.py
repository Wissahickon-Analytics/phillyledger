from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal

import pytest
from tests.bib_statements import evidence, lines_of
from tests.supp_tables import (
    FY2010,
    REVENUES,
    checked,
    page,
    parsed,
    report,
    statements,
    table,
)
from tests.test_bib_fund_summary import text, word_changed

from checkedtables.cells import Amount, Dash
from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.kinds import DashMeaning
from checkedtables.table import Row, RowKey, RowKind, Severity, Table
from checkedtables.words import Page
from datadesk.core.context import Failed, Parsed, ParsedDocument
from datadesk.core.tables.catalog import entry

MONEY = ("original", "final", "actual", "prior_actual", "increase")
CATEGORIES = (
    "locally_generated_non_tax",
    "revenue_from_other_governments",
    "revenue_from_other_funds",
)
GRAND = RowKey.of(line="total_net_revenue")
WITNESS_FEES = Decimal("-1427.00")


def category_total(category: str) -> RowKey:
    return RowKey.of(category=category, line="total")


def child_keys(of: Table) -> list[str]:
    return [str(row.key) for row in of.children(GRAND)]


def codes_of(document: ParsedDocument, severity: Severity = Severity.BLOCK) -> list[str]:
    assert isinstance(document.result, Parsed | Failed), document.result
    return [each.code for each in document.result.findings if each.severity is severity]


def failures(results: tuple[Result, ...]) -> list[tuple[str, str, str | None]]:
    return [
        (each.key.check_id, str(each.key.row), each.key.column)
        for each in results
        if each.outcome in (Outcome.FAIL, Outcome.MISSING_TOTAL) and each.severity is Severity.BLOCK
    ]


def operands(result: Result) -> list[tuple[str, str]]:
    return [(str(part.row), str(part.value)) for part in (result.total, *result.parts)]


def test_fy2010_water_fails_three_checks_on_two_cells() -> None:
    results = checked(page(77)).report.results
    own = str(category_total("locally_generated_non_tax"))
    failed = {
        (each.key.check_id, str(each.key.row), each.key.column): each
        for each in results
        if each.severity is Severity.BLOCK and each.outcome is not Outcome.PASS
    }
    assert {key: (each.outcome, each.residual) for key, each in failed.items()} == {
        ("sections_add_up", own, "increase"): (Outcome.FAIL, WITNESS_FEES),
        ("increase_is_actual_less_prior", own, "increase"): (Outcome.FAIL, WITNESS_FEES),
        ("increase_is_actual_less_prior", str(GRAND), "increase"): (Outcome.FAIL, WITNESS_FEES),
    }
    of = "category=locally_generated_non_tax|department=phl_dept_{}"
    assert operands(failed["sections_add_up", own, "increase"]) == [
        (own, "31838826.21"),
        (
            of.format("office_of_innovation_and_technology|label=witness and jury fees"),
            "1427.00",
        ),
        (of.format("fleet_management|label=sale of vehicles and equipment"), "20407.84"),
        (of.format("licenses_and_inspections|label=miscellaneous charges"), "429.06"),
        (of.format("water|line=subtotal"), "5278555.63"),
        (of.format("revenue|line=subtotal"), "35798901.55"),
        (of.format("procurement|label=sale of vehicles and equipment"), "-36247.39"),
        (of.format("city_treasurer|label=interest and earnings income"), "-9223220.48"),
    ]
    assert operands(failed["increase_is_actual_less_prior", own, "increase"]) == [
        (own, "31838826.21"),
        (own, "516378370.55"),
        (own, "484538117.34"),
    ]
    assert operands(failed["increase_is_actual_less_prior", str(GRAND), "increase"]) == [
        (str(GRAND), "3266306.10"),
        (str(GRAND), "546743438.11"),
        (str(GRAND), "543475705.01"),
    ]
    passed = [each.key.check_id for each in results if each.outcome is Outcome.PASS]
    assert (passed.count("sections_add_up"), passed.count("increase_is_actual_less_prior")) == (
        6 * len(MONEY) - 1,
        33 - 2,
    )


def test_the_bold_lines_of_fy2010_water_are_headings_above_their_rows() -> None:
    of = table(77)
    bold = {word.ref for word in page(77).words if word.bold}
    headings = [row for row in of.rows if set(row.label_words) & bold]
    assert [(str(row.key), row.kind) for row in headings] == [
        (f"category={category}", RowKind.HEADING) for category in CATEGORIES
    ]
    rows = list(of.rows)
    for heading in headings:
        below = rows[rows.index(heading) + 1]
        assert dict(below.key.parts)["category"] == dict(heading.key.parts)["category"]
    above = rows[rows.index(headings[1]) - 1]
    assert above.key == category_total(CATEGORIES[0])


def test_the_grand_total_of_fy2010_water_adds_its_three_category_totals() -> None:
    assert child_keys(table(77)) == [str(category_total(category)) for category in CATEGORIES]


def less(row: Row, taken: Row) -> Row:
    cells = tuple(
        replace(cell, printed=cell.printed - other.printed)
        if isinstance(cell, Amount) and isinstance(other, Amount)
        else cell
        for cell, other in zip(row.cells, taken.cells, strict=True)
    )
    return replace(row, cells=cells)


def test_a_dropped_category_fails_though_the_values_add_up() -> None:
    of = table(77)
    three = [str(category_total(category)) for category in CATEGORIES]
    dropped = of.row(category_total("revenue_from_other_governments"))
    grand = of.row(GRAND)
    assert dropped is not None and grand is not None
    without = {row.key for row in of.children(dropped.key)} | {dropped.key}
    left = tuple(
        less(grand, dropped) if row.key == GRAND else row
        for row in of.rows
        if row.key not in without
    )
    lacking = replace(of, rows=left)
    checks = entry(REVENUES).checks_for(of.era, FY2010.period)
    sums = {
        each.key.column: each.outcome
        for each in run_checks([lacking], [checks]).results
        if (each.key.check_id, each.key.row) == ("sections_add_up", GRAND)
    }
    assert sums == dict.fromkeys(MONEY, Outcome.PASS)
    assert child_keys(of) == three
    assert child_keys(lacking) == [three[0], three[2]] != three


LABELED = (
    "page",
    "label",
    "original",
    "final",
    "actual",
    "percent",
    "prior_actual",
    "increase",
    "kind",
    "key",
    "parent",
)


@pytest.mark.parametrize("numbers", [(16,), (22, 23), (77,)])
def test_a_page_is_read_as_it_is_labeled(numbers: tuple[int, ...]) -> None:
    of = table(*numbers)
    totals_printed_here = {str(row.key) for row in of.rows}
    held = [
        (*line, parent if parent in totals_printed_here else "")
        for *line, parent in (
            tuple(line[field] for field in LABELED)
            for line in evidence(f"labeled/{REVENUES}.tsv")
            if int(line["page"]) in numbers
        )
    ]
    assert [
        (
            str(row.page),
            row.label.printed,
            *map(text, row.cells),
            row.kind.value,
            str(row.key),
            "" if row.parent is None else str(row.parent),
        )
        for row in of.rows
    ] == held


@pytest.mark.parametrize(
    ("number", "budgets"),
    [
        (77, ("Original Fiscal 2010 Budget Estimate", "Final Fiscal 2010 Budget Estimate")),
        (82, ("Fiscal 2010 Budget Estimate", "Fiscal 2010 Budget Estimate")),
    ],
)
def test_every_caption_names_its_period(number: int, budgets: tuple[str, str]) -> None:
    of = table(number)
    assert [(column.name, column.caption) for column in of.columns] == [
        ("original", budgets[0]),
        ("final", budgets[1]),
        ("actual", "Fiscal 2010 Actual"),
        ("percent", "Percent of Final Budget Collected"),
        ("prior_actual", "Fiscal 2009 Actual"),
        ("increase", "Increase (Decrease)"),
    ]


@pytest.mark.parametrize(
    ("number", "change"),
    [
        pytest.param(77, lambda of: word_changed(of, "2009", "2008", 1), id="the_prior_year"),
        pytest.param(77, lambda of: word_changed(of, "2010", "2011", 1), id="a_budget"),
        pytest.param(82, lambda of: word_changed(of, "2009", "2010", 1), id="two_of_one_year"),
    ],
)
def test_a_caption_of_another_year_blocks(number: int, change: Callable[[Page], Page]) -> None:
    assert codes_of(parsed(page(number))) == []
    assert codes_of(parsed(change(page(number)))) == ["heading_mismatch"]


def test_the_schedule_names_the_table_and_the_title_does_not() -> None:
    retitled = word_changed(page(77), "Revenue", "Obligations")
    assert lines_of(parsed(retitled).tables[0]) == lines_of(table(77))
    assert parsed(word_changed(page(77), "I-O-1", "I-O-2")).tables == ()


def test_the_two_budgets_bind_by_the_word_over_each_and_not_by_their_order() -> None:
    swapped = word_changed(word_changed(page(77), "Original", "Final"), "Final", "Original", 1)
    assert codes_of(parsed(swapped)) == ["columns_out_of_order"]


def test_a_dash_is_zero_in_a_money_column_and_no_value_in_the_percent() -> None:
    row = table(77).row(
        RowKey.of(
            category="locally_generated_non_tax",
            department="phl_dept_office_of_innovation_and_technology",
            label="witness and jury fees",
        )
    )
    assert row is not None
    zero, empty = DashMeaning.ZERO, DashMeaning.NO_VALUE
    assert [cell.meaning if isinstance(cell, Dash) else text(cell) for cell in row.cells] == [
        zero,
        zero,
        "1,427.00",
        empty,
        zero,
        "1,427.00",
    ]


def test_each_unnamed_total_is_its_departments_or_its_categorys() -> None:
    def unnamed(number: int) -> list[tuple[str, RowKind, str, int]]:
        of = table(number)
        return [
            (str(row.key), row.kind, str(row.parent), len(of.children(row.key)))
            for row in lines_of(of)
            if row.label.printed == ""
        ]

    own, governments = (category_total(category) for category in CATEGORIES[:2])
    assert unnamed(62) == [
        (str(own), RowKind.TOTAL, str(GRAND), 3),
        (str(governments), RowKind.TOTAL, str(GRAND), 6),
    ]
    records = "category=locally_generated_non_tax|department=phl_dept_records|line=subtotal"
    assert unnamed(69) == [(records, RowKind.SUBTOTAL, str(GRAND), 2)]


def warnings(*numbers: int) -> list[tuple[int | None, str, str]]:
    """Return what warns on pages of a statement that do not hold its grand total."""
    result = parsed(*map(page, numbers)).result
    assert isinstance(result, Parsed), result
    warned = [each for each in result.findings if each.severity is Severity.WARN]
    assert [each.code for each in result.findings if each not in warned] == ["no_grand_total"]
    return [(each.page, each.code, each.message) for each in warned]


def test_a_category_printed_again_opens_nothing_on_the_pages_of_the_grants_fund() -> None:
    again = "{!r} is printed again and opens nothing"
    own, governments = "Locally Generated Non-Tax Revenue:", "Revenue from Other Governments:"
    assert sorted(warnings(51, 52, 53)) == [
        (52, "continued_heading", again.format(own)),
        (52, "continued_heading", again.format(governments)),
        (53, "continued_heading", again.format(own)),
        (53, "continued_heading", again.format(governments)),
        (53, "stray_word", "'-' is the one value beside a heading"),
    ]
    of = table(51, 52, 53)
    later = [row for row in of.rows if row.page > 51]
    assert {dict(row.key.parts)["category"] for row in later} == {"revenue_from_other_governments"}


def test_page_51_reads_27_departments_and_leaves_out_the_line_it_does_not_show() -> None:
    document = parsed(page(51))
    assert isinstance(document.result, Parsed)
    assert document.result.used == {"supplemental_2010_06_30_leaked_line"}
    (of,) = document.tables
    departments = of.children(category_total("locally_generated_non_tax"))
    assert len(departments) == 27
    for row in departments:
        assert row.kind is RowKind.ITEM
        assert [name for name, _ in row.key.parts] == ["category", "department"]


def test_a_heading_needs_no_colon_and_may_print_a_lone_dash() -> None:
    headings = [
        (row.label.printed, row.key.parts[1][1])
        for row in table(53).rows
        if row.kind is RowKind.HEADING and not row.label.printed.endswith(":")
    ]
    assert headings == [
        ("Fleet Management", "phl_dept_fleet_management"),
        (
            "Mayor's Office of Transporatation",
            "phl_dept_mayors_office_of_transportation_and_utilities",
        ),
        ("Mayor's Office- Mural Arts", "phl_dept_mural_arts_program"),
    ]


def test_each_wrapped_label_of_page_23_is_one_row() -> None:
    assert [(at, message) for at, code, message in warnings(22, 23) if code == "joined_label"] == [
        (23, f"{upper!r} wraps onto {lower!r}")
        for upper, lower in (
            ("Excess Interest Earnings on Sinking", "Fund Reserve"),
            (
                "Services Performed and Costs Borne by the General Fund and Payment",
                "in Lieu of Taxes",
            ),
            ("Services Performed and Costs Borne", "by the General Fund and Payment"),
            ("Services Performed and Costs Borne", "by the General Fund"),
            ("Services Performed and Costs Borne", "by the General Fund"),
            ("Total Revenue from", "Other Governments"),
        )
    ]


@pytest.mark.parametrize(
    ("number", "old", "new", "code"),
    [
        pytest.param(77, "Procurement:", "Procurator:", "unknown_department", id="a_department"),
        pytest.param(77, "Operating", "Operated", "unknown_fund", id="a_fund"),
        pytest.param(16, "Business", "Bizness", "unknown_row", id="a_tax"),
    ],
)
def test_a_name_that_the_registry_or_the_grammar_lacks_blocks(
    number: int, old: str, new: str, code: str
) -> None:
    assert code in codes_of(parsed(word_changed(page(number), old, new)))


@pytest.mark.enable_socket
def test_every_grand_total_adds_its_category_totals() -> None:
    of = statements(report())["phl_fund_general"]
    assert of.pages == tuple(range(16, 25))
    assert child_keys(of) == [str(category_total(each)) for each in ("taxes", *CATEGORIES)]
