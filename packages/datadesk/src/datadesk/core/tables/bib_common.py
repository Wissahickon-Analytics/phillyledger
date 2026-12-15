"""What the Budget in Brief tables share: the title band, the body's furniture, wrapped headings.

A table page of the book prints its title on its first two lines, as "General Fund" over
"Obligation History", its rows, then its numbered notes (BIB-Q24) and from FY2011 its page
number, which the FY2011 scan prints between dashes (BIB-Q63). A heading too long for its
column wraps onto the next line, 2 to 7 times a book (fact 7 of
``docs/plans/bib-obligation-history.md``).
"""

from collections.abc import Callable, Sequence
from re import compile

from checkedtables.lines import Line
from checkedtables.pages import BodyRule
from checkedtables.refs import Sha256
from checkedtables.rows import RawRow, join_rows
from checkedtables.table import Finding, Severity
from checkedtables.text import parse_label

# BIB-Q24: a note prints as "(1) The budget for ..." under the last row of its page (FY2026 p78).
_NOTE = r"^\(\d+\)\s"
# BIB-Q63: FY2011 page 87 prints its page number as "-64-", the later books as "65".
_PAGE_NUMBER = r"^(?:\d{1,3}|-\d{1,3}-)$"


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
