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
from itertools import takewhile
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
from checkedtables.columns import ColumnSpec, Era, NumberFormat
from checkedtables.grammar import AllSlots, RowGrammar, RowRule, Values, read_grammar
from checkedtables.kinds import DashMeaning, Density, PercentSign, ValueKind
from checkedtables.labels import Label
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import KeyedRow, RawRow, stray_findings
from checkedtables.table import Finding, RowKey, RowKind, Severity, Table
from checkedtables.text import parse_label
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import Basis, Derived, Meaning, MeasureSet, MeasureSpec, Scope, Stated
from datadesk.core.registry.model import EntityKind, LookupScope, Resolution, Resolved, Unknown
from datadesk.core.registry.resolve import resolve
from datadesk.core.tables.common import link_sections, with_rows
from datadesk.core.tables.supp_common import (
    SUB_TOTAL,
    Statement,
    caption_findings,
    listed_as,
    split_statements,
    statement_body,
    statement_id,
    statement_lanes,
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
        # SUPOP-Q85: FY2019 page 65 prints two amounts in whole dollars, and FY2020 page 67 three.
        NumberFormat(decimals=None),
        dash=DashMeaning.ZERO,
        density=Density.SPARSE,
    )


# SUPOP-Q57: a caption can reach into the lane to its right, as "Estimate" does on FY2010 page 73
# and "Collected" on page 35. SUPOP-Q73: FY2014 page 47 prints "Fiscal" with no year, and "Fiscal
# USD)" over the prior actual. SUPOP-Q86: twelve pages of the Hotel Tax and Car Rental Tax funds
# print "FISCAL" there, and five of the Water fund a year alone.
_BUDGET = r"Fiscal(?: \d{4})? (?:Estimate )?Budget(?: Estimate)?"
_ACTUAL = r"(?:(?i:Fiscal)(?: \d{4}| USD\))?|\d{4}) (?:Estimate |Collected )?Actual"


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
_YEARS_BACK = MappingProxyType({"original": 0, "final": 0, "actual": 0, "prior_actual": 1})
_MONEY = tuple(column.name for column in COLUMNS if column.kind is ValueKind.MONEY)

# SUPOP-Q32: FY2021 prints "Non \u2010 Tax".
_HYPHEN = r" ?[-\u2010] ?"
_CATEGORIES = (
    (r"Tax(?:es| Revenues?)", "taxes"),
    (rf"Locally Generated Non{_HYPHEN}Tax Revenues?", "locally_generated_non_tax"),
    (r"Revenues? from Other Governments", "revenue_from_other_governments"),
    (r"Rev(?:enues?)? from (?:Other )?Funds(?: of the City)?", "revenue_from_other_funds"),
)
# SUPOP-Q54: the taxes that stand under a group of taxes. The indents do not tell them, since page
# 16 prints "Other Taxes:", a group, at the edge of "Net Profits Tax:", a tax of the group above.
_TAXES = r"Real Estate Tax|Business Privilege Taxes|Net Profits Tax"
_TAX_GROUPS = (
    r"General Property Taxes|Wage & Earnings Taxes|Business Taxes|Other Taxes|Hotel Room Rental Tax"
    r"|Tourism and Marketing Tax|Hospitality and Promotion Tax|Car Rental Tax"
    r"|Acute Care Hospital Assessment"
)
_SOURCES = r"Philadelphia Gas Works|SEPTA"
_SOURCE_GROUPS = r"Federal|State|Other Governments|Licenses and Permits|Other Revenue"
_HEADING, _ITEM, _SUBTOTAL, _TOTAL = (
    RowKind.HEADING,
    RowKind.ITEM,
    RowKind.SUBTOTAL,
    RowKind.TOTAL,
)
_ABSENT, _PRESENT = Values.ABSENT, Values.PRESENT
_BANNER = rf"(?:{'|'.join(printed for printed, _ in _CATEGORIES)}):?$"
# What is no source: a total, whether it names what it adds up or not.
_NO_TOTAL = rf"(?!Total\b|{SUB_TOTAL.pattern.removeprefix('(?i)')})"
# SUPOP-Q87: the sources that stand under a category and no department. The transfers are the Water
# Residual fund's, as on FY2021 page 83. FY2011 page 52 prints "Federal" and its 31,509.74 after a
# Sub-Total, with no heading.
_CATEGORY_SOURCES = (
    rf"PICA City Accounts$|PICA{_HYPHEN}JP Morgan Settlement$|PICA Excess Interest Earnings$"
    r"|(?:Contributions|Transfer) from .+|Federal$"
)
_LINE_TOTAL = (("line", "total"),)
_DEPARTMENT_LINE = ("line", "department")
# A source starts no further left than its department's heading, by 0.01 of a point at most.
_OUTDENT = 1.0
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
        rf"(?:{SUB_TOTAL.pattern.removeprefix('(?i)')}|$)",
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
    # SUPOP-Q88: FY2019 page 65 prints "Rev from Other Funds" with its one amount on the same line.
    RowRule("category_line", _ITEM, _BANNER, _PRESENT, opens="category", key=("category",)),
    _opens("tax", rf"(?:{_TAXES}):$", within="tax_group"),
    _opens("tax_group", rf"(?:{_TAX_GROUPS}):?$", within="category"),
    _opens("source_group", rf"(?:{_SOURCE_GROUPS})::?$", within="department"),
    _opens("source", rf"(?:{_SOURCES}):$", within="source_group"),
    _opens("department", rf"{_NO_TOTAL}.+", within="category"),
    RowRule("adjustments", _ITEM, r"Adjustments$", _PRESENT, key=("category", "label")),
    *(
        RowRule(
            "source_line",
            _ITEM,
            rf"{_NO_TOTAL}.+",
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
        "category_source",
        _ITEM,
        _CATEGORY_SOURCES,
        _PRESENT,
        within="category",
        key=("category", "label"),
    ),
    RowRule(
        "department_line",
        _ITEM,
        rf"{_NO_TOTAL}.+",
        _PRESENT,
        within="category",
        key=("category", "label"),
        fixed=(_DEPARTMENT_LINE,),
    ),
    # SUPOP-Q92: the Grants Revenue fund of FY2003 to FY2007 prints one line for each department and
    # no category.
    RowRule(
        "agency_line",
        _ITEM,
        rf"{_NO_TOTAL}.+",
        _PRESENT,
        key=("label",),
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
    percent is a dash blocks unless one of two cases holds in every row but a heading that prints
    nothing. Both budgets are zero, as on FY2010 page 73 (decision 73), or the actual is zero and
    both budgets have a value, as on FY2012 page 76 (SUPOP-Q94, decision 74).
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


def _headed(
    raws: Sequence[RawRow], statement: Statement
) -> tuple[tuple[RawRow, ...], tuple[Finding, ...]]:
    """Name a department by its Sub-Total where its heading is missing or another's.

    SUPOP-Q90: FY2018 page 21 opens with "Federal:" and its sources, under no department. Their
    total is "Public Health Sub-Total", and FY2017 page 21 prints the same sources under "Public
    Health:". SUPOP-Q93: FY2018 to FY2022 print "Mayor's Office:" over the sources of "Managing
    Director Sub-Total" on page 20. FY2017 page 20 prints the same amounts under "Managing
    Director:", and FY2023 page 20 under "Managing Director's Office:".

    Returns
    -------
    tuple[tuple[RawRow, ...], tuple[Finding, ...]]
        The lines, each such heading made of the words of its Sub-Total, and a WARN for each:
        ``unprinted_heading`` for one put over the first source, and ``misprinted_heading`` for one
        put in place of another department's.
    """
    lines: list[RawRow] = []
    findings: list[Finding] = []
    first = 0
    heading: int | None = None
    for raw in raws:
        text = _text(raw)
        total = SUB_TOTAL.fullmatch(text) is not None
        name = tuple(takewhile(lambda word: word.text[:3] != "Sub", raw.label_words))
        if total and name:
            over = lines[first if heading is None else heading]
            named = RawRow(over.page, (), name, over.cells, (), raw.bold, over.x0)
            if heading is None:
                lines.insert(
                    first, replace(named, cells=tuple((each, ()) for each, _ in raw.cells))
                )
                message = f"the department of {text!r} prints no heading"
                code = "unprinted_heading"
                findings.append(statement.finding(code, message, over.page, Severity.WARN))
            elif _is_another(named, over, statement.ctx):
                lines[heading] = named
                message = f"{_text(over)!r} stands over the sources of {text!r}"
                code = "misprinted_heading"
                findings.append(statement.finding(code, message, over.page, Severity.WARN))
        lines.append(raw)
        if total or not text or text.startswith("Total ") or _is(_BANNER, text):
            first, heading = len(lines), None
        elif not raw.has_values() and not _is(rf"(?:{_SOURCE_GROUPS}|{_SOURCES})::?$", text):
            heading = len(lines) - 1
    return tuple(lines), tuple(findings)


def _text(raw: RawRow) -> str:
    return parse_label(raw.prefix, raw.label_words).text


def _is_another(total: RawRow, heading: RawRow, ctx: ParseContext) -> bool:
    """Whether a Sub-Total names a department of the registry and its heading names another.

    The two share no word then. "Recreation Sub-Total" under "Recreation & Fairmount Park:" is a
    short form, and so is "MDO Sub-Total", which the registry does not know.
    """
    name, over = (parse_label((), each.label_words) for each in (total, heading))
    scope = LookupScope(TABLE, ctx.fiscal_year, ctx.version.sha256)
    found = resolve(ctx.registry, EntityKind.DEPARTMENT, name, scope)
    return isinstance(found, Resolved) and not {*name.norm.split()} & {*over.norm.split()}


def _is(pattern: str, text: str) -> bool:
    return compile(f"(?i){pattern}").match(text) is not None


def _outdented(rows: Sequence[KeyedRow]) -> tuple[KeyedRow, ...]:
    """Take a line that starts left of the open department's heading out of that department.

    SUPOP-Q88: FY2019 page 65 and FY2020 page 67 print "Dept of Planning & Development" with its one
    amount, 3.4 points left of "City Treasurer:" and under its one source, with no total between.
    """
    headings = {row.key: row.raw for row in rows if row.kind is _HEADING}
    settled: list[KeyedRow] = []
    for row in rows:
        parts = dict(row.key.parts)
        if row.kind is _ITEM and parts.keys() == {"category", "department", "label"}:
            over = headings.get(
                RowKey.of(category=parts["category"], department=parts["department"])
            )
            if over and over.page == row.raw.page and row.raw.x0 < over.x0 - _OUTDENT:
                del parts["department"]
                row = replace(row, key=RowKey.of(**parts, line="department"))
        settled.append(row)
    return tuple(settled)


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
        if {name for name, _ in row.key.parts} == {"category"}
        and compile(rf"(?i){printed}:?").fullmatch(row.label.text)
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
    # SUPOP-Q89: two bars stand in the left margin beside seven lines of FY2017 pages 50 and 51.
    body = replace(body, prefix=r"\|\|")
    layout = Layout(TABLE, ERAS, body, lambda lines: statement_lanes(lines, len(COLUMNS)))
    cut = cut_pages(layout, statement.pages, ctx.period.end)
    if isinstance(cut, Finding):
        return Failed((cut,))
    misprinted: list[Finding] = []
    noted: frozenset[str] = frozenset()
    for page in cut.pages:
        found, excused = caption_findings(statement, page.number, page.binding, _YEARS_BACK)
        misprinted += found
        noted |= excused
    raws, joined = statement_lines(cut.raws, statement, _BANNER)
    raws, headed = _headed(raws, statement)
    matched = read_grammar(raws, GRAMMAR)
    rows, linked = _linked(_unnamed_totals(_named_by_id(_outdented(matched.rows))), ctx)
    joined_cut = with_rows(cut, rows)
    built = assemble(table, joined_cut, rows, ctx.cell_records)
    findings = (
        *cut.findings,
        *misprinted,
        *joined,
        *headed,
        *matched.findings,
        *linked,
        *built.findings,
        *stray_findings(raws),
    )
    if built.table is None:
        return Failed(findings)
    if built.table.row(TOTAL) is None:
        sha = ctx.version.sha256
        subject = f"{sha[:8]}:{TABLE}:{listed_as(built.table, joined_cut)}"
        message = "no page of the statement prints its grand total"
        last = statement.pages[-1].number
        findings += (Finding(Severity.BLOCK, "no_grand_total", subject, message, last, sha),)
    return Parsed((built.table,), (joined_cut,), findings, built.used | noted)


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
    statements, repeated, used = split_statements(doc, ctx, TABLE, SCHEDULES)
    findings = list(repeated)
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
