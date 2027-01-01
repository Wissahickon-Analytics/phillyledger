"""The supplemental report's Statement of Net Revenue, one table for each fund.

A statement lists a fund's revenue by category: its taxes, its own non-tax revenue, and what other
governments and other funds give it. A tax stands under the group of taxes it is in. Any other
source stands under the department that collects it, or under the fund that gives it, and often
under who sends it, "Federal:", "State:" or "Other Governments:". Two funds of FY2010 print one
line for a department and no source of it (pages 51 and 62), and the General Fund adjusts a category
after its last department (page 23).
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from re import compile
from types import MappingProxyType
from typing import assert_never

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import (
    EXACT,
    CheckSet,
    ChildrenSum,
    Kinds,
    Ratio,
    RowDifference,
    declare,
)
from checkedtables.columns import ColumnSpec, Era, NumberFormat, lanes_from_values
from checkedtables.grammar import AllSlots, RowGrammar, RowRule, Values, read_grammar
from checkedtables.kinds import DashMeaning, Density, PercentSign, ValueKind
from checkedtables.labels import Label
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import KeyedRow, stray_findings
from checkedtables.table import Finding, RowKey, RowKind, Severity, Table
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import Basis, Derived, Meaning, MeasureSet, MeasureSpec, Scope, Stated
from datadesk.core.registry.model import EntityKind, LookupScope, Resolution, Unknown
from datadesk.core.registry.resolve import resolve
from datadesk.core.tables.common import lanes_from_labels, link_sections
from datadesk.core.tables.supp_common import (
    Statement,
    caption_findings,
    split_statements,
    statement_body,
    statement_id,
    statement_lines,
)
from datadesk.core.vocab import How, Kind, Version, Window

TABLE = "supplemental_revenues"
# SUPOP-Q09: I-D-1 is another table, the General Fund's revenue by major source.
SCHEDULES = r"I-(?:D-2|[E-Z]-1)"


def _money(name: str, caption: str) -> ColumnSpec:
    return ColumnSpec(
        name,
        caption,
        ValueKind.MONEY,
        NumberFormat(decimals=2),
        dash=DashMeaning.ZERO,
        density=Density.SPARSE,
    )


# SUPOP-Q57: a caption can reach into the lane to its right, as "Estimate" does on FY2010 page 73
# and "Collected" on page 35.
_BUDGET = r"Fiscal \d{4} (?:Estimate )?Budget(?: Estimate)?"
_ACTUAL = r"Fiscal \d{4} (?:Estimate |Collected )?Actual"


def _columns(original: str, final: str) -> tuple[ColumnSpec, ...]:
    """Return the six columns. The two actuals print one caption, the report's year first."""
    return (
        _money("original", original),
        _money("final", final),
        _money("actual", _ACTUAL),
        ColumnSpec(
            "percent",
            r"Percent of Final Budget Collected",
            ValueKind.PERCENT,
            NumberFormat(decimals=None, percent=PercentSign.OPTIONAL),
            density=Density.SPARSE,
        ),
        _money("prior_actual", _ACTUAL),
        _money("increase", r"Increase \(Decrease\)"),
    )


COLUMNS = _columns(rf"Original {_BUDGET}", rf"Final {_BUDGET}")
_SIGNATURE = (r"Budget", r"Actual", r"Collected", r"\(Decrease\)")
_EXPECTED = (date(2002, 7, 1), None)
# SUPOP-Q53: FY2010 page 82 prints neither "Original" nor "Final" over its two budgets, so they bind
# in print order, the original first as on every other page.
ERAS = (
    Era("net_revenue", (r"Original", *_SIGNATURE), COLUMNS, _EXPECTED),
    Era(
        "net_revenue_unnamed_budgets",
        _SIGNATURE,
        _columns(_BUDGET, _BUDGET),
        _EXPECTED,
        excludes=(r"Original",),
    ),
)
_YEARS_BACK = MappingProxyType({"prior_actual": 1})
_MONEY = tuple(column.name for column in COLUMNS if column.kind is ValueKind.MONEY)

_CATEGORIES = (
    (r"Tax(?:es| Revenues?)", "taxes"),
    (r"Locally Generated Non-Tax Revenues?", "locally_generated_non_tax"),
    (r"Revenues? from Other Governments", "revenue_from_other_governments"),
    (r"Revenues? from (?:Other )?Funds", "revenue_from_other_funds"),
)
# SUPOP-Q54: the taxes that stand under a group of taxes. The indents do not tell them, since page
# 16 prints "Other Taxes:", a group, at the edge of "Net Profits Tax:", a tax of the group above.
_TAXES = r"Real Estate Tax|Business Privilege Taxes|Net Profits Tax"
_TAX_GROUPS = (
    r"General Property Taxes|Wage & Earnings Taxes|Business Taxes|Other Taxes|Hotel Room Rental Tax"
    r"|Tourism and Marketing Tax|Car Rental Tax|Acute Care Hospital Assessment"
)
_SOURCE_GROUPS = r"Federal|State|Other Governments|Licenses and Permits|Other Revenue"
_HEADING, _ITEM, _SUBTOTAL, _TOTAL = (
    RowKind.HEADING,
    RowKind.ITEM,
    RowKind.SUBTOTAL,
    RowKind.TOTAL,
)
_ABSENT, _PRESENT = Values.ABSENT, Values.PRESENT
_BANNER = rf"(?:{'|'.join(printed for printed, _ in _CATEGORIES)}):?$"
_LINE_TOTAL = (("line", "total"),)
_DEPARTMENT_LINE = ("line", "department")
TOTAL = RowKey.of(line="total_net_revenue")


def _opens(slot: str, pattern: str, within: str | None = None) -> RowRule:
    return RowRule(slot, _HEADING, pattern, _ABSENT, within=within, opens=slot)


_RULES = (
    RowRule(
        "total", _TOTAL, r"Total Net Revenues?$", _PRESENT, closes=AllSlots(), fixed=TOTAL.parts
    ),
    RowRule(
        "category_total",
        _TOTAL,
        rf"Total (?:{'|'.join(printed for printed, _ in _CATEGORIES)})$",
        _PRESENT,
        closes=("category",),
        key=("category",),
        fixed=_LINE_TOTAL,
    ),
    RowRule(
        "tax_total",
        _SUBTOTAL,
        rf"Total (?:{_TAXES})$",
        _PRESENT,
        within="tax",
        closes=("tax",),
        key=("category", "tax_group", "tax"),
        fixed=_LINE_TOTAL,
    ),
    RowRule(
        "tax_group_total",
        _SUBTOTAL,
        rf"Total (?:{_TAX_GROUPS})$",
        _PRESENT,
        within="tax_group",
        closes=("tax_group",),
        key=("category", "tax_group"),
        fixed=_LINE_TOTAL,
    ),
    # SUPOP-Q55: FY2010 pages 62 and 69 print three totals with no label. `_unnamed_totals` tells a
    # department's from a category's.
    RowRule(
        "subtotal",
        _SUBTOTAL,
        r"(?:Sub-Total)?$",
        _PRESENT,
        within="department",
        closes=("department",),
        key=("category", "department"),
        fixed=(("line", "subtotal"),),
    ),
    RowRule(
        "unnamed_total",
        _TOTAL,
        r"$",
        _PRESENT,
        closes=("category",),
        key=("category",),
        fixed=_LINE_TOTAL,
    ),
    _opens("category", _BANNER),
    _opens("tax", rf"(?:{_TAXES}):$", within="tax_group"),
    _opens("tax_group", rf"(?:{_TAX_GROUPS}):?$", within="category"),
    _opens("source_group", rf"(?:{_SOURCE_GROUPS}):$", within="department"),
    _opens("source", r"Philadelphia Gas Works:$", within="source_group"),
    _opens("department", r"(?!Total\b|Sub-Total\b).+", within="category"),
    RowRule("adjustments", _ITEM, r"Adjustments$", _PRESENT, key=("category", "label")),
    *(
        RowRule(
            "source_line",
            _ITEM,
            r"(?!Total\b|Sub-Total\b).+",
            _PRESENT,
            within=slots[-1],
            key=("category", *slots, "label"),
        )
        for slots in (
            ("department", "source_group", "source"),
            ("department", "source_group"),
            ("department",),
            ("tax_group", "tax"),
            ("tax_group",),
        )
    ),
    RowRule(
        "department_line",
        _ITEM,
        r"(?!Total\b|Sub-Total\b).+",
        _PRESENT,
        key=("category", "label"),
        fixed=(_DEPARTMENT_LINE,),
    ),
)
_DROP = (r"^Department:$", r"^Fund Source:$")
GRAMMAR = RowGrammar(
    TABLE, ("category", "tax_group", "tax", "department", "source_group", "source"), _RULES, _DROP
)

_FY = Window.FISCAL_YEAR
_MEANINGS: Mapping[str, Meaning] = MappingProxyType(
    {
        "original": Stated(Kind.BUDGET, _FY, version=Version.ADOPTED),
        "final": Stated(Kind.BUDGET, _FY, version=Version.REVISED),
        "actual": Stated(Kind.ACTUAL, _FY),
        "percent": Derived(How.RATIO, of=("actual", "final")),
        "prior_actual": Stated(Kind.ACTUAL, _FY, year=-1),
        "increase": Derived(How.DIFFERENCE, of=("actual", "prior_actual"), dated_by="actual"),
    }
)


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the six columns of a statement, each a flow of a fiscal year.

    Each is in dollars but the percent. The increase is the change of the actual from the year
    before, dated at the later year (decision 28).
    """
    return MeasureSet(
        tuple(
            MeasureSpec(
                column.name,
                _MEANINGS[column.name],
                "percent" if column.kind is ValueKind.PERCENT else "USD",
                Decimal(1),
                Basis.FLOW,
            )
            for column in era.columns
        )
    )


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the sums of a statement and the two relations across each of its rows.

    The sums and the differences are exact and block. The percent is the actual over the final
    budget, and its failures warn, as the old release never checked it. A statement whose every
    percent is a dash blocks unless both of its budgets are zero in every row but a heading that
    prints nothing, as on FY2010 page 73 (decision 73).
    """
    percent = Ratio(
        "percent_collected",
        "actual",
        "final",
        "percent",
        severity=Severity.WARN,
        zero_bases=("original", "final"),
    )
    return (
        declare(TABLE, tolerance=EXACT)
        .add(ChildrenSum("sections_add_up", Kinds((_SUBTOTAL, _TOTAL)), _MONEY))
        .add(RowDifference("increase_is_actual_less_prior", "actual", "prior_actual", "increase"))
        .add(percent)
    )


def _category(row: KeyedRow) -> str:
    return dict(row.key.parts).get("category", "")


def _named_by_id(rows: Sequence[KeyedRow]) -> tuple[KeyedRow, ...]:
    """Key each row by its category's id, and a department's own line by its department.

    A category has more than one banner: "Taxes:" on FY2010 page 16 is "Tax Revenues:" on page 66,
    and "Revenue from Other Funds:" on page 23 is "Revenue from Funds:" on page 82.
    """
    ids = {
        _category(row): entity
        for row in rows
        for printed, entity in _CATEGORIES
        if row.kind is _HEADING and compile(rf"(?i){printed}:?").fullmatch(row.label.text)
    }

    def named(key: RowKey) -> RowKey:
        parts = dict(key.parts)
        if "category" in parts:
            parts["category"] = ids[parts["category"]]
        if _DEPARTMENT_LINE in key.parts:
            del parts["line"]
            parts["department"] = parts.pop("label")
        return RowKey.of(**parts)

    return tuple(
        replace(row, key=named(row.key), parent=row.parent and named(row.parent)) for row in rows
    )


def _unnamed_totals(rows: Sequence[KeyedRow]) -> tuple[KeyedRow, ...]:
    """Make an unnamed total that ends its category the category's, and not the last department's.

    The next row tells them. Over another department it is a department's, as the one of Records is
    on FY2010 page 69. Over the next category or the grand total it is the category's, as the one
    under the six departments of page 62 is.
    """
    settled = list(rows)
    for row, below in zip(rows, (*rows[1:], None), strict=True):
        if row.kind is not _SUBTOTAL or row.label.text:
            continue
        category = _category(row)
        if below is not None and _category(below) == category:
            continue
        total = RowKey.of(category=category, line="total")
        for at, each in enumerate(settled):
            if each.key == row.key:
                settled[at] = replace(each, key=total, kind=_TOTAL)
            elif (
                _category(each) == category
                and each.kind is not _HEADING
                and each.parent in (row.key, row.parent)
            ):
                settled[at] = replace(each, parent=total)
    return tuple(settled)


def _giver(category: str, scope: LookupScope, ctx: ParseContext) -> Callable[[Label], Resolution]:
    """Return how the names over a category's rows resolve, as the Budget in Brief's do.

    Revenue from other funds stands under the fund that gives it, and every other category's under
    the department that collects it. Water is both.
    """
    funds = category == "revenue_from_other_funds"
    kinds = (EntityKind.FUND, EntityKind.DEPARTMENT) if funds else (EntityKind.DEPARTMENT,)

    def find(label: Label) -> Resolution:
        found = (resolve(ctx.registry, kind, label, scope) for kind in kinds)
        return next((each for each in found if not isinstance(each, Unknown)), Unknown(label.text))

    return find


def _linked(
    rows: Sequence[KeyedRow], ctx: ParseContext
) -> tuple[tuple[KeyedRow, ...], tuple[Finding, ...]]:
    """Put an entity in place of each name over a category's rows.

    Each category is linked alone, since FY2010 prints one department under two names in two
    categories: "Auditing" on page 20 is "City Controller" on page 54. A name that no entity has
    is a BLOCK ``unknown_department``, since the keys of its rows need the id.
    """
    scope = LookupScope(TABLE, ctx.fiscal_year, ctx.version.sha256)
    linked: list[KeyedRow] = []
    findings: list[Finding] = []
    for category in dict.fromkeys(map(_category, rows)):
        own = tuple(row for row in rows if _category(row) == category)
        named, found = link_sections(own, "department", scope, _giver(category, scope, ctx))
        linked += named
        findings += (
            replace(each, severity=Severity.BLOCK) if each.code == "unknown_department" else each
            for each in found
        )
    return tuple(linked), tuple(findings)


def _read(statement: Statement) -> Parsed | Failed:
    """Read the table of one statement."""
    ctx = statement.ctx
    table = statement_id(statement)
    if isinstance(table, Finding):
        return Failed((table,))
    body = statement_body(statement, r"\(Decrease\)$", "Total Net Rev", _DROP)
    layout = Layout(
        TABLE, ERAS, body, lambda lines: lanes_from_labels(lines, lanes_from_values(lines))
    )
    cut = cut_pages(layout, statement.pages, ctx.period.end)
    if isinstance(cut, Finding):
        return Failed((cut,))
    raws, joined = statement_lines(cut.raws, statement, _BANNER)
    matched = read_grammar(raws, GRAMMAR)
    rows, linked = _linked(_unnamed_totals(_named_by_id(matched.rows)), ctx)
    built = assemble(table, cut, rows, ctx.cell_records)
    findings = (
        *cut.findings,
        *(
            finding
            for page in cut.pages
            for finding in caption_findings(statement, page.number, page.binding, _YEARS_BACK)
        ),
        *joined,
        *matched.findings,
        *linked,
        *built.findings,
        *stray_findings(raws),
    )
    if built.table is None:
        return Failed(findings)
    if built.table.row(TOTAL) is None:
        message = "no page of the statement prints its grand total"
        findings += (statement.finding("no_grand_total", message, statement.pages[-1].number),)
    return Parsed((built.table,), (cut,), findings, built.used)


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read one table for each fund, which the banner of its pages names (SUPOP-Q06).

    Returns
    -------
    ParseResult
        `Parsed` with the tables and their cuts in page order, every finding, sorted, and the ids
        of the records used. `Failed` when one statement names no fund of the registry, when its
        cut stops, or when its assembly builds no table.
    """
    tables: list[Table] = []
    cuts: list[CutPages] = []
    findings: list[Finding] = []
    statements, used = split_statements(doc, ctx, TABLE, SCHEDULES)
    for statement in statements:
        result = _read(statement)
        findings += result.findings
        match result:
            case Parsed():
                tables += result.tables
                cuts += result.cuts
                used |= result.used
            case Failed():
                return Failed(tuple(sorted(findings)))
            case _:
                assert_never(result)
    return Parsed(tuple(tables), tuple(cuts), tuple(sorted(findings)), used)
