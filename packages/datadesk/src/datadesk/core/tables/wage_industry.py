"""Wage tax collections by industry, one table to a page, for each window of a monthly report.

A report prints one to four of these tables: its month, the fiscal and the calendar year to date,
and at the end of a quarter the quarter. All have the same 54 rows and nine columns, so a table's
instance is the window that its title names (WAGE-Q19). The other pages hold a chart (WAGE-Q22).

The rows are 22 industries, six of them with sub-industries, the total of the taxpayer database,
and the total of the City's own accounts, FAMIS, a memo row that no sum reads (WAGE-Q40).
"""

from datetime import date
from decimal import Decimal
from re import compile

from checkedtables.checks.dsl import (
    CheckSet,
    ChildrenSum,
    Kinds,
    PerOperand,
    RowDifference,
    declare,
)
from checkedtables.columns import ColumnSpec, Era, NumberFormat
from checkedtables.kinds import PercentSign, ValueKind
from checkedtables.table import Finding, RowKind, Severity
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import Basis, Derived, Meaning, MeasureSet, MeasureSpec, Scope, Stated
from datadesk.core.vocab import How, Kind, Window

TABLE = "wage_industry"
_WINDOW = "window"
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_MONTH = rf"\b({'|'.join(_MONTHS)})[a-z]*"
_MONTH_NAME = compile(_MONTH)
_TITLE = compile(r"Table \d: .*Wage Tax by Industry.*?(?=City of Phil\w+ Revenue Department|$)")
_CHART = compile(r"^(Total PICA & City Wage Tax|Top-level Industry Breakdown)-")
_LAST_YEAR = compile(r"(?:20)?(\d\d)$")
_TO_DATE = {Window.FISCAL_YTD: "FYTD", Window.CALENDAR_YTD: "CYTD"}
# The last caption line ends in the two years of Difference, as "(June 19-18)", and 19-18) reads
# as a value.
_SPAN = compile(r"\d\d ?- ?(Qtr )?\d\d\)?$")
_TAXES = ("local_tax", "local_tax_prior1", "local_tax_prior2", "local_tax_prior3")


def _tax(name: str) -> ColumnSpec:
    """Return a column of dollars, captioned FYTD 2016, Jun 2019, Mar-21 or Oct-Dec 14."""
    months = rf"{_MONTH}( \d\d)?( ?- ?{_MONTH})?"
    return ColumnSpec(name, rf"(FYTD|CYTD|{months})[ -]?(20)?\d\d", ValueKind.MONEY)


def _percent(name: str, caption: str) -> ColumnSpec:
    return ColumnSpec(name, caption, ValueKind.PERCENT, NumberFormat(None, PercentSign.REQUIRED))


ERAS = (
    Era(
        "nine",
        signature=(r"3-Yr Annualized",),
        columns=(
            *(_tax(name) for name in _TAXES),
            *(
                _percent(name, r"20\d\d|Qtr \d\d")
                for name in ("pct_current", "pct_prior1", "pct_prior2")
            ),
            _percent("annualized", r"3-Yr Annualized"),
            ColumnSpec("change", r"Difference", ValueKind.MONEY),
        ),
        expected=(date(2014, 1, 31), None),
    ),
)


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of a table, each of its instance's window.

    The three prior columns are the same window one, two and three years before. Each growth is a
    year's tax over the tax of the year before, dated by the later year. Its own caption may name
    another year: January 2016 prints 2015 over the growth from 2015 to 2016.
    """
    window = Window(scope.table.part(_WINDOW))
    meanings: dict[str, Meaning] = {
        name: Stated(Kind.ACTUAL, window, year=-back) for back, name in enumerate(_TAXES)
    }
    growths = zip(("pct_current", "pct_prior1", "pct_prior2"), _TAXES, _TAXES[1:], strict=True)
    for name, later, earlier in growths:
        meanings[name] = Derived(How.PERCENT_CHANGE, (later, earlier), dated_by=later)
    meanings["annualized"] = Derived(
        How.ANNUAL_GROWTH, ("local_tax", "local_tax_prior3"), dated_by="local_tax"
    )
    meanings["change"] = Derived(
        How.DIFFERENCE, ("local_tax", "local_tax_prior1"), dated_by="local_tax"
    )
    return MeasureSet(
        tuple(
            MeasureSpec(
                column.name,
                meanings[column.name],
                "USD" if column.kind is ValueKind.MONEY else "percent",
                Decimal(1),
                Basis.FLOW,
            )
            for column in era.columns
        )
    )


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the sums of a table's dollars, each to the dollar and rounding.

    In each column of tax the sub-industries add to their industry and the industries to the total
    of the taxpayer database. On every row the difference is the tax less the year before's. No
    sum reads a growth, since the kit has no relation for one.
    """
    return (
        declare(TABLE, tolerance=PerOperand(Decimal(1)))
        .add(ChildrenSum("lines_add_up", Kinds((RowKind.SUBTOTAL, RowKind.TOTAL)), _TAXES))
        .add(RowDifference("change", "local_tax", "local_tax_prior1", "change"))
    )


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Return `Failed`: the catalog names the table before its parser is written."""
    message = "the table has no parser yet"
    subject = f"{doc.sha256[:8]}:{TABLE}"
    return Failed((Finding(Severity.BLOCK, "table_not_found", subject, message, None, doc.sha256),))
