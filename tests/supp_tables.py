"""The supplemental reports, parsed from the archive, and FY2010 from its word fixtures too."""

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
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.tables import supp_revenues
from datadesk.shell.adapters.cache_dir import DirCache
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import s3_store
from datadesk.shell.ports import Deps
from datadesk.shell.run_parse import run_parse
from datadesk.shell.settings import MissingSettings, load_settings

REVENUES = supp_revenues.TABLE
FY2010 = EditionKey("supplemental", Period(date(2009, 7, 1), date(2010, 6, 30)))


def page(number: int) -> Page:
    return fixture_page(f"{FY2010.stem()}_p{number}")


def snapshot(of: EditionKey = FY2010) -> RepoSnapshot:
    """Return the checkout with an index of one report alone."""
    held = tuple(each for each in repo().index.versions if each.edition == of)
    return replace(repo(), index=ArchiveIndex(held))


def parsed(*pages: Page) -> ParsedDocument:
    document = Document(pages[0].doc_sha256, pages)
    job = ParseJob(document.sha256, REVENUES, ())
    return run_parse_job(job, document, parse_context(job, snapshot()))


def fy2010(documents: Sequence[ParsedDocument], of: RepoSnapshot | None = None) -> CheckedEdition:
    (edition,) = check_all(documents, of or snapshot())
    return edition


def checked(*pages: Page) -> CheckedEdition:
    return fy2010([parsed(*pages)])


def table(*numbers: int) -> Table:
    (only,) = parsed(*map(page, numbers)).tables
    return only


@cache
def report(of: EditionKey = FY2010) -> CheckedEdition:
    """Return an archived report, parsed and checked."""
    try:
        store = s3_store(load_settings(os.environ))
    except MissingSettings as error:
        pytest.skip(f"the report is in the archive bucket: {error}")
    deps = Deps(None, store, PdfPlumberReader(), DirCache(REPO / ".cache/words"), None, None)
    (edition,) = check_all(run_parse(deps, snapshot(of)), snapshot(of))
    return edition


def statements(edition: CheckedEdition) -> dict[str, Table]:
    """Return the revenue statement of each fund of a report, by the fund's id."""
    return {
        str(each.id.part("fund")): each
        for document in edition.parsed
        for each in document.tables
        if each.id.name == REVENUES
    }
