from collections import Counter
from dataclasses import replace

import pytest
from packages.datadesk.tests.core.editions import repo
from tests.bib_statements import (
    DATASET,
    SCHEDULE,
    SUMMARY,
    checked,
    codes_of,
    edition,
    every_book,
    evidence,
    lines_of,
    parsed,
    statement_page,
    tables_of,
)
from tests.test_bib_history_scans import SCANS, records_of
from tests.test_bib_revenue_schedule import labeled, shown
from tests.test_panel_reads import read_by_ocr

from checkedtables.cells import Reading
from checkedtables.kinds import SourceKind
from checkedtables.table import Row, Severity, Table
from checkedtables.text import normalize_label
from datadesk.core.context import ParseContext, Parsed, ParsedDocument
from datadesk.core.ocr import ocr_pages
from datadesk.core.records import NoteKind
from datadesk.core.release.plan import edition_rows
from datadesk.core.tables.bib_revenue_schedule import SCAN_GRAMMAR, grammar_for

# Fact 3 of docs/plans/step-11.md: the pages of the summary and of the schedules in each scan.
DECLARED = {2011: (15, 39), 2012: (15, 40), 2013: (15, 39), 2014: (14, 38), 2015: (14, 38)}
# BIB-Q80: the words of an owner that OCR misread on a labeled page.
MISREAD = {
    "Behavioral Health I Intellectual Disability": "Behavioral Health / Intellectual Disability"
}


def result_of(document: ParsedDocument) -> Parsed:
    assert isinstance(document.result, Parsed), document.result
    return document.result


def table(name: str, year: int, page: int) -> Table:
    (only,) = tables_of(checked(parsed(name, year, statement_page(year, page))), name)
    return only


def without_notes(ctx: ParseContext) -> ParseContext:
    return replace(ctx, notes=())


def without_blank_notes(ctx: ParseContext) -> ParseContext:
    kept = tuple(note for note in ctx.notes if note.kind is not NoteKind.BLANK_CELL)
    return replace(ctx, notes=kept)


def test_the_scans_declare_73_and_194_pages() -> None:
    declared = {
        year: tuple(len(ocr_pages(records_of(year, table))) for table in (SUMMARY, SCHEDULE))
        for year in SCANS
    }
    assert declared == DECLARED
    assert tuple(map(sum, zip(*declared.values(), strict=True))) == (73, 194)


def as_labeled(of: Table, row: Row, page: int) -> tuple[str, ...]:
    """Return a row as the list of labeled rows gives it, with each dash as the page prints it.

    OCR read a dash as ":" in some cells, and left the dash out of some labels, which their
    normalized form leaves out too.
    """
    at, fund, category, number, owner, refinement, label, *cells = shown(of, row, str(page))
    dashes = ["--" if cell in (":", ";", "I") else cell for cell in cells[:6]]
    named = MISREAD.get(owner, owner), refinement, normalize_label(label)
    return (at, fund, category, number, *named, *dashes, *cells[6:])


@pytest.mark.parametrize(("year", "page"), [(2011, 26), (2011, 27), (2011, 31), (2015, 51)])
def test_a_scan_schedule_page_parses_with_the_scan_grammar(year: int, page: int) -> None:
    words = statement_page(year, page)
    assert words.source.kind is SourceKind.OCR
    assert grammar_for(words) is SCAN_GRAMMAR
    document = parsed(SCHEDULE, year, words)
    assert codes_of(document) == []
    of = table(SCHEDULE, year, page)
    printed = {str(row.key) for row in of.rows}
    # A row whose total stands on a later page has no parent on this one.
    held = [
        (*line[:6], normalize_label(line[6]), *line[7:-1], line[-1] if line[-1] in printed else "")
        for line in labeled(year)
        if line[0] == str(page)
    ]
    assert len(held) == {26: 31, 27: 28, 31: 23, 51: 23}[page]
    assert [as_labeled(of, row, page) for row in lines_of(of)] == held


@pytest.mark.enable_socket
def test_every_schedule_page_of_the_scans_parses_with_the_scan_grammar() -> None:
    listed = {
        (line["edition"], line["fund"], line["category"], int(line["page"])): int(line["rows"])
        for line in evidence("step-11/pages.tsv")
        if line["table"] == SCHEDULE and line["edition"] in {edition(year) for year in SCANS}
    }
    found: dict[tuple[str, str, str, int], int] = {}
    for year in SCANS:
        (document,) = [each for each in every_book()[year].parsed if each.table == SCHEDULE]
        result = result_of(document)
        numbers = {page.number for cut in result.cuts for page in cut.pages}
        assert numbers == {page.number for page in document.doc.pages}
        assert all(grammar_for(page) is SCAN_GRAMMAR for page in document.doc.pages)
        assert [each for each in result.findings if each.severity is Severity.BLOCK] == [], year
        for of in tables_of(every_book()[year], SCHEDULE):
            instance = dict(of.id.instance)
            for row in lines_of(of):
                at = edition(year), instance["fund"], instance["category"], row.page
                found[at] = found.get(at, 0) + 1
    assert len(listed) == 194
    assert found == listed


@pytest.mark.parametrize(("page", "number"), [(26, "-13-"), (27, "-14- -"), (31, "-18-")])
def test_the_page_number_between_dashes_is_furniture(page: int, number: str) -> None:
    (cut,) = result_of(parsed(SCHEDULE, 2011, statement_page(2011, page))).cuts
    (only,) = cut.pages
    foot = [line for line in only.furniture if line.words[0].box.top > 750]
    assert " ".join(line.text for line in foot) == number


def test_a_scan_reads_the_pages_that_its_records_list_and_no_other() -> None:
    page = statement_page(2011, 26)

    def unlisted(ctx: ParseContext) -> ParseContext:
        records = tuple(
            replace(each, pages=tuple(at for at in each.pages if at != 26))
            for each in ctx.table_pages
        )
        return replace(ctx, table_pages=records)

    assert len(result_of(parsed(SCHEDULE, 2011, page)).tables) == 1
    assert result_of(parsed(SCHEDULE, 2011, page, change=unlisted)).tables == ()
    assert result_of(parsed(SUMMARY, 2011, page)).tables == ()


def test_the_budget_caption_of_fy2014_page_53_is_read_by_its_note() -> None:
    page = statement_page(2014, 53)
    captions = {each.name: each.caption for each in table(SCHEDULE, 2014, 53).columns}
    assert captions["budget"] == "FY 20143 BUDGET"
    assert codes_of(parsed(SCHEDULE, 2014, page)) == []
    assert codes_of(parsed(SCHEDULE, 2014, page, change=without_notes)) == ["heading_mismatch"]


def test_the_fund_of_fy2015_page_54_is_read_by_its_note() -> None:
    page = statement_page(2015, 54)
    of = table(SCHEDULE, 2015, 54)
    assert dict(of.id.instance)["fund"] == "phl_fund_grants_revenue"
    assert codes_of(parsed(SCHEDULE, 2015, page)) == []
    assert codes_of(parsed(SCHEDULE, 2015, page, change=without_notes)) == ["unknown_fund"]


def test_the_change_of_fy2015_page_69_is_dated_by_its_notes() -> None:
    page = statement_page(2015, 69)
    of = table(SUMMARY, 2015, 69)
    captions = {each.name: each.caption for each in of.columns}
    assert (captions["increase"], captions["percent"]) == ("AMOUNT", "%")
    dated = parsed(SUMMARY, 2015, page), parsed(SUMMARY, 2015, page, change=without_notes)
    assert [codes_of(each).count("heading_mismatch") for each in dated] == [0, 2]


OPEN_FIELDS = (
    "edition",
    "page",
    "table",
    "row",
    "column",
    "ocr",
    "published",
    "reading",
)


@pytest.mark.enable_socket
def test_each_listed_cell_is_published_as_the_panel_left_it_and_no_other_has_a_record() -> None:
    released = Counter(
        (
            row.edition_id,
            str(row.page),
            f"{row.table}|{row.table_instance}",
            row.row_key,
            row.column,
            row.printed or "",
            "" if row.value is None else str(row.value),
            str(row.reading),
        )
        for year in SCANS
        for row in edition_rows(every_book()[year], repo().catalog.dataset(DATASET), ())
        if row.reading is not Reading.DIRECT or row.printed is None
    )
    assert released == Counter(
        tuple(line[field] for field in OPEN_FIELDS) for line in evidence("step-11/open-cells.tsv")
    )


@pytest.mark.enable_socket
def test_each_cell_that_prints_nothing_stops_its_book_without_its_note() -> None:
    found = Counter()
    for year in SCANS:
        for document in every_book()[year].parsed:
            pages = read_by_ocr(document.doc).pages
            again = parsed(document.table, year, *pages, change=without_blank_notes)
            for finding in result_of(again).findings:
                if finding.severity is not Severity.BLOCK:
                    continue
                _, of, row = finding.subject.split(":", 2)
                column, _, _ = finding.message.partition(" ")
                found[edition(year), str(finding.page), of, row, column, finding.code] += 1
    assert found == Counter(
        (*(line[field] for field in ("edition", "page", "table", "row", "column")), "blank_cell")
        for line in evidence("step-11/open-cells.tsv")
        if line["reads"] == "blank"
    )
    assert found.total() == 11


def test_the_notes_count_the_dashes_that_ocr_read_otherwise_and_the_ones_it_missed() -> None:
    notes = repo().catalog.dataset(DATASET).notes
    dashes = Counter(
        line["table"].partition("|")[0]
        for line in evidence("step-11/scan_dashes.tsv")
        if line["read"] not in ("--", "")
    )
    (read,) = [note for note in notes if "printed holds what it read" in note]
    assert f"in {dashes[SUMMARY]} rows of {SUMMARY} and {dashes[SCHEDULE]} of {SCHEDULE}" in read
    missed = Counter(
        (line["table"].partition("|")[0], line["edition"][4:8], line["page"])
        for line in evidence("step-11/open-cells.tsv")
        if (line["ocr"], line["prints"]) == ("", "--")
    )
    assert missed == {
        (SCHEDULE, "2011", "59"): 2,
        (SUMMARY, "2011", "78"): 1,
        (SUMMARY, "2013", "73"): 4,
    }
    (unread,) = [note for note in notes if "OCR read no word" in note]
    assert "no word in seven cells" in unread
    assert "reading is reviewed" in unread
    assert "one on page 78 of the FY2011 book and four on page 73 of the FY2013 book" in unread
    assert "two on page 59 of the FY2011 book" in unread
