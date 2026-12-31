from collections import Counter
from csv import DictReader
from dataclasses import replace
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import pytest
from packages.datadesk.tests.core.editions import repo
from tests.test_collections_common import kept, word
from tests.test_registry_data import REPO
from tests.wage_reports import (
    DECEMBER_2022,
    JANUARY_2014,
    JANUARY_2016,
    REPORTS,
    SCAN,
    SEPTEMBER_2021,
    WAGE,
    Report,
    checked,
    checked_as,
    context,
    document,
    table,
    version,
    with_page,
    with_text,
)

from checkedtables.cells import Amount, Blank, Unreadable
from checkedtables.checks.acks import Gate
from checkedtables.kinds import UnreadableReason
from checkedtables.table import Finding, Row, RowKind, Severity
from datadesk.core.context import Failed, Parsed, ParseResult
from datadesk.core.domain import EditionKey, Period
from datadesk.core.measures import dated_as, period_of, scope_for
from datadesk.core.release.plan import edition_rows
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.tables.wage_industry import ERAS, measures, parse, period_kind
from datadesk.core.vocab import How, Window

COLUMNS = (
    "local_tax",
    "local_tax_prior1",
    "local_tax_prior2",
    "local_tax_prior3",
    "pct_current",
    "pct_prior1",
    "pct_prior2",
    "annualized",
    "change",
)
GROWTHS = COLUMNS[4:8]
FAMIS = "line=famis"


def test_a_piece_of_a_label_is_dropped_and_a_mark_under_a_joined_one_stays() -> None:
    # WAGE-Q43: page 3 of January 2016 prints Nursing&Personal so, and its amounts without commas.
    joined, first = word("Nursing&Personal", 40, 0), word("Nursing", 40, 1)
    mark, last = word("&", 75, 2), word("Personal", 80, 3)
    assert kept(joined, first, mark, last) == ["Nursing", "&", "Personal"]
    assert kept(word("20885659", 270, 0), word("20,885,659", 270, 1)) == ["20,885,659"]
    assert kept(word("Taxpayer", 65, 0), word("p", 80, 1), word("y", 90, 2)) == ["Taxpayer"]


def window_of(value: object) -> str | None:
    return value.window if isinstance(value, Report) else None


def labeled(report: Report) -> list[dict[str, str]]:
    path = REPO / f"docs/evidence/labeled/{WAGE}.tsv"
    with path.open(encoding="utf-8", newline="") as file:
        lines = DictReader(file, delimiter="\t")
        own = report.edition(), str(report.page)
        return [line for line in lines if (line["edition"], line["page"]) == own]


def periods(report: Report) -> list[str]:
    built = table(report)
    scope, _ = scope_for(version(report), built.id, frozenset(COLUMNS), ())
    own = measures(ERAS[0], scope)
    spans = [period_of(dated_as(own, built.rows[0].key, column), scope) for column in COLUMNS]
    return [f"{span.start}/{span.end}" for span in spans]


def released(report: Report) -> dict[tuple[str, str], ReleaseRow]:
    rows = edition_rows(checked(report), repo().catalog.dataset(WAGE), ())
    return {(row.row_key, row.column): row for row in rows}


@pytest.mark.parametrize("report", REPORTS, ids=window_of)
def test_each_fixture_page_cuts_the_cells_of_its_labeled_file(report: Report) -> None:
    captions, periods, *lines = labeled(report)
    built, rows = table(report), released(report)
    assert {(line["sha256"], line["page"], line["window"]) for line in lines} == {
        (document(report).sha256, str(report.page), report.window)
    }
    assert tuple(column.name for column in built.columns) == COLUMNS
    first = str(built.rows[0].key)
    for place, column in enumerate(built.columns, 1):
        cell = rows[first, column.name]
        assert column.caption == cell.caption_printed == captions[str(place)]
        assert f"{cell.period_start}/{cell.period_end}" == periods[str(place)], column
    assert [line["row_label"] for line in lines] == [row.label.printed for row in built.rows]
    for line, row in zip(lines, built.rows, strict=True):
        for place, column in enumerate(COLUMNS, 1):
            assert (rows[str(row.key), column].printed or "") == line[str(place)], (row.key, column)


@pytest.mark.parametrize(("report", "commas"), [(SCAN[0], 14), (SCAN[1], 0)])
def test_each_page_of_the_scan_cuts_the_cells_of_its_labeled_file(
    report: Report, commas: int
) -> None:
    captions, dated, *lines = labeled(report)
    built = table(report)
    assert [line["row_label"] for line in lines] == [row.label.printed for row in built.rows]
    assert [column.caption for column in built.columns] == [
        captions[str(place)] for place in range(1, 10)
    ]
    assert [dated[str(place)] for place in range(1, 10)] == periods(report)
    misread = []
    for line, row in zip(lines, built.rows, strict=True):
        for place, cell in enumerate(row.cells, 1):
            seen, printed = "" if isinstance(cell, Blank) else cell.text, line[str(place)]
            if seen != printed:
                assert COLUMNS[place - 1] in GROWTHS, (row.key, place)
                misread.append((seen, printed))
    assert [seen for seen, _ in misread] == [text.replace(".", ",") for _, text in misread]
    assert len(misread) == commas


@pytest.mark.parametrize("report", REPORTS, ids=window_of)
def test_each_fixture_page_passes_its_sums_with_no_finding(report: Report) -> None:
    edition = checked(report)
    (parsed,) = edition.parsed
    assert isinstance(parsed.result, Parsed)
    assert parsed.result.findings == ()
    assert edition.gate.passed, edition.gate
    assert edition.gate.covered == ()


GROWTH_OF = {
    "pct_current": (0, 1),
    "pct_prior1": (1, 2),
    "pct_prior2": (2, 3),
    "annualized": (0, 3),
}


def growth(row: Row, column: str) -> str:
    """Return a growth as the taxes of its row give it, to the tenth of a percent."""
    taxes = [cell.printed for cell in row.cells[:4] if isinstance(cell, Amount)]
    later, earlier = GROWTH_OF[column]
    ratio = (taxes[later] / taxes[earlier]) ** (1 / Decimal(earlier - later))
    return f"{((ratio - 1) * 100).quantize(Decimal('0.1'), ROUND_HALF_UP)}%"


def test_the_scan_passes_with_109_growths_that_a_record_leaves_blank_and_no_other_cell() -> None:
    pages = tuple(page for report in SCAN for page in document(report).pages)
    edition = checked_as(SCAN[0], replace(document(SCAN[0]), pages=pages))
    (tables,) = (each.tables for each in edition.parsed)
    assert [len(table.rows) for table in tables] == [54, 54]
    assert edition.gate == Gate((), (), (), (), (), (), ())
    records = {
        record.id: record
        for file in repo().records.files
        for record in file.readings
        if record.table == WAGE
    }
    blank = {
        cell.accepted_by: (table, row, column.name, cell)
        for table in tables
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if isinstance(cell, Unreadable)
    }
    assert blank.keys() == records.keys()
    assert {record.reading for record in records.values()} == {None}
    columns = Counter(column for _, _, column, _ in blank.values())
    assert columns == {"pct_current": 29, "pct_prior1": 31, "pct_prior2": 25, "annualized": 24}
    assert Counter((row.page, cell.reason) for _, row, _, cell in blank.values()) == {
        (1, UnreadableReason.GROUPING): 14,
        (1, UnreadableReason.REVIEWED_NULL): 47,
        (2, UnreadableReason.REVIEWED_NULL): 48,
    }
    printed = {
        (report.page, line["row_label"], place): line[str(place + 1)]
        for report in SCAN
        for line in labeled(report)[2:]
        for place in range(9)
    }
    for _, row, column, _ in blank.values():
        label, place = row.label.printed, COLUMNS.index(column)
        assert growth(row, column) == printed[row.page, label, place], (label, column)


MANUFACTURING, TOTAL = "industry=manufacturing", "line=total"
PHARMACEUTICALS = f"{MANUFACTURING}|sub_industry=pharmaceuticals"


@pytest.mark.parametrize(
    ("printed", "changed", "failures"),
    [
        (
            "1,816,867",
            "1,816,967",
            {
                ("lines_add_up", MANUFACTURING, "local_tax"),
                ("change", PHARMACEUTICALS, "change"),
            },
        ),
        (
            "10,602,647",
            "10,602,747",
            {
                ("lines_add_up", MANUFACTURING, "local_tax_prior1"),
                ("lines_add_up", TOTAL, "local_tax_prior1"),
                ("change", MANUFACTURING, "change"),
            },
        ),
        ("$155,027,470", "$155,027,570", {("lines_add_up", TOTAL, "local_tax_prior3")}),
        ("$9,030,478", "$9,030,578", {("change", FAMIS, "change")}),
    ],
    ids=["a_sub_industry", "an_industry", "the_total", "famis"],
)
def test_a_changed_cell_fails_each_sum_it_stands_in(
    printed: str, changed: str, failures: set[tuple[str, str, str]]
) -> None:
    gate = checked_as(JANUARY_2014, with_text(JANUARY_2014, {printed: changed})).gate
    keys = [result.key for result in gate.blocking]
    assert {(key.check_id, str(key.row), key.column) for key in keys} == failures
    assert gate.findings == ()


def blocks(result: ParseResult) -> list[tuple[str, int | None]]:
    assert {found.severity for found in result.findings} <= {Severity.BLOCK}
    return [(found.code, found.page) for found in result.findings]


def test_a_tax_captioned_with_another_year_blocks_unless_its_note_says_so() -> None:
    # Table 2 of December 2022 prints Oct-Dec 2023 to 2020 over the quarters of 2022 to 2019.
    ctx, doc = context(DECEMBER_2022), document(DECEMBER_2022)
    result = parse(doc, ctx)
    assert isinstance(result, Parsed)
    assert result.used == {note.id for note in ctx.notes}
    assert (len(ctx.notes), blocks(result)) == (4, [])
    assert blocks(parse(doc, replace(ctx, notes=ctx.notes[1:]))) == [("heading_mismatch", 2)]
    elsewhere = tuple(replace(note, page=3) for note in ctx.notes)
    assert blocks(parse(doc, replace(ctx, notes=elsewhere))) == [("heading_mismatch", 2)] * 4


def test_a_note_corrects_the_caption_that_the_window_is_read_from() -> None:
    # Table 3 of August and of September 2014 prints the month over each calendar year to date.
    ctx, doc = context(JANUARY_2014), document(JANUARY_2014)
    note = replace(context(DECEMBER_2022).notes[0], doc_sha256=doc.sha256, page=1)
    note = replace(note, printed="Jan 2014", value="CYTD 2014")
    result = parse(doc, replace(ctx, notes=(note,)))
    assert isinstance(result, Failed)
    assert blocks(result) == [("heading_mismatch", 1)]


def test_a_first_caption_that_starts_left_of_its_amounts_keeps_every_word() -> None:
    # September 2021 prints the Jul of Jul - Sep 2021 15.9 points left of the widest amount.
    doc = document(JANUARY_2014)
    (page,) = doc.pages
    at = next(i for i, word in enumerate(page.words) if word.text == "Jan")
    left = min(word.box.x0 for word in page.words if word.text == "$173,081,924") - 15.9
    caption = page.words[at]
    moved = replace(caption, box=replace(caption.box, x0=left, x1=left + 15))
    words = (*page.words[:at], moved, *page.words[at + 1 :])
    result = parse(replace(doc, pages=(replace(page, words=words),)), context(JANUARY_2014))
    assert isinstance(result, Parsed)
    assert (result.findings, result.tables) == ((), checked(JANUARY_2014).parsed[0].tables)


def test_a_page_is_a_table_a_chart_or_a_finding() -> None:
    ctx = context(JANUARY_2014)
    chart = with_page(JANUARY_2014, "Total", "PICA", "&", "City", "Wage", "Tax", "-", "Monthly")
    other = with_page(JANUARY_2014, "Wage", "Tax", "by", "Industry")
    results = parse(chart, ctx), parse(other, ctx)
    assert [blocks(result) for result in results] == [[], [("page_unknown", 2)]]
    for result in results:
        assert isinstance(result, Parsed)
        assert len(result.tables) == 1


def test_a_second_table_of_one_window_fails() -> None:
    result = parse(with_page(JANUARY_2014), context(JANUARY_2014))
    assert isinstance(result, Failed)
    assert blocks(result) == [("several_runs", 2)]


def test_the_record_of_the_scans_pages_is_used() -> None:
    (pages,) = (
        pages for file in repo().records.files for pages in file.table_pages if pages.table == WAGE
    )
    assert (pages.first, pages.last) == (1, 2)
    here = replace(pages, doc_sha256=document(JANUARY_2014).sha256)
    result = parse(document(JANUARY_2014), replace(context(JANUARY_2014), table_pages=(here,)))
    assert isinstance(result, Parsed)
    assert result.used == {pages.id}


MONTH, YEAR_TO_DATE = "Table 1: Wage Tax by Industry-", "Table 2: Wage Tax by Industry-"


@pytest.mark.parametrize(
    ("title", "header", "end", "window", "start"),
    [
        (f"{MONTH}June", "Jun-21", date(2021, 6, 30), Window.MONTH, date(2021, 6, 1)),
        (
            f"{YEAR_TO_DATE}Fiscal Year to Date (July thru June)",
            "FYTD 2016",
            date(2016, 6, 30),
            Window.FISCAL_YTD,
            date(2015, 7, 1),
        ),
        (
            "Table 3: Wage Tax by Industry-Calendar Year to Date (Jan-Jun)",
            "CYTD 2021",
            date(2021, 6, 30),
            Window.CALENDAR_YTD,
            date(2021, 1, 1),
        ),
        (
            "Table 4: City of Philadelphia Wage Tax by Industry- 1st Quarter (Apr,May,Jun)",
            "April-Jun 16",
            date(2016, 6, 30),
            Window.QUARTER,
            date(2016, 4, 1),
        ),
        (
            f"{MONTH}July-September",
            "Jul-Sep 2021",
            date(2021, 9, 30),
            Window.QUARTER,
            date(2021, 7, 1),
        ),
        (
            f"{MONTH}July-September",
            "FYTD 2025",
            date(2024, 9, 30),
            Window.FISCAL_YTD,
            date(2024, 7, 1),
        ),
        (
            f"{MONTH}July-December",
            "FYTD 2022",
            date(2021, 12, 31),
            Window.FISCAL_YTD,
            date(2021, 7, 1),
        ),
    ],
)
def test_the_title_and_the_first_caption_give_the_window(
    title: str, header: str, end: date, window: Window, start: date
) -> None:
    report = replace(version(JANUARY_2014), edition=edition_of(end))
    assert period_kind(title, header, report) == (window, Period(start, end))


@pytest.mark.parametrize(
    ("title", "header"),
    [
        (f"{MONTH}May", "Jun 2016"),
        (f"{MONTH}June", "May 2016"),
        (f"{MONTH}June", "FYTD 2016"),
        (f"{YEAR_TO_DATE}Fiscal Year to Date (July thru May)", "FYTD 2016"),
        (f"{YEAR_TO_DATE}Fiscal Year to Date (July thru June)", "CYTD 2016"),
        (f"{YEAR_TO_DATE}Calendar Year to Date (January thru June)", "FYTD 2016"),
        (f"{YEAR_TO_DATE}Calendar Year to Date (January thru June)", "Jun 2016"),
        (f"{YEAR_TO_DATE}Quarter (April-June)", "FYTD 2016"),
        (f"{MONTH}January-June", "Jan-Jun 2016"),
        (f"{MONTH}", "Jun 2016"),
    ],
)
def test_a_title_and_a_caption_that_name_no_window_of_the_report_block(
    title: str, header: str
) -> None:
    report = replace(version(JANUARY_2014), edition=edition_of(date(2016, 6, 30)))
    found = period_kind(title, header, report)
    assert isinstance(found, Finding)
    assert (found.severity, found.code) == (Severity.BLOCK, "heading_mismatch")


def edition_of(end: date) -> EditionKey:
    return EditionKey(WAGE, Period(end.replace(day=1), end))


def test_the_measures_of_a_table_are_of_its_own_window_and_years() -> None:
    starts = {
        JANUARY_2014: date(2011, 1, 1),
        JANUARY_2016: date(2012, 7, 1),
        SEPTEMBER_2021: date(2018, 1, 1),
        DECEMBER_2022: date(2019, 10, 1),
    }
    for report, start in starts.items():
        oldest = released(report)[TOTAL, "local_tax_prior3"]
        end = report.end.replace(year=report.end.year - 3)
        assert (oldest.period_start, oldest.period_end, oldest.unit) == (start, end, "USD")
        assert (oldest.kind, oldest.basis) == ("actual", "flow")
    rows = released(JANUARY_2016)
    famis = rows[FAMIS, "local_tax_prior1"]
    assert (famis.value, famis.row_kind) == (Decimal(978_474_201), RowKind.MEMO)
    assert {column: rows[TOTAL, column].how for column in COLUMNS[4:]} == {
        "pct_current": How.PERCENT_CHANGE,
        "pct_prior1": How.PERCENT_CHANGE,
        "pct_prior2": How.PERCENT_CHANGE,
        "annualized": How.ANNUAL_GROWTH,
        "change": How.DIFFERENCE,
    }
