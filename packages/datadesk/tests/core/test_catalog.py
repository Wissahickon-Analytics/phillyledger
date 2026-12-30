from dataclasses import replace
from datetime import date

import pytest
from packages.datadesk.tests.core.fixtures.collections_pages import DECEMBER_2014_URL

from checkedtables.table import RowKey
from datadesk.core.catalog import (
    Capture,
    DatasetSpec,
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
