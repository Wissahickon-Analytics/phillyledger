"""What the declared checks leave unchecked, as findings beside the results.

A declared check that gives no result would otherwise pass in silence, as a remaining-budget
check did when its column was not bound (MSCH-Q14), and so would a total whose parts were lost
(design section 8.2 item 7, changes 1 and 2).
"""

from collections.abc import Sequence
from typing import assert_never

from checkedtables.cells import Amount
from checkedtables.checks.dsl import (
    CellRef,
    CellSel,
    CellsEqual,
    Check,
    CheckSet,
    ChildrenSum,
    ColumnSum,
    FileCellSel,
    Ratio,
    RowDifference,
    RowSum,
)
from checkedtables.checks.engine import (
    CellKind,
    FailureKey,
    Outcome,
    Result,
    _covers,
    _names,
    _operand,
    _resolve,
    _scope,
    _select,
)
from checkedtables.table import Finding, Row, RowKey, RowKind, Severity, Table, TableId

_FirstCell = tuple[str, TableId, RowKey | None, str | None]


def check_coverage(
    tables: Sequence[Table], checks: Sequence[CheckSet], results: Sequence[Result]
) -> tuple[Finding, ...]:
    """Return a finding for each check or total that the results leave unchecked.

    Each is BLOCK but for the one case of ``check_all_missing`` below.

    - ``check_not_evaluated``: a declared check with no result on a table in its scope. A
      `CellsEqual` runs on the tables its cells name, and every other relation on each table
      named as its set is, of an era that the set names where it names any.
    - ``check_all_missing``: every result of a check on one table is MISSING_OPERAND, so
      evidence that disappears does not pass. It is WARN, whatever the check's severity, for a
      `Ratio` that names `zero_bases`, all of them columns of the table, when each row it selects
      prints a dash for the ratio and one of two cases holds in all of them. In the first, the
      denominator and each of those columns are zero, as on FY2010 page 73 of the supplemental
      report (decision 73). In the second, the numerator is zero, and the denominator and each of
      those columns have a value, as on FY2012 page 76 (decision 74). A heading that prints
      nothing in the check's columns is passed over.
    - ``total_without_parts``: a TOTAL or SUBTOTAL row of any table that holds an `Amount`, has
      no child, and is named as its total by no `ColumnSum` in scope and no `CellsEqual`.

    A result answers a check by its relation too: a result keyed on the first left cell of a
    `CellsEqual` of its id answers that check alone, so it never hides a row check of the same
    id that gave no result of its own (65-2).

    Returns
    -------
    tuple[Finding, ...]
        The findings, sorted. A check finding's subject ends with the check's id, and a total's
        with its row key.
    """
    equal = frozenset(
        _first_cell(check.id, check.left[0])
        for check_set in checks
        for check in check_set.checks
        if isinstance(check, CellsEqual)
    )
    found = (
        *(
            finding
            for check_set in checks
            for check in check_set.checks
            for table in _scope(check_set, check, tables)
            for finding in _unevaluated(check, table, results, equal)
        ),
        *(finding for table in tables for finding in _totals_without_parts(table, checks)),
    )
    return tuple(sorted(found))


def _unevaluated(
    check: Check, table: Table, results: Sequence[Result], equal: frozenset[_FirstCell]
) -> tuple[Finding, ...]:
    """Return the finding for a check that gave a table no result, or only missing operands."""
    own = [result for result in results if _answers(result.key, check, table, equal)]
    subject = f"{table.doc_sha256[:8]}:{table.id}:{check.id}"
    if not own:
        message = f"{check.id} gives no result on this table"
        return (
            Finding(
                Severity.BLOCK, "check_not_evaluated", subject, message, None, table.doc_sha256
            ),
        )
    if all(result.outcome is Outcome.MISSING_OPERAND for result in own):
        message = f"every result of {check.id} misses an operand"
        expected = isinstance(check, Ratio) and _dashes_are_expected(check, table)
        severity = Severity.WARN if expected else Severity.BLOCK
        return (Finding(severity, "check_all_missing", subject, message, None, table.doc_sha256),)
    return ()


def _dashes_are_expected(check: Ratio, table: Table) -> bool:
    """Return whether each row prints a dash for its ratio, and one case explains all of them.

    The bases are the denominator and the `zero_bases`. In one case each base is zero. In the other
    each numerator is zero and each base has a value. It is False when the check names no
    `zero_bases` or the table lacks one. It reads the rows and not the results, since a row whose
    cells hold no value gives no result and its budget can still be blank.
    """
    refs = (check.result, check.numerator, check.denominator, *check.zero_bases)
    columns = tuple(name for ref in refs if (name := _resolve(ref, table)) is not None)
    if not check.zero_bases or len(columns) != len(refs):
        return False
    bases_are_zero = numerators_are_zero = True
    for row in _select(check.rows, table):
        cells = tuple(_operand(table, row, column) for column in columns)
        if row.kind is RowKind.HEADING and all(each.cell is CellKind.BLANK for each in cells):
            continue
        result, numerator, *bases = cells
        if result.cell is not CellKind.DASH or any(base.value is None for base in bases):
            return False
        bases_are_zero = bases_are_zero and all(base.value == 0 for base in bases)
        numerators_are_zero = numerators_are_zero and numerator.value == 0
    return bases_are_zero or numerators_are_zero


def _first_cell(check_id: str, cell: CellRef) -> _FirstCell:
    """Return the id and the cell that key the results of a `CellsEqual`."""
    return (check_id, cell.table, cell.row, cell.column)


def _answers(key: FailureKey, check: Check, table: Table, equal: frozenset[_FirstCell]) -> bool:
    """Return whether a result's key is one of the check's on this table.

    A `CellsEqual` gives one result in a file, keyed on its first left cell, which answers for
    every table it names. One of `FileCellSel` cells gives one result, keyed on the file of its
    first left cell, which answers for the tables of every file it names. A result whose id and
    cell are those of a `CellsEqual` in `equal` answers no other relation.
    """
    if key.check_id != check.id:
        return False
    at = (key.table, key.row, key.column)
    match check:
        case CellsEqual(left=(FileCellSel() as first, *_)):
            return (key.doc_sha256, *at) == (first.doc_sha256, first.table, first.row, first.column)
        case CellsEqual(left=(CellSel() as first, *_)):
            same = (first.table, first.row, first.column)
            return key.doc_sha256 == table.doc_sha256 and at == same
        case CellsEqual():
            return False
        case RowSum() | RowDifference() | ColumnSum() | ChildrenSum() | Ratio():
            own = (key.check_id, *at) not in equal
            return (key.doc_sha256, key.table) == (table.doc_sha256, table.id) and own
        case _:
            assert_never(check)


def _totals_without_parts(table: Table, checks: Sequence[CheckSet]) -> tuple[Finding, ...]:
    """Return a finding for each total or subtotal with a number, no child, and no check."""
    named = _named_totals(table, checks)
    return tuple(
        Finding(
            Severity.BLOCK,
            "total_without_parts",
            f"{table.doc_sha256[:8]}:{table.id}:{row.key}",
            f"{row.label.text} holds a number and has no child, and no check names it as a total",
            row.page,
            table.doc_sha256,
        )
        for row in table.rows
        if row.kind in (RowKind.TOTAL, RowKind.SUBTOTAL)
        and any(isinstance(cell, Amount) for cell in row.cells)
        and not _has_child(table, row)
        and row.key not in named
    )


def _has_child(table: Table, row: Row) -> bool:
    """Return whether another row of the table names this row as its parent."""
    return any(child.key != row.key for child in table.children(row.key))


def _named_totals(table: Table, checks: Sequence[CheckSet]) -> frozenset[RowKey]:
    """Return the rows of a table that a `ColumnSum` in scope or a `CellsEqual` names as total."""
    summed = (
        check.total
        for check_set in checks
        if _covers(check_set, table)
        for check in check_set.checks
        if isinstance(check, ColumnSum)
    )
    equal = (
        cell.row
        for check_set in checks
        for check in check_set.checks
        if isinstance(check, CellsEqual)
        for cell in check.left
        if _names(table, cell)
    )
    return frozenset((*summed, *equal))
