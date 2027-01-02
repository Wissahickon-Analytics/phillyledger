"""The captions over the columns of the operating statements, and the years that they name."""

import re
from collections import Counter, defaultdict
from typing import NamedTuple

from tests.supp_tables import REPORTS, report
from tests.test_supp_names import released

from checkedtables.pipeline import CutPage
from datadesk.core.context import Parsed


class Captions(NamedTuple):
    """Every caption that a table's statements print, each with its year as "{}".

    `labels` has what the pages print over their labels, as `over_the_labels` reads it. `misdated`
    has the fiscal year, the fund and the column of each caption that names a year other than its
    column's. `bare` has the year and the number of each page that prints no captions.
    """

    texts: dict[str, set[str]]
    labels: set[str]
    misdated: set[tuple[int, str, str]]
    bare: set[tuple[int, int]]


def due(year: int, column: str) -> int:
    return year - (column == "prior_actual")


def over_the_labels(page: CutPage) -> str:
    """Return the words of a page's caption lines that are in no column's caption.

    The caption lines are the ones under "(Amounts in USD)". The captions together may hold each
    word as often as those lines print it, so a word that two of them hold fails here, and one that
    none of them holds comes back.
    """
    lines = [line.text for line in page.header]
    title = max(at for at, text in enumerate(lines) if "(Amounts in USD)" in text)
    left = Counter(" ".join(lines[title + 1 :]).split())
    left.subtract(word for _, caption in page.binding.captions for word in caption.split())
    assert not [word for word, count in left.items() if count < 0], page.number
    return " ".join(left.elements())


def printed_captions(table: str) -> Captions:
    """Return a table's captions in every report, once its published cells have their periods."""
    texts: dict[str, set[str]] = defaultdict(set)
    labels: set[str] = set()
    misdated: set[tuple[int, str, str]] = set()
    bare: set[tuple[int, int]] = set()
    for of in REPORTS:
        edition, year, end = report(of), of.period.end.year, of.period.end
        for cell in (each for each in released(edition) if each.table == table):
            expected = due(year, cell.column)
            assert (cell.value_year, cell.period_end) == (expected, end.replace(year=expected))
        for document in (each for each in edition.parsed if each.table == table):
            assert isinstance(document.result, Parsed)
            for statement, cut in zip(document.tables, document.result.cuts, strict=True):
                captions = tuple((each.name, each.caption) for each in statement.columns)
                bare |= {(year, page.number) for page in cut.pages if not page.binding.captions}
                assert {page.binding.captions for page in cut.pages} - {()} == {captions}
                labels |= {over_the_labels(page) for page in cut.pages if page.binding.captions}
                for column, caption in captions:
                    texts[column].add(re.sub(r"\b\d{4}\b", "{}", caption))
                    if {*re.findall(r"\b\d{4}\b", caption)} - {str(due(year, column))}:
                        fund = dict(statement.id.instance).get("fund", "")
                        misdated.add((year, fund, column))
    return Captions(dict(texts), labels, misdated, bare)
