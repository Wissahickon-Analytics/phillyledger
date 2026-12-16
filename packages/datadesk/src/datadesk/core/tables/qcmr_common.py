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


def title_findings(cut: CutPages, ctx: ParseContext, subject: str) -> tuple[Finding, ...]:
    """Hold the title and the year headings of each page of a table to the edition.

    A page prints ``FOR THE PERIOD ENDING MARCH 31, 2014`` under its title, and may print
    ``FISCAL YEAR 2014`` over its groups and ``FY 13`` or ``FY 2015`` over the prior year's
    actual. A page that prints another date after PERIOD ENDING is a BLOCK ``period_mismatch``
    finding on that page. A FISCAL YEAR heading that is not the edition's fiscal year, or an
    FY caption that is not the year before it, is a BLOCK ``heading_mismatch``. A page that
    prints no date and no heading gives no finding of its own. When no page prints a date, a
    file whose cover confirmed no period at fetch, as a scan's, is a BLOCK
    ``period_unconfirmed`` finding.
    """
    end = ctx.period.end
    month = next(name for name, number in MONTHS.items() if number == end.month)
    expected = f"{month.upper()} {end.day}, {end.year}"
    prior = {str(ctx.fiscal_year - 1), f"{(ctx.fiscal_year - 1) % 100:02d}"}

    def block(code: str, message: str, page: int | None = None) -> Finding:
        return Finding(Severity.BLOCK, code, subject, message, page, ctx.version.sha256)

    findings: list[Finding] = []
    dated = False
    for page in cut.pages:
        texts = [line.text for line in page.header]
        dates = [found[1] for text in texts if (found := _PERIOD_ENDING.search(text))]
        years = {int(year) for text in texts for year in _FISCAL_YEAR.findall(text)}
        priors = {year for text in texts for year in _PRIOR_YEAR.findall(text)}
        if any(date != expected for date in dates):
            message = f"the title prints {', '.join(dates)}, not {expected}"
            findings.append(block("period_mismatch", message, page.number))
        if years - {ctx.fiscal_year}:
            message = f"the headings print fiscal years {sorted(years)}, not {ctx.fiscal_year}"
            findings.append(block("heading_mismatch", message, page.number))
        if priors - prior:
            message = f"the prior year prints as FY {', '.join(sorted(priors))}"
            findings.append(block("heading_mismatch", message, page.number))
        dated = dated or bool(dates)
    if not dated and ctx.version.printed_period is None:
        message = "no page prints the period end, and the cover confirmed none"
        findings.append(block("period_unconfirmed", message))
    return tuple(findings)
