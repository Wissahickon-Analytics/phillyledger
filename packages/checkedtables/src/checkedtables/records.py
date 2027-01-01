"""Records that change cells: a person's three kinds of reading, a panel's one, and dash rules."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import assert_never

from checkedtables.cells import Amount, Cell, Dash, NotApplicable, Reading, Unreadable
from checkedtables.columns import ColumnSpec
from checkedtables.kinds import DashMeaning, Grade, SourceKind, UnreadableReason
from checkedtables.lex import (
    _DASHES,
    _read_number,
    correction_ok,
    keeps_digits,
    prints_confusable,
    transliteration_ok,
    untested_ok,
)
from checkedtables.refs import Box, Sha256
from checkedtables.table import Finding, RowKey, Severity
from checkedtables.words import Word

_SLACK = 1.0


@dataclass(frozen=True, slots=True)
class ReviewedReading:
    """A person's reading of one cell on the rendered page.

    A reading is keyed by file hash, page, box, word source and the text that extraction returned
    in the box, never by word index, which shifts when the extraction library changes.

    Attributes
    ----------
    id : str
        The id of the record. Never blank, since a reviewed `Amount` names it.
    doc_sha256 : Sha256
        The sha256 of the publisher file.
    table : str
        The name of the table whose cell it reads. `assemble` applies it to that table alone,
        so a file that prints several tables keeps each one's readings apart.
    page : int
        The 1-based page in the publisher file.
    box : Box
        Where the reviewer looked.
    source : SourceKind
        The word layer being read.
    seen : str
        What extraction returns inside the box, the word texts joined by one space, such as
        "2918" or "1o4.o".
    reading : str or None
        What a person reads on the rendered page, such as "291.8", or the dash, such as "--", in a
        cell that OCR read no word in. None accepts publishing the cell as null.
    reason : str
        Why the reading was written. Never blank.

    Raises
    ------
    ValueError
        When `id`, `table` or `reason` is empty or only whitespace, or `doc_sha256` is not a
        `Sha256`.
    """

    id: str
    doc_sha256: Sha256
    table: str
    page: int
    box: Box
    source: SourceKind
    seen: str
    reading: str | None
    reason: str

    def __post_init__(self) -> None:
        """Refuse a blank id, a hash that is not a `Sha256`, or a blank table or reason."""
        if not self.id.strip():
            raise ValueError("a reviewed reading needs an id")
        if not isinstance(self.doc_sha256, Sha256):
            raise ValueError(
                f"reviewed reading {self.id} names its file by {self.doc_sha256!r}, not a Sha256"
            )
        if not self.table.strip():
            raise ValueError(f"reviewed reading {self.id} needs a table")
        if not self.reason.strip():
            raise ValueError(f"reviewed reading {self.id} needs a reason")


@dataclass(frozen=True, slots=True)
class CorrectedReading:
    """A named person's reading of a scanned cell as a number that OCR did not read.

    It is a record of its own, never a field of a `ReviewedReading`, so a plain reading still
    cannot change a digit (decision 36, design section 16.4). It reads OCR words alone, so it
    has no source. `correction_ok` limits it to one number word or one glyph, read as another
    number with the word's sign or as the word less its minus (decisions 41, 49 and 69), and a sum
    must prove it unless it keeps the sign and every digit OCR saw in a column that declares its
    decimals (`correction_keeps_digits`).

    Attributes
    ----------
    id : str
        The id of the record. Never blank, since a corrected `Amount` names it.
    doc_sha256 : Sha256
        The sha256 of the publisher file.
    table : str
        The name of the table whose cell it reads, which `assemble` applies it to alone.
    page : int
        The 1-based page in the publisher file.
    box : Box
        Where the reader looked.
    seen : str
        What OCR returns inside the box, the word texts joined by one space, such as "63".
    reading : str
        What the reader reads on the rendered page, such as "53". Never null.
    reason : str
        Why the reader reads it so: what the page shows and the sums that then hold. Never
        blank.
    read_by : str
        The person who read the page, such as "owner". Never blank.
    read_on : date
        The day the person read it.

    Raises
    ------
    ValueError
        When `id`, `table`, `reason` or `read_by` is empty or only whitespace, or `doc_sha256`
        is not a `Sha256`.
    """

    id: str
    doc_sha256: Sha256
    table: str
    page: int
    box: Box
    seen: str
    reading: str
    reason: str
    read_by: str
    read_on: date

    def __post_init__(self) -> None:
        """Refuse a blank id, table, reason or reader, or a hash that is not a `Sha256`."""
        _refuse_blanks(self, "corrected reading")
        _refuse_no_reader(self, "corrected reading")


@dataclass(frozen=True, slots=True)
class UntestedReading:
    """A named person's reading of one scanned number as another, which no sum can test.

    It has the fields of a `CorrectedReading` and is a record of its own, so a correction still
    claims a proof and this record claims none (decision 51, design section 16.5). `untested_ok`
    limits it to a cell that OCR read as a number, and the caller holds each sum that reads the
    cell to pass with either number.

    Attributes
    ----------
    id : str
        The id of the record. Never blank, since an untested `Amount` names it.
    doc_sha256 : Sha256
        The sha256 of the publisher file.
    table : str
        The name of the table whose cell it reads, which `assemble` applies it to alone.
    page : int
        The 1-based page in the publisher file.
    box : Box
        Where the reader looked.
    seen : str
        What OCR returns inside the box, the word texts joined by one space, such as "5.6".
    reading : str
        The number the reader gives the cell, such as "5.8". Never null.
    reason : str
        Why the reader gives it: what the page shows, and what each sum that reads the cell
        leaves with either number. Never blank.
    read_by : str
        The person who gave the number, such as "owner". Never blank.
    read_on : date
        The day the person gave it.

    Raises
    ------
    ValueError
        When `id`, `table`, `reason` or `read_by` is empty or only whitespace, or `doc_sha256`
        is not a `Sha256`.
    """

    id: str
    doc_sha256: Sha256
    table: str
    page: int
    box: Box
    seen: str
    reading: str
    reason: str
    read_by: str
    read_on: date

    def __post_init__(self) -> None:
        """Refuse a blank id, table, reason or reader, or a hash that is not a `Sha256`."""
        _refuse_blanks(self, "untested reading")
        _refuse_no_reader(self, "untested reading")


@dataclass(frozen=True, slots=True)
class PanelReading:
    """The number that a panel of readers gives one scanned cell, with how sure it is.

    Code writes it and no person does, so it names no reader (decision 52, design section 16.6). It
    may confirm the number OCR read or change its digits, its point or its sign, since the readers
    saw the cell's image. The caller holds the grade to what each reader read.

    Attributes
    ----------
    id : str
        The id of the record. Never blank, since the `Amount` it gives names it.
    doc_sha256 : Sha256
        The sha256 of the publisher file.
    table : str
        The name of the table whose cell it reads, which `assemble` applies it to alone.
    page : int
        The 1-based page in the publisher file.
    box : Box
        The box of the cell's words.
    seen : str
        What OCR returns inside the box, the word texts joined by one space, such as "11.8".
    reading : str
        The number the cell takes, such as "11.6". Never null.
    grade : Grade
        How sure the number is.
    others : tuple[str, ...]
        Each other number that a reader read or left open, in the order that ranks them. Empty when
        there is none.
    reason : str
        What each reader read and what each sum gives. Never blank.

    Raises
    ------
    ValueError
        When `id`, `table` or `reason` is empty or only whitespace, `doc_sha256` is not a `Sha256`,
        or `reading` and `others` are not each one number and each another number.
    """

    id: str
    doc_sha256: Sha256
    table: str
    page: int
    box: Box
    seen: str
    reading: str
    grade: Grade
    others: tuple[str, ...]
    reason: str

    def __post_init__(self) -> None:
        """Refuse a blank field, a hash that is not a `Sha256`, and one number given twice."""
        _refuse_blanks(self, "panel reading")
        if len(set(self.values)) <= len(self.others):
            raise ValueError(f"panel reading {self.id} gives one number twice")

    @property
    def values(self) -> tuple[Decimal, ...]:
        """The number the cell takes, then each other number, in the order that ranks them."""
        found = []
        for text in (self.reading, *self.others):
            if (number := _read_number(text)) is None:
                raise ValueError(f"panel reading {self.id} reads {text!r}, which is no number")
            found.append(number)
        return tuple(found)


def _refuse_blanks(reading: CorrectedReading | UntestedReading | PanelReading, kind: str) -> None:
    """Raise ValueError for a field that a record of `kind` never leaves blank, or a bad hash."""
    if not reading.id.strip():
        raise ValueError(f"a record of a {kind} needs an id")
    if not isinstance(reading.doc_sha256, Sha256):
        raise ValueError(
            f"{kind} {reading.id} names its file by {reading.doc_sha256!r}, not a Sha256"
        )
    if not reading.table.strip():
        raise ValueError(f"{kind} {reading.id} needs a table")
    if not reading.reason.strip():
        raise ValueError(f"{kind} {reading.id} needs a reason")


def _refuse_no_reader(reading: CorrectedReading | UntestedReading, kind: str) -> None:
    """Raise ValueError when a named reader's record of `kind` names no reader."""
    if not reading.read_by.strip():
        raise ValueError(f"{kind} {reading.id} needs the name of its reader")


CellReading = ReviewedReading | CorrectedReading | UntestedReading | PanelReading


@dataclass(frozen=True, slots=True)
class EveryRow:
    """The rows of a `DashRule` that applies to every row of its table."""


@dataclass(frozen=True, slots=True)
class DashRule:
    """A declared meaning for the dashes in some cells of one table.

    Attributes
    ----------
    id : str
        The id of the record. Never blank.
    table : str
        The table the rule applies to.
    columns : tuple[str, ...]
        The names of the columns the rule applies to.
    rows : tuple[RowKey, ...] or EveryRow
        The rows the rule applies to.
    meaning : DashMeaning
        What a dash in those cells means.
    evidence : str
        Where the meaning was confirmed, such as "maintainer confirmed 2026-10-01 against page
        2".

    Raises
    ------
    ValueError
        When `id` is empty or only whitespace.
    """

    id: str
    table: str
    columns: tuple[str, ...]
    rows: tuple[RowKey, ...] | EveryRow
    meaning: DashMeaning
    evidence: str

    def __post_init__(self) -> None:
        """Refuse a blank id."""
        if not self.id.strip():
            raise ValueError("a dash rule needs an id")

    def covers(self, column: str, row: RowKey) -> bool:
        """Return whether the rule names this column and this row of its table."""
        match self.rows:
            case EveryRow():
                return column in self.columns
            case tuple():
                return column in self.columns and row in self.rows
            case _:
                assert_never(self.rows)

    def applied(self, dash: Dash) -> Dash:
        """Return a dash that the rule covers with the rule's meaning.

        The dash names the rule when that meaning is ZERO, since only then does the rule give it a
        value.
        """
        named = self.id if self.meaning is DashMeaning.ZERO else None
        return Dash(dash.text, dash.words, self.meaning, named)


@dataclass(frozen=True, slots=True)
class CellRecords:
    """The records that change the cells of one document.

    Attributes
    ----------
    readings : tuple[CellReading, ...]
        The records of this document's cells only, of every kind.
    dash_rules : tuple[DashRule, ...]
        The dash rules, already narrowed to the period of this edition.
    confidence_floor : float
        An OCR word with a confidence below it needs a reading.
    pinned_floor : float or None
        An `Amount` with an OCR word under `confidence_floor` and none under this keeps its
        value, as `pinnable` tells it, and a check must then pin it. None when the document's
        table keeps every word under `confidence_floor` for a reading.

    Raises
    ------
    ValueError
        When two records share an id, whether readings, dash rules, or a reading and a dash
        rule, or when the pinned floor is over the confidence floor.
    """

    readings: tuple[CellReading, ...]
    dash_rules: tuple[DashRule, ...]
    confidence_floor: float
    pinned_floor: float | None = None

    def __post_init__(self) -> None:
        """Refuse an id that two of the records share, and a pinned floor over the floor."""
        if self.pinned_floor is not None and self.pinned_floor > self.confidence_floor:
            message = f"the pinned floor {self.pinned_floor} is over {self.confidence_floor}"
            raise ValueError(message)
        ids = (*(reading.id for reading in self.readings), *(rule.id for rule in self.dash_rules))
        repeated = sorted({id_ for id_ in ids if ids.count(id_) > 1})
        if repeated:
            raise ValueError(f"ids that name two or more records: {', '.join(repeated)}")


def _holds(reading: CellReading, word: Word) -> bool:
    return (
        word.ref.doc_sha256 == reading.doc_sha256
        and word.ref.page == reading.page
        and reading.box.contains(word.box, _SLACK)
    )


def _kind_and_source(reading: CellReading) -> tuple[str, SourceKind]:
    """Name a record's kind, and the word layer it reads: only a plain reading names its own."""
    match reading:
        case ReviewedReading():
            return "reading", reading.source
        case CorrectedReading():
            return "correction", SourceKind.OCR
        case UntestedReading():
            return "untested", SourceKind.OCR
        case PanelReading():
            return "panel", SourceKind.OCR
        case _:
            assert_never(reading)


def _finding(code: str, reading: CellReading, message: str) -> Finding:
    kind, _ = _kind_and_source(reading)
    subject = f"{reading.doc_sha256[:8]}:{kind}:{reading.id}"
    return Finding(Severity.BLOCK, code, subject, message, reading.page, reading.doc_sha256)


def reading_for(
    cell_words: Sequence[Word],
    page_words: Sequence[Word],
    source: SourceKind,
    readings: Sequence[CellReading],
) -> CellReading | Finding | None:
    """Find the one record that reads a cell, and check that its box holds the cell.

    A record is a candidate when it reads words of `source`, as a reading names its own source
    and a record of any other kind reads OCR alone, and its box, grown by 1.0 point on
    every side, holds a word of the cell on the record's file and page. The words of
    `page_words` that the box holds must be exactly the words of the cell, each as many times,
    and the texts of the cell's words, joined by one space in the order given, must equal the
    record's `seen`. So a box that holds part of a cell, or two cells, is stale for each of them.

    Parameters
    ----------
    cell_words : Sequence[Word]
        The words of the cell, in the order the cell was lexed in.
    page_words : Sequence[Word]
        Every word of the page, as the cells were cut from them.
    source : SourceKind
        The source of the page's words.
    readings : Sequence[CellReading]
        The records of the document's cells, of any kind.

    Returns
    -------
    CellReading or Finding or None
        None when no record is a candidate. The record when exactly one is and its box holds
        exactly the cell's words, which join to `seen`. Otherwise a BLOCK finding on the
        record's page with the subject ``"<doc sha8>:reading:<id>"``, with ``correction``,
        ``untested`` or ``panel`` in place of ``reading`` for a record of that kind:
        "duplicate_reading" for two or more candidates, of any two kinds, named by the least id, or
        "stale_reading" for one whose box does not hold exactly the cell's words, each as many
        times, or whose cell does not join to `seen`.
    """
    candidates = sorted(
        (
            reading
            for reading in readings
            if _kind_and_source(reading)[1] is source
            and any(_holds(reading, word) for word in cell_words)
        ),
        key=lambda reading: reading.id,
    )
    if not candidates:
        return None
    reading = candidates[0]
    if len(candidates) > 1:
        ids = ", ".join(candidate.id for candidate in candidates)
        return _finding("duplicate_reading", reading, f"readings {ids} each hold a word of a cell")
    held = tuple(word for word in page_words if _holds(reading, word))
    text = " ".join(word.text for word in cell_words)
    if len(held) != len(cell_words) or any(
        held.count(word) != cell_words.count(word) for word in cell_words
    ):
        in_box = " ".join(word.text for word in held)
        message = f"the words in the box, {in_box!r}, are not the cell's words, {text!r}"
        return _finding("stale_reading", reading, message)
    if text != reading.seen:
        message = f"the cell prints {text!r} where the reading saw {reading.seen!r}"
        return _finding("stale_reading", reading, message)
    return reading


def seen_value(amount: Amount) -> Decimal | None:
    """Return the number that the words of a read cell give, before its record changed it.

    A corrected or untested `Amount` keeps the text OCR returned and prints the reader's number.
    This reads that text, less each mark that ends it, with a space before it or none, through the
    reader of `lex_cell`, and gives it the sign of the number the cell prints. So "(5,678)‡"
    gives -5,678, and a sum can be tried with the value OCR read, and pass only for the right
    digits (shape 9 of the step 8 plan). A number that the reader changed only by dropping its
    minus keeps the minus, so "-11.0" read as 11.0 gives -11.0 (decision 69). None when the text
    is no one number, such as ".1,816,142" with a speck before its first digit (BIB-Q66), which no
    untested reading takes.
    """
    number = _read_number(_without_marks(amount.text, amount.marks))
    if number is None or (number.is_signed() and number == -amount.printed):
        return number
    return number.copy_sign(amount.printed)


def correction_keeps_digits(amount: Amount) -> bool:
    """Return whether a corrected `Amount` keeps every digit and the sign of the words OCR read.

    It gives `keeps_digits` of the cell's text less each mark that ends it, as `seen_value`
    reads it, and the number the cell prints, so ``(55.000)`` read as -55,000 keeps its
    digits. The gate needs no passing sum for such a cell in a column that declares its
    decimals (design section 16.4, clause 4).

    Raises
    ------
    ValueError
        When the `Amount` is not corrected, a bug of the caller.
    """
    if amount.reading is not Reading.CORRECTED:
        raise ValueError(f"the cell {amount.text!r} is {amount.reading}, not corrected")
    return keeps_digits(_without_marks(amount.text, amount.marks), f"{amount.printed:f}")


def _without_marks(text: str, marks: Sequence[str]) -> str:
    """Return a cell's text less each of its marks that ends it, after a space or with none."""
    for mark in reversed(marks):
        if text.endswith(f" {mark}"):
            text = text.removesuffix(f" {mark}")
        elif text.endswith(mark):
            text = text.removesuffix(mark)
        else:
            break
    return text


def apply_reading(
    cell: Cell, words: Sequence[Word], source: SourceKind, reading: CellReading
) -> Cell | Finding:
    """Apply a record of a cell to the cell it was written for.

    Only an `Amount` or an `Unreadable` takes a reviewed reading, a correction or a panel reading,
    and only an `Amount` an untested reading. The record must read the cell's word source, as a
    reading names its own and the others read OCR alone, its box must hold each of the cell's words
    on its file and page, and the cell's text must equal its `seen`, so a record never puts its
    value on another cell's words (68-4).

    Then a reading of None accepts the cell as null. A reading of a dash makes a `Dash` of an OCR
    cell with no text, and is refused for any other cell. Any other reading must pass the tests of
    design section 16.2 that step 7 builds, on the cell's text less each mark that ends an
    `Amount`, with a space before it or none, such as a small raised footnote digit or a ``‡``.
    Clause 6: on a text layer that text holds no OCR confusable glyph. Clause 8: on an OCR page, a
    reading that reads as the very number an `Amount` already prints, with an equal ``as_tuple()``,
    confirms it. Clauses 1 to 5: otherwise `transliteration_ok` must pass. Clause 8 on a text layer
    waits for step 8, which settles whether clause 6 still applies to it (decision 18). No column
    format applies, so "29.18" reads in a one-decimal column, and `assemble` makes the tests that
    need the column.

    A correction must pass `correction_ok` on the same text, so it reads one number word or one
    glyph as another number with the word's sign, or drops the word's minus (decisions 36, 41, 49
    and 69, design section 16.4). On an `Amount` its number must also differ from the number the
    cell prints, and keep its sign unless it is that number less its minus. An
    `Unreadable` cell takes it as an `Amount` does, so ".1,816,142", which lexes as "grouping",
    reads as 1,816,142 (BIB-Q66).

    An untested reading passes the same tests with `untested_ok` in place of `correction_ok`, so
    the cell always has a number of its own to try the sums with (design section 16.5).

    A panel reading gives its number as it is, whatever the text prints, since its readers saw the
    image (design section 16.6). The gate and the rule that wrote it hold the number.

    Parameters
    ----------
    cell : Cell
        The cell as lexed from its words.
    words : Sequence[Word]
        The cell's words, which its refs name, in its order.
    source : SourceKind
        The source of the words of the cell's page.
    reading : CellReading
        The record that the cell names, or that `reading_for` found for it.

    Returns
    -------
    Cell or Finding
        For a reading of None, an `Unreadable` accepted by the reading's id. It keeps the
        reason of an `Unreadable` cell and gives an `Amount` the reason "reviewed_null". For a
        reading of a dash, a `Dash` with no text that names the reading and means no value, until
        the caller gives it the meaning of its column. For any other reading, a reviewed `Amount`
        of the cell's text and words, the reading's source and the reading's id, with the marks of
        an `Amount` cell. For a correction, a
        corrected `Amount` of the cell's text and words, source OCR and the record's id, with
        the marks of an `Amount` cell, for an untested reading an untested one, and for a panel
        reading one of its grade.
        Its number is the reading, read as one signed number by the grammar `lex_cell` uses
        for one word. A BLOCK finding on the record's page, with the subject of `reading_for`,
        takes the place of the cell in two cases. "stale_reading" means the cell is not the one
        the record was written for. "reading_refused" means the cell takes no such record, or
        the reading fails clause 6, or confirms no number and fails `transliteration_ok`, or
        the correction fails `correction_ok`, or the untested reading `untested_ok`, or either
        confirms the number of an `Amount` or gives another number of the other sign.

    Raises
    ------
    ValueError
        When `words` are not the words the cell's refs name, a bug of the caller.
    """
    match reading:
        case ReviewedReading():
            return _reviewed(cell, words, source, reading)
        case CorrectedReading():
            return _renumbered(cell, words, source, reading, correction_ok, Reading.CORRECTED)
        case UntestedReading() if isinstance(cell, Unreadable):
            message = f"the scan's {cell.text!r} is no number that an untested reading changes"
            return _finding("reading_refused", reading, message)
        case UntestedReading():
            return _renumbered(cell, words, source, reading, untested_ok, Reading.UNTESTED)
        case PanelReading():
            return _graded(cell, words, source, reading)
        case _:
            assert_never(reading)


def _stale(
    cell: Amount | Unreadable, words: Sequence[Word], source: SourceKind, reading: CellReading
) -> Finding | None:
    """Return stale_reading unless the record reads the cell's source, box and text."""
    if tuple(word.ref for word in words) != cell.words:
        raise ValueError(f"the words given are not the words of the cell {cell.text!r}")
    kind, read_from = _kind_and_source(reading)
    if read_from is not source:
        message = f"the {kind} record is of the {read_from} words, and the cell's are {source}"
        return _finding("stale_reading", reading, message)
    if not all(_holds(reading, word) for word in words):
        message = f"a word of the cell is not in the {kind} record's box on its file and page"
        return _finding("stale_reading", reading, message)
    if cell.text != reading.seen:
        message = f"the cell prints {cell.text!r} where the {kind} record saw {reading.seen!r}"
        return _finding("stale_reading", reading, message)
    return None


def _reviewed(
    cell: Cell, words: Sequence[Word], source: SourceKind, reading: ReviewedReading
) -> Cell | Finding:
    if not isinstance(cell, Amount | Unreadable):
        return _finding("reading_refused", reading, f"a {type(cell).__name__} takes no reading")
    if (stale := _stale(cell, words, source, reading)) is not None:
        return stale
    if reading.reading is None:
        reason = cell.reason if isinstance(cell, Unreadable) else UnreadableReason.REVIEWED_NULL
        return Unreadable(cell.text, cell.words, reason, reading.id)
    if reading.reading in _DASHES and source is SourceKind.OCR and not cell.text:
        return Dash(cell.text, cell.words, DashMeaning.NO_VALUE, review_id=reading.id)
    marks = cell.marks if isinstance(cell, Amount) else ()
    kept = _without_marks(cell.text, marks)
    number = _read_number(reading.reading)
    if source is SourceKind.TEXT_LAYER and prints_confusable(kept):
        message = f"the text layer prints {kept!r} with a letter that OCR confuses for a digit"
        return _finding("reading_refused", reading, message)
    confirms = (
        source is SourceKind.OCR
        and isinstance(cell, Amount)
        and number is not None
        and number.as_tuple() == cell.printed.as_tuple()
    )
    if number is None or not (confirms or transliteration_ok(kept, reading.reading)):
        message = f"{reading.reading!r} is not one number with the digits of {kept!r}"
        return _finding("reading_refused", reading, message)
    return Amount(
        number, cell.text, cell.words, reading.source, Reading.REVIEWED, reading.id, marks
    )


def _renumbered(
    cell: Cell,
    words: Sequence[Word],
    source: SourceKind,
    reading: CorrectedReading | UntestedReading,
    may_read: Callable[[str, str], bool],
    how: Reading,
) -> Cell | Finding:
    """Give a cell the other number that a named reader reads, when `may_read` allows it."""
    if not isinstance(cell, Amount | Unreadable):
        kind, _ = _kind_and_source(reading)
        message = f"a {type(cell).__name__} takes no {kind} record"
        return _finding("reading_refused", reading, message)
    if (stale := _stale(cell, words, source, reading)) is not None:
        return stale
    marks = cell.marks if isinstance(cell, Amount) else ()
    kept = _without_marks(cell.text, marks)
    number = _read_number(reading.reading)
    if number is None or not may_read(kept, reading.reading):
        message = f"{reading.reading!r} reads {kept!r} as no other number with its sign"
        return _finding("reading_refused", reading, message)
    if isinstance(cell, Amount) and (
        number == cell.printed
        or (number.is_signed() is not cell.printed.is_signed() and number != -cell.printed)
    ):
        message = f"{reading.reading!r} keeps the number of {kept!r} or changes its sign"
        return _finding("reading_refused", reading, message)
    return Amount(number, cell.text, cell.words, SourceKind.OCR, how, reading.id, marks)


def _graded(
    cell: Cell, words: Sequence[Word], source: SourceKind, reading: PanelReading
) -> Cell | Finding:
    """Give a cell the number that a panel reads, with the `Reading` of its grade."""
    if not isinstance(cell, Amount | Unreadable):
        message = f"a {type(cell).__name__} takes no panel record"
        return _finding("reading_refused", reading, message)
    if (stale := _stale(cell, words, source, reading)) is not None:
        return stale
    marks = cell.marks if isinstance(cell, Amount) else ()
    match reading.grade:
        case Grade.PROVEN:
            how = Reading.PANEL_PROVEN
        case Grade.AGREED:
            how = Reading.PANEL_AGREED
        case Grade.UNCERTAIN:
            how = Reading.PANEL_UNCERTAIN
        case _:
            assert_never(reading.grade)
    return Amount(reading.values[0], cell.text, cell.words, SourceKind.OCR, how, reading.id, marks)


def left_by_floor(cell: Cell, words: Sequence[Word], col: ColumnSpec, records: CellRecords) -> Cell:
    """Return a cell that no reading accepted, as its column and the records' floors leave it.

    A dash whose one word ``col.ocr_dashes`` lists stays a `Dash` at any confidence, since the list
    rests on the pages and not on OCR (decision 71). Any other cell is as `floored` leaves it.
    `assemble` calls this, and so must any reader that lexes a cell again, so that both apply one
    floor (68-16).
    """
    if isinstance(cell, Dash) and cell.text in col.ocr_dashes:
        return cell
    return floored(cell, words, records.confidence_floor, records.pinned_floor)


def floored(
    cell: Cell, words: Sequence[Word], floor: float, pinned_floor: float | None = None
) -> Cell:
    """Return a cell as the OCR confidence floor leaves it, when no reading accepted it.

    A cell that reads as an `Amount`, a `Dash` or a `NotApplicable`, and holds an OCR word whose
    confidence is under `floor`, is `Unreadable` with "low_confidence": such a word needs a
    reading before its cell reads as anything (design section 8.3, F027, F039). The one
    exception is a number that `pinnable` keeps, under a `pinned_floor` that the table sets,
    which stays an `Amount` until a check pins it or a reading reads it (decision 46). Any other
    cell comes back as it is.
    """
    if pinned_floor is not None and pinnable(cell, words, floor, pinned_floor):
        return cell
    if _any_under(floor, words) and isinstance(cell, Amount | Dash | NotApplicable):
        return Unreadable(cell.text, cell.words, UnreadableReason.LOW_CONFIDENCE)
    return cell


def faint_dash(cell: Cell, words: Sequence[Word], floor: float) -> bool:
    """Return whether a cell is a dash only because its column lists what OCR gives one.

    OCR read its word under `floor`, or read a word that is no dash as printed, such as ``:``, at
    any confidence. Without the list such a cell is `Unreadable`, so the list alone makes it a dash
    (decision 71). It publishes, and a sum that reads it proves no other cell, since a number that
    OCR misread as a dash and a faint number beside it could pass that sum with both wrong.
    """
    return isinstance(cell, Dash) and (
        _any_under(floor, words) or cell.text.removeprefix("$ ") not in _DASHES
    )


def _any_under(floor: float, words: Sequence[Word]) -> bool:
    """Return whether OCR read a word under the floor. A text layer gives no confidence."""
    return any(word.confidence is not None and word.confidence < floor for word in words)


def pinnable(cell: Cell, words: Sequence[Word], floor: float, pinned_floor: float) -> bool:
    """Return whether a cell is a number under the floor that the pinned rule keeps for a check.

    The cell is an `Amount` read from its own words, zero or not, with an OCR word whose
    confidence is under `floor` and none under `pinned_floor`. An exact check that reads it and
    passes pins it when every other cell the check reads is sure (decision 46). Words that read
    as no number, such as ``O`` or ``7,4`` in a one-decimal column, a dash and a value that a
    record gave are never pinnable.
    """
    if not isinstance(cell, Amount) or cell.reading is not Reading.DIRECT:
        return False
    confidences = [word.confidence for word in words if word.confidence is not None]
    return any(each < floor for each in confidences) and min(confidences) >= pinned_floor
