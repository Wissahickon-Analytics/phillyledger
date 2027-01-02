"""The supplemental report's two summaries by fund: Exhibit I-A, net revenues, and Exhibit I-B.

Each lists the General Fund, then the special revenue funds and the enterprise funds with a total
of each, and a total of every operating fund. Exhibit I-B is the activity of the appropriations.
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import date
from types import MappingProxyType

from checkedtables.checks.dsl import CheckSet
from checkedtables.columns import Era
from checkedtables.grammar import AllSlots, RowGrammar, RowRule, Values, read_grammar
from checkedtables.kinds import Pieces
from checkedtables.labels import Label
from checkedtables.pipeline import CutPage
from checkedtables.rows import KeyedRow, RawRow
from checkedtables.table import Finding, RowKey, RowKind, TableId
from checkedtables.text import parse_label
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.registry.model import EntityKind
from datadesk.core.tables import supp_columns
from datadesk.core.tables.supp_columns import NAMED_BUDGETS, REVENUE_SIGNATURE, revenue_columns
from datadesk.core.tables.supp_common import (
    ReadStatement,
    Statement,
    StatementLayout,
    StatementTable,
    cut_statement,
    named_rows,
    read_statements,
    statement_body,
    statement_table,
    with_ids,
    year_findings,
)

REVENUES = "supplemental_summary_revenues"
ACTIVITY = "supplemental_summary_activity"
# SUPOP-Q80: page 11 of FY2025 splits six numbers into pieces.
REVENUE_ERAS = (
    Era(
        "summary_revenues",
        (r"Original", *REVENUE_SIGNATURE),
        revenue_columns(NAMED_BUDGETS, r"Percent Collected", Pieces.JOIN),
        (date(2002, 7, 1), None),
    ),
)
# SUPOP-Q80: page 12 of FY2020 splits one amount.
ACTIVITY_ERAS = supp_columns.activity_eras(Pieces.JOIN)
TOTAL = RowKey.of(line="total_operating_funds")
_ABSENT, _PRESENT = Values.ABSENT, Values.PRESENT
_GROUPS = MappingProxyType(
    {
        "general": "general_fund",
        "special revenue funds": "special_revenue_funds",
        "enterprise funds": "enterprise_funds",
    }
)


def _grammar(table: str) -> RowGrammar:
    """Return the rules of a summary.

    Exhibit I-A of FY2020 alone prints "General" over two lines, "General" and "Budget
    Stabilization Reserve", and their total, "Total General Fund". That total is the fund's line in
    every other report, so it has the key of that line, and the two lines are in a group of their
    own (the plan's "The General Fund of FY2020").
    """
    return RowGrammar(
        table,
        ("fund_group",),
        (
            RowRule(
                "total",
                RowKind.TOTAL,
                r"Total Operating Funds$",
                _PRESENT,
                closes=AllSlots(),
                fixed=TOTAL.parts,
            ),
            RowRule(
                "general_total",
                RowKind.SUBTOTAL,
                r"Total General Fund$",
                _PRESENT,
                within="fund_group",
                closes=("fund_group",),
                fixed=(("fund", "phl_fund_general"),),
            ),
            RowRule(
                "group_total",
                RowKind.SUBTOTAL,
                r"Total (?:Special Revenue|Enterprise) Funds$",
                _PRESENT,
                within="fund_group",
                closes=("fund_group",),
                key=("fund_group",),
                fixed=(("line", "total"),),
            ),
            RowRule(
                "group",
                RowKind.HEADING,
                r"(?:General|(?:Special Revenue|Enterprise) Funds:)$",
                _ABSENT,
                opens="fund_group",
            ),
            RowRule(
                "fund",
                RowKind.ITEM,
                r"(?!Total\b).+",
                _PRESENT,
                within="fund_group",
                key=("fund_group", "label"),
            ),
            RowRule("general", RowKind.ITEM, r"General(?: Fund)?$", _PRESENT, key=("label",)),
        ),
    )


def _fund(row: KeyedRow) -> Label:
    """Return a fund's name without the last word "Fund", which the reports to FY2007 print."""
    words = row.raw.label_words
    return parse_label((), words[:-1] if words[-1].text == "Fund" else words)


def _whole_heading(raw: RawRow) -> RawRow:
    """Put the "1)" of a heading's "(Note 1)" back in its label.

    The first lane starts where the longest name of a fund ends, and on page 12 of FY2011 to FY2014
    the mark of "Special Revenue Funds: (Note 1)" reaches past it.
    """
    if not raw.label_words or raw.label_words[-1].text != "(Note":
        return raw
    mark = (word for _, words in raw.cells for word in words)
    empty = tuple((column, ()) for column, _ in raw.cells)
    return replace(raw, label_words=(*raw.label_words, *mark), cells=empty)


def _reads(
    table: str,
    eras: tuple[Era, ...],
    last_caption: str,
    years: Callable[[Statement, CutPage], tuple[tuple[Finding, ...], frozenset[str]]],
) -> Callable[[Statement], Parsed | Failed]:
    """Return the function that reads a summary of one of the two tables."""
    grammar = _grammar(table)

    def read(statement: Statement) -> Parsed | Failed:
        body = statement_body(statement, last_caption, r"Total Operating Funds\b", ())
        # SUPOP-Q102: the folio's digits stand in the left margin, one on a row of FY2009 page 12.
        cut = cut_statement(statement, StatementLayout(eras, years), replace(body, prefix=r"\d"))
        if isinstance(cut, Finding):
            return Failed((cut,))
        raws = tuple(map(_whole_heading, cut.pages.raws))
        matched = read_grammar(raws, grammar)
        rows, unnamed = named_rows(
            with_ids(matched.rows, "fund_group", _GROUPS), statement, EntityKind.FUND, _fund
        )
        findings = (*matched.findings, *unnamed)
        read_rows = ReadStatement(rows, raws, findings, TOTAL)
        return statement_table(statement, TableId(table), cut, read_rows)

    return read


revenue_measures = supp_columns.revenue_measures
activity_measures = supp_columns.activity_measures


def revenue_checks(era: str, period: Period) -> CheckSet:
    """Declare what `supp_columns.revenue_checks` does, for every year."""
    return supp_columns.revenue_checks(REVENUES)


def activity_checks(era: str, period: Period) -> CheckSet:
    """Declare what `supp_columns.activity_checks` does for the era, for every year."""
    return supp_columns.activity_checks(ACTIVITY, era)


def parse_revenues(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read Exhibit I-A, the net revenues of each fund, as one table of every operating fund.

    Returns
    -------
    ParseResult
        As `read_statements` gives it.
    """
    read = _reads(REVENUES, REVENUE_ERAS, r"\(Decrease\)$", supp_columns.revenue_years)
    return read_statements(doc, ctx, StatementTable(REVENUES, "I-A", read))


def parse_activity(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read Exhibit I-B, the appropriations of each fund and what was spent of them, as one table.

    Returns
    -------
    ParseResult
        As `read_statements` gives it.
    """
    captions = r"Obligations(?: Appropriations Appropriations)?$"
    read = _reads(ACTIVITY, ACTIVITY_ERAS, captions, year_findings)
    return read_statements(doc, ctx, StatementTable(ACTIVITY, "I-B", read))
