from copy import deepcopy
from dataclasses import replace
from datetime import date
from hashlib import sha256
from json import dumps
from typing import Any

from hypothesis import given
from hypothesis import strategies as st
from packages.datadesk.tests.core.fixtures.collections_pages import (
    DECEMBER_2014_URL,
    DECEMBER_2015_TITLE,
    MEDIA,
    page,
    row,
)
from packages.datadesk.tests.core.fixtures.qcmr_feed import FEED
from packages.datadesk.tests.core.fixtures.supplemental_feed import (
    CATEGORY as SUPPLEMENTAL_REPORT,
)
from packages.datadesk.tests.core.fixtures.wage_pages import WAGE_2024
from packages.datadesk.tests.core.test_catalog import (
    CAPTURE,
    HELD,
    JUNE_2009,
    REUSED,
    SCHOOL,
    WAGE,
)
from packages.datadesk.tests.core.test_titles import (
    BIB_FEED,
    BIB_SOURCE,
    FILE_NAME_ONLY,
    bib,
    month,
)

from checkedtables.refs import Sha256
from checkedtables.table import Severity
from datadesk.core.catalog import ListingShape, SourceCatalog, SourceEntry
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period, Via
from datadesk.core.listings import Listing, parse_listing
from datadesk.core.watch import FetchRequest, WatchPlan, plan_watch

QCMR = SourceEntry(
    id="qcmr",
    series="qcmr",
    shape=ListingShape.DOCUMENT_FINDER,
    listing_url="https://api.phila.gov/phila/document-finder/v1/151831",
    category="Quarterly City Managers Report",
    first_period_end=date(2021, 9, 30),
)
TODAY = date(2026, 11, 24)
EMPTY = ArchiveIndex(())
FY2021_Q4 = EditionKey("qcmr", Period(date(2021, 4, 1), date(2021, 6, 30)))
FY2022_Q1 = EditionKey("qcmr", Period(date(2021, 7, 1), date(2021, 9, 30)))
FY2025_Q4 = EditionKey("qcmr", Period(date(2025, 4, 1), date(2025, 6, 30)))
FY2026_Q2 = EditionKey("qcmr", Period(date(2025, 10, 1), date(2025, 12, 31)))
FY2026_Q3 = EditionKey("qcmr", Period(date(2026, 1, 1), date(2026, 3, 31)))
Q3_URL = f"{MEDIA}/20260515154446/Quarterly-City-Managers-Report-March-30-2026R.pdf"
Q4_2025_URL = f"{MEDIA}/20250815155820/Quarterly-City-Managers-Report-June-30-2025.pdf"


def feed() -> list[dict[str, Any]]:
    return deepcopy(FEED)


def qcmr_documents(categories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    (category,) = (c for c in categories if c["title"] == QCMR.category)
    return category["documents"]


def plan(
    categories: list[dict[str, Any]] = FEED,
    index: ArchiveIndex = EMPTY,
    source: SourceEntry = QCMR,
) -> WatchPlan:
    listing = parse_listing(source, source.listing_url, dumps(categories))
    assert isinstance(listing, Listing), listing
    return plan_watch(SourceCatalog((source,)), [listing], index, TODAY)


def indexed(*requests: FetchRequest, edition: EditionKey | None = None) -> ArchiveIndex:
    return ArchiveIndex(
        tuple(
            DocumentVersion(
                sha256=Sha256(sha256(request.url.encode()).hexdigest()),
                edition=edition or request.edition,
                listed_at=request.listed_at,
                urls=(request.url,),
                title=request.title,
                printed_period=None,
                supersedes=None,
            )
            for request in requests
        )
    )


def quarter_ends(first: date, last: date) -> list[date]:
    ends = (
        date(year, month, day)
        for year in range(first.year, last.year + 1)
        for month, day in ((3, 31), (6, 30), (9, 30), (12, 31))
    )
    return [end for end in ends if first <= end <= last]


def test_plan_watch_asks_for_one_fetch_for_each_listed_edition_on_an_empty_index() -> None:
    watch = plan()
    assert [request.edition.period.end for request in watch.fetch] == quarter_ends(
        date(2021, 9, 30), date(2026, 3, 31)
    )
    assert {request.reason for request in watch.fetch} == {"new"}
    assert watch.fetch[-1] == FetchRequest(
        FY2026_Q3,
        Q3_URL,
        "Quarterly City Managers Report - March 31, 2026",
        "20260515154446",
        "new",
    )
    assert (watch.wayback, watch.gaps, watch.findings) == ((), (), ())


def test_the_report_before_the_floor_gets_no_request_and_the_first_after_it_gets_one() -> None:
    watch = plan()
    assert FY2021_Q4 not in [request.edition for request in watch.fetch]
    assert watch.fetch[0] == FetchRequest(
        FY2022_Q1,
        f"{MEDIA}/20211116102946/Quarterly-City-Managers-Report-September-30-2021.pdf",
        "Quarterly City Managers Report - September 30, 2021",
        "20211116102946",
        "new",
    )
    lower = plan(source=replace(QCMR, first_period_end=date(2021, 6, 30)))
    assert [request.edition for request in lower.fetch[:2]] == [FY2021_Q4, FY2022_Q1]


def test_plan_watch_asks_for_nothing_when_the_index_holds_every_url() -> None:
    assert plan(index=indexed(*plan().fetch)).fetch == ()


@given(st.sets(st.integers(min_value=0, max_value=18)))
def test_plan_watch_asks_for_each_edition_whose_url_the_index_lacks(held: set[int]) -> None:
    requests = plan().fetch
    index = indexed(*(requests[number] for number in sorted(held)))
    assert plan(index=index).fetch == tuple(
        request for number, request in enumerate(requests) if number not in held
    )


def test_the_last_of_two_attachments_for_one_quarter_is_asked_for_alone() -> None:
    changed = feed()
    original = next(
        document
        for document in qcmr_documents(changed)
        if document["title"] == "Quarterly City Managers Report - June 30, 2025"
    )
    revised = "https://admin.phila.gov/media/20250901120000/Quarterly-City-Managers-Report-June-30-2025-1.pdf"
    qcmr_documents(changed).append({**original, "url": revised})
    fetch = plan(changed).fetch
    assert len(fetch) == 19
    assert [request.url for request in fetch if request.edition == FY2025_Q4] == [
        revised.replace("admin.", "www.")
    ]


def test_an_earlier_stamp_listed_last_does_not_win() -> None:
    changed = feed()
    original = next(
        document
        for document in qcmr_documents(changed)
        if document["title"] == "Quarterly City Managers Report - June 30, 2025"
    )
    earlier = "https://admin.phila.gov/media/20250801120000/Quarterly-City-Managers-Report-June-30-2025-1.pdf"
    qcmr_documents(changed).append({**original, "url": earlier})
    fetch = plan(changed).fetch
    assert [request.url for request in fetch if request.edition == FY2025_Q4] == [Q4_2025_URL]


def test_a_tie_of_upload_stamps_goes_to_the_link_listed_later() -> None:
    changed = feed()
    first = qcmr_documents(changed)[0]
    second = {**first, "url": first["url"].replace("R.pdf", "-1.pdf")}
    qcmr_documents(changed).insert(1, second)
    fetch = plan(changed).fetch
    assert [request.url for request in fetch if request.edition == FY2026_Q3] == [
        Q3_URL.replace("R.pdf", "-1.pdf")
    ]


def test_a_report_title_dated_march_30_gives_a_finding_and_no_fetch() -> None:
    changed = feed()
    qcmr_documents(changed)[0]["title"] = "Quarterly City Managers Report - March 30, 2026"
    watch = plan(changed)
    assert FY2026_Q3 not in [request.edition for request in watch.fetch]
    assert len(watch.fetch) == 18
    (finding,) = watch.findings
    assert (finding.severity, finding.code, finding.subject) == (
        Severity.WARN,
        "not_a_quarter_end",
        Q3_URL,
    )
    assert "Quarterly City Managers Report - March 30, 2026" in finding.message


def test_a_new_url_for_an_indexed_edition_is_a_revision() -> None:
    held = replace(plan().fetch[-1], url=f"{MEDIA}/20260514000000/Report-March-31-2026.pdf")
    fetch = plan(index=indexed(held)).fetch
    assert fetch[-1] == replace(plan().fetch[-1], reason="revision")
    assert {request.reason for request in fetch[:-1]} == {"new"}


def test_a_url_that_another_edition_holds_is_still_asked_for() -> None:
    q3 = plan().fetch[-1]
    fetch = plan(index=indexed(q3, edition=FY2026_Q2)).fetch
    assert fetch[-1] == q3
    assert [request.reason for request in fetch if request.edition == FY2026_Q2] == ["revision"]


def test_a_capture_whose_edition_has_no_version_is_asked_for_by_its_stamp_from_the_wayback() -> (
    None
):
    source = replace(QCMR, first_period_end=date(2007, 9, 30), captures=(CAPTURE,))
    watch = plan(source=source)
    request = FetchRequest(
        JUNE_2009, CAPTURE.url, CAPTURE.title, "20101001204248", "new", Via.WAYBACK
    )
    assert watch.fetch[0] == request
    assert watch.fetch[1:] == plan(source=replace(source, captures=())).fetch
    assert {each.via for each in watch.fetch[1:]} == {Via.PUBLISHER}


def test_a_capture_whose_edition_has_a_version_is_not_asked_for() -> None:
    source = replace(QCMR, first_period_end=date(2007, 9, 30), captures=(CAPTURE,))
    other = FetchRequest(JUNE_2009, f"{MEDIA}/2009/qcmr.pdf", "title", "20090818000000", "new")
    without = tuple(
        request for request in plan(source=source).fetch if request.via is Via.PUBLISHER
    )
    assert plan(source=source, index=indexed(other)).fetch == without


def test_a_capture_of_an_edition_the_listing_names_is_not_asked_for() -> None:
    late = replace(CAPTURE, period_end=date(2026, 3, 31))
    watch = plan(source=replace(QCMR, captures=(late,)))
    assert watch.fetch == plan().fetch
    assert [request.url for request in watch.fetch if request.edition == FY2026_Q3] == [Q3_URL]


def test_a_capture_that_ends_before_the_floor_is_not_asked_for() -> None:
    assert plan(source=replace(QCMR, captures=(CAPTURE,))).fetch == plan().fetch


def test_plan_watch_requests_each_budget_in_brief_book_of_either_stage() -> None:
    documents = [
        {"title": title, "url": f"{MEDIA}/{20200101000000 + number}/book-{number}.pdf"}
        for number, (title, _, _) in enumerate(BIB_FEED)
    ]
    watch = plan([{"title": "Budget in Brief", "documents": documents}], source=BIB_SOURCE)
    expected = sorted(bib(year, stage) for _, year, stage in BIB_FEED)
    assert ([request.edition for request in watch.fetch], watch.findings) == (expected, ())


def test_plan_watch_requests_no_book_whose_year_or_stage_only_its_file_name_gives() -> None:
    documents = [{"title": title, "url": url} for title, url, _ in FILE_NAME_ONLY]
    watch = plan([{"title": "Budget in Brief", "documents": documents}], source=BIB_SOURCE)
    assert (watch.fetch, watch.findings) == ((), ())


def school_plan(pages: dict[int, str], index: ArchiveIndex = EMPTY) -> WatchPlan:
    listings = []
    for year, html in pages.items():
        url = SCHOOL.listing_url.replace("{fiscal_year}", str(year))
        listing = parse_listing(SCHOOL, url, html)
        assert isinstance(listing, Listing), listing
        listings.append(listing)
    return plan_watch(SourceCatalog((SCHOOL,)), listings, index, TODAY)


def test_the_file_that_two_pages_title_december_2015_is_asked_for_once_as_december_2014() -> None:
    both = page(row(DECEMBER_2014_URL, DECEMBER_2015_TITLE))
    watch = school_plan({2015: both, 2016: both})
    december = month("collections_school", 2014, 12)
    request = FetchRequest(
        december, DECEMBER_2014_URL, DECEMBER_2015_TITLE, "20151216101254", "new"
    )
    assert (watch.fetch, watch.findings) == ((request,), ())
    assert school_plan({2015: both, 2016: both}, indexed(request)).fetch == ()


def test_a_title_whose_year_its_page_contradicts_gives_a_finding_and_no_fetch() -> None:
    url = f"{MEDIA}/20160115000000/report.pdf"
    january = row(f"{MEDIA}/20160215000000/report.pdf", "January 2015")
    watch = school_plan({2015: page(row(url, DECEMBER_2015_TITLE), january)})
    assert [request.edition for request in watch.fetch] == [month("collections_school", 2015, 1)]
    (finding,) = watch.findings
    assert (finding.severity, finding.code, finding.subject) == (
        Severity.WARN,
        "not_a_month_of_its_page",
        url,
    )
    assert DECEMBER_2015_TITLE in finding.message


def test_a_capture_is_asked_for_once_when_its_source_has_two_pages() -> None:
    source = replace(QCMR, first_period_end=date(2007, 9, 30), captures=(CAPTURE,))
    listing = parse_listing(source, source.listing_url, dumps(FEED))
    assert isinstance(listing, Listing), listing
    watch = plan_watch(SourceCatalog((source,)), [listing, listing], EMPTY, TODAY)
    assert watch == plan(source=source)


def wage_plan(index: ArchiveIndex = EMPTY, source: SourceEntry = WAGE) -> WatchPlan:
    _, old, new = source.listing_urls(TODAY)
    pages = {old: WAGE_2024, new: page(row(REUSED, "July to June FY2026 Wage Taxes"))}
    listings = [parse_listing(source, url, html) for url, html in pages.items()]
    read = [listing for listing in listings if isinstance(listing, Listing)]
    assert read == listings
    return plan_watch(SourceCatalog((source,)), read, index, TODAY)


def test_the_newer_of_two_titles_of_a_reused_address_is_asked_for_once() -> None:
    june = month("wage_industry", 2026, 6)
    assert [request for request in wage_plan().fetch if request.url == REUSED] == [
        FetchRequest(
            june, REUSED, "July to June FY2026 Wage Taxes", "20250211140116", "new", Via.PUBLISHER
        )
    ]


def test_a_held_copy_is_asked_for_by_its_sha_until_its_edition_has_a_version() -> None:
    june = month("wage_industry", 2024, 6)
    (request,) = [request for request in wage_plan().fetch if request.edition == june]
    assert request == FetchRequest(
        june, f"sha256:{HELD.sha256}", HELD.title, "20250211140116", "new", Via.MANUAL
    )
    again = wage_plan(indexed(request)).fetch
    assert again == tuple(each for each in wage_plan().fetch if each != request)


def test_a_supplemental_title_of_two_years_warns_that_it_names_no_one_year() -> None:
    title = f"{SUPPLEMENTAL_REPORT} FY2024 and FY2025"
    source = replace(
        BIB_SOURCE, id="supplemental", series="supplemental", category=SUPPLEMENTAL_REPORT
    )
    documents = [{"title": title, "url": Q3_URL}]
    watch = plan([{"title": SUPPLEMENTAL_REPORT, "documents": documents}], source=source)
    (finding,) = watch.findings
    assert (finding.severity, finding.code) == (Severity.WARN, "names_no_period")
    assert finding.message == (
        f"{title!r} does not name one month, quarter or year of a report, so it is not fetched"
    )


def test_a_tax_title_that_names_no_period_gives_a_finding() -> None:
    url = f"{MEDIA}/20240101000000/form.pdf"
    listing = parse_listing(WAGE, WAGE.listing_url, page(row(url, "Wage Tax reconciliation form")))
    assert isinstance(listing, Listing), listing
    (finding,) = plan_watch(SourceCatalog((WAGE,)), [listing], EMPTY, TODAY).findings
    assert (finding.severity, finding.code, finding.subject) == (
        Severity.WARN,
        "names_no_period",
        url,
    )
