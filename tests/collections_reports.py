"""The two monthly statements, parsed and checked from their word fixtures or from the archive."""

import os
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache

import pytest
from packages.datadesk.tests.core.editions import checked_of, repo
from tests.test_collections_common import fixture_pages
from tests.test_p1_pages import fixture_page
from tests.test_registry_data import REPO

from checkedtables.cells import Amount, Cell
from checkedtables.checks.dsl import CellsEqual, FileCellSel
from checkedtables.table import Finding, Severity, Table
from checkedtables.words import Document, Word
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.checks.series import cross_edition_checks
from datadesk.core.context import ParseContext, ParsedDocument, RepoSnapshot
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, sort_versions
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.periods import month_ending
from datadesk.shell.adapters.cache_dir import DirCache
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import s3_store
from datadesk.shell.ports import Deps
from datadesk.shell.run_parse import run_parse
from datadesk.shell.settings import MissingSettings, load_settings


def pages_of(series: str) -> dict[date, tuple[int, ...]]:
    return {end: pages for (name, end), pages in fixture_pages().items() if name == series}


def version(series: str, end: date) -> DocumentVersion:
    first = fixture_pages()[series, end][0]
    sha = fixture_page(f"{series}_{end:%Y_%m_%d}_p{first}").doc_sha256
    edition = EditionKey(series, month_ending(end))
    return DocumentVersion(sha, edition, "1", (f"https://city.test/{end}.pdf",), "", None, None)


@cache
def snapshot() -> RepoSnapshot:
    held = [version(*edition) for edition in fixture_pages()]
    series = {each.edition.series for each in held}
    others = [each for each in repo().index.versions if each.edition.series not in series]
    return replace(repo(), index=ArchiveIndex(sort_versions((*others, *held))))


def document(series: str, end: date) -> Document:
    numbers = fixture_pages()[series, end]
    pages = tuple(fixture_page(f"{series}_{end:%Y_%m_%d}_p{number}") for number in numbers)
    return Document(version(series, end).sha256, pages)


def job(series: str, end: date) -> ParseJob:
    return ParseJob(version(series, end).sha256, series, ())


def context(series: str, end: date) -> ParseContext:
    return parse_context(job(series, end), snapshot())


def parsed_with(series: str, end: date, repo: RepoSnapshot) -> ParsedDocument:
    each = job(series, end)
    return run_parse_job(each, document(series, end), parse_context(each, repo))


@cache
def parsed(series: str, end: date) -> ParsedDocument:
    return parsed_with(series, end, snapshot())


def turned(series: str, end: date, headings: tuple[str, str]) -> ParsedDocument:
    page, *others = document(series, end).pages

    def printed(heading: str) -> tuple[Word, ...]:
        runs = (page.words[at : at + len(heading.split())] for at in range(len(page.words)))
        return next(run for run in runs if " ".join(word.text for word in run) == heading)

    def middle(heading: tuple[Word, ...]) -> float:
        return (heading[0].box.x0 + heading[-1].box.x1) / 2

    left, right = map(printed, headings)
    by = middle(right) - middle(left)
    moves = {word.ref: by for word in left} | {word.ref: -by for word in right}

    def moved(word: Word) -> Word:
        x = moves.get(word.ref, 0)
        return replace(word, box=replace(word.box, x0=word.box.x0 + x, x1=word.box.x1 + x))

    pages = (replace(page, words=tuple(map(moved, page.words))), *others)
    each = job(series, end)
    return run_parse_job(each, Document(version(series, end).sha256, pages), context(series, end))


@cache
def checked(series: str, end: date) -> CheckedEdition:
    (edition,) = checked_of([parsed(series, end)], snapshot())
    return edition


@cache
def archived(series: str) -> dict[str, CheckedEdition]:
    try:
        store = s3_store(load_settings(os.environ))
    except MissingSettings as error:
        pytest.skip(f"the reports are in the archive bucket: {error}")
    of_series = tuple(v for v in repo().index.versions if v.edition.series == series)
    deps = Deps(None, store, PdfPlumberReader(), DirCache(REPO / ".cache/words"), None, None)
    documents = run_parse(deps, replace(repo(), index=ArchiveIndex(of_series)))
    checked = check_all(documents, repo())
    return {each.version.edition.id(): each for each in checked if each.dataset == series}


def table(series: str, end: date) -> Table:
    (only,) = parsed(series, end).tables
    return only


def cell(series: str, end: date, row: str, column: str) -> Cell:
    of = table(series, end)
    at = [each.name for each in of.columns].index(column)
    (only,) = [each for each in of.rows if str(each.key) == row]
    return only.cells[at]


def amount(series: str, end: date, row: str, column: str) -> Decimal:
    value = cell(series, end, row, column)
    assert isinstance(value, Amount), value
    return value.printed


def blocking(findings: Sequence[Finding]) -> list[Finding]:
    return [finding for finding in findings if finding.severity is Severity.BLOCK]


def deltas(
    series: str, *tables: tuple[DocumentVersion, Table]
) -> dict[str, tuple[FileCellSel, ...]]:
    checks = cross_edition_checks(series, tables, ()).checks
    declared = [each for each in checks if each.id == "month_is_the_change_in_the_year_to_date"]
    cells: dict[str, tuple[FileCellSel, ...]] = {}
    for each in declared:
        assert isinstance(each, CellsEqual) and each.severity is Severity.WARN
        named = tuple(cell for cell in (*each.left, *each.right) if isinstance(cell, FileCellSel))
        cells[str(named[0].row)] = named
    return cells
