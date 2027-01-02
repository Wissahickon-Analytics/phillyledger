"""The one static list of tables (design section 2.2, change 14).

`TABLES` is a tuple literal, so importing the module runs no code beyond building it, and no
code finds a table by the text of a module name. Each table module joins with one entry, and
`rtt` with one for each form that its reports print.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from checkedtables.checks.dsl import CheckSet
from checkedtables.columns import Era
from checkedtables.pipeline import CutPages
from checkedtables.table import Table, TableId
from checkedtables.words import Document
from datadesk.core.context import ParseContext, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import MeasureSet, Scope
from datadesk.core.tables import (
    bib_cross,
    bib_fund_summary,
    bib_history,
    bib_revenue_schedule,
    birt,
    collections_city,
    collections_school,
    qcmr_cash,
    qcmr_obligations,
    qcmr_personal_services,
    qcmr_positions,
    rtt,
    sales,
    supp_activity,
    supp_by_source,
    supp_common,
    supp_revenues,
    supp_summaries,
    wage_industry,
    wage_residency,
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
        tables they are and never from a value, or None for a table with no such checks.
        `check_all` runs each distinct one of a family once for each edition, on all its tables.
    pinned_floor : float or None
        The least OCR confidence at which a number under the floor keeps its value until a
        check pins it or a reading reads it (decision 46), or None for a table whose every word
        under the floor needs a reading, as Table P-1's does.
    printed_on : Callable[[Document], frozenset[int]] or None
        Gives the 1-based pages of a file whose titles name the table, for a table that some
        files of its series lack. Each such page that no parsed table holds blocks the gate, and
        a file with none passes without the table. None for a table that every file prints.
    series_id : Callable[[TableId], TableId] or None
        Names the table's lines across editions, for a table whose own id differs from one
        edition to the next, such as one whose instance is its year. None where the id itself
        names them.
    listed_as : Callable[[Table, CutPages], str] or None
        Names a parsed table, from it and its cut, as an `ExpectedTables` record lists it. Each
        parsed table must then be one that a record of its file lists, and each listed one parsed.
        None for a table that no record lists.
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
    printed_on: Callable[[Document], frozenset[int]] | None = None
    series_id: Callable[[TableId], TableId] | None = None
    listed_as: Callable[[Table, CutPages], str] | None = None


def _across_years(table: TableId) -> TableId:
    """Name the lines of a table whose instance is the year of its page (`read_annual`)."""
    return TableId(table.name)


# The numbers that Tables O-2 and O-3, the cash tables and the fund statements keep under the
# floor of 95 need no least confidence, since a check pins each or a reading reads it: decision
# 46, and for Table O-3 and the fund statements a choice of the build that the owner may overturn
# (docs/deviations/step-08.md and step-11.md).
PINNED_FLOOR = 0.0


def _transfer_form(era: Era) -> TableEntry:
    """Return the entry of one form of the realty transfer reports, whose parse is of that form."""
    return TableEntry(
        rtt.table_name(era.name),
        rtt.DATASET,
        "rtt",
        lambda doc, ctx: rtt.parse(era, doc, ctx),
        rtt.checks_for,
        (era,),
        rtt.measures,
        rtt.cross_checks,
        printed_on=lambda doc: rtt.printed_on(era.name, doc),
        series_id=rtt.series_id,
    )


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
        bib_fund_summary.TABLE,
        "bib_fund_statements",
        "bib",
        bib_fund_summary.parse,
        bib_fund_summary.checks_for,
        bib_fund_summary.ERAS,
        bib_fund_summary.measures,
        bib_cross.cross_checks,
        pinned_floor=PINNED_FLOOR,
    ),
    TableEntry(
        bib_revenue_schedule.TABLE,
        "bib_fund_statements",
        "bib",
        bib_revenue_schedule.parse,
        bib_revenue_schedule.checks_for,
        bib_revenue_schedule.ERAS,
        bib_revenue_schedule.measures,
        bib_revenue_schedule.recap_checks,
        pinned_floor=PINNED_FLOOR,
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
    TableEntry(
        birt.TABLE,
        "birt_sector",
        "birt_sector",
        birt.parse,
        birt.checks_for,
        birt.ERAS,
        birt.measures,
        series_id=_across_years,
    ),
    TableEntry(
        sales.TABLE,
        "sales_sector",
        "sales_sector",
        sales.parse,
        sales.checks_for,
        sales.ERAS,
        sales.measures,
        series_id=_across_years,
    ),
    TableEntry(
        wage_residency.SUMMARY,
        "wage_residency",
        "wage_residency",
        wage_residency.parse_summary,
        wage_residency.summary_checks,
        wage_residency.SUMMARY_ERAS,
        wage_residency.measures,
    ),
    TableEntry(
        wage_residency.DETAIL,
        "wage_residency",
        "wage_residency",
        wage_residency.parse_detail,
        wage_residency.detail_checks,
        wage_residency.DETAIL_ERAS,
        wage_residency.measures,
        printed_on=wage_residency.detail_pages,
    ),
    *map(_transfer_form, rtt.ERAS),
    TableEntry(
        wage_industry.TABLE,
        "wage_industry",
        "wage_industry",
        wage_industry.parse,
        wage_industry.checks_for,
        wage_industry.ERAS,
        wage_industry.measures,
    ),
    TableEntry(
        supp_revenues.TABLE,
        "supplemental_operating",
        "supplemental",
        supp_revenues.parse,
        supp_revenues.checks_for,
        supp_revenues.ERAS,
        supp_revenues.measures,
        listed_as=supp_common.listed_as,
    ),
    TableEntry(
        supp_by_source.TABLE,
        "supplemental_operating",
        "supplemental",
        supp_by_source.parse,
        supp_by_source.checks_for,
        supp_by_source.ERAS,
        supp_by_source.measures,
        listed_as=supp_common.listed_as,
    ),
    TableEntry(
        supp_summaries.REVENUES,
        "supplemental_operating",
        "supplemental",
        supp_summaries.parse_revenues,
        supp_summaries.revenue_checks,
        supp_summaries.REVENUE_ERAS,
        supp_summaries.revenue_measures,
        listed_as=supp_common.listed_as,
    ),
    TableEntry(
        supp_summaries.ACTIVITY,
        "supplemental_operating",
        "supplemental",
        supp_summaries.parse_activity,
        supp_summaries.activity_checks,
        supp_summaries.ACTIVITY_ERAS,
        supp_summaries.activity_measures,
        listed_as=supp_common.listed_as,
    ),
    TableEntry(
        supp_activity.FUND_CLASSES,
        "supplemental_operating",
        "supplemental",
        supp_activity.parse_funds,
        supp_activity.fund_checks,
        supp_activity.ERAS,
        supp_activity.measures,
        listed_as=supp_common.listed_as,
    ),
    TableEntry(
        supp_activity.AGENCY_CLASSES,
        "supplemental_operating",
        "supplemental",
        supp_activity.parse_agencies,
        supp_activity.agency_checks,
        supp_activity.ERAS,
        supp_activity.measures,
        listed_as=supp_common.listed_as,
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


def series_of(table: TableId) -> TableId:
    """Return what names a table's lines across editions: its entry's `series_id`, or its id.

    `same_subject_agrees` and the vintage policies of the tax families group cells by it, and
    each cell keeps its own table's id.

    Raises
    ------
    KeyError
        When no entry has the table's name.
    """
    series_id = entry(table.name).series_id
    return table if series_id is None else series_id(table)
