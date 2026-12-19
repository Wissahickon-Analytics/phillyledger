"""Which edition's row of a subject is canonical, by the dataset's vintage policy (section 6.4).

Every row publishes with its edition, and no value is dropped because a later edition prints
the same subject. `select_canonical` only marks one row of each subject in each window, so a
reader who filters on `is_canonical` and one window gets one series.
"""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date
from enum import StrEnum
from typing import assert_never

from datadesk.core.measures import Basis, Dims, Subject
from datadesk.core.release.rows import DERIVED, ReleaseRow
from datadesk.core.vocab import Dim, Kind, Window


class VintagePolicy(StrEnum):
    """How a dataset picks the canonical row among the editions that print one subject.

    Attributes
    ----------
    ALL_VINTAGES
        The row of the newest edition, by its period end, that prints the subject in the
        window. The QCMR tables use it. Step 10 adds the policies of the tax families.
    """

    ALL_VINTAGES = "all_vintages"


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
) -> tuple[ReleaseRow, ...]:
    """Mark the canonical row of each subject, and give back every row in the order given.

    ALL_VINTAGES groups the stated rows by table, instance, row key, window and `subject_key`,
    never by column name, and marks the row of the edition whose period ends last. Every derived
    row is canonical. Where that edition gives the group an annual cell that prints a monthly
    cell of its row again, such as the year's opening balance under Total on a legacy cash scan,
    which is July's, the monthly cell is the canonical one and both publish (shape 11 of
    ``docs/plans/step-08.md``).

    Parameters
    ----------
    repeats : Mapping[tuple[str, str, str], str]
        The monthly column that an annual cell prints again, by the cell's table, row key and
        column, as the `MeasureSpec.repeats` of the cell names it. The key holds no edition, so
        a row kept from the previous release finds its cell by the fields it publishes.

    Raises
    ------
    ValueError
        When two rows of one group are of editions whose periods end on one day, since neither
        is newer, or are two rows of one edition and neither is a cell that `repeats` names as
        printing the other's column again.
    """
    match policy:
        case VintagePolicy.ALL_VINTAGES:
            groups: dict[tuple[str, str, str, Window, Subject], list[int]] = {}
            for index, row in enumerate(rows):
                if (subject := subject_key(row)) is not None:
                    key = (row.table, row.table_instance, row.row_key, row.window, subject)
                    groups.setdefault(key, []).append(index)
            newest = {_newest(rows, indexes, repeats) for indexes in groups.values()}
            return tuple(
                replace(row, is_canonical=row.kind == DERIVED or index in newest)
                for index, row in enumerate(rows)
            )
        case _:
            assert_never(policy)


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


def _dims(text: str) -> Dims:
    """Read a release row's dims, as "fund=phl_fund_general|residency=all", back into pairs."""
    pairs = (part.partition("=") for part in text.split("|")) if text else ()
    return tuple((Dim(name), value) for name, _, value in pairs)
