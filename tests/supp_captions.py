"""The captions over the columns of the operating statements, and the years that they name."""

import re
from collections import defaultdict
from typing import NamedTuple

from tests.supp_tables import REPORTS, report
from tests.test_supp_names import released

from datadesk.core.context import Parsed


class Captions(NamedTuple):
    """Every caption that a table's statements print, each with its year as "{}".

    `misdated` has the fiscal year, the fund and the column of each caption that names a year other
    than its column's. `bare` has the year and the number of each page that prints no captions.
    """

    texts: dict[str, set[str]]
    misdated: set[tuple[int, str, str]]
    bare: set[tuple[int, int]]


def due(year: int, column: str) -> int:
    return year - (column == "prior_actual")


def printed_captions(table: str) -> Captions:
    """Return a table's captions in every report, once its published cells have their periods."""
    texts: dict[str, set[str]] = defaultdict(set)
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
                for column, caption in captions:
                    texts[column].add(re.sub(r"\b\d{4}\b", "{}", caption))
                    if {*re.findall(r"\b\d{4}\b", caption)} - {str(due(year, column))}:
                        fund = dict(statement.id.instance).get("fund", "")
                        misdated.add((year, fund, column))
    return Captions(dict(texts), misdated, bare)
