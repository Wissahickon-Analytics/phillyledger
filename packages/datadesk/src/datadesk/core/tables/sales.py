"""Sales tax collections by sector, one table to a page, for one fiscal year.

Reports through FY2016 print three columns: the entities, the City's sales tax and its share of the
total. From FY2017 eleven print, with the tax of the three years before, the growth of each year,
the yearly growth over three and the change from the year before (BSALES-Q35). Two files bind
several years, one to a page (BSALES-Q08), so a table's instance is its page's fiscal year.

The rows are 16 or 17 sectors with the store types of Total Retail, Subtotal, the Motor Vehicle
Sales Tax and Total Philadelphia Sales Tax, then the total of the City's own accounts, FAMIS, a memo
row that no sum reads (BSALES-Q31). The line under it, FAMIS as a percent of the total, prints
percents in the columns of dollars. It is below the body, so nothing reads it (BSALES-Q32).
"""

from collections.abc import Sequence
from dataclasses import replace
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
from checkedtables.columns import ColumnSpec, Era, Lane, NumberFormat, lanes_from_extents
from checkedtables.kinds import PercentSign, ValueKind
from checkedtables.lines import Line, PageLines
from checkedtables.pipeline import CutPages
from checkedtables.table import RowKey, RowKind
from checkedtables.words import Document
from datadesk.core.context import ParseContext, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import Basis, Derived, Meaning, MeasureSet, MeasureSpec, Scope, Stated
from datadesk.core.tables.common import AnnualTable, read_annual
from datadesk.core.vocab import How, Kind, Quantity, Window

TABLE = "sales_sector"
_YEAR = "fiscal_year"
_TITLE = compile(r"\bFiscal Year (20\d\d) Collections")
_CAPTION_YEAR = compile(r"FY (\d\d)")
# FY2016 prints two decimals and the other years one.
_PERCENT = NumberFormat(None, PercentSign.REQUIRED)
_ENTITIES = ColumnSpec("entities", "Entities", ValueKind.COUNT)
_FAMIS = RowKey.of(line="famis")
# BSALES-Q38: the dash that FY2016 prints for the count of Motor Vehicle Sales Tax means no count.
_UNPRINTED = frozenset(
    {
        (RowKey.of(line="motor_vehicle_sales_tax"), "entities"),
        (RowKey.of(line="total"), "entities"),
        (_FAMIS, "entities"),
        (_FAMIS, "share"),
    }
)
# How many years before the page's own the caption of each column names.
_YEARS_BACK = (
    ("local_tax", 0),
    ("local_tax_prior1", 1),
    ("local_tax_prior2", 2),
    ("local_tax_prior3", 3),
    ("pct_current", 0),
    ("pct_prior1", 1),
    ("pct_prior2", 2),
    ("change", 1),
)


def _tax(name: str) -> ColumnSpec:
    return ColumnSpec(name, r"FY \d\d Tax", ValueKind.MONEY)


def _growth(name: str, caption: str) -> ColumnSpec:
    return ColumnSpec(name, caption, ValueKind.PERCENT, _PERCENT)


ERAS = (
    Era(
        "three",
        signature=(r"City Sales Tax Percent of Total",),
        columns=(
            _ENTITIES,
            ColumnSpec("local_tax", r"Sales Tax", ValueKind.MONEY),
            ColumnSpec("share", r"Percent of Total", ValueKind.PERCENT, _PERCENT),
        ),
        expected=(date(2009, 6, 30), date(2016, 6, 30)),
    ),
    Era(
        "eleven",
        signature=(r"12-Month Growth Rate",),
        columns=(
            _ENTITIES,
            _tax("local_tax"),
            ColumnSpec("share", r"% of Total", ValueKind.PERCENT, _PERCENT),
            _tax("local_tax_prior1"),
            _tax("local_tax_prior2"),
            _tax("local_tax_prior3"),
            _growth("pct_current", r"FY \d\d(?! Tax)"),
            _growth("pct_prior1", r"FY \d\d(?! Tax)"),
            _growth("pct_prior2", r"FY \d\d(?! Tax)"),
            _growth("annualized", r"Annualized"),
            ColumnSpec("change", r"From FY \d\d", ValueKind.MONEY),
        ),
        expected=(date(2017, 6, 30), None),
    ),
)
_DERIVED: tuple[tuple[str, Derived], ...] = (
    ("share", Derived(How.SHARE, ("local_tax",))),
    (
        "pct_current",
        Derived(How.PERCENT_CHANGE, ("local_tax", "local_tax_prior1"), dated_by="local_tax"),
    ),
    (
        "pct_prior1",
        Derived(
            How.PERCENT_CHANGE,
            ("local_tax_prior1", "local_tax_prior2"),
            dated_by="local_tax_prior1",
        ),
    ),
    (
        "pct_prior2",
        Derived(
            How.PERCENT_CHANGE,
            ("local_tax_prior2", "local_tax_prior3"),
            dated_by="local_tax_prior2",
        ),
    ),
    (
        "annualized",
        Derived(How.ANNUAL_GROWTH, ("local_tax", "local_tax_prior3"), dated_by="local_tax"),
    ),
    (
        "change",
        Derived(How.DIFFERENCE, ("local_tax", "local_tax_prior1"), dated_by="local_tax"),
    ),
)


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of a page, whose years count back from the page's own fiscal year.

    The edition's year is its file's newest, so a page is as many years back as its instance says.
    The entities are accounts, as note 3 of FY2006 to FY2009 says: one with two accounts can stand
    in two sectors (BSALES-Q33). A share is of the tax on the row Total Philadelphia Sales Tax,
    the motor vehicle tax included (BSALES-Q39). Each growth is a year's tax over the tax of the
    year before, dated by the later year.
    """
    own = int(scope.table.part(_YEAR)) - scope.edition.period.end.year
    entities = Stated(Kind.ACTUAL, Window.FISCAL_YEAR, year=own, quantity=Quantity.ACCOUNTS)
    stated: tuple[tuple[str, Meaning], ...] = (
        ("entities", entities),
        *(
            (name, Stated(Kind.ACTUAL, Window.FISCAL_YEAR, year=own - back))
            for name, back in _YEARS_BACK
            if name.startswith("local_tax")
        ),
    )
    meanings = dict((*stated, *_DERIVED))
    units = {ValueKind.COUNT: "accounts", ValueKind.MONEY: "USD", ValueKind.PERCENT: "percent"}
    return MeasureSet(
        tuple(
            MeasureSpec(
                column.name, meanings[column.name], units[column.kind], Decimal(1), Basis.FLOW
            )
            for column in era.columns
        )
    )


def _lanes(body: Sequence[Line]) -> tuple[Lane, ...]:
    """Return the lanes of a page, the first of them from a little left of its counts.

    The caption of the entities ends up to 3 points left of the widest count in FY2010 to FY2014,
    so no lane of the counts' own width is under it. Every label ends more than 35 points left of
    the counts. The dash of FY2013 to FY2016 ends 13 points short of them (`lanes_from_extents`).
    """
    first, *others = lanes_from_extents(body)
    return (replace(first, x0=first.x0 - 12), *others)


def _is_famis(line: Line) -> bool:
    return "per FAMIS" in line.text


def _year_on(page: PageLines) -> tuple[int, ...]:
    return tuple(int(year) for line in page.lines for year in _TITLE.findall(line.text))


def _captions_fit(cut: CutPages, years: tuple[int, ...]) -> bool:
    """Say whether each caption that names a year names the one `measures` gives its column."""
    captions = dict(cut.binding.captions)
    named = ((_CAPTION_YEAR.search(captions.get(name, "")), back) for name, back in _YEARS_BACK)
    return all(int(year[1]) == (years[0] - back) % 100 for year, back in named if year)


_PAGES = AnnualTable(TABLE, _YEAR, ERAS, _is_famis, _year_on, _captions_fit, _UNPRINTED, _lanes)


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read one table from each page of a report, as `read_annual` reads it."""
    return read_annual(_PAGES, doc, ctx)


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the sums of a page's dollars, each to the dollar and rounding (BSALES-Q40).

    In each column of tax the store types add to Total Retail, the sectors to Subtotal, and
    Subtotal and the Motor Vehicle Sales Tax to Total Philadelphia Sales Tax. In the eleven columns
    the change is the year's tax less the year before's. No sum reads the entities, since one
    account can stand in two sectors (BSALES-Q33). No sum reads a share or a growth either: the
    kit's ratio divides two columns of one row, and a share is of another row's tax.
    """
    (columns,) = (each.columns for each in ERAS if each.name == era)
    taxes = tuple(column.name for column in columns if column.name.startswith("local_tax"))
    checks = declare(TABLE, tolerance=PerOperand(Decimal(1))).add(
        ChildrenSum("lines_add_up", Kinds((RowKind.SUBTOTAL, RowKind.TOTAL)), taxes)
    )
    if era == "three":
        return checks
    return checks.add(RowDifference("change", "local_tax", "local_tax_prior1", "change"))
