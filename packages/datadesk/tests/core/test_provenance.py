from dataclasses import replace
from decimal import Decimal

import pytest

from checkedtables.cells import Amount, Blank, Cell, Reading
from checkedtables.columns import ColumnSpec
from checkedtables.kinds import SourceKind, ValueKind
from checkedtables.labels import Label
from checkedtables.records import ReviewedReading
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.table import Column, Finding, Row, RowKey, RowKind, Severity, Table, TableId
from checkedtables.testing import doc_of, page_from_text
from datadesk.core.release.provenance import verify_cell_provenance

SHA = Sha256("a" * 64)
OTHER = Sha256("b" * 64)
PAGE = 3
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
    "r1", SHA, PAGE, Box(48.0, 0.0, 66.0, 12.0), SourceKind.TEXT_LAYER, "126", "126", "seen"
)
REVIEWED = replace(FINANCE_126, reading=Reading.REVIEWED, review_id="r1")


def with_finance_count(cell: Cell) -> Table:
    finance = TABLE.rows[0]
    return replace(TABLE, rows=(replace(finance, cells=(cell, *finance.cells[1:])), TABLE.rows[1]))


def mismatches(table: Table, readings: tuple[ReviewedReading, ...] = ()) -> list[Finding]:
    found = verify_cell_provenance(table, DOC, COLUMNS, readings)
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


def test_a_column_the_era_lacks_raises() -> None:
    with pytest.raises(KeyError, match="other"):
        verify_cell_provenance(TABLE, DOC, COLUMNS[:1], ())
