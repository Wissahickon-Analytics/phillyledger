"""The Budget in Brief's fund statements, parsed from their word fixtures or from the archive."""

import os
from collections.abc import Callable, Iterator
from csv import DictReader
from dataclasses import replace
from functools import cache

import pytest
from packages.datadesk.tests.core.editions import checked_of, repo
from tests.test_p1_pages import fixture_page
from tests.test_registry_data import REPO, versions

from checkedtables.table import Row, RowKind, Table
from checkedtables.words import Document, Page
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import Failed, ParseContext, Parsed, ParsedDocument
from datadesk.core.domain import ArchiveIndex
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.tables import bib_fund_summary, bib_revenue_schedule
from datadesk.shell.adapters.cache_dir import DirCache
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import s3_store
from datadesk.shell.ports import Deps
from datadesk.shell.run_parse import run_parse
from datadesk.shell.settings import MissingSettings, load_settings

DATASET = "bib_fund_statements"
SUMMARY = bib_fund_summary.TABLE
SCHEDULE = bib_revenue_schedule.TABLE
TABLES = (SUMMARY, SCHEDULE)
BOOKS = tuple(range(2009, 2028))
TEXT_BOOKS = (2009, 2010, *range(2016, 2028))
SUMMARY_FIXTURES = {2009: 19, 2017: 21, 2018: 21, 2024: 19, 2025: 44, 2027: 17}
SCHEDULE_FIXTURES = (
    (2009, 48),
    (2010, 55),
    (2016, 55),
    (2018, 52),
    (2021, 23),
    (2022, 25),
    (2023, 70),
    (2024, 69),
    (2025, 19),
    (2025, 34),
    (2026, 34),
    (2027, 19),
    (2027, 26),
    (2027, 27),
)
STATEMENT_PAGES = {*SUMMARY_FIXTURES.items(), *SCHEDULE_FIXTURES}
PANEL_PAGES = {
    (SUMMARY, 2011): (62, 70),
    (SUMMARY, 2012): (58,),
    (SUMMARY, 2013): (50, 73),
    (SUMMARY, 2015): (69,),
    (SCHEDULE, 2011): (59,),
    (SCHEDULE, 2014): (51,),
}
SCAN_FIXTURES = {
    *((table, year, page) for (table, year), pages in PANEL_PAGES.items() for page in pages),
    *((SCHEDULE, 2011, page) for page in (26, 27, 31)),
    *((SCHEDULE, 2014, 53), (SCHEDULE, 2015, 51), (SCHEDULE, 2015, 54)),
}
SCAN_PAGES = {(year, page) for _, year, page in SCAN_FIXTURES}
VALUES = ("actual", "original_budget", "current_estimate", "budget", "increase", "percent")


def edition(year: int) -> str:
    return f"bib:{year}-06-30:adopted"


def year_of(edition: CheckedEdition) -> int:
    return edition.version.edition.period.end.year


def statement_page(year: int, page: int) -> Page:
    return fixture_page(f"bib_{year}_06_30_adopted_p{page}")


def context(table: str, year: int) -> ParseContext:
    return parse_context(ParseJob(versions()[edition(year)].sha256, table, ()), repo())


def with_readings_of(ctx: ParseContext, pages: tuple[Page, ...]) -> ParseContext:
    """Leave out the readings of the book's other pages, which a parse of a few pages lacks."""
    numbers = {page.number for page in pages}
    own = tuple(each for each in ctx.cell_records.readings if each.page in numbers)
    return replace(ctx, cell_records=replace(ctx.cell_records, readings=own))


def parsed(
    table: str,
    year: int,
    *pages: Page,
    change: Callable[[ParseContext], ParseContext] = lambda ctx: ctx,
) -> ParsedDocument:
    sha = versions()[edition(year)].sha256
    job = ParseJob(sha, table, ())
    ctx = with_readings_of(change(context(table, year)), pages)
    return run_parse_job(job, Document(sha, pages), ctx)


def codes_of(document: ParsedDocument) -> list[str]:
    assert isinstance(document.result, Parsed | Failed), document.result
    return [finding.code for finding in document.result.findings]


def checked(*documents: ParsedDocument) -> CheckedEdition:
    (book,) = checked_of(documents, repo())
    return book


@cache
def every_book() -> dict[int, CheckedEdition]:
    """Return the statements of each book of the archive, checked, by its fiscal year."""
    try:
        store = s3_store(load_settings(os.environ))
    except MissingSettings as error:
        pytest.skip(f"the books are in the archive bucket: {error}")
    held = tuple(each for each in repo().index.versions if each.edition.series == "bib")
    deps = Deps(None, store, PdfPlumberReader(), DirCache(REPO / ".cache/words"), None, None)
    documents = run_parse(deps, replace(repo(), index=ArchiveIndex(held)))
    return {year_of(each): each for each in check_all(documents, repo()) if each.dataset == DATASET}


def tables_of(book: CheckedEdition, name: str) -> Iterator[Table]:
    for document in book.parsed:
        yield from (table for table in document.tables if table.id.name == name)


def lines_of(table: Table) -> list[Row]:
    return [row for row in table.rows if row.kind is not RowKind.HEADING]


def evidence(name: str) -> list[dict[str, str]]:
    with (REPO / "docs/evidence" / name).open(encoding="utf-8", newline="") as file:
        return list(DictReader(file, delimiter="\t"))
