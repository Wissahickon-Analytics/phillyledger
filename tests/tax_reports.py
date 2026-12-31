"""The yearly tax reports, parsed and checked from the word fixtures of single pages."""

from dataclasses import replace
from datetime import date
from functools import cache
from typing import NamedTuple

from packages.datadesk.tests.core.editions import checked_of, repo
from tests.test_p1_pages import fixture_page

from checkedtables.table import Table, TableId
from checkedtables.words import Document
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period, sort_versions
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job

BIRT, SALES = "birt_sector", "sales_sector"
TITLES = {
    BIRT: "Business Income and Receipts Tax (BIRT) collections {}",
    SALES: "{} Sales Tax collections",
}


class Report(NamedTuple):
    """One fixture page of a report, whose title names no year but the page's own."""

    series: str
    end: date
    page: int
    table: TableId
    years: str

    def stem(self) -> str:
        return f"{self.series}_{self.end:%Y_%m_%d}_p{self.page}"

    def edition(self) -> str:
        return f"{self.series}:{self.end}:none"


def birt(end: int, page: int, year: int, years: str) -> Report:
    instance = TableId(BIRT, (("tax_year", str(year)),))
    return Report(BIRT, date(end, 12, 31), page, instance, years)


def sales(year: int) -> Report:
    instance = TableId(SALES, (("fiscal_year", str(year)),))
    return Report(SALES, date(year, 6, 30), 1, instance, str(year))


TWO_YEARS, ONE_YEAR = birt(2022, 1, 2022, "2021-2022"), birt(2022, 3, 2018, "2018")
FY2016, FY2017, FY2020 = sales(2016), sales(2017), sales(2020)
REPORTS = (TWO_YEARS, ONE_YEAR, FY2016, FY2017, FY2020)


def document(report: Report) -> Document:
    page = fixture_page(report.stem())
    return Document(page.doc_sha256, (page,))


def version(report: Report, years: str) -> DocumentVersion:
    start = report.end.replace(day=1, month=1)
    if report.series == SALES:
        start = date(report.end.year - 1, 7, 1)
    return DocumentVersion(
        document(report).sha256,
        EditionKey(report.series, Period(start, report.end)),
        "20250101000000",
        (f"https://city.test/{report.stem()}.pdf",),
        TITLES[report.series].format(years),
        None,
        None,
    )


def parsed_as(report: Report, doc: Document, years: str) -> ParsedDocument:
    """Parse `doc` as the file of a report whose title names `years`."""
    return _parsed(report, doc, years)[0]


def checked_as(report: Report, doc: Document) -> CheckedEdition:
    """Parse and check `doc` as the file of a report whose title names the page's own years."""
    parsed, snapshot = _parsed(report, doc, report.years)
    (edition,) = checked_of([parsed], snapshot)
    return edition


def _parsed(report: Report, doc: Document, years: str) -> tuple[ParsedDocument, RepoSnapshot]:
    others = [each for each in repo().index.versions if each.edition.series not in TITLES]
    index = ArchiveIndex(sort_versions((*others, version(report, years))))
    snapshot = replace(repo(), index=index)
    job = ParseJob(doc.sha256, report.series, ())
    return run_parse_job(job, doc, parse_context(job, snapshot)), snapshot


@cache
def checked(report: Report) -> CheckedEdition:
    return checked_as(report, document(report))


def table(report: Report) -> Table:
    ((only,),) = (each.tables for each in checked(report).parsed)
    return only
