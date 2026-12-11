from datetime import date
from importlib.resources import files

from checkedtables.table import RowKey
from datadesk.core.catalog import (
    Capture,
    DatasetSpec,
    ListingShape,
    SourceCatalog,
    SourceEntry,
    Withheld,
)
from datadesk.core.tables.catalog import TABLES
from datadesk.core.vintage import VintagePolicy
from datadesk.shell.loaders.catalog import load_catalog

CATALOG = files("datadesk") / "data" / "catalog.toml"
PRIOR = ("prior_general", "prior_other", "prior_total")
FOOTNOTE = (
    'Each FY2024 edition prints the footnote "In FY23 and prior, positions for the Department '
    'of Aviation was reported under the Department of Commerce."'
)
EDUCATION = (
    "The three prior-year cells equal the June 30, 2024 cells of Office of Children and "
    "Families in the 2024-06-30 edition, and no page prints a note."
)
SCHOOLS = (
    "The three prior-year cells equal the June 30, 2019 cells of Office of Community Schools "
    "and Pre-K in the 2019-06-30 edition, and no page prints a note."
)
FAMILIES = (
    "The three prior-year cells equal the June 30, 2020 cells of Office of Education in the "
    "2020-06-30 edition, and no page prints a note."
)
COMMERCE = (
    "The three prior-year cells of Commerce equal the June 30, 2008 cells of City Rep. / "
    "Commerce in the 2008-06-30 edition, and no page prints a note."
)
FY2008_Q2 = (
    "FY2008 Q2, the edition qcmr:2007-12-31:none, is withheld, so this release holds no row of "
    "it. Ink fills the 5s, 6s and 8s of the City's scan of its Table P-1, so 40 of its cells "
    "take no value and four of its checks fail that no acknowledgment covers. It waits for a "
    "review."
)
PARKS = (
    "The three prior-year cells of Parks and Recreation equal the June 30, 2010 cells of "
    "Recreation in the 2010-06-30 edition, and no page prints a note."
)


def catalog() -> SourceCatalog:
    loaded = load_catalog(CATALOG.read_text(encoding="utf-8"))
    assert isinstance(loaded, SourceCatalog), loaded
    return loaded


def test_the_catalog_loads_with_its_qcmr_entry() -> None:
    assert catalog().entries == (
        SourceEntry(
            id="qcmr",
            series="qcmr",
            shape=ListingShape.DOCUMENT_FINDER,
            listing_url="https://api.phila.gov/phila/document-finder/v1/151831",
            category="Quarterly City Managers Report",
            first_period_end=date(2007, 9, 30),
            captures=(
                Capture(
                    period_end=date(2009, 6, 30),
                    url="https://web.archive.org/web/20101001204248id_/"
                    "http://www.phila.gov/pdfs/qcmr_081809.pdf",
                    title="Quarterly City Managers Report - June 30, 2009",
                    found_on="https://web.archive.org/web/20101223203003/"
                    "http://www.phila.gov/finance/reports-Quarterly.html",
                ),
            ),
        ),
    )


def test_each_dataset_of_the_tables_has_one_spec_that_names_its_tables() -> None:
    datasets = {table.dataset for table in TABLES}
    assert {spec.id for spec in catalog().datasets} == datasets
    for spec in catalog().datasets:
        assert spec.tables == tuple(table.name for table in TABLES if table.dataset == spec.id)


def test_positions_withholds_the_prior_year_cells_of_decisions_23_and_32() -> None:
    assert catalog().dataset("qcmr_positions") == DatasetSpec(
        id="qcmr_positions",
        tables=("qcmr_positions",),
        vintage=VintagePolicy.ALL_VINTAGES,
        notes=(
            "Every check compares cells within one edition, and no check compares a value "
            "across editions.",
            FY2008_Q2,
        ),
        withheld=(
            Withheld(
                rows=(RowKey.of(dept="phl_dept_commerce"), RowKey.of(dept="phl_dept_aviation")),
                columns=PRIOR,
                editions=(
                    "qcmr:2023-09-30:none",
                    "qcmr:2023-12-31:none",
                    "qcmr:2024-03-31:none",
                    "qcmr:2024-06-30:none",
                ),
                reason=FOOTNOTE,
            ),
            Withheld(
                rows=(RowKey.of(dept="phl_dept_office_of_education"),),
                columns=PRIOR,
                editions=(
                    "qcmr:2024-09-30:none",
                    "qcmr:2024-12-31:none",
                    "qcmr:2025-03-31:none",
                    "qcmr:2025-06-30:none",
                ),
                reason=EDUCATION,
            ),
            Withheld(
                rows=(RowKey.of(dept="phl_dept_office_of_education"),),
                columns=PRIOR,
                editions=(
                    "qcmr:2019-09-30:none",
                    "qcmr:2019-12-31:none",
                    "qcmr:2020-03-31:none",
                    "qcmr:2020-06-30:none",
                ),
                reason=SCHOOLS,
            ),
            Withheld(
                rows=(RowKey.of(dept="phl_dept_office_of_children_and_families"),),
                columns=PRIOR,
                editions=(
                    "qcmr:2020-09-30:none",
                    "qcmr:2020-12-31:none",
                    "qcmr:2021-03-31:none",
                    "qcmr:2021-06-30:none",
                ),
                reason=FAMILIES,
            ),
            Withheld(
                rows=(RowKey.of(group="commerce_with_aviation"),),
                columns=PRIOR,
                editions=(
                    "qcmr:2008-09-30:none",
                    "qcmr:2008-12-31:none",
                    "qcmr:2009-03-31:none",
                    "qcmr:2009-06-30:none",
                ),
                reason=COMMERCE,
            ),
            Withheld(
                rows=(RowKey.of(dept="phl_dept_parks_and_recreation"),),
                columns=PRIOR,
                editions=(
                    "qcmr:2010-09-30:none",
                    "qcmr:2010-12-31:none",
                    "qcmr:2011-03-31:none",
                    "qcmr:2011-06-30:none",
                ),
                reason=PARKS,
            ),
        ),
    )
