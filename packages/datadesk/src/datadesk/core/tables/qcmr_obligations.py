"""The QCMR obligations table, O-2: General Fund obligations by department, in whole dollars.

The table prints in two forms, and its captions choose the form, never its quarter (fact 14 of
``docs/plans/step-08.md``). The nine-column form prints the prior year's actual, a YEAR TO
DATE group of target, actual and their difference, then the adopted budget, the target budget,
the current projection and the projection's two differences. The year-end form prints no YEAR
TO DATE group, so six columns. The 50 text editions print it in every Q4, and the scans of Q4
in FY2008 to FY2010 print nine (S8-G). Each "(Over) Under" column is a budget less the
projection or the actual, so a positive value is under budget (QOBL-Q56). A column's caption is
the words printed over its own values, and the projection's two differences add the heading
CURRENT PROJECTION (OVER) UNDER that prints once over both. YEAR TO DATE, FULL YEAR and FISCAL
YEAR print over groups of columns and join no caption.

The rows are the closed schema of ``datadesk/data/rows/qcmr_obligations.toml``. A department,
or a central appropriation that a department administers (QOBL-Q46), is a row of its own whose
entity the registry spells. A component that prints under its department, such as Common Pleas
Court under the First Judicial District, is a breakdown row of its parent, listed with the
years it prints (shape 6). No rule reads a font or an indent, since FY2020 Q3 and Q4 print no
bold (fact 16).
"""

from datetime import date
from decimal import Decimal
from re import compile
from typing import assert_never

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import EXACT, CheckSet, ChildrenSum, Kinds, RowDifference, declare
from checkedtables.columns import ColumnSpec, Era, NumberFormat
from checkedtables.kinds import ValueKind
from checkedtables.lines import Line, page_lines
from checkedtables.pages import BodyRule, PageRun, find_runs, only_run
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import RowSchema, match_rows, starts_known_row, stray_findings
from checkedtables.table import Finding, RowKind, TableId
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import Basis, Derived, Meaning, MeasureSet, MeasureSpec, Scope, Stated
from datadesk.core.records import blank_cells, declared_run, illegible_pages, reread_headers
from datadesk.core.tables.qcmr_common import prints_band, title_findings
from datadesk.core.vocab import How, Kind, Version, Window

TABLE = "qcmr_obligations"
_DOLLARS = NumberFormat(decimals=0)
_YEAR_TO_DATE = r"YEAR\s+TO\s+DATE"


def _column(name: str, caption: str, group: str | None = None) -> ColumnSpec:
    return ColumnSpec(name, caption, ValueKind.MONEY, _DOLLARS, group=group)


# FY2014 prints "FY 13 ACTUAL" and later editions "FY 2015 ACTUAL", or "UNAUDITED ACTUAL" in
# the first two quarters of some years. FY2026 prints the mark "(11)" in the heading over the
# projection's two differences (QOBL-Q48).
_OVER_UNDER = r"CURRENT\s+PROJECTION\s+(?:\(\d+\)\s+)?\(OVER\)\s+UNDER"
# The scan of FY2013 Q3 prints a speck after "FY 12", which OCR reads as a point. On the two pages
# of FY2007 Q4 it reads the "06" of "FY 06" as the letters "os" and "as".
_PRIOR = _column("prior_actual", r"FY\s+(?:\d+\.?|[ao]s)\s+(?:UNAUDITED\s+)?ACTUAL")
_YTD = (
    _column("ytd_target", r"TARGET\s+BUDGET\s+PLAN"),
    _column("ytd_actual", r"ACTUAL"),
    _column("ytd_variance", r"ACTUAL\s+\(OVER\)\s+UNDER\s+TARGET\s+BUDGET"),
)
_FULL_YEAR = (
    # On the scan of FY2010 Q4 the "UNDER" of the year to date's difference runs a point into
    # the lane of the adopted budget.
    _column("adopted", r"ORIGINAL\s+(?:UNDER\s+)?ADOPTED\s+BUDGET"),
    _column("target", r"TARGET\s+BUDGET"),
    _column("projection", r"CURRENT\s+PROJECTION"),
    _column("projection_vs_adopted", r"ADOPTED\s+BUDGET", _OVER_UNDER),
    _column("projection_vs_target", r"TARGET", _OVER_UNDER),
)
ERAS = (
    Era(
        "nine",
        signature=(_YEAR_TO_DATE, r"CURRENT\s+PROJECTION"),
        columns=(_PRIOR, *_YTD, *_FULL_YEAR),
        expected=(date(2006, 7, 1), None),
    ),
    Era(
        "year_end",
        signature=(r"CURRENT\s+PROJECTION",),
        columns=(_PRIOR, *_FULL_YEAR),
        expected=(date(2011, 4, 1), None),
        excludes=(_YEAR_TO_DATE,),
    ),
)
_DIFFERENCES = (
    ("ytd_variance", "ytd_target", "ytd_actual"),
    ("projection_vs_adopted", "adopted", "projection"),
    ("projection_vs_target", "target", "projection"),
)
_MEANINGS: tuple[tuple[str, Meaning], ...] = (
    ("prior_actual", Stated(Kind.ACTUAL, Window.FISCAL_YEAR, year=-1)),
    ("ytd_target", Stated(Kind.BUDGET, Window.FISCAL_YTD, version=Version.TARGET)),
    ("ytd_actual", Stated(Kind.ACTUAL, Window.FISCAL_YTD)),
    ("ytd_variance", Derived(How.DIFFERENCE, of=("ytd_target", "ytd_actual"))),
    ("adopted", Stated(Kind.BUDGET, Window.FISCAL_YEAR, version=Version.ADOPTED)),
    ("target", Stated(Kind.BUDGET, Window.FISCAL_YEAR, version=Version.TARGET)),
    ("projection", Stated(Kind.PROJECTION, Window.FISCAL_YEAR)),
    ("projection_vs_adopted", Derived(How.DIFFERENCE, of=("adopted", "projection"))),
    ("projection_vs_target", Derived(How.DIFFERENCE, of=("target", "projection"))),
)


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of a form, which mean the same in every edition that prints it.

    Each column is a flow of dollars over its window. The prior year's actual is of the year
    before the edition's, the YEAR TO DATE group runs from July 1 to the edition's period end,
    and the target is the budget the City manages to, beside the adopted one. Each difference
    is its budget less the projection or the actual (QOBL-Q56).
    """
    meanings = dict(_MEANINGS)
    return MeasureSet(
        tuple(
            MeasureSpec(column.name, meanings[column.name], "USD", Decimal(1), Basis.FLOW)
            for column in era.columns
        )
    )


# The digits of the sideways page number that join a row, as "3 Office of Property Assessment"
# in FY2020 Q3, or print on a line of their own, as "-8-" under the rows of the scan of FY2012
# Q4, which would seed a lane of its own (risk 6).
_LINE_NO = r"-?\d{1,2}-?"
_DOLLAR_WORD = compile(r"\(?\d[\d,]*\)?")
# The footnotes and the notice under the rows of a page: "(1) Includes Provision for Future
# Labor Obligations", "(1)Managing Director - ..." in FY2026, "*Pension charges will be
# distributed ..." and "^Actual expenditures ..." (QOBL-Q48).
_DROP = (r"^\(\d+\)", r"^\*", r"^\^", r"^NOTE:")


def _layout(schema: RowSchema) -> Layout:
    """Return how `parse` cuts the pages of one edition, whose rows `schema` holds.

    The body starts at the first line that opens with a label of the schema or ends with a
    dollar word for each column of the year-end form, and stops at TOTAL GENERAL FUND.
    """
    known = starts_known_row(schema)

    def starts(line: Line) -> bool:
        return known(line) or _ends_with_dollars(line)

    body = BodyRule(
        start=starts, stop=_is_grand_total, drop=(*_DROP, *schema.drop), prefix=_LINE_NO
    )
    return Layout(TABLE, ERAS, body)


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read Table O-2 from the words of a whole QCMR report.

    The run is the pages that a `TablePages` record names, or else the one run of pages whose
    two-line band prints TABLE O-2. A header word that OCR misread takes the word of its note
    (`reread_headers`). Each page's header chooses its form by its captions, and its title must
    print the edition's period end and years (`title_findings`). The rows match the edition's
    schema. A value cell that prints no word is BLOCK ``blank_cell`` unless a
    BLANK_CELL note names it (`blank_cells`).

    Returns
    -------
    ParseResult
        `Parsed` with the table, the cut it was assembled from, every finding, sorted, and the
        ids of the records used. `Failed` with the one finding when no run, or more than one,
        prints the band, or when the cut stops, and with every finding when the assembly builds
        no table.
    """
    schema = ctx.schema(TABLE)
    pages = tuple(page_lines(page) for page in doc.pages)
    declared, pages_used = declared_run(ctx.table_pages, TABLE)
    run = declared or only_run(find_runs(pages, prints_band("O-2")), doc.sha256, TABLE)
    match run:
        case PageRun():
            pass
        case Finding():
            return Failed((run,))
        case _:
            assert_never(run)
    layout = _layout(schema)
    taken, unproven, reread = reread_headers(ctx.notes, doc.sha256, run.take(pages), layout.body)
    positional, notes_used = illegible_pages(ctx.notes, doc.sha256, taken)
    cut = cut_pages(layout, taken, ctx.period.end, positional)
    match cut:
        case CutPages():
            pass
        case Finding():
            return Failed((cut,))
        case _:
            assert_never(cut)
    matched = match_rows(cut.raws, schema)
    built = assemble(TableId(TABLE), cut, matched.rows, ctx.cell_records)
    findings = (
        *unproven,
        *cut.findings,
        *title_findings(cut, ctx, f"{doc.sha256[:8]}:{TABLE}"),
        *matched.findings,
        *built.findings,
        *stray_findings(cut.raws),
    )
    if built.table is None:
        return Failed(tuple(sorted(findings)))
    blanks, blanks_used = blank_cells(built.table, ctx.notes)
    used = built.used | notes_used | reread | pages_used | blanks_used
    return Parsed((built.table,), (cut,), tuple(sorted((*findings, *blanks))), used)


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the checks of Table O-2, all exact, since every value is whole dollars.

    In every row each printed difference is its budget less the projection or the actual. In
    every column the departments add to TOTAL GENERAL FUND, and the components of a department
    add to it (fact 15). A department with no component in an edition is no parent there, so
    the second sum skips it.
    """
    (form,) = (candidate for candidate in ERAS if candidate.name == era)
    columns = tuple(column.name for column in form.columns)
    checks = declare(TABLE, tolerance=EXACT)
    for result, minuend, subtrahend in _DIFFERENCES:
        if result in columns:
            checks = checks.add(
                RowDifference(result, minuend=minuend, subtrahend=subtrahend, result=result)
            )
    return checks.add(
        ChildrenSum("departments_add_up", parents=Kinds((RowKind.TOTAL,)), columns=columns)
    ).add(ChildrenSum("components_add_up", parents=Kinds((RowKind.ITEM,)), columns=columns))


def _is_grand_total(line: Line) -> bool:
    return "TOTAL GENERAL FUND" in line.text.upper()


def _ends_with_dollars(line: Line) -> bool:
    """Return whether a line has a word before a dollar word for each year-end column."""
    width = len(ERAS[1].columns)
    tail = line.words[-width:]
    return len(line.words) > width and all(_DOLLAR_WORD.fullmatch(w.text) for w in tail)
