"""What the supplemental report tables share: their statements, their captions and their lines.

Each page of a statement prints its schedule and its fund, and the schedule names the table
(SUPOP-Q47).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from re import compile
from typing import assert_never

from checkedtables.columns import Binding, Lane, lanes_from_extents, lanes_from_values
from checkedtables.labels import Label
from checkedtables.lines import Line, PageLines, lines_text, page_lines
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPages
from checkedtables.rows import RawRow, join_rows
from checkedtables.table import Finding, Severity, Table, TableId
from checkedtables.text import parse_label
from checkedtables.words import Document, Word
from datadesk.core.context import ParseContext
from datadesk.core.records import NoteKind, drop_noted_lines
from datadesk.core.registry.model import Ambiguous, EntityKind, LookupScope, Resolved, Unknown
from datadesk.core.registry.resolve import resolve
from datadesk.core.tables.common import lanes_from_labels

# SUPOP-Q32: FY2015 prints "I-D - 2" and FY2024 "I- Q -4".
_SCHEDULE = compile(r"(?im)\bSchedule ([IVX]+(?: ?- ?[A-Z0-9]+)+)$")
_FUND = compile(r"(?i).+ Fund$")
_FOLIO = compile(r"\d{1,3}")
_YEAR = compile(r"\d{4}")
_LETTER = compile(r"[^\W\d_]")
_DASHES = ("-", "\u2010")
# SUPOP-Q82: FY2016 page 17 prints "Public Health Sub-Tota".
SUB_TOTAL = compile(r"(?i)(?:.+ )?Sub ?[-\u2010] ?Total?$")
# SUPOP-Q52: the upper line of a label that wraps stands at least 3.8 points right of the heading
# over it in FY2010, and a heading with no colon stands within 0.01 of the heading above.
_INDENT = 1.0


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


def split_statements(
    doc: Document, ctx: ParseContext, table: str, schedules: str
) -> tuple[tuple[Statement, ...], tuple[Finding, ...], frozenset[str]]:
    """Return the statements of a table, by the schedule that each page prints first.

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
    for page in map(page_lines, doc.pages):
        printed = next(iter(_schedules(page.lines)), None)
        if printed is None or own.fullmatch(printed) is None:
            continue
        lines, noted = drop_noted_lines(page.lines, ctx.notes, page.number)
        page = replace(page, lines=lines)
        used |= noted
        line = next((line for line in page.lines if _FUND.fullmatch(line.text)), None)
        banner = None if line is None else parse_label((), line.words[:-1])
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


def statement_lanes(body: Sequence[Line], columns: int) -> tuple[Lane, ...]:
    """Return the lanes of a page of a statement, the first from where the widest label ends.

    SUPOP-Q81: a dash can end up to 8 points left of its column's amounts, as on every page of the
    General Fund in FY2015, and its right edge is then a lane of its own. Where the right edges make
    another count of lanes than the statement has columns, the spans of the numbers make them. A
    column of dashes alone has no such span, as both budgets and the actual of FY2010 page 73.

    The longest label can reach past the left edge of the first column's widest amount, as
    "HealthChoices Behavioral Health Grant" does on FY2004 page 38, so that lane starts right of
    each word with a letter.
    """
    lanes = lanes_from_values(body)
    spans = lanes_from_extents(body)
    if len(lanes) != columns == len(spans):
        lanes = spans
    if not lanes:
        return ()
    first, *others = lanes_from_labels(body, lanes)
    words = (word for line in body for word in line.words if word.box.x1 < first.x1)
    ends = (word.box.x1 for word in words if _LETTER.search(word.text))
    return (replace(first, x0=max((first.x0, *ends))), *others)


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
    misprints = [
        note
        for note in statement.ctx.notes
        if note.kind is NoteKind.HEADER_MISPRINT and note.page == page
    ]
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
