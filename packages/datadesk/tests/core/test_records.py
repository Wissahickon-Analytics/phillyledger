from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from checkedtables.cells import Amount, Blank, Cell
from checkedtables.checks.acks import match_acknowledgments
from checkedtables.checks.engine import CheckReport
from checkedtables.kinds import Density, Grade, SourceKind, ValueKind
from checkedtables.labels import Label
from checkedtables.lines import PageLines, page_lines
from checkedtables.pages import BodyRule, PageRun
from checkedtables.records import (
    CorrectedReading,
    PanelReading,
    ReviewedReading,
    UntestedReading,
)
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.table import Column, Finding, Row, RowKey, RowKind, Severity, Table, TableId
from checkedtables.testing import doc_of, page_from_text
from checkedtables.words import Document, Page, Word
from datadesk.core.domain import Period
from datadesk.core.records import (
    EditionNote,
    EditionRecords,
    GlyphNames,
    NoteKind,
    RecordsFile,
    Renderer,
    RepoRecords,
    TablePages,
    Turn,
    WordSourcePlan,
    blank_cells,
    declared_run,
    drop_noted_lines,
    illegible_pages,
    label_printed,
    misplaced_labels,
    ocr_source,
    records_for,
    reread_headers,
    unread_places,
    unused_records,
)

SHA = Sha256("a" * 64)
OTHER = Sha256("b" * 64)
SCAN = WordSourcePlan("ws1", SHA, (), SourceKind.OCR, "a scan: no page has a text layer")
DECEMBER = Period(date(2007, 10, 1), date(2007, 12, 31))
PAGES = TablePages(
    "tp1", SHA, "qcmr_positions", 35, 36, Turn.QUARTER, "scan; no text to find the band"
)
ILLEGIBLE = EditionNote(
    "n1",
    NoteKind.HEADER_ILLEGIBLE,
    SHA,
    "qcmr_positions",
    36,
    "GENERAL FUND",
    "",
    "the header is a blur",
)


def test_a_table_pages_record_declares_the_run_of_its_table() -> None:
    assert declared_run((PAGES,), "qcmr_positions") == (PageRun(35, 36), frozenset({"tp1"}))


def test_no_record_of_the_table_declares_no_run() -> None:
    assert declared_run((), "qcmr_positions") == (None, frozenset())
    assert declared_run((PAGES,), "qcmr_cash") == (None, frozenset())


def test_two_records_of_one_table_are_refused() -> None:
    with pytest.raises(ValueError, match="qcmr_positions"):
        declared_run((PAGES, replace(PAGES, id="tp2")), "qcmr_positions")


@pytest.mark.parametrize(("first", "last"), [(0, 3), (5, 4), (-1, -1)])
def test_a_table_pages_record_needs_pages_in_order_from_page_1(first: int, last: int) -> None:
    with pytest.raises(ValueError, match="tp1"):
        replace(PAGES, first=first, last=last)


def test_a_one_page_table_pages_record_is_kept() -> None:
    assert declared_run((replace(PAGES, last=35),), "qcmr_positions")[0] == PageRun(35, 35)


RUNS = replace(PAGES, first=22, last=40, pages=(22, 24, 25, 40))


def test_a_table_pages_record_declares_the_pages_it_lists_or_else_its_whole_run() -> None:
    assert RUNS.numbers == (22, 24, 25, 40)
    assert PAGES.numbers == (35, 36)


@pytest.mark.parametrize(
    "pages",
    [
        pytest.param((22, 25, 24, 40), id="out_of_order"),
        pytest.param((22, 24, 24, 40), id="a_page_twice"),
        pytest.param((24, 40), id="not_from_the_first"),
        pytest.param((22, 24), id="not_to_the_last"),
    ],
)
def test_a_table_pages_record_refuses_a_list_that_does_not_climb_from_first_to_last(
    pages: tuple[int, ...],
) -> None:
    with pytest.raises(ValueError, match="tp1: the pages .* from 22 to 40"):
        replace(PAGES, first=22, last=40, pages=pages)


def test_a_page_between_two_runs_takes_no_turn_of_its_own() -> None:
    turned = replace(RUNS, other_turns=((24, Turn.HALF),))
    assert [turned.turn_of(page) for page in RUNS.numbers] == [
        Turn.QUARTER,
        Turn.HALF,
        Turn.QUARTER,
        Turn.QUARTER,
    ]
    with pytest.raises(ValueError, match="other turns"):
        replace(RUNS, other_turns=((23, Turn.HALF),))


def test_a_record_of_more_than_one_run_declares_no_one_run() -> None:
    whole = replace(PAGES, pages=(35, 36))
    assert declared_run((whole,), "qcmr_positions") == (PageRun(35, 36), frozenset({"tp1"}))
    with pytest.raises(ValueError, match="tp1"):
        declared_run((RUNS,), "qcmr_positions")


@pytest.mark.parametrize(
    ("turn", "other_turns"),
    [
        pytest.param(Turn.QUARTER, (), id="the_run"),
        pytest.param(Turn.NONE, ((36, Turn.HALF),), id="one_page"),
    ],
)
def test_a_page_that_pymupdf_drew_takes_no_turn(
    turn: Turn, other_turns: tuple[tuple[int, Turn], ...]
) -> None:
    drawn = replace(PAGES, turn=Turn.NONE, render=Renderer.PYMUPDF)
    assert drawn.numbers == (35, 36)
    with pytest.raises(ValueError, match="tp1"):
        replace(drawn, turn=turn, other_turns=other_turns)


def run_of(*numbers: int) -> tuple[PageLines, ...]:
    return tuple(page_lines(page_from_text("GENERAL FUND\nPolice 12", SHA, n)) for n in numbers)


def test_the_illegible_pages_are_the_header_illegible_notes_of_the_file_on_its_run() -> None:
    notes = (
        ILLEGIBLE,
        replace(ILLEGIBLE, id="n2", page=40),
        replace(ILLEGIBLE, id="n3", kind=NoteKind.DROP_LINE, page=41),
        replace(ILLEGIBLE, id="n4", doc_sha256=OTHER, page=42),
    )
    run = run_of(36, 40, 41, 42)
    assert illegible_pages(notes, SHA, run) == (frozenset({36, 40}), frozenset({"n1", "n2"}))
    assert illegible_pages(notes, OTHER, run) == (frozenset({42}), frozenset({"n4"}))


def test_a_header_illegible_note_names_no_page_off_the_run_or_on_no_page() -> None:
    for note in (ILLEGIBLE, replace(ILLEGIBLE, page=None)):
        assert illegible_pages((note,), SHA, run_of(35, 37)) == (frozenset(), frozenset())


def test_a_header_illegible_note_whose_text_its_page_does_not_print_names_no_page() -> None:
    for printed in ("GENERAL FUNDS", "", "Fire"):
        note = replace(ILLEGIBLE, printed=printed)
        assert illegible_pages((note,), SHA, run_of(36)) == (frozenset(), frozenset()), printed


def test_a_drop_line_note_drops_the_one_line_of_its_page_that_prints_its_text() -> None:
    note = replace(ILLEGIBLE, id="d1", kind=NoteKind.DROP_LINE, page=4, printed="(359,304,205)")
    text = "TOTAL GENERAL FUND 359,304,205\n(359,304,205)\nGRANTS REVENUE 26,521,089"
    lines = page_lines(page_from_text(text, SHA, 4)).lines
    assert drop_noted_lines(lines, (note,), 4) == ((lines[0], lines[2]), frozenset({"d1"}))
    for kept in (
        replace(note, page=3),
        replace(note, printed="359,304,205"),
        replace(note, kind=NoteKind.HEADER_ILLEGIBLE),
    ):
        assert drop_noted_lines(lines, (kept,), 4) == (lines, frozenset())
    twice = page_lines(page_from_text(f"{text}\n(359,304,205)", SHA, 4)).lines
    assert drop_noted_lines(twice, (note,), 4) == (twice, frozenset())


MISREAD = EditionNote(
    "h1",
    NoteKind.HEADER_MISREAD,
    SHA,
    "qcmr_personal_services",
    26,
    "FY 05 FY 08 FY 07",
    "FY 05 FY 06 FY 07",
    "OCR read an 8 for the 6",
)
POLICE = BodyRule(start=lambda line: line.text.startswith("Police"), stop=None)
AS_PRINTED = "FISCAL YEAR 2008\nFY 05 FY 06 FY 07 Actual\nPolice 12"
AS_READ = "FISCAL YEAR 2008\nFY 05 FY 08 FY 07 Actual\nPolice FY 05 FY 08 FY 07"


def lines_of(number: int, text: str) -> PageLines:
    return page_lines(page_from_text(text, SHA, number))


def texts(pages: tuple[PageLines, ...]) -> list[list[str]]:
    return [[line.text for line in page.lines] for page in pages]


def test_a_misread_heading_takes_its_note_s_words() -> None:
    run = (lines_of(25, f"#ocr\n{AS_PRINTED}"), lines_of(26, f"#ocr\n{AS_READ}"))
    of_another_file = replace(MISREAD, id="h2", doc_sha256=OTHER, page=25)
    pages, findings, used = reread_headers((MISREAD, of_another_file), SHA, run, POLICE)
    assert (findings, used) == ((), frozenset({"h1"}))
    assert pages[0] == run[0]
    assert texts(pages)[1] == [
        "FISCAL YEAR 2008",
        "FY 05 FY 06 FY 07 Actual",
        "Police FY 05 FY 08 FY 07",
    ]
    for now, before in zip(pages[1].lines, run[1].lines, strict=True):
        for word, was in zip(now.words, before.words, strict=True):
            assert replace(word, text=was.text) == was
    assert reread_headers((), SHA, run, POLICE) == (run, (), frozenset())


@pytest.mark.parametrize(
    ("other", "note"),
    [
        pytest.param(AS_READ, MISREAD, id="no_other_page_prints_the_words"),
        pytest.param(
            "FISCAL YEAR 2008\nPolice FY 05 FY 06 FY 07",
            MISREAD,
            id="another_page_prints_them_below_its_header",
        ),
        pytest.param("FY 05 FY 06\nFY 07 Actual\nPolice 12", MISREAD, id="another_page_wraps_them"),
        pytest.param(
            "FY 05 FY 06 FY 07 Actual\nPolice 12",
            replace(MISREAD, printed="FY 08", value="YEAR 2008"),
            id="its_page_alone_prints_them_on_another_line",
        ),
        pytest.param(AS_PRINTED, replace(MISREAD, page=24), id="a_page_off_the_run"),
        pytest.param(AS_PRINTED, replace(MISREAD, page=None), id="no_page"),
        pytest.param(
            AS_PRINTED,
            replace(MISREAD, printed="FY 05 FY 03 FY 07"),
            id="its_page_reads_no_such_words",
        ),
        pytest.param(
            AS_PRINTED,
            replace(MISREAD, printed="Police FY 05 FY", value="FY 05 FY 06"),
            id="its_page_reads_them_below_its_header",
        ),
        pytest.param(
            AS_PRINTED,
            replace(MISREAD, printed="FY", value="YEAR"),
            id="its_page_reads_them_more_than_once",
        ),
    ],
)
def test_a_header_note_that_no_other_page_prints_is_refused(other: str, note: EditionNote) -> None:
    run = (lines_of(25, f"#ocr\n{other}"), lines_of(26, f"#ocr\n{AS_READ}"))
    pages, findings, used = reread_headers((note,), SHA, run, POLICE)
    assert pages == run
    assert [(f.code, f.severity, f.subject, f.page) for f in findings] == [
        ("header_note_unproven", Severity.BLOCK, "aaaaaaaa:h1", note.page)
    ]
    assert used == {"h1"}


def test_two_header_notes_do_not_prove_each_other() -> None:
    run = (lines_of(25, f"#ocr\n{AS_READ}"), lines_of(26, f"#ocr\n{AS_READ}"))
    notes = (MISREAD, replace(MISREAD, id="h2", page=25))
    pages, findings, _ = reread_headers(notes, SHA, run, POLICE)
    assert pages == run
    assert [f.code for f in findings] == ["header_note_unproven"] * 2


def test_a_second_header_note_on_the_same_words_is_refused() -> None:
    run = (lines_of(25, f"#ocr\n{AS_PRINTED}"), lines_of(26, f"#ocr\n{AS_READ}"))
    second = replace(MISREAD, id="h2", printed="FY 08", value="FY 05")
    pages, findings, _ = reread_headers((MISREAD, second), SHA, run, POLICE)
    assert texts(pages)[1][1] == "FY 05 FY 06 FY 07 Actual"
    assert [(f.code, f.subject) for f in findings] == [("header_note_unproven", "aaaaaaaa:h2")]


def test_a_header_note_of_a_text_page_is_refused() -> None:
    run = (lines_of(25, AS_PRINTED), lines_of(26, AS_READ))
    pages, findings, _ = reread_headers((MISREAD,), SHA, run, POLICE)
    assert pages == run
    assert [(f.code, f.page) for f in findings] == [("header_note_unproven", 26)]


def test_a_header_note_gives_a_word_for_each_word_it_names() -> None:
    with pytest.raises(ValueError, match="h1"):
        replace(MISREAD, value="FY 05 FY 06")


GAP = "Fire 7\n\nPolice 12"
IN_THE_GAP = Box(0.0, 14.0, 84.0, 22.0)
LABEL = EditionNote(
    "l1",
    NoteKind.LABEL_UNREAD,
    SHA,
    "qcmr_obligations",
    24,
    "",
    "Human Services",
    "OCR read no word under the shade",
    RowKey.of(dept="phl_dept_human_services"),
    IN_THE_GAP,
)
NOTHING_SEEN = ReviewedReading(
    "r1", SHA, "qcmr_obligations", 24, IN_THE_GAP, SourceKind.OCR, "", None, "a shaded cell"
)
UNREAD = pytest.mark.parametrize(
    "record",
    [
        pytest.param(LABEL, id="note"),
        pytest.param(NOTHING_SEEN, id="record"),
        pytest.param(replace(NOTHING_SEEN, reading="--"), id="record_of_a_dash"),
    ],
)
type UnreadPlace = EditionNote | ReviewedReading


def placed(
    record: UnreadPlace, *pages: Page
) -> tuple[Document, tuple[Finding, ...], frozenset[str]]:
    notes, readings = ((record,), ()) if isinstance(record, EditionNote) else ((), (record,))
    return unread_places(doc_of(*pages), "qcmr_obligations", notes, readings)


def test_the_words_of_unread_places_are_new_words_of_their_page() -> None:
    before = doc_of(*(page_from_text(f"#ocr\n{GAP}", SHA, n) for n in (23, 24)))
    cell = replace(NOTHING_SEEN, box=Box(90.0, 14.0, 120.0, 22.0))
    of_others = (
        replace(LABEL, id="l2", doc_sha256=OTHER),
        replace(LABEL, id="l3", table="qcmr_cash"),
        replace(LABEL, id="l4", kind=NoteKind.DROP_LINE, row=None, box=None),
    )
    read = (replace(cell, id="r2", seen="12"), replace(cell, id="r3", table="qcmr_cash"))
    doc, findings, used = unread_places(
        before, "qcmr_obligations", (LABEL, *of_others), (cell, *read)
    )
    assert (findings, used) == ((), frozenset({"l1"}))
    assert doc.pages[0] == before.pages[0]
    assert doc.pages[1].words[:4] == before.pages[1].words
    assert doc.pages[1].words[4:] == (
        Word(WordRef(SHA, 24, 4), "Human", Box(0.0, 14.0, 30.0, 22.0), None, None, 0.0),
        Word(WordRef(SHA, 24, 5), "Services", Box(36.0, 14.0, 84.0, 22.0), None, None, 0.0),
        Word(WordRef(SHA, 24, 6), "", Box(90.0, 14.0, 120.0, 22.0), None, None, 0.0),
    )
    assert unread_places(before, "qcmr_obligations", of_others, read) == (before, (), frozenset())


@UNREAD
@pytest.mark.parametrize(
    "box",
    [
        pytest.param(Box(0.0, 24.0, 84.0, 36.0), id="over_two_words"),
        pytest.param(Box(19.0, 14.0, 84.0, 29.0), id="its_edge_near_the_middle_of_a_word"),
    ],
)
def test_an_unread_place_that_holds_a_word_of_ocr_is_refused(record: UnreadPlace, box: Box) -> None:
    page = page_from_text(f"#ocr\n{GAP}", SHA, 24)
    doc, findings, _ = placed(replace(record, box=box), page)
    assert doc == doc_of(page)
    assert [(f.code, f.severity, f.subject, f.page, f.doc_sha256) for f in findings] == [
        ("unread_place_unproven", Severity.BLOCK, f"aaaaaaaa:{record.id}", 24, SHA)
    ]
    assert placed(replace(record, box=IN_THE_GAP), page)[1] == ()


@UNREAD
def test_an_unread_place_of_a_text_page_is_refused(record: UnreadPlace) -> None:
    text = page_from_text(GAP, SHA, 24)
    doc, findings, _ = placed(record, text)
    assert doc == doc_of(text)
    assert [(f.code, f.subject) for f in findings] == [
        ("unread_place_unproven", f"aaaaaaaa:{record.id}")
    ]
    lacking = page_from_text(f"#ocr\n{GAP}", SHA, 23)
    assert [f.code for f in placed(record, lacking)[1]] == ["unread_place_unproven"]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        pytest.param({"id": " "}, "an id", id="a_blank_id"),
        pytest.param({"reason": ""}, "a reason", id="no_reason"),
        pytest.param({"pages": (0, 1)}, "page below 1", id="a_page_below_1"),
        pytest.param({"pages": (35, 34)}, "strictly ascending", id="pages_out_of_order"),
        pytest.param({"pages": (34, 34)}, "strictly ascending", id="a_page_twice"),
    ],
)
def test_a_word_source_plan_refuses_what_no_word_job_could_read(
    change: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        replace(SCAN, **change)


def test_a_word_source_plan_keeps_named_pages() -> None:
    assert replace(SCAN, pages=(34, 35)).pages == (34, 35)


def test_records_for_gives_the_word_sources_of_one_file_from_every_records_file() -> None:
    other = replace(SCAN, id="ws2", doc_sha256=OTHER)
    records = RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (SCAN,)), RecordsFile("qcmr_2008_03_31", (other,)))
    )
    assert records_for(records, SHA, DECEMBER) == EditionRecords((SCAN,))
    assert records_for(records, OTHER, DECEMBER) == EditionRecords((other,))
    assert records_for(records, Sha256("c" * 64), DECEMBER) == EditionRecords(())


def test_each_record_no_parse_used_is_a_block_finding_on_its_file() -> None:
    other = replace(SCAN, id="ws2")
    unused = Finding(
        Severity.BLOCK,
        "unused_record",
        "aaaaaaaa:ws2",
        "no parse used the word source record ws2",
        None,
        SHA,
    )
    assert unused_records(EditionRecords((SCAN, other)), frozenset({"ws1"})) == (unused,)
    assert unused_records(EditionRecords((SCAN, other)), frozenset({"ws1", "ws2"})) == ()


@pytest.mark.parametrize("turn", [45, 90, -90, 360, None])
def test_a_table_pages_record_refuses_a_turn_that_is_not_a_turn(turn: object) -> None:
    with pytest.raises(ValueError, match="is not a Turn"):
        replace(PAGES, turn=turn)


def test_a_page_with_a_turn_of_its_own_does_not_take_the_turn_of_the_run() -> None:
    turned = replace(PAGES, first=34, last=37, other_turns=((34, Turn.NONE), (36, Turn.HALF)))
    assert [turned.turn_of(page) for page in range(34, 38)] == [
        Turn.NONE,
        Turn.QUARTER,
        Turn.HALF,
        Turn.QUARTER,
    ]


@pytest.mark.parametrize(
    ("other_turns", "message"),
    [
        pytest.param(((34, Turn.HALF),), "from 35 to 36", id="a_page_before_the_run"),
        pytest.param(((37, Turn.HALF),), "from 35 to 36", id="a_page_after_the_run"),
        pytest.param(((36, Turn.HALF), (35, Turn.HALF)), "strictly ascending", id="out_of_order"),
        pytest.param(((35, Turn.HALF), (35, Turn.NONE)), "strictly ascending", id="two_turns"),
        pytest.param(((35, 180),), "180 is not a Turn", id="a_number"),
        pytest.param(((35, Turn.QUARTER),), "the run's own turn", id="the_turn_of_the_run"),
    ],
)
def test_a_table_pages_record_refuses_a_turn_of_a_page_it_cannot_use(
    other_turns: tuple[tuple[int, Turn], ...], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        replace(PAGES, other_turns=other_turns)


def test_records_for_gives_the_table_pages_of_one_file_beside_its_word_sources() -> None:
    other = replace(PAGES, id="tp2", doc_sha256=OTHER)
    records = RepoRecords(
        (
            RecordsFile("qcmr_2007_12_31", (SCAN,), (PAGES,)),
            RecordsFile("qcmr_2008_03_31", (), (other,)),
        )
    )
    assert records_for(records, SHA, DECEMBER) == EditionRecords((SCAN,), (PAGES,))
    assert records_for(records, OTHER, DECEMBER) == EditionRecords((), (other,))


ARIAL = GlyphNames(
    "g1", SHA, "BBBPJE+Arial-BoldMT", (OTHER,), ((3, " "), (20, "1"), (564, "fi")), "no map"
)


def test_the_glyph_names_of_a_file_stay_with_each_of_its_tables() -> None:
    other = replace(ARIAL, id="g2", doc_sha256=OTHER)
    records = RepoRecords(
        (
            RecordsFile("qcmr_2026_09_30", (), glyph_names=(ARIAL,)),
            RecordsFile("qcmr_2026_12_31", (), glyph_names=(other,)),
        )
    )
    own = records_for(records, SHA, DECEMBER)
    assert own == EditionRecords((), glyph_names=(ARIAL,))
    assert own.of_tables(frozenset({"qcmr_positions"})) == own
    assert records_for(records, OTHER, DECEMBER).glyph_names == (other,)


def test_an_unused_glyph_names_record_is_a_block_finding_on_its_file() -> None:
    records = EditionRecords((), glyph_names=(ARIAL,))
    (unused,) = unused_records(records, frozenset())
    assert (unused.severity, unused.code, unused.subject, unused.message, unused.doc_sha256) == (
        Severity.BLOCK,
        "unused_record",
        "aaaaaaaa:g1",
        "no parse used the glyph names record g1",
        SHA,
    )
    assert unused_records(records, frozenset({"g1"})) == ()


@pytest.mark.parametrize(
    ("change", "message"),
    [
        pytest.param({"id": " "}, "an id", id="a_blank_id"),
        pytest.param({"reason": ""}, "a reason", id="a_blank_reason"),
        pytest.param({"like": ()}, "a like file", id="no_like_file"),
        pytest.param({"names": ()}, "strictly ascending", id="no_name"),
        pytest.param({"names": ((-1, "a"),)}, "strictly ascending", id="a_code_below_0"),
        pytest.param({"names": ((3, "a"), (3, "b"))}, "strictly ascending", id="a_code_twice"),
        pytest.param({"names": ((4, "a"), (3, "b"))}, "strictly ascending", id="out_of_order"),
        pytest.param({"names": ((3, "a"), (4, ""))}, r"codes \[4\]", id="an_empty_text"),
        pytest.param({"names": ((3, "(cid:3)"),)}, r"codes \[3\]", id="a_font_code"),
    ],
)
def test_a_glyph_names_record_refuses_what_names_no_character(
    change: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        replace(ARIAL, **change)


def test_an_unused_table_pages_record_is_a_block_finding_on_its_file() -> None:
    unused = Finding(
        Severity.BLOCK,
        "unused_record",
        "aaaaaaaa:tp1",
        "no parse used the table pages record tp1",
        None,
        SHA,
    )
    assert unused_records(EditionRecords((SCAN,), (PAGES,)), frozenset({"ws1"})) == (unused,)


READING = ReviewedReading(
    "r1",
    SHA,
    "qcmr_positions",
    36,
    Box(1.0, 2.0, 3.0, 4.0),
    SourceKind.OCR,
    "2918",
    "291.8",
    "the crop",
)


def test_records_for_gives_the_notes_and_readings_of_one_file() -> None:
    note = replace(ILLEGIBLE, id="n2", doc_sha256=OTHER)
    reading = replace(READING, id="r2", doc_sha256=OTHER)
    records = RepoRecords(
        (
            RecordsFile("qcmr_2007_12_31", (SCAN,), (PAGES,), (ILLEGIBLE,), (READING,)),
            RecordsFile("qcmr_2008_03_31", (), (), (note,), (reading,)),
        )
    )
    assert records_for(records, SHA, DECEMBER) == EditionRecords(
        (SCAN,), (PAGES,), (ILLEGIBLE,), (READING,)
    )
    assert records_for(records, OTHER, DECEMBER) == EditionRecords((), (), (note,), (reading,))


def test_an_unused_note_or_reading_is_a_block_finding_on_its_file() -> None:
    records = EditionRecords((), (), (ILLEGIBLE,), (READING,))
    assert [(f.code, f.subject, f.message) for f in unused_records(records, frozenset())] == [
        ("unused_record", "aaaaaaaa:n1", "no parse used the note record n1"),
        ("unused_record", "aaaaaaaa:r1", "no parse used the reading record r1"),
    ]
    assert unused_records(records, frozenset({"n1", "r1"})) == ()


def test_an_unused_correction_is_an_unused_record() -> None:
    fix = CorrectedReading(
        "c1",
        SHA,
        "qcmr_positions",
        37,
        Box(0, 0, 9, 9),
        "63",
        "53",
        "ink",
        "owner",
        date(2026, 12, 11),
    )
    records = EditionRecords((), (), (), (READING, fix))
    unused = unused_records(records, frozenset({"r1"}))
    assert unused == (
        Finding(
            Severity.BLOCK,
            "unused_record",
            "aaaaaaaa:c1",
            "no parse used the correction record c1",
            None,
            SHA,
        ),
    )
    assert not match_acknowledgments(CheckReport((), unused), (), frozenset({SHA})).passed
    assert match_acknowledgments(CheckReport((), unused), (), frozenset({OTHER})).passed
    assert unused_records(records, frozenset({"r1", "c1"})) == ()
    file = RecordsFile("qcmr_2007_12_31", (), (), (), (fix,))
    assert records_for(RepoRecords((file,)), SHA, DECEMBER).readings == (fix,)
    assert records_for(RepoRecords((file,)), OTHER, DECEMBER).readings == ()


def test_an_unused_untested_reading_is_an_unused_record() -> None:
    record = UntestedReading(
        "u1",
        SHA,
        "qcmr_positions",
        37,
        Box(0, 0, 9, 9),
        "63",
        "53",
        "ink",
        "owner",
        date(2026, 12, 21),
    )
    records = EditionRecords((), (), (), (READING, record))
    unused = unused_records(records, frozenset({"r1"}))
    assert [(f.severity, f.code, f.subject, f.message) for f in unused] == [
        (
            Severity.BLOCK,
            "unused_record",
            "aaaaaaaa:u1",
            "no parse used the untested record u1",
        )
    ]
    assert not match_acknowledgments(CheckReport((), unused), (), frozenset({SHA})).passed
    assert unused_records(records, frozenset({"r1", "u1"})) == ()


def test_an_unused_panel_reading_is_an_unused_record() -> None:
    box = Box(0, 0, 9, 9)
    record = PanelReading(
        "p1", SHA, "qcmr_positions", 37, box, "63", "53", Grade.PROVEN, (), "code wrote it"
    )
    unused = unused_records(EditionRecords((), (), (), (record,)), frozenset())
    assert [(f.severity, f.code, f.subject, f.message) for f in unused] == [
        (Severity.BLOCK, "unused_record", "aaaaaaaa:p1", "no parse used the panel record p1")
    ]
    assert unused_records(EditionRecords((), (), (), (record,)), frozenset({"p1"})) == ()


def test_the_ocr_source_is_the_scan_s_word_source_when_its_pages_are_declared() -> None:
    assert ocr_source(EditionRecords((SCAN,), (PAGES,))) == SCAN
    assert ocr_source(EditionRecords((SCAN,), ())) is None
    assert ocr_source(EditionRecords((replace(SCAN, pages=(35, 36)),), (PAGES,))) is None


HR = "Office of Human Resources (1)"
NUMBER = Amount(Decimal(12), "12", (WordRef(SHA, 37, 4),), SourceKind.OCR)


def staffing(*cells: Cell, printed: bool = True) -> Table:
    label = Label(f"12 {HR}", "Office of Human Resources", "", "", ("(1)",), "12")
    row = Row(RowKey.of(dept="hr"), RowKind.ITEM, label, None, 37, (), cells, None, None)
    columns = (
        Column("adopted_total", ValueKind.COUNT, "ADOPTED", True),
        Column("over_under", ValueKind.COUNT, "OVER", printed),
    )
    return Table(TableId("qcmr_positions"), SHA, "era", (37,), columns, (row,))


BLANK = EditionNote(
    "b1", NoteKind.BLANK_CELL, SHA, "qcmr_positions", 37, HR, "over_under", "the page prints none"
)


def test_a_value_cell_that_prints_no_word_is_a_block_blank_cell() -> None:
    [found], used = blank_cells(staffing(NUMBER, Blank()), ())
    assert (found.severity, found.code, found.subject, found.page) == (
        Severity.BLOCK,
        "blank_cell",
        "aaaaaaaa:qcmr_positions:dept=hr",
        37,
    )
    assert "over_under" in found.message
    assert used == frozenset()


def test_a_blank_cell_note_on_its_page_label_and_column_clears_it_and_is_used() -> None:
    table = staffing(NUMBER, Blank())
    assert label_printed(table.rows[0].label) == HR
    assert blank_cells(table, (BLANK,)) == ((), frozenset({"b1"}))


@pytest.mark.parametrize(
    "note",
    [
        pytest.param(replace(BLANK, page=38), id="another_page"),
        pytest.param(replace(BLANK, printed="Office of Human Resources"), id="another_label"),
        pytest.param(replace(BLANK, value="adopted_total"), id="another_column"),
        pytest.param(replace(BLANK, doc_sha256=OTHER), id="another_file"),
        pytest.param(replace(BLANK, kind=NoteKind.DROP_LINE), id="another_kind"),
    ],
)
def test_a_note_that_does_not_name_the_blank_cell_leaves_it_blocked(note: EditionNote) -> None:
    found, used = blank_cells(staffing(NUMBER, Blank()), (note,))
    assert [f.code for f in found] == ["blank_cell"]
    assert used == frozenset()


def test_a_note_on_a_cell_that_prints_a_word_is_not_used() -> None:
    assert blank_cells(staffing(NUMBER, NUMBER), (BLANK,)) == ((), frozenset())


def test_a_column_the_page_does_not_print_gives_no_blank_cell() -> None:
    assert blank_cells(staffing(NUMBER, Blank(), printed=False), ()) == ((), frozenset())


def test_a_blank_cell_of_a_sparse_column_needs_no_note_and_one_of_a_dense_column_still_stops() -> (
    None
):
    table = staffing(Blank(), Blank())
    adopted, over = table.columns
    sparse = replace(table, columns=(adopted, replace(over, density=Density.SPARSE)))
    found, used = blank_cells(sparse, ())
    assert [(f.code, f.message.split()[0]) for f in found] == [("blank_cell", "adopted_total")]
    assert used == frozenset()


def test_a_cell_that_no_page_prints_gives_no_blank_cell_and_its_neighbor_still_does() -> None:
    table = staffing(Blank(), Blank())
    found, used = blank_cells(table, (), frozenset({(RowKey.of(dept="hr"), "over_under")}))
    assert [f.message.split()[0] for f in found] == ["adopted_total"]
    assert used == frozenset()


def test_a_heading_row_gives_no_blank_cell() -> None:
    table = staffing(Blank(), Blank())
    heading = replace(table, rows=(replace(table.rows[0], kind=RowKind.HEADING),))
    assert len(blank_cells(table, ())[0]) == 2
    assert blank_cells(heading, ()) == ((), frozenset())


def test_a_label_that_holds_a_part_of_a_cut_word_is_no_misplaced_label() -> None:
    doc = doc_of(page_from_text("NET PROFITS TAX434,600", SHA, 1))
    words = (WordRef(SHA, 1, 0), WordRef(SHA, 1, 1), WordRef(SHA, 1, 2, child=0))
    label = Label(
        "NET PROFITS TAX", "NET PROFITS TAX", "net profits tax", "netprofitstax", (), None
    )
    row = Row(RowKey.of(tax="net"), RowKind.ITEM, label, None, 1, words, (), None, None)
    table = Table(TableId("collections"), SHA, "era", (1,), (), (row,))
    assert misplaced_labels(doc, (table,), ()) == ()
