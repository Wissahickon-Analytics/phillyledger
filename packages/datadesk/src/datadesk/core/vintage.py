"""Which edition's row of a subject is canonical, by the dataset's vintage policy (section 6.4).

Every row publishes with its edition, and no value is dropped because a later edition prints
the same subject. `select_canonical` only marks one row of each subject in each window, so a
reader who filters on `is_canonical` and one window gets one series.
"""

from collections.abc import Sequence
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


def select_canonical(policy: VintagePolicy, rows: Sequence[ReleaseRow]) -> tuple[ReleaseRow, ...]:
    """Mark the canonical row of each subject, and give back every row in the order given.

    ALL_VINTAGES groups the stated rows by table, instance, row key, window and `subject_key`,
    never by column name, and marks the row of the edition whose period ends last. Every derived
    row is canonical.

    Raises
    ------
    ValueError
        When two rows of one group are of editions whose periods end on one day, since neither
        is newer.
    """
    match policy:
        case VintagePolicy.ALL_VINTAGES:
            groups: dict[tuple[str, str, str, Window, Subject], list[int]] = {}
            for index, row in enumerate(rows):
                if (subject := subject_key(row)) is not None:
                    key = (row.table, row.table_instance, row.row_key, row.window, subject)
                    groups.setdefault(key, []).append(index)
            newest = {_newest(rows, indexes) for indexes in groups.values()}
            return tuple(
                replace(row, is_canonical=row.kind == DERIVED or index in newest)
                for index, row in enumerate(rows)
            )
        case _:
            assert_never(policy)


def _newest(rows: Sequence[ReleaseRow], indexes: Sequence[int]) -> int:
    """Return the index of the row whose edition's period ends last.

    Raises
    ------
    ValueError
        When two of the rows are of editions whose periods end on one day.
    """
    ends = sorted((_period_end(rows[index].edition_id), index) for index in indexes)
    if len(ends) > 1 and ends[-1][0] == ends[-2][0]:
        named = ", ".join(sorted({rows[index].edition_id for _, index in ends[-2:]}))
        raise ValueError(f"two rows of one subject are of editions that end on one day: {named}")
    return ends[-1][1]


def _period_end(edition_id: str) -> date:
    """Read the period end that `EditionKey.id` writes between the series and the stage."""
    return date.fromisoformat(edition_id.split(":")[1])


def _dims(text: str) -> Dims:
    """Read a release row's dims, as "fund=phl_fund_general|residency=all", back into pairs."""
    pairs = (part.partition("=") for part in text.split("|")) if text else ()
    return tuple((Dim(name), value) for name, _, value in pairs)
