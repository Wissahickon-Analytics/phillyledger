"""The reports of the wage tax by residency, parsed and checked from their word fixtures."""

from collections.abc import Mapping
from dataclasses import replace
from importlib import import_module

from packages.datadesk.tests.core.editions import WORDS, checked_of, repo

from checkedtables.words import Document
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import ParsedDocument
from datadesk.core.domain import DocumentVersion
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job

SERIES = "wage_residency"
SUMMARY, DETAIL = "wage_residency_summary", "wage_residency_detail"


def edition(year: int) -> str:
    return f"{SERIES}:{year}-12-31:none"


def version(year: int) -> DocumentVersion:
    (only,) = [each for each in repo().index.versions if each.edition.id() == edition(year)]
    return only


def document(year: int, *pages: int) -> Document:
    stems = (f"{SERIES}_{year}_12_31_p{number}" for number in pages)
    return Document(
        version(year).sha256, tuple(import_module(f"{WORDS}.{stem}").PAGE for stem in stems)
    )


def with_text(doc: Document, changes: Mapping[tuple[int, int], str]) -> Document:
    """Return a file with the words at `changes`, by page and place, printed otherwise."""
    pages = tuple(
        replace(
            page,
            words=tuple(
                replace(word, text=changes.get((page.number, at), word.text))
                for at, word in enumerate(page.words)
            ),
        )
        for page in doc.pages
    )
    return replace(doc, pages=pages)


def places(doc: Document, *texts: str) -> list[tuple[int, int]]:
    """Return the page and the place of the first word of each run that prints `texts`."""
    return [
        (page.number, at)
        for page in doc.pages
        for at in range(len(page.words))
        if tuple(word.text for word in page.words[at : at + len(texts)]) == texts
    ]


def parsed(doc: Document) -> tuple[ParsedDocument, ParsedDocument]:
    """Parse each of the two tables from one file, the summary first."""
    summary, detail = (
        run_parse_job(job, doc, parse_context(job, repo()))
        for job in (ParseJob(doc.sha256, table, ()) for table in (SUMMARY, DETAIL))
    )
    return summary, detail


def checked(doc: Document) -> CheckedEdition:
    (only,) = checked_of(parsed(doc), repo())
    return only
