"""Title rules: read a listing title as the edition it names, or as the reason to skip it."""

from collections.abc import Callable
from datetime import date
from enum import StrEnum
from re import compile
from types import MappingProxyType

from datadesk.core.domain import EditionKey, Period, Stage
from datadesk.core.periods import MONTHS, QUARTER_ENDS

QCMR_REPORT = compile(
    r"Quarterly City Manager'?s Report\s+[-–]\s+"
    r"(?P<month>\w+)\s+(?P<day>\d{1,2}),\s+(?P<year>[1-9]\d{3})"
)
BIB_BOOK = compile(r"(?i)\bBudget\s+(?:in\s+Brief|Summary)\b")
BIB_YEAR = compile(r"(?i)\bFY\s*(\d+)\b")
BIB_STAGES = (
    (Stage.ADOPTED, compile(r"(?i)\bApproved\s+by\b")),
    (Stage.PROPOSED, compile(r"(?i)\bProposed\s+to\b")),
)


class SkipReason(StrEnum):
    """Why a listed link names no edition.

    Attributes
    ----------
    INFOGRAPHIC
        The title names an infographic.
    UNRELATED
        The title is not a report title, such as an executive summary.
    NOT_A_QUARTER_END
        A report title whose date ends no quarter, or whose month word names no month.
    UNSTAGED
        A Budget in Brief title that names its fiscal year and no budget stage, such as
        "FY2024 Budget in Brief" (BIB-Q04).
    """

    INFOGRAPHIC = "infographic"
    UNRELATED = "unrelated"
    NOT_A_QUARTER_END = "not_a_quarter_end"
    UNSTAGED = "unstaged"


def qcmr_title(title: str) -> EditionKey | SkipReason:
    """Read a QCMR listing title as its edition, or as the reason to skip the link.

    "infographic" anywhere in the title, in any case, gives `SkipReason.INFOGRAPHIC`. A report
    title is "Quarterly City Managers Report" or "Quarterly City Manager's Report", a hyphen or
    an en dash, then "<Word> <D>, <YYYY>" and nothing more, where <Word> is a run of letters. A
    report title whose date ends a quarter gives the edition from the first day of that fiscal
    quarter to the date. Any other report title, one whose word names no month included, gives
    `SkipReason.NOT_A_QUARTER_END`, so `plan_watch` warns of it instead of dropping it. Every
    other title gives `SkipReason.UNRELATED`. The edition comes from the title alone, never from
    the URL.
    """
    if "infographic" in title.casefold():
        return SkipReason.INFOGRAPHIC
    report = QCMR_REPORT.fullmatch(title)
    if report is None or not report["month"].isalpha():
        return SkipReason.UNRELATED
    month = MONTHS.get(report["month"].casefold(), 0)
    day = int(report["day"])
    if (month, day) not in QUARTER_ENDS:
        return SkipReason.NOT_A_QUARTER_END
    end = date(int(report["year"]), month, day)
    return EditionKey("qcmr", Period(date(end.year, month - 2, 1), end))


def bib_title(title: str) -> EditionKey | SkipReason:
    """Read a Budget in Brief listing title as its edition, or as the reason to skip the link.

    A book's title names the book, "Budget in Brief" or the FY2009 adopted book's "Budget
    Summary", in any case, and one fiscal year as "FY<YYYY>". Its stage is "Approved by" for
    adopted and "Proposed to" for proposed (BIB-Q02). The stage comes from the title alone,
    never from the URL, since the FY2011 proposed book's file is named "approved" (BIB-Q03).
    The edition is the fiscal year its budget is for, from July 1 to June 30.

    Returns
    -------
    EditionKey | SkipReason
        The book's edition. `SkipReason.UNSTAGED` for a title that names the book and its
        fiscal year and no stage (BIB-Q04). `SkipReason.UNRELATED` for any other title, one
        that names both stages, another fiscal year or a year of two digits included.
    """
    years = set(BIB_YEAR.findall(title))
    if BIB_BOOK.search(title) is None or len(years) != 1:
        return SkipReason.UNRELATED
    (year,) = years
    if len(year) != 4 or year.startswith("0"):
        return SkipReason.UNRELATED
    stages = [stage for stage, phrase in BIB_STAGES if phrase.search(title)]
    if not stages:
        return SkipReason.UNSTAGED
    if len(stages) > 1:
        return SkipReason.UNRELATED
    end = date(int(year), 6, 30)
    return EditionKey("bib", Period(date(end.year - 1, 7, 1), end), stages[0])


TITLE_RULES: MappingProxyType[str, Callable[[str], EditionKey | SkipReason]] = MappingProxyType(
    {"qcmr": qcmr_title, "bib": bib_title}
)
