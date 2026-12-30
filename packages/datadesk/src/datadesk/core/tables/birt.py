"""Business income and receipts tax by sector, one table to a page, for one or two tax years.

A page prints 35 lines, from Construction to Total, and four numbers of each year on every line:
the accounts, the tax on net income, the tax on gross receipts and the two together (BSALES.md,
section 4). The left half is the later year. The last page of a file with an odd count of years
prints one half (BSALES-Q23, Q54). A table's instance is its page's later year.
"""

from datetime import date
from decimal import Decimal
from re import compile

from checkedtables.checks.dsl import (
    EXACT,
    CheckSet,
    ChildrenSum,
    FirstPresent,
    Kinds,
    PerOperand,
    RowSum,
    declare,
)
from checkedtables.columns import ColumnSpec, Era
from checkedtables.kinds import Presence, ValueKind
from checkedtables.lines import Line, PageLines
from checkedtables.pipeline import CutPages
from checkedtables.table import RowKind
from checkedtables.words import Document
from datadesk.core.context import ParseContext, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import Basis, MeasureSet, MeasureSpec, Scope, Stated
from datadesk.core.tables.common import AnnualTable, read_annual
from datadesk.core.vocab import ALL, Dim, Kind, Quantity, Window

TABLE = "birt_sector"
_YEAR = "tax_year"
_BASES = (("net_income", "net_income"), ("gross_receipts", "gross_receipts"), ("total", ALL))
# BSALES-Q17, Q18: the caption under this line prints a wrong tax year on two pages.
_PERIOD = compile(r"\bPeriod: 12/31/(20\d\d)")


def _half(suffix: str, presence: Presence) -> tuple[ColumnSpec, ...]:
    return (
        ColumnSpec(f"accounts{suffix}", r"\baccounts\b", ValueKind.COUNT, presence=presence),
        ColumnSpec(f"net_income{suffix}", r"\bNI\b", ValueKind.MONEY, presence=presence),
        ColumnSpec(f"gross_receipts{suffix}", r"\bGR\b", ValueKind.MONEY, presence=presence),
        ColumnSpec(f"total{suffix}", r"\bTotal\b", ValueKind.MONEY, presence=presence),
    )


ERAS = (
    Era(
        "two_halves",
        signature=(r"# accounts NI GR Total",),
        columns=(*_half("", Presence.REQUIRED), *_half("_prior", Presence.OPTIONAL)),
        expected=(date(2017, 12, 31), None),
    ),
)


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the two halves of a page, each of its own tax year.

    The edition's year is its file's newest, so a page is as many years back as its instance says.
    The accounts are those that owe tax: a note on each page leaves out returns with no
    liability and accounts in Keystone Opportunity Zones.
    """
    lead = int(scope.table.part(_YEAR)) - scope.edition.period.end.year
    return MeasureSet((*_half_measures("", lead), *_half_measures("_prior", lead - 1)))


def _half_measures(suffix: str, year: int) -> tuple[MeasureSpec, ...]:
    accounts = Stated(Kind.ACTUAL, Window.TAX_YEAR, year=year, quantity=Quantity.ACCOUNTS)
    return (
        MeasureSpec(f"accounts{suffix}", accounts, "accounts", Decimal(1), Basis.FLOW),
        *(
            MeasureSpec(
                f"{name}{suffix}",
                Stated(Kind.ACTUAL, Window.TAX_YEAR, year=year, dims=((Dim.TAX_BASE, base),)),
                "USD",
                Decimal(1),
                Basis.FLOW,
            )
            for name, base in _BASES
        ),
    )


def _is_total(line: Line) -> bool:
    return line.text.startswith("Total ")


def _years_on(page: PageLines) -> tuple[int, ...]:
    return tuple(int(year) for line in page.lines for year in _PERIOD.findall(line.text))


def _halves_fit(cut: CutPages, years: tuple[int, ...]) -> bool:
    """Say whether the years a page names are the years `measures` gives its halves."""
    printed = {column.name for column, lane in cut.binding.columns if lane is not None}
    return years == ((years[0], years[0] - 1) if "total_prior" in printed else years[:1])


_PAGES = AnnualTable(TABLE, _YEAR, ERAS, _is_total, _years_on, _halves_fit)


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read one table from each page of a report, as `read_annual` reads it."""
    return read_annual(_PAGES, doc, ctx)


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the sums of a page: the accounts exact, and the dollars to the dollar and rounding.

    In every column the 20 sectors add to Total, and the parts of Manufacturing, Information and
    Professional Services to their sector. In every row the two taxes add to the row's total. A
    page of one year prints no right half, and there the sum of that half reads the left one
    again, since a sum that reads nothing stops the gate.
    """
    dollars = tuple(f"{name}{suffix}" for suffix in ("", "_prior") for name, _ in _BASES)
    accounts = ("accounts", "accounts_prior")
    total, *taxes = (
        FirstPresent((f"{name}_prior", name)) for name in ("total", "net_income", "gross_receipts")
    )
    checks = (
        declare(TABLE, tolerance=PerOperand(Decimal(1)))
        .add(RowSum("taxes_add_to_total", "total", ("net_income", "gross_receipts")))
        .add(RowSum("taxes_add_to_total_prior", total, tuple(taxes)))
    )
    for name, kind in (("sectors", RowKind.TOTAL), ("parts", RowKind.SUBTOTAL)):
        parents = Kinds((kind,))
        checks = checks.add(
            ChildrenSum(f"{name}_add_up_accounts", parents, accounts, tolerance=EXACT)
        ).add(ChildrenSum(f"{name}_add_up", parents, dollars))
    return checks
