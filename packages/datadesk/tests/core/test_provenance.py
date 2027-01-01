from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from checkedtables.cells import Amount, Blank, Cell, Dash, Reading, Unreadable
from checkedtables.columns import ColumnSpec
from checkedtables.kinds import DashMeaning, SourceKind, UnreadableReason, ValueKind
from checkedtables.labels import Label
from checkedtables.records import CellReading, CorrectedReading, ReviewedReading
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.table import Column, Finding, Row, RowKey, RowKind, Severity, Table, TableId
from checkedtables.testing import doc_of, page_from_text
from checkedtables.words import Document
from datadesk.core.release.provenance import verify_cell_provenance

SHA = Sha256("a" * 64)
OTHER = Sha256("b" * 64)
PAGE = 3
FLOOR = 95.0
DOC = doc_of(page_from_text("Finance 126 14\nPolice 1,234", SHA, PAGE))
COLUMNS = (
    ColumnSpec("count", "COUNT", ValueKind.COUNT),
    ColumnSpec("other", "OTHER", ValueKind.COUNT),
)
FINANCE = RowKey.of(dept="finance")
POLICE = RowKey.of(dept="police")


def ref(index: int) -> WordRef:
    return WordRef(SHA, PAGE, index)


def row(key: RowKey, label: str, cells: tuple[Cell, ...]) -> Row:
    printed = Label(label, label, label.lower(), label.lower(), (), None)
    return Row(key, RowKind.ITEM, printed, None, PAGE, (), cells, None, None)


FINANCE_126 = Amount(Decimal(126), "126", (ref(1),), SourceKind.TEXT_LAYER)
TABLE = Table(
    TableId("positions"),
    SHA,
    "era",
    (PAGE,),
    (Column("count", ValueKind.COUNT, "COUNT", True), Column("other", ValueKind.COUNT, "", True)),
    (
        row(
            FINANCE,
            "Finance",
            (FINANCE_126, Amount(Decimal(14), "14", (ref(2),), SourceKind.TEXT_LAYER)),
        ),
        row(
            POLICE,
            "Police",
            (Amount(Decimal(1234), "1,234", (ref(4),), SourceKind.TEXT_LAYER), Blank()),
        ),
    ),
)
READING = ReviewedReading(
    "r1",
    SHA,
    "positions",
    PAGE,
    Box(48.0, 0.0, 66.0, 12.0),
    SourceKind.TEXT_LAYER,
    "126",
    "126",
    "seen",
)
REVIEWED = replace(FINANCE_126, reading=Reading.REVIEWED, review_id="r1")


def with_finance_count(cell: Cell) -> Table:
    finance = TABLE.rows[0]
    return replace(TABLE, rows=(replace(finance, cells=(cell, *finance.cells[1:])), TABLE.rows[1]))


def mismatches(
    table: Table, readings: tuple[CellReading, ...] = (), doc: Document = DOC
) -> list[Finding]:
    found = verify_cell_provenance(table, doc, COLUMNS, readings, FLOOR)
    assert {(f.severity, f.code, f.page) for f in found} <= {
        (Severity.BLOCK, "provenance_mismatch", PAGE)
    }
    return list(found)


def test_cells_read_from_their_own_words_give_no_finding() -> None:
    assert mismatches(TABLE) == []
    assert mismatches(with_finance_count(REVIEWED), (READING,)) == []


@pytest.mark.parametrize(
    "cell",
    [
        pytest.param(replace(FINANCE_126, printed=Decimal(127)), id="a_changed_value"),
        pytest.param(replace(FINANCE_126, words=(ref(2),)), id="the_words_of_another_cell"),
        pytest.param(replace(FINANCE_126, words=(WordRef(OTHER, PAGE, 1),)), id="another_file"),
        pytest.param(replace(FINANCE_126, words=(ref(9),)), id="a_word_the_file_lacks"),
        pytest.param(replace(FINANCE_126, words=(WordRef(SHA, 4, 1),)), id="a_page_the_file_lacks"),
        pytest.param(REVIEWED, id="a_reading_the_records_lack"),
    ],
)
def test_a_cell_that_its_words_do_not_give_is_a_provenance_mismatch(cell: Cell) -> None:
    found = mismatches(with_finance_count(cell))
    assert [(f.subject, f.message.split(":")[0]) for f in found] == [
        (f"aaaaaaaa:positions:{FINANCE}", "count")
    ]


def test_a_cell_is_read_from_its_part_of_a_word_that_joins_a_label_and_a_number() -> None:
    cut = doc_of(page_from_text("Finance TAX434,600 14\nPolice 1,234", SHA, PAGE))
    part = replace(ref(1), child=1)
    cell = Amount(Decimal(434600), "434,600", (part,), SourceKind.TEXT_LAYER)
    assert mismatches(with_finance_count(cell), doc=cut) == []
    for wrong in (replace(ref(1), child=0), replace(ref(1), child=2), ref(1)):
        table = with_finance_count(replace(cell, words=(wrong,)))
        assert [found.subject for found in mismatches(table, doc=cut)] == [
            f"aaaaaaaa:positions:{FINANCE}"
        ]


def test_a_column_the_era_lacks_raises() -> None:
    with pytest.raises(KeyError, match="other"):
        verify_cell_provenance(TABLE, DOC, COLUMNS[:1], (), FLOOR)


OCR_DOC = doc_of(page_from_text("#ocr\nFinance 126 14\nPolice 1,234", SHA, PAGE))
LOW_DOC = replace(
    OCR_DOC,
    pages=tuple(
        replace(
            page,
            words=tuple(
                replace(word, confidence=94.9 if word.text == "126" else word.confidence)
                for word in page.words
            ),
        )
        for page in OCR_DOC.pages
    ),
)


def ocr(cell: Amount) -> Amount:
    return replace(cell, source=SourceKind.OCR)


def ocr_table(first: Cell) -> Table:
    table = with_finance_count(first)
    rows = tuple(
        replace(row, cells=tuple(ocr(c) if isinstance(c, Amount) else c for c in row.cells))
        for row in table.rows
    )
    return replace(table, rows=rows)


def test_the_floor_applies_as_assemble_applies_it() -> None:
    low = Unreadable("126", (ref(1),), UnreadableReason.LOW_CONFIDENCE)
    assert mismatches(ocr_table(low), doc=LOW_DOC) == []
    [kept] = mismatches(ocr_table(ocr(FINANCE_126)), doc=LOW_DOC)
    assert "count: its words read as Unreadable" in kept.message
    assert mismatches(ocr_table(ocr(FINANCE_126)), doc=OCR_DOC) == []


def test_a_named_reading_of_another_box_or_source_does_not_apply() -> None:
    elsewhere = replace(READING, box=Box(200.0, 0.0, 230.0, 12.0))
    other = replace(READING, source=SourceKind.OCR)
    for reading in (elsewhere, other):
        [found] = mismatches(with_finance_count(REVIEWED), (reading,))
        assert "the reading r1 does not apply" in found.message


def test_a_corrected_cell_whose_record_is_gone_is_a_provenance_mismatch() -> None:
    fix = CorrectedReading(
        "c1", SHA, "positions", PAGE, READING.box, "126", "125", "ink", "owner", date(2026, 12, 11)
    )
    corrected = Amount(Decimal(125), "126", (ref(1),), SourceKind.OCR, Reading.CORRECTED, "c1")
    assert mismatches(ocr_table(corrected), (fix,), OCR_DOC) == []
    assert mismatches(ocr_table(corrected), (fix,), LOW_DOC) == []
    [gone] = mismatches(ocr_table(corrected), (), OCR_DOC)
    assert "the cell names the reading c1, which the records lack" in gone.message
    [other] = mismatches(ocr_table(corrected), (replace(fix, reading="128"),), OCR_DOC)
    assert "count: its words read as" in other.message


def test_a_dash_that_a_reading_gave_is_held_to_its_record_and_its_column() -> None:
    (page,) = OCR_DOC.pages
    unread = [
        replace(word, text="", confidence=0.0) if word.text == "126" else word
        for word in page.words
    ]
    doc = replace(OCR_DOC, pages=(replace(page, words=tuple(unread)),))
    specs = (replace(COLUMNS[0], dash=DashMeaning.ZERO, ocr_dashes=("--",)), COLUMNS[1])
    dash = replace(READING, source=SourceKind.OCR, seen="", reading="--")
    zero = Dash("", (ref(1),), DashMeaning.ZERO, review_id="r1")

    def found(cell: Cell, *readings: CellReading) -> list[str]:
        table = ocr_table(cell)
        return [each.message for each in verify_cell_provenance(table, doc, specs, readings, FLOOR)]

    assert found(zero, dash) == []
    [gone] = found(zero)
    assert "the cell names the reading r1, which the records lack" in gone
    for cell in (
        replace(zero, meaning=DashMeaning.NO_VALUE),
        replace(zero, review_id=None),
        replace(zero, text="--"),
    ):
        [other] = found(cell, dash)
        assert "count: its words read as" in other
