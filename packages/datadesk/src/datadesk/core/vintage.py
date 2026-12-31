"""Which edition's row of a subject is canonical, by the dataset's vintage policy (section 6.4).

Every row publishes with its edition, and no value is dropped because a later edition prints
the same subject. `select_canonical` only marks one row of each subject in each window, so a
reader who filters on `is_canonical` and one window gets one series.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from enum import StrEnum
from types import MappingProxyType
from typing import assert_never

from checkedtables.table import TableId
from datadesk.core.measures import Basis, Dims, Subject
from datadesk.core.release.rows import DERIVED, ReleaseRow
from datadesk.core.vocab import Dim, Kind, Window


class VintagePolicy(StrEnum):
    """How a dataset picks the canonical row among the editions that print one subject.

    Attributes
    ----------
    ALL_VINTAGES
        The row of the newest edition, by its period end, that prints the subject in the
        window. The QCMR tables use it.
    NEWEST_COVERING
        Every row that the edition uploaded last, of those that print the table's year, prints
        for it. BIRT and wage tax by residency use it, whose later files print older years again.
    CURRENT_COLUMN
        Every row for the year of the report whose own column is that year, and the newest
        edition's where no report is, as for FY2019 of the sales tax (BSALES-Q13).
    """

    ALL_VINTAGES = "all_vintages"
    NEWEST_COVERING = "newest_covering"
    CURRENT_COLUMN = "current_column"


_NO_STAMPS: Mapping[str, str] = MappingProxyType({})


def _itself(table: TableId) -> TableId:
    return table


def subject_key(row: ReleaseRow) -> Subject | None:
    """Return what a stated row is about apart from its edition, column and window.

    The subject is the row's kind, version, quantity, dims, unit and dates, with no first day
    for a level, which only its end dates. So a quarter-end count on June 30 and the next
    fiscal year's prior-year count are one subject, as `subject_of` gives it for their columns.

    Returns
    -------
    Subject or None
        None for a derived row, since a value one edition computed is never matched with
        another edition's (design section 3.2).
    """
    if row.kind == DERIVED:
        return None
    start = None if row.basis is Basis.POINT else row.period_start
    dims = _dims(row.dims)
    return Subject(Kind(row.kind), row.version, row.quantity, dims, row.unit, start, row.period_end)


def select_canonical(
    policy: VintagePolicy,
    rows: Sequence[ReleaseRow],
    repeats: Mapping[tuple[str, str, str], str],
    listed_at: Mapping[str, str] = _NO_STAMPS,
    series_of: Callable[[TableId], TableId] = _itself,
) -> tuple[ReleaseRow, ...]:
    """Mark the canonical row of each subject, and give back every row in the order given.

    Every derived row is canonical, whatever the policy.

    ALL_VINTAGES groups the stated rows by table, instance, row key, window and `subject_key`,
    never by column name, and marks the row of the edition whose period ends last. Where that
    edition gives the group an annual cell that prints a monthly
    cell of its row again, such as the year's opening balance under Total on a legacy cash scan,
    which is July's, the monthly cell is the canonical one and both publish (shape 11 of
    ``docs/plans/step-08.md``).

    The other two policies choose one edition for all the lines of a period, never row by row, so
    a year's parts and its total come from one report and add up. They group the stated rows by
    the table's name across editions, the window and the period end. NEWEST_COVERING marks the
    group's rows of the edition with the greatest upload stamp. CURRENT_COLUMN marks those of a
    table whose own column is the period, or where no table's is, those of the edition whose
    period ends last. A table's own columns are those of the latest year it prints in the window,
    so each page of a file that binds five reports has its own (BSALES-Q13).

    Parameters
    ----------
    repeats : Mapping[tuple[str, str, str], str]
        The monthly column that an annual cell prints again, by the cell's table, row key and
        column, as the `MeasureSpec.repeats` of the cell names it. The key holds no edition, so
        a row kept from the previous release finds its cell by the fields it publishes.
        ALL_VINTAGES alone reads it.
    listed_at : Mapping[str, str]
        The 14-digit upload stamp of each edition, by its id. NEWEST_COVERING alone reads it.
    series_of : Callable[[TableId], TableId]
        What names a table's lines across editions, as `tables.catalog.series_of` does.
        ALL_VINTAGES does not read it.

    Raises
    ------
    ValueError
        When two rows of one group are of editions whose periods end on one day, or were
        uploaded at one second under NEWEST_COVERING, since neither is newer, or are two rows of
        one edition and neither is a cell that `repeats` names as printing the other's column
        again.
    KeyError
        When `listed_at` lacks an edition that NEWEST_COVERING ranks.
    """
    match policy:
        case VintagePolicy.ALL_VINTAGES:
            groups: dict[tuple[str, str, str, Window, Subject], list[int]] = {}
            for index, row in enumerate(rows):
                if (subject := subject_key(row)) is not None:
                    key = (row.table, row.table_instance, row.row_key, row.window, subject)
                    groups.setdefault(key, []).append(index)
            chosen = {_newest(rows, indexes, repeats) for indexes in groups.values()}
        case VintagePolicy.NEWEST_COVERING:
            stamps = [(True, listed_at[row.edition_id]) for row in rows]
            chosen = _of_one_edition(rows, stamps, series_of)
        case VintagePolicy.CURRENT_COLUMN:
            latest: dict[tuple[str, TableId, Window], int] = {}
            for row in rows:
                if row.kind != DERIVED:
                    key = (row.edition_id, _table_id(row), row.window)
                    latest[key] = max(row.value_year, latest.get(key, row.value_year))
            ends = [
                (
                    row.value_year == latest.get((row.edition_id, _table_id(row), row.window)),
                    _period_end(row.edition_id).isoformat(),
                )
                for row in rows
            ]
            chosen = _of_one_edition(rows, ends, series_of)
        case _:
            assert_never(policy)
    return tuple(
        replace(row, is_canonical=row.kind == DERIVED or index in chosen)
        for index, row in enumerate(rows)
    )


def _of_one_edition(
    rows: Sequence[ReleaseRow],
    ranks: Sequence[tuple[bool, str]],
    series_of: Callable[[TableId], TableId],
) -> set[int]:
    """Return the indexes of the stated rows of the best rank for each series, window and period.

    A rank is whether the row is of its table's own column, then what orders the editions.

    Raises
    ------
    ValueError
        When two editions share the best rank, or the best one prints one subject twice.
    """
    groups: dict[tuple[TableId, Window, date], list[int]] = {}
    for index, row in enumerate(rows):
        if row.kind != DERIVED:
            key = (series_of(_table_id(row)), row.window, row.period_end)
            groups.setdefault(key, []).append(index)
    chosen: set[int] = set()
    for (series, window, end), indexes in groups.items():
        best = max(ranks[index] for index in indexes)
        held = [index for index in indexes if ranks[index] == best]
        place = f"{series}, {window} to {end}"
        if len(editions := sorted({rows[index].edition_id for index in held})) > 1:
            raise ValueError(f"{place}: no edition is newer of {', '.join(editions)}")
        if len({(rows[index].row_key, subject_key(rows[index])) for index in held}) < len(held):
            raise ValueError(f"{place}: {editions[0]} prints one subject twice")
        chosen.update(held)
    return chosen


def _newest(
    rows: Sequence[ReleaseRow],
    indexes: Sequence[int],
    repeats: Mapping[tuple[str, str, str], str],
) -> int:
    """Return the index of the row whose edition's period ends last.

    Of the rows whose edition ends last, a row whose cell `repeats` names as printing again
    the column of another row of its edition is left out, so the cell it repeats stands alone.

    Raises
    ------
    ValueError
        When more than one row is left: rows of editions whose periods end on one day, or two
        rows of one edition where neither repeats the other.
    """
    ends = {index: _period_end(rows[index].edition_id) for index in indexes}
    last = max(ends.values())
    newest = [index for index, end in ends.items() if end == last]
    printed = {(rows[index].edition_id, rows[index].column) for index in newest}
    match [index for index in newest if not _repeats_one_of(rows[index], printed, repeats)]:
        case [index]:
            return index
        case _:
            named = ", ".join(sorted({rows[index].edition_id for index in newest}))
            raise ValueError(
                f"two rows of one subject are of editions that end on one day: {named}"
            )


def _repeats_one_of(
    row: ReleaseRow,
    printed: set[tuple[str, str]],
    repeats: Mapping[tuple[str, str, str], str],
) -> bool:
    """Return whether a row's cell prints again a column that its edition gives in `printed`."""
    repeated = repeats.get((row.table, row.row_key, row.column))
    return repeated is not None and (row.edition_id, repeated) in printed


def _period_end(edition_id: str) -> date:
    """Read the period end that `EditionKey.id` writes between the series and the stage."""
    return date.fromisoformat(edition_id.split(":")[1])


def _table_id(row: ReleaseRow) -> TableId:
    """Return the id of the table that a release row names in two columns."""
    return TableId(row.table, _pairs(row.table_instance))


def _dims(text: str) -> Dims:
    """Read a release row's dims, as "fund=phl_fund_general|residency=all", back into pairs."""
    return tuple((Dim(name), value) for name, value in _pairs(text))


def _pairs(text: str) -> tuple[tuple[str, str], ...]:
    pairs = (part.partition("=") for part in text.split("|")) if text else ()
    return tuple((name, value) for name, _, value in pairs)
