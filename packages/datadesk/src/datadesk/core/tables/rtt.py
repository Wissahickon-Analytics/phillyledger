"""The realty transfer tax reports: six printed forms, each over a property and a location zone.

A page prints the same transactions twice, by property type and by location, in one of six forms:
a grid of three months, a month against two years before, or a quarter, a fiscal year to date, a
fiscal year or a calendar year against the year before (RTT-Q19, Q20). Each form is one table, so
that a file never prints a table under two eras, and its two zones are the table's instances. Every
column comes as a pair, the count of recorded transactions and the City's tax on them.

The FAMIS zone and the pages of top transactions are not read (RTT-Q14).
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from itertools import product
from re import compile
from types import MappingProxyType
from typing import assert_never

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import (
    EXACT,
    Absolute,
    CellSel,
    CellsEqual,
    CheckSet,
    ChildrenSum,
    Kinds,
    PerOperand,
    RowDifference,
    RowSum,
    declare,
)
from checkedtables.columns import ColumnSpec, Era, NumberFormat, lanes_from_rules
from checkedtables.kinds import Density, PercentSign, ValueKind
from checkedtables.lines import Line, PageLines, lines_text, page_lines
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPage, CutPages, Layout, cut_pages
from checkedtables.rows import RawRow, match_rows, starts_known_row, stray_findings
from checkedtables.table import Finding, RowKey, RowKind, Severity, Table, TableId
from checkedtables.text import normalize_label
from checkedtables.words import Document
from datadesk.core.context import ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import (
    Basis,
    Derived,
    Meaning,
    MeasureSet,
    MeasureSpec,
    NotPublished,
    Scope,
    Stated,
    period_of,
)
from datadesk.core.periods import MONTHS, fiscal_quarter
from datadesk.core.records import NoteKind, blank_cells
from datadesk.core.vocab import How, Kind, Quantity, Window

DATASET = "rtt"
GRID = "monthly_grid"
QUARTER = "quarter"
PROPERTY = "property"
LOCATION = "location"
_FAMIS = "famis"
_HEADINGS = (
    (PROPERTY, compile(r"Realty Transfer Tax by Property Type")),
    (LOCATION, compile(r"Realty Transfer Tax by Location")),
    (_FAMIS, compile(r"Comparison with FAMIS|FAMIS Total Transfer Tax")),
)
# The rows file keys a class by its section, and each zone prints its own sections (RTT-Q33).
_SECTIONS = MappingProxyType(
    {
        PROPERTY: ("non_residential", "residential", "vacant_land"),
        LOCATION: ("center_city", "other_neighborhoods"),
    }
)
_TOTAL = RowKey.of(line="total")
_SINCE = date(2013, 3, 31)
_TOP = compile(r"Top \d+ Transactions")
_COLUMNS = compile(r"# of records")
_LAST_ROW = compile(r"Void")
_YEAR = compile(r"20\d\d")
_WORD = compile(r"[a-z]{3,}")
_CHANGE = compile(r"(% )?Diff")


def _pair(name: str, kind: ValueKind | None = None) -> tuple[ColumnSpec, ColumnSpec]:
    """Return the two columns of a pair, whose captions print once over each pair of a page.

    A voided line may print cents, as on page 2 of March 2013, so no count of decimals is declared.
    """
    if kind is ValueKind.PERCENT:
        fmt = NumberFormat(None, PercentSign.OPTIONAL)
        return (
            ColumnSpec(f"records{name}", "# of records", kind, fmt, density=Density.SPARSE),
            ColumnSpec(f"tax{name}", "local tax", kind, fmt, density=Density.SPARSE),
        )
    return (
        ColumnSpec(f"records{name}", "# of records", ValueKind.COUNT),
        ColumnSpec(f"tax{name}", "local tax", ValueKind.MONEY, NumberFormat(decimals=None)),
    )


def _compared(name: str, signature: str, back: Sequence[int] = (1,)) -> Era:
    """Return a form that prints a period, the same period of each year before, and the changes."""
    columns = [*_pair("")]
    for year in back:
        columns += _pair(f"_prior{year}")
    for year in back:
        columns += _pair(f"_change{year}")
        columns += _pair(f"_pct{year}", ValueKind.PERCENT)
    return Era(name, (signature,), tuple(columns), (_SINCE, None))


ERAS = (
    Era(
        GRID,
        (r"(?m)^Monthly 20\d\d \(",),
        (*_pair("_month1"), *_pair("_month2"), *_pair("_month3"), *_pair("_quarter")),
        (_SINCE, None),
    ),
    _compared("monthly_comparison", r"(?m)^Monthly Comparison$", (1, 2)),
    _compared(QUARTER, r"(?m)^Quarterly Comparison$"),
    _compared("fytd", r"(?m)^(Table 3: Fiscal Year to Date|Fiscal Year to Date|FYTD Comparison)$"),
    _compared("fiscal_year", r"(?m)Fiscal Year Comparison$"),
    _compared("calendar_year", r"(?m)Calendar Year Comparison$"),
)
_WINDOWS = MappingProxyType(
    {
        "monthly_comparison": Window.MONTH,
        QUARTER: Window.QUARTER,
        "fytd": Window.FISCAL_YTD,
        "fiscal_year": Window.FISCAL_YEAR,
        "calendar_year": Window.CALENDAR_YEAR,
    }
)


def table_name(era: str) -> str:
    """Return the name of the table that one printed form is, such as ``rtt_quarter``."""
    return f"{DATASET}_{era}"


def split_zones(lines: Sequence[Line]) -> tuple[tuple[str, tuple[Line, ...]], ...]:
    """Cut a page's lines at its property, location and FAMIS headings.

    Each zone runs from its heading to the next one or to the foot of the page. The FAMIS zone
    stands under the location zone, and between the two zones on page 2 of December 2021 and March
    2022. The lines above the first heading are in no zone.
    """
    heads = [
        (at, zone)
        for at, line in enumerate(lines)
        for zone, heading in _HEADINGS
        if heading.match(line.text)
    ]
    ends = [*(at for at, _ in heads[1:]), len(lines)]
    return tuple((zone, tuple(lines[at:end])) for (at, zone), end in zip(heads, ends, strict=False))


def printed_on(era: str, doc: Document) -> frozenset[int]:
    """Return the pages that print a zone in one form, by the form's title."""
    zones, _ = _zones(doc)
    return frozenset(page.number for named, _, page in zones if named.name == era)


def series_id(table: TableId) -> TableId:
    """Name a zone alike in every form, so a report's prior year meets the year's own report."""
    return TableId(DATASET, table.instance)


def parse(era: Era, doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the property and location zones that one form prints in a report.

    Every column's caption is held to the days that the column covers in the edition
    (`_caption_findings`), since each form prints its captions under one pair of words alone.

    Returns
    -------
    ParseResult
        `Parsed` with one table for each zone of the form, none in a file that does not print it.
        A page that prints no form that `ERAS` names, and no list of top transactions, is a BLOCK
        ``unnamed_form`` of every form's parse.
    """
    zones, findings = _zones(doc)
    read = [_read_zone(era, zone, page, ctx) for named, zone, page in zones if named is era]
    return Parsed(
        tuple(table for part in read for table in part.tables),
        tuple(cut for part in read for cut in part.cuts),
        tuple(sorted((*findings, *(finding for part in read for finding in part.findings)))),
        frozenset(record for part in read for record in part.used),
    )


def _zones(doc: Document) -> tuple[list[tuple[Era, str, PageLines]], list[Finding]]:
    """Return each property and location zone of a file, with its form, and each page of neither."""
    found: list[tuple[Era, str, PageLines]] = []
    findings: list[Finding] = []
    for page in map(page_lines, doc.pages):
        zones = [(zone, lines) for zone, lines in split_zones(page.lines) if zone != _FAMIS]
        named = [
            (era, zone, replace(page, lines=lines))
            for zone, lines in zones
            for era in ERAS
            if compile(era.signature[0]).search(lines_text(lines))
        ]
        found += named
        listed = any(_TOP.match(line.text) for line in page.lines)
        if len(named) != len(zones) or not (zones or listed):
            message = "it names no form of the realty transfer tables and lists no transactions"
            subject = f"{doc.sha256[:8]}:{DATASET}"
            findings.append(
                Finding(Severity.BLOCK, "unnamed_form", subject, message, page.number, doc.sha256)
            )
    return found, findings


def _read_zone(era: Era, zone: str, page: PageLines, ctx: ParseContext) -> Parsed:
    """Read one zone of a page as a table, or give the finding that stops its cut.

    A vertical rule stands on each side of every column in all 252 zones, so the lanes are the
    spaces between the rules that cross the line of the captions, all but the first, which holds
    the labels. No lane comes from the body, so the ZIP codes that head Center City seed none
    (F019), and neither does an ``n/a`` that prints at the left of its column.
    """
    source = ctx.schema(DATASET)
    sections = (None, *_SECTIONS[zone])
    rows = tuple(row for row in source.rows if dict(row.key.parts).get("section") in sections)
    schema = replace(source, table=table_name(era.name), rows=rows)
    headings = frozenset(
        normalize_label(text) for row in rows if row.kind is RowKind.HEADING for text in row.labels
    )
    titles = next((line for line in page.lines if _COLUMNS.match(line.text)), page.lines[0])
    lanes = lanes_from_rules(page.rules, titles.box)[1:]
    layout = Layout(
        schema.table,
        (era,),
        BodyRule(starts_known_row(schema), lambda line: _LAST_ROW.match(line.text) is not None),
        lanes=lambda _: lanes,
    )
    cut = cut_pages(layout, (page,), ctx.period.end)
    if isinstance(cut, Finding):
        return Parsed((), (), (cut,), frozenset())
    cut = _whole_captions(cut, headings)
    mismatched, excused = _caption_findings(era, cut.pages[0], ctx)
    matched = match_rows(cut.raws, schema)
    table_id = TableId(schema.table, (("zone", zone),))
    built = assemble(table_id, cut, matched.rows, ctx.cell_records)
    findings = (
        *cut.findings,
        *mismatched,
        *stray_findings(cut.raws),
        *matched.findings,
        *built.findings,
    )
    if built.table is None:
        return Parsed((), (), findings, frozenset())
    blanks, noted = blank_cells(built.table, ctx.notes)
    return Parsed((built.table,), (cut,), (*findings, *blanks), built.used | excused | noted)


def _whole_captions(cut: CutPages, headings: frozenset[str]) -> CutPages:
    """Return the cut with every caption and every label whole.

    A period prints once over each pair of columns, so the caption of the records of a quarter is
    ``Total Jan - Mar 2013 # of records``.
    """
    (page,) = cut.pages
    pairs = [lane for _, lane in page.binding.columns if lane is not None][::2]
    periods: list[list[str]] = [[] for _ in pairs]
    for word in page.header[-3:][0].words:
        middle = (word.box.x0 + word.box.x1) / 2
        periods[sum(pair.x0 < middle for pair in pairs[1:])].append(word.text)
    captions = tuple(
        (name, " ".join((*periods[at // 2], caption)))
        for at, (name, caption) in enumerate(page.binding.captions)
    )
    binding = replace(page.binding, captions=captions)
    raws = tuple(_whole_label(raw, headings) for raw in page.raws)
    return replace(cut, binding=binding, pages=(replace(page, binding=binding, raws=raws),))


def _whole_label(raw: RawRow, headings: frozenset[str]) -> RawRow:
    """Give a row's label the words that run on over the first columns.

    The heading of Center City lists its ZIP codes over them (F019), and no heading prints a value.
    A label may end in the first column, as ``87, 77,78)`` does on page 1 of December 2014. A count
    prints as one word there, or after a ``$`` as the location total of June 2017 does, so the words
    before it are the label's.
    """
    printed = (*raw.label_words, *(word for _, cell in raw.cells for word in cell), *raw.stray)
    words = tuple(sorted(printed, key=lambda word: word.box.x0))
    if normalize_label(" ".join(word.text for word in words)) in headings:
        cells = tuple((name, ()) for name, _ in raw.cells)
        return replace(raw, label_words=words, cells=cells, stray=())
    (name, first), *others = raw.cells
    count = 2 if len(first) > 1 and first[-2].text == "$" else 1
    label = (*raw.label_words, *first[:-count])
    return replace(raw, label_words=label, cells=((name, first[-count:]), *others))


def _caption_findings(
    era: Era, page: CutPage, ctx: ParseContext
) -> tuple[tuple[Finding, ...], frozenset[str]]:
    """Hold the period printed over each column to the days that the column covers.

    A change names no days, only the two years it compares, and most reports leave those out. Some
    years to date print a wrong year, as page 2 of August 2020 prints ``July 2019 - August 2020``
    over the pair of 2020 (RTT-Q24). A HEADER_MISPRINT note on the page, whose `printed` is a year
    that the page prints and whose `value` is the right one, excuses it. A note names no column, so
    it excuses each one that prints that year in place of that other.

    Returns
    -------
    tuple[tuple[Finding, ...], frozenset[str]]
        A BLOCK ``heading_mismatch`` for each column that prints another period and that no note
        excuses, with the subject ``"<doc sha8>:<column>"``, and the ids of the notes that excused
        one.
    """
    notes = {
        (int(note.printed), int(note.value)): note.id
        for note in ctx.notes
        if note.kind is NoteKind.HEADER_MISPRINT and note.page == page.number
    }
    captions = dict(page.binding.captions)
    table = TableId(table_name(era.name))
    scope = Scope(ctx.version.edition, table, frozenset(captions), ctx.period.end)
    meanings = {spec.column: spec.meaning for spec in measures(era, scope).columns}
    findings: list[Finding] = []
    used: set[str] = set()
    for column, caption in captions.items():
        printed = [int(year) for year in _YEAR.findall(caption)]
        match meanings[column]:
            case Derived(how=how, of=of):
                right = [_days(meanings[name], scope).end.year for name in of]
                change = _CHANGE.match(caption)
                holds = change is not None and (change[1] is None) == (how is How.DIFFERENCE)
                printed = printed or right
            case Stated() | NotPublished() as meaning:
                days = _days(meaning, scope)
                right = [days.start.year, days.end.year]
                months = _months(caption)
                holds = months[:1] + months[-1:] == [days.start.month, days.end.month]
                printed = printed[:1] + printed[-1:]
                if " FY " in caption:
                    printed = [printed[0] - 1, printed[0]]
            case _ as unreachable:
                assert_never(unreachable)
        wrong = {pair for pair in zip(printed, right, strict=False) if pair[0] != pair[1]}
        if holds and len(printed) == len(right) and wrong <= notes.keys():
            used |= {notes[pair] for pair in wrong}
            continue
        doc = ctx.version.sha256
        subject = f"{doc[:8]}:{column}"
        message = f"the caption over {column} is {caption!r}, another period than its own"
        findings.append(
            Finding(Severity.BLOCK, "heading_mismatch", subject, message, page.number, doc)
        )
    return tuple(findings), frozenset(used)


def _days(meaning: Meaning, scope: Scope) -> Period:
    """Return the days that a column covers, the quarter for the grid's total."""
    stated = meaning if isinstance(meaning, Stated) else Stated(Kind.ACTUAL, Window.QUARTER)
    return period_of(stated, scope)


def _months(caption: str) -> list[int]:
    """Return the months that a caption names, whole or cut short as ``Sept`` and ``JUL`` are."""
    return [
        number
        for word in _WORD.findall(caption.lower())
        for name, number in MONTHS.items()
        if name.startswith(word)
    ]


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the pairs of one form: the count of recorded transactions and the local tax.

    A grid's three months are those of its edition's quarter. Its quarter prints again as the
    first pair of the quarterly comparison, so the grid's own is not published, and `cross_checks`
    holds the two equal (call 13 of ``docs/plans/step-10.md``). A quarter, a month and a calendar
    year are of the calendar year of the edition's end, and a year to date and a fiscal year of
    its fiscal year (RTT-Q41).
    """
    meanings: dict[str, Meaning] = {}
    for of, quantity in (("records", Quantity.TRANSACTIONS), ("tax", None)):
        if era.name == GRID:
            _, quarter = fiscal_quarter(scope.edition.period.end)
            for nth in (1, 2, 3):
                meanings[f"{of}_month{nth}"] = Stated(
                    Kind.ACTUAL, Window.MONTH, month=3 * (quarter - 1) + nth, quantity=quantity
                )
            meanings[f"{of}_quarter"] = NotPublished("the quarterly comparison prints it again")
            continue
        own = Stated(Kind.ACTUAL, _WINDOWS[era.name], quantity=quantity)
        meanings[of] = own
        for back in (1, 2):
            prior = f"{of}_prior{back}"
            meanings[prior] = replace(own, year=-back)
            meanings[f"{of}_change{back}"] = Derived(How.DIFFERENCE, (of, prior), dated_by=of)
            meanings[f"{of}_pct{back}"] = Derived(How.PERCENT_CHANGE, (of, prior), dated_by=of)
    units = {ValueKind.COUNT: "transactions", ValueKind.MONEY: "USD", ValueKind.PERCENT: "percent"}
    return MeasureSet(
        tuple(
            MeasureSpec(
                column.name, meanings[column.name], units[column.kind], Decimal(1), Basis.FLOW
            )
            for column in era.columns
        )
    )


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the sums of one form: each section and the total by its rows, and each change.

    The counts add exactly. The dollars are cents rounded one by one, and the section sums of the
    60 reports miss by up to 2, once on three parts, where half a dollar for each amount leaves no
    room for 2. So those sums take a flat bound under 3. The voided line adds into no total. The
    percents are unchecked, as a rate has no relation that holds it (design section 17.3), but
    `cross_checks` holds those of the total.
    """
    (columns,) = (each.columns for each in ERAS if each.name == era)
    totals = Kinds((RowKind.SUBTOTAL, RowKind.TOTAL))
    checks = declare(table_name(era), tolerance=PerOperand(Decimal(1)))
    for of, kind, sums, across in (
        ("records", ValueKind.COUNT, EXACT, EXACT),
        ("tax", ValueKind.MONEY, Absolute(Decimal(3)), None),
    ):
        names = tuple(column.name for column in columns if column.kind is kind)
        checks = checks.add(ChildrenSum(f"{of}_add_to_totals", totals, names, tolerance=sums))
        if era == GRID:
            total = f"{of}_quarter"
            months = tuple(name for name in names if name != total)
            checks = checks.add(RowSum(f"{total}_is_its_months", total, months, tolerance=across))
        for back in (1, 2):
            if (change := f"{of}_change{back}") in names:
                checks = checks.add(
                    RowDifference(change, of, f"{of}_prior{back}", change, tolerance=across)
                )
    return checks


def cross_checks(tables: Sequence[Table]) -> CheckSet:
    """Declare that a report prints each total and each quarter the same in its two places.

    The total of the property zone is that of the location zone in every column of every form, the
    percents too (RTT-Q44). The quarter's pair of the monthly grid is the first pair of the
    quarterly comparison on every line but the voided one, whose dashes keep no value (RTT-Q39).
    Both are exact. A form with one zone, a zone with no total and a grid with no quarterly
    comparison each leave a cell that no table holds, which stops the gate.
    """
    checks = declare("rtt_cross_checks", tolerance=EXACT)
    columns = {
        table.id.name: [column.name for column in table.columns if column.printed]
        for table in tables
    }
    for name, printed in columns.items():
        property_zone, location_zone = (
            TableId(name, (("zone", zone),)) for zone in (PROPERTY, LOCATION)
        )
        for column in printed:
            checks = checks.add(
                CellsEqual(
                    "zone_totals_agree",
                    (CellSel(property_zone, _TOTAL, column),),
                    (CellSel(location_zone, _TOTAL, column),),
                )
            )
    for grid in tables:
        if grid.id.name != table_name(GRID):
            continue
        quarter = TableId(table_name(QUARTER), grid.id.instance)
        rows = (row for row in grid.rows if row.kind not in (RowKind.HEADING, RowKind.MEMO))
        for row, of in product(rows, ("records", "tax")):
            checks = checks.add(
                CellsEqual(
                    "grid_quarter_is_the_quarter",
                    (CellSel(grid.id, row.key, f"{of}_quarter"),),
                    (CellSel(quarter, row.key, of),),
                )
            )
    return checks
