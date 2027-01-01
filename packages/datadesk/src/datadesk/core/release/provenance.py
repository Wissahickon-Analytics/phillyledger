"""Read each cell of a table again from its words, so that a cell changed after parsing is caught.

A hand-edited cell that keeps its words would pass every check that its row still adds up for,
and a cell may change in a way that keeps every sum. Reading the words again ties each published
cell to the page (design section 3.2, decision 10).
"""

from collections.abc import Sequence
from dataclasses import replace
from typing import assert_never

from checkedtables.cells import Amount, Blank, Cell, Dash, NotApplicable, Text, Unreadable
from checkedtables.columns import ColumnSpec
from checkedtables.lex import lex_cell
from checkedtables.records import CellReading, CellRecords, DashRule, apply_reading, left_by_floor
from checkedtables.refs import WordRef
from checkedtables.table import Finding, Row, Severity, Table
from checkedtables.words import Document, Word
from datadesk.core.records import words_of


def verify_cell_provenance(
    table: Table,
    doc: Document,
    cut_formats: Sequence[ColumnSpec],
    readings: Sequence[CellReading],
    floor: float,
    pinned_floor: float | None = None,
    dash_rules: Sequence[DashRule] = (),
) -> tuple[Finding, ...]:
    """Return a BLOCK ``provenance_mismatch`` finding for each cell that its words do not give.

    For each cell with words, the words come from `doc` by ref and are lexed with the column's
    spec and the source of their page, as `assemble` lexes them. A dash that one of `dash_rules`
    covers takes its meaning, and one that two cover keeps its own. When the cell names a record,
    as an `Amount` or a `Dash` that a record gave or an accepted `Unreadable` does, that record is
    applied with `apply_reading`, which holds it to the cell's box and source (68-4). Otherwise the
    confidence floor applies through `left_by_floor`, as in `assemble` (68-16). The cell must equal
    the result. A ref that names no word of `doc`, as a ref of another file does, and a record
    that `readings` lacks or that does not apply are mismatches too.

    Parameters
    ----------
    cut_formats : Sequence[ColumnSpec]
        The columns of the table's era.
    readings : Sequence[CellReading]
        The records of the document's cells, of every kind. Those of another table are
        left out, as `assemble` leaves them out.
    floor : float
        The OCR confidence floor that the parse applied.
    pinned_floor : float or None
        The pinned floor of the table's catalog entry, which `left_by_floor` applies as `assemble`
        does (decision 46).
    dash_rules : Sequence[DashRule]
        The dash rules of the document. Those of another table are left out.

    Returns
    -------
    tuple[Finding, ...]
        One finding for each cell that differs, sorted, on its row's page, with the subject
        ``"<doc sha8>:<table id>:<row key>"`` and a message that opens with the column's name.

    Raises
    ------
    KeyError
        When a column of the table is not in `cut_formats`.
    """
    specs = {spec.name: spec for spec in cut_formats}
    words = words_of(doc, [table])
    named = {reading.id: reading for reading in readings if reading.table == table.id.name}
    rules = [rule for rule in dash_rules if rule.table == table.id.name]
    floors = CellRecords((), (), floor, pinned_floor)
    found = (
        _mismatch(table, row, column.name, problem)
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if (
            problem := _problem(
                cell,
                specs[column.name],
                doc,
                words,
                named,
                [rule for rule in rules if rule.covers(column.name, row.key)],
                floors,
            )
        )
        is not None
    )
    return tuple(sorted(found))


def _problem(
    cell: Cell,
    spec: ColumnSpec,
    doc: Document,
    words: dict[WordRef, Word],
    readings: dict[str, CellReading],
    rules: Sequence[DashRule],
    floors: CellRecords,
) -> str | None:
    """Return why a cell is not what its words give, or None when it is."""
    refs = _refs(cell)
    if not refs:
        return None
    if missing := [ref for ref in refs if ref not in words]:
        return f"no word of the file has the ref {missing[0]}"
    own = [words[ref] for ref in refs]
    source = doc.page(refs[0].page).source.kind
    read = lex_cell(own, spec, source)
    if isinstance(read, Dash) and len(rules) == 1:
        read = rules[0].applied(read)
    review = _review_id(cell)
    if review is None:
        read = left_by_floor(read, own, spec, floors)
    elif review not in readings:
        return f"the cell names the reading {review}, which the records lack"
    else:
        match apply_reading(read, own, source, readings[review]):
            case Finding() as refused:
                return f"the reading {review} does not apply: {refused.message}"
            case Dash() as applied:
                read = replace(applied, meaning=spec.dash)
            case Amount() | Blank() | NotApplicable() | Unreadable() | Text() as applied:
                read = applied
            case unhandled:
                assert_never(unhandled)
    if read != cell:
        return f"its words read as {_shown(read)}, and the cell holds {_shown(cell)}"
    return None


def _mismatch(table: Table, row: Row, column: str, problem: str) -> Finding:
    subject = f"{table.doc_sha256[:8]}:{table.id}:{row.key}"
    message = f"{column}: {problem}"
    return Finding(
        Severity.BLOCK, "provenance_mismatch", subject, message, row.page, table.doc_sha256
    )


def _refs(cell: Cell) -> tuple[WordRef, ...]:
    match cell:
        case Blank():
            return ()
        case Amount() | Dash() | NotApplicable() | Unreadable() | Text():
            return cell.words
        case _:
            assert_never(cell)


def _review_id(cell: Cell) -> str | None:
    """Return the record a cell names, which gave its number or dash or accepted it as null."""
    match cell:
        case Amount() | Dash():
            return cell.review_id
        case Unreadable():
            return cell.accepted_by
        case Blank() | NotApplicable() | Text():
            return None
        case _:
            assert_never(cell)


def _shown(cell: Cell) -> str:
    """Name a cell for a person: an `Amount` by its number, any other cell by its type."""
    match cell:
        case Amount():
            return format(cell.printed, "f")
        case Blank() | Dash() | NotApplicable() | Unreadable() | Text():
            return type(cell).__name__
        case _:
            assert_never(cell)
