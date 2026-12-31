"""Wage tax collections by industry, one table to a page, for each window of a monthly report.

A report prints one to four of these tables: its month, the fiscal and the calendar year to date,
and at the end of a quarter the quarter. All have the same 54 rows and nine columns, so a table's
instance is the window that its title names (WAGE-Q19). The other pages hold a chart (WAGE-Q22).

The rows are 22 industries, six of them with sub-industries, the total of the taxpayer database,
and the total of the City's own accounts, FAMIS, a memo row that no sum reads (WAGE-Q40).
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from itertools import pairwise
from re import compile

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import (
    CheckSet,
    ChildrenSum,
    Kinds,
    PerOperand,
    RowDifference,
    declare,
)
from checkedtables.columns import ColumnSpec, Era, Lane, NumberFormat, lanes_from_extents
from checkedtables.kinds import PercentSign, ValueKind
from checkedtables.lines import Line, PageLines, page_lines
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import match_rows, starts_known_row, stray_findings
from checkedtables.table import Finding, RowKind, Severity, Table, TableId
from checkedtables.words import Document, Page, Word
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import DocumentVersion, Period
from datadesk.core.measures import Basis, Derived, Meaning, MeasureSet, MeasureSpec, Scope, Stated
from datadesk.core.periods import fiscal_period, fiscal_year_of
from datadesk.core.records import EditionNote, NoteKind, blank_cells, declared_run
from datadesk.core.tables.common import dedupe_overprint
from datadesk.core.vocab import How, Kind, Window

TABLE = "wage_industry"
_WINDOW = "window"
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_MONTH = rf"\b({'|'.join(_MONTHS)})[a-z]*"
_MONTH_NAME = compile(_MONTH)
_TITLE = compile(r"Table \d: .*Wage Tax by Industry.*?(?=City of Phil\w+ Revenue Department|$)")
_CHART = compile(r"^(Total PICA & City Wage Tax|Top-level Industry Breakdown)-")
_LAST_YEAR = compile(r"(?:20)?(\d\d)$")
# The last caption line ends in the two years of Difference, as "(June 19-18)", and 19-18) reads
# as a value.
_SPAN = compile(r"\d\d ?- ?(Qtr )?\d\d\)?$")
_JOINED = compile(r"(?<=[0-9)])\((?=[A-Z])")
_TAXES = ("local_tax", "local_tax_prior1", "local_tax_prior2", "local_tax_prior3")
_GROWTHS = ("pct_current", "pct_prior1", "pct_prior2")
_ANNUALIZED = r"3-Yr Annualized"


def _tax(name: str) -> ColumnSpec:
    """Return a column of dollars, captioned FYTD 2016, Jun 2019, Mar-21 or Oct-Dec 14."""
    months = rf"{_MONTH}( \d\d)?( ?- ?{_MONTH})?"
    return ColumnSpec(name, rf"(FYTD|CYTD|{months})[ -]?(20)?\d\d", ValueKind.MONEY)


def _percent(name: str, caption: str) -> ColumnSpec:
    return ColumnSpec(name, caption, ValueKind.PERCENT, NumberFormat(None, PercentSign.REQUIRED))


ERAS = (
    Era(
        "nine",
        signature=(_ANNUALIZED,),
        columns=(
            *(_tax(name) for name in _TAXES),
            *(_percent(name, r"20\d\d|Qtr \d\d") for name in _GROWTHS),
            _percent("annualized", _ANNUALIZED),
            ColumnSpec("change", r"Difference", ValueKind.MONEY),
        ),
        expected=(date(2014, 1, 31), None),
    ),
)


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of a table, each of its instance's window.

    The three prior columns are the same window one, two and three years before. Each growth is a
    year's tax over the tax of the year before, dated by the later year. Its own caption may name
    another year: January 2016 prints 2015 over the growth from 2015 to 2016.
    """
    window = Window(scope.table.part(_WINDOW))
    meanings: dict[str, Meaning] = {
        name: Stated(Kind.ACTUAL, window, year=-back) for back, name in enumerate(_TAXES)
    }
    for name, pair in zip(_GROWTHS, pairwise(_TAXES), strict=True):
        meanings[name] = Derived(How.PERCENT_CHANGE, pair, dated_by=pair[0])
    meanings["annualized"] = Derived(
        How.ANNUAL_GROWTH, ("local_tax", "local_tax_prior3"), dated_by="local_tax"
    )
    meanings["change"] = Derived(
        How.DIFFERENCE, ("local_tax", "local_tax_prior1"), dated_by="local_tax"
    )
    return MeasureSet(
        tuple(
            MeasureSpec(
                column.name,
                meanings[column.name],
                "USD" if column.kind is ValueKind.MONEY else "percent",
                Decimal(1),
                Basis.FLOW,
            )
            for column in era.columns
        )
    )


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the sums of a table's dollars, each to the dollar and rounding.

    In each column of tax the sub-industries add to their industry and the industries to the total
    of the taxpayer database. On every row the difference is the tax less the year before's. No
    sum reads a growth, since the kit has no relation for one.
    """
    return (
        declare(TABLE, tolerance=PerOperand(Decimal(1)))
        .add(ChildrenSum("lines_add_up", Kinds((RowKind.SUBTOTAL, RowKind.TOTAL)), _TAXES))
        .add(RowDifference("change", "local_tax", "local_tax_prior1", "change"))
    )


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read one table from each page that prints the table's title.

    Returns
    -------
    ParseResult
        `Parsed` with the tables and their cuts in page order, every finding, sorted, and the ids
        of the records used. A page with neither the title nor a chart's gives a BLOCK
        ``page_unknown``, and a tax captioned with another year than its own a BLOCK
        ``heading_mismatch``. A HEADER_MISPRINT note corrects a tax's caption first (WAGE-Q31).
        `Failed` when `period_kind` gives a finding, a second page prints one window (WAGE-Q29,
        a BLOCK ``several_runs``), a page's cut stops or its assembly builds no table.
    """
    schema = ctx.schema(TABLE)
    layout = Layout(
        TABLE,
        ERAS,
        BodyRule(starts_known_row(schema), None, schema.drop),
        lanes=_lanes,
    )
    tables: list[Table] = []
    cuts: list[CutPages] = []
    findings: list[Finding] = []
    used = set(declared_run(ctx.table_pages, TABLE)[1])
    for page in doc.pages:
        lines = page_lines(_captions_apart(dedupe_overprint(page)))
        title = _title_of(lines)
        if title is None:
            if not lines.lines or not _CHART.search(lines.lines[0].text):
                message = "it prints no title of the table or of a chart"
                findings.append(_block(ctx.version, "page_unknown", message, page.number))
            continue
        cut = cut_pages(layout, (lines,), ctx.period.end)
        if isinstance(cut, Finding):
            return Failed((cut,))
        cut = _head_growths(cut)
        captions, corrected = _tax_captions(cut, ctx.notes)
        kind = period_kind(title, captions[0], ctx.version)
        if isinstance(kind, Finding):
            return Failed((replace(kind, page=page.number),))
        table = TableId(TABLE, ((_WINDOW, kind[0]),))
        if table in [each.id for each in tables]:
            message = f"an earlier page prints the {kind[0]} table"
            return Failed((_block(ctx.version, "several_runs", message, page.number),))
        matched = match_rows(cut.raws, schema)
        built = assemble(table, cut, matched.rows, ctx.cell_records)
        findings += (*matched.findings, *built.findings, *stray_findings(cut.raws))
        if built.table is None:
            return Failed(tuple(sorted(findings)))
        blanks, noted = blank_cells(built.table, ctx.notes)
        last = cut.pages[0].header[-1].text
        findings += (
            *_year_findings(captions, kind, page.number, ctx.version),
            *blanks,
            *(f for f in cut.findings if f.code != "row_in_header" or not _SPAN.search(last)),
        )
        used |= built.used | corrected | noted
        tables.append(built.table)
        cuts.append(cut)
    return Parsed(tuple(tables), tuple(cuts), tuple(sorted(findings)), frozenset(used))


def period_kind(
    title: str, header: str, version: DocumentVersion
) -> tuple[Window, Period] | Finding:
    """Return the window that a table's title names and the days it covers in its edition.

    The number of the table decides nothing: Table 2 is a year to date or a quarter, and nine of
    13 titles that number a quarter give the wrong number (WAGE-Q23, WAGE-Q25). A title that
    names no window and one month is of the month. One that spans months from July is of the
    fiscal year to date where its captions say FYTD, as from December 2021 (WAGE-Q24), and else of
    the quarter: July-September under Jul - Sep 2021.

    Parameters
    ----------
    title : str
        The title, such as ``"Table 2: Wage Tax by Industry- Fiscal Year to Date (July thru
        January)"``.
    header : str
        The caption of the first tax column, such as ``"FYTD 2016"`` or ``"Oct-Dec 2024"``.

    Returns
    -------
    tuple[Window, Period] | Finding
        The window and its period. A BLOCK ``heading_mismatch`` when the first and last month of
        the title are not the period's, or the caption names another window or other months.
    """
    end = version.edition.period.end
    quarter = (end.month - 1) // 3 * 3 + 1
    if "Fiscal Year to Date" in title:
        window = Window.FISCAL_YTD
    elif "Calendar Year to Date" in title:
        window = Window.CALENDAR_YTD
    elif "Quarter" in title:
        window = Window.QUARTER
    elif len(_MONTH_NAME.findall(title)) == 1:
        window = Window.MONTH
    else:
        window = Window.FISCAL_YTD if "FYTD" in header else Window.QUARTER
    year, first, last = {
        Window.MONTH: (end.year, end.month, end.month),
        Window.QUARTER: (end.year, quarter, quarter + 2),
        Window.FISCAL_YTD: (fiscal_year_of(end), 7, end.month),
        Window.CALENDAR_YTD: (end.year, 1, end.month),
    }[window]
    months = _MONTHS[first - 1], _MONTHS[last - 1]
    mark = {Window.FISCAL_YTD: "FYTD", Window.CALENDAR_YTD: "CYTD"}.get(window)
    captioned = _ends(header) == months if mark is None else header.startswith(mark)
    if _ends(title) != months or not captioned:
        message = f"{title!r} over {header!r} is no {window} table of {end:%B %Y}"
        return _block(version, "heading_mismatch", message)
    return window, fiscal_period(window, year, (first, last))


def _captions_apart(page: Page) -> Page:
    """Cut each word that joins two captions, as ``2012(September`` in Table 3 of September 2014.

    That page prints no space between its last three captions. Each part keeps the word's ref with
    a `child` and takes its share of the box by the count of its glyphs, as in `split_numeric_runs`.
    """
    return replace(page, words=tuple(part for word in page.words for part in _parts(word)))


def _parts(word: Word) -> tuple[Word, ...]:
    joined = _JOINED.search(word.text)
    if joined is None:
        return (word,)
    at = joined.start()
    x = word.box.x0 + (word.box.x1 - word.box.x0) * at / len(word.text)
    ends = ((word.text[:at], word.box.x0, x), (word.text[at:], x, word.box.x1))
    return tuple(
        replace(
            word,
            ref=replace(word.ref, child=child),
            text=text,
            box=replace(word.box, x0=x0, x1=x1),
        )
        for child, (text, x0, x1) in enumerate(ends)
    )


def _lanes(body: Sequence[Line]) -> tuple[Lane, ...]:
    """Return the lanes of a table, the first of them from 16 points left of its widest amount.

    The caption of the first tax starts up to 15.9 points left of that amount, where September 2021
    prints the Jul of Jul - Sep 2021. Every label ends more than 22 points left of it.
    """
    first, *others = lanes_from_extents(body)
    return (replace(first, x0=first.x0 - 16), *others)


def _head_growths(cut: CutPages) -> CutPages:
    """Put the heading over the three growths in front of the year that each of them prints.

    The heading, as ``12-Month Growth Rate (Jan - Jan)``, is the words over the lanes of the growths
    on the line that prints 3-Yr Annualized. `ColumnSpec.group` cannot read it: the rules of a page
    bound every number in one band or none, so a group takes the words beside the heading too.
    """
    lanes = {column.name: lane for column, lane in cut.binding.columns if lane is not None}
    x0, x1 = lanes[_GROWTHS[0]].x0, lanes[_GROWTHS[-1]].x1
    heading = [
        word.text
        for line in cut.pages[0].header
        if _ANNUALIZED in line.text
        for word in line.words
        if x0 <= (word.box.x0 + word.box.x1) / 2 < x1
    ]
    captions = tuple(
        (name, " ".join([*heading, *printed.split()]) if name in _GROWTHS else printed)
        for name, printed in cut.binding.captions
    )
    return replace(cut, binding=replace(cut.binding, captions=captions))


def _title_of(page: PageLines) -> str | None:
    """Return the title of the table that a page prints, without the department beside it."""
    found = (_TITLE.search(line.text) for line in page.lines)
    return next((title[0].strip() for title in found if title), None)


def _ends(text: str) -> tuple[str, str] | None:
    """Return the first and the last month that a text names, or None where it names none."""
    months = [found[0] for found in _MONTH_NAME.finditer(text)]
    return (months[0][:3], months[-1][:3]) if months else None


def _tax_captions(
    cut: CutPages, notes: Sequence[EditionNote]
) -> tuple[tuple[str, ...], frozenset[str]]:
    """Return the captions of the four taxes, each as its note corrects it, and the notes used."""
    page = cut.pages[0].number
    misprints = {
        note.printed: note
        for note in notes
        if note.kind is NoteKind.HEADER_MISPRINT and note.page == page
    }
    printed = dict(cut.binding.captions)
    read = [(printed[column], misprints.get(printed[column])) for column in _TAXES]
    return (
        tuple(caption if note is None else note.value for caption, note in read),
        frozenset(note.id for _, note in read if note is not None),
    )


def _year_findings(
    captions: Sequence[str], kind: tuple[Window, Period], page: int, version: DocumentVersion
) -> list[Finding]:
    """Hold the year over each tax to its column.

    A fiscal year to date prints its fiscal year and any other window its calendar year (WAGE-Q33).
    """
    window, period = kind
    year = fiscal_year_of(period.end) if window is Window.FISCAL_YTD else period.end.year
    findings: list[Finding] = []
    for back, caption in enumerate(captions):
        found = _LAST_YEAR.search(caption)
        if found is None or f"20{found[1]}" != str(year - back):
            message = f"{caption!r} stands over the tax of {year - back}"
            findings.append(_block(version, "heading_mismatch", message, page))
    return findings


def _block(version: DocumentVersion, code: str, message: str, page: int | None = None) -> Finding:
    subject = f"{version.sha256[:8]}:{TABLE}"
    return Finding(Severity.BLOCK, code, subject, message, page, version.sha256)
