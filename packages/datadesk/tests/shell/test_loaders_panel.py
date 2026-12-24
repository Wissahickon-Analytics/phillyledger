from datetime import date
from decimal import Decimal

import pytest

from checkedtables.refs import Box, Sha256
from datadesk.core.context import Refused
from datadesk.core.panel.cells import BatchCell, BatchKind, Half, Stratum
from datadesk.core.panel.ink import GlyphVotes, InkRead, Vote
from datadesk.core.panel.reads import Call, CellName, PanelCell, PanelRead, Reader
from datadesk.shell.loaders.panel import (
    load_batch_cells,
    load_calls,
    load_ink_reads,
    load_reads,
    load_score_cells,
    render_calls,
    render_ink_reads,
    render_reads,
)

SHA = Sha256("a" * 64)
FIRST, SECOND = (CellName(SHA, "o2", f"dept={name}", "m04") for name in ("fire", "police"))
CELLS = {FIRST, SECOND}
HEADER = "doc_sha256\ttable\trow_key\tcolumn\trun\tread\n"
LINE = f"{SHA}\to2\tdept=fire\tm04\t1\t11.8\n"
SCORE = (
    "stratum\thalf\tedition\tdoc_sha256\ttable\trow_key\tcolumn\tpage\tbox\tseen\tvalue\t"
    "other_reports\torder\n"
    f"misread\tset\tqcmr:2008-03-31:none\t{SHA}\to2\tdept=fire\tm04\t7\t1.50,2.00,9.25,8.00\t"
    f"12B\t128\tqcmr:2008-06-30:none=128|qcmr:2008-09-30:none=-1.5\t{FIRST.order[:12]}\n"
)


def test_each_file_reads_back_what_was_written_in_one_order() -> None:
    reads = [PanelRead(SECOND, 1, "blank"), PanelRead(FIRST, 2, "1?"), PanelRead(FIRST, 1, "11.8")]
    text = render_reads(reads)
    assert text.startswith(HEADER + LINE)
    assert load_reads(Reader.SOL, text, CELLS) == (reads[2], reads[1], reads[0])
    ink = [InkRead(SECOND, None), InkRead(FIRST, (GlyphVotes((Vote("6", 9),)),))]
    assert load_ink_reads(render_ink_reads(ink), CELLS) == (ink[1], ink[0])
    call = Call(Reader.SOL, 1, "gpt-6.2-sol", 3, date(2026, 12, 23), SHA)
    assert load_calls(render_calls([call])) == (call,)


@pytest.mark.parametrize(
    ("line", "why"),
    [
        (LINE.replace("dept=fire", "dept=water"), "the panel reads no cell"),
        (LINE.replace("11.8", "11.6"), "an earlier line holds the same record"),
        (LINE.replace("\t1\t", "\t3\t"), "the run 3"),
        (LINE.replace("\t1\t", "\t01\t"), "'01' is no positive integer"),
        (LINE.replace("11.8", ""), "the read ''"),
        (LINE.replace("11.8", " 11.8"), "the read ' 11.8'"),
        (LINE.replace("11.8", "11\r8"), "the read '11\\r8'"),
        (LINE.replace("11.8", "11.8\tsure"), "the line has 7 fields"),
        ("\n", "the line has 1 fields"),
    ],
)
def test_a_read_file_refuses_an_unknown_cell_a_second_read_and_a_bad_read(
    line: str, why: str
) -> None:
    found = load_reads(Reader.OPUS, HEADER + LINE + line, CELLS)
    assert isinstance(found, Refused)
    assert [(each.code, each.subject) for each in found.findings] == [
        ("panel_bad_line", "reads/opus.tsv:3")
    ]
    assert found.findings[0].message.startswith(why)


@pytest.mark.parametrize("text", ["", LINE, HEADER + LINE.rstrip("\n"), "read\n" + LINE])
def test_a_file_with_no_header_or_no_last_newline_is_refused(text: str) -> None:
    found = load_reads(Reader.OPUS, text, CELLS)
    assert isinstance(found, Refused)
    assert [each.code for each in found.findings] == ["panel_bad_header"]


def test_a_score_cell_holds_its_value_and_each_other_report_s() -> None:
    found = load_score_cells(SCORE)
    assert isinstance(found, tuple)
    (cell,) = found
    assert (cell.stratum, cell.half, cell.cell.name) == (Stratum.MISREAD, Half.SET, FIRST)
    assert (cell.cell.seen, cell.value) == ("12B", Decimal(128))
    assert cell.other_reports == (
        ("qcmr:2008-06-30:none", Decimal(128)),
        ("qcmr:2008-09-30:none", Decimal("-1.5")),
    )


def test_a_score_cell_under_another_order_is_refused() -> None:
    found = load_score_cells(SCORE.replace(FIRST.order[:12], "0" * 12))
    assert isinstance(found, Refused)


BATCH_HEADER = (
    "batch\tkind\tdoc_sha256\ttable\trow_key\tcolumn\tpage\tbox\tseen\tbefore\tother_reports\n"
)
RULE = f"1\trule\t{SHA}\to2\tdept=fire\tm04\t7\t1.50,2.00,9.25,8.00\t12B\ta_null\t\n"
DOUBTED = (
    f"2\tdoubted\t{SHA}\to2\tdept=police\tm04\t7\t1.50,2.00,9.25,8.00\t128\t\t"
    "qcmr:2008-06-30:none=129\n"
)


def test_a_batch_cell_holds_its_batch_its_kind_and_the_null_reading_before_it() -> None:
    box = Box(1.5, 2, 9.25, 8)
    assert load_batch_cells(BATCH_HEADER + RULE + DOUBTED) == (
        BatchCell(1, BatchKind.RULE, PanelCell(FIRST, 7, box, "12B"), "a_null", ()),
        BatchCell(
            2,
            BatchKind.DOUBTED,
            PanelCell(SECOND, 7, box, "128"),
            None,
            (("qcmr:2008-06-30:none", Decimal(129)),),
        ),
    )


@pytest.mark.parametrize(
    ("line", "why"),
    [
        (RULE.replace("1\t", "2\t", 1), "an earlier line holds the same record"),
        (DOUBTED.replace("doubted", "sure"), "'sure' is not a valid BatchKind"),
        (DOUBTED.replace("2\t", "0\t", 1), "'0' is no positive integer"),
    ],
)
def test_a_batch_file_refuses_a_cell_named_twice_and_a_kind_it_has_not(line: str, why: str) -> None:
    found = load_batch_cells(BATCH_HEADER + RULE + line)
    assert isinstance(found, Refused)
    assert [each.message for each in found.findings] == [why]
