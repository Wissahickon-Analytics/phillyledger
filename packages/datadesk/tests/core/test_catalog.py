from dataclasses import replace
from datetime import date

import pytest

from checkedtables.table import RowKey
from datadesk.core.catalog import (
    DatasetSpec,
    ListingShape,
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
SEPTEMBER = EditionKey("qcmr", Period(date(2023, 7, 1), date(2023, 9, 30)))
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
