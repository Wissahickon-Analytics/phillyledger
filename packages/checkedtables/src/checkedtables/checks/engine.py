"""Evaluate declared checks over tables: instances, operands, residuals and outcomes.

Each relation of `checkedtables.checks.dsl` expands into a fixed set of instances (design
section 8.2). An instance reads its total and parts from the cells, computes the residual
exactly in `Decimal` and compares it with the bound. No operand value is ever changed, and the
engine reads `Table` values alone, never words.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from decimal import (
    MAX_EMAX,
    MAX_PREC,
    MIN_EMIN,
    ROUND_HALF_EVEN,
    Context,
    Decimal,
    DivisionByZero,
    InvalidOperation,
    Overflow,
    localcontext,
)
from enum import StrEnum
from itertools import combinations
from typing import assert_never

from checkedtables.cells import Amount, Blank, Dash, NotApplicable, Reading, Text, Unreadable
from checkedtables.checks.dsl import (
    EXACT,
    Absolute,
    AdditiveRows,
    AllRows,
    CellRef,
    CellSel,
    CellsEqual,
    Check,
    CheckSet,
    ChildrenSum,
    ColumnRef,
    ColumnSum,
    Exact,
    Except,
    FileCellSel,
    FirstPresent,
    Has,
    Keys,
    Kinds,
    Minus,
    PerOperand,
    Plus,
    PlusIfPrinted,
    PlusLines,
    Ratio,
    RowDifference,
    RowSel,
    RowSum,
    Term,
    Tolerance,
    _with_tolerance,
    bound_of,
)
from checkedtables.kinds import DashMeaning, Density, SourceKind
from checkedtables.refs import Sha256
from checkedtables.table import Additivity, Finding, Row, RowKey, Severity, Table, TableId


class Outcome(StrEnum):
    """What one instance of a check found (design section 8.2, item 5).

    Attributes
    ----------
    PASS
        Every operand has a value, and the residual is under the bound, or zero for `Exact`.
    FAIL
        Every operand has a value, and the residual reaches the bound, or is not zero for
        `Exact`.
    MISSING_TOTAL
        The total of a `ColumnSum`, `ChildrenSum` or `CellsEqual` has no value while its parts
        sum to a number other than zero, and its cell is not `Unreadable`. A dash or a blank
        printed under valued parts is a fault of the source (SUPOP-Q24, BIB-Q51).
    MISSING_OPERAND
        A part has no value, a `Ratio`'s denominator is zero, the total of a row relation has
        none, a column total has none over parts that sum to zero, or a column total's cell is
        `Unreadable`. An unreadable total is a fault of the reading, not of the source: a parse
        finding stops it, or a null reading accepts it and leaves the sums that need it
        unchecked (decision 31). It is never a failure and never read as zero.
    """

    PASS = "pass"
    FAIL = "fail"
    MISSING_TOTAL = "missing_total"
    MISSING_OPERAND = "missing_operand"


class Evidence(StrEnum):
    """What an `Amount` operand rests on, which decides the proof a pass gives it (section 8.3).

    Attributes
    ----------
    TEXT_LAYER
        Words of the PDF's text layer.
    OCR
        OCR words with no reviewed reading, whose digits a passing sum does not prove.
    REVIEWED
        A record of any kind, whatever the source of the words (decisions 36, 51 and 52).
    """

    TEXT_LAYER = "text_layer"
    OCR = "ocr"
    REVIEWED = "reviewed"


class CellKind(StrEnum):
    """Which member of the cell union an operand was read from."""

    AMOUNT = "amount"
    DASH = "dash"
    NA = "na"
    BLANK = "blank"
    UNREADABLE = "unreadable"
    TEXT = "text"


@dataclass(frozen=True, slots=True, order=True)
class FailureKey:
    """The identity of one instance of a check, which an acknowledgment names.

    Every part comes from something printed or declared, so a re-extraction that moves rows
    leaves the key alone (design section 8.4).

    Attributes
    ----------
    doc_sha256 : Sha256
        The sha256 of the publisher file.
    check_id : str
        The check's stable id.
    table : TableId
        The table of the total, with its instance parts.
    row : RowKey or None
        The key of the total's row.
    column : str or None
        The name of the total's column.
    """

    doc_sha256: Sha256
    check_id: str
    table: TableId
    row: RowKey | None
    column: str | None


@dataclass(frozen=True, slots=True)
class Operand:
    """One cell as a check read it: where it is, and the value it gives the check.

    Attributes
    ----------
    table : TableId
        The cell's table.
    row : RowKey
        The cell's row.
    column : str
        The cell's column.
    page : int
        The 1-based page of the cell's row in the publisher file.
    value : Decimal or None
        The printed value of an `Amount`, 0 for a dash that a rule reads as zero, and None for
        every other cell.
    cell : CellKind
        Which member of the cell union the cell is.
    evidence : Evidence or None
        REVIEWED for a reviewed or corrected `Amount`, else its source, and None for a cell that
        is not an `Amount`.
    """

    table: TableId
    row: RowKey
    column: str
    page: int
    value: Decimal | None
    cell: CellKind
    evidence: Evidence | None


@dataclass(frozen=True, slots=True)
class Result:
    """The outcome of one instance of a check, with every operand it read.

    Attributes
    ----------
    key : FailureKey
        The instance.
    outcome : Outcome
        What the instance found.
    residual : Decimal or None
        The total less the signed sum of the parts, exact, or the total less the scaled
        quotient of a `Ratio`. None unless the outcome is PASS or FAIL.
    bound : Decimal
        The allowance the residual must stay under.
    total : Operand
        The cell that prints the total, or the result of a `RowDifference` or `Ratio`.
    parts : tuple[Operand, ...]
        The cells that give the total, in the order the check reads them. A dropped operand is
        not among them.
    severity : Severity
        Whether a failure blocks the gate.
    """

    key: FailureKey
    outcome: Outcome
    residual: Decimal | None
    bound: Decimal
    total: Operand
    parts: tuple[Operand, ...]
    severity: Severity


@dataclass(frozen=True, slots=True)
class CheckReport:
    """Every result of the checks on some tables, and what the checks leave unchecked.

    Attributes
    ----------
    results : tuple[Result, ...]
        Every instance's result, sorted by key.
    findings : tuple[Finding, ...]
        The findings of `check_coverage`, sorted.
    """

    results: tuple[Result, ...]
    findings: tuple[Finding, ...]

    def failures(self) -> tuple[Result, ...]:
        """Return the results that an acknowledgment must cover: FAIL and MISSING_TOTAL."""
        return tuple(r for r in self.results if r.outcome in (Outcome.FAIL, Outcome.MISSING_TOTAL))


@dataclass(frozen=True, slots=True)
class _Sum:
    """Parts whose signed sum is the total."""


@dataclass(frozen=True, slots=True)
class _Quotient:
    """A numerator and a denominator whose quotient, times `scale`, is the total."""

    scale: Decimal


_Part = tuple[Operand, int]
_QUOTIENT_DIGITS = 28


@dataclass(frozen=True, slots=True)
class _Rule:
    """What the instances of one check share.

    Attributes
    ----------
    combine : _Sum or _Quotient
        How the parts give the value the total should print.
    tolerance : Tolerance
        The allowance. A `Ratio`'s is half the increment its result cell prints, so each of
        its instances has its own.
    severity : Severity
        Whether a failure blocks the gate.
    missing_total : Outcome
        The outcome when the total has no value over parts that give a value other than zero
        and its cell is not `Unreadable`: MISSING_OPERAND for a row relation, but MISSING_TOTAL
        for one whose total is a blank of a sparse column, and MISSING_TOTAL for the others.
    """

    combine: _Sum | _Quotient
    tolerance: Tolerance
    severity: Severity
    missing_total: Outcome


@dataclass(frozen=True, slots=True)
class _Instance:
    """One instance of a check with its operands read, before its outcome is decided.

    Attributes
    ----------
    key, total
        As `Result` holds them.
    parts : tuple[_Part, ...]
        Each part with the sign it enters the sum with, 1 or -1.
    rule : _Rule
        What the check's instances share.
    """

    key: FailureKey
    total: Operand
    parts: tuple[_Part, ...]
    rule: _Rule


def run_checks(tables: Sequence[Table], checks: Sequence[CheckSet]) -> CheckReport:
    """Evaluate every declared check on the tables in its scope, and report what none covers.

    A `CellsEqual` runs on the tables its cells name, and every other relation on each table
    named as its set is, of an era that the set names where it names any. A check that names no
    tolerance takes its set's default.

    Returns
    -------
    CheckReport
        Every result, sorted by key, and the findings of `check_coverage`.

    Raises
    ------
    ValueError
        When two sets name one table and share an era of it, or one of them runs on every era,
        which would run its checks twice (65-3), or two checks would key their results alike: a
        `CellsEqual` whose id is a check of the set named as the table of its first left cell
        (64-7), or two `CellsEqual` checks of one id and one first left cell (67-7). So every
        instance has a key of its own (design section 8.4).
    """
    # coverage.py imports this module's types, so this import runs here and not at load.
    from checkedtables.checks.coverage import check_coverage

    _refuse_shared_keys(checks)
    results = sorted(
        (
            result
            for check_set in checks
            for check in check_set.checks
            for result in evaluate(
                _with_tolerance(check, check_set.default_tolerance),
                _scope(check_set, check, tables),
            )
        ),
        key=lambda result: result.key,
    )
    return CheckReport(tuple(results), check_coverage(tables, checks, results))


def _refuse_shared_keys(checks: Sequence[CheckSet]) -> None:
    """Refuse two sets of one layout, and checks of two sets whose results would share a key."""
    twice = sorted(
        {
            one.table
            for one, other in combinations(checks, 2)
            if one.table == other.table
            and (not one.eras or not other.eras or {*one.eras} & {*other.eras})
        }
    )
    if twice:
        raise ValueError(f"two check sets name the table {', '.join(twice)}")
    relations = {
        (check_set.table, check.id)
        for check_set in checks
        for check in check_set.checks
        if not isinstance(check, CellsEqual)
    }
    firsts = [
        (check.id, check.left[0])
        for check_set in checks
        for check in check_set.checks
        if isinstance(check, CellsEqual)
    ]
    for id, first in firsts:
        if (first.table.name, id) in relations:
            raise ValueError(f"{id} is a check of {first.table.name} and a CellsEqual's id")
        if firsts.count((id, first)) > 1:
            raise ValueError(f"two CellsEqual checks {id} key their results on one cell")


def evaluate(check: Check, tables: Sequence[Table]) -> tuple[Result, ...]:
    """Expand one check into its instances on `tables`, and decide each instance's outcome.

    `tables` are the tables in the check's scope. A row relation runs once for each selected
    row, a `ColumnSum` once for each named column, a `ChildrenSum` once for each selected parent
    with a child and each column, and a `CellsEqual` once in each file whose tables hold every
    cell it names. A total row is never one of its own parts, whatever a selector says, and a
    blank cell of a column that its table declares sparse is no part of a `RowSum` or a
    `ColumnSum`. A blank cell of any column is no part of a `CellsEqual`. An instance whose total
    and parts all have no value gives no result (SUPOP-Q23). A column the table lacks, a total row
    it lacks and a `FirstPresent` with no printed column give no instance. A tolerance of None
    reads as `EXACT`.

    Sums, residuals and bounds are exact, and a `Ratio`'s quotient is rounded half even to 28
    significant digits. The engine computes in decimal contexts it owns, so the caller's context
    changes no result and gains no flag.
    """
    with localcontext(_context(MAX_PREC)):
        judged = (_judge(instance) for instance in _instances(check, tables))
        return tuple(result for result in judged if result is not None)


def _scope(check_set: CheckSet, check: Check, tables: Sequence[Table]) -> tuple[Table, ...]:
    """Return the tables a declared check runs on, which `check_coverage` holds it to."""
    match check:
        case CellsEqual():
            cells = (*check.left, *check.right)
            return tuple(table for table in tables if any(_names(table, cell) for cell in cells))
        case RowSum() | RowDifference() | ColumnSum() | ChildrenSum() | Ratio():
            return tuple(table for table in tables if _covers(check_set, table))
        case _:
            assert_never(check)


def _covers(check_set: CheckSet, table: Table) -> bool:
    """Whether a set is of a table's name and, where it names eras, of its era."""
    return table.id.name == check_set.table and (not check_set.eras or table.era in check_set.eras)


def _instances(check: Check, tables: Sequence[Table]) -> Iterable[_Instance]:
    """Expand a check into its instances, as design section 8.2 item 1 gives each relation."""
    match check:
        case RowSum():
            for key, total, parts in _rows(check.id, check.rows, check.total, check.parts, tables):
                summed = tuple((part, 1) for part in parts if not _sparse_blank(part, tables))
                yield _Instance(key, total, summed, _row_rule(check, total, tables))
        case RowDifference():
            columns = (check.minuend, check.subtrahend)
            for key, total, (minuend, subtrahend) in _rows(
                check.id, check.rows, check.result, columns, tables
            ):
                parts = ((minuend, 1), (subtrahend, -1))
                yield _Instance(key, total, parts, _row_rule(check, total, tables))
        case Ratio():
            columns = (check.numerator, check.denominator)
            for key, total, (numerator, denominator) in _rows(
                check.id, check.rows, check.result, columns, tables
            ):
                tolerance = Absolute(_half_increment(total.value))
                rule = _Rule(
                    _Quotient(check.scale), tolerance, check.severity, Outcome.MISSING_OPERAND
                )
                yield _Instance(key, total, ((numerator, 1), (denominator, 1)), rule)
        case ColumnSum():
            yield from _column_sums(check, tables)
        case ChildrenSum():
            yield from _children_sums(check, tables)
        case CellsEqual():
            yield from _cells_equal(check, tables)
        case _:
            assert_never(check)


def _rows(
    check_id: str,
    rows: RowSel,
    total: ColumnRef,
    parts: Sequence[ColumnRef],
    tables: Sequence[Table],
) -> Iterable[tuple[FailureKey, Operand, tuple[Operand, ...]]]:
    """Read the total and the parts of a row relation in each selected row of each table."""
    for table in tables:
        resolved = (_resolve(ref, table) for ref in (total, *parts))
        columns = tuple(name for name in resolved if name is not None)
        if len(columns) != 1 + len(parts):
            continue
        for row in _select(rows, table):
            key = FailureKey(table.doc_sha256, check_id, table.id, row.key, columns[0])
            operands = tuple(_operand(table, row, column) for column in columns[1:])
            yield key, _operand(table, row, columns[0]), operands


def _column_sums(check: ColumnSum, tables: Sequence[Table]) -> Iterable[_Instance]:
    """Read a column sum in each named column of each table that holds its total row."""
    for table in tables:
        total = table.row(check.total)
        if total is None:
            continue
        for column in (name for name in check.columns if _has_column(table, name)):
            parts = tuple(
                part for term in check.terms for part in _term_parts(term, table, column, check)
            )
            key = FailureKey(table.doc_sha256, check.id, table.id, total.key, column)
            yield _Instance(key, _operand(table, total, column), parts, _column_rule(check))


def _term_parts(term: Term, table: Table, column: str, check: ColumnSum) -> tuple[_Part, ...]:
    """Read the rows one term selects, less the total row, each with the term's sign.

    A `PlusIfPrinted` row with no value is dropped, never a missing operand (QCASH-Q43), unless
    its cell is `Unreadable`: the page prints a value there that no reader could read, so the sum
    waits for it as it does under `Plus`. Under `PlusLines` a row's children that such a rule keeps
    stand for it, and where it keeps none the row stands for itself, by the same rule. An N/A cell
    of a row that `na_excluded` names and a blank cell of a sparse column are dropped too.
    """

    def read(rows: Iterable[Row]) -> tuple[Operand, ...]:
        return tuple(_operand(table, row, column) for row in rows if row.key != check.total)

    rows = _select(term.rows, table)
    sign = 1
    match term:
        case Plus():
            operands = read(rows)
        case Minus():
            operands, sign = read(rows), -1
        case PlusIfPrinted():
            operands = _printed(read(rows))
        case PlusLines():
            operands = tuple(
                operand
                for row in rows
                for operand in _printed(read(_parts_of(row, table))) or _printed(read((row,)))
            )
        case _:
            assert_never(term)
    return tuple(
        (operand, sign)
        for operand in operands
        if not _excluded(operand, check.na_excluded) and not _sparse_blank(operand, (table,))
    )


def _printed(operands: Iterable[Operand]) -> tuple[Operand, ...]:
    """Keep the operands that print a value, one that no reader could read among them."""
    return tuple(
        operand
        for operand in operands
        if operand.value is not None or operand.cell is CellKind.UNREADABLE
    )


def _parts_of(parent: Row, table: Table) -> tuple[Row, ...]:
    """Return the children that add into a row: not itself, and no memo or heading."""
    return tuple(
        row
        for row in table.children(parent.key)
        if row.key != parent.key and row.additivity is not Additivity.NONE
    )


def _children_sums(check: ChildrenSum, tables: Sequence[Table]) -> Iterable[_Instance]:
    """Read a children sum for each selected parent with a child, in each named column.

    The parts are the children whose additivity is ADDITIVE or COMPONENT, so a memo or heading
    child adds nothing. A blank child of a sparse column is left out, as a `ColumnSum` leaves it
    out, since the cash grids print an accrual on some lines alone (fact 12 of the step 8 plan). In
    a column of `total_alone` the children stay when all are blank, so the sum misses its operands.
    """
    for table in tables:
        for parent in _select(check.parents, table):
            if all(row.key == parent.key for row in table.children(parent.key)):
                continue
            summed = _parts_of(parent, table)
            for column in (name for name in check.columns if _has_column(table, name)):
                key = FailureKey(table.doc_sha256, check.id, table.id, parent.key, column)
                operands = tuple(_operand(table, row, column) for row in summed)
                kept = tuple(
                    p
                    for p in operands
                    if not _excluded(p, check.na_excluded) and not _sparse_blank(p, (table,))
                )
                if not kept and column in check.total_alone:
                    kept = operands
                parts = tuple((p, 1) for p in kept)
                yield _Instance(key, _operand(table, parent, column), parts, _column_rule(check))


def _cells_equal(check: CellsEqual, tables: Sequence[Table]) -> Iterable[_Instance]:
    """Read a `CellsEqual` once in each file whose tables hold every cell it names.

    A `CellsEqual` of `FileCellSel` cells is read once instead, from the files they name, and
    its result is keyed on the file of its first left cell. The first left cell is the total.
    The other left cells come off the right cells, so the residual is the left sum less the
    right sum. A blank cell is no part, in a dense column too: a note names each one that is not
    a fault, and one with no note stops its edition as a finding of its own. The empty place of an
    optional column that the page does not print stays a part, with no value to give.
    """
    match check.left[0]:
        case FileCellSel(doc_sha256=doc):
            files: Iterable[tuple[Sha256, Sequence[Table]]] = ((doc, tables),)
        case CellSel():
            files = (
                (doc, tuple(table for table in tables if table.doc_sha256 == doc))
                for doc in sorted({table.doc_sha256 for table in tables})
            )
        case _:
            assert_never(check.left[0])
    named = (*check.left, *check.right)
    for doc, in_file in files:
        read = (_cell(in_file, sel) for sel in named)
        cells = tuple(operand for operand in read if operand is not None)
        if not check.left or len(cells) != len(named):
            continue
        total, *rest = cells
        lefts = len(check.left) - 1
        parts = tuple(
            (part, -1 if at < lefts else 1)
            for at, (part, sel) in enumerate(zip(rest, named[1:], strict=True))
            if part.cell is not CellKind.BLANK or not _prints_column(in_file, sel)
        )
        key = FailureKey(doc, check.id, total.table, total.row, total.column)
        yield _Instance(key, total, parts, _column_rule(check))


def _row_rule(check: RowSum | RowDifference, total: Operand, tables: Sequence[Table]) -> _Rule:
    """Return the rule of a row sum or difference in the row of one total.

    Its missing total is MISSING_OPERAND, since a blank total of a dense column already stops
    its edition as a blank with no note. A blank total of a sparse column needs no note, so
    there it is MISSING_TOTAL, as a column sum's is (follow-up 2 of pull request 105).
    """
    missing = Outcome.MISSING_TOTAL if _sparse_blank(total, tables) else Outcome.MISSING_OPERAND
    return _Rule(_Sum(), _tolerance(check.tolerance), check.severity, missing)


def _column_rule(check: ColumnSum | ChildrenSum | CellsEqual) -> _Rule:
    """Return the rule of a check whose total has no value over valued parts: MISSING_TOTAL."""
    return _Rule(_Sum(), _tolerance(check.tolerance), check.severity, Outcome.MISSING_TOTAL)


def _judge(instance: _Instance) -> Result | None:
    """Decide an instance's outcome in the order of design section 8.2 item 5.

    Returns None when the total and every part have no value, since that is no instance.
    """
    parts = tuple(operand for operand, _ in instance.parts)
    total = instance.total.value
    rule = instance.rule
    bound = bound_of(rule.tolerance, len(parts))
    if total is None and all(part.value is None for part in parts):
        return None
    expected = _expected(instance)
    residual = None
    unreadable = instance.total.cell is CellKind.UNREADABLE
    if expected is None or (total is None and (expected == 0 or unreadable)):
        outcome = Outcome.MISSING_OPERAND
    elif total is None:
        outcome = rule.missing_total
    else:
        residual = total - expected
        outcome = Outcome.PASS if _holds(rule.tolerance, residual, bound) else Outcome.FAIL
    return Result(instance.key, outcome, residual, bound, instance.total, parts, rule.severity)


def _expected(instance: _Instance) -> Decimal | None:
    """Return the value the total should print, or None when a part has none to give.

    A `Ratio` over a zero denominator gives none either.
    """
    values = tuple(operand.value for operand, _ in instance.parts)
    known = tuple(value for value in values if value is not None)
    if len(known) != len(values):
        return None
    match instance.rule.combine:
        case _Sum():
            signs = (sign for _, sign in instance.parts)
            return sum((sign * value for sign, value in zip(signs, known, strict=True)), Decimal(0))
        case _Quotient(scale=scale):
            numerator, denominator = known
            if denominator == 0:
                return None
            return _context(_QUOTIENT_DIGITS).divide(scale * numerator, denominator)
        case _:
            assert_never(instance.rule.combine)


def _holds(tolerance: Tolerance, residual: Decimal, bound: Decimal) -> bool:
    """Return whether a residual passes: zero for `Exact`, else strictly under the bound."""
    match tolerance:
        case Exact():
            return residual == 0
        case PerOperand() | Absolute():
            return abs(residual) < bound
        case _:
            assert_never(tolerance)


def _tolerance(tolerance: Tolerance | None) -> Tolerance:
    return EXACT if tolerance is None else tolerance


def _context(digits: int) -> Context:
    """Return a decimal context the engine owns, which rounds half even to `digits` digits.

    It sets every field, so none comes from the caller's context or from `DefaultContext`.
    """
    return Context(
        prec=digits,
        rounding=ROUND_HALF_EVEN,
        Emin=MIN_EMIN,
        Emax=MAX_EMAX,
        capitals=1,
        clamp=0,
        flags=[],
        traps=[InvalidOperation, DivisionByZero, Overflow],
    )


def _half_increment(value: Decimal | None) -> Decimal:
    """Return half the step a printed value rounds to, the bound of a `Ratio` (section 8.2)."""
    exponent = None if value is None else value.as_tuple().exponent
    return Decimal(1).scaleb(exponent) / 2 if isinstance(exponent, int) else Decimal(0)


def _select(rows: RowSel, table: Table) -> tuple[Row, ...]:
    """Return the rows of a table that a selector names, in print order."""
    match rows:
        case AllRows():
            return table.rows
        case Keys(keys=keys):
            return tuple(row for row in table.rows if row.key in keys)
        case Kinds(kinds=kinds):
            return tuple(row for row in table.rows if row.kind in kinds)
        case AdditiveRows():
            return tuple(row for row in table.rows if row.additivity is Additivity.ADDITIVE)
        case Has(column=column):
            if not _has_column(table, column):
                return ()
            index = _index(table, column)
            return tuple(row for row in table.rows if not isinstance(row.cells[index], Blank))
        case Except(base=base, keys=keys):
            return tuple(row for row in _select(base, table) if row.key not in keys)
        case _:
            assert_never(rows)


def _resolve(ref: ColumnRef, table: Table) -> str | None:
    """Return the column a reference names in a table, or None when the table has none.

    A `FirstPresent` names the first of its columns that the table printed.
    """
    match ref:
        case str():
            return ref if _has_column(table, ref) else None
        case FirstPresent(columns=columns):
            printed = {column.name for column in table.columns if column.printed}
            return next((name for name in columns if name in printed), None)
        case _:
            assert_never(ref)


def _has_column(table: Table, name: str) -> bool:
    return any(column.name == name for column in table.columns)


def _index(table: Table, column: str) -> int:
    """Return the position of a column that the table holds."""
    return [each.name for each in table.columns].index(column)


def _cell(tables: Sequence[Table], sel: CellRef) -> Operand | None:
    """Read the cell a `CellSel` or a `FileCellSel` names, or None when no table holds it."""
    table = next((each for each in tables if _names(each, sel)), None)
    row = None if table is None else table.row(sel.row)
    if table is None or row is None or not _has_column(table, sel.column):
        return None
    return _operand(table, row, sel.column)


def _prints_column(tables: Sequence[Table], sel: CellRef) -> bool:
    """Return whether the table that holds a cell prints the cell's column."""
    table = next(each for each in tables if _names(each, sel))
    return table.columns[_index(table, sel.column)].printed


def _names(table: Table, cell: CellRef) -> bool:
    """Return whether a cell names a table: its instance, and its file when the cell names one."""
    match cell:
        case CellSel():
            return table.id == cell.table
        case FileCellSel():
            return (table.doc_sha256, table.id) == (cell.doc_sha256, cell.table)
        case _:
            assert_never(cell)


def _operand(table: Table, row: Row, column: str) -> Operand:
    """Read one cell as an operand (design section 8.2 item 3).

    An `Amount` gives its printed value, a dash that a rule reads as zero gives 0, and every
    other cell gives no value.
    """
    cell = row.cells[_index(table, column)]
    where = (table.id, row.key, column, row.page)
    match cell:
        case Amount():
            return Operand(*where, cell.printed, CellKind.AMOUNT, _evidence(cell))
        case Dash():
            zero = Decimal(0) if cell.meaning is DashMeaning.ZERO else None
            return Operand(*where, zero, CellKind.DASH, None)
        case NotApplicable():
            return Operand(*where, None, CellKind.NA, None)
        case Blank():
            return Operand(*where, None, CellKind.BLANK, None)
        case Unreadable():
            return Operand(*where, None, CellKind.UNREADABLE, None)
        case Text():
            return Operand(*where, None, CellKind.TEXT, None)
        case _:
            assert_never(cell)


def _evidence(amount: Amount) -> Evidence:
    """Return REVIEWED for an `Amount` that a record of any kind gave, else its words' source."""
    if amount.reading is not Reading.DIRECT:
        return Evidence.REVIEWED
    match amount.source:
        case SourceKind.TEXT_LAYER:
            return Evidence.TEXT_LAYER
        case SourceKind.OCR:
            return Evidence.OCR
        case _:
            assert_never(amount.source)


def _sparse_blank(operand: Operand, tables: Sequence[Table]) -> bool:
    """Return whether an operand is a blank cell of a column its table declares sparse (fact 12).

    Such a cell holds nothing, so a `RowSum`, a `ColumnSum` or a `ChildrenSum` leaves it out as
    `PlusIfPrinted` leaves out a row that prints nothing.
    """
    if operand.cell is not CellKind.BLANK:
        return False
    table = next(table for table in tables if table.id == operand.table)
    column = next(column for column in table.columns if column.name == operand.column)
    return column.density is Density.SPARSE


def _excluded(operand: Operand, na_excluded: Sequence[RowKey]) -> bool:
    """Return whether an N/A part is dropped, which only `na_excluded` allows (VAL-Q25)."""
    return operand.cell is CellKind.NA and operand.row in na_excluded
