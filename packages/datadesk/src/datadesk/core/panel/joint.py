"""The one combination of values that leaves the fewest sums of a row failing (decision 57).

`decide` in `rule` tries one cell at a time, so where two misread cells of a row hold each other in
place it mends neither. Here the open cells of a row are tried together. The values are the ones
that their reads allow, so no sum gives one (hard rule 4).
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import product

from checkedtables.cells import Amount
from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.kinds import SourceKind
from checkedtables.refs import WordRef
from checkedtables.table import RowKey
from datadesk.core.checks.run import cells_read, with_cell
from datadesk.core.panel.rule import JointChoice, Sums, beside, named
from datadesk.core.release.proof import CellAt

MOST_TOGETHER = 1_000_000
"""The most combinations of one linked set of open cells that a decision tries."""

_FAILS = frozenset({Outcome.FAIL, Outcome.MISSING_TOTAL})


@dataclass(frozen=True, slots=True)
class OpenCell:
    """A cell of a row that a joint choice may change, with each value that its reads allow."""

    at: CellAt
    values: tuple[Decimal, ...]


@dataclass(frozen=True, slots=True)
class TooMany:
    """A row with a failing result and more combinations than `MOST_TOGETHER`, so none was tried.

    A read with three open glyphs allows 1,000 values, and a set of a few such cells more
    combinations than the machine holds. The bound chooses nothing: the decision stops.

    Attributes
    ----------
    combinations : int
        The count for the first set of linked cells of the row that is past the bound.
    """

    row: RowKey
    combinations: int


def failing(results: Iterable[Result]) -> tuple[Result, ...]:
    """Return the results that fail or have no printed total to compare, of any severity."""
    return tuple(result for result in results if result.outcome in _FAILS)


def choose_together(
    sums: Sums, results: Sequence[Result], row: Sequence[OpenCell]
) -> JointChoice | TooMany | None:
    """Return the combination that alone leaves the fewest results of a row's open cells failing.

    A result counts when it reads one of the cells and fails, of any severity, with every other cell
    as `sums` holds it.

    Parameters
    ----------
    results : Sequence[Result]
        The results of every check of `sums` on its tables as they stand.
    row : Sequence[OpenCell]
        The open cells of one row, in print order.

    Returns
    -------
    JointChoice, TooMany or None
        None when no result fails with the values that stand, however many combinations the cells
        allow. None too when two combinations share the fewest, or when no combination leaves fewer
        failing. `TooMany` before a combination of any cell is tried.
    """
    reading: dict[tuple[int, ...], list[Result]] = {}
    for result in results:
        read = cells_read(result)
        if group := tuple(place for place, cell in enumerate(row) if cell.at in read):
            reading.setdefault(group, []).append(result)
    before = failing(result for own in reading.values() for result in own)
    if not before:
        return None
    linked = _linked(len(row), reading)
    for places in linked:
        combined = 1
        for place in places:
            combined *= len(row[place].values)
        if combined > MOST_TOGETHER:
            return TooMany(row[0].at[1], combined)
    taken: dict[int, Decimal] = {}
    after: list[str] = []
    for places in linked:
        groups = [group for group in reading if group[0] in places]
        tried = {
            group: _failing_with(sums, [row[place] for place in group], reading[group])
            for group in groups
        }
        combinations = [
            dict(zip(places, values, strict=True))
            for values in product(*(row[place].values for place in places))
        ]
        left = [
            [name for group in groups for name in tried[group][tuple(own[p] for p in group)]]
            for own in combinations
        ]
        fewest = min(map(len, left))
        best = [place for place, names in enumerate(left) if len(names) == fewest]
        if len(best) > 1:
            return None
        taken |= combinations[best[0]]
        after += left[best[0]]
    if len(after) >= len(before):
        return None
    return JointChoice(
        row[0].at[1],
        tuple((cell.at[2], taken[place]) for place, cell in enumerate(row)),
        tuple(sorted(map(named, before))),
        tuple(sorted(after)),
    )


def _linked(count: int, groups: Iterable[tuple[int, ...]]) -> list[list[int]]:
    """Part the open cells of a row into sets that no result reads across, the smallest first.

    The combinations of one set say nothing of another's. So the fewest of the row is the fewest of
    each set, and one combination of the row alone has it when one of each set does.
    """
    linked = [{place} for place in range(count)]
    for group in groups:
        apart = [each for each in linked if each.isdisjoint(group)]
        linked = [*apart, set().union(*(each for each in linked if not each.isdisjoint(group)))]
    return sorted(map(sorted, linked), key=lambda places: (len(places), places))


def _failing_with(
    sums: Sums, cells: Sequence[OpenCell], results: Sequence[Result]
) -> Mapping[tuple[Decimal, ...], tuple[str, ...]]:
    """Return which of some results fail, for each combination of the open cells they all read.

    `results` read these open cells of the row and no other. The checks run on the rows that they
    read alone.
    """
    read = frozenset(at for result in results for at in cells_read(result))
    keys = {result.key for result in results}
    ids = {key.check_id for key in keys}
    tables = beside(sums, read).tables
    checks = tuple(
        replace(each, checks=tuple(check for check in each.checks if check.id in ids))
        for each in sums.checks
    )
    word = WordRef(sums.tables[0].doc_sha256, 1, 0)
    found = {}
    for values in product(*(cell.values for cell in cells)):
        swapped = tables
        for cell, value in zip(cells, values, strict=True):
            amount = Amount(value, str(value), (word,), SourceKind.OCR)
            swapped = tuple(with_cell(table, cell.at, amount) for table in swapped)
        tried = run_checks(swapped, checks).results
        found[values] = tuple(named(each) for each in failing(tried) if each.key in keys)
    return found
