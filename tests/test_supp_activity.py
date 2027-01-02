from collections.abc import Iterator, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from tests.supp_captions import Captions, printed_captions
from tests.supp_labels import as_read, labeled
from tests.supp_tables import (
    ACTIVITY_SUMMARY,
    AGENCY_CLASSES,
    FUND_CLASSES,
    REPORTS,
    REVENUE_SUMMARY,
    REVENUES,
    SOURCES,
    checked,
    page,
    parsed,
    report,
    statements,
    table,
)
from tests.test_bib_fund_summary import text, word_changed
from tests.test_supp_names import released

from checkedtables.cells import Amount
from checkedtables.checks.engine import Outcome
from checkedtables.table import Row, RowKey, RowKind, Severity, Table
from checkedtables.words import Page
from datadesk.core.context import Failed, Parsed

TOTAL = RowKey.of(line="total")
SEVEN = [
    "original",
    "final",
    "encumbrances",
    "expenditures",
    "obligations",
    "unencumbered",
    "percent",
]
SIX = [name for name in SEVEN if name != "expenditures"]
NINE = [*SEVEN[:3], "famis", "adjustments", *SEVEN[3:]]
GRANTS, WATER = "phl_fund_grants_revenue", "phl_fund_water"


@pytest.mark.parametrize(
    ("name", "year", "fund", "numbers", "era", "columns"),
    [
        (FUND_CLASSES, 2007, "phl_fund_car_rental_tax", (52,), "seven", SEVEN),
        (FUND_CLASSES, 2021, GRANTS, (52,), "seven", SEVEN),
        (FUND_CLASSES, 2017, WATER, (77,), "seven", SEVEN),
        (AGENCY_CLASSES, 2007, "phl_fund_car_rental_tax", (52,), "seven", SEVEN),
        (AGENCY_CLASSES, 2018, GRANTS, (53,), "six", SIX),
        (AGENCY_CLASSES, 2019, "phl_fund_aviation", (81, 82), "seven", SEVEN),
        (AGENCY_CLASSES, 2021, WATER, (75, 76), "nine", NINE),
        (AGENCY_CLASSES, 2021, GRANTS, (56,), "seven", SEVEN),
    ],
)
def test_a_statement_is_read_as_it_is_labeled(
    name: str, year: int, fund: str, numbers: tuple[int, ...], era: str, columns: list[str]
) -> None:
    of = table(*numbers, year=year, of=name)
    assert (str(of.id), of.era) == (f"{name}|fund={fund}", era)
    assert [each.name for each in of.columns] == columns
    lines = labeled(name, year, fund, numbers)
    assert as_read(of) == lines
    assert {int(line["page"]) for line in lines} == {*numbers}


def child_keys(of: Table, total: RowKey) -> list[str]:
    return [str(row.key) for row in of.children(total)]


def rows_of(of: Table, agency: str) -> list[tuple[str, str, str]]:
    """Return the printed label, the key and the final appropriation of an agency's rows."""
    return [
        (row.label.printed, str(row.key).removeprefix(f"agency={agency}|"), text(row.cells[1]))
        for row in of.rows
        if dict(row.key.parts).get("agency") == agency
    ]


def codes(document: Parsed, *skipped: str) -> list[str]:
    return [each.code for each in document.findings if each.code not in skipped]


def read(*pages: Page, of: str = AGENCY_CLASSES) -> tuple[Table, Parsed]:
    result = parsed(*pages, of=of).result
    assert isinstance(result, Parsed)
    (only,) = result.tables
    return only, result


def failures(*pages: Page, of: str = AGENCY_CLASSES) -> dict[tuple[str, str], str]:
    """Return the key, the column and the residual or outcome of each exact check that fails."""
    return {
        (str(each.key.row), str(each.key.column)): str(each.residual or each.outcome)
        for each in checked(*pages, of=of).report.results
        if each.severity is Severity.BLOCK and each.outcome is not Outcome.PASS
    }


def test_the_total_of_the_grants_fund_of_fy2021_adds_its_classes() -> None:
    assert child_keys(table(52, year=2021, of=FUND_CLASSES), TOTAL) == [
        f"class=phl_class_{name}"
        for name in (
            "personal_services",
            "pension_contributions",
            "other_employee_benefits",
            "purchase_of_services",
            "materials_supplies",
            "equipment",
            "contributions_indemnities_taxes",
            "payments_to_other_funds",
            "advances_miscellaneous_payments",
        )
    ]


def test_the_total_of_the_water_fund_of_fy2021_adds_its_agencies() -> None:
    of = table(75, 76, year=2021, of=AGENCY_CLASSES)
    assert child_keys(of, TOTAL) == [
        "agency=phl_dept_office_of_innovation_and_technology|line=subtotal",
        "agency=phl_dept_managing_directors_office|line=subtotal",
        "agency=phl_dept_public_property|line=subtotal",
        "agency=phl_dept_fleet_management|line=subtotal",
        "agency=phl_dept_water|line=subtotal",
        "agency=phl_dept_finance|line=subtotal",
        "agency=phl_dept_revenue|line=subtotal",
        "agency=phl_dept_sinking_fund_commission|line=subtotal",
        "agency=phl_dept_procurement|line=subtotal",
        "agency=phl_dept_law|line=subtotal",
        "agency=phl_dept_office_of_sustainability|line=subtotal",
        "agency=phl_dept_water_sewer_and_stormwater_rate_board|line=subtotal",
    ]


def test_the_total_of_finance_adds_its_office_and_its_fringe_benefits() -> None:
    of = table(81, 82, year=2019, of=AGENCY_CLASSES)
    finance = RowKey.of(agency="phl_dept_finance", line="subtotal")
    office, fringe = (
        RowKey.of(agency="phl_dept_finance", unit=unit, line="subtotal")
        for unit in ("office_of_the_director_of_finance", "fringe_benefits")
    )
    assert child_keys(of, finance) == [str(office), str(fringe)]
    units = [dict(row.key.parts)["unit"] for row in of.children(fringe)]
    assert [*dict.fromkeys(units)] == [
        "provision_for_pension_payments",
        "employees_welfare_plan",
        "employees_disability_benefits_and_workers_compensation_payments",
        "social_security_payments",
        "unemployment_compensation",
    ]


def test_an_amount_that_changes_fails_its_row_and_each_sum_over_it() -> None:
    changed = word_changed(page(75, 2021), "3,047,590.37", "3,047,591.37")
    water = "agency=phl_dept_water"
    row = f"{water}|class=phl_class_contributions_indemnities_taxes"
    before = failures(page(75, 2021), page(76, 2021))
    after = failures(changed, page(76, 2021))
    assert {key: each for key, each in after.items() if key not in before} == {
        (row, "unencumbered"): "-1.00",
        (f"{water}|line=subtotal", "final"): "-1.00",
    }


# SUPOP-Q105, FY2021 page 56.
def test_a_class_with_no_label_is_a_child_of_its_agencys_total() -> None:
    of, court = table(56, year=2021, of=AGENCY_CLASSES), "phl_dept_first_judicial_district"
    *_, last, total = rows_of(of, court)
    assert (last, total) == (
        ("", "line=unlabeled", "5,622,507.00"),
        ("", "line=subtotal", "57,295,102.00"),
    )
    assert child_keys(of, RowKey.of(agency=court, line="subtotal"))[-1] == (
        f"agency={court}|line=unlabeled"
    )


# SUPOP-Q111, FY2015 page 79.
def test_a_total_that_prints_the_name_of_a_class_is_its_agencys_total() -> None:
    transport = "phl_dept_mayors_office_of_transportation_and_utilities"
    assert rows_of(table(79, year=2015, of=AGENCY_CLASSES), transport) == [
        ("Mayor's Office of Transportation:", f"agency={transport}", ""),
        ("100 Personal Services", "class=phl_class_personal_services", "230,886.00"),
        ("200 Purchase of Services", "class=phl_class_purchase_of_services", "-"),
        ("100 Personal Services", "line=subtotal", "230,886.00"),
    ]


# SUPOP-Q110 and SUPOP-Q106, FY2003 page 45.
def test_the_finance_office_of_the_grants_fund_has_the_finance_department_over_it() -> None:
    of, result = read(page(45, 2003))
    finance, office = "phl_dept_finance", "office_of_the_director_of_finance"
    assert rows_of(of, finance)[:2] == [
        ("Director of Finance:", f"agency={finance}", ""),
        ("Office of Director of Finance:", f"unit={office}", ""),
    ]
    assert child_keys(of, RowKey.of(agency=finance, line="subtotal")) == [
        f"agency={finance}|line=subtotal|unit={office}",
        f"agency={finance}|class=phl_class_advances_miscellaneous_payments"
        "|unit=provision_for_other_grants",
    ]
    assert codes(result, "joined_label") == ["no_grand_total", "unprinted_heading"]
    errors = [str(row.key) for row in of.rows if text(row.cells[-1]) == "ERR"]
    assert errors == ["agency=phl_dept_prisons|class=phl_class_equipment"]


# SUPOP-Q103, SUPOP-Q107 and SUPOP-Q108, FY2016 page 55.
def test_an_x_is_the_label_of_a_total_and_its_dashes_are_no_value() -> None:
    of, result = read(page(55, 2016))
    assert rows_of(of, "phl_dept_prisons")[1:] == [
        ("200 Purchase of Services", "class=phl_class_purchase_of_services", "30,000.00"),
        ("x", "line=subtotal", "30,000.00"),
    ]
    assert codes(result) == ["no_grand_total", "stray_word"]
    assert failures(page(55, 2016)) == {}


# SUPOP-Q107, FY2017 page 77.
def test_a_dash_between_two_classes_is_no_row() -> None:
    of, result = read(page(77, 2017), of=FUND_CLASSES)
    assert [row.label.printed for row in of.rows if not row.label.printed] == []
    assert codes(result, "joined_label") == ["stray_word"] * 8


# SUPOP-Q107, FY2010 page 80.
def test_a_dash_after_an_amount_is_the_next_columns_where_that_prints_nothing() -> None:
    of, _ = read(page(80))
    procurement = "agency=phl_dept_procurement|class=phl_class_personal_services"
    (row,) = (row for row in of.rows if str(row.key) == procurement)
    assert [text(cell) for cell in row.cells[:5]] == [
        "69,028.00",
        "69,028.00",
        "-",
        "69,028.00",
        "69,028.00",
    ]


# SUPOP-Q102, FY2012 page 55. The 7 is a digit of the page's folio.
def test_a_digit_of_the_folio_is_no_part_of_a_class() -> None:
    of = table(55, year=2012, of=FUND_CLASSES)
    assert "800 Payments to Other Funds" in [row.label.printed for row in of.rows]


# SUPOP-Q104 and SUPOP-Q07, FY2020 pages 44 and 45.
def test_a_class_and_an_agency_with_no_name_take_their_ids() -> None:
    health = "phl_dept_office_of_behavioral_health_and_intellectual_dis"
    of_fund = table(44, year=2020, of=FUND_CLASSES)
    of_agency = table(45, year=2020, of=AGENCY_CLASSES)
    classes = [(row.label.printed, str(row.key)) for row in of_fund.children(TOTAL)]
    assert classes[0] == ("100", "class=phl_class_personal_services")
    assert classes[2] == ("300", "class=phl_class_materials_supplies")
    assert [(row.label.printed, str(row.key)) for row in of_agency.children(TOTAL)] == [
        (label, f"agency={health}|{key}") for label, key in classes
    ]


# SUPOP-Q101, FY2004 page 29.
def test_a_mark_after_an_amount_is_kept_beside_it() -> None:
    of = table(29, year=2004, of=AGENCY_CLASSES)
    marked = [
        (str(row.key), cell.text, cell.printed)
        for row in of.rows
        for cell in row.cells
        if isinstance(cell, Amount) and cell.marks
    ]
    assert marked == [
        (
            "agency=phl_dept_city_representative|class=phl_class_materials_supplies",
            "86,569.00***",
            Decimal(86569),
        )
    ]


@pytest.mark.parametrize(
    ("name", "year", "numbers", "budget", "others"),
    [
        (FUND_CLASSES, 2021, (63,), "{} Appropriations", ["Expenditures"]),
        (FUND_CLASSES, 2012, (77,), "{} Appropriations", ["Expenditures(1)"]),
        (FUND_CLASSES, 2007, (52,), "{} Fiscal 2007 Appropriations", ["Expenditures"]),
        (
            AGENCY_CLASSES,
            2021,
            (75, 76),
            "{} Fiscal 2021 Appropriations",
            ["Expenditures (1)"],
        ),
        (FUND_CLASSES, 2018, (46,), "{} Appropriations", ["Expenditures"]),
        (FUND_CLASSES, 2021, (79,), "{} Fiscal 2021 Appropriations", ["Expenditures (1)"]),
    ],
)
def test_the_captions_of_a_page_are_over_cells_of_its_year(
    name: str, year: int, numbers: tuple[int, ...], budget: str, others: list[str]
) -> None:
    edition = checked(*(page(number, year) for number in numbers), of=name)
    cells = list(released(edition))
    assert list(dict.fromkeys(cell.caption_printed for cell in cells)) == [
        budget.format("Original"),
        budget.format("Final"),
        "Encumbrances",
        *others,
        "Total Obligations",
        "Unencumbered Balance of Appropriations",
        "Percent of Total Obligations to Appropriations",
    ]
    assert {(cell.value_year, cell.period_end) for cell in cells} == {(year, date(year, 6, 30))}


# SUPOP-Q57, FY2021 page 75: "Adjs" stands over the lane of the expenditures.
def test_a_caption_wider_than_its_lane_keeps_its_words() -> None:
    of = table(75, 76, year=2021, of=AGENCY_CLASSES)
    assert [(each.name, each.caption) for each in of.columns[3:6]] == [
        ("famis", "FAMIS"),
        ("adjustments", "Fd BAL/AP Adjs"),
        ("expenditures", "Expenditures (1)"),
    ]


@pytest.mark.parametrize(
    ("name", "number", "year"),
    [
        (REVENUES, 73, 2010),
        (REVENUES, 82, 2010),
        (SOURCES, 15, 2010),
        (REVENUE_SUMMARY, 11, 2025),
        (ACTIVITY_SUMMARY, 12, 2020),
        (FUND_CLASSES, 63, 2021),
    ],
)
def test_a_page_in_another_unit_blocks(name: str, number: int, year: int) -> None:
    changed = word_changed(page(number, year), "USD)", "Thousands)")
    result = parsed(changed, of=name).result
    assert isinstance(result, Failed)
    assert [(each.severity, each.code, each.page) for each in result.findings] == [
        (Severity.BLOCK, "heading_mismatch", number)
    ]


# FY2021 page 63 prints 0.00 as the obligations of 7,000,000.00 spent, and again in its total.
def test_an_obligation_that_leaves_out_its_expenditure_fails_with_the_total() -> None:
    assert failures(page(63, 2021), of=FUND_CLASSES) == {
        ("class=phl_class_purchase_of_services", "obligations"): "-7000000.00",
        ("line=total", "obligations"): "-7000000.00",
    }


# FY2012 page 77 prints a dash for both percents, beside budgets of 136,000.00.
def test_a_statement_whose_every_percent_is_a_dash_beside_a_budget_blocks() -> None:
    findings = checked(page(77, 2012), of=FUND_CLASSES).gate.findings
    missing = [each for each in findings if each.code == "check_all_missing"]
    assert [(each.severity, each.subject.split(":")[-1]) for each in missing] == [
        (Severity.BLOCK, "percent_obligated")
    ]


# SUPOP-Q28, FY2022 page 25.
def test_a_dash_for_a_total_over_an_amount_is_a_missing_total() -> None:
    community = "agency=phl_dept_mayors_office_of_community_empowerment_and_oppo|line=subtotal"
    assert failures(page(25, 2022)) == {
        (community, "encumbrances"): "missing_total",
        (community, "obligations"): "missing_operand",
    }


# SUPOP-Q114, FY2010 page 32.
def test_an_agency_printed_twice_is_numbered() -> None:
    of, zoning = table(32, of=AGENCY_CLASSES), "phl_dept_zoning_code_commission"
    assert rows_of(of, zoning) == [
        ("Zoning Code Commission:", "occurrence=1", ""),
        ("100 Personal Services", "class=phl_class_personal_services|occurrence=1", "130,000.00"),
        (
            "200 Purchase of Services",
            "class=phl_class_purchase_of_services|occurrence=1",
            "365,000.00",
        ),
        ("300 Materials & Supplies", "class=phl_class_materials_supplies", "5,000.00"),
        ("", "line=subtotal|occurrence=1", "500,000.00"),
        ("Zoning Code Commission:", "occurrence=2", ""),
        ("100 Personal Services", "class=phl_class_personal_services|occurrence=2", "194,946.70"),
        (
            "200 Purchase of Services",
            "class=phl_class_purchase_of_services|occurrence=2",
            "323,800.00",
        ),
        (
            "500 Contrib,Indemnities & Refund",
            "class=phl_class_contributions_indemnities_taxes",
            "3,430,688.00",
        ),
        ("", "line=subtotal|occurrence=2", "3,949,434.70"),
    ]


# SUPOP-Q114, FY2016 pages 83 and 84.
# SUPOP-Q110, FY2012 page 58, which prints no "Provision for Other Grants:".
def test_the_finance_office_of_the_grants_fund_is_a_unit_where_it_stands_alone() -> None:
    finance = [
        row for row in table(58, year=2012, of=AGENCY_CLASSES).rows if "finance" in str(row.key)
    ]
    unit = "unit=office_of_the_director_of_finance"
    assert [(row.label.printed, str(row.key), text(row.cells[1])) for row in finance] == [
        ("Director of Finance:", "agency=phl_dept_finance", ""),
        ("Office of Director of Finance:", f"agency=phl_dept_finance|{unit}", ""),
        (
            "900 Advances and Other Miscellaneous Payments",
            f"agency=phl_dept_finance|class=phl_class_advances_miscellaneous_payments|{unit}",
            "79,600,620.00",
        ),
        ("", "agency=phl_dept_finance|line=subtotal", "79,600,620.00"),
    ]


def test_the_debt_service_of_an_agency_printed_twice_has_keys_of_its_own() -> None:
    of, finance = table(83, 84, year=2016, of=AGENCY_CLASSES), "phl_dept_finance"
    whole, debt = RowKey.of(agency=finance), f"agency={finance}|class_group=700 debt service"
    assert [
        (row.page, row.label.printed, str(row.key), text(row.cells[1]))
        for row in of.rows
        if row.key == whole or (row.page == 84 and dict(row.key.parts).get("agency") == finance)
    ] == [
        (83, "Director of Finance:", str(whole), ""),
        (84, "", f"agency={finance}|line=subtotal", "62,534,884.81"),
        (84, "Director of Finance:", debt, ""),
        (
            84,
            "700 Debt Service - Principal",
            f"agency={finance}|class=phl_class_debt_service_principal|class_group=700 debt service",
            "60,215,000.00",
        ),
        (
            84,
            "700 Debt Service - Interest",
            f"agency={finance}|class=phl_class_debt_service_interest|class_group=700 debt service",
            "63,190,128.00",
        ),
        (
            84,
            "700 Short-Term Interest",
            f"agency={finance}|class=phl_class_short_term_interest|class_group=700 debt service",
            "100,000.00",
        ),
        (84, "", f"{debt}|line=subtotal", "123,505,128.00"),
    ]
    subtotal = RowKey.of(agency=finance, class_group="700 debt service", line="subtotal")
    assert len(child_keys(of, subtotal)) == 3
    assert [key for key in child_keys(of, TOTAL) if finance in key] == [
        f"agency={finance}|line=subtotal",
        str(subtotal),
    ]


def test_a_second_block_with_another_class_keeps_its_number() -> None:
    changed = word_changed(page(84, 2016), "700", "800")
    of, _ = read(page(83, 2016), changed)
    finance = [row for row in of.rows if dict(row.key.parts).get("agency") == "phl_dept_finance"]
    headings = [str(row.key) for row in finance if row.label.printed == "Director of Finance:"]
    assert headings == [f"agency=phl_dept_finance|occurrence={number}" for number in (1, 2)]


# SUPOP-Q115, FY2021 page 75.
def test_the_two_lines_of_a_class_are_one_row_with_the_amounts_of_either() -> None:
    of = table(75, 76, year=2021, of=AGENCY_CLASSES)
    row = next(
        row
        for row in of.rows
        if str(row.key) == "agency=phl_dept_water|class=phl_class_contributions_indemnities_taxes"
    )
    assert row.label.printed == "500 Contributions, Indemnities & Taxes"
    assert [text(row.cells[at]) for at in (1, 7, 8)] == ["3,047,590.37", "10,000.00", "0.00"]


# FY2010 page 26 and FY2003 page 38.
def test_the_one_total_under_an_office_or_a_fund_is_of_all_it_holds() -> None:
    mayor = RowKey.of(agency="phl_dept_mayors_office", line="subtotal")
    of = table(26, of=AGENCY_CLASSES)
    assert [dict(row.key.parts)["unit"] for row in of.children(mayor)] == [
        "office_of_the_mayor"
    ] * 5
    health = table(38, year=2003, of=AGENCY_CLASSES)
    assert [(row.label.printed, row.kind, str(row.key)) for row in health.rows[-1:]] == [
        ("", RowKind.TOTAL, "line=total")
    ]
    assert child_keys(health, TOTAL) == [
        f"agency=phl_dept_public_health|class=phl_class_{name}"
        for name in ("purchase_of_services", "equipment", "payments_to_other_funds")
    ]


def test_a_blank_cell_of_a_total_with_no_label_is_released_with_the_box_of_its_line() -> None:
    of = page(45, 2003)
    (percent,) = (word for word in of.words if word.text == "78.60")
    blanked = replace(of, words=tuple(word for word in of.words if word is not percent))
    (shown,) = (
        row
        for row in released(checked(blanked, of=AGENCY_CLASSES))
        if (row.row_key, row.column) == ("agency=phl_dept_human_services|line=subtotal", "percent")
    )
    _, top, _, bottom = map(float, shown.box.split(","))
    assert shown.printed is None
    assert (top, bottom) == pytest.approx((percent.box.top, percent.box.bottom), abs=0.5)


def test_a_page_with_no_line_of_totals_is_read_to_its_end() -> None:
    of, result = read(page(75, 2021))
    assert of.rows[-1].label.printed == "Department Total"
    assert codes(result, "joined_label", "stray_word") == ["no_grand_total"]


def test_an_unknown_agency_blocks() -> None:
    changed = word_changed(page(56, 2021), "Commissioners:", "Commodores:")
    _, result = read(changed)
    found = [each for each in result.findings if each.severity is Severity.BLOCK]
    assert [each.code for each in found] == ["unknown_department"]


def test_a_year_of_another_report_blocks_unless_a_note_names_it() -> None:
    _, result = read(page(52, 2021), of=FUND_CLASSES)
    assert codes(result, "joined_label") == []
    assert result.used == {"supplemental_2021_06_30_grants_year"}
    changed = word_changed(page(52, 2021), "2020", "2019")
    _, result = read(changed, of=FUND_CLASSES)
    assert codes(result, "joined_label") == ["heading_mismatch"]


def paths(of: Table) -> Iterator[list[str]]:
    """Yield the keys from each row of amounts up to the top of its statement."""
    parents = {row.key: row.parent for row in of.rows}
    for row in of.rows:
        if row.kind in (RowKind.ITEM, RowKind.SUBTOTAL):
            key, path = row.parent, []
            while key is not None:
                path.append(str(key))
                key = parents[key]
            yield path


def expected_children(of: Table) -> list[str]:
    """Return the total under each agency's name, or its classes where it prints no total."""
    agencies: list[list[Row]] = [[]]
    for row in of.rows:
        names = {name for name, _ in row.key.parts}
        # "100 Personal Services:" heads classes, and its key has the parts of an agency's.
        if names <= {"agency", "occurrence", "class_group"} and not row.label.text[:1].isdigit():
            agencies.append([])
        if row.kind in (RowKind.ITEM, RowKind.SUBTOTAL):
            agencies[-1].append(row)
    children: list[Row] = []
    for rows in agencies:
        totals = [
            row
            for row in rows
            if row.kind is RowKind.SUBTOTAL and "unit" not in dict(row.key.parts)
        ]
        children += totals or rows
    return [str(row.key) for row in children]


@pytest.mark.enable_socket
def test_every_grand_total_adds_its_category_totals() -> None:
    for of in REPORTS:
        edition = report(of)
        for fund, own in statements(edition, FUND_CLASSES).items():
            classes = [str(row.key) for row in of_items(own.rows)]
            assert child_keys(own, TOTAL) == classes, (of.id(), fund)
            assert len(classes) == len({*classes})
            assert all(key.startswith("class=phl_class_") for key in classes), (of.id(), fund)
        for fund, own in statements(edition, AGENCY_CLASSES).items():
            assert child_keys(own, TOTAL) == expected_children(own), (of.id(), fund)
            assert {path[-1] for path in paths(own)} == {"line=total"}, (of.id(), fund)


def of_items(rows: Sequence[Row]) -> list[Row]:
    return [row for row in rows if row.kind is RowKind.ITEM]


@pytest.mark.enable_socket
def test_the_agencies_that_a_statement_prints_twice_are_the_ones_listed() -> None:
    twice = {
        (of.period.end.year, fund, dict(row.key.parts)["agency"])
        for of in REPORTS
        for fund, own in statements(report(of), AGENCY_CLASSES).items()
        for row in own.rows
        if "occurrence" in dict(row.key.parts)
    }
    assert twice == {
        (2009, "phl_fund_acute_care_hospital", "phl_dept_public_health"),
        (2010, "phl_fund_general", "phl_dept_zoning_code_commission"),
    }


@pytest.mark.enable_socket
def test_every_caption_names_its_period() -> None:
    budgets = ("Fiscal {} Appropriations", "Appropriations")
    printed = {
        **{
            column: {f"{name} {each}{note}" for each in budgets for note in ("", " (1)")}
            for column, name in (("original", "Original"), ("final", "Final"))
        },
        "encumbrances": {"Encumbrances"},
        "expenditures": {f"Expenditures{note}" for note in ("", " (1)", "(1)", " (2)")},
        "obligations": {"Total Obligations"},
        "unencumbered": {"Unencumbered Balance of Appropriations"},
        "percent": {"Percent of Total Obligations to Appropriations"},
    }
    of_agencies = {
        # SUPOP-Q121: pages 23 to 30 of FY2007 print the "A".
        "original": {"Original Fiscal {} AppropriationsA"},
        "famis": {"FAMIS"},
        "adjustments": {"Fd BAL/AP Adjs"},
    }

    def together(*texts: dict[str, set[str]]) -> dict[str, set[str]]:
        names = {column for each in texts for column in each}
        return {name: set().union(*(each.get(name, set()) for each in texts)) for name in names}

    def budgets_of(*statements: tuple[int, str]) -> set[tuple[int, str, str]]:
        return {(*each, column) for each in statements for column in ("original", "final")}

    liquid_fuels, residual = "phl_fund_county_liquid_fuels", "phl_fund_residual"
    assert printed_captions(FUND_CLASSES) == Captions(
        together(printed, {"expenditures": {"Expenditures(2)"}}),
        {"Appropriation Class"},
        budgets_of((2013, liquid_fuels), (2013, residual), (2015, residual), (2019, liquid_fuels)),
        set(),
    )
    assert printed_captions(AGENCY_CLASSES) == Captions(
        together(printed, of_agencies),
        {"Budget Agency Appropriation Class", "Appropriation Class"},
        budgets_of((2013, residual), (2019, liquid_fuels)),
        {(2019, 82)},
    )
