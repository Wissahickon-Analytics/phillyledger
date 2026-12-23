"""The cells the panel reads: the ones the rule must decide, and the ones that score it.

Design section 16.6, clauses 1 and 8, as docs/plans/panel-readings.md settles them. It also picks
the clear words of a page, which show a reader the page's font and give the classifier its known
digits. None of them is a word of a cell that the panel reads.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from enum import StrEnum

from checkedtables.cells import Amount, Cell, Reading, Unreadable
from checkedtables.columns import ColumnSpec
from checkedtables.kinds import SourceKind
from checkedtables.records import CellReading, PanelReading, ReviewedReading
from checkedtables.refs import Box, Sha256
from checkedtables.table import Column, Row, Table
from checkedtables.words import Page, Word
from datadesk.core.catalog import DatasetSpec
from datadesk.core.checks.run import CheckedEdition, check_all, unpinned_cells
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.domain import DocumentVersion
from datadesk.core.ocr import OcrPage, ocr_pages
from datadesk.core.panel.reads import CellName, PanelCell
from datadesk.core.records import RepoRecords, Turn, records_for
from datadesk.core.tables.catalog import entry

CLEAR = 99
SHOWN_DIGITS = "035689"


class Stratum(StrEnum):
    """Which group of proven cells a score cell was drawn from, as fact 2 of the plan tells them.

    Attributes
    ----------
    MISREAD
        OCR misread the cell, its record is a correction, and an exact sum reads it.
    NUMBER_FY2008, NUMBER_LATER
        A number of two or more digits with no correction, which OCR read under the floor or
        whose value a record gives, in the reports of FY2008 Q1 and Q2 or in a later one.
    DIGIT_FY2008, DIGIT_LATER
        The same for a number of one digit.
    """

    MISREAD = "misread"
    NUMBER_FY2008 = "number_fy2008"
    NUMBER_LATER = "number_later"
    DIGIT_FY2008 = "digit_fy2008"
    DIGIT_LATER = "digit_later"


class Half(StrEnum):
    """Whether a score cell helps to set the thresholds of the rule or scores the rule."""

    SET = "set"
    SCORE = "score"


@dataclass(frozen=True, slots=True)
class ScoreCell:
    """One line of ``score_cells.tsv``: a cell whose digits an exact sum proves.

    Attributes
    ----------
    edition : str
        The id of the edition whose file holds the cell.
    value : Decimal
        The number that the sum proves. No reader and no image is given it.
    other_reports : tuple[tuple[str, Decimal], ...]
        Each other edition that prints the figure in sure words, with the number it prints.
    """

    stratum: Stratum
    half: Half
    edition: str
    cell: PanelCell
    value: Decimal
    other_reports: tuple[tuple[str, Decimal], ...]


type PageAt = tuple[Sha256, int]


@dataclass(frozen=True, slots=True)
class PanelScans:
    """What the archived scans give the panel, from one parse and check of each.

    Attributes
    ----------
    rule : tuple[PanelCell, ...]
        Every cell that the rule must give a value, one of a held edition too.
    first_batch : tuple[PanelCell, ...]
        The ones among them whose edition passes its gate, which the panel reads first.
    clear : Mapping[PageAt, tuple[Word, ...]]
        The clear words of each page with a table, with none of a rule cell or a score cell.
    turns : Mapping[PageAt, Turn]
        The turn that sets each page with a table upright.
    columns : Mapping[CellName, ColumnSpec]
        The column of each score cell and of each cell of the first batch.
    """

    rule: tuple[PanelCell, ...]
    first_batch: tuple[PanelCell, ...]
    clear: Mapping[PageAt, tuple[Word, ...]]
    turns: Mapping[PageAt, Turn]
    columns: Mapping[CellName, ColumnSpec]


def scanned_pages(repo: RepoSnapshot, version: DocumentVersion) -> tuple[OcrPage, ...]:
    """Return each page of a file that OCR reads, which is none for a file with its own text."""
    return ocr_pages(records_for(repo.records, version.sha256, version.edition.period))


def panel_scans(
    parsed: Sequence[ParsedDocument], repo: RepoSnapshot, score: frozenset[CellName]
) -> PanelScans:
    """Check the parsed scans against the whole checkout, and find what the panel needs in them.

    `score` names the score cells. The checks run as ``datadesk check`` runs them, so each scan
    has its own gate.
    """
    every: list[PanelCell] = []
    first: list[PanelCell] = []
    for edition in check_all(parsed, repo):
        found = rule_cells(edition, repo.catalog.dataset(edition.dataset))
        every += found
        first += found if edition.gate.passed else ()
    clear: dict[PageAt, list[Word]] = {}
    for word in clear_words(parsed, score.union(cell.name for cell in every)):
        clear.setdefault((word.ref.doc_sha256, word.ref.page), []).append(word)
    wanted = score.union(cell.name for cell in first)
    columns = {}
    for document in parsed:
        eras = {era.name: era.columns for era in entry(document.table).eras}
        for table in document.tables:
            for row in table.rows:
                for column in eras[table.era]:
                    name = _name(table, row, column.name)
                    if name in wanted:
                        columns[name] = column
    turns = {
        (page.doc_sha256, page.number): page.turn
        for version in repo.index.versions
        for page in scanned_pages(repo, version)
    }
    shown = {at: tuple(words) for at, words in clear.items()}
    return PanelScans(tuple(every), tuple(first), shown, turns, columns)


def before_the_panel(repo: RepoSnapshot) -> RepoSnapshot:
    """Return the checkout with each panel record as the null reading whose place and id it took.

    `rule_cells` leaves out a cell that takes its value from a record. So from the checkout as it
    stands, the rule would find no first batch once its own records are in, and the page that the
    owner approved by its sha256 could not be built again. Every panel command and every test that
    rebuilds the page or the records starts here.
    """
    files = tuple(
        replace(file, readings=tuple(_unread(each) for each in file.readings))
        for file in repo.records.files
    )
    return replace(repo, records=RepoRecords(files))


def _unread(record: CellReading) -> CellReading:
    if not isinstance(record, PanelReading):
        return record
    return ReviewedReading(
        record.id,
        record.doc_sha256,
        record.table,
        record.page,
        record.box,
        SourceKind.OCR,
        record.seen,
        None,
        record.reason,
    )


def rule_cells(edition: CheckedEdition, spec: DatasetSpec) -> tuple[PanelCell, ...]:
    """Return the cells of one checked edition that the panel's rule must give a value.

    Such a cell sits on a scanned page and has no value, or it is a number under the floor that
    no exact sum pins, as `unpinned_cells` tells it. A cell with a value from a record is not
    one, so a cell that the owner signed never is. Neither is a cell that `spec` withholds, nor
    one whose words are a label, which hold no digit and are more than one glyph.
    """
    unpinned = unpinned_cells(edition.parsed, edition.report)
    withheld = spec.withheld_in(edition.version.edition)
    found: list[PanelCell] = []
    for document in edition.parsed:
        for table, row, column, cell, words in _scanned(document):
            needs = isinstance(cell, Unreadable) or (table.id, row.key, column.name) in unpinned
            if not needs or (row.key, column.name) in withheld:
                continue
            seen = " ".join(word.text for word in words)
            if len(seen) == 1 or any("0" <= glyph <= "9" for glyph in seen):
                name = _name(table, row, column.name)
                found.append(
                    PanelCell(name, words[0].ref.page, Box.around(word.box for word in words), seen)
                )
    return tuple(found)


def clear_words(
    documents: Sequence[ParsedDocument], barred: frozenset[CellName]
) -> tuple[Word, ...]:
    """Return the words that OCR read at `CLEAR` or more in the documents' number cells.

    Each is the one word of a cell that reads as a number with no record. A word of a `barred`
    cell is left out, so no reader sees one beside a cell and no known digit is one. They come
    back in the order OCR read them on each page.
    """
    found = [
        words[0]
        for document in documents
        for table, row, column, cell, words in _scanned(document)
        if isinstance(cell, Amount)
        and cell.reading is Reading.DIRECT
        and len(words) == 1
        and (words[0].confidence or 0) >= CLEAR
        and _name(table, row, column.name) not in barred
    ]
    return tuple(sorted(found, key=lambda w: (w.ref.doc_sha256, w.ref.page, w.ref.index)))


def examples(clear: Sequence[Word]) -> tuple[Word, ...]:
    """Return six clear words of one page, one that holds each digit of `SHOWN_DIGITS`.

    Each is the first word, in reading order, that holds its digit and is not yet taken.

    Raises
    ------
    ValueError
        When the page has no such word left for a digit.
    """
    taken: list[Word] = []
    for digit in SHOWN_DIGITS:
        word = next((each for each in clear if digit in each.text and each not in taken), None)
        if word is None:
            raise ValueError(f"no clear word is left that holds a {digit}")
        taken.append(word)
    return tuple(taken)


def column_of(name: CellName) -> ColumnSpec:
    """Return the column a cell sits in, from the table's catalog entry and no parse.

    A column has one kind and one number format in every era of its table, so the first era that
    has it tells how its numbers read.

    Raises
    ------
    KeyError
        When the table has no column of the name.
    """
    for era in entry(name.table.partition("|")[0]).eras:
        for column in era.columns:
            if column.name == name.column:
                return column
    raise KeyError(f"{name.table} has no column {name.column}")


def record_reads(record: CellReading, cell: PanelCell) -> bool:
    """Return whether a record is of a cell: its box holds the middle of the cell's words."""
    x, y = (cell.box.x0 + cell.box.x1) / 2, (cell.box.top + cell.box.bottom) / 2
    table = cell.name.table.partition("|")[0]
    return (
        (record.doc_sha256, record.table, record.page) == (cell.name.doc_sha256, table, cell.page)
        and record.box.x0 <= x <= record.box.x1
        and record.box.top <= y <= record.box.bottom
    )


def _name(table: Table, row: Row, column: str) -> CellName:
    return CellName(table.doc_sha256, str(table.id), str(row.key), column)


def _scanned(
    document: ParsedDocument,
) -> list[tuple[Table, Row, Column, Cell, tuple[Word, ...]]]:
    """Return each cell of a document's tables that prints words of a scanned page."""
    pages: list[Page] = [page for page in document.doc.pages if page.source.kind is SourceKind.OCR]
    words = {word.ref: word for page in pages for word in page.words}
    return [
        (table, row, column, cell, own)
        for table in document.tables
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if (own := tuple(words[ref] for ref in getattr(cell, "words", ()) if ref in words))
    ]
