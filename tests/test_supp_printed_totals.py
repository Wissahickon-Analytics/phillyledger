"""The totals that the pages of the operating tables print, each held to a row of its table."""

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import replace
from re import compile as regex

import pytest
from tests.supp_tables import (
    ACTIVITY_SUMMARY,
    AGENCY_CLASSES,
    FUND_CLASSES,
    REPORTS,
    REVENUE_SUMMARY,
    REVENUES,
    SOURCES,
    archived_words,
    page,
    parsed,
    report,
)

from checkedtables.lines import Line, page_lines
from checkedtables.refs import WordRef
from checkedtables.table import Row, RowKind, Table

VALUE = regex(r"\(?-?[\d,]*\.\d\d\)?%?|[-\u2010\u2013]")
NAMED = regex(r"(?i)\btotals?\b|sub-tota")
TOTALS = (RowKind.SUBTOTAL, RowKind.TOTAL)
# The lines that read as a total and are no total of a table, by what stands before their amounts.
NOT_A_TOTAL = {
    # SUPOP-Q91: the notes of the Grants Revenue fund print its total again.
    "Total Net Revenues": {(2003, 41), (2004, 42), (2005, 40), (2006, 42), (2007, 40)},
    # The statement of prior years' encumbrances, which is not published, ends the page.
    "Totals": {
        *((2003, number) for number in (52, 59, 64)),
        *((2004, number) for number in (53, 61, 66)),
        *((2005, number) for number in (51, 58, 63)),
        *((2006, number) for number in (53, 60, 65)),
        *((2007, number) for number in (57, 62)),
    },
    # SUPOP-Q84: the label of the total is drawn over that of the line before it.
    "Other Public Health Sub-Total": {(year, 17) for year in (2020, 2022, 2024, 2025)},
    "Other PublicHealthSub-Total": {(2023, 17)},
    "Other Public Property Sub-Total": {(year, 17) for year in (2020, 2022, 2024, 2025)},
    "Other PublicPropertySub-Total": {(2023, 17)},
    # SUPOP-Q18: the labels of Recreation stand one line over their amounts.
    "Recreation Sub \u2010 Total": {(2017, 17)},
    # SUPOP-Q95: two lines print the amounts of the total over them again. SUPOP-Q105: a class
    # prints no label.
    "": {(2020, 23), (2021, 56)},
}


def label_of(line: Line) -> str:
    """Return the words up to the last that is no value, as FY2017 prints "OIT Sub - Total"."""
    texts = [word.text for word in line.words]
    while texts and VALUE.fullmatch(texts[-1]):
        texts.pop()
    return " ".join(texts)


def printed_totals(lines: Sequence[Line]) -> Iterator[tuple[str, Line]]:
    """Yield each line with two values or more, one a number, and no label or that of a total.

    The label of a total can begin on the line over it, as "Total Revenue from" does on FY2010
    page 15.
    """
    over = ""
    for line in lines:
        values = [word.text for word in line.words if VALUE.fullmatch(word.text)]
        label = f"{over} {label_of(line)}".strip()
        amounts = len(values) > 1 and any(len(text) > 1 for text in values)
        if amounts and (not label or NAMED.search(label)):
            yield label, line
        over = label if not values and line.text.startswith("Total ") else ""


def kept_rows(tables: Iterable[Table]) -> Mapping[WordRef, Row]:
    """Return the row that reads each word of a value."""
    return {
        word: row
        for table in tables
        for row in table.rows
        for cell in row.cells
        for word in getattr(cell, "words", ())
    }


def without_a_row(
    pages: Mapping[int, Sequence[Line]], tables: Sequence[Table]
) -> list[tuple[int, str]]:
    """Return the page and the label of each total that the pages print and no row of one keeps."""
    rows = kept_rows(tables)
    return [
        (number, label)
        for number in sorted({number for table in tables for number in table.pages})
        for label, line in printed_totals(pages[number])
        if not {rows[word.ref].kind for word in line.words if word.ref in rows} & {*TOTALS}
    ]


@pytest.mark.enable_socket
def test_each_total_that_a_page_prints_is_a_row_but_where_listed() -> None:
    found: dict[str, set[tuple[int, int]]] = {}
    for of in REPORTS:
        edition = report(of)
        pages = {each.number: page_lines(each).lines for each in archived_words(of).pages}
        tables = [table for document in edition.parsed for table in document.tables]
        for number, label in without_a_row(pages, tables):
            found.setdefault(label, set()).add((of.period.end.year, number))
    assert found == NOT_A_TOTAL


@pytest.mark.parametrize(
    ("year", "number", "name", "lost"),
    [
        (2010, 77, REVENUES, "Total Revenue from Other Governments"),
        (2010, 15, SOURCES, "Total Revenue from Other Governments"),
        (2020, 11, REVENUE_SUMMARY, "Total Enterprise Funds"),
        (2020, 12, ACTIVITY_SUMMARY, "Total Enterprise Funds"),
        (2012, 77, FUND_CLASSES, "Totals"),
        (2010, 80, AGENCY_CLASSES, ""),
    ],
)
def test_a_total_that_a_table_loses_is_found(year: int, number: int, name: str, lost: str) -> None:
    printed = page(number, year)
    (of,) = parsed(printed, of=name).tables
    pages = {number: page_lines(printed).lines}
    assert without_a_row(pages, [of]) == []
    dropped = next(row for row in of.rows if row.kind in TOTALS and row.label.text == lost)
    # Its lines go to the total over it, so every sum still adds up.
    left = tuple(
        replace(row, parent=dropped.parent) if row.parent == dropped.key else row
        for row in of.rows
        if row is not dropped
    )
    assert without_a_row(pages, [replace(of, rows=left)]) == [(number, lost)]
