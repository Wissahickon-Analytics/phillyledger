"""The Budget in Brief's Summary of Operating Budget: one page for each fund, and one for all.

A statement prints 28 to 33 lines, the same in every fund of a book but for the advances lines of
FY2024 (BIB-Q41): the revenues, the obligations, and the fund balance that they leave. A line has
one key through every book, whatever its number and its wording there, so a line set that changes
(BIB-Q38, BIB-Q39) changes which keys a book has. ``data/rows/bib_fund_summary.toml`` holds them.
"""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from re import compile

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import (
    EXACT,
    CheckSet,
    ColumnSum,
    Keys,
    Minus,
    Plus,
    RowDifference,
    declare,
)
from checkedtables.columns import ColumnSpec, Era
from checkedtables.kinds import DashMeaning, Density, ValueKind
from checkedtables.lines import PageLines, lines_text
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import match_rows, stray_findings
from checkedtables.table import Finding, RowKey, Table, TableId
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import (
    Basis,
    MeasureSet,
    MeasureSpec,
    NotPublished,
    RowMeasure,
    Scope,
)
from datadesk.core.periods import fiscal_year_of
from datadesk.core.records import blank_cells, drop_noted_lines
from datadesk.core.tables.bib_common import (
    FUND,
    SCAN_DASHES,
    StatementPage,
    caption_findings,
    number_lanes,
    statement_body,
    statement_columns,
    statement_fund,
    statement_measures,
    statement_pages,
    statement_signature,
)

TABLE = "bib_fund_summary"
TITLE = "SUMMARY OF OPERATING BUDGET"
# BIB-Q80: OCR read the "I" of the table of every fund as "-" on page 20 of FY2015.
_BANNER = compile(
    r"(?m)^FUND NO\.? TABLE\n(?P<fund>.+?)(?: (?P<code>(?:\d\d-)?\d{3}))? (?:I[A-Z]?|-)$"
)
_SCHEDULE = ColumnSpec("schedule", r"SUPP\. SCHED\. NO\.", ValueKind.TEXT, density=Density.SPARSE)

# BIB-Q79: page 69 of the FY2015 book leaves the box over AMOUNT and % empty, where every other
# statement prints OVER / (UNDER) FY 2014, so its line of captions ends in the two of FISCAL 2014.
_NO_CHANGE_YEAR = r"(?m)^LINE SCHED\. ORIGINAL CURRENT$"
_SCAN_COLUMNS = statement_columns(Density.DENSE, DashMeaning.ZERO, SCAN_DASHES)

# BIB-Q50: a dash is zero in every book. On page 19 of the FY2009 book the statement of all funds
# prints 0 where each fund prints "--", and the sums of every statement read dashes (fact 9 of
# docs/plans/step-11.md). The books from FY2016 leave some cells blank (fact 7).
ERAS = (
    Era(
        "ruled",
        statement_signature(r"2009|2010"),
        (_SCHEDULE, *statement_columns(Density.DENSE, DashMeaning.ZERO)),
        (date(2008, 7, 1), date(2010, 6, 30)),
    ),
    Era(
        "ruled_scan",
        statement_signature(r"201[1-5]"),
        (_SCHEDULE, *_SCAN_COLUMNS),
        (date(2010, 7, 1), date(2015, 6, 30)),
        excludes=(_NO_CHANGE_YEAR,),
    ),
    Era(
        "ruled_scan_with_no_change_year",
        (*statement_signature(r"2015"), _NO_CHANGE_YEAR),
        (
            _SCHEDULE,
            *(
                replace(column, group=None) if column.name in ("increase", "percent") else column
                for column in _SCAN_COLUMNS
            ),
        ),
        (date(2014, 7, 1), date(2015, 6, 30)),
    ),
    Era(
        "ruled_with_blanks",
        statement_signature(r"201[6-9]|20[2-9]\d"),
        (_SCHEDULE, *statement_columns(Density.SPARSE, DashMeaning.ZERO)),
        (date(2015, 7, 1), None),
    ),
)
_MONEY = ("actual", "original_budget", "current_estimate", "budget", "increase")


def line(name: str) -> RowKey:
    """Return the key of a line of the statement."""
    return RowKey.of(line=name)


_OPENING = line("fund_balance_prior_june_30")
_ADJUSTED = line("adjusted_fund_balance_prior_june_30")
_CLOSING = line("fund_balance_june_30")


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of a statement, and its three fund balances, which are levels.

    Every other line is a flow of its column's fiscal year. The balance that closes the statement
    is of the June 30 that ends that year. The balance that opens it, and the same balance
    adjusted, are of the June 30 before, as their labels say, so the opening balance of the
    FY2009 budget is dated June 30, 2008. The number of a line's schedule is no amount.
    """
    levels = ((_OPENING, 1), (_ADJUSTED, 1), (_CLOSING, 0))
    return MeasureSet(
        (
            MeasureSpec(
                "schedule",
                NotPublished("the number of the schedule that supports the line is no amount"),
                "number",
                Decimal(1),
                Basis.FLOW,
            ),
            *statement_measures(scope, Basis.FLOW),
        ),
        tuple(
            RowMeasure(key.parts, spec.column, spec)
            for key, back in levels
            for spec in statement_measures(scope, Basis.POINT, back)
        ),
    )


_OWN = ("taxes", "locally_generated_non_tax", "revenue_from_other_governments")
_COMPENSATION = (
    "personal_services",
    "personal_services_pensions",
    "personal_services_pension_obligations",
    "personal_services_pension_obligation_bonds",
    "personal_services_pensions_sales_tax",
    "personal_services_pensions_pgw_sale",
    "personal_services_other_employee_benefits",
)
_OBLIGATIONS = (
    "purchase_of_services",
    "materials_supplies_equipment",
    "contributions_indemnities_taxes",
    "debt_service",
    "capital_budget_financing",
    "advances_labor_reserve",
    "advances_misc_payments",
    "advances_federal_grants",
)
_LAST_SUBTOTALS = 2017
_TRANSFERS = ("payments_to_other_funds", "payments_to_budget_stabilization_fund")
_ADJUSTMENTS = (
    "commitments_cancelled",
    "revenue_adjustments",
    "prior_period_adjustments",
    "other_adjustments",
    "funding_for_future_obligations",
)


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the sums of a statement, each exact.

    A sum names every line that any book adds there, and a statement holds the ones its book
    prints. The books to FY2017 print two subtotals that later books leave out, so two sums hold
    for them alone. The books to FY2016 print each sum's lines in its label, and "Subtotal (12
    thru 17)" of FY2009 to FY2014 is wrong on the page: the line adds the lines 12 to 18. No sum
    reads a percent.
    """

    def total(check: str, name: str, *added: str, less: tuple[str, ...] = ()) -> ColumnSum:
        plus = Plus(Keys(tuple(line(each) for each in added)))
        minus = Minus(Keys(tuple(line(each) for each in less)))
        return ColumnSum(check, line(name), (plus, minus) if less else (plus,), _MONEY)

    before_transfers = ("subtotal_employee_compensation", *_OBLIGATIONS)
    early = (
        total("own_and_governments", "subtotal_before_other_funds", *_OWN),
        total("before_transfers", "subtotal_before_payments_to_other_funds", *before_transfers),
    )
    checks = (
        *(early if fiscal_year_of(period.end) <= _LAST_SUBTOTALS else ()),
        total("total_revenue", "total_revenue", *_OWN, "revenue_from_other_funds"),
        total(
            "revenue_and_other_sources",
            "total_revenue_and_other_sources",
            "total_revenue",
            "other_sources",
        ),
        total("employee_compensation", "subtotal_employee_compensation", *_COMPENSATION),
        total("total_obligations", "total_obligations", *before_transfers, *_TRANSFERS),
        total(
            "operating_surplus",
            "operating_surplus",
            "total_revenue_and_other_sources",
            less=("total_obligations",),
        ),
        total("net_adjustments", "subtotal_net_adjustments", *_ADJUSTMENTS),
        total(
            "adjusted_fund_balance",
            "adjusted_fund_balance_prior_june_30",
            "fund_balance_prior_june_30",
            "subtotal_net_adjustments",
        ),
        total(
            "closing_fund_balance",
            "fund_balance_june_30",
            "operating_surplus",
            "adjusted_fund_balance_prior_june_30",
            "residual_equity_transfer",
        ),
        RowDifference("increase", "budget", "current_estimate", "increase"),
    )
    declared = declare(TABLE, tolerance=EXACT)
    for check in checks:
        declared = declared.add(check)
    return declared


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read one table from each page titled Summary of Operating Budget, keyed by its fund.

    The number that a line's schedule prints beside it is kept as text, and the letters beside the
    fund are not read, since IL to IO each name two to five funds (BIB-Q14, BIB-Q16).

    Returns
    -------
    ParseResult
        `Parsed` with the tables and their cuts in page order, every finding, sorted, and the ids
        of the records used. `Failed` when a page names no fund (`statement_fund`), when two pages
        name one, a BLOCK ``several_runs``, when a page's cut stops, or when its assembly builds
        no table.
    """
    schema = ctx.schema(TABLE)
    pages, declared = statement_pages(doc, ctx, TABLE, TITLE)
    layout = Layout(TABLE, ERAS, statement_body(schema.drop, r"\d{1,2}"), number_lanes(pages))
    tables: list[Table] = []
    cuts: list[CutPages] = []
    findings: list[Finding] = []
    used = set(declared)
    for page in pages:
        place = StatementPage(TABLE, ctx, page.number)
        fund, corrected = _fund(page, place)
        if isinstance(fund, Finding):
            return Failed((fund,))
        table = TableId(TABLE, ((FUND, fund),))
        if table in [each.id for each in tables]:
            message = f"an earlier page prints the statement of {fund}"
            return Failed((place.block("several_runs", message),))
        lines, dropped = drop_noted_lines(page.lines, ctx.notes, page.number)
        cut = cut_pages(layout, (replace(page, lines=lines),), ctx.period.end)
        if isinstance(cut, Finding):
            return Failed((cut,))
        matched = match_rows(cut.raws, schema)
        built = assemble(table, cut, matched.rows, ctx.cell_records)
        misprinted, noted = caption_findings(place, cut.pages[0].binding)
        findings += (
            *cut.findings,
            *misprinted,
            *matched.findings,
            *built.findings,
            *stray_findings(cut.raws),
        )
        if built.table is None:
            return Failed(tuple(sorted(findings)))
        blanks, excused = blank_cells(built.table, ctx.notes)
        findings += blanks
        used |= built.used | corrected | dropped | noted | excused
        tables.append(built.table)
        cuts.append(cut)
    return Parsed(tuple(tables), tuple(cuts), tuple(sorted(findings)), frozenset(used))


def _fund(page: PageLines, place: StatementPage) -> tuple[str | Finding, frozenset[str]]:
    """Return the fund that a page's banner names, under FUND NO. (BIB-Q14), and the note used."""
    banner = _BANNER.search(lines_text(page.lines))
    if banner is None:
        return place.block("unknown_fund", "it prints no fund under FUND NO."), frozenset()
    return statement_fund(place, banner["fund"], banner["code"])
