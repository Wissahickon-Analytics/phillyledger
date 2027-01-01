"""Build a table from its cut pages and matched rows, lexing each cell and applying its records."""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import assert_never

from checkedtables.cells import Amount, Blank, Cell, Dash, NotApplicable, Text, Unreadable
from checkedtables.columns import ColumnSpec
from checkedtables.kinds import SourceKind, ValueKind
from checkedtables.lex import _DASHES, _read_number, lex_cell
from checkedtables.pipeline import CutPage, CutPages
from checkedtables.records import (
    CellReading,
    CellRecords,
    CorrectedReading,
    DashRule,
    PanelReading,
    ReviewedReading,
    UntestedReading,
    _finding,
    apply_reading,
    left_by_floor,
    reading_for,
)
from checkedtables.refs import Sha256
from checkedtables.rows import KeyedRow, _words
from checkedtables.table import Column, Finding, Row, Severity, Table, TableId
from checkedtables.words import Word


@dataclass(frozen=True, slots=True)
class Assembly:
    """A table built from its rows, or the findings that make it impossible to build.

    Attributes
    ----------
    table : Table or None
        The table. None when two rows share a key or a row's parent is the key of no row.
    findings : tuple[Finding, ...]
        The findings of the cells and of the table, as `assemble` gives them.
    used : frozenset[str]
        The ids of the readings and dash rules that changed a cell.
    """

    table: Table | None
    findings: tuple[Finding, ...]
    used: frozenset[str]


@dataclass(frozen=True, slots=True)
class _Step:
    """A cell after one step of `assemble`, the findings of the step, and the records it used."""

    cell: Cell
    findings: tuple[Finding, ...] = ()
    used: tuple[str, ...] = ()


def assemble(
    table_id: TableId, cut: CutPages, rows: Sequence[KeyedRow], records: CellRecords
) -> Assembly:
    """Build a table from the rows of its cut pages, reading each cell from its words.

    Each cell is lexed with `lex_cell` and the source of its own page (F038). A dash rule of the
    table that names the cell's column and row then gives a `Dash` the rule's meaning, and
    names itself on the dash when that meaning is ZERO. Then `reading_for` looks for a reading
    of the cell among the words of its cut page, and `apply_reading` applies the one it finds.
    In a count column a reading with a point, and any reading but null of a cell that prints
    two number words, is refused first (design section 16.2), and so is a correction or an
    untested reading that prints other decimals than its column declares, when the column
    declares them (section 16.4). A cell that no reading accepts is
    as `left_by_floor` leaves it: one that reads as an `Amount`, a `Dash` or a `NotApplicable` and
    holds an OCR word under the records' floor is `Unreadable` with "low_confidence", whether
    no reading covers it or its reading is refused or stale (design section 8.3, F027, F028),
    unless it is a number that the records' pinned floor keeps for a check (decision 46) or a dash
    whose word its column lists (decision 71).

    Parameters
    ----------
    table_id : TableId
        The table and its instance. A dash rule or a record of a cell applies when its table is
        the id's name.
    cut : CutPages
        The table's cut pages, from `cut_pages`.
    rows : Sequence[KeyedRow]
        The matched rows, in print order, from `match_rows` or `read_grammar`.
    records : CellRecords
        The readings and dash rules of this document, and its confidence floor.

    Returns
    -------
    Assembly
        The table, with a column for each column of the first page's binding, in its declared
        order, with the caption it prints there, and a row for each keyed row. A row's
        `label_words` are its prefix words, then its label words. A record is in `used` when it
        changed a cell. The findings come cell by cell, then for the table. The findings of
        `reading_for` and `apply_reading` keep their own subjects. The others are BLOCK, with
        the subject
        ``"<doc sha8>:<table id>:<row key>"``: ``duplicate_dash_rule`` on the row's page for a
        dash that two or more rules name, which keeps its meaning, ``unreadable_cell`` on the
        row's page for an `Unreadable` cell that no reading accepts, and then, on no page,
        ``duplicate_key`` for each key that two or more rows hold and ``dangling_parent`` for
        each row whose parent no row holds. Either of the last two leaves no table.
    """
    page_words = {page.number: _page_words(page) for page in cut.pages}
    sha = next(word.ref.doc_sha256 for words in page_words.values() for word in words)
    subject = f"{sha[:8]}:{table_id}"
    specs = {spec.name: spec for spec, _ in cut.binding.columns}
    pages = {page.number: page for page in cut.pages}
    rules = tuple(rule for rule in records.dash_rules if rule.table == table_id.name)
    readings = tuple(reading for reading in records.readings if reading.table == table_id.name)
    findings: list[Finding] = []
    used: set[str] = set()
    built: list[Row] = []
    for keyed in rows:
        raw, source = keyed.raw, pages[keyed.raw.page].source
        where = f"{subject}:{keyed.key}"
        cells: list[Cell] = []
        for name, words in raw.cells:
            ruled = tuple(rule for rule in rules if rule.covers(name, keyed.key))
            dashed = _dashed(lex_cell(words, specs[name], source), ruled, where, raw.page, sha)
            found = reading_for(words, page_words[raw.page], source, readings)
            read = _read(dashed.cell, words, source, specs[name], found, records)
            findings += (*dashed.findings, *read.findings)
            findings += _unaccepted(read.cell, name, where, raw.page, sha)
            used.update((*dashed.used, *read.used))
            cells.append(read.cell)
        label = tuple(word.ref for word in (*raw.prefix, *raw.label_words))
        built.append(
            Row(
                keyed.key,
                keyed.kind,
                keyed.label,
                keyed.parent,
                raw.page,
                label,
                tuple(cells),
                keyed.entity,
                keyed.unit,
            )
        )
    stops = _stops(built, subject, sha)
    if stops:
        return Assembly(None, (*findings, *stops), frozenset(used))
    captions = dict(cut.binding.captions)
    columns = tuple(
        Column(spec.name, spec.kind, captions.get(spec.name, ""), lane is not None, spec.density)
        for spec, lane in cut.binding.columns
    )
    numbers = tuple(page.number for page in cut.pages)
    table = Table(table_id, sha, cut.era.name, numbers, columns, tuple(built))
    return Assembly(table, tuple(findings), frozenset(used))


def _page_words(page: CutPage) -> tuple[Word, ...]:
    """Return every word of a cut page: its header, its rows and its furniture."""
    lines = (*page.header, *page.furniture)
    return (
        *(word for line in lines for word in line.words),
        *(word for raw in page.raws for word in _words(raw)),
    )


def _dashed(cell: Cell, rules: Sequence[DashRule], subject: str, page: int, sha: Sha256) -> _Step:
    """Give a dash the meaning of the one dash rule that names it."""
    if not isinstance(cell, Dash) or not rules:
        return _Step(cell)
    if len(rules) > 1:
        ids = ", ".join(sorted(rule.id for rule in rules))
        message = f"dash rules {ids} each name the dash {cell.text!r}"
        found = Finding(Severity.BLOCK, "duplicate_dash_rule", subject, message, page, sha)
        return _Step(cell, (found,))
    [rule] = rules
    ruled = rule.applied(cell)
    return _Step(ruled, used=() if ruled == cell else (rule.id,))


def _read(
    cell: Cell,
    words: Sequence[Word],
    source: SourceKind,
    spec: ColumnSpec,
    found: CellReading | Finding | None,
    records: CellRecords,
) -> _Step:
    """Apply the record that `reading_for` found, or else the OCR confidence floor.

    A record that is refused or stale leaves the cell as the floor leaves it, so an OCR word
    under the floor never reads as a number without a record that applies (F028).
    """
    unread = left_by_floor(cell, words, spec, records)
    match found:
        case None:
            return _Step(unread)
        case Finding():
            return _Step(unread, (found,))
        case ReviewedReading() | CorrectedReading() | UntestedReading() | PanelReading():
            refused = (
                _count_refusal(cell, spec, found)
                or _decimals_refusal(spec, found)
                or _dash_refusal(spec, found)
            )
            applied = apply_reading(cell, words, source, found) if refused is None else refused
            match applied:
                case Finding():
                    return _Step(unread, (applied,))
                case Dash():
                    return _Step(replace(applied, meaning=spec.dash), used=(found.id,))
                case Amount() | NotApplicable() | Blank() | Unreadable() | Text():
                    return _Step(applied, used=(found.id,))
                case _:
                    assert_never(applied)
        case _:
            assert_never(found)


def _count_refusal(cell: Cell, spec: ColumnSpec, reading: CellReading) -> Finding | None:
    """Refuse a record that a count column cannot take, which `apply_reading` cannot see.

    A count has no fraction, so a reading with a point is refused. A count cell that prints two
    number words takes a null reading alone, since VAL reads such a cell as two counts in one
    lane, where the reading rule would join them at a point (design section 16.2).
    """
    if spec.kind is not ValueKind.COUNT or reading.reading is None:
        return None
    if "." in reading.reading:
        message = f"a count takes no point, and {reading.reading!r} prints one"
        return _finding("reading_refused", reading, message)
    text = cell.text if isinstance(cell, Amount | Unreadable) else ""
    if sum(any(glyph.isascii() and glyph.isdigit() for glyph in w) for w in text.split()) > 1:
        message = f"a count cell of two number words, {text!r}, reads only null"
        return _finding("reading_refused", reading, message)
    return None


def _decimals_refusal(spec: ColumnSpec, reading: CellReading) -> Finding | None:
    """Refuse a record's number that prints other decimals than its column declares.

    A correction may change a point, so it reads only as many decimals as the column prints,
    and "12.037.221" reads as 12,037,221 alone where the column declares none (design section
    16.4). An untested reading and a panel reading are held to the same. A plain reading keeps its
    rule, under which no column format applies.
    """
    if isinstance(reading, ReviewedReading) or spec.fmt.decimals is None:
        return None
    number = _read_number(reading.reading)
    if number is None or len(f"{number:f}".partition(".")[2]) == spec.fmt.decimals:
        return None
    message = f"{reading.reading!r} prints other decimals than the column's {spec.fmt.decimals}"
    return _finding("reading_refused", reading, message)


def _dash_refusal(spec: ColumnSpec, reading: CellReading) -> Finding | None:
    """Refuse a record that reads a dash in a column whose `ocr_dashes` does not list that dash."""
    if reading.reading not in _DASHES or reading.reading in spec.ocr_dashes:
        return None
    message = f"the column lists no dash of a scan as {reading.reading!r}"
    return _finding("reading_refused", reading, message)


def _unaccepted(
    cell: Cell, column: str, subject: str, page: int, sha: Sha256
) -> tuple[Finding, ...]:
    """Return the finding for an `Unreadable` cell that no reading accepts, if the cell is one."""
    if not isinstance(cell, Unreadable) or cell.accepted_by is not None:
        return ()
    message = f"{column}: {cell.text!r} reads as no value ({cell.reason})"
    return (Finding(Severity.BLOCK, "unreadable_cell", subject, message, page, sha),)


def _stops(rows: Sequence[Row], subject: str, sha: Sha256) -> tuple[Finding, ...]:
    """Return the findings that leave no table: two rows of one key, and a missing parent."""
    keys = [row.key for row in rows]
    repeated = [key for key in dict.fromkeys(keys) if keys.count(key) > 1]
    dangling = [row for row in rows if row.parent is not None and row.parent not in keys]
    return (
        *(
            _stop("duplicate_key", f"{subject}:{key}", f"{keys.count(key)} rows hold the key", sha)
            for key in repeated
        ),
        *(
            _stop(
                "dangling_parent",
                f"{subject}:{row.key}",
                f"no row holds its parent {row.parent}",
                sha,
            )
            for row in dangling
        ),
    )


def _stop(code: str, subject: str, message: str, sha: Sha256) -> Finding:
    return Finding(Severity.BLOCK, code, subject, message, None, sha)
