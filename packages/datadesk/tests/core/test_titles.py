from collections import Counter
from datetime import date, timedelta
from json import dumps

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st
from packages.datadesk.tests.core.fixtures.supplemental_feed import FEED as SUPPLEMENTAL_FEED
from packages.datadesk.tests.core.fixtures.tax_titles import TITLES

from datadesk.core.catalog import ListingShape, SourceEntry
from datadesk.core.domain import EditionKey, Period, Stage
from datadesk.core.listings import Listing, parse_listing
from datadesk.core.listings.titles import TITLE_RULES, SkipReason, bib_title, qcmr_title
from datadesk.core.periods import MONTHS, fiscal_quarter

NAMES = {number: name.capitalize() for name, number in MONTHS.items()}
DAYS = st.dates(min_value=date(2000, 1, 1), max_value=date(2100, 12, 31))
QUARTER_ENDS = ((3, 31), (6, 30), (9, 30), (12, 31))
LISTING_URL = "https://api.phila.gov/phila/document-finder/v1/151831"
BIB_SOURCE = SourceEntry(
    "bib", "bib", ListingShape.DOCUMENT_FINDER, LISTING_URL, "Budget in Brief", date(2009, 6, 30)
)
BOOK = "Mayor's Operating Budget in Brief for"
BIB_FEED = (
    (f"{BOOK} FY2027 as Approved by Council June 2026", 2027, Stage.ADOPTED),
    (f"{BOOK} FY2027 Proposed to the Council in March 2026", 2027, Stage.PROPOSED),
    (f"{BOOK} FY2026 as Approved by Council June 2025", 2026, Stage.ADOPTED),
    (f"{BOOK} FY2026 Proposed to the Council in March 2025", 2026, Stage.PROPOSED),
    (f"{BOOK} FY2025 as Approved by Council June 2024", 2025, Stage.ADOPTED),
    (f"{BOOK} FY2025 Proposed to the Council in March 2024", 2025, Stage.PROPOSED),
    (f"{BOOK} FY2024 as Approved by Council June 2023", 2024, Stage.ADOPTED),
    (f"{BOOK} FY2024 Proposed to the Council in March 2023", 2024, Stage.PROPOSED),
    (f"{BOOK} FY2023 as Approved by Council June 2022", 2023, Stage.ADOPTED),
    (f"{BOOK} FY2023 Proposed to the Council in March 2022", 2023, Stage.PROPOSED),
    (f"{BOOK} FY2022 as Approved by the Council June 2021", 2022, Stage.ADOPTED),
    (f"{BOOK} FY2022 as Proposed to the Council April 2021", 2022, Stage.PROPOSED),
    (f"{BOOK} FY2021 as Approved by the Council June 2020", 2021, Stage.ADOPTED),
    (f"{BOOK} FY2021 as Proposed to the Council March 2020", 2021, Stage.PROPOSED),
    (f"{BOOK} FY2020 as Approved by the Council June 2019", 2020, Stage.ADOPTED),
    (f"{BOOK} FY2020 as Proposed to the Council March 2019", 2020, Stage.PROPOSED),
    (f"{BOOK} FY2019 as Approved by the Council June 2018", 2019, Stage.ADOPTED),
    (f"{BOOK} FY2019 as Proposed to the Council March 2018", 2019, Stage.PROPOSED),
    (f"{BOOK} FY2018 as Approved by the Council June 2017", 2018, Stage.ADOPTED),
    (f"{BOOK} FY2018 as Proposed to the Council March 2017", 2018, Stage.PROPOSED),
    (f"{BOOK} FY2017 as Approved by the Council June 2016", 2017, Stage.ADOPTED),
    (f"{BOOK} FY2017 as Proposed to the Council March 2016", 2017, Stage.PROPOSED),
    (f"{BOOK} FY2016 as Approved by the Council June 2015", 2016, Stage.ADOPTED),
    (f"{BOOK} FY2015 as Approved by the Council June 2014", 2015, Stage.ADOPTED),
    (f"{BOOK} FY2015 as Proposed to the Council March 2014", 2015, Stage.PROPOSED),
    (f"{BOOK} FY2014 as Approved by the Council June 2013", 2014, Stage.ADOPTED),
    (f"{BOOK} FY2013 as Approved by the Council June 2012", 2013, Stage.ADOPTED),
    (f"{BOOK} FY2013 as Proposed to the Council March 2012", 2013, Stage.PROPOSED),
    (f"{BOOK} FY2012 as Approved by the Council June 2011", 2012, Stage.ADOPTED),
    (f"{BOOK} FY2012 as Proposed to the Council March 2011", 2012, Stage.PROPOSED),
    (f"{BOOK} FY2011 as Approved by the Council May 2010", 2011, Stage.ADOPTED),
    (f"{BOOK} FY2011 as Proposed to the Council March 2010", 2011, Stage.PROPOSED),
    (f"{BOOK} FY2010 as Approved by the Council May 2009", 2010, Stage.ADOPTED),
    (f"{BOOK} FY2009 as Proposed to the Council February 2009", 2009, Stage.PROPOSED),
    (
        "Mayor's Operating Budget Summary for FY2009 as Approved by the Council May 2008",
        2009,
        Stage.ADOPTED,
    ),
)
FY2011_PROPOSED_URL = (
    "https://admin.phila.gov/media/20201019151750/budget-in-brief-FY2011-approved.pdf"
)
FY2011_ADOPTED_URL = (
    "https://admin.phila.gov/media/20201020113636/budget-in-brief-FY2011-approved-1.pdf"
)
FY2024_ADOPTED_URL = (
    "https://admin.phila.gov/media/20230720135438/"
    "Mayors-Operating-Budget-in-Brief-for-FY2024-as-Approved-by-Council-June-2023.pdf"
)
FILE_NAME_ONLY = (
    ("Budget in Brief as Approved by Council June 2010", FY2011_ADOPTED_URL, SkipReason.UNRELATED),
    ("FY2024 Budget in Brief", FY2024_ADOPTED_URL, SkipReason.UNSTAGED),
)


def qcmr(start: date, end: date) -> EditionKey:
    return EditionKey("qcmr", Period(start, end))


def bib(year: int, stage: Stage) -> EditionKey:
    return EditionKey("bib", Period(date(year - 1, 7, 1), date(year, 6, 30)), stage)


def month(series: str, year: int, number: int) -> EditionKey:
    start = date(year, number, 1)
    following = date(year + number // 12, number % 12 + 1, 1)
    return EditionKey(series, Period(start, following - timedelta(days=1)))


def tax_edition(series: str, end: str) -> EditionKey:
    last = date.fromisoformat(end)
    if series in ("wage_industry", "rtt"):
        return month(series, last.year, last.month)
    return EditionKey(series, Period(last.replace(year=last.year - 1) + timedelta(days=1), last))


def report_title(day: date, manager: str = "Managers", dash: str = "-") -> str:
    return f"Quarterly City {manager} Report {dash} {NAMES[day.month]} {day.day}, {day.year}"


@pytest.mark.parametrize(
    ("title", "reading"),
    [
        pytest.param(
            "Quarterly City Managers Report - March 31, 2026",
            qcmr(date(2026, 1, 1), date(2026, 3, 31)),
            id="a_report",
        ),
        pytest.param(
            "Quarterly City Manager's Report - December 31, 2022",
            qcmr(date(2022, 10, 1), date(2022, 12, 31)),
            id="managers_with_an_apostrophe",
        ),
        pytest.param(
            "Quarterly City Managers Report – March 31, 2021",
            qcmr(date(2021, 1, 1), date(2021, 3, 31)),
            id="an_en_dash_as_the_feed_prints_before_june_2021",
        ),
        pytest.param(
            "Quarterly City Managers Report Infographic - September 30, 2024",
            "infographic",
            id="an_infographic",
        ),
        pytest.param(
            "Quarterly City Managers Report Infographic – FY20Q2 General Fund",
            "infographic",
            id="an_infographic_with_no_date",
        ),
        pytest.param(
            "Executive Summary – FY18 Q1 Quarterly City Managers Report",
            "unrelated",
            id="an_executive_summary",
        ),
        pytest.param(
            "Quarterly City Managers Report Revised - June 30, 2025",
            "unrelated",
            id="words_between_report_and_the_date",
        ),
        pytest.param(
            "Quarterly City Managers Report - March 30, 2026",
            "not_a_quarter_end",
            id="a_date_that_is_not_a_quarter_end",
        ),
        pytest.param(
            "Quarterly City Managers Report - Smarch 31, 2026",
            "not_a_quarter_end",
            id="a_month_that_is_not_a_month",
        ),
        pytest.param(
            "Quarterly City Managers Report - Märch 31, 2026",
            "not_a_quarter_end",
            id="a_month_word_with_a_letter_outside_ascii",
        ),
        pytest.param(
            "Quarterly City Managers Report - Mar½ch 31, 2026",
            "unrelated",
            id="a_month_word_with_a_character_that_is_not_a_letter",
        ),
    ],
)
def test_qcmr_title_reads_an_edition_or_a_skip_reason(
    title: str, reading: EditionKey | str
) -> None:
    assert qcmr_title(title) == reading


@pytest.mark.parametrize(
    ("title", "reason"),
    [
        pytest.param(
            "Quarterly City Managers Report Infographic - September 30, 2024",
            "infographic",
            id="an_infographic",
        ),
        pytest.param(
            "Executive Summary – FY18 Q1 Quarterly City Managers Report",
            "unrelated",
            id="an_executive_summary",
        ),
        pytest.param(
            "Quarterly City Managers Report - March 30, 2026",
            "not_a_quarter_end",
            id="a_date_that_is_not_a_quarter_end",
        ),
    ],
)
def test_qcmr_title_skips_with_a_member_of_skip_reason(title: str, reason: str) -> None:
    assert qcmr_title(title) is SkipReason(reason)


def test_title_rules_hold_the_qcmr_rule() -> None:
    assert TITLE_RULES["qcmr"] is qcmr_title


def test_title_rules_hold_the_bib_rule() -> None:
    assert TITLE_RULES["bib"] is bib_title


@pytest.mark.parametrize("series", ["collections_city", "collections_school"])
@pytest.mark.parametrize(
    ("title", "year", "number"),
    [
        ("October 2026 School monthly revenue collections", 2026, 10),
        ("October 2015 Schools District revenue collections", 2015, 10),
        ("December 2015 City revenue collections", 2015, 12),
        ("July 2023 (Prelim)", 2023, 7),
        ("February 2024", 2024, 2),
    ],
)
def test_a_collections_title_gives_the_month_it_opens_with(
    series: str, title: str, year: int, number: int
) -> None:
    assert TITLE_RULES[series](title) == month(series, year, number)


@pytest.mark.parametrize(
    "title",
    [
        pytest.param("December School District revenue collections", id="no_year"),
        pytest.param("Febuary 2024", id="a_word_that_names_no_month"),
        pytest.param("FY 2024 School monthly revenue collections", id="a_fiscal_year"),
        pytest.param("July 20235", id="a_year_run_on_into_another_digit"),
    ],
)
def test_a_collections_title_that_opens_with_no_month_is_skipped_with_a_reason_that_warns(
    title: str,
) -> None:
    assert TITLE_RULES["collections_school"](title) is SkipReason.NOT_A_MONTH_OF_ITS_PAGE


def test_each_of_the_185_tax_titles_gives_the_period_its_report_runs_through() -> None:
    expected = [tax_edition(series, end) for series, _, end in TITLES]
    assert [TITLE_RULES[series](title) for series, title, _ in TITLES] == expected
    assert Counter(edition.series for edition in set(expected)) == {
        "wage_industry": 108,
        "rtt": 60,
        "wage_residency": 4,
        "birt_sector": 6,
        "sales_sector": 7,
    }


@pytest.mark.parametrize(
    ("series", "title"),
    [
        pytest.param("wage_industry", "Wage Tax by industry", id="no_period"),
        pytest.param("wage_industry", "FY2024 Wage Taxes", id="a_year_and_no_month"),
        pytest.param("wage_industry", "July to Dec. FY2024 Wage Taxes", id="a_cut_month"),
        pytest.param("rtt", "2025 Q5 Realty Transfer Tax", id="a_fifth_quarter"),
        pytest.param("rtt", "Realty Transfer Tax of March 2025", id="a_month_after_other_words"),
        pytest.param("sales_sector", "Sales Tax collections", id="no_year"),
        pytest.param("birt_sector", "BIRT collections 20182", id="a_number_that_is_no_year"),
    ],
)
def test_a_tax_title_that_names_no_period_is_skipped_with_a_reason_that_warns(
    series: str, title: str
) -> None:
    assert TITLE_RULES[series](title) is SkipReason.NAMES_NO_PERIOD


def test_each_budget_in_brief_title_of_the_feed_gives_its_edition() -> None:
    editions = [bib_title(title) for title, _, _ in BIB_FEED]
    assert editions == [bib(year, stage) for _, year, stage in BIB_FEED]
    assert Counter((e.series, e.stage) for e in editions if isinstance(e, EditionKey)) == {
        ("bib", Stage.ADOPTED): 19,
        ("bib", Stage.PROPOSED): 16,
    }
    adopted = sorted(year for _, year, stage in BIB_FEED if stage is Stage.ADOPTED)
    proposed = sorted(year for _, year, stage in BIB_FEED if stage is Stage.PROPOSED)
    assert adopted == list(range(2009, 2028))
    assert proposed == [2009, 2011, 2012, 2013, 2015, *range(2017, 2028)]


def test_the_fy2011_proposed_title_is_proposed_whatever_its_file_is_named() -> None:
    title = f"{BOOK} FY2011 as Proposed to the Council March 2010"
    feed = [
        {"title": "Budget in Brief", "documents": [{"title": title, "url": FY2011_PROPOSED_URL}]}
    ]
    listing = parse_listing(BIB_SOURCE, LISTING_URL, dumps(feed))
    assert isinstance(listing, Listing), listing
    (link,) = listing.links
    assert link.url.endswith("/budget-in-brief-FY2011-approved.pdf")
    assert link.edition == bib(2011, Stage.PROPOSED)


@pytest.mark.parametrize(
    "title",
    [
        pytest.param("FY2024 Budget in Brief", id="the_dossier_s_example"),
        pytest.param(f"{BOOK} FY2024", id="the_book_and_its_year_alone"),
        pytest.param("Mayor's Operating Budget Summary for FY2009", id="the_fy2009_name_alone"),
        pytest.param(f"{BOOK} FY2027 as Adopted by Council June 2026", id="adopted_for_approved"),
    ],
)
def test_a_title_with_no_stage_is_unstaged(title: str) -> None:
    assert bib_title(title) is SkipReason.UNSTAGED


@pytest.mark.parametrize(
    "title",
    [
        pytest.param(
            "Mayor's Operating Budget Detail for FY2027 as Approved by Council June 2026",
            id="another_book",
        ),
        pytest.param("Budget in Brief as Approved by Council June 2026", id="no_fiscal_year"),
        pytest.param(f"{BOOK} FY27 as Approved by Council June 2026", id="a_two_digit_year"),
        pytest.param(
            f"{BOOK} FY2026 and FY2027 as Approved by Council June 2026", id="two_fiscal_years"
        ),
        pytest.param(
            f"{BOOK} FY2027 Proposed to the Council in March 2026 as Approved by Council June 2026",
            id="two_stages",
        ),
        pytest.param("Quarterly City Managers Report - June 30, 2026", id="another_series"),
    ],
)
def test_a_budget_in_brief_title_of_another_form_is_unrelated(title: str) -> None:
    assert bib_title(title) is SkipReason.UNRELATED


def test_a_file_name_gives_no_fiscal_year_or_stage_that_its_title_lacks() -> None:
    documents = [{"title": title, "url": url} for title, url, _ in FILE_NAME_ONLY]
    feed = [{"title": "Budget in Brief", "documents": documents}]
    listing = parse_listing(BIB_SOURCE, LISTING_URL, dumps(feed))
    assert isinstance(listing, Listing), listing
    assert [(link.edition, link.skip_reason) for link in listing.links] == [
        (None, reason) for _, _, reason in FILE_NAME_ONLY
    ]


def supplemental(year: int) -> EditionKey:
    return EditionKey("supplemental", Period(date(year - 1, 7, 1), date(year, 6, 30)))


def test_supplemental_title_reads_the_23_titles() -> None:
    editions = [TITLE_RULES["supplemental"](title) for title, _ in SUPPLEMENTAL_FEED]
    assert editions == [supplemental(year) for year in range(2025, 2002, -1)]


@pytest.mark.parametrize(
    ("title", "reason"),
    [
        pytest.param(
            "Supplemental Report of Revenues and Obligations",
            SkipReason.NAMES_NO_PERIOD,
            id="no_year",
        ),
        pytest.param(
            "Supplemental Report of Revenues and Obligations FY25",
            SkipReason.NAMES_NO_PERIOD,
            id="a_year_of_two_digits",
        ),
        pytest.param(
            "Supplemental Report of Revenues and Obligations FY2024 and FY2025",
            SkipReason.NAMES_NO_PERIOD,
            id="two_years",
        ),
        pytest.param(
            "Annual Comprehensive Financial Report FY2025",
            SkipReason.UNRELATED,
            id="another_report",
        ),
    ],
)
def test_a_supplemental_title_of_another_form_is_skipped(title: str, reason: SkipReason) -> None:
    assert TITLE_RULES["supplemental"](title) is reason


@given(DAYS, st.sampled_from(QUARTER_ENDS))
def test_a_report_title_reads_as_the_fiscal_quarter_it_ends(
    day: date, month_day: tuple[int, int]
) -> None:
    end = date(day.year, *month_day)
    edition = qcmr_title(report_title(end))
    assert isinstance(edition, EditionKey)
    assert edition.series == "qcmr"
    assert edition.period.end == end
    assert fiscal_quarter(edition.period.start) == fiscal_quarter(end)
    assert fiscal_quarter(edition.period.start - timedelta(days=1)) != fiscal_quarter(end)
    assert qcmr_title(report_title(end, manager="Manager's", dash="–")) == edition


@given(DAYS)
def test_a_report_title_dated_on_any_other_day_is_not_a_quarter_end(day: date) -> None:
    assume((day.month, day.day) not in QUARTER_ENDS)
    assert qcmr_title(report_title(day)) == "not_a_quarter_end"
