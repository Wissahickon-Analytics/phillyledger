"""Suggest checks that hold across the editions of one table, for a person to declare.

`suggest_checks` tries four shapes of relation on the tables' columns and row links (design
section 3.1) and keeps each candidate that holds in at least two editions and in more editions
than it fails in. It reads tables and returns values that `render_chain` prints. It runs at no
publish, adds no check to any set and never changes a cell (design section 8.1). The WARN
checks to promote, `promotions`, come with step 13's ``datadesk suggest --promote``.
"""

from collections.abc import Iterable, Sequence
from dataclasses import MISSING, dataclass, fields, is_dataclass, replace
from decimal import Decimal
from enum import StrEnum
from re import compile

from checkedtables.checks.dsl import (
    Check,
    ChildrenSum,
    ColumnSum,
    Has,
    Keys,
    Kinds,
    Plus,
    RowDifference,
    RowSum,
    Tolerance,
)
from checkedtables.checks.engine import Outcome, evaluate
from checkedtables.table import RowKey, RowKind, Table

_FAILED = frozenset({Outcome.FAIL, Outcome.MISSING_TOTAL})
_ADDED = (RowKind.ITEM, RowKind.SUBTOTAL)
_NOT_A_NAME = compile(r"[^0-9a-z]+")


@dataclass(frozen=True, slots=True)
class Suggestion:
    """A candidate check that holds in most editions of one table, with its counts.

    Attributes
    ----------
    check : Check
        The candidate, with the tolerance that `suggest_checks` was given.
    holds_in : int
        The tables where it gives a PASS and no failure.
    fails_in : int
        The tables where it gives a FAIL or a MISSING_TOTAL, the failures that
        `CheckReport.failures` lists. A table where it gives neither counts in neither.
    """

    check: Check
    holds_in: int
    fails_in: int


def suggest_checks(tables: Sequence[Table], tolerance: Tolerance) -> tuple[Suggestion, ...]:
    """Return the candidate checks that hold in at least two tables and in more than fail.

    The tables are editions of one table. The candidates come from column order and row links
    alone, never from a value:

    - a column that adds the two or more adjacent columns on its left or on its right, in the
      rows that print it;
    - a column that is the difference of the two columns on its left, in either order, in the
      rows that print it;
    - each parent row that adds its children, in the columns where it holds;
    - each TOTAL row that adds the item rows, or the subtotal rows, in the columns where it
      holds.

    Each candidate runs on each table alone, as `run_checks` runs a declared check, so its
    counts are those the engine gives. The one-column candidates of a parent, or of a total and
    a kind of row, join in one check over the columns where each is a suggestion, and that
    check is the suggestion when it too holds in two tables and in more than it fails in. So a
    sum that holds in some months by chance, as when a total adds its subtotals where the
    prior year's collections print zero, is no suggestion.

    Raises
    ------
    ValueError
        When the tables are of two names, since a suggestion names no table.
    """
    if len(names := sorted({table.id.name for table in tables})) > 1:
        raise ValueError(f"suggest_checks reads one table, not {', '.join(names)}")
    found: list[Suggestion] = []
    for family in _families(tables, tolerance):
        kept = [each for each in (_counted(check, tables) for check in family) if each is not None]
        found.extend(_joined(kept, tables))
    return tuple(found)


def render_chain(suggestions: Sequence[Suggestion]) -> str:
    """Return each suggestion as a line ``.add(<check>)`` of a ``declare`` chain, with its counts.

    The check is Python that builds it from the names of `checkedtables.checks.dsl`, `Decimal`,
    `RowKey` and `Severity`, and a field at its default is left out. A comment gives the tables
    it holds and fails in.
    """
    return "".join(
        f".add({_python(each.check)})  # holds in {each.holds_in}, fails in {each.fails_in}\n"
        for each in suggestions
    )


def _families(tables: Sequence[Table], tolerance: Tolerance) -> Iterable[tuple[Check, ...]]:
    """Give the candidates in the order they are tried, those that may merge in one family.

    A row sum or a difference is a family of its own. The candidates of one parent, or of one
    total and one kind of row, are a family of one candidate for each column.
    """
    orders = tuple(dict.fromkeys(tuple(c.name for c in table.columns) for table in tables))
    columns = tuple(dict.fromkeys(name for order in orders for name in order))
    rows = tuple(dict.fromkeys(_candidate_rows(orders, tolerance)))
    yield from ((check,) for check in rows)
    for parent in dict.fromkeys(r.parent for t in tables for r in t.rows if r.parent is not None):
        name = f"children_add_to_{_slug(parent)}"
        yield tuple(
            ChildrenSum(name, Keys((parent,)), (column,), tolerance=tolerance) for column in columns
        )
    kinds = {row.kind for table in tables for row in table.rows}
    totals = dict.fromkeys(r.key for t in tables for r in t.rows if r.kind is RowKind.TOTAL)
    for total in totals:
        for kind in (kind for kind in _ADDED if kind in kinds):
            name = f"{kind}_rows_add_to_{_slug(total)}"
            terms = (Plus(Kinds((kind,))),)
            yield tuple(
                ColumnSum(name, total, terms, (column,), tolerance=tolerance) for column in columns
            )


def _candidate_rows(
    orders: Iterable[tuple[str, ...]], tolerance: Tolerance
) -> Iterable[RowSum | RowDifference]:
    """Give the row sums and differences of adjacent columns, in each order of the columns."""
    for order in orders:
        for at, total in enumerate(order):
            runs = (
                *(order[at - length : at] for length in range(2, at + 1)),
                *(order[at + 1 : at + 1 + length] for length in range(2, len(order) - at)),
            )
            for parts in runs:
                name = f"{total}_adds_{parts[0]}_to_{parts[-1]}"
                yield RowSum(name, total, parts, Has(total), tolerance=tolerance)
        for first, second, result in zip(order, order[1:], order[2:], strict=False):
            for minuend, subtrahend in ((first, second), (second, first)):
                name = f"{result}_is_{minuend}_less_{subtrahend}"
                yield RowDifference(
                    name, minuend, subtrahend, result, Has(result), tolerance=tolerance
                )


def _counted(check: Check, tables: Sequence[Table]) -> Suggestion | None:
    """Count the tables a candidate holds and fails in, or return None when it is no suggestion.

    It stops reading tables once the candidate can no longer hold in two of them and in more
    than it fails in, so the counts of a candidate it drops may be short.
    """
    holds = fails = 0
    for read, table in enumerate(tables, start=1):
        outcomes = {result.outcome for result in evaluate(check, (table,))}
        if outcomes & _FAILED:
            fails += 1
        elif Outcome.PASS in outcomes:
            holds += 1
        best = holds + len(tables) - read
        if best <= fails or best < 2:
            return None
    return Suggestion(check, holds, fails)


def _joined(kept: Sequence[Suggestion], tables: Sequence[Table]) -> tuple[Suggestion, ...]:
    """Join one family's one-column suggestions in one check, the suggestion if it holds."""
    match [each.check for each in kept]:
        case [ChildrenSum() | ColumnSum() as first, *_] as checks:
            columns = tuple(column for check in checks for column in _columns(check))
            joined = _counted(replace(first, columns=columns), tables)
            return () if joined is None else (joined,)
        case _:
            return tuple(kept)


def _columns(check: Check) -> tuple[str, ...]:
    """Return the columns of a children sum or a column sum, and none for another check."""
    match check:
        case ChildrenSum() | ColumnSum():
            return check.columns
        case _:
            return ()


def _slug(key: RowKey) -> str:
    """Return a key as a name for a check id, its parts joined by underscores."""
    return _NOT_A_NAME.sub("_", str(key).lower()).strip("_")


def _python(value: object) -> str:
    """Return Python that builds one value of a check, as a person would declare it."""
    match value:
        case StrEnum():
            return f"{type(value).__name__}.{value.name}"
        case RowKey():
            return f"RowKey.parse({str(value)!r})"
        case str() | int():
            return repr(value)
        case Decimal():
            return f"Decimal({str(value)!r})"
        case tuple():
            items = [_python(item) for item in value]
            return f"({', '.join(items)}{',' if len(items) == 1 else ''})"
        case _ if is_dataclass(value) and not isinstance(value, type):
            given: list[str] = []
            for at, field in enumerate(fields(value)):
                held = getattr(value, field.name)
                if at == 0:
                    given.append(_python(held))
                elif field.default is MISSING or held != field.default:
                    given.append(f"{field.name}={_python(held)}")
            return f"{type(value).__name__}({', '.join(given)})"
        case _:
            raise TypeError(f"a check holds no {type(value).__name__}")
