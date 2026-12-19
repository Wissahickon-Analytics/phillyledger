"""The QCMR band test and title check that the QCMR tables after P-1 share.

Table P-1 keeps its own band test and title check, written before these, so the bytes of its
release never depend on a later table's code.
"""

from collections.abc import Callable
from re import compile, escape

from checkedtables.pipeline import CutPages
from checkedtables.table import Finding, Severity
from datadesk.core.context import ParseContext
from datadesk.core.periods import MONTHS

_PERIOD_ENDING = compile(r"PERIOD\s+ENDING\s*(\S.*)")
# QOBL-Q04: the title prints "SEPTEMBER 30, 2007". On pages 25, 27 and 33 of the scan of FY2008
# Q1 Textract reads the comma after the day as a point, "SEPTEMBER 30. 2007".
_DAY_POINT = compile(r"(?<=\d)\.(?= \d{4}$)")
_FISCAL_YEAR = compile(r"FISCAL\s+YEAR\s+(\d{4})(?!\d)")
_PRIOR_YEAR = compile(r"(?<!\S)FY\s+(\d{2}|\d{4})(?!\S)")


def prints_band(tag: str) -> Callable[[str], bool]:
    """Return the test of a page's two-line band for one QCMR table, such as ``O-2``.

    The band must print ``TABLE`` and the tag in capitals, as whole words, so ``TABLE O-20``
    names another table and a mixed-case ``Table O-2`` in the band of another page names none
    (F067).
    """
    band = compile(rf"(?<!\S)TABLE\s+{escape(tag)}(?!\S)")
    return lambda text: band.search(text) is not None


def period_findings(cut: CutPages, ctx: ParseContext, subject: str) -> tuple[Finding, ...]:
    """Hold the period end that each page's title prints to the edition's.

    A page prints ``FOR THE PERIOD ENDING MARCH 31, 2014`` under its title, and Table O-3 of
    some editions of FY2021 Q3 to FY2025 Q1 prints its month in title case, as ``September 30,
    2021``. A comma after the day that OCR reads as a point reads as the comma. A page that
    prints another date after PERIOD ENDING, in either case, is a BLOCK ``period_mismatch``
    finding on that page, and a page that prints no date gives no finding of its own. When no
    page prints a date, a file whose cover confirmed no period at fetch, as a scan's, is a BLOCK
    ``period_unconfirmed`` finding.
    """
    end = ctx.period.end
    month = next(name for name, number in MONTHS.items() if number == end.month)
    expected = f"{month.upper()} {end.day}, {end.year}"
    findings: list[Finding] = []
    dated = False
    for page in cut.pages:
        dates = [found[1] for line in page.header if (found := _PERIOD_ENDING.search(line.text))]
        if any(_DAY_POINT.sub(",", date.upper()) != expected for date in dates):
            message = f"the title prints {', '.join(dates)}, not {expected}"
            findings.append(_block(ctx, subject, "period_mismatch", message, page.number))
        dated = dated or bool(dates)
    if not dated and ctx.version.printed_period is None:
        message = "no page prints the period end, and the cover confirmed none"
        findings.append(_block(ctx, subject, "period_unconfirmed", message, None))
    return tuple(findings)


def title_findings(cut: CutPages, ctx: ParseContext, subject: str) -> tuple[Finding, ...]:
    """Hold the title and the year headings of each page of a table to the edition.

    The title's date is held as `period_findings` holds it. A page may also print ``FISCAL
    YEAR 2014`` over its groups and ``FY 13`` or ``FY 2015`` over the prior year's actual. A
    FISCAL YEAR heading that is not the edition's fiscal year, or an FY caption that is not the
    year before it, is a BLOCK ``heading_mismatch`` on its page.
    """
    prior = {str(ctx.fiscal_year - 1), f"{(ctx.fiscal_year - 1) % 100:02d}"}
    findings = list(period_findings(cut, ctx, subject))
    for page in cut.pages:
        texts = [line.text for line in page.header]
        years = {int(year) for text in texts for year in _FISCAL_YEAR.findall(text)}
        priors = {year for text in texts for year in _PRIOR_YEAR.findall(text)}
        if years - {ctx.fiscal_year}:
            message = f"the headings print fiscal years {sorted(years)}, not {ctx.fiscal_year}"
            findings.append(_block(ctx, subject, "heading_mismatch", message, page.number))
        if priors - prior:
            message = f"the prior year prints as FY {', '.join(sorted(priors))}"
            findings.append(_block(ctx, subject, "heading_mismatch", message, page.number))
    return tuple(findings)


def _block(ctx: ParseContext, subject: str, code: str, message: str, page: int | None) -> Finding:
    return Finding(Severity.BLOCK, code, subject, message, page, ctx.version.sha256)
