"""What the supplemental report tables share: their statements, their captions and their lines.

Each page of a statement prints its schedule and its fund, and the schedule names the table
(SUPOP-Q47).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from re import compile
from typing import assert_never

from checkedtables.columns import Binding
from checkedtables.labels import Label
from checkedtables.lines import PageLines, lines_text, page_lines
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPages
from checkedtables.rows import RawRow, join_rows
from checkedtables.table import Finding, Severity, Table, TableId
from checkedtables.text import parse_label
from checkedtables.words import Document
from datadesk.core.context import ParseContext
from datadesk.core.records import drop_noted_lines
from datadesk.core.registry.model import Ambiguous, EntityKind, LookupScope, Resolved, Unknown
from datadesk.core.registry.resolve import resolve

_SCHEDULE = compile(r"(?im)\bSchedule ([IVX]+(?:-[A-Z0-9]+)+)$")
_FUND = compile(r"(?i).+ Fund$")
_YEAR = compile(r"\d{4}")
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


def split_statements(
    doc: Document, ctx: ParseContext, table: str, schedules: str
) -> tuple[tuple[Statement, ...], frozenset[str]]:
    """Return the statements of a table, by the schedule that each page prints first.

    The schedule decides even where the title names another table (SUPOP-Q47). The contents pages
    print a folio after each schedule, so none of their lines ends in one.

    Parameters
    ----------
    schedules : str
        A regex of the table's schedules, matched whole, such as ``"I-(D-2|[E-Z]-1)"``.

    Returns
    -------
    tuple[tuple[Statement, ...], frozenset[str]]
        The statements in page order, without the lines that a DROP_LINE note names, and the ids of
        the notes used. A schedule whose pages do not follow one another, or that prints two funds,
        gives more than one statement.
    """
    own = compile(schedules)
    found: list[Statement] = []
    used: frozenset[str] = frozenset()
    for page in map(page_lines, doc.pages):
        printed = _SCHEDULE.search(lines_text(page.lines))
        if printed is None or own.fullmatch(printed[1]) is None:
            continue
        lines, noted = drop_noted_lines(page.lines, ctx.notes, page.number)
        page = replace(page, lines=lines)
        used |= noted
        line = next((line for line in page.lines if _FUND.fullmatch(line.text)), None)
        banner = None if line is None else parse_label((), line.words[:-1])
        before = found[-1] if found else None
        if (
            before is not None
            and (before.schedule, before.banner) == (printed[1], banner)
            and before.pages[-1].number == page.number - 1
        ):
            found[-1] = replace(before, pages=(*before.pages, page))
        else:
            found.append(Statement(table, ctx, printed[1], banner, (page,)))
    return tuple(found), used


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
    schedules = _SCHEDULE.findall(lines_text(cut.pages[0].header))
    return " ".join((*schedules[:1], *(entity for _, entity in table.id.instance)))


def statement_body(
    statement: Statement, last_caption: str, last_row: str, drop: tuple[str, ...]
) -> BodyRule:
    """Return the body of a statement's pages: the lines from its captions to its grand total.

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
        for line in page.lines
        if caption.search(line.text)
    }
    return BodyRule(
        start=lambda line: line.page in edges and line.box.top >= edges[line.page],
        stop=lambda line: last.match(line.text) is not None,
        drop=(r"^\d{1,3}$", *drop),
    )


def caption_findings(
    statement: Statement, page: int, binding: Binding, years_back: Mapping[str, int]
) -> tuple[Finding, ...]:
    """Hold each year in a page's captions to the fiscal year its column is published under.

    Parameters
    ----------
    years_back : Mapping[str, int]
        For each column of an earlier year, how many years before the report's it is.

    Returns
    -------
    tuple[Finding, ...]
        A BLOCK ``heading_mismatch`` for each caption that prints another year.
    """
    found: list[Finding] = []
    for column, caption in binding.captions:
        year = statement.ctx.fiscal_year - years_back.get(column, 0)
        if set(_YEAR.findall(caption)) - {str(year)}:
            message = f"{caption!r} stands over the {column} of fiscal {year}"
            found.append(statement.finding("heading_mismatch", message, page))
    return tuple(found)


def _without_lone_dash(raw: RawRow, statement: Statement) -> tuple[RawRow, tuple[Finding, ...]]:
    """Return a heading that prints one dash and no other value without it, and a WARN for it.

    SUPOP-Q56: FY2010 page 53 prints a dash under the increase beside "Mayor's Office-Mural Arts",
    whose one source stands on the next line with all six of its values.
    """
    match [words for _, words in raw.cells if words]:
        case [(word,)] if word.text == "-":
            message = f"{word.text!r} is the one value beside a heading"
            finding = statement.finding("stray_word", message, raw.page, Severity.WARN)
            return replace(raw, cells=tuple((column, ()) for column, _ in raw.cells)), (finding,)
        case _:
            return raw, ()


def statement_lines(
    raws: Sequence[RawRow], statement: Statement, category: str
) -> tuple[tuple[RawRow, ...], tuple[Finding, ...]]:
    """Join the labels that wrap, and leave out the category banners that a page prints again.

    SUPOP-Q52: a line with no value and no colon is the upper part of a label when it stands right
    of the last heading, as "Services Performed and Costs Borne" stands right of "Water Fund:" on
    FY2010 page 23. At the edge of that heading it is a heading too, as "First Judicial District" is
    on page 20. The first such line under a category is a heading, since nothing stands over it
    (page 73).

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
        The lines in print order, and a WARN ``joined_label`` for each join, ``continued_heading``
        for each banner left out and ``stray_word`` for each dash left out of a heading.
    """
    banner = compile(category)
    lines: list[RawRow] = []
    findings: list[Finding] = []
    seen: set[str] = set()
    edge: float | None = None
    wraps = False
    for printed in raws:
        raw, dashed = _without_lone_dash(printed, statement)
        findings += dashed
        label = parse_label(raw.prefix, raw.label_words)
        bare = not raw.has_values()
        if bare and banner.fullmatch(label.text):
            if label.norm in seen:
                message = f"{label.text!r} is printed again and opens nothing"
                findings.append(
                    statement.finding("continued_heading", message, raw.page, Severity.WARN)
                )
            else:
                seen.add(label.norm)
                lines.append(raw)
                edge, wraps = None, False
            continue
        upper = (
            bare and not label.text.endswith(":") and edge is not None and raw.x0 > edge + _INDENT
        )
        if wraps and (upper or not bare) and lines[-1].page == raw.page:
            above = parse_label(lines[-1].prefix, lines[-1].label_words).text
            message = f"{above!r} wraps onto {label.text!r}"
            findings.append(statement.finding("joined_label", message, raw.page, Severity.WARN))
            lines[-1] = join_rows(lines[-1], raw)
        else:
            lines.append(raw)
        if bare and not upper:
            edge = raw.x0
        wraps = upper
    return tuple(lines), tuple(findings)
