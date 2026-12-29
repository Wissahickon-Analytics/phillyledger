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
    EXACT,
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
from checkedtables.columns import ColumnSpec, Era, Lane, NumberFormat
from checkedtables.kinds import Density, ValueKind
from checkedtables.lines import Line, PageLines, has_values, lines_text, page_lines
from checkedtables.pages import BodyRule, PageRun, find_runs, only_run
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.refs import Box, Sha256
from checkedtables.rows import RowSchema, match_rows, starts_known_row, stray_findings
from checkedtables.table import Finding, RowKey, RowKind, Severity, Table, TableId
from checkedtables.text import normalize_label, split_line_prefix
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import (
    Basis,
    Derived,
    Meaning,
    MeasureSet,
    MeasureSpec,
    RowMeasure,
    Scope,
    Stated,
    scope_for,
)
from datadesk.core.periods import MONTHS, fiscal_period, fiscal_year_of
from datadesk.core.records import blank_cells, declared_run, illegible_pages
from datadesk.core.vocab import How, Kind, Quantity, Version, Window

REVENUE = "qcmr_cash_revenue"
EXPENSE = "qcmr_cash_expense"
LIFECYCLE = "qcmr_cash_lifecycle"
BALANCES = "qcmr_cash_balances"
CLOSING_IS_GENERAL = "closing_is_general"
# Four cells print three decimals, such as 861.974 in FY2021 Q2 (fact 9), and publish as printed.
_AS_PRINTED = NumberFormat(decimals=None)
_MILLIONS = Decimal(1_000_000)
_ROUNDED = PerOperand(Decimal("0.1"))
# The digits of the sideways page number that join a row, as "5 Payroll" in FY2014 Q3 or "-40-
# EXPENSES AND OBLIGATIONS" in the scan of FY2010 Q3, or print on a line of their own (risk 6).
_LINE_NO = r"-?\d{1,2}-?"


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
    r"Mar(?:ch)?\s+31",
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
_SINCE_FY2007 = (date(2006, 7, 1), None)
_LEGACY = (date(2006, 7, 1), date(2010, 6, 30))
# The scans of FY2008 to FY2010 print the expense grid's adjustment as "Mergers", and the old
# repository's OCR of one scan read it as "mergere" (QCASH-Q26).
_MERGERS = r"[Mm]erger[se]"
_OVER = r"\(Over\)"
REVENUE_ERAS = (
    Era(
        "legacy",
        signature=(r"Under", _OVER),
        columns=(
            *_MONTHS,
            _TOTAL,
            _ACCRUED,
            _column("under_over", rf"Under\s+{_OVER}", Density.SPARSE),
            # "(Over)" prints between the budget's caption words, and runs a point into its lane.
            _column("budget", rf"(?:Budget|Current)\s+(?:{_OVER}\s+)?Revenues", Density.SPARSE),
        ),
        expected=_LEGACY,
    ),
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
        excludes=(r"Not\s+Accrued", _OVER),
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
        "with_mergers",
        signature=(_MERGERS,),
        columns=(
            *_MONTHS,
            _TOTAL,
            _column("vouchers_payable", r"V\.\s*P\.", Density.SPARSE),
            _column("encumbrances", r"Encum\W*brances", Density.SPARSE),
            _column("mergers", _MERGERS, Density.SPARSE),
            # "Mergers" prints beside "tions" from FY2009 Q3, and runs a point into its lane.
            _column("budget", r"(?:Budget|Revised)\s+Obliga", Density.SPARSE),
        ),
        expected=_LEGACY,
    ),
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
        excludes=(_MERGERS,),
    ),
)
# The four balance lines print under the expense captions. Under those of FY2008 to FY2010,
# which print Mergers, each line prints a thirteenth value under the page's Total: the year's
# flow, or its opening or closing balance (shape 11 of docs/plans/step-08.md).
LIFECYCLE_ERAS = (
    Era("monthly", _EVERY_MONTH, _MONTHS, _SINCE_FY2007, excludes=(_MERGERS,)),
    Era("with_year", (*_EVERY_MONTH, _MERGERS), (*_MONTHS, _TOTAL), _LEGACY),
)
BALANCE_ERAS = (Era("fund_balances", _EVERY_MONTH, _MONTHS, _SINCE_FY2007),)
_QUANTITIES: MappingProxyType[str, Quantity | None] = MappingProxyType(
    {
        "total": None,
        "accrued": Quantity.ACCRUALS,
        "not_accrued": Quantity.NOT_ACCRUED,
        "vouchers_payable": Quantity.VOUCHERS_PAYABLE,
        "encumbrances": Quantity.ENCUMBRANCES,
        "mergers": Quantity.MERGERS,
    }
)


@dataclass(frozen=True, slots=True)
class Grids:
    """The lines of page 1 that each of its three grids is cut from, top to bottom.

    The scans of FY2008 to FY2010 print the month captions and Total once, over the revenue
    grid, and over the expense grid only the captions of its last columns, as "V.P." and
    "Mergers". There the expense grid and the balance lines also take the page's caption row,
    the line of the revenue captions that prints every month, through Total, ahead of their
    own captions.

    Attributes
    ----------
    revenue : tuple[Line, ...]
        The lines through TOTAL CASH RECEIPTS, the title and the revenue captions among them.
    expense : tuple[Line, ...]
        The lines after TOTAL CASH RECEIPTS through TOTAL DISBURSEMENTS, the expense captions
        first, after the page's caption row where they print no month.
    lifecycle : tuple[Line, ...]
        The expense captions, through EXPENSES AND OBLIGATIONS, then every line under TOTAL
        DISBURSEMENTS, since the four balance lines print under the expense captions.
    """

    revenue: tuple[Line, ...]
    expense: tuple[Line, ...]
    lifecycle: tuple[Line, ...]


_RECEIPTS = compile(r"^TOTAL\s+CASH\s+RECEIPTS\b")
_MONTH_PATTERNS = tuple(compile(caption) for caption in _MONTH_CAPTIONS)


_TOTAL_WORD = compile(r"Total")


def _prints_every_month(line: Line) -> bool:
    """Return whether a line prints the caption of each of the twelve months."""
    return all(pattern.search(line.text) for pattern in _MONTH_PATTERNS)


def _through_total(line: Line) -> Line | None:
    """Return the page's caption row cut after its Total, which the other grids share.

    The revenue captions right of Total, "Accrued", "(Over)" and "Revenues", print over the
    lanes of "V.P.", "Mergers" and "Obligations" too, so the expense grid takes none of them.
    None when the row prints no Total.
    """
    at = next((at for at, word in enumerate(line.words) if _TOTAL_WORD.fullmatch(word.text)), None)
    if at is None:
        return None
    words = line.words[: at + 1]
    return replace(line, words=words, box=Box.around(word.box for word in words))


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
            row = next((line for line in lines[:receipts] if _prints_every_month(line)), None)
            cut = None if row is None else _through_total(row)
            shared = () if cut is None or any(map(_prints_every_month, captions)) else (cut,)
            return Grids(
                lines[: receipts + 1],
                (*shared, *lines[receipts + 1 : disbursements + 1]),
                (*shared, *captions, *lines[disbursements + 1 :]),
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


def _spec(
    column: str, meaning: Meaning, basis: Basis = Basis.FLOW, repeats: str | None = None
) -> MeasureSpec:
    return MeasureSpec(column, meaning, "USD", _MILLIONS, basis, repeats)


def _month(scope: Scope, column: str, basis: Basis) -> MeasureSpec:
    month = int(column[1:])
    return _spec(column, Stated(month_kind(scope, month), Window.MONTH, month=month), basis)


def flow_measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of a revenue or expense grid: dollars received or paid out.

    A month column is the flow of its fiscal month, actual or projected by `month_kind`. Total
    is the fiscal year's cash, and the accrual, voucher, encumbrance and merger columns are what
    the year adds beyond its cash, each actual only when June is. The estimate is the year's
    projection as the budget counts it (``budget_basis``). On the revenue grid page 1 prints it
    as Total plus the accruals, and from FY2017 Q1 plus the amount printed as Not Accrued too
    (F082). On the expense grid it is Total plus vouchers payable and encumbrances.

    The scans of FY2008 to FY2010 print no estimate. They print the budget the year is held to,
    as "Budget Revenues", "Current Revenues", "Budget Obligations" or "Revised Obligations":
    the budget at the edition's date, on the budget's basis. The revenue grid's "Under (Over)"
    is that budget less Total and Accrued, and the expense grid's budget is Total plus vouchers
    payable, encumbrances and Mergers.
    """
    year = month_kind(scope, 12)
    specs = tuple(
        _month(scope, column.name, Basis.FLOW)
        if column.name in MONTH_COLUMNS
        else _spec(column.name, _year_meaning(column.name, year))
        for column in era.columns
    )
    return MeasureSet(specs)


_UNDER_BUDGET = Derived(How.DIFFERENCE, of=("budget", "total", "accrued"))
_ESTIMATE = Stated(Kind.PROJECTION, Window.FISCAL_YEAR, quantity=Quantity.BUDGET_BASIS)
_BUDGET = Stated(
    Kind.BUDGET, Window.FISCAL_YEAR, version=Version.REVISED, quantity=Quantity.BUDGET_BASIS
)


def _year_meaning(column: str, year: Kind) -> Meaning:
    """Describe a column of a grid's year, right of the months, whose kind is `year` if stated."""
    match column:
        case "estimate":
            return _ESTIMATE
        case "budget":
            return _BUDGET
        case "under_over":
            return _UNDER_BUDGET
        case _:
            return Stated(year, Window.FISCAL_YEAR, quantity=_QUANTITIES[column])


_OPENING = RowKey.of(grid="lifecycle", line="opening_balance")
_CLOSING = RowKey.of(grid="lifecycle", line="closing_balance")


def _level(
    scope: Scope, column: str, month: int, year: int, repeats: str | None = None
) -> MeasureSpec:
    """Describe a balance at the end of a fiscal month, `year` fiscal years back."""
    stated = Stated(_kind(scope, month, year), Window.MONTH, year=year, month=month)
    return _spec(column, stated, Basis.POINT, repeats)


def lifecycle_measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the four lines that carry the General Fund's cash from month to month.

    The excess of receipts over disbursements and TRAN are flows of their month. Opening
    Balance and CLOSING BALANCE are levels: a month opens at the level its month before closed
    at, so July opens at the June close of the year before, and a month closes at its own end.

    The scans of FY2008 to FY2010 print the year under Total: the year's flow on the excess and
    TRAN, and on the two balances the year's opening and closing, which are July's opening and
    June's closing printed again. Each of those names the month it repeats (shape 11).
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
    columns = tuple(
        _month(scope, c.name, Basis.FLOW)
        if c.name in MONTH_COLUMNS
        else _spec(c.name, Stated(month_kind(scope, 12), Window.FISCAL_YEAR))
        for c in era.columns
    )
    if "total" in (c.name for c in era.columns):
        rows += (
            RowMeasure(_OPENING.parts, "total", _level(scope, "total", 12, -1, "m01")),
            RowMeasure(_CLOSING.parts, "total", _level(scope, "total", 12, 0, "m12")),
        )
    return MeasureSet(columns, rows)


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
    and the lines above General must print the captions of all twelve months (follow-up 4 of
    pull request 109). Its title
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
            if all(pattern.search(above) for pattern in _MONTH_PATTERNS) and any(
                _FUND_EQUITY.search(_unnumbered(line)) and has_values(line) for line in below
            ):
                return after
    message = f"page {run.last + 1}, after page 1, prints no balance rows under month captions"
    subject = f"{doc_sha256[:8]}:{BALANCES}"
    return Finding(Severity.BLOCK, "balance_page_not_found", subject, message, None, doc_sha256)


# The words before the cutoff: "Projection as of", "Projection as" (FY2022 Q1), "Projections
# through", "Actuals through", "Actual through", "Actual thru" and "Actual as of" (fact 4).
_CUTOFF_LEAD = compile(r"\b(?:Projections?|Actuals?)\s+(?:as\s+(?:of\s+)?|thru\s+|through\s+)")
_CUTOFF_DATE = compile(r"([A-Za-z]+)(?:\s+(\d{1,2}),?)?(?:\s+(\d{4}))?\b")
_TITLE_YEAR = compile(r"(?:FY|GENERAL FUND )(\d{4})(?!\d)")


@dataclass(frozen=True, slots=True)
class UnreadCutoff:
    """A cutoff line whose words name no day, as a scan damages "December" into "Decemher".

    Attributes
    ----------
    text : str
        The line as its words print it.
    """

    text: str


PrintedCutoff = date | UnreadCutoff | None


def printed_cutoff(lines: tuple[Line, ...], fiscal_year: int) -> PrintedCutoff:
    """Return the last day of actual results that a cash page prints, as of the edition's year.

    The text editions print ``Projection as of March 31, 2014``, and FY2022 Q1 drops the
    ``of``. The scans print the month alone, as ``Actual as of September 2007``, ``Actual thru
    October`` and ``Actual through January``, which mean the month's last day, or the day
    without the year, as ``Actual through September 30``. A month or a day printed without its
    year is of the edition's fiscal year, so October of FY2009 is October 2008 (fact 4).

    Returns
    -------
    PrintedCutoff
        The day, or `UnreadCutoff` with the line's words when the words after the lead name no
        month, or a day that no calendar holds, such as "32,". None when no line prints the lead.
    """
    for line in lines:
        if (lead := _CUTOFF_LEAD.search(line.text)) is None:
            continue
        found = _CUTOFF_DATE.match(line.text, lead.end())
        number = MONTHS.get(found.group(1).lower()) if found else None
        if found is None or number is None:
            return UnreadCutoff(line.text)
        day, year = found.group(2), found.group(3)
        calendar_year = int(year) if year else fiscal_year - (1 if number >= 7 else 0)
        last = fiscal_period(Window.MONTH, calendar_year, (number, number)).end
        if day is None:
            return last
        if not 1 <= int(day) <= last.day:
            return UnreadCutoff(line.text)
        return date(calendar_year, number, int(day))
    return None


def _heading_findings(
    page: PageLines, scope: Scope, ctx: ParseContext, table: str
) -> tuple[Finding, ...]:
    """Hold a cash page's title year and printed cutoff to the edition and the table's scope.

    Page 1's title prints ``GENERAL FUND-FY2015``. A title of another fiscal year, or a cutoff
    that is not ``actual_through``, is a BLOCK ``heading_mismatch`` on the page, and so is a page
    that prints no cutoff, or one whose words name no day (`UnreadCutoff`), which a damaged scan
    may print (follow-up 3 of pull request 109).
    """
    subject = f"{ctx.version.sha256[:8]}:{table}"
    cutoff = printed_cutoff(page.lines, ctx.fiscal_year)
    match cutoff:
        case date() if cutoff == scope.actual_through:
            told: tuple[str, ...] = ()
        case date() | None:
            told = (f"page 1 prints the cutoff {cutoff}, and the scope is {scope.actual_through}",)
        case UnreadCutoff():
            told = (f"page 1 prints a cutoff that names no day: {cutoff.text!r}",)
        case _:
            assert_never(cutoff)
    messages = (*_year_findings(page, ctx), *told)
    return tuple(
        Finding(
            Severity.BLOCK, "heading_mismatch", subject, message, page.number, ctx.version.sha256
        )
        for message in messages
    )


def _title_years(page: PageLines) -> frozenset[int]:
    """Return the fiscal years that a cash page's first three lines print as ``FY2015``."""
    return frozenset(int(y) for line in page.lines[:3] for y in _TITLE_YEAR.findall(line.text))


def _year_findings(page: PageLines, ctx: ParseContext) -> tuple[str, ...]:
    """Say so when a cash page's first three lines print another fiscal year than the edition's."""
    years = _title_years(page)
    return () if years == {ctx.fiscal_year} else (f"the title prints FY {sorted(years)}",)


def _page_two_findings(
    page_one: PageLines, page_two: PageLines, ctx: ParseContext
) -> tuple[Finding, ...]:
    """Hold page 2's title year to the edition, and compare its printed cutoff with page 1's.

    Page 1's cutoff dates both pages (a call of ``docs/plans/step-08.md``). Page 2's title of
    another fiscal year is a BLOCK ``heading_mismatch`` on page 2, and a title that prints no
    year is none, since some editions damage or drop page 2's title (QCASH-Q38). A cutoff that
    page 2 prints and that is not page 1's, as May 31, 2013 under page 1's June 30, 2013 in
    FY2013 Q4 (fact 4), is a WARN ``cutoff_differs`` on page 2, which names both (follow-up 14
    of pull request 109). The scans of FY2008 Q1 to FY2011 Q3 print no cutoff on page 2.
    """
    subject = f"{ctx.version.sha256[:8]}:{BALANCES}"
    sha = ctx.version.sha256
    years = _title_years(page_two)
    found = [
        Finding(Severity.BLOCK, "heading_mismatch", subject, message, page_two.number, sha)
        for message in _year_findings(page_two, ctx)
        if years
    ]
    one = printed_cutoff(page_one.lines, ctx.fiscal_year)
    two = printed_cutoff(page_two.lines, ctx.fiscal_year)
    if two is not None and two != one:
        message = f"page 2 prints the cutoff {two}, and page 1 {one}"
        found.append(
            Finding(Severity.WARN, "cutoff_differs", subject, message, page_two.number, sha)
        )
    return tuple(found)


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


def _starts_known(schema: RowSchema) -> Callable[[Line], bool]:
    """Return the test of a grid's first body line: one that opens with a known label."""
    known = starts_known_row(schema)
    return lambda line: known(split_line_prefix(line, _LINE_NO)[1])


def _starts_or_wraps(schema: RowSchema) -> Callable[[Line], bool]:
    """Return the test of the balance lines' first body line, whose label may wrap.

    The scans of FY2008 to FY2011 Q2 print "Excess (Def) of Receipts" on a line of its own,
    with "over Disbursements" and the values on the next (QCASH-Q55). A line with no value
    whose words open a known label starts the body too, and `match_rows` joins the two.
    """
    known = _starts_known(schema)
    labels = tuple(normalize_label(label) for row in schema.rows for label in row.labels if label)

    def starts(line: Line) -> bool:
        text = normalize_label(split_line_prefix(line, _LINE_NO)[1].text)
        wraps = any(label.startswith(f"{text} ") for label in labels)
        return known(line) or (bool(text) and wraps and not has_values(line))

    return starts


_JULY = "July"
_REVISED = "Revised"


def _whole_captions(cut: CutPages) -> CutPages:
    """Return the cut with each caption given the word that its lane leaves off.

    The first lane starts at the left edge of its values, and most grids print "July" left of
    them, so the first month's caption holds "31" alone. Where "July" is the word right before
    that "31" on its line, the caption takes it. The legacy revenue grids of FY2009 print
    "Revised" over the budget's lane, on the line above the "Budget" that its caption starts at.
    Where that line holds "Revised" alone over the lane, the caption takes it. No other caption
    changes.
    """
    page = cut.pages[0]
    lanes = {spec.name: lane for spec, lane in page.binding.columns if lane is not None}
    captions = tuple(
        (name, _whole_caption(name, caption, lanes[name], page.header))
        for name, caption in page.binding.captions
    )
    first = replace(page, binding=replace(page.binding, captions=captions))
    return replace(
        cut, binding=replace(cut.binding, captions=captions), pages=(first, *cut.pages[1:])
    )


def _whole_caption(name: str, caption: str, lane: Lane, header: Sequence[Line]) -> str:
    """Return the caption with the "July" or "Revised" that the page prints before it, if any."""
    opening = caption.split(" ")[0]
    found = [
        (at, index)
        for at, line in enumerate(header)
        for index, word in enumerate(line.words)
        if word.text == opening and word.box.x0 < lane.x1 and word.box.x1 > lane.x0
    ]
    if not found:
        return caption
    at, index = found[-1]
    before = header[at].words[index - 1] if index else None
    if name == "m01" and before is not None and before.text == _JULY and before.box.x1 <= lane.x0:
        return f"{_JULY} {caption}"
    above = header[at - 1].words if at else ()
    over = [word.text for word in above if lane.x0 <= (word.box.x0 + word.box.x1) / 2 <= lane.x1]
    if name == "budget" and over == [_REVISED]:
        return f"{_REVISED} {caption}"
    return caption


def _read(
    ctx: ParseContext,
    table: str,
    eras: tuple[Era, ...],
    start: Callable[[RowSchema], Callable[[Line], bool]],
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
    body = BodyRule(start(schema), stop, schema.drop, _LINE_NO)
    cut = cut_pages(Layout(table, eras, body), (lines,), ctx.period.end, positional)
    match cut:
        case CutPages():
            cut = _whole_captions(cut)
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
    start: Callable[[RowSchema], Callable[[Line], bool]],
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
    result = _read(ctx, table, eras, start, stop, page_one, replace(page_one, lines=pick(grids)))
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
    return _parse_grid(
        doc, ctx, REVENUE, REVENUE_ERAS, lambda grids: grids.revenue, _starts_known, None
    )


def parse_expense(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the expense grid of page 1, from its captions through TOTAL DISBURSEMENTS.

    Returns
    -------
    ParseResult
        As `parse_revenue` gives it.
    """
    return _parse_grid(
        doc, ctx, EXPENSE, EXPENSE_ERAS, lambda grids: grids.expense, _starts_known, None
    )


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
        doc,
        ctx,
        LIFECYCLE,
        LIFECYCLE_ERAS,
        lambda grids: grids.lifecycle,
        _starts_or_wraps,
        _is_closing,
    )


def _is_fund_equity(line: Line) -> bool:
    return bool(_FUND_EQUITY.search(_unnumbered(line)))


def parse_balances(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read page 2, the page after page 1 that `find_balance_page` accepts, through equity.

    Page 1's cutoff dates page 2's months too: page 2 of FY2013 Q4 prints May 31, 2013 where
    page 1 prints June 30 (fact 4), and page 1 decides. Its General line prints the twelve
    closing balances of page 1, June's 434.3 among them, so the two pages are of one month-end.
    A text edition's page 1 is found by its band. A scan's `TablePages` record names both pages,
    page 1 first, since a scan's job reads only the pages its table declares (follow-up 11 of
    pull request 109).

    Returns
    -------
    ParseResult
        As `parse_revenue` gives it, and `Failed` with ``balance_page_not_found`` when the page
        after page 1 prints no balance rows.
    """
    pages = tuple(page_lines(page) for page in doc.pages)
    declared, pages_used = declared_run(ctx.table_pages, BALANCES)
    one = None if declared is None else PageRun(declared.first, declared.first)
    first = _first_page(pages, one, doc.sha256, BALANCES)
    if isinstance(first, Finding):
        return Failed((first,))
    run, page_one = first
    page_two = find_balance_page(pages, run, doc.sha256)
    if isinstance(page_two, Finding):
        return Failed((page_two,))
    result = _read(ctx, BALANCES, BALANCE_ERAS, _starts_known, _is_fund_equity, page_one, page_two)
    if not isinstance(result, Parsed):
        return result
    two = _page_two_findings(page_one, page_two, ctx)
    return replace(
        result, findings=tuple(sorted((*result.findings, *two))), used=result.used | pages_used
    )


def _checks(table: str) -> CheckSet:
    """Return an empty set of a cash table, whose sums allow 0.05 for each printed number."""
    return declare(table, tolerance=_ROUNDED)


def _key(grid: str, line: str) -> RowKey:
    return RowKey.of(grid=grid, line=line)


_BELOW_CURRENT_REVENUE = tuple(
    _key("revenue", line)
    for line in (
        "collection_of_prior_year_revenue",
        "other_fund_balance_adjustments",
        "non_revenue_receipts",
        "non_budget_items",
    )
)
_PRIOR_YEAR_AND_PROVISION = tuple(
    _key("expense", line)
    for line in (
        "prior_year_encumbrances",
        "prior_year_vouchers_payable",
        "provision_for_labor_obligations",
    )
)


def revenue_checks(era: str, period: Period) -> CheckSet:
    """Declare the sums of the revenue grid, each within 0.05 for each printed number (shape 9).

    In every line the twelve months add to Total. In every line that prints an estimate, it is
    Total plus the accrual columns, and Collection of prior year(s) revenue and TOTAL CASH
    RECEIPTS print none. Total Current Revenue adds its lines in every column, and TOTAL CASH
    RECEIPTS adds it and the lines between the two in the months and Total. A line between them
    that prints nothing in a month adds nothing to its total, and one that no reader could read
    stops the sum. The memo lines add into nothing.

    The scans of FY2008 to FY2010 print the budget in place of the estimate. It is Total plus
    Accrued plus Under (Over) in every line above the prior year's collections, and the three
    lines under them, Other Fund Balance Adj., Non-revenue receipts and Non-budget items, add
    into TOTAL CASH RECEIPTS with them.
    """
    (form,) = (candidate for candidate in REVENUE_ERAS if candidate.name == era)
    columns = tuple(column.name for column in form.columns)
    accruals = tuple(
        name for name in ("total", "accrued", "not_accrued", "under_over") if name in columns
    )
    unestimated = (*_BELOW_CURRENT_REVENUE, _key("revenue", "total_cash_receipts"))
    estimate = "budget" if "budget" in columns else "estimate"
    return (
        _checks(REVENUE)
        .add(RowSum("months_add_to_total", total="total", parts=MONTH_COLUMNS))
        .add(
            RowSum(
                f"{estimate}_adds_total_and_accruals",
                total=estimate,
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
            ColumnSum(
                "receipts_add_up",
                total=_key("revenue", "total_cash_receipts"),
                terms=(
                    Plus(Keys((_key("revenue", "total_current_revenue"),))),
                    PlusIfPrinted(Keys(_BELOW_CURRENT_REVENUE)),
                ),
                columns=(*MONTH_COLUMNS, "total"),
            )
        )
    )


def expense_checks(era: str, period: Period) -> CheckSet:
    """Declare the sums of the expense grid, each within 0.05 for each printed number (shape 9).

    In every line the twelve months add to Total. In every line that prints an estimate, it is
    Total plus vouchers payable and encumbrances, and the two prior-year lines, FY2013's
    provision for labor obligations and TOTAL DISBURSEMENTS print none (page 65 of FY2013 Q3).
    Current Year Appropriation adds its classes in every column, and TOTAL DISBURSEMENTS adds
    it, the provision and the two prior-year lines in the months and Total. One of those three
    that prints nothing in a month adds nothing to its total, as Prior Year Vouchers Payable from
    December on in FY2008 Q2 (page 68), and one that no reader could read stops the sum.

    The scans of FY2008 to FY2010 print the budget in place of the estimate. It is Total plus
    vouchers payable, encumbrances and Mergers in every line but Prior Year Vouchers Payable,
    TOTAL DISBURSEMENTS and the line with no label, which is Current Year Appropriation plus
    Prior Year Encumbrances in the voucher and encumbrance columns (risk 3).
    """
    (form,) = (candidate for candidate in EXPENSE_ERAS if candidate.name == era)
    columns = tuple(column.name for column in form.columns)
    legacy = "budget" in columns
    unestimated = tuple(
        _key("expense", line)
        for line in (
            *(() if legacy else ("prior_year_encumbrances", "provision_for_labor_obligations")),
            "prior_year_vouchers_payable",
            "total_disbursements",
        )
    )
    accruals = tuple(
        name for name in ("total", "vouchers_payable", "encumbrances", "mergers") if name in columns
    )
    estimate = "budget" if legacy else "estimate"
    checks = (
        _checks(EXPENSE)
        .add(RowSum("months_add_to_total", total="total", parts=MONTH_COLUMNS))
        .add(
            RowSum(
                f"{estimate}_adds_total_and_accruals",
                total=estimate,
                parts=accruals,
                rows=Except(AllRows(), (*unestimated, _CARRIED)),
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
            ColumnSum(
                "disbursements_add_up",
                total=_key("expense", "total_disbursements"),
                terms=(
                    Plus(Keys((_key("expense", "current_year_appropriation"),))),
                    PlusIfPrinted(Keys(_PRIOR_YEAR_AND_PROVISION)),
                ),
                columns=(*MONTH_COLUMNS, "total"),
            )
        )
    )
    if not legacy:
        return checks
    return checks.add(
        ColumnSum(
            "carried_adds_appropriation_and_prior_year",
            total=_CARRIED,
            terms=(
                Plus(
                    Keys(
                        (
                            _key("expense", "current_year_appropriation"),
                            _key("expense", "prior_year_encumbrances"),
                        )
                    )
                ),
            ),
            columns=("vouchers_payable", "encumbrances"),
        )
    )


_CARRIED = RowKey.of(grid="expense", memo="appropriation_and_prior_year_encumbrances")


def lifecycle_checks(era: str, period: Period) -> CheckSet:
    """Declare the month's balance sum and its carry, each within 0.05 for each number.

    A month's CLOSING BALANCE is its Opening Balance plus the excess of receipts over
    disbursements, plus TRAN where it prints (QCASH-Q43). Each month from August opens at the
    month before's close (fact 8). The carry allows 0.1, under which two numbers of one decimal
    must be equal, since three closing balances print three decimals, as December's 861.974 in
    FY2021 Q2 under January's opening of 862.0 (fact 9).

    The scans of FY2008 to FY2010 print the year under Total. The year's excess and TRANS add
    their months, the year's balance sum holds as a month's does, and the year opens at July's
    opening and closes at June's closing, exactly, since each prints the same number again
    (shape 11).
    """
    table = TableId(LIFECYCLE)
    excess = _key("lifecycle", "excess_of_receipts_over_disbursements")
    tran = _key("lifecycle", "tran")
    yearly = era == "with_year"
    checks = _checks(LIFECYCLE).add(
        ColumnSum(
            "closing_balance_adds_up",
            total=_CLOSING,
            terms=(
                Plus(Keys((_OPENING, excess))),
                PlusIfPrinted(Keys((tran,))),
            ),
            columns=(*MONTH_COLUMNS, "total") if yearly else MONTH_COLUMNS,
        )
    )
    if yearly:
        checks = (
            checks.add(
                RowSum(
                    "months_add_to_total",
                    total="total",
                    parts=MONTH_COLUMNS,
                    rows=Keys((excess, tran)),
                )
            )
            .add(
                RowSum(
                    "year_opens_in_july",
                    total="total",
                    parts=("m01",),
                    rows=Keys((_OPENING,)),
                    tolerance=EXACT,
                )
            )
            .add(
                RowSum(
                    "year_closes_in_june",
                    total="total",
                    parts=("m12",),
                    rows=Keys((_CLOSING,)),
                    tolerance=EXACT,
                )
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
