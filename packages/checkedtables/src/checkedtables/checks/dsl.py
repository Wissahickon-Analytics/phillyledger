"""The checks a table declares: tolerances, row selectors, terms, six relations and `CheckSet`.

Each union here is closed, and each relation is its own class, so a field that does not apply
to a relation does not exist on it. A table module declares its checks with
``declare(table, tolerance).add(...)`` (design section 8.1). The module holds declarations
only and never reads a cell.
"""

from dataclasses import dataclass, replace
from decimal import Decimal
from typing import assert_never

from checkedtables.refs import Sha256
from checkedtables.table import RowKey, RowKind, Severity, TableId


@dataclass(frozen=True, slots=True)
class Exact:
    """A tolerance of none, so the residual must be zero, as for counts (QPOS-Q03, VAL-Q49)."""


@dataclass(frozen=True, slots=True)
class PerOperand:
    """A rounding allowance of half the printed increment for the total and each part.

    The bound is ``increment * (1 + n) / 2`` with n parts, the bound of the old repo's
    ``tables/checks.py:80-100``. A residual must stay under it and never reach it (VAL-Q49).

    Attributes
    ----------
    increment : Decimal
        The step the publisher rounds to, in the column's printed unit, such as 0.1 for one
        decimal of millions or 1 for whole dollars.
    """

    increment: Decimal


@dataclass(frozen=True, slots=True)
class Absolute:
    """A fixed allowance, whatever the count of parts.

    Attributes
    ----------
    bound : Decimal
        The allowance, in the column's printed unit. A residual must stay under it.
    """

    bound: Decimal


Tolerance = Exact | PerOperand | Absolute
EXACT = Exact()


def bound_of(tolerance: Tolerance, n_parts: int) -> Decimal:
    """Return the allowance that a residual must stay under, for a total of `n_parts` parts.

    `Exact` gives 0, which means the residual must be exactly zero.
    """
    match tolerance:
        case Exact():
            return Decimal(0)
        case PerOperand(increment=increment):
            return increment * (1 + n_parts) / 2
        case Absolute(bound=bound):
            return bound
        case _:
            assert_never(tolerance)


@dataclass(frozen=True, slots=True)
class AllRows:
    """Every row of the table."""


@dataclass(frozen=True, slots=True)
class Keys:
    """The rows of these keys.

    Attributes
    ----------
    keys : tuple[RowKey, ...]
        The keys, as the row schema or grammar gives them.
    """

    keys: tuple[RowKey, ...]


@dataclass(frozen=True, slots=True)
class Kinds:
    """The rows of these kinds, such as every subtotal.

    Attributes
    ----------
    kinds : tuple[RowKind, ...]
        The kinds.
    """

    kinds: tuple[RowKind, ...]


@dataclass(frozen=True, slots=True)
class AdditiveRows:
    """The rows whose additivity is ADDITIVE, so a component, memo or heading row is left out."""


@dataclass(frozen=True, slots=True)
class Has:
    """The rows that print a cell in one column.

    Attributes
    ----------
    column : str
        The column's name.
    """

    column: str


@dataclass(frozen=True, slots=True)
class Except:
    """The rows of another selector, less some keys.

    Attributes
    ----------
    base : RowSel
        The rows to start from.
    keys : tuple[RowKey, ...]
        The keys to leave out, such as the reporting-year row of a summary (SUPCAP-Q29).
    """

    base: "RowSel"
    keys: tuple[RowKey, ...]


RowSel = AllRows | Keys | Kinds | AdditiveRows | Has | Except


@dataclass(frozen=True, slots=True)
class FirstPresent:
    """The first of some columns that the table prints, such as a revised budget (MSCH-Q32).

    Attributes
    ----------
    columns : tuple[str, ...]
        The column names, in order of preference. A table that prints none of them has no instance
        of the check, so every edition should print one.
    """

    columns: tuple[str, ...]


ColumnRef = str | FirstPresent


@dataclass(frozen=True, slots=True)
class CellSel:
    """One cell of one table instance, which a `CellsEqual` compares across tables.

    Attributes
    ----------
    table : TableId
        The table, with its instance parts.
    row : RowKey
        The cell's row.
    column : str
        The cell's column.
    """

    table: TableId
    row: RowKey
    column: str


@dataclass(frozen=True, slots=True)
class FileCellSel:
    """One cell of one table instance in one publisher file, so two editions of a table compare.

    A `CellsEqual` of `CellSel` cells runs once in each file, while one of these runs once, on
    the files its cells name (design section 6.4).

    Attributes
    ----------
    doc_sha256 : Sha256
        The sha256 of the publisher file that prints the cell.
    table : TableId
        The table, with its instance parts.
    row : RowKey
        The cell's row.
    column : str
        The cell's column.
    """

    doc_sha256: Sha256
    table: TableId
    row: RowKey
    column: str


CellRef = CellSel | FileCellSel


@dataclass(frozen=True, slots=True)
class Plus:
    """Rows that add into a column sum.

    Attributes
    ----------
    rows : RowSel
        The rows.
    """

    rows: RowSel


@dataclass(frozen=True, slots=True)
class Minus:
    """Rows that a column sum takes away.

    Attributes
    ----------
    rows : RowSel
        The rows.
    """

    rows: RowSel


@dataclass(frozen=True, slots=True)
class PlusIfPrinted:
    """Rows that add into a column sum where they print a value, and are dropped where not.

    A blank TRANS cell under the cash closing balance means no transfer was printed, so it is
    left out and never read as zero or as a missing operand (QCASH-Q43). A cell that prints a
    value no reader could read, an `Unreadable` one, is a missing operand, as under `Plus`.

    Attributes
    ----------
    rows : RowSel
        The rows.
    """

    rows: RowSel


@dataclass(frozen=True, slots=True)
class PlusLines:
    """Rows that add into a column sum by their lines, the children that print a value there.

    For a total that adds the lines of its blocks and not their printed subtotals. A block whose
    lines print none in a column, as where a budget prints at the subtotal alone (MCITY-Q32), adds
    itself there. A row with no child adds as under `PlusIfPrinted`, and an `Unreadable` child is a
    missing operand.

    Attributes
    ----------
    rows : RowSel
        The rows whose children add, such as the subtotal of each block. Their own children alone
        are read, never the children of those.
    """

    rows: RowSel


Term = Plus | Minus | PlusIfPrinted | PlusLines


@dataclass(frozen=True, slots=True)
class RowSum:
    """In each selected row, the total column equals the sum of the part columns.

    Attributes
    ----------
    id : str
        The check's stable id, which acknowledgments and the report name.
    total : ColumnRef
        The column that holds the total.
    parts : tuple[ColumnRef, ...]
        The columns that add to it.
    rows : RowSel
        The rows it holds in.
    tolerance : Tolerance or None
        The allowance, or None for the default of its `CheckSet`.
    severity : Severity
        Whether a failure blocks the gate.
    """

    id: str
    total: ColumnRef
    parts: tuple[ColumnRef, ...]
    rows: RowSel = AllRows()
    tolerance: Tolerance | None = None
    severity: Severity = Severity.BLOCK


@dataclass(frozen=True, slots=True)
class RowDifference:
    """In each selected row, the result column equals the minuend less the subtrahend.

    A variance that prints the adopted budget less the actual count is one (QPOS-Q22).

    Attributes
    ----------
    id : str
        The check's stable id, which acknowledgments and the report name.
    minuend : ColumnRef
        The column taken from.
    subtrahend : ColumnRef
        The column taken away.
    result : ColumnRef
        The column that prints the difference.
    rows : RowSel
        The rows it holds in.
    tolerance : Tolerance or None
        The allowance, or None for the default of its `CheckSet`.
    severity : Severity
        Whether a failure blocks the gate.
    """

    id: str
    minuend: ColumnRef
    subtrahend: ColumnRef
    result: ColumnRef
    rows: RowSel = AllRows()
    tolerance: Tolerance | None = None
    severity: Severity = Severity.BLOCK


@dataclass(frozen=True, slots=True)
class ColumnSum:
    """In each named column, the total row equals the signed sum of the rows its terms select.

    Attributes
    ----------
    id : str
        The check's stable id, which acknowledgments and the report name.
    total : RowKey
        The row that holds the total.
    terms : tuple[Term, ...]
        The rows that add in or come off.
    columns : tuple[str, ...]
        The columns it holds in.
    na_excluded : tuple[RowKey, ...]
        The rows whose N/A cell is dropped. Any other N/A part is a missing operand, never zero
        (VAL-Q25).
    tolerance : Tolerance or None
        The allowance, or None for the default of its `CheckSet`.
    severity : Severity
        Whether a failure blocks the gate.
    """

    id: str
    total: RowKey
    terms: tuple[Term, ...]
    columns: tuple[str, ...]
    na_excluded: tuple[RowKey, ...] = ()
    tolerance: Tolerance | None = None
    severity: Severity = Severity.BLOCK


@dataclass(frozen=True, slots=True)
class ChildrenSum:
    """In each named column, each selected parent equals the sum of its children.

    The children are the rows whose parent is that row and whose additivity is ADDITIVE or
    COMPONENT, so the parts are the table's own hierarchy and never a list of keys.

    Attributes
    ----------
    id : str
        The check's stable id, which acknowledgments and the report name.
    parents : RowSel
        The parent rows.
    columns : tuple[str, ...]
        The columns it holds in.
    na_excluded : tuple[RowKey, ...]
        The rows whose N/A cell is dropped. Any other N/A part is a missing operand, never zero
        (VAL-Q25).
    tolerance : Tolerance or None
        The allowance, or None for the default of its `CheckSet`.
    severity : Severity
        Whether a failure blocks the gate.
    total_alone : tuple[str, ...]
        The sparse columns where a page prints some totals and none of their parts, as a budget at a
        tax's total alone (MCITY-Q32). There a total over children that are all blank misses its
        operands. In any other column it fails.
    """

    id: str
    parents: RowSel
    columns: tuple[str, ...]
    na_excluded: tuple[RowKey, ...] = ()
    tolerance: Tolerance | None = None
    severity: Severity = Severity.BLOCK
    total_alone: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Ratio:
    """In each selected row, the result column equals the numerator over the denominator, scaled.

    It has no tolerance, since its bound is half the increment that the result cell prints.

    Attributes
    ----------
    id : str
        The check's stable id, which acknowledgments and the report name.
    numerator : ColumnRef
        The column divided.
    denominator : ColumnRef
        The column divided by.
    result : ColumnRef
        The column that prints the ratio.
    scale : Decimal
        What the quotient is multiplied by, 100 for a percent.
    rows : RowSel
        The rows it holds in.
    severity : Severity
        Whether a failure blocks the gate.
    zero_bases : tuple[ColumnRef, ...]
        The columns that `check_coverage` reads beside the denominator when every result of a table
        misses an operand, such as the original budget beside the final one. It warns and does not
        block where every row but an empty heading prints a dash for the result, and either the
        denominator and these columns are zero in all of them, or the numerator is zero in all of
        them and the denominator and these columns have a value. With none, the default, such a
        table always blocks.
    """

    id: str
    numerator: ColumnRef
    denominator: ColumnRef
    result: ColumnRef
    scale: Decimal = Decimal(100)
    rows: RowSel = AllRows()
    severity: Severity = Severity.BLOCK
    zero_bases: tuple[ColumnRef, ...] = ()


@dataclass(frozen=True, slots=True)
class CellsEqual:
    """The sum of some cells equals the sum of others, which may be in other tables.

    A cross-table relation adds one for each pair of cell sets, all with one id, each with its
    own first left cell, since a result is keyed on that cell (67-7). Its cells are all
    `CellSel`, which it reads in each file, or all `FileCellSel`, which it reads in the files
    they name, as a cross-edition relation does.

    Attributes
    ----------
    id : str
        The relation's stable id, which acknowledgments and the report name.
    left : tuple[CellRef, ...]
        The cells whose sum is the total, the first of them the total's cell.
    right : tuple[CellRef, ...]
        The cells whose sum is the parts.
    tolerance : Tolerance or None
        The allowance, or None for the default of its `CheckSet`.
    severity : Severity
        Whether a failure blocks the gate.

    Raises
    ------
    ValueError
        When a side names no cell or a cell is named twice, on one side or on both, since the
        total would then be one of its own parts (65-5), and when some cells name a file and
        others do not, since it would run in each file and on named files at once.
    """

    id: str
    left: tuple[CellRef, ...]
    right: tuple[CellRef, ...]
    tolerance: Tolerance | None = None
    severity: Severity = Severity.BLOCK

    def __post_init__(self) -> None:
        """Refuse an empty side, a cell named twice and cells of files beside cells of none."""
        if not self.left or not self.right:
            raise ValueError(f"{self.id}: each side of a CellsEqual names a cell")
        cells = (*self.left, *self.right)
        if len(set(cells)) != len(cells):
            raise ValueError(f"{self.id}: a CellsEqual names a cell twice")
        if len({type(cell) for cell in cells}) > 1:
            raise ValueError(f"{self.id}: a CellsEqual names a file for every cell or for none")


Check = RowSum | RowDifference | ColumnSum | ChildrenSum | Ratio | CellsEqual


@dataclass(frozen=True, slots=True)
class CheckSet:
    """The checks of one table, or of one cross-table relation, with their default tolerance.

    Attributes
    ----------
    table : str
        The table's name, or the name of the cross-table relation.
    checks : tuple[Check, ...]
        The checks, in the order they were added.
    default_tolerance : Tolerance
        The tolerance that `add` gives a check that names none.
    eras : tuple[str, ...]
        The layouts of the table that the row and total checks run on. Empty, the default, is
        every layout. A file can print one table in two, one with a column that the other lacks.

    Raises
    ------
    ValueError
        When two checks share an id, unless both are `CellsEqual` with two first left cells
        (64-7, 67-7).
    """

    table: str
    checks: tuple[Check, ...]
    default_tolerance: Tolerance
    eras: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Refuse two checks of one id, but for `CellsEqual` checks of two first left cells."""
        relations = [c.id for c in self.checks if not isinstance(c, CellsEqual)]
        firsts = [(c.id, c.left[0]) for c in self.checks if isinstance(c, CellsEqual)]
        if (
            len(relations) != len(set(relations))
            or len(firsts) != len(set(firsts))
            or not {id for id, _ in firsts}.isdisjoint(relations)
        ):
            raise ValueError(f"{self.table}: duplicate check id")

    def add(self, check: Check) -> "CheckSet":
        """Return a new set with `check` last, its tolerance filled from the default when None.

        A `Ratio` has no tolerance and is added as it is.

        Raises
        ------
        ValueError
            When the id is taken, as the constructor refuses it.
        """
        return replace(self, checks=(*self.checks, _with_tolerance(check, self.default_tolerance)))


def _with_tolerance(check: Check, default: Tolerance) -> Check:
    match check:
        case Ratio():
            return check
        case RowSum() | RowDifference() | ColumnSum() | ChildrenSum() | CellsEqual():
            return check if check.tolerance is not None else replace(check, tolerance=default)
        case _:
            assert_never(check)


def declare(table: str, tolerance: Tolerance, eras: tuple[str, ...] = ()) -> CheckSet:
    """Return an empty set of checks for `table`, whose checks default to `tolerance`.

    `eras` names the layouts that it runs on, as `CheckSet` holds them.
    """
    return CheckSet(table, (), tolerance, eras)
