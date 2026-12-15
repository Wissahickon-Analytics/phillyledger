"""The QCMR positions table, P-1 (design section 5.1). Whole QCMR PDF in, one Table out.

The table prints ten count columns: General, Other and Total under each of three group
captions, then the variance (QPOS-Q01). The captions are written as the archived reports of
FY2022 to FY2026 print them. Each fund column binds by its own caption inside the rule band of
its group (QPOS-Q02). The tenth column prints "MONTH END", "ACTUAL (OVER)" and "UNDER BUDGET"
on three header lines and has no group, so its caption regex starts at "MONTH" to caption the
column with all three.

`measures` describes the columns as QPOS section 2 reads them. Each of the nine fund columns
counts positions at a point in time, in the General fund, in the other funds or in all funds: at
the end of the prior fiscal year, in the year's adopted budget, or at the end of the edition's
quarter. The tenth is the adopted total less the quarter-end total.

The rows are the closed schema of ``datadesk/data/rows/qcmr_positions.toml``, and the registry
spells every department (design section 7.2).
"""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from re import compile
from typing import assert_never

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import (
    EXACT,
    CheckSet,
    ChildrenSum,
    Kinds,
    RowDifference,
    RowSum,
    declare,
)
from checkedtables.columns import ColumnSpec, Era, NumberFormat
from checkedtables.kinds import ValueKind
from checkedtables.lines import Line, page_lines
from checkedtables.pages import BodyRule, PageRun, find_runs, only_run
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import RowSchema, match_rows, starts_known_row, stray_findings
from checkedtables.table import Finding, RowKind, Severity, TableId
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import Basis, Derived, Meaning, MeasureSet, MeasureSpec, Scope, Stated
from datadesk.core.periods import MONTHS
from datadesk.core.records import blank_cells, declared_run, illegible_pages
from datadesk.core.vocab import ALL, Dim, How, Kind, Version, Window

TABLE = "qcmr_positions"
_COUNT = NumberFormat(decimals=0)
_GROUPS = (
    ("prior", r"YEAR\s+END\s+ACTUAL"),
    ("adopted", r"ADOPTED\s+BUDGET"),
    ("actual", r"MONTH\s+END\s+ACTUAL"),
)
_FUNDS = (("general", "General"), ("other", "Other"), ("total", "Total"))
_OVER = r"\(OVER\)"

COLUMNS: tuple[ColumnSpec, ...] = (
    *(
        ColumnSpec(f"{group}_{fund}", caption, ValueKind.COUNT, _COUNT, group=printed)
        for group, printed in _GROUPS
        for fund, caption in _FUNDS
    ),
    ColumnSpec("over_under", rf"MONTH\s+END\s+ACTUAL\s+{_OVER}\s*UNDER", ValueKind.COUNT, _COUNT),
)
_FUND_COLUMNS = tuple(c.name for c in COLUMNS if c.name != "over_under")
_ALL_COLUMNS = tuple(c.name for c in COLUMNS)
ERAS = (
    Era(
        "p1_ten_columns",
        signature=(*(printed for _, printed in _GROUPS), _OVER),
        columns=COLUMNS,
        expected=(date(2007, 7, 1), None),
    ),
)

_FUND_IDS = (("general", "phl_fund_general"), ("other", "phl_fund_other"), ("total", ALL))
_GROUP_MEANINGS = (
    ("prior", Stated(Kind.ACTUAL, Window.FISCAL_YEAR, year=-1)),
    ("adopted", Stated(Kind.BUDGET, Window.FISCAL_YEAR, version=Version.ADOPTED)),
    ("actual", Stated(Kind.ACTUAL, Window.QUARTER)),
)


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the ten columns, which mean the same in every era and scope.

    Each count is a level, so the quarter-end count of a Q4 edition and the prior-year count of
    the next Q1 are one subject. The tenth column is the adopted total less the quarter-end
    total, so a positive value is under budget. It prints under MONTH END ACTUAL, and is dated
    at the quarter end, as `actual_total` is (decision 27).
    """
    by_fund = tuple(
        _count(f"{group}_{fund}", replace(meaning, dims=((Dim.FUND, fund_id),)))
        for group, meaning in _GROUP_MEANINGS
        for fund, fund_id in _FUND_IDS
    )
    variance = _count(
        "over_under",
        Derived(How.DIFFERENCE, of=("adopted_total", "actual_total"), dated_by="actual_total"),
    )
    return MeasureSet((*by_fund, variance))


def _count(column: str, meaning: Meaning) -> MeasureSpec:
    return MeasureSpec(column, meaning, unit="positions", scale=Decimal(1), basis=Basis.POINT)


# "23 Civilian" and "I Uniform" on the scans (QPOS-Q08), and the two digits of the sideways
# page number that join a row in FY2022 Q1 to FY2023 Q3 (QPOS-Q10). On the scans OCR reads
# that page number in its dashes, as "-23-", once as "- 1 2 -", and once reads its top dash a
# second time, as a lone "-" on the line of Finance (FY2012 Q4 page 39, QPOS-Q10).
_LINE_NO = r"(?:\d{1,2}|I|-|-(?: ?\d){1,2} ?-)"
_COUNT_WORD = compile(r"\(?\d[\d,]*\)?")


def _layout(schema: RowSchema) -> Layout:
    """Return how `parse` cuts the pages of one edition, whose rows `schema` holds.

    The body starts at the first line that opens with a label of the schema or ends with a
    count for each column. It stops at TOTAL ALL FUNDS. The schema's ``drop`` makes the
    footnotes and the notice under the rows of the first grid page furniture, and a line of
    line number words alone, such as the page number at the foot, is furniture too.

    Parameters
    ----------
    schema : RowSchema
        The positions rows of the edition, from `schema_for`.
    """
    known = starts_known_row(schema)

    def starts(line: Line) -> bool:
        return known(line) or _ends_with_counts(line)

    body = BodyRule(start=starts, stop=_is_grand_total, drop=schema.drop, prefix=_LINE_NO)
    return Layout(TABLE, ERAS, body)


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read Table P-1 from the words of a whole QCMR report.

    The run is the pages that a `TablePages` record names, or else the one run of pages whose
    two-line band prints TABLE P-1. A page of the run before the grid that prints no caption of
    the era's signature, such as the commentary page of 16 of the 20 editions of FY2022 to
    FY2026, is a WARN ``commentary_page`` finding and is not cut. Each grid page's title must
    print the edition's period end and fiscal years (`_title_findings`). The rows match the
    edition's schema, and a page of the run that prints the text of a HEADER_ILLEGIBLE note
    that names it binds its columns by position. A value cell that prints no word is BLOCK
    ``blank_cell`` unless a BLANK_CELL note names it (`blank_cells`).

    Returns
    -------
    ParseResult
        `Parsed` with the table, the cut it was assembled from, every finding of the cut, the
        match, the assembly and the strays, sorted, and the ids of the records used. `Failed`
        with the one finding when no run, or more than one, prints the band, or when the cut
        stops, and with every finding when the assembly builds no table.
    """
    schema = ctx.schema(TABLE)
    pages = tuple(page_lines(page) for page in doc.pages)
    declared, pages_used = declared_run(ctx.table_pages, TABLE)
    run = declared or only_run(find_runs(pages, _is_p1), doc.sha256, TABLE)
    match run:
        case PageRun():
            pass
        case Finding():
            return Failed((run,))
        case _:
            assert_never(run)
    taken = run.take(pages)
    positional, notes_used = illegible_pages(ctx.notes, doc.sha256, taken)
    cut = cut_pages(_layout(schema), taken, ctx.period.end, positional)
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
        *cut.findings,
        *_title_findings(cut, ctx, f"{doc.sha256[:8]}:{TABLE}"),
        *matched.findings,
        *built.findings,
        *stray_findings(cut.raws),
    )
    if built.table is None:
        return Failed(tuple(sorted(findings)))
    blanks, blanks_used = blank_cells(built.table, ctx.notes)
    used = built.used | notes_used | pages_used | blanks_used
    return Parsed((built.table,), (cut,), tuple(sorted((*findings, *blanks))), used)


_PERIOD_ENDING = compile(r"PERIOD\s+ENDING\s*(\S.*)")
_FISCAL_YEAR = compile(r"FISCAL\s+YEAR\s+(\d{4})")


def _title_findings(cut: CutPages, ctx: ParseContext, subject: str) -> tuple[Finding, ...]:
    """Hold the title of each grid page to the edition's period end and fiscal years.

    Every grid page of the 50 text editions prints ``FOR THE PERIOD ENDING JUNE 30, 2026`` and
    then ``FISCAL YEAR 2025 FISCAL YEAR 2026``, over the prior-year group and over the adopted
    and quarter-end groups. FY2020 Q2 prints ``ENDINGDECEMBER`` as one word, so no space need
    follow ENDING. A page that prints another date after PERIOD ENDING is a BLOCK
    ``period_mismatch`` finding on that page. A page whose FISCAL YEAR headings are not the
    year before the edition's and then its own is a BLOCK ``heading_mismatch``. A page that
    prints no date, or no heading, gives no finding of its own. When no grid page prints a
    date, a file whose cover confirmed no period at fetch, as a scan's, is a BLOCK
    ``period_unconfirmed`` finding (``docs/plans/step-07.md``, shape 3).
    """
    end = ctx.period.end
    month = next(name for name, number in MONTHS.items() if number == end.month)
    expected = f"{month.upper()} {end.day}, {end.year}"
    years = (ctx.fiscal_year - 1, ctx.fiscal_year)

    def block(code: str, message: str, page: int | None = None) -> Finding:
        return Finding(Severity.BLOCK, code, subject, message, page, ctx.version.sha256)

    findings: list[Finding] = []
    dated = False
    for page in cut.pages:
        texts = [line.text for line in page.header]
        dates = [found[1] for text in texts if (found := _PERIOD_ENDING.search(text))]
        headings = tuple(int(year) for text in texts for year in _FISCAL_YEAR.findall(text))
        if any(date != expected for date in dates):
            message = f"the title prints {', '.join(dates)}, not {expected}"
            findings.append(block("period_mismatch", message, page.number))
        if headings and headings != years:
            message = f"the headings print fiscal years {headings}, not {years}"
            findings.append(block("heading_mismatch", message, page.number))
        dated = dated or bool(dates)
    if not dated and ctx.version.printed_period is None:
        message = "no grid page prints the period end, and the cover confirmed none"
        findings.append(block("period_unconfirmed", message))
    return tuple(findings)


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the six checks of Table P-1, which are the same in every era and edition.

    In every row, General and Other add to Total under each of the three groups, and the
    adopted total less the quarter-end total is the tenth column. Civilian and Uniform add to
    their parent in all ten columns. The rows under TOTAL ALL FUNDS add to it in the nine fund
    columns, and its tenth column is checked by its own row difference alone (QPOS-Q22). A
    count has no rounding, so the tolerance is `EXACT` (QPOS-Q03).
    """
    return (
        declare(TABLE, tolerance=EXACT)
        .add(
            RowSum("fund_split_prior", total="prior_total", parts=("prior_general", "prior_other"))
        )
        .add(
            RowSum(
                "fund_split_adopted",
                total="adopted_total",
                parts=("adopted_general", "adopted_other"),
            )
        )
        .add(
            RowSum(
                "fund_split_actual", total="actual_total", parts=("actual_general", "actual_other")
            )
        )
        .add(
            RowDifference(
                "variance", minuend="adopted_total", subtrahend="actual_total", result="over_under"
            )
        )
        .add(
            ChildrenSum(
                "civilian_plus_uniform", parents=Kinds((RowKind.SUBTOTAL,)), columns=_ALL_COLUMNS
            )
        )
        .add(ChildrenSum("all_funds_total", parents=Kinds((RowKind.TOTAL,)), columns=_FUND_COLUMNS))
    )


_BAND = compile(r"(?<!\S)TABLE\s+P-1(?!\S)")


def _is_p1(band: str) -> bool:
    """Return whether a page's band prints TABLE P-1 in capitals, as whole words.

    FY2015 Q1 to FY2017 Q3 print ``Table P-1`` in mixed case in the band of other pages, such
    as TOTAL LEAVE USAGE ANALYSIS, and a band that prints ``TABLE P-10`` names another table
    (``docs/plans/step-07.md``, fact 9, and F067).
    """
    return _BAND.search(band) is not None


def _is_grand_total(line: Line) -> bool:
    return "TOTAL ALL FUNDS" in line.text.upper()


def _ends_with_counts(line: Line) -> bool:
    """Return whether a line has a word before a count word for each column, as a row has."""
    tail = line.words[-len(COLUMNS) :]
    return len(line.words) > len(COLUMNS) and all(_COUNT_WORD.fullmatch(w.text) for w in tail)
