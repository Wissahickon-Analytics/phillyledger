"""What the pages of the other supplemental reports print that no page of FY2010 does."""

from collections.abc import Mapping
from dataclasses import replace

import pytest
from tests.supp_tables import REVENUES, checked, page, parsed, snapshot_of, table
from tests.test_bib_fund_summary import text, word_changed
from tests.test_supp_names import released
from tests.test_supp_revenues import GRAND, category_total, child_keys, codes_of

from checkedtables.lines import page_lines
from checkedtables.table import Row, RowKey, RowKind, Severity, Table
from checkedtables.words import Document, Page
from datadesk.core.context import Failed, Parsed, ParsedDocument
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.records import RepoRecords

OWN, GOVERNMENTS, FUNDS = (
    "locally_generated_non_tax",
    "revenue_from_other_governments",
    "revenue_from_other_funds",
)


def warned(document: ParsedDocument) -> list[tuple[str, str]]:
    assert isinstance(document.result, Parsed), document.result
    return [
        (each.code, each.message)
        for each in document.result.findings
        if each.severity is Severity.WARN
    ]


def unrecorded(*pages: Page) -> ParsedDocument:
    """Parse pages of one report with none of the records of its file."""
    document = Document(pages[0].doc_sha256, pages)
    job = ParseJob(document.sha256, REVENUES, ())
    held = replace(snapshot_of(pages), records=RepoRecords(()))
    return run_parse_job(job, document, parse_context(job, held))


def row(of: Table, **key: str) -> Row:
    found = of.row(RowKey.of(**key))
    assert found is not None, key
    return found


def cells(of: Table, **key: str) -> tuple[str, ...]:
    return tuple(map(text, row(of, **key).cells))


def under(of: Table, **key: str) -> Mapping[str, tuple[str, ...]]:
    """Return the cells of each row whose key holds these parts, by the row's printed label."""
    return {
        each.label.printed: tuple(map(text, each.cells))
        for each in of.rows
        if set(key.items()) < set(each.key.parts)
    }


def test_the_grants_fund_of_fy2003_reads_its_agencies_and_not_the_summary_in_its_note() -> None:
    # SUPOP-Q91, SUPOP-Q92
    of = table(41, year=2003)
    agencies = of.children(GRAND)
    assert len(agencies) == 29 == len(of.rows) - 1
    assert {tuple(name for name, _ in each.key.parts) for each in agencies} == {("department",)}
    assert cells(of, department="phl_dept_police")[0] == "26,054,980.00"
    assert cells(of, line="total_net_revenue")[2] == "709,969,928.60"
    lines = [line for line in page(41, 2003).words if line.text == "Locally"]
    assert len(lines) == 1


def test_a_label_of_three_lines_is_one_heading_and_one_row() -> None:
    of = table(49, year=2003)
    housing = "phl_dept_office_of_housing_and_community_development"
    assert row(of, category=GOVERNMENTS, department=housing).label.printed == (
        "Mayor - Office of Housing and Community Development:"
    )
    assert cells(
        of,
        category=GOVERNMENTS,
        department=housing,
        source_group="federal",
        label="community development block grant",
    ) == (
        "75,272,400.00",
        "75,479,400.00",
        "49,634,895.09",
        "65.76",
        "53,811,909.21",
        "(4,177,014.12)",
    )
    assert child_keys(of) == [str(category_total(each)) for each in (OWN, GOVERNMENTS)]


def test_fy2006_prints_two_labels_one_line_over_their_values() -> None:
    # SUPOP-Q18
    of = table(19, year=2006)
    state = under(
        of, category=GOVERNMENTS, department="phl_dept_human_services", source_group="state"
    )
    assert state["Title IV-B State Match"][2] == "729,388.00"
    adoption = "Adoption & Foster Care Analysis and Reporting System (AFCARS)"
    assert state[adoption][2] == "2,694,299.60"
    lowered = "{!r} stands one line over its values"
    assert [each for each in warned(parsed(page(19, 2006))) if each[0] == "lowered_label"] == [
        ("lowered_label", lowered.format(adoption)),
        ("lowered_label", lowered.format("Title IV-B State Match")),
    ]


def test_the_lowered_labels_of_fy2017_are_proven_by_the_report_of_the_year_before() -> None:
    # SUPOP-Q18
    parts = {"category": OWN, "department": "phl_dept_parks_and_recreation"}
    before = {each: values[2] for each, values in under(table(17, year=2016), **parts).items()}
    after = {each: values[4] for each, values in under(table(17, year=2017), **parts).items()}
    assert (
        after
        == before
        == {
            "Other Leases": "2,000.00",
            "Rent from Real Land, Buildings & Real Estate": "109,259.32",
            "Reimbursement \u2010 Personal Services": "30,090.58",
            "Other": "1,820,782.10",
            "Recreation Sub \u2010 Total": "1,962,132.00",
        }
    )


def test_a_total_whose_label_wraps_is_its_categorys_total() -> None:
    of = table(21, year=2007)
    assert row(of, category=FUNDS, line="total").label.printed == (
        "Total Revenues from Other Funds of the City"
    )
    assert child_keys(of) == [str(category_total(each)) for each in (GOVERNMENTS, FUNDS)]


@pytest.mark.parametrize(
    ("year", "number", "notes", "captions"),
    [
        (
            2007,
            52,
            {"supplemental_2007_06_30_car_rental_prior_year"},
            ("Fiscal 2007 Actual", "Fiscal 2005 Actual"),
        ),
        (
            2014,
            47,
            {
                "supplemental_2014_06_30_hotel_tax_prior_year",
                "supplemental_2014_06_30_hotel_tax_year",
            },
            ("Fiscal Actual", "Fiscal USD) Actual"),
        ),
    ],
)
def test_a_caption_that_misprints_its_year_blocks_without_its_note(
    year: int, number: int, notes: set[str], captions: tuple[str, str]
) -> None:
    # SUPOP-Q73
    own = page(number, year)
    assert set(codes_of(unrecorded(own))) == {"heading_mismatch"}
    document = parsed(own)
    assert codes_of(document) == []
    assert isinstance(document.result, Parsed)
    assert document.result.used == notes
    printed = {column.name: column.caption for column in document.tables[0].columns}
    assert (printed["actual"], printed["prior_actual"]) == captions


def test_a_dash_with_no_label_is_no_row() -> None:
    assert ("stray_word", "a line of dashes has no label") in warned(parsed(page(17, 2009)))
    of = table(17, year=2009)
    assert cells(of, category="taxes", line="total")[2] == "2,252,817,504.27"
    assert [each.label.printed for each in of.children(category_total("taxes"))] == [
        "Total Real Estate Tax",
        "Total Wage & Earnings Taxes",
        "Total Business Taxes",
        "Total Other Taxes",
    ]


def test_a_source_under_no_department_is_its_categorys() -> None:
    # SUPOP-Q87
    of = table(52, year=2011)
    assert cells(of, category=GOVERNMENTS, label="federal")[1:3] == ("31,510.00", "31,509.74")
    finance = under(of, category=GOVERNMENTS, department="phl_dept_finance")
    assert list(finance) == ["Federal", "State", "Other", "Sub-Total"]


def test_a_label_of_four_lines_is_one_row() -> None:
    of = table(53, year=2011)
    (source,) = of.children(category_total(FUNDS))
    assert source.label.printed == "Office of Housing Recycling Receipts Payables to Grants Fund"
    assert text(source.cells[2]) == "471,407.98"


def test_a_dash_beside_an_amount_is_left_out_of_it() -> None:
    of = table(45, year=2015)
    beside = "a dash stands beside an amount of {!r}"
    assert warned(parsed(page(45, 2015))) == [
        ("stray_word", beside.format("Total Net Revenues")),
        ("stray_word", beside.format("Total Taxes")),
    ]
    assert cells(of, line="total_net_revenue")[:3] == (
        "59,136,000.00",
        "59,136,000.00",
        "57,413,707.50",
    )


def test_a_page_that_repeats_the_page_before_it_is_read_once() -> None:
    # SUPOP-Q49
    pages = page(81, 2015), page(82, 2015)
    document = parsed(*pages)
    assert codes_of(document) == []
    assert ("repeated_page", "it prints page 81 again") in warned(document)
    (of,) = document.tables
    assert of.pages == (81,)
    assert cells(of, line="total_net_revenue") == cells(
        parsed(pages[1]).tables[0], line="total_net_revenue"
    )
    changed = word_changed(pages[1], "Parking", "Parkings")
    assert "duplicate_row" in codes_of(parsed(pages[0], changed))


def test_a_cut_sub_total_is_a_sub_total() -> None:
    # SUPOP-Q82
    of = table(17, year=2016)
    health = row(of, category=OWN, department="phl_dept_public_health", line="subtotal")
    assert health.label.printed == "Public Health Sub \u2010 Tota"
    assert len(of.children(health.key)) == 9


def test_a_label_with_no_line_under_it_is_left_out() -> None:
    document = parsed(page(19, 2017))
    assert ("empty_label", "'Other' prints no value") in warned(document)
    (of,) = document.tables
    revision = {"category": OWN, "department": "phl_dept_board_of_revision_of_taxes"}
    assert {label: values[2] for label, values in under(of, **revision).items()} == {
        "Other Fees & Charges": "2,107.24",
        "Chief Administrative Office": "1,214,422.52",
    }


def test_the_bars_in_the_margin_of_fy2017_are_in_no_label() -> None:
    # SUPOP-Q89
    (of,) = parsed(page(49, 2017), page(50, 2017)).tables
    barred = [each for each in of.rows if each.label.line_no == "||"]
    assert [(each.kind, each.label.text) for each in barred] == [
        (RowKind.HEADING, "Fairmount Park Commission"),
        (RowKind.ITEM, "Federal"),
        (RowKind.ITEM, "Other"),
        (RowKind.SUBTOTAL, "Sub \u2010 Total"),
    ]
    park, property_ = (
        row(of, category=GOVERNMENTS, department=f"phl_dept_{each}", label=label)
        for each, label in (("fairmount_park", "federal"), ("public_property", "other"))
    )
    assert (text(park.cells[2]), text(property_.cells[2])) == ("30,000.00", "13,696.65")


def test_a_department_with_no_heading_is_named_by_its_sub_total() -> None:
    # SUPOP-Q90
    document = parsed(page(21, 2018))
    assert warned(document)[0] == (
        "unprinted_heading",
        "the department of 'Public Health Sub \u2010 Total' prints no heading",
    )
    health = {"category": GOVERNMENTS, "department": "phl_dept_public_health"}
    (of,) = document.tables
    total = row(of, **health, line="subtotal")
    assert len(of.children(total.key)) == 14
    assert of.rows[1].key == RowKey.of(**health)


def test_a_sub_total_with_no_source_over_it_blocks() -> None:
    printed = page(21, 2018)
    sources = {word.ref for line in page_lines(printed).lines[9:25] for word in line.words}
    kept = tuple(word for word in printed.words if word.ref not in sources)
    document = parsed(replace(printed, words=kept))
    assert isinstance(document.result, Parsed | Failed)
    assert [
        (each.severity, each.message)
        for each in document.result.findings
        if each.code == "sub_total_without_sources"
    ] == [(Severity.BLOCK, "'Public Health Sub \u2010 Total' has no source over it")]


def test_a_statement_with_no_grand_total_blocks_unless_its_record_says_so() -> None:
    # SUPOP-Q83
    assert codes_of(parsed(page(62, 2019))) == ["no_grand_total"]
    codes = {each.code for each in checked(page(62, 2019)).gate.findings}
    assert codes == {"statement_missing"}


def test_a_department_left_of_the_heading_over_it_is_a_line_of_its_own() -> None:
    # SUPOP-Q88
    of = table(65, year=2019)
    development = {"category": OWN, "department": "phl_dept_planning_and_development"}
    assert cells(of, **development)[2] == "1,000.00"
    treasurer = under(of, category=OWN, department="phl_dept_city_treasurer")
    assert list(treasurer) == ["Interest Earnings"]


def test_a_category_may_print_its_one_amount_in_whole_dollars_on_its_own_line() -> None:
    # SUPOP-Q85, SUPOP-Q88
    of = table(65, year=2019)
    assert cells(of, category=FUNDS) == (
        "-",
        "19,131,000",
        "29,131,000",
        "152.27",
        "0.00",
        "29,131,000.00",
    )
    assert row(of, category=FUNDS).parent == GRAND


def test_a_label_drawn_under_another_is_not_read() -> None:
    # SUPOP-Q84
    document = parsed(page(19, 2020))
    under_it = "'Board of Revision of Taxes:' lies under {!r}"
    assert [each for each in warned(document) if each[0] == "hidden_label"] == [
        ("hidden_label", under_it.format("Chief Administrative Office")),
        ("hidden_label", under_it.format("Other")),
    ]
    (of,) = document.tables
    office = {
        "category": OWN,
        "department": "phl_dept_office_of_the_chief_administrative_officer",
    }
    assert {label: values[2] for label, values in under(of, **office).items()} == {
        "Alarm License": "2,378,374.18",
        "Litter Fines": "4,034,904.00",
        "False Bulgar Alarms": "1,294,189.73",
        "Other": "60,706.63",
        "": "7,768,174.54",
    }


def test_the_totals_that_fy2020_prints_again_are_left_out_by_their_notes() -> None:
    own = page(23, 2020)
    assert codes_of(unrecorded(own)) == ["unkeyed_row", "unkeyed_row"]
    document = parsed(own)
    assert codes_of(document) == []
    assert isinstance(document.result, Parsed)
    assert document.result.used == {
        "supplemental_2020_06_30_actual_printed_twice",
        "supplemental_2020_06_30_budgets_printed_twice",
    }


def test_a_lone_dash_is_the_value_of_a_line_with_no_line_under_it() -> None:
    of = table(49, year=2021)
    officer = "phl_dept_office_of_the_chief_administrative_officer"
    assert cells(of, category=OWN, department=officer) == ("", "", "", "\u2010", "", "")
    register = row(of, category=OWN, department="phl_dept_register_of_wills")
    assert register.parent == category_total(OWN)


def test_a_caption_may_print_a_year_alone() -> None:
    # SUPOP-Q86
    of = table(73, year=2022)
    assert [column.caption for column in of.columns][4] == "2021 Actual"
    assert codes_of(parsed(page(73, 2022))) == []
    other = word_changed(page(73, 2022), "2021", "2020", 1)
    assert codes_of(parsed(other)) == ["heading_mismatch"]


def test_a_blank_cell_beside_a_label_that_wraps_has_its_lane_across_both_lines() -> None:
    blank = {
        each.column: each.box
        for each in released(checked(page(62, 2013)))
        if each.printed is None and "block grant" in each.row_key
    }
    assert blank == {
        "original": "172.68,455.25,241.80,473.49",
        "final": "241.80,455.25,309.00,473.49",
        "actual": "309.00,455.25,376.20,473.49",
        "prior_actual": "425.10,455.25,492.30,473.49",
    }


def test_rows_under_another_departments_heading_are_the_one_their_sub_total_names() -> None:
    # SUPOP-Q93
    parts = {"category": GOVERNMENTS, "department": "phl_dept_managing_directors_office"}
    document = parsed(page(20, 2018))
    assert (
        "misprinted_heading",
        "\"Mayor's Office:\" stands over the sources of 'Managing Director Sub \u2010 Total'",
    ) in warned(document)
    before = {each: values[2] for each, values in under(table(20, year=2017), **parts).items()}
    after = {each: values[4] for each, values in under(document.tables[0], **parts).items()}
    assert after == before
    assert after["Managing Director Sub \u2010 Total"] == "7,737,908.21"
    (of,) = document.tables
    assert of.row(RowKey.of(category=GOVERNMENTS, department="phl_dept_mayors_office")) is None
