"""Wage tax by industry and resident status, for two or three calendar years, newest first.

A file prints a summary page and a detail page, and the 2023 file the summary alone (WAGE-Q54).
Both print the same 53 lines, 22 industries with their sub-industries and the total. For each year
the summary prints the combined tax and the share of it that nonresidents and residents paid, and
for each pair of years four changes. The detail prints the accounts and the dollars of each part
as well, and the four changes in the 2020 file alone (WAGE-Q52).

Each page names every year of its file, so `read_annual`, which gives a year to one page, does not
read them.
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from itertools import pairwise

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import (
    EXACT,
    CheckSet,
    ChildrenSum,
    Kinds,
    PerOperand,
    Ratio,
    RowDifference,
    declare,
)
from checkedtables.columns import ColumnSpec, Era, Lane, NumberFormat, lanes_from_values
from checkedtables.kinds import PercentSign, ValueKind
from checkedtables.lines import Line, PageLines, page_lines
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import match_rows, starts_known_row, stray_findings
from checkedtables.table import Finding, RowKind, Severity, TableId
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import Basis, Derived, Meaning, MeasureSet, MeasureSpec, Scope, Stated
from datadesk.core.records import blank_cells
from datadesk.core.tables.collections_common import attach_stacked_labels
from datadesk.core.vocab import ALL, Dim, How, Kind, Quantity, Window

SUMMARY = "wage_residency_summary"
DETAIL = "wage_residency_detail"
# The ends of the names of one column in the edition's own year and in the two years before it.
_YEARS = ("", "_prior1", "_prior2")
_PARTS = ("nonresident", "resident")
_PARENTS = Kinds((RowKind.SUBTOTAL, RowKind.TOTAL))
# The year or years printed over a group of columns. The title over them prints years too, each
# before one of the words or marks here (the 2021 file sets its dash as U+2010).
_YEAR = r"(?<!less )\b20\d\d\b(?! (?:and|through|less|[-\u2010]))"
_TWO_YEARS = r"\b20\d\d less 20\d\d\b"


def _dollars(name: str, caption: str, group: str = _YEAR) -> ColumnSpec:
    return ColumnSpec(name, caption, ValueKind.MONEY, group=group)


def _percent(name: str, caption: str, group: str = _YEAR) -> ColumnSpec:
    signed = NumberFormat(None, PercentSign.REQUIRED)
    return ColumnSpec(name, caption, ValueKind.PERCENT, signed, group=group)


def _summary_year(at: str) -> tuple[ColumnSpec, ...]:
    return (
        _percent(f"nonresident_share{at}", r"\bNonresident Pct\b"),
        _percent(f"resident_share{at}", r"\bResident Pct\b"),
        _dollars(f"combined{at}", r"\bResident & Nonresident Total\b"),
    )


def _detail_year(at: str) -> tuple[ColumnSpec, ...]:
    return (
        ColumnSpec(f"accounts{at}", r"\bAccounts\b", ValueKind.COUNT, group=_YEAR),
        _dollars(f"nonresident{at}", r"(?<!& )\bNonresident Total\b"),
        _percent(f"nonresident_share{at}", r"\bNonresident(?: Total)? Pct\b"),
        _dollars(f"resident{at}", r"\bResident Total\b"),
        _percent(f"resident_share{at}", r"\bResident Pct\b"),
        _dollars(f"combined{at}", r"\bResident & Nonresident Total\b"),
    )


def _changes(at: str) -> tuple[ColumnSpec, ...]:
    return (
        _dollars(f"nonresident_change{at}", r"\bChange in Nonresident Total\b", _TWO_YEARS),
        _percent(f"nonresident_share_change{at}", r"\bChange in Nonresident Pct\b", _TWO_YEARS),
        _dollars(f"resident_change{at}", r"\bChange in Resident Total\b", _TWO_YEARS),
        _percent(f"resident_share_change{at}", r"\bChange in Resident Pct\b", _TWO_YEARS),
    )


_FIRST = (date(2020, 12, 31), date(2020, 12, 31))
_ROLLING = (date(2021, 12, 31), None)
_TWO_AND_CHANGE = r"(?m)^20\d\d 20\d\d 20\d\d less 20\d\d$"
SUMMARY_ERAS = (
    Era(
        "first",
        signature=(_TWO_AND_CHANGE,),
        columns=(*_summary_year(""), *_summary_year("_prior1"), *_changes("")),
        expected=_FIRST,
    ),
    Era(
        "rolling",
        signature=(r"(?m)^20\d\d 20\d\d 20\d\d 20\d\d less 20\d\d 20\d\d less 20\d\d$",),
        columns=(
            *(column for at in _YEARS for column in _summary_year(at)),
            *_changes(""),
            *_changes("_prior1"),
        ),
        expected=_ROLLING,
    ),
)
DETAIL_ERAS = (
    Era(
        "first",
        signature=(_TWO_AND_CHANGE,),
        columns=(*_detail_year(""), *_detail_year("_prior1"), *_changes("")),
        expected=_FIRST,
    ),
    Era(
        "rolling",
        signature=(r"(?m)^20\d\d 20\d\d 20\d\d$",),
        columns=tuple(column for at in _YEARS for column in _detail_year(at)),
        expected=_ROLLING,
    ),
)


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of either table, whose years count back from the edition's.

    A share is of the combined tax of its year and line. The detail prints the dollars of each
    part, so there a share is their ratio and a change of dollars their difference. The summary
    prints no dollars by residency, so its change of dollars is a part of the change in the
    combined tax, named by its `dims`. A change of a share is the later share less the earlier, in
    points. Each change is dated by its later year.
    """
    detail = scope.table.name == DETAIL
    meanings: dict[str, Meaning] = {}
    for back, at in enumerate(_YEARS):
        year = Stated(Kind.ACTUAL, Window.CALENDAR_YEAR, year=-back)
        whole = f"combined{at}"
        meanings[f"accounts{at}"] = replace(year, quantity=Quantity.ACCOUNTS)
        meanings[whole] = replace(year, dims=((Dim.RESIDENCY, ALL),))
        for part in _PARTS:
            dims = ((Dim.RESIDENCY, part),)
            meanings[f"{part}{at}"] = replace(year, dims=dims)
            meanings[f"{part}_share{at}"] = (
                Derived(How.RATIO, (f"{part}{at}", whole))
                if detail
                else Derived(How.SHARE, (whole,), dims)
            )
    for later, earlier in pairwise(_YEARS):
        for part in _PARTS:
            of = part if detail else "combined"
            meanings[f"{part}_change{later}"] = Derived(
                How.DIFFERENCE,
                (f"{of}{later}", f"{of}{earlier}"),
                () if detail else ((Dim.RESIDENCY, part),),
                dated_by=f"{of}{later}",
            )
            meanings[f"{part}_share_change{later}"] = Derived(
                How.DIFFERENCE,
                (f"{part}_share{later}", f"{part}_share{earlier}"),
                dated_by=f"{part}_share{later}",
            )
    units = {ValueKind.COUNT: "accounts", ValueKind.MONEY: "USD", ValueKind.PERCENT: "percent"}
    return MeasureSet(
        tuple(
            MeasureSpec(
                column.name, meanings[column.name], units[column.kind], Decimal(1), Basis.FLOW
            )
            for column in era.columns
        )
    )


def summary_checks(era: str, period: Period) -> CheckSet:
    """Declare the sums of a summary's combined tax and the differences of its shares.

    In each year the sub-industries add to their industry and the industries to the total, to the
    dollar and rounding. A change of a share is the difference of its two shares, to a tenth of a
    point and rounding. No check reads a change of dollars, since the page prints no dollars by
    residency (call 12 of ``docs/plans/step-10.md``).
    """
    names = _names(SUMMARY_ERAS, era)
    checks = declare(SUMMARY, tolerance=PerOperand(Decimal(1))).add(
        ChildrenSum("lines_add_up", _PARENTS, _of(names, "combined"))
    )
    return _with_differences(checks, names, tuple(f"{part}_share" for part in _PARTS))


def detail_checks(era: str, period: Period) -> CheckSet:
    """Declare the sums of a detail's accounts and dollars, its shares and its changes.

    The sums are those of the summary, for each column of dollars, and the accounts add exactly.
    A change of dollars is the difference of its part's dollars. A share against its dollars runs
    at WARN: on the lines of Health and Social Services and of Professional Services the shares of
    2020 are up to 0.2 points from the dollars beside them, in all three files.
    """
    names = _names(DETAIL_ERAS, era)
    checks = (
        declare(DETAIL, tolerance=PerOperand(Decimal(1)))
        .add(ChildrenSum("lines_add_up", _PARENTS, _of(names, *_PARTS, "combined")))
        .add(ChildrenSum("accounts_add_up", _PARENTS, _of(names, "accounts"), tolerance=EXACT))
    )
    for at in _YEARS:
        for part in _PARTS:
            share = f"{part}_share{at}"
            if share in names:
                ratio = Ratio(share, f"{part}{at}", f"combined{at}", share, severity=Severity.WARN)
                checks = checks.add(ratio)
    return _with_differences(checks, names, (*_PARTS, *(f"{part}_share" for part in _PARTS)))


def _names(eras: Sequence[Era], era: str) -> tuple[str, ...]:
    (columns,) = (each.columns for each in eras if each.name == era)
    return tuple(column.name for column in columns)


def _of(names: Sequence[str], *columns: str) -> tuple[str, ...]:
    """Return each of `columns` in each year that an era prints it."""
    return tuple(
        name for at in _YEARS for name in (f"{each}{at}" for each in columns) if name in names
    )


def _with_differences(checks: CheckSet, names: Sequence[str], of: Sequence[str]) -> CheckSet:
    """Add the check that each change of the columns `of` is the later year less the earlier."""
    for later, earlier in pairwise(_YEARS):
        for column in of:
            change = f"{column}_change{later}"
            if change in names:
                tolerance = PerOperand(Decimal("0.1" if column.endswith("_share") else 1))
                difference = RowDifference(
                    change, f"{column}{later}", f"{column}{earlier}", change, tolerance=tolerance
                )
                checks = checks.add(difference)
    return checks


def parse_summary(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the summary, from the page whose title says Summary Page."""
    pages = tuple(page_lines(page) for page in doc.pages)
    return _parse(SUMMARY, tuple(page for page in pages if _is_summary(page)), ctx)


def parse_detail(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the detail, from each page of `detail_pages`, and no table where there is none."""
    numbers = detail_pages(doc)
    pages = tuple(page_lines(page) for page in doc.pages if page.number in numbers)
    return _parse(DETAIL, pages, ctx)


def detail_pages(doc: Document) -> frozenset[int]:
    """Return every page of a file but the summary, since no other page is known.

    A page under a title that no file has printed yet is held to the detail's columns, so it stops
    the gate and is never passed over.
    """
    return frozenset(page.number for page in doc.pages if not _is_summary(page_lines(page)))


def _is_summary(page: PageLines) -> bool:
    return any("Summary Page" in line.text for line in page.lines)


def _is_total(line: Line) -> bool:
    return line.text.startswith("Total ")


def _summary_lanes(body: Sequence[Line]) -> tuple[Lane, ...]:
    """Return the lanes of a summary, the first from a little left of its percents.

    The 2020 file prints Pct, the end of that column's caption, 3 points left of them. Every label
    ends more than 25 points left of them.
    """
    lanes = lanes_from_values(body)
    return (*(replace(lane, x0=lane.x0 - 12) for lane in lanes[:1]), *lanes[1:])


def _parse(table: str, pages: Sequence[PageLines], ctx: ParseContext) -> ParseResult:
    if not pages:
        return Parsed((), (), (), frozenset())
    schema = ctx.schema(table)
    eras, lanes = (
        (SUMMARY_ERAS, _summary_lanes) if table == SUMMARY else (DETAIL_ERAS, lanes_from_values)
    )
    body = BodyRule(starts_known_row(schema), _is_total, schema.drop)
    cut = cut_pages(Layout(table, eras, body, lanes=lanes), pages, ctx.period.end)
    if isinstance(cut, Finding):
        return Failed((cut,))
    matched = match_rows(attach_stacked_labels(cut.raws), schema)
    built = assemble(TableId(table), cut, matched.rows, ctx.cell_records)
    findings = (
        *cut.findings,
        *_year_findings(table, cut, ctx),
        *matched.findings,
        *built.findings,
        *stray_findings(cut.raws),
    )
    if built.table is None:
        return Failed(tuple(sorted(findings)))
    blanks, noted = blank_cells(built.table, ctx.notes)
    return Parsed((built.table,), (cut,), tuple(sorted((*findings, *blanks))), built.used | noted)


def _year_findings(table: str, cut: CutPages, ctx: ParseContext) -> tuple[Finding, ...]:
    """Hold the years printed over each column to the years that `measures` gives it."""
    newest = ctx.period.end.year

    def printed(name: str) -> str:
        year = newest - next(back for back in (2, 1, 0) if name.endswith(_YEARS[back]))
        return f"{year} less {year - 1} " if "_change" in name else f"{year} "

    wrong = [text for name, text in cut.binding.captions if not text.startswith(printed(name))]
    if not wrong:
        return ()
    sha = ctx.version.sha256
    message = f"a report of {newest} does not print the years over {', '.join(wrong)}"
    subject = f"{sha[:8]}:{table}"
    page = cut.pages[0].number
    return (Finding(Severity.BLOCK, "heading_mismatch", subject, message, page, sha),)
