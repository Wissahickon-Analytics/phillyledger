"""The supplemental report's Statement of Net Revenue by Major Source, Schedule I-D-1.

The General Fund's revenue by category, its taxes by kind and its other revenue by source, on one
page and with no department. Four reports print Schedule I-D-6 too, the one source of the Budget
Stabilization Reserve (page 33 of FY2020 and of FY2023 to FY2025).
"""

from datetime import date

from checkedtables.checks.dsl import CheckSet
from checkedtables.columns import Era
from checkedtables.grammar import AllSlots, RowGrammar, RowRule, Values, read_grammar
from checkedtables.table import Finding, RowKey, RowKind
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.tables.supp_columns import (
    NAMED_BUDGETS,
    REVENUE_SIGNATURE,
    revenue_checks,
    revenue_columns,
    revenue_measures,
    revenue_years,
)
from datadesk.core.tables.supp_common import (
    CATEGORY,
    ReadStatement,
    Statement,
    StatementLayout,
    StatementTable,
    cut_statement,
    join_labels,
    keyed_by_category,
    read_statements,
    statement_body,
    statement_id,
    statement_table,
)

TABLE = "supplemental_revenues_by_source"
SCHEDULES = r"I-D-[16]"
ERAS = (
    Era(
        "by_source",
        (r"Original", *REVENUE_SIGNATURE),
        revenue_columns(NAMED_BUDGETS, r"Percent of Final Budget Collected"),
        (date(2002, 7, 1), None),
    ),
)
TOTAL = RowKey.of(line="total_net_revenue")
_HEADING, _ITEM, _SUBTOTAL = RowKind.HEADING, RowKind.ITEM, RowKind.SUBTOTAL
_ABSENT, _PRESENT = Values.ABSENT, Values.PRESENT
_LINE_TOTAL = (("line", "total"),)
# "Wage & Earnings:" stands over one tax, "Wage & Earnings Taxes:", as "General Property Taxes:"
# stands over "Real Estate Tax:".
_TAX_GROUPS = r"General Property Taxes|Wage & Earnings|Business Taxes|Other Taxes"
_TAXES = r"Real Estate Tax|Wage & Earnings? Taxes|Business Privilege Tax(?:es)?|Net Profits Tax"
_GOVERNMENTS = r"United States Government|Commonwealth of Pennsylvania"
_UPPER = r"Fines, Forfeits, Penalties, Confiscated|Total Locally Generated|Total Revenue from"


def _opens(slot: str, pattern: str, within: str | None = None) -> RowRule:
    return RowRule(slot, _HEADING, rf"(?:{pattern}):$", _ABSENT, within=within, opens=slot)


def _item(*slots: str, pattern: str = r"(?!Total\b).+") -> RowRule:
    return RowRule("source", _ITEM, pattern, _PRESENT, within=slots[-1], key=(*slots, "label"))


GRAMMAR = RowGrammar(
    TABLE,
    ("category", "tax_group", "tax", "source_group"),
    (
        RowRule(
            "total",
            RowKind.TOTAL,
            r"(?:Totals|Total Net Revenues?)$",
            _PRESENT,
            closes=AllSlots(),
            fixed=TOTAL.parts,
        ),
        RowRule(
            "category_total",
            RowKind.TOTAL,
            rf"Total {CATEGORY}$",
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
        _opens("category", CATEGORY),
        RowRule(
            "category_line", _ITEM, rf"{CATEGORY}$", _PRESENT, opens="category", key=("category",)
        ),
        _opens("tax", _TAXES, within="tax_group"),
        _opens("tax_group", _TAX_GROUPS, within="category"),
        _opens("source_group", _GOVERNMENTS, within="category"),
        _item("category", pattern=r"Other Governmental Units$"),
        # SUPOP-Q116: page 15 of FY2019 and of FY2021 cuts the last word to "Proper".
        RowRule(
            "rentals",
            _ITEM,
            r"Rentals from Leased City ?[-\u2010] ?Owned Proper(?:ties)?$",
            _PRESENT,
            within="category",
            key=("category",),
            fixed=(("label", "rentals from leased city owned properties"),),
        ),
        _item("category", "source_group"),
        _item("category", "tax_group", "tax"),
        _item("category", "tax_group"),
        _item("category"),
    ),
)
measures = revenue_measures


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare what `revenue_checks` does, for every year."""
    return revenue_checks(TABLE)


def _read(statement: Statement) -> Parsed | Failed:
    table = statement_id(statement)
    if isinstance(table, Finding):
        return Failed((table,))
    body = statement_body(statement, r"\(Decrease\)$", r"Totals\b|Total Net Rev", ())
    cut = cut_statement(statement, StatementLayout(ERAS, revenue_years), body)
    if isinstance(cut, Finding):
        return Failed((cut,))
    raws, joined = join_labels(cut.pages.raws, statement, _UPPER)
    matched = read_grammar(raws, GRAMMAR)
    rows = keyed_by_category(matched.rows)
    read = ReadStatement(rows, raws, (*joined, *matched.findings), TOTAL)
    return statement_table(statement, table, cut, read)


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the statement of the General Fund, and the one of its reserve where the report has it.

    Returns
    -------
    ParseResult
        As `read_statements` gives it.
    """
    return read_statements(doc, ctx, StatementTable(TABLE, SCHEDULES, _read))
