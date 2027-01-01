import os
from collections.abc import Iterator, Sequence
from csv import DictReader
from dataclasses import replace
from io import BytesIO
from typing import NamedTuple

import pytest
from PIL import Image, ImageDraw
from tests.bib_statements import (
    SCAN_FIXTURES,
    SCHEDULE,
    SUMMARY,
    checked,
    codes_of,
    context,
    edition,
    every_book,
    evidence,
    parsed,
    statement_page,
    tables_of,
)
from tests.test_bib_history_scans import SCANS
from tests.test_registry_data import REPO

from checkedtables.cells import Amount, Cell, Dash
from checkedtables.checks.dsl import CheckSet
from checkedtables.checks.engine import Outcome
from checkedtables.kinds import DashMeaning
from checkedtables.pipeline import CutPages
from checkedtables.table import Row, Table
from checkedtables.words import Page, Word
from datadesk.core.context import ParseContext, Parsed
from datadesk.core.domain import Period
from datadesk.core.fetch import pdf_key
from datadesk.core.records import Turn
from datadesk.core.tables.bib_common import SCAN_DASHES
from datadesk.core.tables.catalog import entry
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import s3_store
from datadesk.shell.settings import load_settings

DASHES = REPO / "docs/evidence/step-11/scan_dashes.tsv"
FIELDS = (
    "edition",
    "page",
    "table",
    "row",
    "column",
    "read",
    "confidence",
    "bars",
    "width",
    "height",
    "specks",
)
DPI = 200
SCALE = DPI / 72
INK = 140
# BIB-Q78: the dashes of the word fixtures. The other pages of `SCAN_FIXTURES` print none.
DASHES_OF = {
    (2011, 59): 16,
    (2011, 62): 35,
    (2011, 70): 90,
    (2012, 58): 40,
    (2013, 50): 25,
    (2013, 73): 75,
    (2014, 51): 13,
    (2015, 51): 13,
    (2015, 69): 84,
}
# BIB-Q78: a mark of fewer pixels is dust, and the bars of the smallest dash hold ten.
DUST = 5


class Mark(NamedTuple):
    x0: int
    top: int
    x1: int
    bottom: int
    pixels: int


class Bars(NamedTuple):
    """The ink of a cell that prints a dash: one bar, or two side by side, in points."""

    count: int
    width: float
    height: float
    specks: int


class Shown(NamedTuple):
    page: int
    table: Table
    row: Row
    column: str
    cell: Cell
    word: Word


def marks_of(image: Image.Image) -> Iterator[Mark]:
    """Yield each run of touching dark pixels that touches no edge, where the grid is drawn."""
    wide, high = image.size
    data = image.tobytes()
    left = {(at % wide, at // wide) for at, ink in enumerate(data) if ink < INK}
    while left:
        stack, xs, ys = [left.pop()], [], []
        while stack:
            x, y = stack.pop()
            xs.append(x)
            ys.append(y)
            near = {(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)} & left
            left -= near
            stack.extend(near)
        mark = Mark(min(xs), min(ys), max(xs) + 1, max(ys) + 1, len(xs))
        inside = mark.x0 > 0 and mark.top > 0 and mark.x1 < wide and mark.bottom < high
        if inside and mark.pixels >= DUST:
            yield mark


def bars_of(image: Image.Image) -> Bars | None:
    """Return the dash that a cell prints, or None when its ink is anything else.

    A bar is at most 1.5 points high and wider than that, and another mark as low is a speck. Any
    higher mark is no part of a dash, and the digits of a statement are 5 points high. The bars of
    a dash stand on one line and are 4 to 8 points wide with the gap between them.
    """
    marks = [
        (mark, (mark.x1 - mark.x0) / SCALE, (mark.bottom - mark.top) / SCALE)
        for mark in marks_of(image)
    ]
    bars = [mark for mark, wide, high in marks if high < wide]
    if any(high > 1.5 for _, _, high in marks) or len(bars) not in (1, 2):
        return None
    width = (max(each.x1 for each in bars) - min(each.x0 for each in bars)) / SCALE
    height = (max(each.bottom for each in bars) - min(each.top for each in bars)) / SCALE
    if not 3.9 <= width <= 8.5 or height > 1.5:
        return None
    return Bars(len(bars), round(width, 1), round(height, 1), len(marks) - len(bars))


def cell_image(page: Image.Image, cut: CutPages, shown: Shown) -> Image.Image:
    """Return the cell of a word between the edges of its column, 9 points high."""
    (own,) = [each for each in cut.pages if each.number == shown.page]
    (lane,) = [lane for spec, lane in own.binding.columns if spec.name == shown.column]
    assert lane is not None
    middle = (shown.word.box.top + shown.word.box.bottom) / 2
    box = (lane.x0 + 2, middle - 4.5, lane.x1 - 1, middle + 4.5)
    left, top, right, bottom = (int(edge * SCALE) for edge in box)
    return page.crop((left, top, right, bottom))


def one_word_cells(pages: dict[int, Page], table: Table) -> Iterator[Shown]:
    for row in table.rows:
        for column, cell in zip(table.columns, row.cells, strict=True):
            if isinstance(cell, Amount | Dash) and len(cell.words) == 1:
                (word,) = [each for each in pages[row.page].words if each.ref == cell.words[0]]
                yield Shown(row.page, table, row, column.name, cell, word)


def dashes_of(year: int) -> Iterator[tuple[str, ...]]:
    """Yield the line of each dash of a scan, and hold each number of one digit to be none."""
    store = s3_store(load_settings(os.environ))
    reader = PdfPlumberReader()
    book = every_book()[year]
    pdf = store.get(pdf_key(book.version.sha256))
    drawn: dict[int, Image.Image] = {}
    for document in book.parsed:
        assert isinstance(document.result, Parsed)
        pages = {page.number: page for page in document.doc.pages}
        for table, cut in zip(document.tables, document.result.cuts, strict=True):
            for shown in one_word_cells(pages, table):
                if isinstance(shown.cell, Amount) and len(shown.word.text) > 1:
                    continue
                if shown.page not in drawn:
                    png = reader.render(pdf, shown.page, DPI, Turn.NONE).png
                    drawn[shown.page] = Image.open(BytesIO(png)).convert("L")
                bars = bars_of(cell_image(drawn[shown.page], cut, shown))
                place = f"{year} page {shown.page}, {shown.row.key} {shown.column}"
                if isinstance(shown.cell, Amount):
                    assert bars is None, place
                    continue
                assert bars is not None, place
                assert shown.word.confidence is not None
                yield (
                    edition(year),
                    str(shown.page),
                    str(table.id),
                    str(shown.row.key),
                    shown.column,
                    shown.word.text,
                    f"{shown.word.confidence:.2f}",
                    *map(str, bars),
                )


def rendered() -> bytes:
    lines = [FIELDS, *(line for year in SCANS for line in dashes_of(year))]
    return "".join("\t".join(line) + "\n" for line in lines).encode()


@pytest.mark.enable_socket
def test_every_scan_dash_is_a_dash_on_the_page() -> None:
    every_book()
    assert rendered() == DASHES.read_bytes()


def test_page_70_of_fy2011_pins_no_faint_number_by_its_dashes() -> None:
    document = parsed(SUMMARY, 2011, statement_page(2011, 70))
    own = entry(SUMMARY)
    compensation = "line=subtotal_employee_compensation"

    def without_the_row(era: str, period: Period) -> CheckSet:
        checks = own.checks_for(era, period)
        return replace(
            checks, checks=tuple(each for each in checks.checks if each.id != "increase")
        )

    def unpinned() -> list[str]:
        findings = checked(document).gate.findings
        return [f.subject.rpartition(":")[2] for f in findings if f.code == "unpinned_value"]

    assert unpinned() == []
    with pytest.MonkeyPatch.context() as patched:
        listing = replace(own, checks_for=without_the_row)
        patched.setattr("datadesk.core.checks.run.entry", lambda _: listing)
        assert unpinned() == [compensation]
        (result,) = [
            each
            for each in checked(document).report.results
            if (each.key.check_id, each.key.column) == ("employee_compensation", "increase")
        ]
    assert (str(result.key.row), result.outcome) == (compensation, Outcome.PASS)


def listed() -> list[dict[str, str]]:
    with DASHES.open(encoding="utf-8", newline="") as file:
        return list(DictReader(file, delimiter="\t"))


@pytest.mark.parametrize(("name", "year", "page"), sorted(SCAN_FIXTURES))
def test_the_list_names_every_dash_of_a_scan_page(name: str, year: int, page: int) -> None:
    document = parsed(name, year, statement_page(year, page))
    (table,) = tables_of(checked(document), name)
    found = {
        (str(table.id), str(shown.row.key), shown.column): shown.word.text
        for shown in one_word_cells({each.number: each for each in document.doc.pages}, table)
        if isinstance(shown.cell, Dash)
    }
    assert found == {
        (line["table"], line["row"], line["column"]): line["read"]
        for line in listed()
        if (line["edition"], line["page"]) == (edition(year), str(page))
    }
    assert len(found) == DASHES_OF.get((year, page), 0)


def test_each_listed_cell_holds_a_word_that_its_column_lists_or_none() -> None:
    assert {line["read"] for line in listed()} == {*SCAN_DASHES, ""}
    places = [tuple(line.values())[:5] for line in listed()]
    assert len(places) == len(set(places)) == 4_295
    unread = {place for place, line in zip(places, listed(), strict=True) if not line["read"]}
    assert len(unread) == 7
    assert unread == {
        tuple(line.values())[:5]
        for line in evidence("step-11/open-cells.tsv")
        if line["reads"] == "--"
    }


@pytest.mark.parametrize(
    ("name", "year", "page", "meaning", "count"),
    [(SCHEDULE, 2011, 59, DashMeaning.NO_VALUE, 2), (SUMMARY, 2013, 73, DashMeaning.ZERO, 4)],
)
def test_a_cell_with_no_word_is_a_dash_by_its_record_alone(
    name: str, year: int, page: int, meaning: DashMeaning, count: int
) -> None:
    def without_the_dashes(ctx: ParseContext) -> ParseContext:
        readings = tuple(each for each in ctx.cell_records.readings if each.reading != "--")
        return replace(ctx, cell_records=replace(ctx.cell_records, readings=readings))

    words = statement_page(year, page)
    records = {
        each.id for each in context(name, year).cell_records.readings if each.reading == "--"
    }
    document = parsed(name, year, words)
    assert codes_of(document) == []
    (table,) = tables_of(checked(document), name)
    cells = [cell for row in table.rows for cell in row.cells]
    read = [cell for cell in cells if isinstance(cell, Dash) and not cell.text]
    assert len(read) == count
    assert {cell.meaning for cell in read} == {meaning}
    assert {cell.review_id for cell in read} <= records
    assert codes_of(parsed(name, year, words, change=without_the_dashes)) == ["blank_cell"] * count


def drawn(*boxes: tuple[int, int, int, int]) -> Image.Image:
    """Draw a cell of 45 by 9 points at 200 dpi, with a black mark in each box of its pixels."""
    image = Image.new("L", (125, 25), 255)
    for x0, top, x1, bottom in boxes:
        ImageDraw.Draw(image).rectangle((x0, top, x1 - 1, bottom - 1), fill=0)
    return image


TWO_BARS = ((100, 12, 106, 14), (108, 12, 114, 14))
A_STEM = (100, 5, 103, 20)


@pytest.mark.parametrize(
    ("boxes", "bars"),
    [
        pytest.param(TWO_BARS, Bars(2, 5.0, 0.7, 0), id="two_bars"),
        pytest.param([(100, 12, 114, 14)], Bars(1, 5.0, 0.7, 0), id="one_bar"),
        pytest.param([*TWO_BARS, (20, 20, 23, 23)], Bars(2, 5.0, 0.7, 1), id="a_speck_beside"),
        pytest.param([*TWO_BARS, (0, 0, 2, 25)], Bars(2, 5.0, 0.7, 0), id="the_grid_beside"),
        pytest.param([], None, id="no_ink"),
        pytest.param([A_STEM], None, id="a_digit"),
        pytest.param([(92, 12, 98, 14), A_STEM], None, id="a_negative_number"),
        pytest.param([(100, 12, 106, 14)], None, id="a_lone_hyphen"),
        pytest.param([(100, 8, 114, 10), (100, 16, 114, 18)], None, id="bars_on_two_lines"),
        pytest.param([(20, 12, 34, 14), (100, 12, 114, 14)], None, id="bars_far_apart"),
    ],
)
def test_only_one_or_two_level_bars_are_a_dash(
    boxes: Sequence[tuple[int, int, int, int]], bars: Bars | None
) -> None:
    assert bars_of(drawn(*boxes)) == bars
