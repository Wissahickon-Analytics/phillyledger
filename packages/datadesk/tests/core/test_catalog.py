from dataclasses import replace
from datetime import date

import pytest
from packages.datadesk.tests.core.fixtures.collections_pages import DECEMBER_2014_URL

from checkedtables.refs import Sha256
from checkedtables.table import RowKey
from datadesk.core.catalog import (
    Capture,
    DatasetSpec,
    Held,
    ListingShape,
    Mistitled,
    SourceCatalog,
    SourceEntry,
    Withheld,
)
from datadesk.core.domain import EditionKey, Period
from datadesk.core.vintage import VintagePolicy

QCMR = SourceEntry(
    id="qcmr",
    series="qcmr",
    shape=ListingShape.DOCUMENT_FINDER,
    listing_url="https://api.phila.gov/phila/document-finder/v1/151831",
    category="Quarterly City Managers Report",
    first_period_end=date(2021, 9, 30),
)
MISTITLED = Mistitled(
    url=DECEMBER_2014_URL,
    period_end=date(2014, 12, 31),
    reason="Two pages title the report of December 2014 as December 2015.",
)
SCHOOL = SourceEntry(
    id="collections_school",
    series="collections_school",
    shape=ListingShape.PHILA_DOCUMENTS,
    listing_url="https://www.phila.gov/documents/fy-{fiscal_year}-school-district-monthly-revenue-collections/",
    category="",
    first_period_end=date(2014, 7, 31),
    mistitled=(MISTITLED,),
)
REUSED = "https://www.phila.gov/media/20250211140116/Wage-Tax-industry-report-July-to-June.pdf"
HELD = Held(
    period_end=date(2024, 6, 30),
    sha256=Sha256("0caf83faa00d9db3b6a41a20d9afac7a92d9ac4b31f317d14c463a0ef8f6c3a8"),
    title="July to June FY2024 Wage Taxes",
    listed_at="20250211140116",
    reason="The address now serves the report of June 2026.",
)
WAGE = SourceEntry(
    id="wage_industry",
    series="wage_industry",
    shape=ListingShape.PHILA_DOCUMENTS,
    listing_url="https://www.phila.gov/documents/2023-wage-tax-by-industry/",
    category="",
    first_period_end=date(2014, 1, 31),
    mistitled=(
        Mistitled(REUSED, date(2026, 6, 30), "Two pages list the file, and it prints June 2026."),
    ),
    held=(HELD,),
    other_listing_urls=(
        "https://www.phila.gov/documents/2024-wage-tax-by-industry/",
        "https://www.phila.gov/documents/2026-wage-tax-by-industry/",
    ),
)
SEPTEMBER = EditionKey("qcmr", Period(date(2023, 7, 1), date(2023, 9, 30)))
JUNE_2009 = EditionKey("qcmr", Period(date(2009, 4, 1), date(2009, 6, 30)))
CAPTURE = Capture(
    period_end=date(2009, 6, 30),
    url="https://web.archive.org/web/20101001204248id_/http://www.phila.gov/pdfs/qcmr_081809.pdf",
    title="Quarterly City Managers Report - June 30, 2009",
    found_on="https://web.archive.org/web/20101223203003/http://www.phila.gov/finance/reports-Quarterly.html",
)
DECEMBER = EditionKey("qcmr", Period(date(2023, 10, 1), date(2023, 12, 31)))
POSITIONS = DatasetSpec(
    id="qcmr_positions",
    tables=("qcmr_positions",),
    vintage=VintagePolicy.ALL_VINTAGES,
    notes=("One line for the manifest.",),
    withheld=(
        Withheld(
            rows=(RowKey.of(dept="phl_dept_commerce"), RowKey.of(dept="phl_dept_aviation")),
            columns=("prior_general", "prior_total"),
            editions=("qcmr:2023-09-30:none",),
            reason="The grid prints a footnote.",
        ),
    ),
)


def test_a_dataset_withholds_the_cells_of_its_records_in_the_editions_they_name() -> None:
    assert POSITIONS.withheld_in(SEPTEMBER) == {
        (RowKey.of(dept=dept), column)
        for dept in ("phl_dept_commerce", "phl_dept_aviation")
        for column in ("prior_general", "prior_total")
    }
    assert POSITIONS.withheld_in(DECEMBER) == frozenset()


def test_a_dataset_holds_six_places_or_more_and_leaves_a_digit_before_the_point() -> None:
    assert POSITIONS.value_places == 6
    assert replace(POSITIONS, value_places=37).value_places == 37
    for places in (5, 38):
        with pytest.raises(ValueError, match="places"):
            replace(POSITIONS, value_places=places)


def test_dataset_refuses_an_id_the_catalog_lacks() -> None:
    with pytest.raises(KeyError, match="qcmr_cash"):
        SourceCatalog((QCMR,), (POSITIONS,)).dataset("qcmr_cash")


def test_catalog_refuses_one_dataset_id_twice() -> None:
    with pytest.raises(ValueError, match="qcmr_positions"):
        SourceCatalog((), (POSITIONS, POSITIONS))


def test_a_withheld_record_that_names_nothing_is_refused() -> None:
    (record,) = POSITIONS.withheld
    for build in (
        lambda: replace(record, rows=()),
        lambda: replace(record, columns=()),
        lambda: replace(record, editions=()),
        lambda: replace(record, reason=""),
    ):
        with pytest.raises(ValueError, match="withheld"):
            build()


def test_entry_refuses_an_id_the_catalog_lacks() -> None:
    with pytest.raises(KeyError, match="collections_city"):
        SourceCatalog((QCMR,)).entry("collections_city")


def test_catalog_refuses_one_id_twice() -> None:
    with pytest.raises(ValueError, match="qcmr"):
        SourceCatalog((QCMR, QCMR))


def test_a_capture_names_the_quarter_that_ends_on_its_period_end_and_the_stamp_of_its_url() -> None:
    assert CAPTURE.edition("qcmr") == JUNE_2009
    assert CAPTURE.stamp == "20101001204248"
    assert replace(QCMR, captures=(CAPTURE,)).captures == (CAPTURE,)
    assert QCMR.captures == ()


@pytest.mark.parametrize(
    ("change", "message"),
    [
        pytest.param({"period_end": date(2009, 6, 29)}, "quarter", id="a_day_that_ends_no_quarter"),
        pytest.param(
            {"url": "http://www.phila.gov/pdfs/qcmr_081809.pdf"}, "capture", id="no_capture"
        ),
        pytest.param(
            {"url": CAPTURE.url.replace("id_/", "/")}, "capture", id="a_capture_page_not_its_bytes"
        ),
        pytest.param(
            {"url": CAPTURE.url.replace("20101001204248", "201010012042")},
            "capture",
            id="a_stamp_of_12_digits",
        ),
        pytest.param({"title": ""}, "title", id="no_title"),
        pytest.param({"found_on": ""}, "found_on", id="no_page_that_links_it"),
    ],
)
def test_a_capture_refuses_what_the_watch_could_not_request(
    change: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        replace(CAPTURE, **change)


def test_a_capture_and_a_held_copy_of_a_monthly_series_are_each_the_edition_of_a_month() -> None:
    june = EditionKey("wage_industry", Period(date(2024, 6, 1), date(2024, 6, 30)))
    assert HELD.edition("wage_industry") == june
    assert replace(CAPTURE, period_end=date(2024, 6, 30)).edition("wage_industry") == june


@pytest.mark.parametrize(
    ("change", "message"),
    [
        pytest.param({"period_end": date(2024, 6, 29)}, "month", id="a_day_that_ends_no_month"),
        pytest.param({"title": ""}, "title", id="no_title"),
        pytest.param({"listed_at": "2025-02-11"}, "stamp", id="a_date_that_is_no_stamp"),
        pytest.param({"reason": ""}, "reason", id="no_reason"),
    ],
)
def test_a_held_copy_with_no_month_title_stamp_or_reason_is_refused(
    change: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        replace(HELD, **change)


@pytest.mark.parametrize(
    ("today", "last"),
    [
        pytest.param(date(2026, 12, 30), 2027, id="december"),
        pytest.param(date(2027, 6, 30), 2027, id="the_last_day_of_the_fiscal_year"),
        pytest.param(date(2027, 7, 1), 2028, id="the_first_day_of_the_next"),
    ],
)
def test_a_source_has_one_page_for_each_fiscal_year_from_its_first_edition(
    today: date, last: int
) -> None:
    assert SCHOOL.listing_urls(today) == tuple(
        f"https://www.phila.gov/documents/fy-{year}-school-district-monthly-revenue-collections/"
        for year in range(2015, last + 1)
    )
    assert QCMR.listing_urls(today) == (QCMR.listing_url,)


def test_a_source_that_names_each_of_its_pages_has_those_pages_and_no_other() -> None:
    assert WAGE.listing_urls(date(2030, 1, 1)) == tuple(
        f"https://www.phila.gov/documents/{year}-wage-tax-by-industry/"
        for year in (2023, 2024, 2026)
    )


def test_a_mistitled_file_is_the_edition_of_the_month_it_prints() -> None:
    assert MISTITLED.edition("collections_school") == EditionKey(
        "collections_school", Period(date(2014, 12, 1), date(2014, 12, 31))
    )


@pytest.mark.parametrize(
    ("change", "message"),
    [
        pytest.param({"period_end": date(2014, 12, 30)}, "month", id="a_day_that_ends_no_month"),
        pytest.param({"url": ""}, "url", id="no_url"),
        pytest.param({"reason": ""}, "reason", id="no_reason"),
    ],
)
def test_a_mistitled_file_with_no_month_url_or_reason_is_refused(
    change: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        replace(MISTITLED, **change)
