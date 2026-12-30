"""The School District's monthly collections: the taxes and other revenue that the City collects.

Each report prints on one page, or on two to November 2015, one row for each of four taxes' current
and prior years, each tax's total, the other revenue and TOTAL REVENUE, for the month and the fiscal
year to date against the year before and the year's budget (MSCH.md, section 2).
"""

from datetime import date
from decimal import Decimal

from checkedtables.checks.dsl import (
    CheckSet,
    ChildrenSum,
    ColumnSum,
    FirstPresent,
    Keys,
    Kinds,
    PerOperand,
    Plus,
    PlusIfPrinted,
    Ratio,
    RowDifference,
    RowSum,
    declare,
)
from checkedtables.columns import ColumnSpec, Era, NumberFormat
from checkedtables.kinds import Density, PercentSign, Pieces, Presence, ValueKind
from checkedtables.table import RowKey, RowKind
from checkedtables.words import Document
from datadesk.core.context import ParseContext, ParseResult
from datadesk.core.domain import Period
from datadesk.core.tables.collections_common import (
    STACKED_LABELS,
    budget_columns,
    money_measures,
    read_statement,
)

TABLE = "collections_school"
_YEAR = r"20\d\d"
# MSCH-Q49: the text layer of seven months prints an amount as several words.
_DOLLARS = NumberFormat(pieces=Pieces.JOIN)
# MSCH-Q43: a line may print nothing in these columns, as MISCELLANEOUS NON TAX does for December
# 2015 in the report of December 2016. The sum of TOTAL REVENUE reads all five, so a lost number
# fails it.
_SPARSE = ("prior_year_final", "month", "month_prior", "net_accrual", "net_accrual_prior")


def _money(name: str, caption: str, presence: Presence = Presence.REQUIRED) -> ColumnSpec:
    """Return a column of whole dollars, where a blank cell needs a note except in `_SPARSE`."""
    density = Density.SPARSE if name in _SPARSE else Density.DENSE
    return ColumnSpec(name, caption, ValueKind.MONEY, _DOLLARS, presence, density=density)


_PRIOR_YEAR_FINAL = _money(
    "prior_year_final", r"TO (JUNE, ?)?20\d\d|20\d\d 20\d\d FINAL", Presence.OPTIONAL
)
# MSCH-Q47: the reports of FY2027 print ADAPTED for ADOPTED.
_BUDGET = r"FY20\d\d (ORIGINAL |AD[AO]PTED )?([\d/]+ ?)?BUDGET"
_REVISED = "REVISED BUDGET"
# MSCH-Q49: November 2016 prints INCREA SE.
_INCREASE = r"INCREA ?SE \(DECREASE\)"
_MONTHS = (_money("month", _YEAR), _money("month_prior", _YEAR))
_TAIL = (
    _money("increase", _INCREASE),
    # MSCH-Q49: in May 2017 two words of the percent's caption, CURR and ESTIM, reach this lane.
    _money("remaining", r"TO MEET (\(DECREASE\) |CURR )?CURRENT (ESTIM )?ESTIMATE"),
    # MSCH-Q48: December 2022 prints PCT over TO MEET CURRENT ESTIMATE.
    ColumnSpec(
        "pct",
        r"ESTIM COLL\.|PCT TO MEET CURRENT ESTIMATE",
        ValueKind.PERCENT,
        NumberFormat(None, PercentSign.OPTIONAL, Pieces.JOIN),
    ),
)
ERAS = (
    Era(
        "ordinary",
        ("NECESSARY",),
        (
            _PRIOR_YEAR_FINAL,
            _money("budget", _BUDGET, Presence.OPTIONAL),
            _money("current_estimate", r"20\d\d CURRENT ESTIMATE", Presence.OPTIONAL),
            _money("revised_budget", _REVISED, Presence.OPTIONAL),
            *_MONTHS,
            _money("month_increase", _INCREASE),
            _money("fytd", _YEAR),
            _money("fytd_prior", _YEAR),
            *_TAIL,
        ),
        (date(2014, 7, 31), None),
        excludes=("NET ACCRUALS",),
    ),
    Era(
        "june_close",
        ("NECESSARY", "NET ACCRUALS"),
        (
            _money("budget", _BUDGET),
            _money("revised_budget", _REVISED),
            *_MONTHS,
            _money("fytd_pre_accrual", _YEAR),
            _money("fytd_prior_pre_accrual", _YEAR),
            _money("net_accrual", "NET ACCRUALS"),
            _money("net_accrual_prior", "ACCRUALS"),
            _money("fytd", _YEAR),
            _money("fytd_prior", _YEAR),
            *_TAIL,
        ),
        (date(2020, 6, 30), None),
    ),
)
measures = money_measures


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the statement from the page or two of one report, as `read_statement` reads it."""
    return read_statement(TABLE, ERAS, doc, ctx)


_TAXES = ("real_estate", "school_income", "use_and_occupancy", "liquor_sales")
_USE_AND_OCCUPANCY = RowKey.of(line="total", tax="use_and_occupancy")
_SETTLEMENTS = RowKey.of(line="bank_settlements", tax="use_and_occupancy")
_WITH_SETTLEMENTS = RowKey.of(line="total_with_settlements", tax="use_and_occupancy")
_TAX_TOTALS = Plus(Keys(tuple(RowKey.of(line="total", tax=tax) for tax in _TAXES)))
_OTHER_LINES = PlusIfPrinted(
    Keys(
        (
            _SETTLEMENTS,
            RowKey.of(line="payment_in_lieu_of_taxes"),
            RowKey.of(line="miscellaneous_non_tax"),
            RowKey.of(line="pilot_and_miscellaneous_non_tax"),
        )
    )
)


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the statement's sums, each to the dollar and rounding.

    A tax's current and prior years make its total in every dollar column. The four totals and the
    other lines make TOTAL REVENUE. A dash in one of those lines adds nothing (MSCH-Q24). That sum
    leaves out `remaining`: MISCELLANEOUS NON TAX has no budget and prints N/A there, while its
    collections still come off what TOTAL REVENUE has left, as page 2 of September 2014 shows.
    To November 2015 the Use and Occupancy total prints again with the bank settlements, with no
    amount for the year before (MSCH-Q22).

    In a row each increase is a period less the same period a year before. `remaining` and `pct`
    read one column of `budget_columns`. In July the month is the year to date. In a June close the
    year to date is its cash and its accruals.
    """
    (columns,) = (each.columns for each in ERAS if each.name == era)
    dollars = tuple(column.name for column in columns if column.kind is ValueKind.MONEY)
    budget = FirstPresent(budget_columns(period.end))
    checks = (
        declare(TABLE, tolerance=PerOperand(Decimal(1)))
        .add(ChildrenSum("years_add_to_tax_total", Kinds((RowKind.SUBTOTAL,)), dollars))
        .add(
            ColumnSum(
                "lines_add_to_total_revenue",
                RowKey.of(line="total_revenue"),
                (_TAX_TOTALS, _OTHER_LINES),
                tuple(column for column in dollars if column != "remaining"),
            )
        )
        .add(RowDifference("fytd_increase", "fytd", "fytd_prior", "increase"))
        .add(RowDifference("remaining_budget", budget, "fytd", "remaining"))
        .add(Ratio("percent_collected", "fytd", budget, "pct"))
    )
    if STACKED_LABELS.holds(period.end):
        checks = checks.add(
            ColumnSum(
                "settlements_add_to_use_and_occupancy",
                _WITH_SETTLEMENTS,
                (Plus(Keys((_USE_AND_OCCUPANCY,))), PlusIfPrinted(Keys((_SETTLEMENTS,)))),
                tuple(column for column in dollars if column != "prior_year_final"),
            )
        )
    if period.end.month == 7:
        checks = checks.add(RowSum("july_month_is_fytd", "fytd", ("month",)))
    if era == "june_close":
        return checks.add(RowSum("accruals", "fytd", ("fytd_pre_accrual", "net_accrual"))).add(
            RowSum("accruals_prior", "fytd_prior", ("fytd_prior_pre_accrual", "net_accrual_prior"))
        )
    return checks.add(RowDifference("month_increase", "month", "month_prior", "month_increase"))
