"""Every word fixture of a released dataset reads as `released_fixtures.tsv` pins it.

Each fixture is read twice by every table of its series and checked as an edition: alone, and within
a file made of every fixture of its own file, since a table of more than one page reads nothing from
one of them. A line of the file holds, for each reading, the count of the page's rows and the first
16 characters of a sha256. It hashes each cell of those rows, the columns of the tables, and every
finding, check result and gate of the reading.

`python -m tests.test_released_fixtures` writes the file from the code of the checkout. The pins
are of `main` before step 12's layers (P8), so write it again only for a reading that a pull
request means to change, and say so there.
"""

import csv
import sys
from collections import defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import replace
from functools import cache
from hashlib import sha256
from typing import NamedTuple, assert_never

import pytest
from packages.datadesk.tests.core.editions import repo
from tests.test_p1_pages import FIXTURE_FOLDER, fixture_page
from tests.test_registry_data import REPO

from checkedtables.cells import Amount, Blank, Cell, Dash, NotApplicable, Text, Unreadable
from checkedtables.checks.engine import Result
from checkedtables.refs import Sha256
from checkedtables.table import Finding, Row, Table
from checkedtables.words import Document, Page
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import ParsedDocument, Waiting
from datadesk.core.domain import ArchiveIndex, DocumentVersion
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.tables.catalog import TABLES

PINS = REPO / "docs/evidence/step-12/released_fixtures.tsv"
SUPPLEMENTAL = "supplemental_"
FIXTURES = tuple(
    sorted(
        path.stem
        for path in (REPO / FIXTURE_FOLDER).glob("*.py")
        if path.stem != "__init__" and not path.stem.startswith(SUPPLEMENTAL)
    )
)


class Pinned(NamedTuple):
    """One fixture: how it reads alone, and within a file made of all the fixtures of its file."""

    fixture: str
    rows_alone: str
    alone: str
    rows_in_its_file: str
    in_its_file: str


def cell_text(cell: Cell) -> str:
    match cell:
        case Amount():
            shown: tuple[object, ...] = (
                cell.printed,
                cell.text,
                cell.source,
                cell.reading,
                cell.review_id,
                *cell.marks,
            )
        case Dash():
            shown = (cell.text, cell.meaning, cell.rule_id, cell.review_id)
        case NotApplicable() | Text():
            shown = (cell.text,)
        case Unreadable():
            shown = (cell.text, cell.reason, cell.accepted_by)
        case Blank():
            return "Blank"
        case _:
            assert_never(cell)
    words = " ".join(f"{word.index}.{word.child}" for word in cell.words)
    return f"{type(cell).__name__} {shown!r} {words}"


def table_lines(table: Table) -> Iterator[str]:
    yield f"{table.id} {table.era} {table.pages}"
    for column in table.columns:
        yield f"{column.name} {column.kind} {column.caption!r} {column.printed}"


def row_lines(row: Row) -> Iterator[str]:
    label = f"{row.label} {[word.index for word in row.label_words]}"
    yield f"{row.key} {row.kind} {label} {row.parent} {row.entity} {row.unit}"
    yield from map(cell_text, row.cells)


def finding_line(finding: Finding) -> str:
    return (
        f"{finding.severity} {finding.code} {finding.subject} {finding.message} {finding.page} "
        f"{finding.doc_sha256}"
    )


def result_line(result: Result) -> str:
    key = result.key
    return (
        f"{key.check_id} {key.table} {key.row} {key.column} {result.outcome} {result.residual} "
        f"{result.severity}"
    )


def outcome_lines(
    documents: Sequence[ParsedDocument], editions: Sequence[CheckedEdition]
) -> Iterator[str]:
    for document in documents:
        result = document.result
        assert not isinstance(result, Waiting)
        yield f"{document.table} {type(result).__name__}"
        yield from map(finding_line, result.findings)
    for edition in editions:
        gate = edition.gate
        yield f"{edition.dataset} {gate.passed}"
        yield from map(result_line, edition.report.results)
        yield from map(finding_line, edition.report.findings)
        for acknowledged in (gate.covered, gate.unused, gate.mismatched, gate.refused):
            yield str(len(acknowledged))


def hashed(lines: Sequence[str]) -> str:
    return sha256("\n".join(lines).encode()).hexdigest()[:16]


@cache
def version_of(sha: Sha256) -> DocumentVersion:
    (version,) = (each for each in repo().index.versions if each.sha256 == sha)
    return version


def read(*pages: Page) -> tuple[list[str], list[Table]]:
    """Return the outcome of each table of the pages' series, and the tables they give."""
    version = version_of(pages[0].doc_sha256)
    snapshot = replace(repo(), index=ArchiveIndex((version,)))
    document = Document(version.sha256, pages)
    jobs = [
        ParseJob(version.sha256, each.name, ())
        for each in TABLES
        if each.series == version.edition.series
    ]
    parsed = [run_parse_job(job, document, parse_context(job, snapshot)) for job in jobs]
    editions = [each for each in check_all(parsed, snapshot) if each.parsed]
    return [*outcome_lines(parsed, editions)], [table for each in parsed for table in each.tables]


@cache
def files() -> dict[Sha256, tuple[str, ...]]:
    """Return the fixtures of each file, in page order."""
    found: dict[Sha256, list[str]] = defaultdict(list)
    for stem in sorted(FIXTURES, key=lambda stem: fixture_page(stem).number):
        found[fixture_page(stem).doc_sha256].append(stem)
    return {sha: tuple(stems) for sha, stems in found.items()}


@cache
def read_whole(sha: Sha256) -> tuple[list[str], list[Table]]:
    return read(*map(fixture_page, files()[sha]))


def pinned_as(stem: str) -> Pinned:
    page = fixture_page(stem)
    shown: list[str] = []
    for outcome, tables in (read(page), read_whole(page.doc_sha256)):
        rows = [(table, row) for table in tables for row in table.rows if row.page == page.number]
        cells = [line for table, row in rows for line in (str(table.id), *row_lines(row))]
        columns = [line for table in tables for line in table_lines(table)]
        shown += str(len(rows)), hashed((*outcome, *columns, *cells))
    return Pinned(stem, *shown)


@cache
def pins() -> dict[str, Pinned]:
    with PINS.open(encoding="utf-8", newline="") as file:
        header, *lines = csv.reader(file, delimiter="\t")
    assert tuple(header) == Pinned._fields
    return {line[0]: Pinned(*line) for line in lines}


def test_each_released_fixture_is_pinned() -> None:
    assert tuple(pins()) == FIXTURES


@pytest.mark.parametrize("stem", FIXTURES)
def test_released_fixtures_read_as_before(stem: str) -> None:
    assert pinned_as(stem) == pins()[stem]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(Pinned._fields)
    writer.writerows(map(pinned_as, FIXTURES))
