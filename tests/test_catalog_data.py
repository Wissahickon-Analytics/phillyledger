from datetime import date
from importlib.resources import files
from pathlib import Path

from packages.datadesk.tests.core.fixtures.collections_pages import page, row
from packages.datadesk.tests.core.fixtures.wage_pages import WAGE_2024
from tests.test_fy2013_counts import listed
from tests.test_positions_release import apart_from_june_2026
from tests.test_qcmr_cash import UNDER_OVER_REASON, UNDER_OVER_ROWS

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
from datadesk.core.domain import ArchiveIndex, EditionKey, Holding, Period, Stage, Via
from datadesk.core.index import parse_index
from datadesk.core.listings import Listing, parse_listing
from datadesk.core.tables.catalog import TABLES
from datadesk.core.vintage import VintagePolicy
from datadesk.core.watch import plan_watch
from datadesk.shell.loaders.catalog import load_catalog

CATALOG = files("datadesk") / "data" / "catalog.toml"
INDEX = files("datadesk") / "data" / "index.jsonl"
BIB_INVENTORY = Path(__file__).parents[1] / "docs" / "evidence" / "inventory" / "bib.tsv"
PRIOR = ("prior_general", "prior_other", "prior_total")
WITHIN_ONE_EDITION = (
    "Every check of the release compares cells within one edition. Comparisons across "
    "editions run at WARN and decide nothing."
)
REPORTS_OF_2006 = (
    "The reports for September 30 and December 31, 2006, the editions qcmr:2006-09-30:none and "
    "qcmr:2006-12-31:none, are withheld, so this release holds no row of them. They print Table "
    "P-1 for the General Fund alone, a form that this dataset does not hold. The dataset "
    "qcmr_personal_services has the full-time positions of the General Fund that Table O-3 of the "
    "same reports prints."
)
POLICE_OF_2007 = (
    "The reports for March 31 and June 30, 2007, the editions qcmr:2007-03-31:none and "
    "qcmr:2007-06-30:none, print the adopted budget of the civilian and the uniformed positions of "
    "Police the other way round from the reports after them: under General, 6,524 civilian and 884 "
    "uniformed. The report for June 30, 2007 does the same with its month-end actual under "
    "General, 6,612 civilian and 812 uniformed, where the report for September 30, 2007 prints 812 "
    "civilian and 6,612 uniformed for that day. Each number is published on the row where its page "
    "prints it."
)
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
PARKS = (
    "The three prior-year cells of Parks and Recreation equal the June 30, 2010 cells of "
    "Recreation in the 2010-06-30 edition, and no page prints a note."
)

DECEMBER_2014_REASON = (
    "The City's pages of FY2015 and FY2016 both list this file as December 2015 School District "
    "revenue collections, and its page 1 prints MONTH OF DECEMBER under FY2015, which is December "
    "2014. Neither page lists a report of December 2015."
)
OTHER_FUNDS_OF_2025 = (
    "The report prints these counts under Fiscal Year 2026 Year End Actual, and each differs "
    "from the count of June 30, 2026 that the 2026-06-30 edition prints. In 30 of these 32 "
    "rows the Other count is the one that the 2026-06-30 edition prints for June 30, 2025, a "
    "year too early. The Other counts of Human Services and of the total of all funds, 1,049 "
    "and 6,446, are each 10 below the counts for that day, 1,059 and 6,456. Each Total adds "
    "its row's Other count to the General Fund count of June 30, 2026. No page prints a note "
    "about it. The counts of June 30, 2026 are in the 2026-06-30 edition, such as 740 in "
    "Other for Streets, where this report prints 674."
)
OTHER_FUNDS_OF_2011 = (
    "These four reports print these counts under Fiscal Year 2012 Year End Actual, and each "
    "differs from the count of June 30, 2012 that the 2012-06-30 edition prints. The Other "
    "column is a year old. In all 62 rows of the table it holds the count that the 2011-06-30 "
    "edition prints for June 30, 2011, and in the 30 rows withheld here that count is not the "
    "one of June 30, 2012. Each Total adds its row's Other count to the General Fund count of "
    "June 30, 2012. No page of the table prints a note about it. The counts of June 30, 2012 are "
    "in the 2012-06-30 edition, such as 830 in Other and 1,634 in Total for Human Services, where "
    "these reports print 48 and 852."
)


def fonts_of_september_2026(tables: str) -> str:
    return (
        "The report of September 30, 2026 does not say which characters some of its fonts draw. "
        f"Each character of {tables} in one of those fonts was named by the same shape in the "
        "City's reports of March 31 and June 30, 2026."
    )


def catalog() -> SourceCatalog:
    loaded = load_catalog(CATALOG.read_text(encoding="utf-8"))
    assert isinstance(loaded, SourceCatalog), loaded
    return loaded


def test_the_catalog_loads_with_the_four_sources_of_steps_3_to_9() -> None:
    assert catalog().entries[:4] == (
        SourceEntry(
            id="qcmr",
            series="qcmr",
            shape=ListingShape.DOCUMENT_FINDER,
            listing_url="https://api.phila.gov/phila/document-finder/v1/151831",
            category="Quarterly City Managers Report",
            first_period_end=date(2006, 9, 30),
            captures=(
                Capture(
                    period_end=date(2006, 9, 30),
                    url="https://web.archive.org/web/20101001204541id_/"
                    "http://www.phila.gov/finance/pdfs/Quarterly_City_Manag2.pdf",
                    title="Quarterly City Managers Report - September 30, 2006",
                    found_on="https://web.archive.org/web/20101223203003/"
                    "http://www.phila.gov/finance/reports-Quarterly.html",
                ),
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
        SourceEntry(
            id="bib",
            series="bib",
            shape=ListingShape.DOCUMENT_FINDER,
            listing_url="https://api.phila.gov/phila/document-finder/v1/151831",
            category="Budget in Brief",
            first_period_end=date(2009, 6, 30),
        ),
        SourceEntry(
            id="collections_city",
            series="collections_city",
            shape=ListingShape.PHILA_DOCUMENTS,
            listing_url="https://www.phila.gov/documents/"
            "fy-{fiscal_year}-city-monthly-revenue-collections/",
            category="",
            first_period_end=date(2014, 7, 31),
        ),
        SourceEntry(
            id="collections_school",
            series="collections_school",
            shape=ListingShape.PHILA_DOCUMENTS,
            listing_url="https://www.phila.gov/documents/"
            "fy-{fiscal_year}-school-district-monthly-revenue-collections/",
            category="",
            first_period_end=date(2014, 7, 31),
            mistitled=(
                Mistitled(
                    url="https://www.phila.gov/media/20151216101254/"
                    "School-District-Monthly-Revenue-Collections-FY-2015-December.pdf",
                    period_end=date(2014, 12, 31),
                    reason=DECEMBER_2014_REASON,
                ),
            ),
        ),
    )


def test_the_catalog_s_last_source_is_the_supplemental_reports_of_the_same_feed() -> None:
    assert catalog().entries[9:] == (
        SourceEntry(
            id="supplemental",
            series="supplemental",
            shape=ListingShape.DOCUMENT_FINDER,
            listing_url="https://api.phila.gov/phila/document-finder/v1/151831",
            category="Supplemental Report of Revenues and Obligations",
            first_period_end=date(2003, 6, 30),
        ),
    )


def test_the_five_tax_sources_read_the_29_listing_pages() -> None:
    pages = {
        source.id: source.listing_urls(date(2026, 12, 30)) for source in catalog().entries[4:9]
    }
    assert {source: len(urls) for source, urls in pages.items()} == {
        "wage_industry": 13,
        "rtt": 13,
        "wage_residency": 1,
        "birt_sector": 1,
        "sales_sector": 1,
    }
    years = {"wage_industry": range(2014, 2027), "rtt": range(2013, 2026)}
    unnamed = "https://www.phila.gov/documents/wage-tax-by-industry/"
    for source, expected in years.items():
        found = ["2016" if url == unnamed else url.split("/")[4][:4] for url in pages[source]]
        assert found == [str(year) for year in expected]


def test_each_reused_wage_address_is_asked_for_as_the_newer_of_the_two_reports_it_names() -> None:
    source = catalog().entry("wage_industry")
    media = "https://www.phila.gov/media"
    december = f"{media}/20230616104707/Wage-Tax-industry-report-July-to-December.pdf"
    march = f"{media}/20241022122308/Wage-Tax-industry-report-July-to-March.pdf"
    june = f"{media}/20250211140116/Wage-Tax-industry-report-July-to-June.pdf"
    pages = {
        "2023": page(row(december, "July to December FY2023 Wage Taxes")),
        "2024": WAGE_2024,
        "2026": page(
            row(june, "July to June FY2026 Wage Taxes"),
            row(march, "July to March FY2026 Wage Taxes"),
        ),
    }
    listings = [
        parse_listing(source, f"https://www.phila.gov/documents/{year}-wage-tax-by-industry/", html)
        for year, html in pages.items()
    ]
    read = [listing for listing in listings if isinstance(listing, Listing)]
    assert read == listings
    fetch = plan_watch(catalog(), read, ArchiveIndex(()), date(2026, 12, 30)).fetch
    wayback = "https://web.archive.org/web"
    assert [
        (r.edition.id(), r.title, r.url, r.via) for r in fetch if "September" not in r.title
    ] == [
        (
            "wage_industry:2022-12-31:none",
            "July to December FY2023 Wage Taxes",
            f"{wayback}/20240718150228id_/{december}",
            Via.WAYBACK,
        ),
        (
            "wage_industry:2023-12-31:none",
            "July to December FY2024 Wage Taxes",
            december,
            Via.PUBLISHER,
        ),
        (
            "wage_industry:2024-03-31:none",
            "July to March FY2024 Wage Taxes",
            f"{wayback}/20250323105439id_/{march}",
            Via.WAYBACK,
        ),
        (
            "wage_industry:2024-06-30:none",
            "July to June FY2024 Wage Taxes",
            "sha256:0caf83faa00d9db3b6a41a20d9afac7a92d9ac4b31f317d14c463a0ef8f6c3a8",
            Via.MANUAL,
        ),
        (
            "wage_industry:2026-03-31:none",
            "July to March FY2026 Wage Taxes",
            march,
            Via.PUBLISHER,
        ),
        (
            "wage_industry:2026-06-30:none",
            "July to June FY2026 Wage Taxes",
            june,
            Via.PUBLISHER,
        ),
    ]


def test_the_index_holds_the_19_adopted_books() -> None:
    header, *lines = BIB_INVENTORY.read_text(encoding="utf-8").splitlines()
    rows = [dict(zip(header.split("\t"), line.split("\t"), strict=True)) for line in lines]
    assert [row["edition"] for row in rows] == [
        f"bib:{year}-06-30:adopted" for year in range(2009, 2028)
    ]
    books = [
        v
        for v in parse_index(INDEX.read_text(encoding="utf-8")).versions
        if v.edition.series == "bib"
    ]
    adopted = [
        EditionKey("bib", Period(date(year - 1, 7, 1), date(year, 6, 30)), Stage.ADOPTED)
        for year in range(2009, 2028)
    ]
    assert [(v.edition, v.sha256) for v in books] == [
        (edition, row["sha256"]) for edition, row in zip(adopted, rows, strict=True)
    ]
    assert {(v.edition.stage, v.holding, v.via) for v in books} == {
        (Stage.ADOPTED, Holding.WHOLE, Via.PUBLISHER)
    }


def test_each_dataset_of_the_tables_has_one_spec_that_names_its_tables() -> None:
    datasets = {table.dataset for table in TABLES}
    assert {spec.id for spec in catalog().datasets} == datasets
    for spec in catalog().datasets:
        assert spec.tables == tuple(table.name for table in TABLES if table.dataset == spec.id)


def test_each_tax_dataset_names_its_policy() -> None:
    assert {
        spec.id: spec.vintage
        for spec in catalog().datasets
        if spec.vintage is not VintagePolicy.ALL_VINTAGES
    } == {
        "birt_sector": VintagePolicy.NEWEST_COVERING,
        "sales_sector": VintagePolicy.CURRENT_COLUMN,
        "wage_residency": VintagePolicy.NEWEST_COVERING,
        "rtt": VintagePolicy.CURRENT_COLUMN,
        "wage_industry": VintagePolicy.CURRENT_COLUMN,
    }


def test_positions_withholds_the_prior_year_cells_of_eight_records() -> None:
    assert catalog().dataset("qcmr_positions") == DatasetSpec(
        id="qcmr_positions",
        tables=("qcmr_positions",),
        vintage=VintagePolicy.ALL_VINTAGES,
        notes=(
            WITHIN_ONE_EDITION,
            REPORTS_OF_2006,
            POLICE_OF_2007,
            fonts_of_september_2026("this table"),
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
            Withheld(
                rows=tuple(
                    RowKey.parse(row)
                    for row in sorted({row for _, row, _ in apart_from_june_2026()})
                ),
                columns=("prior_other", "prior_total"),
                editions=("qcmr:2026-09-30:none",),
                reason=OTHER_FUNDS_OF_2025,
            ),
            Withheld(
                rows=tuple(
                    RowKey.parse(row) for row in sorted({line["row_key"] for line in listed()})
                ),
                columns=("prior_other", "prior_total"),
                editions=(
                    "qcmr:2012-09-30:none",
                    "qcmr:2012-12-31:none",
                    "qcmr:2013-03-31:none",
                    "qcmr:2013-06-30:none",
                ),
                reason=OTHER_FUNDS_OF_2011,
            ),
        ),
    )


def test_cash_withholds_the_under_over_column_of_fy2010_q4() -> None:
    assert catalog().dataset("qcmr_cash") == DatasetSpec(
        id="qcmr_cash",
        tables=(
            "qcmr_cash_revenue",
            "qcmr_cash_expense",
            "qcmr_cash_lifecycle",
            "qcmr_cash_balances",
        ),
        vintage=VintagePolicy.ALL_VINTAGES,
        notes=(WITHIN_ONE_EDITION, fonts_of_september_2026("these tables")),
        withheld=(
            Withheld(
                rows=UNDER_OVER_ROWS,
                columns=("under_over",),
                editions=("qcmr:2010-06-30:none",),
                reason=UNDER_OVER_REASON,
            ),
        ),
    )
