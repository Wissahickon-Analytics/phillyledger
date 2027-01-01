"""Title rules: read a listing title as the edition it names, or as the reason to skip it."""

from collections.abc import Callable
from datetime import date
from enum import StrEnum
from re import compile
from types import MappingProxyType

from datadesk.core.domain import EditionKey, Period, Stage
from datadesk.core.periods import MONTHS, QUARTER_ENDS, fiscal_period
from datadesk.core.vocab import Window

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
COLLECTIONS_MONTH = compile(r"(?P<month>[A-Za-z]+)\s+(?P<year>[1-9]\d{3})(?!\d)")
TAX_MONTH = compile(
    r"(?:[A-Za-z]+\s+(?:to|-|–)\s+)?"
    r"(?P<month>[A-Za-z]+)\s+(?P<fiscal>FY\s*)?(?P<year>[1-9]\d{3})(?!\d)"
)
TAX_QUARTER = compile(r"(?P<year>[1-9]\d{3})\s+Q(?P<quarter>[1-4])\b")
TAX_YEAR = compile(r"(?<!\d)[1-9]\d{3}(?!\d)")
SUPPLEMENTAL_REPORT = "Supplemental Report of Revenues and Obligations"
SUPPLEMENTAL_YEAR = compile(r" FY([1-9]\d{3})")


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
    NOT_A_MONTH_OF_ITS_PAGE
        A title of a monthly report that names no month, or a month outside the fiscal year of
        the page that lists it.
    NAMES_NO_PERIOD
        A title on a tax page that names no month, quarter or year, or a title of a supplemental
        report that names no one fiscal year of four digits.
    """

    INFOGRAPHIC = "infographic"
    UNRELATED = "unrelated"
    NOT_A_QUARTER_END = "not_a_quarter_end"
    UNSTAGED = "unstaged"
    NOT_A_MONTH_OF_ITS_PAGE = "not_a_month_of_its_page"
    NAMES_NO_PERIOD = "names_no_period"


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


def collections_title(series: str, title: str) -> EditionKey | SkipReason:
    """Read a listing title of the monthly collections as its edition, or as the reason to skip it.

    A title opens with its month and calendar year, such as "October 2026 School monthly revenue
    collections", and the words after them vary. The month comes from the title alone, never from
    the URL, since the file of July 2025 of the School District is named 2026 (MSCH-Q02).

    Returns
    -------
    EditionKey | SkipReason
        The calendar month, or `SkipReason.NOT_A_MONTH_OF_ITS_PAGE` for any other title.
        `parse_listing` gives that reason too for a month that the page's fiscal year lacks.
    """
    opening = COLLECTIONS_MONTH.match(title)
    month = MONTHS.get(opening["month"].casefold()) if opening else None
    if opening is None or month is None:
        return SkipReason.NOT_A_MONTH_OF_ITS_PAGE
    return EditionKey(series, fiscal_period(Window.MONTH, int(opening["year"]), (month, month)))


def tax_month_title(series: str, title: str) -> EditionKey | SkipReason:
    """Read a listing title of the wage or the realty transfer tax as the month it runs through.

    A title opens with a month, two months or a quarter: "March 2014 Wage Taxes", "July to December
    FY2023 Wage Taxes" or "2015 Q2 Realty Transfer Tax". The year is the calendar year of the last
    month, and after "FY" it is the fiscal year, so December of FY2023 is December 2022 (WAGE-Q07).
    The period comes from the title alone, since several file names carry another one.

    Returns
    -------
    EditionKey | SkipReason
        The last month that the title names, or `SkipReason.NAMES_NO_PERIOD` for any other title.
    """
    if quarter := TAX_QUARTER.match(title):
        basis, year, month = Window.MONTH, quarter["year"], 3 * int(quarter["quarter"])
    elif (opening := TAX_MONTH.match(title)) and opening["month"].casefold() in MONTHS:
        basis = Window.FISCAL_YTD if opening["fiscal"] else Window.MONTH
        year, month = opening["year"], MONTHS[opening["month"].casefold()]
    else:
        return SkipReason.NAMES_NO_PERIOD
    return EditionKey(series, fiscal_period(basis, int(year), (month, month)))


def tax_year_title(series: str, basis: Window, title: str) -> EditionKey | SkipReason:
    """Read a listing title of a report of whole years as the newest year it names.

    A title names one year, a range or a list, in any order: "2010-2014 Sales Tax collections" or
    "2020, 2019 Wage Tax collected" (WAGE-Q50, BSALES-Q10). The older years are no part of the key.

    Parameters
    ----------
    basis : Window
        What the years are: `Window.FISCAL_YEAR` for the sales tax, and a window of the calendar
        year for the others.

    Returns
    -------
    EditionKey | SkipReason
        The newest year, or `SkipReason.NAMES_NO_PERIOD` for a title with no year.
    """
    years = TAX_YEAR.findall(title)
    if not years:
        return SkipReason.NAMES_NO_PERIOD
    months = (7, 6) if basis is Window.FISCAL_YEAR else (1, 12)
    return EditionKey(series, fiscal_period(basis, int(max(years)), months))


def supplemental_title(title: str) -> EditionKey | SkipReason:
    """Read a listing title of a supplemental report as its edition, or as the reason to skip it.

    A title is "Supplemental Report of Revenues and Obligations FY<YYYY>" and nothing more, as the
    feed prints all 23. The edition is the fiscal year that the report closes, from July 1 to
    June 30.

    Returns
    -------
    EditionKey | SkipReason
        The report's edition. `SkipReason.NAMES_NO_PERIOD`, which warns, for a title that opens
        with the report's name and goes on in another way, so a report titled in a new form does
        not vanish. `SkipReason.UNRELATED` for any other title.
    """
    if not title.startswith(SUPPLEMENTAL_REPORT):
        return SkipReason.UNRELATED
    year = SUPPLEMENTAL_YEAR.fullmatch(title.removeprefix(SUPPLEMENTAL_REPORT))
    if year is None:
        return SkipReason.NAMES_NO_PERIOD
    return EditionKey("supplemental", fiscal_period(Window.FISCAL_YEAR, int(year[1]), (7, 6)))


TITLE_RULES: MappingProxyType[str, Callable[[str], EditionKey | SkipReason]] = MappingProxyType(
    {
        "qcmr": qcmr_title,
        "bib": bib_title,
        "collections_city": lambda title: collections_title("collections_city", title),
        "collections_school": lambda title: collections_title("collections_school", title),
        "wage_industry": lambda title: tax_month_title("wage_industry", title),
        "rtt": lambda title: tax_month_title("rtt", title),
        "wage_residency": lambda title: tax_year_title(
            "wage_residency", Window.CALENDAR_YEAR, title
        ),
        "birt_sector": lambda title: tax_year_title("birt_sector", Window.TAX_YEAR, title),
        "sales_sector": lambda title: tax_year_title("sales_sector", Window.FISCAL_YEAR, title),
        "supplemental": supplemental_title,
    }
)
