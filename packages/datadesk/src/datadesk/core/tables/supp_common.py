"""What the supplemental report tables share: their statements, their captions and their lines.

Each page of a statement prints its schedule and its fund, and the schedule names the table
(SUPOP-Q47).
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise
from re import compile
from typing import assert_never

from checkedtables.assemble import assemble
from checkedtables.columns import (
    Binding,
    Era,
    Lane,
    choose_era,
    lanes_from_extents,
    lanes_from_values,
)
from checkedtables.kinds import Uncaptioned
from checkedtables.labels import Label
from checkedtables.lines import Line, PageLines, lines_text, page_lines
from checkedtables.pages import BodyRule, slice_body
from checkedtables.pipeline import CutPage, CutPages, Layout, cut_pages
from checkedtables.rows import KeyedRow, RawRow, join_rows, stray_findings
from checkedtables.table import Finding, RowKey, Severity, Table, TableId
from checkedtables.text import parse_label
from checkedtables.words import Document, Word
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.records import EditionNote, NoteKind, drop_noted_lines
from datadesk.core.registry.model import Ambiguous, EntityKind, LookupScope, Resolved, Unknown
from datadesk.core.registry.resolve import resolve
from datadesk.core.tables.common import lanes_from_labels, with_rows

# SUPOP-Q32: FY2015 prints "I-D - 2" and FY2024 "I- Q -4".
_SCHEDULE = compile(r"(?im)\b(?:Schedule|Exhibit) ([IVX]+(?: ?- ?[A-Z0-9]+)+)$")
_TITLE = compile(r"(?i)(?:Summary )?Statement of ")
# FY2019 page 75 prints the schedule after "Water Fund".
_FUND = compile(r"(?i).+ Fund(?: Schedule .+)?$")
_FOLIO = compile(r"\d{1,3}")
_YEAR = compile(r"\d{4}")
_LETTER = compile(r"[^\W\d_]")
_DASHES = ("-", "\u2010")
_UNITS = "(Amounts in USD)"
# SUPOP-Q82: FY2016 page 17 prints "Public Health Sub-Tota".
SUB_TOTAL = compile(r"(?i)(?:.+ )?Sub ?[-\u2010] ?Total?$")
# SUPOP-Q32: FY2021 prints "Non \u2010 Tax".
HYPHEN = r" ?[-\u2010] ?"
# The categories of a fund's revenue, each by the banners that the reports print for it.
CATEGORIES = (
    (r"Tax(?:es| Revenues?)", "taxes"),
    (rf"Locally Generated Non{HYPHEN}Tax Revenues?", "locally_generated_non_tax"),
    (r"Revenues? from Other Governments", "revenue_from_other_governments"),
    (r"Rev(?:enues?)? from (?:Other )?Funds(?: of the City)?", "revenue_from_other_funds"),
)
CATEGORY = rf"(?:{'|'.join(printed for printed, _ in CATEGORIES)})"
# SUPOP-Q52: the upper line of a label that wraps stands at least 3.8 points right of the heading
# over it in FY2010, and a heading with no colon stands within 0.01 of the heading above.
_INDENT = 1.0
# SUPOP-Q81: a dash ends 5 to 8 points left of its column's amounts, and two columns stand 40 apart.
_SLIVER = 10.0
# SUPOP-Q57: a word less than this share of its height after another is of the same caption. A word
# over the next lane follows its own caption by 0.42 at most, on FY2003 page 11, and two captions
# stand 0.61 apart or more, on FY2019 page 62.
_CAPTION_GAP = 0.5


@dataclass(frozen=True, slots=True)
class Statement:
    """One statement of a report, whose pages follow one another.

    Attributes
    ----------
    table : str
        The table it is filed in, such as ``"supplemental_revenues"``.
    ctx : ParseContext
        The context of the parse.
    schedule : str
        The schedule it prints, such as ``"I-D-2"``. Its letters move from report to report
        (SUPOP-Q09), so no key holds it.
    banner : Label or None
        The name of its fund without the last word, as the registry names a fund: "Water
        Operating" of "Water Operating Fund". None when its pages print none.
    pages : tuple[PageLines, ...]
        Its pages, in order.
    """

    table: str
    ctx: ParseContext
    schedule: str
    banner: Label | None
    pages: tuple[PageLines, ...]

    def finding(
        self, code: str, message: str, page: int, severity: Severity = Severity.BLOCK
    ) -> Finding:
        """Return a finding on a page of the statement."""
        sha = self.ctx.version.sha256
        subject = f"{sha[:8]}:{self.table}:{self.schedule}"
        return Finding(severity, code, subject, message, page, sha)


def _schedules(lines: Sequence[Line]) -> tuple[str, ...]:
    """Return the schedules that lines print, in order and without their spaces."""
    return tuple(found.replace(" ", "") for found in _SCHEDULE.findall(lines_text(lines)))


def _printed_lines(page: PageLines) -> list[str]:
    """Return the text of a page's lines but its folio."""
    return [line.text for line in page.lines if _FOLIO.fullmatch(line.text) is None]


def _parts(page: PageLines) -> tuple[PageLines, ...]:
    """Return the lines of each statement that a page prints, top to bottom.

    SUPOP-Q03: two to four statements share a page in FY2003 to FY2007. Each one after the first
    starts at the line over its title, which is the name of its fund.
    """
    titles = [at for at, line in enumerate(page.lines) if _TITLE.match(line.text)]
    edges = (0, *(at - 1 for at in titles[1:]), len(page.lines))
    return tuple(replace(page, lines=page.lines[top:end]) for top, end in pairwise(edges))


def _before_fund(words: Sequence[Word]) -> tuple[Word, ...]:
    """Return the words of a banner before its last "Fund", which its schedule may follow.

    "General Fund - Budget Stabilization Reserve Fund" on FY2024 page 33 prints the word twice.
    """
    last = max(at for at, word in enumerate(words) if word.text.lower() == "fund")
    return tuple(words[:last])


def split_statements(
    doc: Document, ctx: ParseContext, table: str, schedules: str
) -> tuple[tuple[Statement, ...], tuple[Finding, ...], frozenset[str]]:
    """Return the statements of a table, by the schedule that each prints first.

    The schedule decides even where the title names another table (SUPOP-Q47). The contents pages
    print a folio after each schedule, so none of their lines ends in one. A page that prints every
    line of the page before it again, but for the folio, is read once, as FY2015 page 82 is
    (SUPOP-Q49).

    Parameters
    ----------
    schedules : str
        A regex of the table's schedules, matched whole, such as ``"I-(D-2|[E-Z]-1)"``.

    Returns
    -------
    tuple[tuple[Statement, ...], tuple[Finding, ...], frozenset[str]]
        The statements in page order, without the lines that a DROP_LINE note names. Then a WARN
        ``repeated_page`` for each page left out, and the ids of the notes used. A schedule whose
        pages do not follow one another, or that prints two funds, gives more than one statement.
    """
    own = compile(schedules)
    found: list[Statement] = []
    repeated: list[Finding] = []
    used: frozenset[str] = frozenset()
    for page in (part for each in doc.pages for part in _parts(page_lines(each))):
        printed = next(iter(_schedules(page.lines)), None)
        if printed is None or own.fullmatch(printed) is None:
            continue
        lines, noted = drop_noted_lines(page.lines, ctx.notes, page.number)
        page = replace(page, lines=lines)
        used |= noted
        line = next((line for line in page.lines if _FUND.fullmatch(line.text)), None)
        banner = None if line is None else parse_label((), _before_fund(line.words))
        before = found[-1] if found else None
        if (
            before is not None
            and (before.schedule, before.banner) == (printed, banner)
            and before.pages[-1].number == page.number - 1
        ):
            if _printed_lines(page) == _printed_lines(before.pages[-1]):
                message = f"it prints page {page.number - 1} again"
                repeated.append(
                    before.finding("repeated_page", message, page.number, Severity.WARN)
                )
                continue
            found[-1] = replace(before, pages=(*before.pages, page))
        else:
            found.append(Statement(table, ctx, printed, banner, (page,)))
    return tuple(found), tuple(repeated), used


def statement_id(statement: Statement) -> TableId | Finding:
    """Return the table of a statement, whose instance is its fund.

    The banner may be an alias of the table, as "Water Operating Fund" is of the Water Fund on
    FY2010 page 77. A BLOCK ``unknown_fund`` comes back when no one fund has the name.
    """
    ctx = statement.ctx
    scope = LookupScope(statement.table, ctx.fiscal_year, ctx.version.sha256)
    page = statement.pages[0].number
    if statement.banner is None:
        return statement.finding("unknown_fund", "the page prints no fund", page)
    found = resolve(ctx.registry, EntityKind.FUND, statement.banner, scope)
    match found:
        case Resolved(entity_id=fund):
            return TableId(statement.table, (("fund", fund),))
        case Unknown() | Ambiguous():
            message = f"{statement.banner.text!r} is not the name of one fund in this year"
            return statement.finding("unknown_fund", message, page)
        case _:
            assert_never(found)


def listed_as(table: Table, cut: CutPages) -> str:
    """Name a statement by the schedule over its first page and its fund.

    An `ExpectedTables` record lists it so, as ``"I-D-2 phl_fund_general"``. A statement of every
    fund has its schedule alone. The cut holds the schedule, and the table does not, since its
    letters move from report to report (SUPOP-Q09).
    """
    schedules = _schedules(cut.pages[0].header)
    return " ".join((*schedules[:1], *(entity for _, entity in table.id.instance)))


def statement_body(
    statement: Statement, last_caption: str, last_row: str, drop: tuple[str, ...]
) -> BodyRule:
    """Return the body of a statement's pages: the lines from its captions to its grand total.

    A page's first captions are the statement's. The notes of the Grants Revenue fund of FY2003 to
    FY2007 print the same captions again over a summary of its categories, under the grand total
    (SUPOP-Q91).

    Parameters
    ----------
    last_caption : str
        A regex of the last line of the captions.
    last_row : str
        A regex of the start of the grand total's line. What a page prints under it is furniture.
    drop : tuple[str, ...]
        Regexes of the table's furniture, beside the page's folio (SUPOP-Q35).
    """
    caption, last = compile(last_caption), compile(last_row)
    edges = {
        page.number: line.box.bottom
        for page in statement.pages
        for line in reversed(page.lines)
        if caption.search(line.text)
    }
    return BodyRule(
        start=lambda line: line.page in edges and line.box.top >= edges[line.page],
        stop=lambda line: last.match(line.text) is not None,
        drop=(r"^\d{1,3}$", *drop),
    )


def without_folio(raw: RawRow) -> RawRow:
    """Leave out a digit of the page's folio that stands on a row's line.

    SUPOP-Q102: the folio of a turned page stands in the left margin, one digit over the other, as
    the 7 of 47 beside "800 Payments to Other Funds" on FY2012 page 55. A body whose `prefix` is a
    digit cuts it from the label as a line number, which these statements do not print.
    """
    return replace(raw, prefix=())


def statement_lanes(body: Sequence[Line], columns: int) -> tuple[Lane, ...]:
    """Return the lanes of a page of a statement, the first from where the widest label ends.

    SUPOP-Q81: a dash can end up to 8 points left of its column's amounts, as on every page of the
    General Fund in FY2015, and its right edge is then a lane of its own. Where the right edges make
    another count of lanes than the statement has columns, the spans of the numbers make them. A
    column of dashes alone has no such span, as both budgets and the actual of FY2010 page 73.

    The longest label can reach past the left edge of the first column's widest amount, as
    "HealthChoices Behavioral Health Grant" does on FY2004 page 38, so that lane starts right of
    each word with a letter.

    A column of dashes beside columns whose dashes end left of their amounts has neither, as "Fd
    BAL/AP Adjs" on FY2021 page 75. There each lane too narrow to hold an amount is the edge of the
    amounts of the lane before it.
    """
    edges = lanes_from_values(body)
    counted = (edges, lanes_from_extents(body), _without_slivers(edges))
    lanes = next((each for each in counted if len(each) == columns), edges)
    if not lanes:
        return ()
    first, *others = lanes_from_labels(body, lanes)
    words = (word for line in body for word in line.words if word.box.x1 < first.x1)
    ends = (word.box.x1 for word in words if _LETTER.search(word.text))
    return (replace(first, x0=max((first.x0, *ends))), *others)


def _without_slivers(lanes: Sequence[Lane]) -> tuple[Lane, ...]:
    """Join each lane that is too narrow to hold an amount to the lane on its left."""
    wide: list[Lane] = []
    for lane in lanes:
        if wide and lane.x1 - lane.x0 < _SLIVER:
            wide[-1] = replace(wide[-1], x1=lane.x1)
        else:
            wide.append(lane)
    return tuple(wide)


def _misprints(statement: Statement, page: int) -> list[EditionNote]:
    """Return the notes on a misprint in a page's header."""
    return [
        note
        for note in statement.ctx.notes
        if note.kind is NoteKind.HEADER_MISPRINT and note.page == page
    ]


def year_findings(
    statement: Statement, page: CutPage
) -> tuple[tuple[Finding, ...], frozenset[str]]:
    """Hold each year over an activity statement's columns to the report's fiscal year.

    The line under the title names the year, and its captions may name it again. A HEADER_MISPRINT
    note gives the words that a line should print, as for the "Fiscal 2012" over both budgets of
    FY2013 page 36 (SUPOP-Q78).

    Returns
    -------
    tuple[tuple[Finding, ...], frozenset[str]]
        A BLOCK ``heading_mismatch`` for each line that prints another year and that no note
        excuses, or for a page whose header prints no year, and the ids of the notes used.
    """
    misprints = _misprints(statement, page.number)
    due = {str(statement.ctx.fiscal_year)}
    dated = [line.text for line in page.header if _YEAR.search(line.text)]
    found: list[Finding] = []
    used: set[str] = set()
    for text in dated or [""]:
        if set(_YEAR.findall(text)) == due:
            continue
        excuses = [
            note.id
            for note in misprints
            if set(_YEAR.findall(text.replace(note.printed, note.value))) == due
        ]
        used.update(excuses)
        if not excuses:
            message = f"{text!r} stands over the amounts of fiscal {min(due)}"
            found.append(statement.finding("heading_mismatch", message, page.number))
    return tuple(found), frozenset(used)


def caption_findings(
    statement: Statement, page: int, binding: Binding, years_back: Mapping[str, int]
) -> tuple[tuple[Finding, ...], frozenset[str]]:
    """Hold the year in each of a page's captions to the fiscal year its column is published under.

    A caption of no year fails as one of another year does. A HEADER_MISPRINT note gives the words
    that the page should print for some of a caption's, as on FY2007 page 52 and FY2014 page 47
    (SUPOP-Q73).

    Parameters
    ----------
    years_back : Mapping[str, int]
        For each column of an earlier year, how many years before the report's it is. A column of
        no year, such as the percent, prints none.

    Returns
    -------
    tuple[tuple[Finding, ...], frozenset[str]]
        A BLOCK ``heading_mismatch`` for each caption that prints another year or none and that no
        note excuses, and the ids of the notes used.
    """
    misprints = _misprints(statement, page)
    found: list[Finding] = []
    used: set[str] = set()
    for column, caption in binding.captions:
        if column not in years_back:
            continue
        due = {str(statement.ctx.fiscal_year - years_back[column])}
        if set(_YEAR.findall(caption)) == due:
            continue
        excuses = [
            note.id
            for note in misprints
            if set(_YEAR.findall(caption.replace(note.printed, note.value))) == due
        ]
        used.update(excuses)
        if not excuses:
            message = f"{caption!r} stands over the {column} of fiscal {min(due)}"
            found.append(statement.finding("heading_mismatch", message, page))
    return tuple(found), frozenset(used)


def _phrases(line: Line) -> list[list[Word]]:
    """Return the words of a line, those that follow one another closely in one list."""
    phrases: list[list[Word]] = []
    for word in line.words:
        gap = _CAPTION_GAP * (word.box.bottom - word.box.top)
        if phrases and word.box.x0 - phrases[-1][-1].box.x1 < gap:
            phrases[-1].append(word)
        else:
            phrases.append([word])
    return phrases


def _printed_captions(page: CutPage) -> tuple[tuple[str, str], ...]:
    """Return the caption of each column of a page, every word that the page prints over it.

    The kit gives each word alone to the lane that holds most of it, and a caption can be wider than
    its lane (SUPOP-Q57). On FY2021 page 75 that puts the "Adjs" of "Fd BAL/AP Adjs" over the
    expenditures. Here the words that follow one another closely go together to the lane that holds
    most of them. What stands left of every lane is over the labels, and what stands right of every
    lane is the last column's. The captions are the lines under `_UNITS`, which the header prints. A
    page that prints no caption keeps none.
    """
    if not page.binding.captions:
        return ()
    lefts = [lane.x0 for _, lane in page.binding.columns if lane is not None]
    strips = tuple(pairwise((float("-inf"), *lefts, float("inf"))))
    printed: list[list[str]] = [[] for _ in strips]
    title = max(at for at, line in enumerate(page.header) if _UNITS in line.text)
    for phrase in (each for line in page.header[title + 1 :] for each in _phrases(line)):
        x0, x1 = phrase[0].box.x0, phrase[-1].box.x1
        held = [min(x1, right) - max(x0, left) for left, right in strips]
        printed[held.index(max(held))] += [word.text for word in phrase]
    _, *captions = map(" ".join, printed)
    names = (name for name, _ in page.binding.captions)
    return tuple(zip(names, captions, strict=True))


@dataclass(frozen=True, slots=True)
class CutStatement:
    """The pages of a statement, cut into rows, and the ids of the notes that excuse a caption."""

    pages: CutPages
    used: frozenset[str]


@dataclass(frozen=True, slots=True)
class StatementLayout:
    """How the pages of one table's statements are cut.

    Attributes
    ----------
    eras : tuple[Era, ...]
        The table's printed formats. The captions of a statement's first page name one, whose
        columns are the lanes that each page must have.
    years : Callable[[Statement, CutPage], tuple[tuple[Finding, ...], frozenset[str]]]
        Gives the findings of a page's years and the notes that excuse one, as `year_findings`
        does.
    lanes : Callable[[Sequence[Line], int], tuple[Lane, ...]]
        Gives the lanes of a page's body from its lines and the count of columns.
    uncaptioned : Uncaptioned
        Whether a later page that prints no caption stops the statement or continues it.
    """

    eras: tuple[Era, ...]
    years: Callable[[Statement, CutPage], tuple[tuple[Finding, ...], frozenset[str]]]
    lanes: Callable[[Sequence[Line], int], tuple[Lane, ...]] = statement_lanes
    uncaptioned: Uncaptioned = Uncaptioned.STOP


def cut_statement(
    statement: Statement, layout: StatementLayout, body: BodyRule
) -> CutStatement | Finding:
    """Cut the pages of a statement into rows, and hold each page to the years it prints.

    Returns
    -------
    CutStatement | Finding
        The cut, each caption with every word that its column prints and no other (SUPOP-Q57), and
        with the findings of its years among its own. Otherwise the finding that stops it: one of
        `cut_pages`, or a BLOCK ``heading_mismatch`` for a page whose title does not say
        "(Amounts in USD)", the unit of every table here and the line that the captions stand under.
    """
    end = statement.ctx.period.end
    header, _, _ = slice_body(statement.pages[0].lines, body)
    era = choose_era(layout.eras, lines_text(header), end)
    columns = len(era.columns) if isinstance(era, Era) else 0
    pages = Layout(
        statement.table,
        layout.eras,
        body,
        lambda lines: layout.lanes(lines, columns),
        layout.uncaptioned,
    )
    cut = cut_pages(pages, statement.pages, end)
    if isinstance(cut, Finding):
        return cut
    for page in cut.pages:
        if _UNITS not in lines_text(page.header):
            message = f"its title does not say {_UNITS}"
            return statement.finding("heading_mismatch", message, page.number)
    captioned = tuple(
        replace(page, binding=replace(page.binding, captions=_printed_captions(page)))
        for page in cut.pages
    )
    findings = list(cut.findings)
    used: frozenset[str] = frozenset()
    for page in captioned:
        found, excused = layout.years(statement, page)
        findings += found
        used |= excused
    whole = replace(cut, binding=captioned[0].binding, pages=captioned, findings=tuple(findings))
    return CutStatement(whole, used)


@dataclass(frozen=True, slots=True)
class ReadStatement:
    """What a table module read from the cut of a statement.

    Attributes
    ----------
    rows : Sequence[KeyedRow]
        The keyed rows, in print order.
    raws : Sequence[RawRow]
        The lines that the rows were read from, each of whose stray words is a finding.
    findings : Sequence[Finding]
        What the module found in the lines and the rows, beside the findings of the cut.
    total : RowKey
        The grand total's key.
    """

    rows: Sequence[KeyedRow]
    raws: Sequence[RawRow]
    findings: Sequence[Finding]
    total: RowKey


def statement_table(
    statement: Statement, table: TableId, cut: CutStatement, read: ReadStatement
) -> Parsed | Failed:
    """Assemble the table of a statement from its keyed rows.

    A table that lacks its grand total is BLOCK ``no_grand_total``, which the gate drops where the
    report's `ExpectedTables` names the statement (SUPOP-Q83).
    """
    joined = with_rows(cut.pages, read.rows)
    built = assemble(table, joined, read.rows, statement.ctx.cell_records)
    found = (*cut.pages.findings, *read.findings, *built.findings, *stray_findings(read.raws))
    if built.table is None:
        return Failed(found)
    if built.table.row(read.total) is None:
        sha = statement.ctx.version.sha256
        subject = f"{sha[:8]}:{statement.table}:{listed_as(built.table, joined)}"
        message = "no page of the statement prints its grand total"
        last = statement.pages[-1].number
        found += (Finding(Severity.BLOCK, "no_grand_total", subject, message, last, sha),)
    return Parsed((built.table,), (joined,), found, built.used | cut.used)


@dataclass(frozen=True, slots=True)
class StatementTable:
    """A table whose every instance is one statement of a report.

    Attributes
    ----------
    name : str
        The table's name.
    schedules : str
        A pattern of the letters and numbers of its schedules, such as ``"I-[E-Z]-1"``.
    read : Callable[[Statement], Parsed | Failed]
        Reads one statement.
    """

    name: str
    schedules: str
    read: Callable[[Statement], Parsed | Failed]


def read_statements(doc: Document, ctx: ParseContext, table: StatementTable) -> ParseResult:
    """Read each statement of a table in page order.

    Returns
    -------
    ParseResult
        `Parsed` with the tables and their cuts in page order, every finding, sorted, and the ids
        of the records used. `Failed`, with the findings so far, when one fails.
    """
    tables: list[Table] = []
    cuts: list[CutPages] = []
    statements, repeated, used = split_statements(doc, ctx, table.name, table.schedules)
    findings = list(repeated)
    for statement in statements:
        result = table.read(statement)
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


def rekeyed(rows: Sequence[KeyedRow], key: Callable[[RowKey], RowKey]) -> tuple[KeyedRow, ...]:
    """Return rows whose own keys and parents' keys are what `key` makes of them."""
    return tuple(
        replace(row, key=key(row.key), parent=row.parent and key(row.parent)) for row in rows
    )


def keyed_by_category(rows: Sequence[KeyedRow]) -> tuple[KeyedRow, ...]:
    """Put the id of each category in place of the banner that its rows were keyed by.

    A category has more than one banner: "Taxes:" on FY2010 page 16 is "Tax Revenues:" on page 66,
    and "Revenue from Other Funds:" on page 23 is "Revenue from Funds:" on page 82.
    """
    ids = {
        row.key.parts[0][1]: entity
        for row in rows
        for printed, entity in CATEGORIES
        if [name for name, _ in row.key.parts] == ["category"]
        and compile(rf"(?i){printed}:?").fullmatch(row.label.text)
    }
    return with_ids(rows, "category", ids)


def with_ids(rows: Sequence[KeyedRow], slot: str, ids: Mapping[str, str]) -> tuple[KeyedRow, ...]:
    """Put an id in place of each value of a slot in the keys of the rows, where `ids` has one."""
    return rekeyed(
        rows,
        lambda key: RowKey(
            tuple(
                (name, ids.get(value, value) if name == slot else value)
                for name, value in key.parts
            )
        ),
    )


def named_rows(
    rows: Sequence[KeyedRow],
    statement: Statement,
    kind: EntityKind,
    read: Callable[[KeyedRow], Label] = lambda row: row.label,
) -> tuple[tuple[KeyedRow, ...], tuple[Finding, ...]]:
    """Key each row that is keyed by its label by the entity that the label names.

    Parameters
    ----------
    kind : EntityKind
        The kind that the labels name. Its name is the key part that takes the id, in place of
        ``label``.
    read : Callable[[KeyedRow], Label]
        The name that a row prints, where it is not the whole label.

    Returns
    -------
    tuple[tuple[KeyedRow, ...], tuple[Finding, ...]]
        The rows, and a BLOCK ``unknown_fund``, or another kind, for each name that no one entity
        has. Its row keeps the label.
    """
    ctx = statement.ctx
    scope = LookupScope(statement.table, ctx.fiscal_year, ctx.version.sha256)
    named: list[KeyedRow] = []
    findings: list[Finding] = []
    for row in rows:
        parts = dict(row.key.parts)
        if "label" in parts:
            label = read(row)
            found = resolve(ctx.registry, kind, label, scope)
            match found:
                case Resolved(entity_id=entity):
                    del parts["label"]
                    row = replace(
                        row, key=RowKey.of(**{kind.value: entity}, **parts), entity=entity
                    )
                case Unknown() | Ambiguous():
                    message = f"{label.text!r} is not the name of one {kind.value} in this year"
                    code = f"unknown_{kind.value}"
                    findings.append(statement.finding(code, message, row.raw.page))
                case _:
                    assert_never(found)
        named.append(row)
    return tuple(named), tuple(findings)


def join_labels(
    raws: Sequence[RawRow], statement: Statement, upper: str
) -> tuple[tuple[RawRow, ...], tuple[Finding, ...]]:
    """Join each line of no value whose whole label `upper` matches to the line under it.

    Returns
    -------
    tuple[tuple[RawRow, ...], tuple[Finding, ...]]
        The lines in print order, and a WARN ``joined_label`` for each join.
    """
    part = compile(upper)
    lines: list[RawRow] = []
    findings: list[Finding] = []
    for raw in raws:
        above = lines[-1] if lines else None
        if (
            above is not None
            and not above.has_values()
            and above.page == raw.page
            and part.fullmatch(_label(above).text)
        ):
            message = f"{_label(above).text!r} wraps onto {_label(raw).text!r}"
            findings.append(statement.finding("joined_label", message, raw.page, Severity.WARN))
            lines[-1] = join_rows(above, raw)
        else:
            lines.append(raw)
    return tuple(lines), tuple(findings)


def _label(raw: RawRow) -> Label:
    return parse_label(raw.prefix, raw.label_words)


def _shown_label(raw: RawRow) -> tuple[RawRow, str]:
    """Return a line with the label that its page shows, and the text drawn under that label.

    SUPOP-Q84: the text layer of FY2020 and of FY2022 to FY2025 draws two labels over one another on
    pages 17 and 19, and the page shows the one drawn last. "Public Health Sub-Total" lies under
    "Other" there, and "Board of Revision of Taxes:" under "Chief Administrative Office".
    """
    drawn: list[list[Word]] = []
    for word in sorted(raw.label_words, key=lambda word: word.ref):
        if drawn and word.box.x0 > drawn[-1][-1].box.x1 - _INDENT:
            drawn[-1].append(word)
        else:
            drawn.append([word])
    if len(drawn) < 2:
        return raw, ""
    *under, shown = drawn
    styles = [word.bold for word in shown]
    bold = None if None in styles else all(styles)
    hidden = " ".join(word.text for words in under for word in words)
    return replace(raw, label_words=tuple(shown), bold=bold, x0=shown[0].box.x0), hidden


def _is_dash(word: Word) -> bool:
    return word.text in _DASHES


def _only_dashes(raw: RawRow) -> bool:
    return all(_is_dash(word) for _, words in raw.cells for word in words)


def _without_trailing_dash(words: tuple[Word, ...]) -> tuple[Word, ...]:
    """Return the words of a cell without a dash that stands apart after its amount."""
    match words:
        case (*amount, last, dash) if _is_dash(dash) and dash.box.x0 > last.box.x1 + _INDENT:
            return (*amount, last)
        case _:
            return words


def _as_shown(
    raws: Sequence[RawRow], statement: Statement
) -> tuple[list[RawRow], tuple[Finding, ...]]:
    """Leave out the words that say nothing of a line: a label under another, and stray dashes.

    SUPOP-Q56: FY2010 page 53 prints a dash under the increase beside "Mayor's Office-Mural Arts",
    whose one source stands on the next line with all six of its values. A dash is a line's own
    value where the next line stands no further right, as beside the "Mayor-Office of Chief
    Adminstrative Officer" of FY2021 page 49. Page 50 of FY2017 to FY2019 prints six dashes with no
    label over the Sub-Total of Public Property, and FY2009 page 17 one over "Total Tax Revenue".
    Page 45 of FY2015 to FY2017 prints a dash between the final budget and the actual of its two
    totals.

    Returns
    -------
    tuple[list[RawRow], tuple[Finding, ...]]
        The lines in print order, and a WARN ``hidden_label`` or ``stray_word`` for each.
    """
    shown: list[RawRow] = []
    findings: list[Finding] = []

    def warn(code: str, message: str, page: int) -> None:
        findings.append(statement.finding(code, message, page, Severity.WARN))

    for printed, below in zip(raws, (*raws[1:], None), strict=True):
        raw, hidden = _shown_label(printed)
        text = _label(raw).text
        values = [words for _, words in raw.cells if words]
        if hidden:
            warn("hidden_label", f"{hidden!r} lies under {text!r}", raw.page)
        cells = tuple((column, _without_trailing_dash(words)) for column, words in raw.cells)
        if cells != raw.cells:
            warn("stray_word", f"a dash stands beside an amount of {text!r}", raw.page)
            raw = replace(raw, cells=cells)
        elif (
            raw.label_words
            and [len(words) for words in values] == [1]
            and _only_dashes(raw)
            and below is not None
            and below.page == raw.page
            and below.x0 > raw.x0 + _INDENT
        ):
            warn("stray_word", f"{values[0][0].text!r} is the one value beside a heading", raw.page)
            raw = replace(raw, cells=tuple((column, ()) for column, _ in cells))
        elif (
            not raw.label_words
            and values
            and _only_dashes(raw)
            and below is not None
            and (len(values) == 1 or SUB_TOTAL.fullmatch(_label(below).text))
        ):
            warn("stray_word", "a line of dashes has no label", raw.page)
            continue
        shown.append(raw)
    return shown, tuple(findings)


def _relabelled(raw: RawRow, *labels: RawRow) -> RawRow:
    """Return a line with the label of other lines in place of its own."""
    words = tuple(word for each in labels for word in each.label_words)
    return replace(raw, label_words=words, bold=labels[0].bold, x0=labels[0].x0)


def _lowered_labels(
    raws: Sequence[RawRow], statement: Statement
) -> tuple[list[RawRow], tuple[Finding, ...]]:
    """Give each label to its own values where a page prints them one line under it.

    SUPOP-Q18: FY2017 page 17 prints "Other Leases" with no value and ends the department with
    values that have no label, under the line of "Recreation Sub-Total". The prior actual of each
    line is the actual that FY2016 page 17 prints for the label above it. FY2006 page 19 and FY2007
    page 19 print "Title IV-B State Match" with no value, and its 729,388.00 beside "Adoption &
    Foster Care Analysis", whose own values stand beside "and Reporting System (AFCARS)".

    Returns
    -------
    tuple[list[RawRow], tuple[Finding, ...]]
        The lines, each label one line lower from the one with no value on, and a WARN
        ``lowered_label`` for each label that moves.
    """
    lines = list(raws)
    findings: list[Finding] = []
    for last, raw in enumerate(raws):
        if last == 0 or not raw.has_values():
            continue
        text, above = _label(raw).text, _label(raws[last - 1]).text
        unlabeled = not text and SUB_TOTAL.fullmatch(above) is not None
        if not (unlabeled or text[:1].islower()):
            continue
        first = last - 1
        while first > 0 and raws[first].page == raw.page and raws[first].has_values():
            first -= 1
        opens = raws[first]
        if first == last - 1 or opens.page != raw.page or _label(opens).text.endswith(":"):
            continue
        own = (raws[last - 1],) if unlabeled else (raws[last - 1], raw)
        labels = [*((each,) for each in raws[first : last - 1]), own]
        for at, label in zip(range(first + 1, last + 1), labels, strict=True):
            lines[at] = _relabelled(raws[at], *label)
            message = f"{_label(lines[at]).text!r} stands one line over its values"
            findings.append(statement.finding("lowered_label", message, raw.page, Severity.WARN))
        lines[first] = replace(opens, label_words=())
    kept = [line for line in lines if line.label_words or line.has_values() or line.stray]
    return kept, tuple(findings)


def statement_lines(
    raws: Sequence[RawRow], statement: Statement, category: str
) -> tuple[tuple[RawRow, ...], tuple[Finding, ...]]:
    """Join the labels that wrap, and leave out the category banners that a page prints again.

    SUPOP-Q52: a line with no value and no colon is the upper part of a label when it stands right
    of the last heading, as "Services Performed and Costs Borne" stands right of "Water Fund:" on
    FY2010 page 23. At the edge of that heading it is a heading too, as "First Judicial District" is
    on page 20. The first such line under a category is a heading, since nothing stands over it
    (page 73). So is one whose next line has values and stands no further right, as "Alarm License"
    does under "Chief Administrative Office" on FY2018 page 19. A line that
    ends in "and" is an upper part wherever it stands, as "Mayor-Office of Housing and" is over
    "Community Development:" on FY2003 page 49. So are a total of no value, as "Total Revenues from"
    on FY2007 page 21, and each such line of a statement that prints no category, as FY2003 page 41
    does, whose labels are all sources.

    A continuation page prints the category again over its first row (SUPOP-Q20). FY2010 pages 52 to
    54 also print the category that page 51 closed, so a banner that an earlier line printed opens
    nothing.

    Parameters
    ----------
    category : str
        A regex of the category banners, matched whole.

    Returns
    -------
    tuple[tuple[RawRow, ...], tuple[Finding, ...]]
        The lines in print order, and a WARN for each change to what the page prints:
        ``joined_label`` for a join, ``continued_heading`` for a banner left out, ``empty_label``
        for an upper part with no lower one, which is left out, and those of `_as_shown` and
        `_lowered_labels`.
    """
    banner = compile(category)
    shown, dashed = _as_shown(raws, statement)
    lowered, moved = _lowered_labels(shown, statement)
    lines: list[RawRow] = []
    findings = [*dashed, *moved]
    seen: set[str] = set()
    edge: float | None = None
    wraps = False

    def warn(code: str, message: str, page: int) -> None:
        findings.append(statement.finding(code, message, page, Severity.WARN))

    for printed, below in zip(lowered, (*lowered[1:], None), strict=True):
        raw, label = printed, _label(printed)
        bare = not raw.has_values()
        opens = bare and banner.fullmatch(label.text) is not None
        part = bare and not opens and not label.text.endswith(":")
        indents = below is None or not below.has_values() or below.x0 > raw.x0 + _INDENT
        upper = part and (
            label.text.endswith(" and")
            or label.text.startswith("Total ")
            or not seen
            or (edge is not None and raw.x0 > edge + _INDENT and (wraps or indents))
        )
        if wraps:
            above = _label(lines[-1]).text
            if lines[-1].page == raw.page and (
                upper or not bare or (above.endswith(" and") and not opens)
            ):
                warn("joined_label", f"{above!r} wraps onto {label.text!r}", raw.page)
                raw = join_rows(lines.pop(), raw)
            else:
                warn("empty_label", f"{above!r} prints no value", lines.pop().page)
        wraps = upper
        if opens and label.norm in seen:
            warn(
                "continued_heading", f"{label.text!r} is printed again and opens nothing", raw.page
            )
            edge = None
            continue
        lines.append(raw)
        if opens:
            seen.add(label.norm)
            edge = None
        elif bare and not upper:
            edge = raw.x0
    return tuple(lines), tuple(findings)
