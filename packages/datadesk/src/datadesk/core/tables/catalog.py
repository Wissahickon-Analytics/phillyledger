"""The one static list of tables (design section 2.2, change 14).

`TABLES` is a tuple literal, so importing the module runs no code beyond building it, and no
code finds a table by the text of a module name. Each table module joins with one entry.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from checkedtables.checks.dsl import CheckSet
from checkedtables.columns import Era
from checkedtables.table import Table
from checkedtables.words import Document
from datadesk.core.context import ParseContext, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import MeasureSet, Scope
from datadesk.core.tables import (
    bib_history,
    collections_city,
    collections_school,
    qcmr_cash,
    qcmr_obligations,
    qcmr_personal_services,
    qcmr_positions,
)


@dataclass(frozen=True, slots=True)
class TableEntry:
    """One table that the parsers read and the release publishes.

    Attributes
    ----------
    name : str
        The table's name, which its `TableId`, its row schema and its records use.
    dataset : str
        The release dataset the table feeds.
    series : str
        The `EditionKey.series` of the files that print the table.
    parse : Callable[[Document, ParseContext], ParseResult]
        Reads the table from the words of one whole file.
    checks_for : Callable[[str, Period], CheckSet]
        Declares the table's checks from the era's name and the edition's period alone, never
        from the parsed table, so a check never depends on a value.
    eras : tuple[Era, ...]
        The table's printed formats.
    measures : Callable[[Era, Scope], MeasureSet]
        Describes each column of an era, for one edition and one table instance.
    cross_checks : Callable[[Sequence[Table]], CheckSet] or None
        Declares the checks between the tables of the table's family in one file, from which
        tables they are and never from a value, or None for a table with no such checks. The
        tables of one family share one, and `check_all` runs it once for each edition.
    pinned_floor : float or None
        The least OCR confidence at which a number under the floor keeps its value until a
        check pins it or a reading reads it (decision 46), or None for a table whose every word
        under the floor needs a reading, as Table P-1's does.
    """

    name: str
    dataset: str
    series: str
    parse: Callable[[Document, ParseContext], ParseResult]
    checks_for: Callable[[str, Period], CheckSet]
    eras: tuple[Era, ...]
    measures: Callable[[Era, Scope], MeasureSet]
    cross_checks: Callable[[Sequence[Table]], CheckSet] | None = None
    pinned_floor: float | None = None


# The numbers that Tables O-2 and O-3 and the cash tables keep under the floor of 95 need no
# least confidence, since a check pins each or a reading reads it: decision 46, and for Table
# O-3 a choice of the build that the owner may overturn (docs/deviations/step-08.md).
PINNED_FLOOR = 0.0
TABLES: tuple[TableEntry, ...] = (
    TableEntry(
        qcmr_positions.TABLE,
        "qcmr_positions",
        "qcmr",
        qcmr_positions.parse,
        qcmr_positions.checks_for,
        qcmr_positions.ERAS,
        qcmr_positions.measures,
    ),
    TableEntry(
        qcmr_obligations.TABLE,
        "qcmr_obligations",
        "qcmr",
        qcmr_obligations.parse,
        qcmr_obligations.checks_for,
        qcmr_obligations.ERAS,
        qcmr_obligations.measures,
        pinned_floor=PINNED_FLOOR,
    ),
    TableEntry(
        qcmr_personal_services.TABLE,
        "qcmr_personal_services",
        "qcmr",
        qcmr_personal_services.parse,
        qcmr_personal_services.checks_for,
        qcmr_personal_services.ERAS,
        qcmr_personal_services.measures,
        pinned_floor=PINNED_FLOOR,
    ),
    TableEntry(
        qcmr_cash.REVENUE,
        "qcmr_cash",
        "qcmr",
        qcmr_cash.parse_revenue,
        qcmr_cash.revenue_checks,
        qcmr_cash.REVENUE_ERAS,
        qcmr_cash.flow_measures,
        qcmr_cash.cross_checks,
        pinned_floor=PINNED_FLOOR,
    ),
    TableEntry(
        qcmr_cash.EXPENSE,
        "qcmr_cash",
        "qcmr",
        qcmr_cash.parse_expense,
        qcmr_cash.expense_checks,
        qcmr_cash.EXPENSE_ERAS,
        qcmr_cash.flow_measures,
        qcmr_cash.cross_checks,
        pinned_floor=PINNED_FLOOR,
    ),
    TableEntry(
        qcmr_cash.LIFECYCLE,
        "qcmr_cash",
        "qcmr",
        qcmr_cash.parse_lifecycle,
        qcmr_cash.lifecycle_checks,
        qcmr_cash.LIFECYCLE_ERAS,
        qcmr_cash.lifecycle_measures,
        qcmr_cash.cross_checks,
        pinned_floor=PINNED_FLOOR,
    ),
    TableEntry(
        qcmr_cash.BALANCES,
        "qcmr_cash",
        "qcmr",
        qcmr_cash.parse_balances,
        qcmr_cash.balance_checks,
        qcmr_cash.BALANCE_ERAS,
        qcmr_cash.balance_measures,
        qcmr_cash.cross_checks,
        pinned_floor=PINNED_FLOOR,
    ),
    TableEntry(
        bib_history.TABLE,
        "bib_obligation_history",
        "bib",
        bib_history.parse,
        bib_history.checks_for,
        bib_history.ERAS,
        bib_history.measures,
    ),
    TableEntry(
        collections_city.TABLE,
        "collections_city",
        "collections_city",
        collections_city.parse,
        collections_city.checks_for,
        collections_city.ERAS,
        collections_city.measures,
    ),
    TableEntry(
        collections_school.TABLE,
        "collections_school",
        "collections_school",
        collections_school.parse,
        collections_school.checks_for,
        collections_school.ERAS,
        collections_school.measures,
    ),
)


def entry(name: str) -> TableEntry:
    """Return the entry of the table called `name`.

    Raises
    ------
    KeyError
        When no entry has the name.
    """
    for table in TABLES:
        if table.name == name:
            return table
    raise KeyError(name)
