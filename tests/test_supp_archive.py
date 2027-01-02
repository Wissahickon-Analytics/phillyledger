import csv
import os
from datetime import date

import pytest
from tests.supp_reports import (
    FUNDS,
    File,
    Listed,
    Placed,
    against_contents,
    contents,
    page_texts,
    statements,
)
from tests.test_registry_data import REPO, registry

from datadesk.core.domain import EditionKey, Holding, Period, Via
from datadesk.core.fetch import INDEX_PATH
from datadesk.core.index import parse_index
from datadesk.shell.adapters.cache_dir import DirCache
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import s3_store
from datadesk.shell.settings import MissingSettings, load_settings

EVIDENCE = REPO / "docs/evidence/step-12"
# What the City prints otherwise than its contents page or its captions (SUPOP-Q48 to Q50 and
# Q70 to Q72).
PRINTED_SO = {
    "supplemental:2006-06-30:none": (
        "I-M-4 stands at page 60 and folio 55, out of step with I-M-3 at page 59 and folio 53",
    ),
    "supplemental:2013-06-30:none": (
        "page 77 prints I-N-1 and the contents page does not list it",
        "page 79 prints I-N-2 and the contents page does not list it",
        "page 80 prints I-N-3 and the contents page does not list it",
        "page 82 prints I-N-4 and the contents page does not list it",
        "the contents page lists I-Q-1 and no page prints it",
        "the contents page lists I-Q-2 and no page prints it",
        "the contents page lists I-Q-3 and no page prints it",
        "the contents page lists I-Q-4 and no page prints it",
        "I-O-1 is of phl_fund_residual on page 83 and phl_fund_water in the contents",
        "I-O-2 is of phl_fund_residual on page 84 and phl_fund_water in the contents",
        "I-O-2 stands at page 84 and folio 71, out of step with I-O-1 at page 83 and folio 69",
        "I-O-3 is of phl_fund_residual on page 85 and phl_fund_water in the contents",
        "I-O-4 is of phl_fund_residual on page 86 and phl_fund_water in the contents",
        "I-O-4 stands at page 86 and folio 74, out of step with I-O-3 at page 85 and folio 72",
        "I-P-1 is of phl_fund_aviation on page 87 and phl_fund_residual in the contents",
        "I-P-2 is of phl_fund_aviation on page 88 and phl_fund_residual in the contents",
        "I-P-3 is of phl_fund_aviation on page 89 and phl_fund_residual in the contents",
        "I-P-4 is of phl_fund_aviation on page 92 and phl_fund_residual in the contents",
        "II-A stands at page 93 and folio 85, out of step with I-P-4 at page 92 and folio 78",
    ),
    "supplemental:2015-06-30:none": (
        "page 82 prints page 81 again",
        "I-E-4 is of phl_fund_special_gasoline_tax on page 36 and phl_fund_county_liquid_fuels in "
        "the contents",
    ),
    "supplemental:2019-06-30:none": ("page 82 goes on with I-O-3 and prints no captions",),
    "supplemental:2025-06-30:none": (
        "page 81 prints I-O-4 and the contents page does not list it",
    ),
}

# A report of 8 pages made of lines that FY2003 prints, its folios counted for these pages.
CONTENTS_2003 = (
    "CITY OF PHILADELPHIA",
    "Table of Contents",
    "Letter of Transmittal ................1",
    "Part I – Operating Funds",
    "Summary Statements",
    "Exhibit I -A Summary Statement of Net Revenue by Fund........................1",
    "General Fund",
    "Schedule I -D-1 Statement of Net Revenues by Major Source....................2",
    "Schedule I -D-2 Statement of Net Revenues ...................................4",
    "Special Revenue Funds",
    "Hotel Room Rental Tax Fund",
    "Schedule I -H-1 Statement of Net Revenues ...................................6",
    "Schedule I -H-2 Statement of Appropriation Activity by Major Class...........6",
    "Community Development Fund",
    "Schedule I -J-3 Statement of Budget Agency Appropriation Activity by Major Class......7",
    "Schedule I -J-4 Statement of Prior Years’ Encumbrances by Budget Agency...............7",
    "- I -",
)
SUMMARY_2003 = (
    "CITY OF PHILADELPHIA",
    "OPERATING FUNDS",
    "Summary Statement of Net Revenues by Fund",
    "For the Fiscal Years Ended June 30, 2003 and 2002",
    "(Amounts in USD) Exhibit I-A",
    "Fund Budget Budget Actual Collected Actual (Decrease)",
)
REVENUE_COLUMNS = (
    "Original Final Percent of",
    "Budget Budget Actual Collected Actual (Decrease)",
)
CLASS_COLUMNS = (
    "Percent of",
    "Original Final Unencumbered Total",
    "Appropriation Class Appropriations Appropriations Encumbrances Expenditures Obligations",
)
ENCUMBRANCE_COLUMNS = (
    "Encumbrances",
    "(Credited)",
    "Charged to",
    "Fund Balance Total",
    "Budget Agency 7-1-2002 Fiscal 2003 Encumbrances Expenditures 6-30-2003",
)
SOURCES_2003 = (
    "CITY OF PHILADELPHIA",
    "GENERAL FUND",
    "Statement of Net Revenues by Major Source",
    "For the Fiscal Years Ended June 30, 2003 and 2002",
    "(Amounts in USD) Schedule I-D-1",
    *REVENUE_COLUMNS,
    "Totals 3,023,724,000.00 3,114,966,000.00 3,085,734,966.74",
)
CHART_2003 = ("GENERAL FUND", "NET REVENUES", "FY 2003", "Taxes", "62.8%")
FULL_2003 = (
    "CITY OF PHILADELPHIA",
    "GENERAL FUND",
    "Statement of Net Revenues by Major Source",
    "For the Fiscal Years Ended June 30, 2003 and 2002",
    "(Amounts in USD) Schedule I-D-2",
    *REVENUE_COLUMNS,
    "Sub-Total 16,549,000.00 16,549,000.00 14,231,480.54",
)
HOTEL_2003 = (
    "CITY OF PHILADELPHIA",
    "HOTEL ROOM RENTAL TAX FUND",
    "Statement of Net Revenues",
    "For the Fiscal Years Ended June 30, 2003 and 2002",
    "(Amounts in USD) Schedule I-H-1",
    *REVENUE_COLUMNS,
    "Total Net Revenues 38,080,000.00 32,850,000.00 29,027,337.14",
    "HOTEL ROOM RENTAL TAX FUND",
    "Statement of Appropriation Activity by Major Class",
    "For the Fiscal Year Ended June 30, 2003",
    "Schedule I-H-2",
    "(Amounts in USD)",
    *CLASS_COLUMNS,
    "Totals 38,080,000.00 38,080,000.00 2,663,925.43",
)
COMMUNITY_2003 = (
    "CITY OF PHILADELPHIA",
    "COMMUNITY DEVELOPMENT FUND",
    "Statement of Budget Agency Appropriation Activity by Major Class",
    "For the Fiscal Year Ended June 30, 2003",
    "(Amounts in USD) Schedule I-J-3",
    *CLASS_COLUMNS,
    "Totals 110,751,000.00 92,751,000.00 21,549,027.82",
    "NOTE:",
    "(1) Refer to Note (1) of Exhibit I-B",
    "(2) Refer to Note (2) of Exhibit I-J-2",
    "COMMUNITY DEVELOPMENT FUND",
    "Statement of Budget Agency Appropriation Activity by Major Class",
    "For the Fiscal Year Ended June 30, 2003",
    "(Amounts in USD) Schedule I-J-4",
    *ENCUMBRANCE_COLUMNS,
    "Totals 37,756,391.72 (16,842,175.60) 20,914,216.12",
)
REPORT_2003 = (
    CONTENTS_2003,
    SUMMARY_2003,
    SOURCES_2003,
    CHART_2003,
    FULL_2003,
    (*FULL_2003[:-1], "Totals 3,023,724,000.00 3,114,966,000.00"),
    HOTEL_2003,
    COMMUNITY_2003,
)
GENERAL, HOTEL, COMMUNITY = (
    f"phl_fund_{name}" for name in ("general", "hotel_tax", "community_development")
)
PLACED_2003 = (
    Placed(2, 1, "I-A", "", "supplemental_summary_revenues", ""),
    Placed(3, 1, "I-D-1", GENERAL, "supplemental_revenues_by_source", ""),
    *(Placed(page, 1, "I-D-2", GENERAL, "supplemental_revenues", FULL_2003[2]) for page in (5, 6)),
    Placed(7, 1, "I-H-1", HOTEL, "supplemental_revenues", ""),
    Placed(7, 2, "I-H-2", HOTEL, "supplemental_fund_by_class", ""),
    Placed(8, 1, "I-J-3", COMMUNITY, "supplemental_agency_by_class", ""),
    Placed(8, 2, "I-J-4", COMMUNITY, "supplemental_encumbrances", COMMUNITY_2003[2]),
)


def swapped(page: int, old: str, new: str) -> tuple[tuple[str, ...], ...]:
    lines = tuple(line.replace(old, new) for line in REPORT_2003[page - 1])
    assert lines != REPORT_2003[page - 1]
    return (*REPORT_2003[: page - 1], lines, *REPORT_2003[page:])


def test_a_statement_is_filed_by_its_schedule_where_its_title_names_another_table() -> None:
    assert statements(REPORT_2003) == (PLACED_2003, ())


@pytest.mark.parametrize(
    ("line", "listed"),
    [
        pytest.param(
            "Schedule II -A-1Statement of Capital Budget Activity..............60",
            Listed("II-A-1", "", "supplemental_capital_activity", 60),
            id="fy2005_prints_no_space_after_the_schedule",
        ),
        pytest.param(
            "Schedule I -N- 3 Statement of Budget Agency Appropriation Activity by Major Class.6 9",
            Listed("I-N-3", "", "supplemental_agency_by_class", 69),
            id="fy2025_splits_the_schedule_and_the_folio",
        ),
        pytest.param(
            "Schedule I -D-3 Statement of Approp riation Activity by Major Class........ .. 16",
            Listed("I-D-3", "", "supplemental_fund_by_class", 16),
            id="fy2025_splits_a_word_of_the_title",
        ),
        pytest.param(
            "Schedule II -A-2 Statement of Prior Years’ Capital Budget Activity....... .. …… 102",
            Listed("II-A-2", "", "supplemental_capital_prior", 102),
            id="fy2025_fills_the_line_with_ellipses",
        ),
    ],
)
def test_a_contents_line_gives_its_schedule_table_and_folio(line: str, listed: Listed) -> None:
    assert contents([(line,)]) == ((listed,), ())


def test_the_contents_page_gives_each_statement_the_fund_it_stands_under() -> None:
    lines, findings = contents(REPORT_2003)
    assert findings == ()
    assert [(line.schedule, line.fund, line.folio) for line in lines] == [
        ("I-A", "", 1),
        ("I-D-1", GENERAL, 2),
        ("I-D-2", GENERAL, 4),
        ("I-H-1", HOTEL, 6),
        ("I-H-2", HOTEL, 6),
        ("I-J-3", COMMUNITY, 7),
        ("I-J-4", COMMUNITY, 7),
    ]


def test_a_report_whose_contents_page_is_not_read_is_a_finding() -> None:
    assert contents(REPORT_2003[1:]) == ((), ("no contents page lists a statement",))


def test_the_list_and_the_contents_page_are_compared_both_ways() -> None:
    placed, listed = PLACED_2003, contents(REPORT_2003)[0]
    assert against_contents(placed, listed) == ()
    assert against_contents(placed[:-1], listed) == (
        "the contents page lists I-J-4 and no page prints it",
    )
    assert against_contents(placed, listed[:-1]) == (
        "page 8 prints I-J-4 and the contents page does not list it",
    )
    titled = (*listed[:-1], listed[-1]._replace(table="supplemental_agency_by_class"))
    assert against_contents(placed, titled) == (
        "I-J-4 is supplemental_encumbrances on page 8 and supplemental_agency_by_class in the "
        "contents",
    )
    under = (*listed[:-1], listed[-1]._replace(fund=HOTEL))
    assert against_contents(placed, under) == (
        f"I-J-4 is of {COMMUNITY} on page 8 and {HOTEL} in the contents",
    )
    late = (*listed[:2], listed[2]._replace(folio=3), *listed[3:])
    assert against_contents(placed, late) == (
        "I-H-1 stands at page 7 and folio 6, out of step with I-D-2 at page 5 and folio 3",
    )


@pytest.mark.parametrize(
    ("report", "finding"),
    [
        pytest.param(
            swapped(5, "Statement of Net Revenues by Major Source", "Statmnt of Net Revenues"),
            "page 5 prints amounts and no statement's title",
            id="a_garbled_title",
        ),
        pytest.param(
            swapped(2, "Net Revenues by Fund", "Net Revenues by Ward"),
            "page 2: no known statement is titled 'Summary Statement of Net Revenues by Ward'",
            id="an_unknown_title",
        ),
        pytest.param(
            swapped(3, "GENERAL FUND", "PARKING FUND"),
            "page 3: no known fund is named 'PARKING FUND'",
            id="an_unknown_fund",
        ),
        pytest.param(
            swapped(8, "Schedule I-J-4", ""),
            f"page 8: {COMMUNITY_2003[2]!r} prints no schedule",
            id="no_schedule_under_a_note_that_names_one",
        ),
        pytest.param(
            swapped(3, "Schedule I-D-1", "Schedule I-D-4"),
            "page 3: the columns are not those of supplemental_agency_by_class, which I-D-4 is",
            id="a_schedule_of_other_columns",
        ),
        pytest.param(
            (*REPORT_2003, COMMUNITY_2003),
            "page 9 prints page 8 again",
            id="a_page_printed_twice",
        ),
    ],
)
def test_a_page_that_cannot_be_filed_is_a_finding(
    report: tuple[tuple[str, ...], ...], finding: str
) -> None:
    assert finding in statements(report)[1]


PARKS_2012 = (
    "City of Philadelphia Schedule I-N-1",
    "Parks & Recreation Program Facilities Fund",
    "Statement of Net Revenue",
    "For the Fiscal Years Ended June 30, 2012 and 2011 (Amounts in USD)",
    "Original Final Percent of",
    "Budget Estimate Budget Estimate Actual Collected Actual (Decrease)",
    "Total Net Revenue 136,000.00 136,000.00 - - - -",
)
AVIATION_2019 = (
    "City of Philadelphia",
    "Aviation Fund",
    "Statement of Budget Agency Appropriation Activity by Major Class Schedule I-O-3",
    "For the Fiscal Year Ended June 30, 2019",
    "(Amounts in USD)",
    *CLASS_COLUMNS,
    "Police:",
)
AVIATION_2019_GOES_ON = (*AVIATION_2019[:5], "Totals 498,814,000.00 500,623,067.00 42,967,023.18")


def test_the_parks_fund_of_fy2012_is_a_fund_of_the_list() -> None:
    placed, findings = statements((PARKS_2012,))
    assert [(each.schedule, each.fund) for each in placed] == [
        ("I-N-1", "phl_fund_parks_recreation_programs")
    ]
    assert findings == ()


def test_a_page_that_goes_on_with_no_captions_is_filed_and_reported() -> None:
    placed, findings = statements((AVIATION_2019, AVIATION_2019_GOES_ON))
    assert [(each.page, each.schedule, each.fund, each.table) for each in placed] == [
        (page, "I-O-3", "phl_fund_aviation", "supplemental_agency_by_class") for page in (1, 2)
    ]
    assert findings == ("page 2 goes on with I-O-3 and prints no captions",)


@pytest.mark.parametrize(
    "before",
    [
        pytest.param((), id="a_first_page_with_no_captions"),
        pytest.param((AVIATION_2019,), id="a_page_that_goes_on_with_other_captions"),
    ],
)
def test_a_page_whose_captions_are_not_read_is_not_filed(
    before: tuple[tuple[str, ...], ...],
) -> None:
    captions = ENCUMBRANCE_COLUMNS if before else ()
    page = (*AVIATION_2019[:5], *captions, AVIATION_2019_GOES_ON[-1])
    placed, findings = statements((*before, page))
    number = len(before) + 1
    assert number not in {each.page for each in placed}
    assert findings == (
        f"page {number}: the columns are not those of supplemental_agency_by_class, which I-O-3 is",
    )


def test_every_fund_of_the_list_but_one_is_in_the_registry() -> None:
    assert set(FUNDS.values()) <= {
        "phl_fund_industrial_commercial_development",
        *(entity.id for entity in registry().entities),
    }


def evidence(name: str) -> list[dict[str, str]]:
    with (EVIDENCE / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter="\t"))


REPORTS = tuple(
    EditionKey("supplemental", Period(date(year - 1, 7, 1), date(year, 6, 30)))
    for year in range(2003, 2026)
)


def test_the_two_lists_name_their_columns() -> None:
    assert tuple(evidence("files.tsv")[0]) == File._fields
    assert tuple(evidence("pages.tsv")[0]) == ("edition", *Placed._fields)


def test_the_index_holds_the_23_reports() -> None:
    reports = [
        version
        for version in parse_index((REPO / INDEX_PATH).read_text(encoding="utf-8")).versions
        if version.edition.series == "supplemental"
    ]
    assert [(report.edition, report.printed_period) for report in reports] == [
        (edition, edition.period) for edition in REPORTS
    ]
    assert {(report.holding, report.via) for report in reports} == {(Holding.WHOLE, Via.PUBLISHER)}
    files = [(row["edition"], row["sha256"]) for row in evidence("files.tsv")]
    assert files == [(report.edition.id(), report.sha256) for report in reports]
    listed = dict.fromkeys(row["edition"] for row in evidence("pages.tsv"))
    assert list(listed) == [edition.id() for edition in REPORTS]
    assert PRINTED_SO.keys() <= listed.keys()


@pytest.mark.enable_socket
@pytest.mark.parametrize("edition", [edition.id() for edition in REPORTS])
def test_the_list_is_what_the_contents_page_says(edition: str) -> None:
    try:
        store = s3_store(load_settings(os.environ))
    except MissingSettings as error:
        pytest.skip(f"the reports are in the archive bucket: {error}")
    index = parse_index((REPO / INDEX_PATH).read_text(encoding="utf-8"))
    [sha] = [v.sha256 for v in index.versions if v.edition.id() == edition]
    pages = page_texts(store, DirCache(REPO / ".cache/words"), PdfPlumberReader(), sha)
    placed, findings = statements(pages)
    listed, unread = contents(pages)
    assert [tuple(row.values()) for row in evidence("pages.tsv") if row["edition"] == edition] == [
        (edition, *map(str, each)) for each in placed
    ]
    found = (*findings, *unread, *against_contents(placed, listed))
    assert found == PRINTED_SO.get(edition, ())
