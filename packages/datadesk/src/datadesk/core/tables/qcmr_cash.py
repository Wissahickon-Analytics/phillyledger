"""The QCMR cash tables: the grids of page 1, their months, and the balance page.

Page 1 of the General Fund cash flow prints three grids in millions: the receipts of each month
by revenue line, the disbursements of each month by class, and the four lines that carry the
balance from month to month. Page 2 prints the month-end equity of each fund. Each grid is a
table of its own in the dataset ``qcmr_cash`` (shape 3 of ``docs/plans/step-08.md``), and the
three of page 1 share `split_grids`. The captions of a grid print above its first label, so the
expense captions sit under TOTAL CASH RECEIPTS and belong to the expense grid (fact 6).

A grid's captions choose its era, never its year or quarter. The revenue grid prints ``Not
Accrued`` from FY2017 Q1 on (fact 5). Page 1 prints its cutoff, as ``Projection as of March 31,
2014``, and the cutoff decides which months of both pages are actual (fact 4). A month is actual
when it ends on or before the scope's ``actual_through``, which is the period's end unless a
CUTOFF note of the table says otherwise. A printed cutoff that is not ``actual_through`` stops
the edition, so a record must explain each one that differs from the quarter's end.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from itertools import pairwise
from re import compile
from types import MappingProxyType
from typing import assert_never

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import (
    AllRows,
    CellSel,
    CellsEqual,
    CheckSet,
    ChildrenSum,
    ColumnSum,
    Except,
    Keys,
    Kinds,
    PerOperand,
    Plus,
    PlusIfPrinted,
    RowSum,
    declare,
)
from checkedtables.columns import ColumnSpec, Era, NumberFormat
from checkedtables.kinds import Density, ValueKind
from checkedtables.lines import Line, PageLines, has_values, lines_text, page_lines
from checkedtables.pages import BodyRule, PageRun, find_runs, only_run
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.refs import Sha256
from checkedtables.rows import match_rows, starts_known_row, stray_findings
from checkedtables.table import Finding, RowKey, RowKind, Severity, Table, TableId
from checkedtables.text import split_line_prefix
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import (
    Basis,
    MeasureSet,
    MeasureSpec,
    RowMeasure,
    Scope,
    Stated,
    scope_for,
)
from datadesk.core.periods import MONTHS, fiscal_period, fiscal_year_of
from datadesk.core.records import blank_cells, declared_run, illegible_pages
from datadesk.core.vocab import Kind, Quantity, Window

REVENUE = "qcmr_cash_revenue"
EXPENSE = "qcmr_cash_expense"
LIFECYCLE = "qcmr_cash_lifecycle"
BALANCES = "qcmr_cash_balances"
CLOSING_IS_GENERAL = "closing_is_general"
# Four cells print three decimals, such as 861.974 in FY2021 Q2 (fact 9), and publish as printed.
_AS_PRINTED = NumberFormat(decimals=None)
_MILLIONS = Decimal(1_000_000)
_ROUNDED = PerOperand(Decimal("0.1"))
# The digit of the sideways page number that joins a row, as "5 Payroll" in FY2014 Q3, or prints
# on a line of its own (risk 6).
_LINE_NO = r"\d{1,2}"


def _unnumbered(line: Line) -> str:
    """Return a line's text without the margin digits that open it, as "6 TOTAL FUND EQUITY"."""
    return split_line_prefix(line, _LINE_NO)[1].text


def _column(name: str, caption: str, density: Density = Density.DENSE) -> ColumnSpec:
    return ColumnSpec(name, caption, ValueKind.MONEY, _AS_PRINTED, density=density)


# The word July prints left of the first values of most grids, so the lane holds "31" alone.
_MONTH_CAPTIONS = (
    r"(?:July\s+)?31",
    r"Aug\s+31",
    r"Sept\s+30",
    r"Oct\s+31",
    r"Nov\s+30",
    r"Dec\s+31",
    r"Jan\s+31",
    r"Feb\s+2[89]",
    r"March\s+31",
    r"April\s+30",
    r"May\s+31",
    r"June\s+30",
)
_MONTHS = tuple(_column(f"m{n:02d}", c) for n, c in enumerate(_MONTH_CAPTIONS, start=1))
MONTH_COLUMNS = tuple(column.name for column in _MONTHS)
_TOTAL = _column("total", r"Total")
# The accrual columns print a value on some lines alone (fact 12).
_ACCRUED = _column("accrued", r"Accru", Density.SPARSE)
_NOT_ACCRUED = _column("not_accrued", r"Not\s+Accrued", Density.SPARSE)
_EVERY_MONTH = (r"July\s+31", r"June\s+30")
_SINCE_FY2008 = (date(2007, 7, 1), None)
REVENUE_ERAS = (
    Era(
        "middle",
        signature=(r"Accru", r"Revenues"),
        columns=(
            *_MONTHS,
            _TOTAL,
            _ACCRUED,
            _column("estimate", r"Estimated\s+Revenues", Density.SPARSE),
        ),
        expected=(date(2010, 7, 1), date(2016, 6, 30)),
        excludes=(r"Not\s+Accrued",),
    ),
    Era(
        "modern",
        signature=(r"Not\s+Accrued",),
        columns=(
            *_MONTHS,
            _TOTAL,
            _ACCRUED,
            _NOT_ACCRUED,
            _column("estimate", r"Estimated\s+Revenues", Density.SPARSE),
        ),
        expected=(date(2016, 7, 1), None),
    ),
)
EXPENSE_ERAS = (
    Era(
        "no_mergers",
        signature=(r"Vouchers", r"Obligations"),
        columns=(
            *_MONTHS,
            _TOTAL,
            _column("vouchers_payable", r"Vouchers\s+Payable", Density.SPARSE),
            _column("encumbrances", r"Encum\W*brances", Density.SPARSE),
            _column("estimate", r"Estimated\s+Obligations", Density.SPARSE),
        ),
        expected=(date(2010, 7, 1), None),
        excludes=(r"Mergers",),
    ),
)
LIFECYCLE_ERAS = (Era("monthly", _EVERY_MONTH, _MONTHS, _SINCE_FY2008),)
BALANCE_ERAS = (Era("fund_balances", _EVERY_MONTH, _MONTHS, _SINCE_FY2008),)
_QUANTITIES: MappingProxyType[str, Quantity | None] = MappingProxyType(
    {
        "total": None,
        "accrued": Quantity.ACCRUALS,
        "not_accrued": Quantity.NOT_ACCRUED,
        "vouchers_payable": Quantity.VOUCHERS_PAYABLE,
        "encumbrances": Quantity.ENCUMBRANCES,
    }
)


@dataclass(frozen=True, slots=True)
class Grids:
    """The lines of page 1 that each of its three grids is cut from, top to bottom.

    Attributes
    ----------
    revenue : tuple[Line, ...]
        The lines through TOTAL CASH RECEIPTS, the title and the revenue captions among them.
    expense : tuple[Line, ...]
        The lines after TOTAL CASH RECEIPTS through TOTAL DISBURSEMENTS, the expense captions
        first.
    lifecycle : tuple[Line, ...]
        The expense captions, through EXPENSES AND OBLIGATIONS, then every line under TOTAL
        DISBURSEMENTS, since the four balance lines print under the expense captions.
    """

    revenue: tuple[Line, ...]
    expense: tuple[Line, ...]
    lifecycle: tuple[Line, ...]


_RECEIPTS = compile(r"^TOTAL\s+CASH\s+RECEIPTS\b")
_EXPENSES = compile(r"^EXPENSES\s+AND\s+OBLIGATIONS$")
_DISBURSEMENTS = compile(r"^TOTAL\s+DISBURSEMENTS\b")


def split_grids(lines: tuple[Line, ...], doc_sha256: Sha256, table: str) -> Grids | Finding:
    """Cut page 1 at TOTAL CASH RECEIPTS, EXPENSES AND OBLIGATIONS and TOTAL DISBURSEMENTS.

    Returns
    -------
    Grids or Finding
        The three groups of lines, or a BLOCK ``grids_not_found`` finding on `table` when the
        page does not print the three lines in that order. No text edition prints ``E(cid:``
        or ``ANO`` (fact 7), so the words are matched as printed.
    """
    found = [
        next((at for at, line in enumerate(lines) if pattern.search(_unnumbered(line))), None)
        for pattern in (_RECEIPTS, _EXPENSES, _DISBURSEMENTS)
    ]
    match found:
        case [int() as receipts, int() as expenses, int() as disbursements] if (
            receipts < expenses < disbursements
        ):
            captions = lines[receipts + 1 : expenses + 1]
            return Grids(
                lines[: receipts + 1],
                lines[receipts + 1 : disbursements + 1],
                (*captions, *lines[disbursements + 1 :]),
            )
        case _:
            message = "page 1 does not print TOTAL CASH RECEIPTS, EXPENSES AND OBLIGATIONS and "
            message += "TOTAL DISBURSEMENTS in that order"
            subject = f"{doc_sha256[:8]}:{table}"
            return Finding(Severity.BLOCK, "grids_not_found", subject, message, None, doc_sha256)


def month_kind(scope: Scope, month: int) -> Kind:
    """Return ACTUAL when a fiscal month of the edition's year ends by ``actual_through``.

    Every other month is a PROJECTION. Month 1 is July (QCASH-Q41).
    """
    return _kind(scope, month, 0)


def _kind(scope: Scope, month: int, year: int) -> Kind:
    """Return the kind of a month's value, `year` fiscal years back from the edition's."""
    calendar_month = (month + 5) % 12 + 1
    fiscal_year = fiscal_year_of(scope.edition.period.end) + year
    end = fiscal_period(Window.FISCAL_YEAR, fiscal_year, (calendar_month, calendar_month)).end
    return Kind.ACTUAL if end <= scope.actual_through else Kind.PROJECTION


def _spec(column: str, meaning: Stated, basis: Basis = Basis.FLOW) -> MeasureSpec:
    return MeasureSpec(column, meaning, "USD", _MILLIONS, basis)


def _month(scope: Scope, column: str, basis: Basis) -> MeasureSpec:
    month = int(column[1:])
    return _spec(column, Stated(month_kind(scope, month), Window.MONTH, month=month), basis)


def flow_measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of a revenue or expense grid: dollars received or paid out.

    A month column is the flow of its fiscal month, actual or projected by `month_kind`. Total
    is the fiscal year's cash, and the accrual, voucher and encumbrance columns are what the
    year adds beyond its cash, each actual only when June is. The estimate is the year's
    projection as the budget counts it (``budget_basis``). On the revenue grid page 1 prints it
    as Total plus the accruals, and from FY2017 Q1 plus the amount printed as Not Accrued too
    (F082). On the expense grid it is Total plus vouchers payable and encumbrances.
    """
    year = month_kind(scope, 12)
    specs = tuple(
        _month(scope, column.name, Basis.FLOW)
        if column.name in MONTH_COLUMNS
        else _spec(
            column.name,
            Stated(Kind.PROJECTION, Window.FISCAL_YEAR, quantity=Quantity.BUDGET_BASIS)
            if column.name == "estimate"
            else Stated(year, Window.FISCAL_YEAR, quantity=_QUANTITIES[column.name]),
        )
        for column in era.columns
    )
    return MeasureSet(specs)


_OPENING = RowKey.of(grid="lifecycle", line="opening_balance")
_CLOSING = RowKey.of(grid="lifecycle", line="closing_balance")


def _level(scope: Scope, column: str, month: int, year: int) -> MeasureSpec:
    """Describe a balance at the end of a fiscal month, `year` fiscal years back."""
    stated = Stated(_kind(scope, month, year), Window.MONTH, year=year, month=month)
    return _spec(column, stated, Basis.POINT)


def lifecycle_measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the four lines that carry the General Fund's cash from month to month.

    The excess of receipts over disbursements and TRAN are flows of their month. Opening
    Balance and CLOSING BALANCE are levels: a month opens at the level its month before closed
    at, so July opens at the June close of the year before, and a month closes at its own end.
    """
    rows = tuple(
        override
        for month, column in enumerate(MONTH_COLUMNS, start=1)
        for override in (
            RowMeasure(
                _OPENING.parts,
                column,
                _level(scope, column, 12, -1)
                if month == 1
                else _level(scope, column, month - 1, 0),
            ),
            RowMeasure(_CLOSING.parts, column, _level(scope, column, month, 0)),
        )
    )
    return MeasureSet(tuple(_month(scope, c.name, Basis.FLOW) for c in era.columns), rows)


def balance_measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe page 2: each fund's equity at the end of each fiscal month, a level."""
    return MeasureSet(tuple(_month(scope, c.name, Basis.POINT) for c in era.columns))


_CASH_FLOW = compile(r"CASH\s+FLOW\s+PROJECTIONS")
_GENERAL_FUND = compile(r"GENERAL\s+FUND")


def _prints_band(text: str) -> bool:
    """Return whether a page's band names page 1: the cash flow of the General Fund."""
    return bool(_CASH_FLOW.search(text)) and bool(_GENERAL_FUND.search(text))


_GENERAL = compile(r"^General\s")
_FUND_EQUITY = compile(r"^TOTAL\s+FUND\s+EQUITY\b")


def find_balance_page(
    pages: tuple[PageLines, ...], run: PageRun, doc_sha256: Sha256
) -> PageLines | Finding:
    """Return page 2, the page right after page 1's run, found by its rows (QCASH-Q38).

    The page must print a General line with values, then a TOTAL FUND EQUITY line with values,
    and the lines above General must print the captions of the ``fund_balances`` era. Its title
    is never read, so a damaged or missing caption does not lose it. The parse then matches its
    rows to the schema, so a page that lacks one gives ``missing_row``.

    Returns
    -------
    PageLines or Finding
        The page, or a BLOCK ``balance_page_not_found`` finding when the page is missing or
        prints no such rows.
    """
    after = next((page for page in pages if page.number == run.last + 1), None)
    if after is not None:
        lines = after.lines
        general = next(
            (at for at, line in enumerate(lines) if _GENERAL.search(_unnumbered(line))), None
        )
        if general is not None and has_values(lines[general]):
            above = lines_text(lines[:general])
            below = lines[general + 1 :]
            if all(compile(pattern).search(above) for pattern in BALANCE_ERAS[0].signature) and any(
                _FUND_EQUITY.search(_unnumbered(line)) and has_values(line) for line in below
            ):
                return after
    message = f"page {run.last + 1}, after page 1, prints no balance rows under month captions"
    subject = f"{doc_sha256[:8]}:{BALANCES}"
    return Finding(Severity.BLOCK, "balance_page_not_found", subject, message, None, doc_sha256)


_PROJECTION = compile(r"Projection\s+as\s+(?:of\s+)?([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})")
_ACTUAL_THRU = compile(r"Actual\s+thru\s+([A-Z][a-z]+)\s+(\d{4})")
_TITLE_YEAR = compile(r"FY(\d{4})(?!\d)")


def printed_cutoff(lines: tuple[Line, ...]) -> date | None:
    """Return the last day of actual results that page 1 prints, or None when it prints none.

    FY2014 Q3 on print ``Projection as of March 31, 2014``, and FY2022 Q1 drops the ``of``. The
    scans print ``Actual thru December 2008``, the last day of that month (fact 4).
    """
    for line in lines:
        if found := _PROJECTION.search(line.text):
            month, day, year = found.groups()
            return date(int(year), MONTHS[month.lower()], int(day))
        if found := _ACTUAL_THRU.search(line.text):
            month, year = found.groups()
            number = MONTHS[month.lower()]
            return fiscal_period(Window.MONTH, int(year), (number, number)).end
    return None


def _heading_findings(
    page: PageLines, scope: Scope, ctx: ParseContext, table: str
) -> tuple[Finding, ...]:
    """Hold page 1's title year and printed cutoff to the edition and the table's scope.

    The title prints ``GENERAL FUND-FY2015``. A title of another fiscal year, or a cutoff that
    is not ``actual_through``, is a BLOCK ``heading_mismatch`` on page 1, and so is a page that
    prints no cutoff.
    """
    subject = f"{ctx.version.sha256[:8]}:{table}"
    years = {int(y) for line in page.lines[:3] for y in _TITLE_YEAR.findall(line.text)}
    cutoff = printed_cutoff(page.lines)
    messages = (
        *(() if years == {ctx.fiscal_year} else (f"the title prints FY {sorted(years)}",)),
        *(
            ()
            if cutoff == scope.actual_through
            else (f"page 1 prints the cutoff {cutoff}, and the scope is {scope.actual_through}",)
        ),
    )
    return tuple(
        Finding(
            Severity.BLOCK, "heading_mismatch", subject, message, page.number, ctx.version.sha256
        )
        for message in messages
    )


def _first_page(
    pages: tuple[PageLines, ...], declared: PageRun | None, doc_sha256: Sha256, table: str
) -> tuple[PageRun, PageLines] | Finding:
    """Return page 1's run and its first page: the declared run, else the one run of its band."""
    run = declared or only_run(find_runs(pages, _prints_band), doc_sha256, table)
    match run:
        case PageRun():
            taken = run.take(pages)
            if taken:
                return run, taken[0]
            message = f"the file holds no words of pages {run.first} to {run.last}"
            subject = f"{doc_sha256[:8]}:{table}"
            return Finding(Severity.BLOCK, "table_not_found", subject, message, None, doc_sha256)
        case Finding():
            return run
        case _:
            assert_never(run)


def _read(
    ctx: ParseContext,
    table: str,
    eras: tuple[Era, ...],
    stop: Callable[[Line], bool] | None,
    page_one: PageLines,
    lines: PageLines,
) -> ParseResult:
    """Cut a cash table from its lines, match its rows, and hold page 1's headings to its scope.

    The rows match the edition's schema. A cell of a dense column that prints no word is BLOCK
    ``blank_cell`` unless a BLANK_CELL note names it, and a sparse column's blank needs no note.
    A CUTOFF note that sets the scope is used, since the measures read ``actual_through``
    (F081).
    """
    schema = ctx.schema(table)
    sha = ctx.version.sha256
    positional, illegible_used = illegible_pages(ctx.notes, sha, (lines,))
    known = starts_known_row(schema)
    body = BodyRule(
        lambda line: known(split_line_prefix(line, _LINE_NO)[1]), stop, schema.drop, _LINE_NO
    )
    cut = cut_pages(Layout(table, eras, body), (lines,), ctx.period.end, positional)
    match cut:
        case CutPages():
            pass
        case Finding():
            return Failed((cut,))
        case _:
            assert_never(cut)
    matched = match_rows(cut.raws, schema)
    built = assemble(TableId(table), cut, matched.rows, ctx.cell_records)
    findings = (*cut.findings, *matched.findings, *built.findings, *stray_findings(cut.raws))
    if built.table is None:
        return Failed(tuple(sorted(findings)))
    printed = frozenset(column.name for column in built.table.columns if column.printed)
    scope, notes_used = scope_for(ctx.version, TableId(table), printed, ctx.notes)
    blanks, blanks_used = blank_cells(built.table, ctx.notes)
    every = (*findings, *_heading_findings(page_one, scope, ctx, table), *blanks)
    used = built.used | illegible_used | notes_used | blanks_used
    return Parsed((built.table,), (cut,), tuple(sorted(every)), used)


def _parse_grid(
    doc: Document,
    ctx: ParseContext,
    table: str,
    eras: tuple[Era, ...],
    pick: Callable[[Grids], tuple[Line, ...]],
    stop: Callable[[Line], bool] | None,
) -> ParseResult:
    """Read one grid of page 1, whose run a `TablePages` record names or the band finds."""
    pages = tuple(page_lines(page) for page in doc.pages)
    declared, pages_used = declared_run(ctx.table_pages, table)
    first = _first_page(pages, declared, doc.sha256, table)
    if isinstance(first, Finding):
        return Failed((first,))
    _, page_one = first
    grids = split_grids(page_one.lines, doc.sha256, table)
    if isinstance(grids, Finding):
        return Failed((grids,))
    result = _read(ctx, table, eras, stop, page_one, replace(page_one, lines=pick(grids)))
    return replace(result, used=result.used | pages_used) if isinstance(result, Parsed) else result


def parse_revenue(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the revenue grid of page 1, from its captions through TOTAL CASH RECEIPTS.

    Returns
    -------
    ParseResult
        `Parsed` with the table, its cut, every finding, sorted, and the ids of the records
        used. `Failed` with the one finding when no run prints the band, page 1 does not split,
        or the cut stops, and with every finding when the assembly builds no table.
    """
    return _parse_grid(doc, ctx, REVENUE, REVENUE_ERAS, lambda grids: grids.revenue, None)


def parse_expense(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the expense grid of page 1, from its captions through TOTAL DISBURSEMENTS.

    Returns
    -------
    ParseResult
        As `parse_revenue` gives it.
    """
    return _parse_grid(doc, ctx, EXPENSE, EXPENSE_ERAS, lambda grids: grids.expense, None)


def _is_closing(line: Line) -> bool:
    return _unnumbered(line).startswith("CLOSING BALANCE")


def parse_lifecycle(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the four lines under the expense grid, through CLOSING BALANCE.

    The lines below CLOSING BALANCE, such as the page number, are furniture.

    Returns
    -------
    ParseResult
        As `parse_revenue` gives it.
    """
    return _parse_grid(
        doc, ctx, LIFECYCLE, LIFECYCLE_ERAS, lambda grids: grids.lifecycle, _is_closing
    )


def _is_fund_equity(line: Line) -> bool:
    return bool(_FUND_EQUITY.search(_unnumbered(line)))


def parse_balances(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read page 2, the page after page 1 that `find_balance_page` accepts, through equity.

    Page 1's band finds page 1, whose cutoff dates page 2's months too: page 2 of FY2013 Q4
    prints May 31, 2013 where page 1 prints June 30 (fact 4), and page 1 decides. No record
    names page 2's run, so S8-G, which declares the scans' pages, decides how a scan's page 2
    reaches page 1.

    Returns
    -------
    ParseResult
        As `parse_revenue` gives it, and `Failed` with ``balance_page_not_found`` when the page
        after page 1 prints no balance rows.
    """
    pages = tuple(page_lines(page) for page in doc.pages)
    first = _first_page(pages, None, doc.sha256, BALANCES)
    if isinstance(first, Finding):
        return Failed((first,))
    run, page_one = first
    page_two = find_balance_page(pages, run, doc.sha256)
    if isinstance(page_two, Finding):
        return Failed((page_two,))
    return _read(ctx, BALANCES, BALANCE_ERAS, _is_fund_equity, page_one, page_two)


def _checks(table: str) -> CheckSet:
    """Return an empty set of a cash table, whose sums allow 0.05 for each printed number."""
    return declare(table, tolerance=_ROUNDED)


def _key(grid: str, line: str) -> RowKey:
    return RowKey.of(grid=grid, line=line)


def revenue_checks(era: str, period: Period) -> CheckSet:
    """Declare the sums of the revenue grid, each within 0.05 for each printed number (shape 9).

    In every line the twelve months add to Total. In every line that prints an estimate, it is
    Total plus the accrual columns, and Collection of prior year(s) revenue and TOTAL CASH
    RECEIPTS print none. Total Current Revenue adds its lines in every column, and TOTAL CASH
    RECEIPTS adds it and the prior year's collections in the months and Total. The two memo
    lines of the wage tax add into nothing.
    """
    (form,) = (candidate for candidate in REVENUE_ERAS if candidate.name == era)
    columns = tuple(column.name for column in form.columns)
    accruals = tuple(name for name in ("total", "accrued", "not_accrued") if name in columns)
    unestimated = (
        _key("revenue", "collection_of_prior_year_revenue"),
        _key("revenue", "total_cash_receipts"),
    )
    return (
        _checks(REVENUE)
        .add(RowSum("months_add_to_total", total="total", parts=MONTH_COLUMNS))
        .add(
            RowSum(
                "estimate_adds_total_and_accruals",
                total="estimate",
                parts=accruals,
                rows=Except(AllRows(), unestimated),
            )
        )
        .add(
            ChildrenSum(
                "lines_add_up",
                parents=Keys((_key("revenue", "total_current_revenue"),)),
                columns=columns,
            )
        )
        .add(
            ChildrenSum(
                "receipts_add_up",
                parents=Kinds((RowKind.TOTAL,)),
                columns=(*MONTH_COLUMNS, "total"),
            )
        )
    )


def expense_checks(era: str, period: Period) -> CheckSet:
    """Declare the sums of the expense grid, each within 0.05 for each printed number (shape 9).

    In every line the twelve months add to Total. In every line that prints an estimate, it is
    Total plus vouchers payable and encumbrances, and the two prior-year lines and TOTAL
    DISBURSEMENTS print none. Current Year Appropriation adds its classes in every column, and
    TOTAL DISBURSEMENTS adds it and the two prior-year lines in the months and Total.
    """
    (form,) = (candidate for candidate in EXPENSE_ERAS if candidate.name == era)
    columns = tuple(column.name for column in form.columns)
    unestimated = tuple(
        _key("expense", line)
        for line in (
            "prior_year_encumbrances",
            "prior_year_vouchers_payable",
            "total_disbursements",
        )
    )
    accruals = ("total", "vouchers_payable", "encumbrances")
    return (
        _checks(EXPENSE)
        .add(RowSum("months_add_to_total", total="total", parts=MONTH_COLUMNS))
        .add(
            RowSum(
                "estimate_adds_total_and_accruals",
                total="estimate",
                parts=accruals,
                rows=Except(AllRows(), unestimated),
            )
        )
        .add(
            ChildrenSum(
                "classes_add_up",
                parents=Keys((_key("expense", "current_year_appropriation"),)),
                columns=columns,
            )
        )
        .add(
            ChildrenSum(
                "disbursements_add_up",
                parents=Kinds((RowKind.TOTAL,)),
                columns=(*MONTH_COLUMNS, "total"),
            )
        )
    )


def lifecycle_checks(era: str, period: Period) -> CheckSet:
    """Declare the month's balance sum and its carry, each within 0.05 for each number.

    A month's CLOSING BALANCE is its Opening Balance plus the excess of receipts over
    disbursements, plus TRAN where it prints (QCASH-Q43). Each month from August opens at the
    month before's close (fact 8). The carry allows 0.1, under which two numbers of one decimal
    must be equal, since three closing balances print three decimals, as December's 861.974 in
    FY2021 Q2 under January's opening of 862.0 (fact 9).
    """
    table = TableId(LIFECYCLE)
    excess = _key("lifecycle", "excess_of_receipts_over_disbursements")
    checks = _checks(LIFECYCLE).add(
        ColumnSum(
            "closing_balance_adds_up",
            total=_CLOSING,
            terms=(
                Plus(Keys((_OPENING, excess))),
                PlusIfPrinted(Keys((_key("lifecycle", "tran"),))),
            ),
            columns=MONTH_COLUMNS,
        )
    )
    for before, month in pairwise(MONTH_COLUMNS):
        checks = checks.add(
            CellsEqual(
                "opens_at_last_close",
                left=(CellSel(table, _OPENING, month),),
                right=(CellSel(table, _CLOSING, before),),
            )
        )
    return checks


def balance_checks(era: str, period: Period) -> CheckSet:
    """Declare page 2's sums: each total adds its funds in every month, within 0.05 each."""
    return _checks(BALANCES).add(
        ChildrenSum(
            "funds_add_up", parents=Kinds((RowKind.SUBTOTAL, RowKind.TOTAL)), columns=MONTH_COLUMNS
        )
    )


def cross_checks(tables: Sequence[Table]) -> CheckSet:
    """Declare that page 1's CLOSING BALANCE is page 2's General balance in each month, at WARN.

    Both print the General Fund's cash at the month's end, in millions, so the two cells of a
    month agree within 0.05 each (fact 8, design section 8.1). The check is WARN until the owner
    confirms it. The set is empty unless the tables hold both grids, since it reads both.
    """
    checks = declare(CLOSING_IS_GENERAL, tolerance=_ROUNDED)
    if not {LIFECYCLE, BALANCES} <= {table.id.name for table in tables}:
        return checks
    general = _key("balances", "general")
    for month in MONTH_COLUMNS:
        checks = checks.add(
            CellsEqual(
                CLOSING_IS_GENERAL,
                left=(CellSel(TableId(LIFECYCLE), _CLOSING, month),),
                right=(CellSel(TableId(BALANCES), general, month),),
                severity=Severity.WARN,
            )
        )
    return checks
