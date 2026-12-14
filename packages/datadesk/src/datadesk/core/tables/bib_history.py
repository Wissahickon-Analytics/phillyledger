"""The Budget in Brief's General Fund Obligation History. Whole book in, one Table out.

The table runs 7 to 9 pages in the middle of the book. Each department prints as a block: a
heading with no value, a line for each class of spending that has money, then "Total". The
last row is "Total, General Fund". The books of FY2009 to FY2025 print five columns, FY2026
six and FY2027 seven, told apart by their caption line (BIB-Q32). Every change column prints
"Increase/ (Decrease)" and holds the column on its right less the column on its left (BIB-Q33).

A heading is the registry's department, by its name or by an alias of this table, and a class
line one of the registry's eight classes, so a row's key holds two ids and no printed spelling
(shapes 7 and 11 of ``docs/plans/bib-obligation-history.md``).
"""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from re import compile, escape
from typing import assert_never

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import EXACT, CheckSet, ChildrenSum, Kinds, RowDifference, declare
from checkedtables.columns import ColumnSpec, Era
from checkedtables.grammar import AllSlots, RowGrammar, RowRule, Values, read_grammar
from checkedtables.kinds import ValueKind
from checkedtables.lines import Line, page_lines
from checkedtables.pages import PageRun, find_runs, only_run
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import stray_findings
from checkedtables.table import Finding, RowKind, Severity, TableId
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period, Stage
from datadesk.core.measures import Basis, Derived, MeasureSet, MeasureSpec, Scope, Stated
from datadesk.core.records import blank_cells, declared_run, illegible_pages
from datadesk.core.registry.model import EntityKind, LookupScope
from datadesk.core.registry.resolve import labels_for
from datadesk.core.tables.bib_common import body_rule, join_wrapped_headings, title_band
from datadesk.core.tables.common import link_departments
from datadesk.core.vocab import How, Kind, Version, Window

TABLE = "bib_history"
TITLE = r"General\s+Fund\s+Obligation\s+History"
_GRAND_TOTAL = r"Total,\s+General\s+Fund"


# BIB-Q32, BIB-Q33: each column prints two caption words, and the upper ones in order make the
# caption line that tells a layout. The three changes print one caption and bind left to right.
_CAPTIONS = (
    ("prior_actual", "Actual", "Obligations"),
    ("prior_increase", "Increase/", "(Decrease)"),
    ("prior_adopted", "Adopted", "Obligations"),
    ("estimate_increase", "Increase/", "(Decrease)"),
    ("estimate", "Estimated", "Obligations"),
    ("budget_increase", "Increase/", "(Decrease)"),
    ("budget", "Adopted", "Budget"),
)
_CHANGES = frozenset(column for column, upper, _ in _CAPTIONS if upper == "Increase/")


def _era(name: str, columns: str, expected: tuple[date, date | None]) -> Era:
    """Return the era of the columns that `columns` names, told by their caption line."""
    printed = [caption for caption in _CAPTIONS if caption[0] in columns.split()]
    line = r"\s+".join(escape(upper) for _, upper, _ in printed)
    specs = tuple(
        ColumnSpec(column, rf"{escape(upper)}\s+{escape(lower)}", ValueKind.MONEY)
        for column, upper, lower in printed
    )
    return Era(name, (rf"(?m)^{line}$",), specs, expected)


ERAS = (
    _era(
        "five",
        "prior_actual estimate_increase estimate budget_increase budget",
        (date(2008, 7, 1), date(2025, 6, 30)),
    ),
    _era(
        "six",
        "prior_actual prior_adopted estimate_increase estimate budget_increase budget",
        (date(2025, 7, 1), date(2026, 6, 30)),
    ),
    _era("seven", " ".join(column for column, _, _ in _CAPTIONS), (date(2026, 7, 1), None)),
)

_FY = Window.FISCAL_YEAR


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of an era as the book prints them, each in whole dollars (BIB-Q31).

    The actual is of the fiscal year two before the book's, and the adopted budget and the
    estimate of the year before. The budget is the book's own year, adopted or proposed as the
    book is. Each change is the column on its right less the column on its left, dated as the
    column on its right (decision 28), so the FY2027 book's prior change ends June 30, 2026.

    Raises
    ------
    ValueError
        When the edition has no stage, which no book of the series is.
    """
    match scope.edition.stage:
        case Stage.ADOPTED:
            budget = Version.ADOPTED
        case Stage.PROPOSED:
            budget = Version.PROPOSED
        case Stage.NONE:
            raise ValueError(f"the book {scope.edition.id()} has no stage")
        case _:
            assert_never(scope.edition.stage)
    stated = {
        "prior_actual": Stated(Kind.ACTUAL, _FY, year=-2),
        "prior_adopted": Stated(Kind.BUDGET, _FY, year=-1, version=Version.ADOPTED),
        "estimate": Stated(Kind.PROJECTION, _FY, year=-1),
        "budget": Stated(Kind.BUDGET, _FY, version=budget),
    }
    names = [column.name for column in era.columns]

    def meaning(at: int, name: str) -> Stated | Derived:
        if name in stated:
            return stated[name]
        left, right = names[at - 1], names[at + 1]
        return Derived(How.DIFFERENCE, of=(right, left), dated_by=right)

    return MeasureSet(
        tuple(
            MeasureSpec(name, meaning(at, name), unit="USD", scale=Decimal(1), basis=Basis.FLOW)
            for at, name in enumerate(names)
        )
    )


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the sums and the changes of an era, which hold the same in every book.

    In every column a department's Total is the sum of its class lines, and "Total, General
    Fund" the sum of the departments' Totals. In every row each change is the column on its
    right less the column on its left (BIB-Q33), and the check takes the change column's name.
    The neighbours come from the caption order of all seven columns, never from the era's own
    order, so an era that binds two change columns in each other's place fails its
    differences. The book prints whole dollars, so the tolerance is `EXACT` (BIB-Q31).

    Raises
    ------
    ValueError
        When `era` names no era of the table.
    """
    printed = {column.name for each in ERAS if each.name == era for column in each.columns}
    if not printed:
        raise ValueError(f"the table {TABLE} has no era {era!r}")
    names = [column for column, _, _ in _CAPTIONS if column in printed]
    checks = declare(TABLE, tolerance=EXACT).add(
        ChildrenSum(
            "sections_add_up",
            parents=Kinds((RowKind.SUBTOTAL, RowKind.TOTAL)),
            columns=tuple(names),
        )
    )
    for at, name in enumerate(names):
        if name in _CHANGES:
            left, right = names[at - 1], names[at + 1]
            checks = checks.add(RowDifference(name, minuend=right, subtrahend=left, result=name))
    return checks


_HEADER_WORD = compile(
    r"General|Fund|Obligations?|History|Fiscal|Years?|\d{4}|Actual|Adopted|Estimated"
    r"|Increase/|\(Decrease\)|Budget|Department|Agency"
)


def _starts_body(line: Line) -> bool:
    """Return whether a line holds a word that no line of the title or the captions prints.

    Only a word with a letter or a digit counts, so the title's dash starts no body whatever
    mark Textract reads for it, as "." on page 90 of the FY2011 scan (BIB-Q64).
    """
    return any(
        any(glyph.isalnum() for glyph in word.text) and not _HEADER_WORD.fullmatch(word.text)
        for word in line.words
    )


_LAYOUT = Layout(TABLE, ERAS, body_rule(_starts_body, rf"{_GRAND_TOTAL}\b"))


def _grammar(ctx: ParseContext) -> RowGrammar:
    """Return the rules of the book's rows, with the class spellings of its fiscal year.

    A class line matches one of its class's spellings whole, with values or without, so a
    class that prints no value stays a class line and its cells blank (fact 8). Its key is its
    class and its department. "Debt Service (Sinking Fund)", a heading of FY2009 and FY2010,
    starts with a class's name and is no class line, since the spelling must match whole.
    """
    scope = LookupScope(TABLE, ctx.fiscal_year, ctx.version.sha256)
    spelled = (
        (entity.id, labels_for(ctx.registry, entity.id, scope))
        for entity in ctx.registry.entities
        if entity.kind is EntityKind.CLASS
    )
    classes = tuple(
        RowRule(
            entity,
            RowKind.ITEM,
            f"(?:{'|'.join(escape(text) for text in texts)})$",
            key=("dept",),
            fixed=(("class", entity),),
        )
        for entity, texts in spelled
        if texts
    )
    # BIB-Q20: the grand total closes every slot, so it takes no department.
    grand_total = RowRule(
        "grand_total",
        RowKind.TOTAL,
        f"{_GRAND_TOTAL}$",
        values=Values.PRESENT,
        closes=AllSlots(),
        fixed=(("line", "total_general_fund"),),
    )
    total = RowRule(
        "total",
        RowKind.SUBTOTAL,
        r"Total$",
        values=Values.PRESENT,
        closes=("dept",),
        key=("dept",),
        fixed=(("line", "total"),),
    )
    heading = RowRule("heading", RowKind.HEADING, r".+", values=Values.ABSENT, opens="dept")
    return RowGrammar(TABLE, ("dept",), (grand_total, total, *classes, heading))


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the General Fund Obligation History from the words of a whole book.

    The run is the pages that a `TablePages` record names, or else the one run of pages whose
    band prints the title. A heading that wraps is joined to its next line, and each heading
    resolves to its department in the registry (`link_departments`) without its footnote mark,
    as "Citizens Police Oversight Commission (1)" on page 78 of the FY2026 book (BIB-Q47). A
    value cell that prints no word is BLOCK ``blank_cell`` unless a BLANK_CELL note names it
    (`blank_cells`), and a heading's cells are never blank cells.

    Returns
    -------
    ParseResult
        `Parsed` with the table, its cut, every finding sorted and the ids of the records used.
        `Failed` with the one finding when no run, or more than one, prints the title or when
        the cut stops. `Failed` with every finding, each ``unknown_department`` raised to BLOCK,
        when a heading names no department, since its rows' keys need the id (shape 8), and
        when the assembly builds no table.
    """
    subject = f"{doc.sha256[:8]}:{TABLE}"
    pages = tuple(page_lines(page) for page in doc.pages)
    declared, pages_used = declared_run(ctx.table_pages, TABLE)
    run = declared or only_run(find_runs(pages, title_band(TITLE)), subject)
    match run:
        case PageRun():
            pass
        case Finding():
            return Failed((run,))
        case _:
            assert_never(run)
    taken = run.take(pages)
    positional, notes_used = illegible_pages(ctx.notes, doc.sha256, taken)
    cut = cut_pages(_LAYOUT, taken, ctx.period.end, positional)
    match cut:
        case CutPages():
            pass
        case Finding():
            return Failed((cut,))
        case _:
            assert_never(cut)
    grammar = _grammar(ctx)
    kept = tuple(rule.pattern for rule in grammar.rules if rule.kind is not RowKind.HEADING)
    raws, joined = join_wrapped_headings(cut.raws, kept, subject)
    matched = read_grammar(raws, grammar)
    rows, linked = link_departments(matched.rows, ctx, "dept", TABLE)
    unknown = [finding for finding in linked if finding.code == "unknown_department"]
    built = assemble(TableId(TABLE), cut, rows, ctx.cell_records)
    findings = (
        *cut.findings,
        *joined,
        *matched.findings,
        *(finding for finding in linked if finding not in unknown),
        *(replace(finding, severity=Severity.BLOCK) for finding in unknown),
        *built.findings,
        *stray_findings(raws),
    )
    if unknown or built.table is None:
        return Failed(tuple(sorted(findings)))
    blanks, blanks_used = blank_cells(built.table, ctx.notes)
    used = built.used | notes_used | pages_used | blanks_used
    return Parsed((built.table,), (cut,), tuple(sorted((*findings, *blanks))), used)
