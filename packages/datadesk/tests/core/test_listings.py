from copy import deepcopy
from dataclasses import replace
from datetime import date
from hashlib import sha256
from json import dumps
from typing import Any

import pytest
from packages.datadesk.tests.core.fixtures.collections_pages import (
    DECEMBER_2014_URL,
    DECEMBER_2015_TITLE,
    JUNE_2016,
    JUNE_2016_URL,
    MEDIA,
    OCTOBER_2026,
    OCTOBER_2026_URL,
    page,
    row,
)
from packages.datadesk.tests.core.fixtures.qcmr_feed import FEED
from packages.datadesk.tests.core.fixtures.wage_pages import WAGE_2024
from packages.datadesk.tests.core.test_catalog import HELD, REUSED, SCHOOL, WAGE
from packages.datadesk.tests.core.test_titles import month

from checkedtables.refs import Sha256
from checkedtables.table import Finding, Severity
from datadesk.core.catalog import ListingShape, SourceEntry
from datadesk.core.domain import EditionKey, Period
from datadesk.core.listings import ListedLink, Listing, parse_listing
from datadesk.core.listings.titles import SkipReason

QCMR = SourceEntry(
    id="qcmr",
    series="qcmr",
    shape=ListingShape.DOCUMENT_FINDER,
    listing_url="https://api.phila.gov/phila/document-finder/v1/151831",
    category="Quarterly City Managers Report",
    first_period_end=date(2021, 9, 30),
)
FLOOR = date(2021, 9, 30)
FY2026_Q3 = EditionKey("qcmr", Period(date(2026, 1, 1), date(2026, 3, 31)))
FY2023_Q2 = EditionKey("qcmr", Period(date(2022, 10, 1), date(2022, 12, 31)))
OVERTIME = "https://admin.phila.gov/media/20201204144825/overtime-report-202009.pdf"


def feed() -> list[dict[str, Any]]:
    return deepcopy(FEED)


def qcmr_documents(categories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    (category,) = (c for c in categories if c["title"] == QCMR.category)
    return category["documents"]


def listing(categories: list[dict[str, Any]] = FEED, source: SourceEntry = QCMR) -> Listing:
    read = parse_listing(source, source.listing_url, dumps(categories))
    assert isinstance(read, Listing), read
    return read


def quarter_ends(first: date, last: date) -> list[date]:
    ends = (
        date(year, month, day)
        for year in range(first.year, last.year + 1)
        for month, day in ((3, 31), (6, 30), (9, 30), (12, 31))
    )
    return [end for end in ends if first <= end <= last]


def test_report_links_get_editions_and_infographics_are_skipped() -> None:
    links = listing().links
    assert len(links) == 34
    ends = [link.edition.period.end for link in links if link.edition]
    assert ends == quarter_ends(date(2021, 6, 30), date(2026, 3, 31))[::-1]
    assert sum(end >= FLOOR for end in ends) == 19
    infographics = [link for link in links if link.skip_reason == "infographic"]
    assert len(infographics) == 14
    assert all("Infographic" in link.title for link in infographics)
    assert infographics[-1].title == "Quarterly City Managers Report Infographic - June 30, 2021"
    assert {link.skip_reason for link in links} == {None, "infographic"}


def test_a_skipped_link_carries_a_member_of_skip_reason() -> None:
    changed = feed()
    documents = qcmr_documents(changed)
    documents[0]["title"] = "Executive Summary – FY26 Q3 Quarterly City Managers Report"
    documents[1]["title"] = "Quarterly City Managers Report - December 30, 2025"
    links = listing(changed).links
    assert links[0].skip_reason is SkipReason.UNRELATED
    assert links[1].skip_reason is SkipReason.NOT_A_QUARTER_END
    infographics = [link.skip_reason for link in links if "Infographic" in link.title]
    assert len(infographics) == 14
    assert all(reason is SkipReason.INFOGRAPHIC for reason in infographics)


def test_a_link_of_another_category_is_never_listed() -> None:
    changed = feed()
    (overtime,) = (c for c in changed if c["title"] != QCMR.category)
    report = deepcopy(qcmr_documents(changed)[0])
    overtime["documents"].append({**report, "url": report["url"].replace("R.pdf", "-2.pdf")})
    for categories in (FEED, changed):
        urls = [link.url for link in listing(categories).links]
        assert OVERTIME.replace("admin.", "www.") not in urls
        assert not any(url.endswith("-2.pdf") for url in urls)
        assert listing(categories).links == listing().links


def test_managers_and_manager_s_read_the_same() -> None:
    changed = feed()
    for document in qcmr_documents(changed):
        document["title"] = document["title"].replace("Manager's", "Managers")
    titles = [document["title"] for document in qcmr_documents(FEED)]
    assert sum("Manager's" in title for title in titles) == 9
    assert [link.edition for link in listing(changed).links] == [
        link.edition for link in listing().links
    ]
    (december,) = (link for link in listing().links if link.edition == FY2023_Q2)
    assert december.title == "Quarterly City Manager's Report - December 31, 2022"


def test_the_admin_host_becomes_www() -> None:
    urls = [document["url"] for document in qcmr_documents(FEED)]
    assert all(url.startswith("https://admin.phila.gov/media/") for url in urls)
    assert [link.url for link in listing().links] == [
        url.replace("https://admin.phila.gov/", "https://www.phila.gov/") for url in urls
    ]


def test_the_edition_comes_from_the_title_and_never_from_the_url() -> None:
    first = listing().links[0]
    assert first.url.endswith("/Quarterly-City-Managers-Report-March-30-2026R.pdf")
    assert first.title == "Quarterly City Managers Report - March 31, 2026"
    assert first.edition == FY2026_Q3


def test_each_link_is_listed_at_its_upload_stamp_in_feed_order() -> None:
    links = listing().links
    assert [link.position for link in links] == list(range(34))
    assert [link.listed_at for link in links] == [link.url.split("/")[4] for link in links]
    assert all(len(link.listed_at) == 14 and link.listed_at.isdigit() for link in links)
    assert links[0].listed_at == "20260515154446"


def test_the_listing_names_its_source_its_url_and_the_digest_of_its_text() -> None:
    text = dumps(FEED)
    assert listing() == Listing(
        "qcmr", QCMR.listing_url, Sha256(sha256(text.encode()).hexdigest()), listing().links
    )


def test_a_shape_with_no_parser_yet_is_a_finding() -> None:
    read = parse_listing(replace(QCMR, shape=ListingShape.MANUAL), QCMR.listing_url, dumps(FEED))
    assert isinstance(read, Finding)
    assert (read.severity, read.code, read.subject) == (
        Severity.BLOCK,
        "listing_unsupported",
        "qcmr",
    )
    assert "manual" in read.message


def test_a_series_with_no_title_rule_is_a_finding() -> None:
    read = parse_listing(replace(QCMR, series="qsmr"), QCMR.listing_url, "[]")
    assert isinstance(read, Finding)
    assert (read.severity, read.code, read.subject) == (
        Severity.BLOCK,
        "listing_unsupported",
        "qcmr",
    )
    assert "qsmr" in read.message


def without_url(categories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    del qcmr_documents(categories)[3]["url"]
    return categories


def without_stamp(categories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    document = qcmr_documents(categories)[3]
    document["url"] = document["url"].replace("/20250815155820/", "/")
    return categories


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param("<html>Request blocked</html>", "not JSON", id="not_json"),
        pytest.param(dumps({"title": QCMR.category}), "not a list", id="not_a_list"),
        pytest.param(dumps(FEED[1:]), QCMR.category, id="no_such_category"),
        pytest.param(dumps(without_url(feed())), "document 3", id="a_document_with_no_url"),
        pytest.param(
            dumps(without_stamp(feed())),
            "https://admin.phila.gov/media/Quarterly-City-Managers-Report-June-30-2025.pdf",
            id="a_url_with_no_upload_stamp",
        ),
    ],
)
def test_a_feed_the_parser_cannot_read_is_a_finding(text: str, message: str) -> None:
    read = parse_listing(QCMR, QCMR.listing_url, text)
    assert isinstance(read, Finding)
    assert (read.severity, read.code, read.subject) == (
        Severity.BLOCK,
        "listing_unreadable",
        "qcmr",
    )
    assert message in read.message


def with_first_document(change: dict[str, Any]) -> str:
    categories = feed()
    qcmr_documents(categories)[0].update(change)
    return dumps(categories)


def assert_unreadable(text: str) -> None:
    read = parse_listing(QCMR, QCMR.listing_url, text)
    assert isinstance(read, Finding)
    assert (read.severity, read.code, read.subject) == (
        Severity.BLOCK,
        "listing_unreadable",
        "qcmr",
    )


@pytest.mark.parametrize(
    "change",
    [
        pytest.param({"title": ""}, id="an_empty_title"),
        pytest.param({"title": " \t"}, id="a_blank_title"),
        pytest.param({"url": ""}, id="an_empty_url"),
        pytest.param({"url": " "}, id="a_blank_url"),
    ],
)
def test_a_blank_title_or_url_makes_the_feed_unreadable(change: dict[str, str]) -> None:
    assert_unreadable(with_first_document(change))


@pytest.mark.parametrize(
    "url",
    [
        pytest.param(
            "https://admin.phila.gov/report.pdf?old=/media/20260515154446/", id="in_the_query"
        ),
        pytest.param(
            "https://admin.phila.gov/report.pdf#/media/20260515154446/", id="in_the_fragment"
        ),
        pytest.param("https://media/20260515154446/report.pdf", id="in_the_host"),
    ],
)
def test_an_upload_stamp_outside_the_url_path_makes_the_feed_unreadable(url: str) -> None:
    assert_unreadable(with_first_document({"url": url}))


@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity"])
def test_a_bare_nan_or_infinity_makes_the_feed_unreadable(token: str) -> None:
    text = with_first_document({"modified": float(token)})
    assert f'"modified": {token},' in text
    assert_unreadable(text)


def test_a_listed_link_has_an_edition_or_a_skip_reason() -> None:
    link = listing().links[0]
    with pytest.raises(ValueError, match="edition or a skip reason"):
        replace(link, skip_reason="infographic")
    with pytest.raises(ValueError, match="edition or a skip reason"):
        ListedLink(link.url, link.title, 0, None, None, link.listed_at)


def school_page(fiscal_year: int, *rows: str) -> tuple[ListedLink, ...]:
    url = SCHOOL.listing_url.replace("{fiscal_year}", str(fiscal_year))
    read = parse_listing(SCHOOL, url, page(*rows))
    assert isinstance(read, Listing), read
    assert (read.source, read.url) == ("collections_school", url)
    return read.links


def test_a_document_page_lists_each_row_once_by_its_title() -> None:
    (october,) = school_page(2027, OCTOBER_2026)
    assert october == ListedLink(
        OCTOBER_2026_URL,
        "October 2026 School monthly revenue collections",
        0,
        month("collections_school", 2026, 10),
        None,
        "20261214095947",
    )
    (june,) = school_page(2016, JUNE_2016)
    assert (june.url, june.title, june.edition) == (
        JUNE_2016_URL,
        "June 2016 School District revenue collections",
        month("collections_school", 2016, 6),
    )


def test_the_month_comes_from_the_title_and_never_from_the_file_name() -> None:
    july = f"{MEDIA}/20251001091550/School-District-revenue-collections-July-2026-report.pdf"
    (link,) = school_page(2026, row(july, "July 2025 School monthly revenue collections"))
    assert (link.url, link.edition) == (july, month("collections_school", 2025, 7))


@pytest.mark.parametrize("fiscal_year", [2015, 2017])
def test_a_title_whose_year_its_page_contradicts_names_no_edition(fiscal_year: int) -> None:
    url = f"{MEDIA}/20160115000000/report.pdf"
    (link,) = school_page(fiscal_year, row(url, DECEMBER_2015_TITLE))
    assert (link.edition, link.skip_reason) == (None, SkipReason.NOT_A_MONTH_OF_ITS_PAGE)
    (believed,) = school_page(2016, row(url, DECEMBER_2015_TITLE))
    assert believed.edition == month("collections_school", 2015, 12)


@pytest.mark.parametrize("fiscal_year", [2015, 2016])
def test_a_file_the_catalog_names_mistitled_is_read_as_the_month_it_prints(
    fiscal_year: int,
) -> None:
    (link,) = school_page(fiscal_year, row(DECEMBER_2014_URL, DECEMBER_2015_TITLE))
    assert (link.title, link.edition) == (
        DECEMBER_2015_TITLE,
        month("collections_school", 2014, 12),
    )


def wage_page(number: int, html: str) -> Listing:
    read = parse_listing(WAGE, WAGE.listing_urls(FLOOR)[number], html)
    assert isinstance(read, Listing), read
    return read


def test_an_address_that_two_saved_pages_list_is_one_edition_the_one_its_file_prints() -> None:
    old = wage_page(1, WAGE_2024)
    new = wage_page(2, page(row(REUSED, "July to June FY2026 Wage Taxes")))
    links = [link for read in (old, new) for link in read.links if link.url == REUSED]
    assert [link.title for link in links] == [HELD.title, "July to June FY2026 Wage Taxes"]
    assert [link.edition for link in links] == [month("wage_industry", 2026, 6)] * 2


def test_a_saved_page_lists_its_reports_and_not_its_picture() -> None:
    picture = f"{MEDIA}/20160715133810/phila-gov.jpg"
    assert picture in WAGE_2024
    links = wage_page(1, WAGE_2024).links
    assert picture not in [link.url for link in links]
    assert [link.title for link in links] == [
        "July to June FY2024 Wage Taxes",
        "July to March FY2024 Wage Taxes",
        "July to December FY2024 Wage Taxes",
        "July to September FY2024 Wage Taxes",
    ]


def test_a_link_that_names_no_report_is_skipped_beside_the_reports_of_its_page() -> None:
    form = row(f"{MEDIA}/20240101000000/form.pdf", "Wage Tax reconciliation form")
    links = wage_page(1, WAGE_2024.replace("</table>", f"{form}</table>")).links
    assert [(link.edition, link.skip_reason) for link in links if link.skip_reason] == [
        (None, SkipReason.NAMES_NO_PERIOD)
    ]
    assert len(links) == 5


@pytest.mark.parametrize(
    ("html", "message"),
    [
        pytest.param(page(), "no document row", id="no_row"),
        pytest.param(page(OCTOBER_2026, row(JUNE_2016_URL, " ")), "row 1", id="a_blank_title"),
        pytest.param(page(row("", "June 2016")), "row 0", id="no_url"),
        pytest.param(
            page(row("https://www.phila.gov/media/report.pdf", "June 2016")),
            "https://www.phila.gov/media/report.pdf",
            id="a_url_with_no_upload_stamp",
        ),
    ],
)
def test_a_document_page_the_parser_cannot_read_is_a_finding(html: str, message: str) -> None:
    read = parse_listing(SCHOOL, SCHOOL.listing_url, html)
    assert isinstance(read, Finding)
    assert (read.severity, read.code, read.subject) == (
        Severity.BLOCK,
        "listing_unreadable",
        "collections_school",
    )
    assert message in read.message
