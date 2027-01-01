"""What the Budget in Brief tables share: a page's head and furniture, and wrapped headings.

A page of the obligation history prints its title on its first two lines, as "General Fund" over
"Obligation History", its rows, then its numbered notes (BIB-Q24) and from FY2011 its page
number, which the FY2011 scan prints between dashes (BIB-Q63). A heading too long for its
column wraps onto the next line, 2 to 7 times a book (fact 7 of
``docs/plans/bib-obligation-history.md``).

A page of a fund statement, a fund summary or a revenue schedule, prints its title, its fund and
one block of captions, the same in every book, over a line of column numbers, "(1)" to "(9)" or
"(8)" (fact 2 of ``docs/plans/step-11.md``).
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import pairwise
from re import compile
from typing import assert_never

from checkedtables.columns import Binding, ColumnSpec, Lane, NumberFormat
from checkedtables.kinds import DashMeaning, Density, PercentSign, ValueKind
from checkedtables.lines import Line, PageLines, page_lines
from checkedtables.pages import BodyRule
from checkedtables.refs import Box, Sha256
from checkedtables.rows import RawRow, join_rows
from checkedtables.table import Finding, Severity
from checkedtables.text import parse_label
from checkedtables.words import Document
from datadesk.core.context import ParseContext
from datadesk.core.domain import Stage
from datadesk.core.measures import Basis, Derived, Meaning, MeasureSpec, Scope, Stated
from datadesk.core.records import EditionNote, NoteKind
from datadesk.core.registry.model import Ambiguous, MatchedBy, Resolved, Unknown
from datadesk.core.registry.resolve import resolve_fund
from datadesk.core.vocab import ALL, How, Kind, Version, Window

FUND = "fund"
# BIB-Q14, BIB-Q15: the statement of every fund prints no number, and its name in two forms.
_ALL_FUNDS = compile(r"Summary All(?: Funds)?")
_FY = Window.FISCAL_YEAR
_NUMBERS = compile(r"(?:\(\d\) ?)+")
# What OCR read in the cells of the five scans that print a dash (decision 71, BIB-Q78).
# docs/evidence/step-11/scan_dashes.tsv names each cell, with its ink.
SCAN_DASHES = ("--", ":", ";", "I")
COLUMN_NUMBERS = r"^\(1\) \(2\) "
# BIB-Q24: the captions print the year of each column on three lines, and FY2025 page 66 a note's
# mark after FISCAL 2024.
_ACTUAL_YEAR = r"FY \d{4}(?= FISCAL)"
_LAST_YEAR = r"FISCAL \d{4}(?=(?: \*)? FY \d{4})"
_BUDGET_YEAR = r"(?<=FISCAL \d{4} )FY \d{4}|(?<=FISCAL \d{4} \* )FY \d{4}"
# BIB-Q80: OCR read "(UN DER)" on page 62 of FY2011, whose N and D print heavy with a gap between
# them.
_CHANGE_YEAR = r"OVER / \(UN ?DER\) FY \d{4}"
_OCR_SPELLINGS = (("(UN DER)", "(UNDER)"),)

# BIB-Q24: a note prints as "(1) The budget for ..." under the last row of its page (FY2026 p78).
_NOTE = r"^\(\d+\)\s"
# BIB-Q63: FY2011 page 87 prints its page number as "-64-", the later books as "65".
_PAGE_NUMBER = r"^(?:\d{1,3}|-\d{1,3}-)$"
# BIB-Q63: the statements of the five scans print it as "-14-", which OCR also read as "- 51 -",
# "- 44" and, for its first dash on page 27 of FY2011, a second "-".
_STATEMENT_NUMBER = r"^-(?: ?\d{1,3}(?: ?-)?)?(?: -)?$"


def title_band(title: str) -> Callable[[str], bool]:
    """Return the test of a page's two-line band for a table whose title the band prints whole.

    Parameters
    ----------
    title : str
        A regex of the title's two lines, matched whole and in any case against the band's text,
        whose lines a newline joins.
    """
    pattern = compile(f"(?i){title}")
    return lambda band: pattern.fullmatch(band) is not None


def body_rule(start: Callable[[Line], bool], last_row: str) -> BodyRule:
    """Return where a table's body stops on a page, and which of its lines are furniture.

    The body stops at the table's last row, which stays in it, or at the first numbered note
    of the page, whichever comes first, so the notes and every line under them are furniture.
    A note and a line that prints only a number of up to three digits, alone or between
    dashes, the page number, are furniture where the body holds them.

    Parameters
    ----------
    start : Callable[[Line], bool]
        True for the first body line of a page.
    last_row : str
        A regex matched, in any case, at the start of the last row's line, such as the grand
        total's label.
    """
    last = compile(f"(?i){last_row}|{_NOTE}")
    return BodyRule(
        start=start, stop=lambda line: last.match(line.text) is not None, drop=(_NOTE, _PAGE_NUMBER)
    )


def join_wrapped_headings(
    raws: Sequence[RawRow], kept: Sequence[str], doc_sha256: Sha256, table: str
) -> tuple[tuple[RawRow, ...], tuple[Finding, ...]]:
    """Join each heading that wraps onto the next line with that line.

    A line with no value above another line with no value on the same page is the first part of
    a heading, as "Finance-Contribution" over "to School District" on page 75 of the FY2009
    book. A label that a regex of `kept` matches is never a part, so a class line or a total
    that prints no value stays a row of its own. A heading may wrap more than once.

    Parameters
    ----------
    raws : Sequence[RawRow]
        The table's raw rows, in print order.
    kept : Sequence[str]
        Regexes of the labels that stand alone, matched as `read_grammar` matches a rule's
        pattern: at the start of the label's text, in any case.
    doc_sha256 : Sha256
        The file the rows are of, which each finding names.
    table : str
        The table's name.

    Returns
    -------
    tuple[tuple[RawRow, ...], tuple[Finding, ...]]
        The rows, joined, and a WARN ``joined_label`` finding for each join, on its page, with
        the subject ``"<doc sha8>:<table>:<printed label of the upper line>"``.
    """
    alone = [compile(f"(?i){pattern}") for pattern in kept]

    def part(raw: RawRow) -> bool:
        text = parse_label(raw.prefix, raw.label_words).text
        return not raw.has_values() and not any(pattern.match(text) for pattern in alone)

    joined: list[RawRow] = []
    findings: list[Finding] = []
    for raw in raws:
        upper = joined[-1] if joined else None
        if upper is None or upper.page != raw.page or not (part(upper) and part(raw)):
            joined.append(raw)
            continue
        printed = parse_label(upper.prefix, upper.label_words).printed
        message = f"{printed!r} wraps onto {parse_label(raw.prefix, raw.label_words).printed!r}"
        subject = f"{doc_sha256[:8]}:{table}:{printed}"
        findings.append(
            Finding(Severity.WARN, "joined_label", subject, message, raw.page, doc_sha256)
        )
        joined[-1] = join_rows(upper, raw)
    return tuple(joined), tuple(findings)


def adopted_or_proposed(scope: Scope) -> Version:
    """Return the version of the budget of a book's own year: the stage of the book.

    Raises
    ------
    ValueError
        When the edition has no stage, which no book of the series is.
    """
    match scope.edition.stage:
        case Stage.ADOPTED:
            return Version.ADOPTED
        case Stage.PROPOSED:
            return Version.PROPOSED
        case Stage.NONE:
            raise ValueError(f"the book {scope.edition.id()} has no stage")
        case _:
            assert_never(scope.edition.stage)


def statement_columns(
    density: Density, dash: DashMeaning, ocr_dashes: tuple[str, ...] = ()
) -> tuple[ColumnSpec, ...]:
    """Return the six columns that both tables print, four amounts and the change as two.

    Parameters
    ----------
    density : Density
        SPARSE for the books that leave some cells blank, which they do from FY2016.
    dash : DashMeaning
        What a dash means in every column.
    ocr_dashes : tuple[str, ...]
        `SCAN_DASHES` for the books that are scans, and nothing for the others.
    """

    def money(column: str, caption: str, group: str) -> ColumnSpec:
        return ColumnSpec(
            column,
            caption,
            ValueKind.MONEY,
            dash=dash,
            group=group,
            density=density,
            ocr_dashes=ocr_dashes,
        )

    return (
        money("actual", r"ACTUAL", _ACTUAL_YEAR),
        money("original_budget", r"ORIGINAL BUDGET", _LAST_YEAR),
        money("current_estimate", r"CURRENT ESTIMATE", _LAST_YEAR),
        money("budget", r"BUDGET$", _BUDGET_YEAR),
        # BIB-Q72: page 21 of the FY2018 book prints two backticks in place of AMOUNT.
        money("increase", r"AMOUNT|``", _CHANGE_YEAR),
        ColumnSpec(
            "percent",
            r"%",
            ValueKind.PERCENT,
            NumberFormat(None, PercentSign.REQUIRED),
            dash=dash,
            group=_CHANGE_YEAR,
            density=density,
            ocr_dashes=ocr_dashes,
        ),
    )


def statement_signature(years: str) -> tuple[str, ...]:
    """Return the captions that tell an era of a statement, by the years over its budget column.

    Every book prints one block of captions, so only the fiscal year over the budget column says
    whether a page may leave a cell blank and what its dash means.

    Parameters
    ----------
    years : str
        A regex of the fiscal years that the era's budget column names.
    """
    return (r"\(Amounts in Thousands\)", rf"(?m)FISCAL \d{{4}}(?: \*)? FY (?:{years})$")


def statement_measures(scope: Scope, basis: Basis, back: int = 0) -> tuple[MeasureSpec, ...]:
    """Describe the six columns of a fund statement, printed in thousands of dollars (BIB-Q12).

    The actual is of the fiscal year two before the book's, the original budget and the current
    estimate of the year before, and the budget of the book's own. The change is the budget less
    the estimate, dated as the budget (decision 28), and the percent is that change over the
    estimate, whatever year its caption names.

    Parameters
    ----------
    basis : Basis
        FLOW for a line that holds a year's money, POINT for one that holds a balance.
    back : int
        How many years before its column's a line is dated: 1 for a balance at the close of the
        year before.
    """
    meanings: dict[str, Meaning] = {
        "actual": Stated(Kind.ACTUAL, _FY, year=-2 - back),
        "original_budget": Stated(Kind.BUDGET, _FY, year=-1 - back, version=Version.ADOPTED),
        "current_estimate": Stated(Kind.PROJECTION, _FY, year=-1 - back),
        "budget": Stated(Kind.BUDGET, _FY, year=-back, version=adopted_or_proposed(scope)),
        "increase": Derived(How.DIFFERENCE, of=("budget", "current_estimate"), dated_by="budget"),
        "percent": Derived(
            How.PERCENT_CHANGE, of=("budget", "current_estimate"), dated_by="budget"
        ),
    }
    return tuple(
        MeasureSpec(name, meaning, "percent", Decimal(1), basis)
        if name == "percent"
        else MeasureSpec(name, meaning, "USD", Decimal(1000), basis)
        for name, meaning in meanings.items()
    )


def statement_pages(
    doc: Document, ctx: ParseContext, table: str, title: str
) -> tuple[tuple[PageLines, ...], frozenset[str]]:
    """Return the pages of a table of the statements, without the rules they draw.

    They are the pages that a `TablePages` record lists, as one does for each table of a scan, whose
    text layer prints no title. A book with no record prints the title at the end of the first line
    of each page. A rule runs between each two columns, through captions such as FISCAL 2008 that
    head two of them, so a page with rules gives neither column its year (`bind_columns`).

    Returns
    -------
    tuple[tuple[PageLines, ...], frozenset[str]]
        The pages in order, and the id of the record used, if any.
    """
    pages = tuple(page_lines(replace(page, rules=())) for page in doc.pages)
    records = [record for record in ctx.table_pages if record.table == table]
    if records:
        listed = {number for record in records for number in record.numbers}
        used = frozenset(record.id for record in records)
        return tuple(page for page in pages if page.number in listed), used
    printed = (page for page in pages if page.lines and page.lines[0].text.endswith(title))
    return tuple(printed), frozenset()


def statement_body(drop: tuple[str, ...], prefix: str) -> BodyRule:
    """Return the body of a statement page: every line under its column numbers.

    The page number at its foot is furniture (BIB-Q63).

    Parameters
    ----------
    drop : tuple[str, ...]
        Regexes of the table's furniture, such as the notes at a page's foot.
    prefix : str
        A regex of a printed line number, which a page number alone on its line matches too.
    """
    return BodyRule(
        start=lambda line: _NUMBERS.fullmatch(line.text) is not None,
        stop=None,
        drop=(COLUMN_NUMBERS, _STATEMENT_NUMBER, *drop),
        prefix=prefix,
    )


def number_lanes(pages: Sequence[PageLines]) -> Callable[[Sequence[Line]], tuple[Lane, ...]]:
    """Return the lanes of each page's columns, from the column numbers over them.

    Each number from (3) on stands in the middle of its column, so a lane runs between the
    middles of the gaps beside its number. The first starts a quarter of a gap left of its own,
    since a label of the FY2027 book runs to 7 points from the middle of the gap (page 55). A page
    that prints no number has no lane.
    """
    lanes: dict[int, tuple[Lane, ...]] = {}
    for page in pages:
        printed = next((line for line in page.lines if _NUMBERS.fullmatch(line.text)), None)
        middles = [] if printed is None else [_middle(word.box) for word in printed.words[2:]]
        if len(middles) < 2:
            continue
        inner = [(left + right) / 2 for left, right in pairwise(middles)]
        first = middles[0] - (inner[0] - middles[0]) / 2
        last = middles[-1] + (middles[-1] - inner[-1])
        lanes[page.number] = tuple(
            Lane(left, right, "") for left, right in pairwise((first, *inner, last))
        )
    return lambda body: lanes.get(body[0].page, ()) if body else ()


def _middle(box: Box) -> float:
    return (box.x0 + box.x1) / 2


@dataclass(frozen=True, slots=True)
class StatementPage:
    """A page of a statement, which its findings name.

    Attributes
    ----------
    table : str
        The table the page prints, such as ``"bib_fund_summary"``.
    ctx : ParseContext
        The context of the parse.
    number : int
        The page's 1-based number.
    """

    table: str
    ctx: ParseContext
    number: int

    def block(self, code: str, message: str) -> Finding:
        """Return a BLOCK finding on the page."""
        sha = self.ctx.version.sha256
        subject = f"{sha[:8]}:{self.table}"
        return Finding(Severity.BLOCK, code, subject, message, self.number, sha)

    def misprints(self) -> tuple[EditionNote, ...]:
        """Return the HEADER_MISPRINT notes of the page."""
        return tuple(
            note
            for note in self.ctx.notes
            if note.kind is NoteKind.HEADER_MISPRINT and note.page == self.number
        )


def statement_fund(
    page: StatementPage, banner: str, code: str | None
) -> tuple[str | Finding, frozenset[str]]:
    """Return the fund id that a statement's banner names, or `ALL` for the one of every fund.

    A HEADER_MISPRINT note gives the name that a page should print for the one it does, as page 54
    of the FY2015 book prints "Gratns Revenue".

    Parameters
    ----------
    banner : str
        The fund's name as printed, such as "Water".
    code : str or None
        The number beside it, such as "020", or None where none prints.

    Returns
    -------
    tuple[str | Finding, frozenset[str]]
        The id or `ALL`, and the id of the note used, if any. A BLOCK ``unknown_fund`` when no
        fund of the registry has the name in the book's year, a BLOCK ``ambiguous_fund`` with the
        ids when two or more have it, and a BLOCK ``fund_banner_conflict`` when the number is
        another fund's.
    """
    if code is None and _ALL_FUNDS.fullmatch(banner):
        return ALL, frozenset()
    note = next((note for note in page.misprints() if note.printed == banner), None)
    name, used = (banner, frozenset[str]()) if note is None else (note.value, frozenset({note.id}))
    found = resolve_fund(page.ctx.registry, name, code, page.ctx.fiscal_year)
    match found:
        case Resolved(conflict=str(conflict)):
            return page.block("fund_banner_conflict", conflict), used
        case Resolved(entity_id=fund, via=MatchedBy.NAME):
            return fund, used
        case Ambiguous(candidates=candidates):
            message = f"{name!r} beside the number {code!r} names each of {', '.join(candidates)}"
            return page.block("ambiguous_fund", message), used
        case Resolved() | Unknown():
            message = f"no fund has the name {name!r} beside the number {code!r} in this year"
            return page.block("unknown_fund", message), used
        case _:
            assert_never(found)


def caption_findings(
    page: StatementPage, binding: Binding
) -> tuple[tuple[Finding, ...], frozenset[str]]:
    """Hold each caption of a statement page to the year and the name its column is published by.

    A HEADER_MISPRINT note gives the words that a page should print for some of a caption's, as
    page 70 of the FY2023 book prints FY 2021 over both columns of the change from FY 2022, and
    page 69 of the FY2015 book no year there. A word that OCR alone misread takes the spelling that
    the page prints (`_OCR_SPELLINGS`).

    Returns
    -------
    tuple[tuple[Finding, ...], frozenset[str]]
        A BLOCK ``heading_mismatch`` for each caption that differs from the one due, and the ids
        of the notes used.
    """
    year = page.ctx.fiscal_year
    due = {
        "actual": f"FY {year - 2} ACTUAL",
        "original_budget": f"FISCAL {year - 1} ORIGINAL BUDGET",
        "current_estimate": f"FISCAL {year - 1} CURRENT ESTIMATE",
        "budget": f"FY {year} BUDGET",
        "increase": f"OVER / (UNDER) FY {year - 1} AMOUNT",
        "percent": f"OVER / (UNDER) FY {year - 1} %",
    }
    misprints = page.misprints()
    findings: list[Finding] = []
    used: set[str] = set()
    for column, caption in binding.captions:
        printed = caption
        for misread, spelled in _OCR_SPELLINGS:
            printed = printed.replace(misread, spelled)
        if column not in due or printed == due[column]:
            continue
        read = [n.id for n in misprints if printed.replace(n.printed, n.value) == due[column]]
        used.update(read)
        if not read:
            message = f"{printed!r} stands over the column of {due[column]!r}"
            findings.append(page.block("heading_mismatch", message))
    return tuple(findings), frozenset(used)
