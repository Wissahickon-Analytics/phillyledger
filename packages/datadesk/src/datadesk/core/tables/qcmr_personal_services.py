"""The QCMR personal services table, O-3: positions, Class 100 and overtime by department.

The table prints in two forms, and its captions choose the form, never its quarter. The in-year
form prints the actuals of the three years before the edition's, a YEAR TO DATE group of target,
actual and their difference, then the adopted budget, the target budget, the departmental
projection and the projection's two differences. The year-end form prints no YEAR TO DATE
group, so eight columns, in every Q4 from FY2011 (QOBL-Q28). Each "(Over) Under" column is a
budget less the projection or the actual. A column's caption is the words printed over its own
values, and the projection's two differences add the heading "Departmental Projection (Over)
Under" that prints once over both. YEAR TO DATE, FULL YEAR and the fiscal year print over groups
of columns and join no caption.

Each department prints as a block: a heading with no value, then Full-Time Positions, Class 100
Total and Class 100 Overtime (QOBL-Q12). The last block is TOTAL GENERAL FUND (QOBL-Q13). A
section of the rows file ``datadesk/data/rows/qcmr_personal_services.toml`` is a block, and
`block_schema` gives each its heading and its metric rows. A sub-block that prints under
its department, such as Common Pleas Court under the First Judicial District, is a breakdown
section of its parent, listed with the years it prints (QOBL-Q14). The positions rows print
counts under the dollar captions, so a row override gives them their unit (QOBL-Q27).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from itertools import pairwise
from re import compile
from typing import assert_never

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import EXACT, CheckSet, ChildrenSum, Kinds, RowDifference, declare
from checkedtables.columns import ColumnSpec, Era, NumberFormat
from checkedtables.kinds import ValueKind
from checkedtables.lines import Line, PageLines, has_values, page_lines
from checkedtables.pages import BodyRule, PageRun, find_runs, only_run, slice_body
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import RowDef, RowSchema, match_rows, stray_findings
from checkedtables.table import Finding, RowKey, RowKind, Severity, TableId
from checkedtables.text import normalize_label, parse_label, split_line_prefix, squash
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import (
    Basis,
    Derived,
    Meaning,
    MeasureSet,
    MeasureSpec,
    RowMeasure,
    Scope,
    Stated,
)
from datadesk.core.records import blank_cells, declared_run, illegible_pages, reread_headers
from datadesk.core.tables.qcmr_common import period_findings, prints_band
from datadesk.core.vocab import How, Kind, Version, Window

TABLE = "qcmr_personal_services"
_WHOLE = NumberFormat(decimals=0)
_YEAR_TO_DATE = r"YEAR\s+TO\s+DATE"
_PROJECTION = r"Departmental\s+Projection"


def _column(name: str, caption: str, group: str | None = None) -> ColumnSpec:
    return ColumnSpec(name, caption, ValueKind.MONEY, _WHOLE, group=group)


# QOBL-Q30: each prior year prints "FY 11 Year End Actual", the last of them "FY 16 Unaudited
# Actual" in the first quarters of some years and "FY 20 Actual" in others. The three share
# one caption and bind left to right.
_PRIOR = r"FY\s+\d{2}\s+(?:Year\s+End\s+|Unaudited\s+)?Actual"
_PRIORS = (
    _column("actual_fy3", _PRIOR),
    _column("actual_fy2", _PRIOR),
    _column("actual_fy1", _PRIOR),
)
_OVER_UNDER = rf"{_PROJECTION}\s+\(Over\)\s+Under"
# On the scans of FY2007 Q3 to FY2008 Q2 OCR reads some "Target" as "Targot". On page 25 of FY2007
# Q3 it reads one "Budget" as "Budgot", and on page 34 of FY2007 Q4 one "Budgt." as "Budgl.".
_TARGET = r"Targ[eo]t"
# On the scan of FY2011 Q2 the "Target" of the year to date's difference runs a point into the
# lane of the year to date's actual.
_YTD = (
    _column("ytd_target", rf"{_TARGET}\s+Budg[eo]t\s+Plan"),
    _column("ytd_actual", r"Actual(?:\s+Target)?"),
    _column("ytd_variance", rf"Actual\s+\(Over\)\s+Under\s+{_TARGET}\s+Budg(?:et|[tl]\.)"),
)
# A scan draws no rule, so a column binds the lane whose caption matches it longest, and the
# two differences take the shorter captions "Adopted" and "Target" under their group's caption,
# as Table O-2's do. On the scan of FY2014 Q1 the "Budgt." of the year to date's difference runs
# into the lane of the adopted budget.


def _full_year(target: str) -> tuple[ColumnSpec, ...]:
    """Return the columns of the FULL YEAR group, whose target's caption differs by era."""
    return (
        _column("adopted", r"Adopted\s+(?:Budgt\.\s+)?Budget"),
        _column("target", target),
        _column("projection", rf"Year\s+End\s+{_PROJECTION}"),
        _column("projection_vs_adopted", r"Adopted", _OVER_UNDER),
        _column("projection_vs_target", _TARGET, _OVER_UNDER),
    )


# Eight scans from FY2011 Q2 to FY2013 Q4 print the target as "Original Target Budget" or
# "Current Target Budget", the qualifier on a header line above "Target". A caption is read from
# the lowest header line from which its regex still matches, so a regex that left the qualifier
# optional would drop it. Each form has a second era, whose target needs the qualifier.
_QUALIFIER = r"\b(?:Original|Current)\b"
_PLAIN = _full_year(rf"{_TARGET}\s+Budget")
_QUALIFIED = _full_year(rf"{_QUALIFIER}\s+{_TARGET}\s+Budget")
ERAS = (
    Era(
        "in_year",
        signature=(_YEAR_TO_DATE, _PROJECTION),
        columns=(*_PRIORS, *_YTD, *_PLAIN),
        expected=(date(2006, 7, 1), None),
        excludes=(_QUALIFIER,),
    ),
    Era(
        "year_end",
        signature=(_PROJECTION,),
        columns=(*_PRIORS, *_PLAIN),
        expected=(date(2011, 4, 1), None),
        excludes=(_YEAR_TO_DATE, _QUALIFIER),
    ),
    Era(
        "in_year_qualified",
        signature=(_YEAR_TO_DATE, _PROJECTION, _QUALIFIER),
        columns=(*_PRIORS, *_YTD, *_QUALIFIED),
        expected=(date(2010, 10, 1), date(2013, 3, 31)),
    ),
    Era(
        "year_end_qualified",
        signature=(_PROJECTION, _QUALIFIER),
        columns=(*_PRIORS, *_QUALIFIED),
        expected=(date(2011, 4, 1), date(2013, 6, 30)),
        excludes=(_YEAR_TO_DATE,),
    ),
)
_DIFFERENCES = (
    ("ytd_variance", "ytd_target", "ytd_actual"),
    ("projection_vs_adopted", "adopted", "projection"),
    ("projection_vs_target", "target", "projection"),
)
_FY = Window.FISCAL_YEAR
_MEANINGS: tuple[tuple[str, Meaning], ...] = (
    ("actual_fy3", Stated(Kind.ACTUAL, _FY, year=-3)),
    ("actual_fy2", Stated(Kind.ACTUAL, _FY, year=-2)),
    ("actual_fy1", Stated(Kind.ACTUAL, _FY, year=-1)),
    ("ytd_target", Stated(Kind.BUDGET, Window.FISCAL_YTD, version=Version.TARGET)),
    ("ytd_actual", Stated(Kind.ACTUAL, Window.FISCAL_YTD)),
    ("ytd_variance", Derived(How.DIFFERENCE, of=("ytd_target", "ytd_actual"))),
    ("adopted", Stated(Kind.BUDGET, _FY, version=Version.ADOPTED)),
    ("target", Stated(Kind.BUDGET, _FY, version=Version.TARGET)),
    ("projection", Stated(Kind.PROJECTION, _FY)),
    ("projection_vs_adopted", Derived(How.DIFFERENCE, of=("adopted", "projection"))),
    ("projection_vs_target", Derived(How.DIFFERENCE, of=("target", "projection"))),
)
# QOBL-Q12: the metric rows of a block, in print order, each with its key part and
# its labels. ENT-Q06: Textract misreads them on the scans of FY2007 Q3 and Q4, FY2008 Q2 and
# FY2014 Q2, which print each one as the text editions do, and each misreading after the first label
# holds in the words of those four files alone.
_METRICS = (
    (
        "positions",
        (
            "Full-Time Positions",
            "Fuß-Time Positions",
            "Full-Timo Positions",
            "Ful-Time Positions",
            "Fuß-Tlme Positions",
        ),
    ),
    (
        "class_100",
        (
            "Class 100 Total Oblig./Approp.",
            "Class 100 Total Obilg./Approp.",
            "Class 100 Total Obtig./Approp.",
        ),
    ),
    (
        "overtime",
        (
            "Class 100 Overtime Oblig./Approp.",
            "Class 100 Overtimo Oblig./Approp.",
            "Class 100 Overlime Oblig./Approp.",
            "Class 100 Overtime Oblig./Aporop.",
        ),
    ),
)
_POSITIONS = (("metric", "positions"),)
_CLASS_100_ALONE = frozenset({RowKey.of(line="non_rep_exempt_compensation_package")})


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of a form, which mean the same in every edition that prints it.

    The three actuals are of the three fiscal years before the edition's, the YEAR TO DATE
    group runs from July 1 to the edition's period end, and the target is the budget the City
    manages to, beside the adopted one. Each difference is its budget less the projection or
    the actual. A column is a flow of dollars, and on a ``metric=positions`` row a count of
    positions at a point in time, with the same meaning (QOBL-Q27).
    """
    meanings = dict(_MEANINGS)
    columns = tuple(
        MeasureSpec(column.name, meanings[column.name], "USD", Decimal(1), Basis.FLOW)
        for column in era.columns
    )
    positions = tuple(
        RowMeasure(_POSITIONS, spec.column, replace(spec, unit="positions", basis=Basis.POINT))
        for spec in columns
    )
    return MeasureSet(columns, positions)


def block_schema(sections: RowSchema) -> RowSchema:
    """Return the closed schema of an edition's blocks, from the sections of its rows file.

    Each section gives a heading row, with the section's key, labels and entity, and a row of
    each metric, keyed by the section's key and ``metric``, which matches only inside the
    section's block. A section that prints Class 100 Total alone, as FY2013 Q1's Non-Rep/Exempt
    Compensation Package, gives that one metric row. A metric row has its section's kind, and
    its parent is the same metric's row of the section's parent, or of the schema's root for a
    section with no parent. The root's own metric rows have no parent, and no heading has one.

    Parameters
    ----------
    sections : RowSchema
        The edition's sections, as ``schema_for`` narrows the rows file.

    Returns
    -------
    RowSchema
        The heading and the metric rows of each section, in file order, with no root.
    """
    rows: list[RowDef] = []
    for section in sections.rows:
        above = section.parent if section.parent is not None else sections.root
        heading = RowDef(
            section.key,
            RowKind.HEADING,
            section.labels,
            presence=section.presence,
            entity=section.entity,
        )
        rows.append(heading)
        alone = section.key in _CLASS_100_ALONE
        for metric, labels in _METRICS[1:2] if alone else _METRICS:
            parent = None if above is None or section.key == above else _of(above, metric)
            rows.append(
                RowDef(
                    _of(section.key, metric),
                    section.kind,
                    labels,
                    parent=parent,
                    within=section.key,
                    presence=section.presence,
                    entity=section.entity,
                )
            )
    return RowSchema(sections.table, tuple(rows), None, sections.drop, sections.truncation)


def _of(section: RowKey, metric: str) -> RowKey:
    return RowKey.of(**dict(section.parts), metric=metric)


# On the scans OCR reads "O-3" as "0-3", "0.3" or "D-3", and on page 26 of FY2007 Q4 as two
# letters of the Arabic script. It reads the title as "CITY.", the date as "SEPTEMBER 30. 2007",
# some "e" of the captions as "o" or "é", "Budgt." as "Budgl.", and the slash of "Department /
# Category" in FY2012 Q4 as "I". On the other scans "Department / Category" is one OCR word,
# spaced or not, and so is "FY 05" on page 27 of FY2007 Q1.
_HEADER_WORD = compile(
    r"TABLE|[O0D][-.]3|\u062f\u0647|QUARTERLY|CITY\.?|MANAGERS|REPORT|PERSONAL|SERVICES|SUMMARY|GENERAL|FUND"
    r"|FOR|THE|PERIOD|ENDING|FISCAL|YEAR|Year|FY(?: \d\d)?|TO|DATE|FULL|End|Actual|Unaudited"
    r"|Original|Current|Targ[eo]t|Budg[eo]t|Budg[tl]\.|Plan|\(Over\)|Under|Adopted|Departmental|Projection"
    r"|Department|Cat[eoé]gory|/|I|D[eo]partm[eo]nt\s*/\s*(?:Cat[eoé]gory)?"
    r"|(?i:MARCH|JUNE|SEPTEMBER|DECEMBER)|\d+[,.]?"
)
# Shape 5 of docs/plans/step-08.md: a digit of the sideways page number joins a heading or a
# metric row, as "2 3 Mayor's Office of Transportation" in FY2017 Q1, or prints alone. On the
# scans OCR reads that page number as "-20-" on a row, as "-21-" or "-24-" on a line of its own
# under the rows, which would seed a lane of its own (risk 6), and as "I" on three rows of FY2013
# Q3, as on the scans of Table P-1 (QPOS-Q08).
_LINE_NO = r"-?\d{1,2}-?|I"


def _starts_body(line: Line) -> bool:
    """Return whether a line holds a word that no line of the title or the captions prints.

    The first body line of a page is a heading, which may wrap, as "Mayor's Office of
    Community", so the test reads the header's words and not the schema's names. A heading
    that names no section then starts the body too, and its block is an ``unknown_row``.
    """
    return any(
        any(glyph.isalnum() for glyph in word.text) and not _HEADER_WORD.fullmatch(word.text)
        for word in line.words
    )


_BODY = BodyRule(start=_starts_body, stop=None, drop=(r"^Note:",), prefix=_LINE_NO)
_LAYOUT = Layout(TABLE, ERAS, _BODY)


@dataclass(frozen=True, slots=True)
class _Metric:
    """A metric line, which may open a block below its heading."""

    line: Line
    metric: str


@dataclass(frozen=True, slots=True)
class _Row:
    """Any other line that ends in a value, which a heading never holds."""

    line: Line


@dataclass(frozen=True, slots=True)
class _Plain:
    """A line with no value and no metric label: a heading, or a line of a note."""

    line: Line


_Read = _Metric | _Row | _Plain


def _read(line: Line) -> _Read:
    """Return what a body line is, read from its label with the line number taken off."""
    text = normalize_label(split_line_prefix(line, _LINE_NO)[1].text)
    metric = next(
        (
            key
            for key, labels in _METRICS
            for label in labels
            if f"{text} ".startswith(f"{normalize_label(label)} ")
        ),
        None,
    )
    if metric is not None:
        return _Metric(line, metric)
    if has_values(line):
        return _Row(line)
    return _Plain(line)


def _notes(lines: Sequence[Line], names: Mapping[str, frozenset[str]]) -> tuple[Line, ...]:
    """Return the body lines that are notes: every line with no value that heads no block.

    The lines with no value since the last metric row wait. A metric line takes the longest run
    of them, counted from the line right above it, that names a section whose block that metric
    opens, as its heading, so a heading that wraps over two lines is whole (shape 5). Full-Time
    Positions opens every block but one that prints Class 100 Total alone. Every other waiting
    line is a note, as the line of a FY2026 note that opens with no mark (fact 20). When no run
    matches above Full-Time Positions, the line right above stays a row, and `match_rows` gives
    it its ``unknown_row``. Lines still waiting at the end, below TOTAL GENERAL FUND, are notes.

    Parameters
    ----------
    lines : Sequence[Line]
        The body lines of every page, in order.
    names : Mapping[str, frozenset[str]]
        The heading names of the edition's sections by the metric that opens their block, as
        `_names` gives them.
    """
    notes: list[Line] = []
    waiting: list[Line] = []
    for line in lines:
        match _read(line):
            case _Metric(metric=metric):
                size = _heading_size(waiting, names.get(metric, frozenset()))
                if metric == "positions" and not size:
                    size = min(len(waiting), 1)
                notes += waiting[: len(waiting) - size]
                waiting = []
            case _Row():
                notes += waiting
                waiting = []
            case _Plain(line=plain):
                waiting.append(plain)
            case unreachable:
                assert_never(unreachable)
    return (*notes, *waiting)


def _heading_size(waiting: Sequence[Line], names: frozenset[str]) -> int:
    """Return how many of the last waiting lines make the block's heading.

    That is the longest run that one of `names` matches, or none.
    """
    for size in range(len(waiting), 0, -1):
        words = tuple(
            word for line in waiting[-size:] for word in split_line_prefix(line, _LINE_NO)[1].words
        )
        label = parse_label((), words)
        if label.norm in names or label.squash in names:
            return size
    return 0


def _without_notes(
    pages: Sequence[PageLines], names: Mapping[str, frozenset[str]]
) -> tuple[tuple[PageLines, ...], tuple[Line, ...]]:
    """Return the pages with their notes taken out, and the notes, read across every page."""
    body = tuple(line for page in pages for line in slice_body(page.lines, _BODY)[1])
    notes = _notes(body, names)
    taken = set(notes)
    kept = tuple(
        replace(page, lines=tuple(line for line in page.lines if line not in taken))
        for page in pages
    )
    return kept, notes


def _with_notes(cut: CutPages, notes: Sequence[Line]) -> CutPages:
    """Return the cut with each note among its page's furniture, so every word has a place."""
    pages = tuple(
        replace(page, furniture=(*page.furniture, *(n for n in notes if n.page == page.number)))
        for page in cut.pages
    )
    return replace(cut, pages=pages)


def _names(schema: RowSchema) -> dict[str, frozenset[str]]:
    """Return each heading label of a schema by the metric that opens its block.

    A block opens at the metric row right after its heading in `block_schema`. Each label is
    normalized and squashed, as `match_rows` reads it.
    """
    names: dict[str, set[str]] = {}
    for heading, first in pairwise(schema.rows):
        if heading.kind is RowKind.HEADING:
            norms = {normalize_label(text) for text in heading.labels}
            opens = names.setdefault(dict(first.key.parts)["metric"], set())
            opens |= {*norms, *(squash(norm) for norm in norms)}
    return {metric: frozenset(found) for metric, found in names.items()}


_FISCAL_YEAR = compile(r"(?:FISCAL\s+YEAR|FY)\s+(\d{4})(?!\d)")
_CAPTION_YEAR = compile(r"FY\s+(\d{2})(?!\d)")
_PRIOR_YEARS = (("actual_fy3", 3), ("actual_fy2", 2), ("actual_fy1", 1))


def _year_findings(cut: CutPages, ctx: ParseContext, subject: str) -> tuple[Finding, ...]:
    """Hold the years each page prints to the edition's fiscal year.

    A page prints its fiscal year as ``FISCAL YEAR 2014`` or ``FY 2016`` over its groups, and
    the year of each prior actual in that column's caption, as ``FY 11``. A fiscal year that
    is not the edition's, or a prior column whose caption does not print the year it is of, is
    a BLOCK ``heading_mismatch`` on its page.
    """
    findings: list[Finding] = []
    for page in cut.pages:
        years = {int(year) for line in page.header for year in _FISCAL_YEAR.findall(line.text)}
        captions = dict(page.binding.captions)
        wrong = [
            f"{column} prints FY {', '.join(printed) or 'no year'}"
            for column, back in _PRIOR_YEARS
            if (printed := _CAPTION_YEAR.findall(captions.get(column, "")))
            != [f"{(ctx.fiscal_year - back) % 100:02d}"]
        ]
        if years - {ctx.fiscal_year}:
            wrong.append(f"the headings print fiscal years {sorted(years)}")
        if wrong:
            message = f"{'; '.join(wrong)}, in fiscal year {ctx.fiscal_year}"
            findings.append(
                Finding(
                    Severity.BLOCK,
                    "heading_mismatch",
                    subject,
                    message,
                    page.number,
                    ctx.version.sha256,
                )
            )
    return tuple(findings)


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read Table O-3 from the words of a whole QCMR report.

    The run is the pages that a `TablePages` record names, or else the one run of pages whose
    two-line band prints TABLE O-3. A header word that OCR misread takes the word of its note
    (`reread_headers`). The notes come out of the body before the cut, so no note
    seeds a lane, and they go back as furniture (`_notes`). Each page's header chooses its form
    by its captions, and its title and years must be the edition's. The rows match the
    edition's blocks (`block_schema`). A value cell that prints no word is BLOCK
    ``blank_cell`` unless a BLANK_CELL note names it (`blank_cells`).

    Returns
    -------
    ParseResult
        `Parsed` with the table, the cut it was assembled from, every finding, sorted, and the
        ids of the records used. `Failed` with the one finding when no run, or more than one,
        prints the band, or when the cut stops, and with every finding when the assembly builds
        no table.
    """
    schema = block_schema(ctx.schema(TABLE))
    pages = tuple(page_lines(page) for page in doc.pages)
    declared, pages_used = declared_run(ctx.table_pages, TABLE)
    run = declared or only_run(find_runs(pages, prints_band("O-3")), doc.sha256, TABLE)
    match run:
        case PageRun():
            pass
        case Finding():
            return Failed((run,))
        case _:
            assert_never(run)
    taken, unproven, reread = reread_headers(ctx.notes, doc.sha256, run.take(pages), _BODY)
    positional, notes_used = illegible_pages(ctx.notes, doc.sha256, taken)
    kept, notes = _without_notes(taken, _names(schema))
    cut = cut_pages(_LAYOUT, kept, ctx.period.end, positional)
    match cut:
        case CutPages():
            cut = _with_notes(cut, notes)
        case Finding():
            return Failed((cut,))
        case _:
            assert_never(cut)
    matched = match_rows(cut.raws, schema)
    built = assemble(TableId(TABLE), cut, matched.rows, ctx.cell_records)
    subject = f"{doc.sha256[:8]}:{TABLE}"
    findings = (
        *unproven,
        *cut.findings,
        *period_findings(cut, ctx, subject),
        *_year_findings(cut, ctx, subject),
        *matched.findings,
        *built.findings,
        *stray_findings(cut.raws),
    )
    if built.table is None:
        return Failed(tuple(sorted(findings)))
    blanks, blanks_used = blank_cells(built.table, ctx.notes)
    used = built.used | notes_used | reread | pages_used | blanks_used
    return Parsed((built.table,), (cut,), tuple(sorted((*findings, *blanks))), used)


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the checks of Table O-3, all exact, since it prints whole positions and dollars.

    In every row each printed difference is its budget less the projection or the actual. In
    every column each metric of TOTAL GENERAL FUND is the sum of that metric over the
    departments (QOBL-Q13), and each department with sub-blocks is the sum of them, at WARN,
    since the First Judicial District and Public Health miss theirs in 30 sums of the 50 text
    editions (QOBL-Q39, fact 21). A department with no sub-block in an edition is no parent
    there, so the second sum skips it.
    """
    (form,) = (candidate for candidate in ERAS if candidate.name == era)
    columns = tuple(column.name for column in form.columns)
    checks = declare(TABLE, tolerance=EXACT)
    for result, minuend, subtrahend in _DIFFERENCES:
        if result in columns:
            checks = checks.add(
                RowDifference(result, minuend=minuend, subtrahend=subtrahend, result=result)
            )
    return checks.add(
        ChildrenSum("departments_add_up", parents=Kinds((RowKind.TOTAL,)), columns=columns)
    ).add(
        ChildrenSum(
            "parent_is_sub_blocks",
            parents=Kinds((RowKind.ITEM,)),
            columns=columns,
            severity=Severity.WARN,
        )
    )
