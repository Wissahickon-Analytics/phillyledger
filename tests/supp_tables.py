"""The supplemental reports, parsed from the archive, and some of their pages from word fixtures."""

import os
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from functools import cache

import pytest
from packages.datadesk.tests.core.editions import repo
from tests.test_p1_pages import fixture_page
from tests.test_registry_data import REPO

from checkedtables.table import Table
from checkedtables.words import Document, Page
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.domain import ArchiveIndex, EditionKey, Period
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job, text_layer_job
from datadesk.core.tables import supp_activity, supp_by_source, supp_revenues, supp_summaries
from datadesk.shell.adapters.cache_dir import DirCache
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import s3_store
from datadesk.shell.ports import Deps, ObjectStore
from datadesk.shell.run_parse import extract_words, merged_document, run_parse
from datadesk.shell.settings import MissingSettings, load_settings

REVENUES = supp_revenues.TABLE
SOURCES = supp_by_source.TABLE
REVENUE_SUMMARY = supp_summaries.REVENUES
ACTIVITY_SUMMARY = supp_summaries.ACTIVITY
FUND_CLASSES = supp_activity.FUND_CLASSES
AGENCY_CLASSES = supp_activity.AGENCY_CLASSES
TABLES = (REVENUES, SOURCES, REVENUE_SUMMARY, ACTIVITY_SUMMARY, FUND_CLASSES, AGENCY_CLASSES)


def fiscal(year: int) -> EditionKey:
    """Return the report of a fiscal year, which ends on June 30 of it."""
    return EditionKey("supplemental", Period(date(year - 1, 7, 1), date(year, 6, 30)))


FY2010 = fiscal(2010)
REPORTS = tuple(map(fiscal, range(2003, 2026)))
CACHE = DirCache(REPO / ".cache/words")


def page(number: int, year: int = 2010) -> Page:
    return fixture_page(f"{fiscal(year).stem()}_p{number}")


def snapshot(of: EditionKey = FY2010) -> RepoSnapshot:
    """Return the checkout with an index of one report alone."""
    held = tuple(each for each in repo().index.versions if each.edition == of)
    return replace(repo(), index=ArchiveIndex(held))


def snapshot_of(pages: Sequence[Page]) -> RepoSnapshot:
    """Return the checkout with an index of the report that pages come from."""
    (of,) = (each for each in repo().index.versions if each.sha256 == pages[0].doc_sha256)
    return snapshot(of.edition)


def parsed(*pages: Page, of: str = REVENUES) -> ParsedDocument:
    document = Document(pages[0].doc_sha256, pages)
    job = ParseJob(document.sha256, of, ())
    return run_parse_job(job, document, parse_context(job, snapshot_of(pages)))


def of_tables(of: RepoSnapshot, tables: frozenset[str]) -> RepoSnapshot:
    """Return a checkout whose dataset holds some of the operating tables alone."""
    specs = tuple(
        replace(each, tables=tuple(name for name in each.tables if name in tables))
        if REVENUES in each.tables
        else each
        for each in of.catalog.datasets
    )
    return replace(of, catalog=replace(of.catalog, datasets=specs))


def fy2010(documents: Sequence[ParsedDocument], of: RepoSnapshot | None = None) -> CheckedEdition:
    """Return some parses of a report checked as if its dataset held no other table."""
    given = frozenset(each.table for each in documents)
    (edition,) = check_all(documents, of_tables(of or snapshot(), given))
    return edition


def checked(*pages: Page, of: str = REVENUES) -> CheckedEdition:
    return fy2010([parsed(*pages, of=of)], snapshot_of(pages))


def table(*numbers: int, year: int = 2010, of: str = REVENUES) -> Table:
    (only,) = parsed(*(page(number, year) for number in numbers), of=of).tables
    return only


def archive_store() -> ObjectStore:
    try:
        return s3_store(load_settings(os.environ))
    except MissingSettings as error:
        pytest.skip(f"the report is in the archive bucket: {error}")


@cache
def report(of: EditionKey = FY2010) -> CheckedEdition:
    """Return an archived report, parsed and checked."""
    deps = Deps(None, archive_store(), PdfPlumberReader(), CACHE, None, None)
    (edition,) = check_all(run_parse(deps, snapshot(of)), snapshot(of))
    return edition


def archived_words(of: EditionKey) -> Document:
    """Return the words of every page of an archived report."""
    (version,) = snapshot(of).index.versions
    reader = PdfPlumberReader()
    job = text_layer_job(version.sha256, (), (), reader.tool())
    extract_words(archive_store(), reader, CACHE, [job])
    return merged_document(CACHE, [job.cache_key])


def statements(edition: CheckedEdition, of: str = REVENUES) -> dict[str, Table]:
    """Return the statement of each fund of a report in one table, by the fund's id.

    The one statement of a summary has no fund.
    """
    return {
        dict(each.id.instance).get("fund", ""): each
        for document in edition.parsed
        for each in document.tables
        if each.id.name == of
    }
