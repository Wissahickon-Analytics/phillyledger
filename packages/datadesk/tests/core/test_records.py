from dataclasses import replace
from datetime import date

import pytest

from checkedtables.kinds import SourceKind
from checkedtables.pages import PageRun
from checkedtables.refs import Sha256
from checkedtables.table import Finding, Severity
from datadesk.core.domain import Period
from datadesk.core.records import (
    EditionNote,
    EditionRecords,
    NoteKind,
    RecordsFile,
    RepoRecords,
    TablePages,
    Turn,
    WordSourcePlan,
    declared_run,
    illegible_pages,
    ocr_source,
    records_for,
    unused_records,
)

SHA = Sha256("a" * 64)
OTHER = Sha256("b" * 64)
SCAN = WordSourcePlan("ws1", SHA, (), SourceKind.OCR, None, "a scan: no page has a text layer")
DECEMBER = Period(date(2007, 10, 1), date(2007, 12, 31))
PAGES = TablePages(
    "tp1", SHA, "qcmr_positions", 35, 36, Turn.QUARTER, "scan; no text to find the band"
)
ILLEGIBLE = EditionNote("n1", NoteKind.HEADER_ILLEGIBLE, SHA, 36, "", "", "the header is a blur")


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


def test_the_illegible_pages_are_the_header_illegible_notes_of_the_file() -> None:
    notes = (
        ILLEGIBLE,
        replace(ILLEGIBLE, id="n2", page=40),
        replace(ILLEGIBLE, id="n3", kind=NoteKind.DROP_LINE, page=41),
        replace(ILLEGIBLE, id="n4", doc_sha256=OTHER, page=42),
    )
    assert illegible_pages(notes, SHA) == (frozenset({36, 40}), frozenset({"n1", "n2"}))
    assert illegible_pages(notes, OTHER) == (frozenset({42}), frozenset({"n4"}))


def test_a_header_illegible_note_on_no_page_makes_no_page_illegible() -> None:
    assert illegible_pages((replace(ILLEGIBLE, page=None),), SHA) == (frozenset(), frozenset())


@pytest.mark.parametrize(
    ("change", "message"),
    [
        pytest.param({"id": " "}, "an id", id="a_blank_id"),
        pytest.param({"reason": ""}, "a reason", id="no_reason"),
        pytest.param({"pages": (0, 1)}, "page below 1", id="a_page_below_1"),
        pytest.param({"pages": (35, 34)}, "strictly ascending", id="pages_out_of_order"),
        pytest.param({"pages": (34, 34)}, "strictly ascending", id="a_page_twice"),
        pytest.param({"compare": SourceKind.OCR}, "compare", id="compared_with_itself"),
    ],
)
def test_a_word_source_plan_refuses_what_no_word_job_could_read(
    change: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        replace(SCAN, **change)


def test_a_word_source_plan_keeps_named_pages_and_a_compared_source() -> None:
    plan = replace(SCAN, pages=(34, 35), compare=SourceKind.TEXT_LAYER)
    assert (plan.pages, plan.compare) == ((34, 35), SourceKind.TEXT_LAYER)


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
        Severity.BLOCK, "unused_record", "aaaaaaaa:ws2", "no parse used the word source record ws2"
    )
    assert unused_records(EditionRecords((SCAN, other)), frozenset({"ws1"})) == (unused,)
    assert unused_records(EditionRecords((SCAN, other)), frozenset({"ws1", "ws2"})) == ()


@pytest.mark.parametrize("turn", [45, 90, -90, 360, None])
def test_a_table_pages_record_refuses_a_turn_that_is_not_a_turn(turn: object) -> None:
    with pytest.raises(ValueError, match="is not a Turn"):
        replace(PAGES, turn=turn)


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


def test_an_unused_table_pages_record_is_a_block_finding_on_its_file() -> None:
    unused = Finding(
        Severity.BLOCK, "unused_record", "aaaaaaaa:tp1", "no parse used the table pages record tp1"
    )
    assert unused_records(EditionRecords((SCAN,), (PAGES,)), frozenset({"ws1"})) == (unused,)


def test_the_ocr_source_is_the_scan_s_word_source_when_its_pages_are_declared() -> None:
    assert ocr_source(EditionRecords((SCAN,), (PAGES,))) == SCAN
    assert ocr_source(EditionRecords((SCAN,), ())) is None
    assert ocr_source(EditionRecords((replace(SCAN, pages=(35, 36)),), (PAGES,))) is None
