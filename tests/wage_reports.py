"""The wage reports, parsed and checked from word fixtures of single pages.

`REPORTS` has a page of each window from a text layer, and `SCAN` the two pages of December 2023,
whose words come from OCR (WAGE-Q15). Table 3 of `SEPTEMBER_2014` prints captions with no space
between them.
"""

from collections.abc import Mapping
from dataclasses import replace
from datetime import date
from functools import cache
from typing import NamedTuple

from packages.datadesk.tests.core.editions import checked_of, repo
from tests.test_p1_pages import fixture_page

from checkedtables.table import Table, TableId
from checkedtables.words import Document
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import ParseContext, RepoSnapshot
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.vocab import Window

WAGE = "wage_industry"


class Report(NamedTuple):
    """One fixture page of a month's report, and the window of its table."""

    end: date
    page: int
    window: Window

    def stem(self) -> str:
        return f"{WAGE}_{self.end:%Y_%m_%d}_p{self.page}"

    def edition(self) -> str:
        return f"{WAGE}:{self.end}:none"


JANUARY_2014 = Report(date(2014, 1, 31), 1, Window.MONTH)
JANUARY_2016 = Report(date(2016, 1, 31), 3, Window.FISCAL_YTD)
SEPTEMBER_2014 = Report(date(2014, 9, 30), 4, Window.CALENDAR_YTD)
SEPTEMBER_2021 = Report(date(2021, 9, 30), 3, Window.CALENDAR_YTD)
DECEMBER_2022 = Report(date(2022, 12, 31), 2, Window.QUARTER)
REPORTS = (JANUARY_2014, JANUARY_2016, SEPTEMBER_2021, DECEMBER_2022)
SCAN = (
    Report(date(2023, 12, 31), 1, Window.FISCAL_YTD),
    Report(date(2023, 12, 31), 2, Window.QUARTER),
)


def document(report: Report) -> Document:
    page = fixture_page(report.stem())
    return Document(page.doc_sha256, (page,))


def version(report: Report) -> DocumentVersion:
    return DocumentVersion(
        document(report).sha256,
        EditionKey(WAGE, Period(report.end.replace(day=1), report.end)),
        "20250101000000",
        (f"https://city.test/{report.stem()}.pdf",),
        f"{report.end:%B %Y} Wage Tax by industry",
        None,
        None,
    )


def context(report: Report) -> ParseContext:
    snapshot = _snapshot(report)
    return parse_context(ParseJob(document(report).sha256, WAGE, ()), snapshot)


def checked_as(report: Report, doc: Document) -> CheckedEdition:
    """Parse and check `doc` as the file of a report."""
    snapshot = _snapshot(report)
    job = ParseJob(doc.sha256, WAGE, ())
    (edition,) = checked_of([run_parse_job(job, doc, context(report))], snapshot)
    return edition


def _snapshot(report: Report) -> RepoSnapshot:
    return replace(repo(), index=ArchiveIndex((version(report),)))


@cache
def checked(report: Report) -> CheckedEdition:
    return checked_as(report, document(report))


def table(report: Report) -> Table:
    ((only,),) = (each.tables for each in checked(report).parsed)
    assert only.id == TableId(WAGE, (("window", report.window),))
    return only


def with_text(report: Report, changes: Mapping[str, str]) -> Document:
    """Return a report's page with each word of `changes`, printed once, printed otherwise."""
    doc = document(report)
    (page,) = doc.pages
    texts = [word.text for word in page.words]
    assert [texts.count(text) for text in changes] == [1] * len(changes)
    words = tuple(replace(word, text=changes.get(word.text, word.text)) for word in page.words)
    return replace(doc, pages=(replace(page, words=words),))


def with_page(report: Report, *texts: str) -> Document:
    """Return a report's page and one after it, the same or one that prints `texts` alone."""
    doc = document(report)
    (page,) = doc.pages
    words = tuple(replace(word, ref=replace(word.ref, page=page.number + 1)) for word in page.words)
    if texts:
        words = tuple(replace(word, text=text) for word, text in zip(words, texts, strict=False))
    return replace(doc, pages=(page, replace(page, number=page.number + 1, words=words)))
