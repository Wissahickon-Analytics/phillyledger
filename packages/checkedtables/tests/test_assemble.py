from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from packages.checkedtables.tests.grid import (
    ERA,
    FIRST,
    NAMES,
    ON,
    OPTIONAL_OVER,
    RULE_XS,
    SECOND,
    at,
    grid_page,
    header,
    values,
)

from checkedtables.assemble import Assembly, assemble
from checkedtables.cells import Amount, Blank, Cell, Dash, Reading, Unreadable
from checkedtables.columns import ColumnSpec, Era, NumberFormat
from checkedtables.kinds import (
    DashMeaning,
    Density,
    Grade,
    SourceKind,
    UnreadableReason,
    ValueKind,
)
from checkedtables.lines import PageLines, has_values, page_lines
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.records import (
    CellRecords,
    CorrectedReading,
    DashRule,
    EveryRow,
    PanelReading,
    ReviewedReading,
    UntestedReading,
)
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.rows import RowDef, RowSchema, match_rows
from checkedtables.table import Column, RowKey, RowKind, Severity, TableId
from checkedtables.testing import page_from_text
from checkedtables.words import Rule, Word

SHA = Sha256("a" * 64)
STAFF = TableId("staff")
ROOT = RowKey.of(line="total_all_funds")
PARKS = RowKey.of(dept="parks")
ROADS = RowKey.of(dept="roads")
SCHEMA = RowSchema(
    "staff",
    (
        RowDef(PARKS, RowKind.ITEM, ("Parks",)),
        RowDef(ROADS, RowKind.ITEM, ("Roads",)),
        RowDef(ROOT, RowKind.TOTAL, ("TOTAL ALL FUNDS",)),
    ),
    root=ROOT,
)
BODY = BodyRule(
    start=has_values, stop=lambda line: line.text.startswith("TOTAL"), prefix=r"\d{1,2}|I"
)
TOTAL = values("TOTAL ALL FUNDS", "132", "33", "154", "44", "22")
NO_RECORDS = CellRecords((), (), 95.0)
FLOOR = 95.0


def cut_of(*rows: str, confidence: dict[str, float] | None = None, era: Era = ERA) -> CutPages:
    text = "\n".join((header(), *rows, TOTAL))
    built = page_from_text(f"#ocr\n{text}" if confidence is not None else text, SHA, 3)
    lowered = tuple(
        replace(word, confidence=(confidence or {}).get(word.text, word.confidence))
        for word in built.words
    )
    rules = tuple(Rule(Box(x, 12.0, x, 12.0 * (text.count("\n") + 1))) for x in RULE_XS)
    lines = page_lines(replace(built, words=lowered, rules=rules))
    cut = cut_pages(Layout("staff", (era,), BODY), (lines,), ON)
    assert isinstance(cut, CutPages), cut
    return cut


def refs(cut: CutPages, row: int, column: int) -> tuple[WordRef, ...]:
    return tuple(word.ref for word in cut.raws[row].cells[column][1])


def assembled(cut: CutPages, records: CellRecords = NO_RECORDS) -> Assembly:
    return assemble(STAFF, cut, match_rows(cut.raws, SCHEMA).rows, records)


def words_of(cut: CutPages, text: str) -> tuple[Word, ...]:
    return tuple(
        word
        for raw in cut.raws
        for word in (*raw.label_words, *(w for _, cell in raw.cells for w in cell))
        if word.text == text
    )


def reading(
    cut: CutPages, *texts: str, seen: str, read: str | None, source: SourceKind
) -> ReviewedReading:
    held = [word for text in texts for word in words_of(cut, text)]
    box = Box.around(word.box for word in held)
    return ReviewedReading(
        "r1", SHA, "staff", 3, box, source, seen, read, "read on the rendered page"
    )


def test_assembly_lexes_each_cell_and_builds_the_table_of_the_cut() -> None:
    cut = cut_of(
        values("12 Parks", "12", "3", "14", "4", "2"), values("Roads", "-", "", "1", "", "")
    )
    built = assembled(cut)
    assert built.findings == ()
    assert built.used == frozenset()
    table = built.table
    assert table is not None
    assert (table.id, table.doc_sha256, table.era, table.pages) == (STAFF, SHA, "x1_five", (3,))
    assert [(c.name, c.kind, c.printed) for c in table.columns] == [
        (name, ValueKind.COUNT, True) for name in NAMES
    ]
    assert [row.key for row in table.rows] == [PARKS, ROADS, ROOT]
    assert [row.parent for row in table.rows] == [ROOT, ROOT, None]
    parks, roads, total = table.rows
    assert [cell.printed for cell in parks.cells if isinstance(cell, Amount)] == [
        Decimal(text) for text in ("12", "3", "14", "4", "2")
    ]
    assert roads.cells[0] == Dash("-", refs(cut, 1, 0), DashMeaning.NO_VALUE)
    assert [type(cell) for cell in roads.cells[1:]] == [Blank, Amount, Blank, Blank]
    assert (parks.page, parks.label.line_no, parks.label.text) == (3, "12", "Parks")
    parks_raw = cut.raws[0]
    assert parks.label_words == tuple(w.ref for w in (*parks_raw.prefix, *parks_raw.label_words))
    assert total.kind is RowKind.TOTAL


def test_a_column_takes_the_density_its_spec_declares() -> None:
    over = replace(ERA.columns[4], density=Density.SPARSE)
    era = replace(ERA, columns=(*ERA.columns[:4], over))
    built = assembled(cut_of(values("Parks", "12", "3", "14", "4"), era=era))
    assert built.table is not None
    assert [c.density for c in built.table.columns] == [Density.DENSE] * 4 + [Density.SPARSE]


def test_a_column_the_page_does_not_print_is_a_column_not_printed() -> None:
    era = replace(OPTIONAL_OVER, signature=(FIRST, SECOND))
    narrow = header().replace("(OVER)", "      ").replace("UNDER", "     ")
    text = "\n".join(
        (
            narrow,
            values("Parks", "12", "3", "14", "4"),
            values("TOTAL ALL FUNDS", "1", "2", "3", "4"),
        )
    )
    rules = tuple(Rule(Box(x, 12.0, x, 12.0 * (text.count("\n") + 1))) for x in RULE_XS)
    lines = page_lines(replace(page_from_text(text, SHA, 3), rules=rules))
    cut = cut_pages(Layout("staff", (era,), BODY), (lines,), ON)
    assert isinstance(cut, CutPages), cut
    table = assembled(cut).table
    assert table is not None
    over = table.columns[-1]
    assert (over.name, over.caption, over.printed) == ("over_under", "", False)
    assert all(column.printed for column in table.columns[:-1])
    assert [row.cells[-1] for row in table.rows] == [Blank(), Blank()]


def test_a_dash_rule_changes_a_dash_and_is_named_in_used() -> None:
    cut = cut_of(
        values("Parks", "-", "3", "14", "4", "2"), values("Roads", "-", "3", "14", "4", "2")
    )
    zero = DashRule("zero_parks", "staff", ("first_general",), (PARKS,), DashMeaning.ZERO, "page 3")
    idle = DashRule("idle", "staff", ("first_general",), (ROADS,), DashMeaning.NO_VALUE, "page 3")
    other = DashRule("other", "rates", ("first_general",), EveryRow(), DashMeaning.ZERO, "page 3")
    built = assembled(cut, CellRecords((), (zero, idle, other), FLOOR))
    assert built.findings == ()
    assert built.used == frozenset({"zero_parks"})
    assert built.table is not None
    parks, roads, _ = built.table.rows
    assert parks.cells[0] == Dash("-", refs(cut, 0, 0), DashMeaning.ZERO, "zero_parks")
    assert roads.cells[0] == Dash("-", refs(cut, 1, 0), DashMeaning.NO_VALUE)


def test_a_rule_that_sets_no_value_names_no_rule_on_its_dash() -> None:
    era = replace(ERA, columns=(replace(ERA.columns[0], dash=DashMeaning.ZERO), *ERA.columns[1:]))
    cut = cut_of(values("Parks", "-", "3", "14", "4", "2"), era=era)
    rule = DashRule("none", "staff", ("first_general",), EveryRow(), DashMeaning.NO_VALUE, "p 3")
    built = assembled(cut, CellRecords((), (rule,), FLOOR))
    assert built.used == frozenset({"none"})
    assert built.table is not None
    assert built.table.rows[0].cells[0] == Dash("-", refs(cut, 0, 0), DashMeaning.NO_VALUE)
    unruled = assembled(cut).table
    assert unruled is not None
    assert unruled.rows[0].cells[0] == Dash("-", refs(cut, 0, 0), DashMeaning.ZERO)


def test_two_dash_rules_on_one_dash_block_and_change_nothing() -> None:
    cut = cut_of(values("Parks", "-", "3", "14", "4", "2"))
    first = DashRule("d1", "staff", ("first_general",), (PARKS,), DashMeaning.ZERO, "page 3")
    second = DashRule("d2", "staff", ("first_general",), EveryRow(), DashMeaning.ZERO, "page 3")
    built = assembled(cut, CellRecords((), (second, first), FLOOR))
    assert [(f.severity, f.code, f.subject, f.page) for f in built.findings] == [
        (Severity.BLOCK, "duplicate_dash_rule", "aaaaaaaa:staff:dept=parks", 3)
    ]
    assert "d1, d2" in built.findings[0].message
    assert built.used == frozenset()
    assert built.table is not None
    assert built.table.rows[0].cells[0] == Dash("-", refs(cut, 0, 0), DashMeaning.NO_VALUE)


def test_a_reading_changes_a_cell_and_is_named_in_used() -> None:
    cut = cut_of(values("Parks", "1o4", "3", "14", "4", "2"), confidence={})
    record = reading(cut, "1o4", seen="1o4", read="104", source=SourceKind.OCR)
    built = assembled(cut, CellRecords((record,), (), FLOOR))
    assert built.findings == ()
    assert built.used == frozenset({"r1"})
    assert built.table is not None
    cell = built.table.rows[0].cells[0]
    assert isinstance(cell, Amount)
    assert (cell.printed, cell.reading, cell.review_id) == (Decimal(104), Reading.REVIEWED, "r1")


def test_a_reading_of_another_table_of_the_file_never_changes_a_cell() -> None:
    cut = cut_of(values("Parks", "1o4", "3", "14", "4", "2"), confidence={})
    record = replace(
        reading(cut, "1o4", seen="1o4", read="104", source=SourceKind.OCR), table="cash"
    )
    built = assembled(cut, CellRecords((record,), (), FLOOR))
    assert [f.code for f in built.findings] == ["unreadable_cell"]
    assert built.used == frozenset()


def test_a_text_layer_that_prints_a_confusable_takes_no_reading_of_it_as_a_digit() -> None:
    cut = cut_of(values("Parks", "1o4", "3", "14", "4", "2"))
    record = reading(cut, "1o4", seen="1o4", read="104", source=SourceKind.TEXT_LAYER)
    built = assembled(cut, CellRecords((record,), (), FLOOR))
    assert [f.code for f in built.findings] == ["reading_refused", "unreadable_cell"]
    assert built.used == frozenset()


def test_a_reading_whose_box_holds_another_word_of_the_page_is_stale() -> None:
    cut = cut_of(values("Parks", "1o4", "3", "14", "4", "2"))
    record = reading(cut, "Parks", "1o4", seen="1o4", read="104", source=SourceKind.TEXT_LAYER)
    built = assembled(cut, CellRecords((record,), (), FLOOR))
    assert [f.code for f in built.findings] == ["stale_reading", "unreadable_cell"]
    assert built.used == frozenset()


def test_an_unreadable_cell_with_no_reading_blocks_and_an_accepting_reading_clears_it() -> None:
    cut = cut_of(values("Parks", "1o4", "3", "14", "4", "2"))
    built = assembled(cut)
    [blocked] = built.findings
    assert (blocked.severity, blocked.code, blocked.subject, blocked.page) == (
        Severity.BLOCK,
        "unreadable_cell",
        "aaaaaaaa:staff:dept=parks",
        3,
    )
    assert "first_general" in blocked.message
    assert built.table is not None
    assert built.table.rows[0].cells[0] == Unreadable(
        "1o4", refs(cut, 0, 0), UnreadableReason.NOT_A_NUMBER
    )
    record = reading(cut, "1o4", seen="1o4", read=None, source=SourceKind.TEXT_LAYER)
    accepted = assembled(cut, CellRecords((record,), (), FLOOR))
    assert accepted.findings == ()
    assert accepted.used == frozenset({"r1"})
    assert accepted.table is not None
    cell = accepted.table.rows[0].cells[0]
    assert isinstance(cell, Unreadable)
    assert (cell.reason, cell.accepted_by) == (UnreadableReason.NOT_A_NUMBER, "r1")


def test_a_cell_of_two_numbers_lexes_every_word_and_blocks_as_two_tokens() -> None:
    cut = cut_of(values("Parks", "12 3", "3", "14", "4", "2"))
    assert [word.text for word in cut.raws[0].cells[0][1]] == ["12", "3"]
    built = assembled(cut)
    assert [(f.severity, f.code, f.subject) for f in built.findings] == [
        (Severity.BLOCK, "unreadable_cell", "aaaaaaaa:staff:dept=parks")
    ]
    assert built.table is not None
    assert built.table.rows[0].cells[0] == Unreadable(
        "12 3", refs(cut, 0, 0), UnreadableReason.TWO_TOKENS
    )


def test_an_ocr_number_under_the_confidence_floor_is_low_confidence_until_a_reading_reads_it() -> (
    None
):
    cut = cut_of(values("Parks", "12", "3", "14", "4", "2"), confidence={"12": 94.9, "14": 95.0})
    built = assembled(cut)
    [blocked] = built.findings
    assert (blocked.code, blocked.subject) == ("unreadable_cell", "aaaaaaaa:staff:dept=parks")
    assert built.table is not None
    parks = built.table.rows[0]
    assert parks.cells[0] == Unreadable("12", refs(cut, 0, 0), UnreadableReason.LOW_CONFIDENCE)
    assert isinstance(parks.cells[2], Amount)
    assert parks.cells[2].source is SourceKind.OCR
    record = reading(cut, "12", seen="12", read="12", source=SourceKind.OCR)
    read = assembled(cut, CellRecords((record,), (), FLOOR))
    assert read.findings == ()
    assert read.used == frozenset({"r1"})
    assert read.table is not None
    cell = read.table.rows[0].cells[0]
    assert isinstance(cell, Amount)
    assert (cell.printed, cell.reading) == (Decimal(12), Reading.REVIEWED)


def test_two_rows_of_one_key_give_no_table() -> None:
    cut = cut_of(
        values("Parks", "12", "3", "14", "4", "2"), values("Parks", "1", "3", "1", "4", "2")
    )
    built = assembled(cut)
    assert built.table is None
    assert [(f.severity, f.code, f.subject) for f in built.findings] == [
        (Severity.BLOCK, "duplicate_key", "aaaaaaaa:staff:dept=parks")
    ]


def test_a_row_whose_parent_is_not_in_the_table_gives_no_table() -> None:
    cut = cut_of(values("Parks", "12", "3", "14", "4", "2"))
    rows = tuple(row for row in match_rows(cut.raws, SCHEMA).rows if row.key != ROOT)
    built = assemble(STAFF, cut, rows, NO_RECORDS)
    assert built.table is None
    assert [(f.severity, f.code, f.subject) for f in built.findings] == [
        (Severity.BLOCK, "dangling_parent", "aaaaaaaa:staff:dept=parks")
    ]


def test_a_column_caption_leaves_out_a_title_over_its_lane_and_its_band() -> None:
    titled = header().replace("TABLE X-1", at((15, "TABLE X-1 ALL STAFF")))
    text = "\n".join((titled, values("Parks", "12", "3", "14", "4", "2"), TOTAL))
    cut = cut_pages(Layout("staff", (ERA,), BODY), (grid_page(3, text),), ON)
    assert isinstance(cut, CutPages), cut
    first = cut.binding.columns[0][1]
    assert first is not None
    assert "TABLE" in first.caption
    table = assembled(cut).table
    assert table is not None
    assert table.columns == (
        Column("first_general", ValueKind.COUNT, "FIRST YEAR General", True),
        Column("first_other", ValueKind.COUNT, "FIRST YEAR Other", True),
        Column("second_general", ValueKind.COUNT, "SECOND YEAR General", True),
        Column("second_other", ValueKind.COUNT, "SECOND YEAR Other", True),
        Column("over_under", ValueKind.COUNT, "(OVER) UNDER", True),
    )


def test_a_caption_regex_that_finds_part_of_a_word_captions_the_whole_word() -> None:
    era = replace(ERA, columns=(replace(ERA.columns[0], caption="Gen"), *ERA.columns[1:]))
    cut = cut_of(values("Parks", "12", "3", "14", "4", "2"), era=era)
    table = assembled(cut).table
    assert table is not None
    assert table.columns[0].caption == "FIRST YEAR General"


def test_two_columns_of_one_caption_regex_each_keep_the_period_printed_under_it() -> None:
    month = r"MONTH\s+OF"
    columns = tuple(
        ColumnSpec(name, caption, ValueKind.MONEY)
        for name, caption in (
            ("month", month),
            ("month_prior", month),
            ("fytd", "JULY"),
            ("fytd_prior", "JULY"),
            ("remaining", "NECESSARY"),
        )
    )
    era = Era("ordinary", ("NECESSARY",), columns, (date(2014, 7, 1), None))
    printed = (
        ("", "MONTH OF", "MONTH OF", "JULY 1 TO", "JULY 1 TO", "AMOUNT NECESSARY"),
        ("", "SEPTEMBER 2022", "SEPTEMBER 2021", "SEPTEMBER 30,", "SEPTEMBER 30,", "TO ATTAIN"),
        ("Tax", "", "", "2022", "2021", "ESTIMATE"),
        ("Wage Tax", "1,000,000", "900,000", "3,000,000", "2,800,000", "9,000,000"),
    )
    ends = (34, 52, 70, 88, 108)
    text = "\n".join(
        (
            at((24, "COMPARATIVE STATEMENT OF TAX COLLECTIONS")),
            *(
                at(
                    (0, label),
                    *((end - len(cell), cell) for end, cell in zip(ends, cells, strict=True)),
                )
                for label, *cells in printed
            ),
        )
    )
    body = BodyRule(start=lambda row: row.text.startswith("Wage"), stop=None)
    page = page_lines(page_from_text(text, SHA, 2))
    cut = cut_pages(Layout("collections", (era,), body), (page,), date(2022, 9, 30))
    assert isinstance(cut, CutPages), cut
    assert [lane.caption for _, lane in cut.binding.columns if lane][:2] == [
        "COMPARATIVE MONTH OF SEPTEMBER 2022",
        "COMPARATIVE STATEMENT OF TAX MONTH OF SEPTEMBER 2021",
    ]
    table = assemble(TableId("collections"), cut, (), NO_RECORDS).table
    assert table is not None
    assert [(column.name, column.caption) for column in table.columns] == [
        ("month", "MONTH OF SEPTEMBER 2022"),
        ("month_prior", "MONTH OF SEPTEMBER 2021"),
        ("fytd", "JULY 1 TO SEPTEMBER 30, 2022"),
        ("fytd_prior", "JULY 1 TO SEPTEMBER 30, 2021"),
        ("remaining", "AMOUNT NECESSARY TO ATTAIN ESTIMATE"),
    ]


def first_cell(built: Assembly) -> Cell:
    assert built.table is not None
    return built.table.rows[0].cells[0]


def codes(built: Assembly) -> list[str]:
    return [finding.code for finding in built.findings]


def test_a_count_cell_takes_no_reading_with_a_point() -> None:
    cut = cut_of(values("Parks", "12", "3", "14", "4", "2"), confidence={"12": 90.0})
    pointed = reading(cut, "12", seen="12", read="1.2", source=SourceKind.OCR)
    built = assembled(cut, CellRecords((pointed,), (), FLOOR))
    assert codes(built) == ["reading_refused", "unreadable_cell"]
    assert first_cell(built) == Unreadable("12", refs(cut, 0, 0), UnreadableReason.LOW_CONFIDENCE)
    whole = assembled(cut, CellRecords((replace(pointed, reading="12"),), (), FLOOR))
    assert codes(whole) == []
    assert isinstance(first_cell(whole), Amount)


def test_an_ocr_cell_takes_no_reading_that_drops_its_printed_sign() -> None:
    cut = cut_of(values("Parks", "(12)", "3", "14", "4", "2"), confidence={"(12)": 90.0})
    unsigned = reading(cut, "(12)", seen="(12)", read="12", source=SourceKind.OCR)
    built = assembled(cut, CellRecords((unsigned,), (), FLOOR))
    assert codes(built) == ["reading_refused", "unreadable_cell"]
    low = Unreadable("(12)", refs(cut, 0, 0), UnreadableReason.LOW_CONFIDENCE)
    assert first_cell(built) == low
    signed = assembled(cut, CellRecords((replace(unsigned, reading="(12)"),), (), FLOOR))
    assert codes(signed) == []
    cell = first_cell(signed)
    assert isinstance(cell, Amount)
    assert (cell.printed, cell.reading) == (Decimal(-12), Reading.REVIEWED)


def test_a_count_cell_of_two_number_words_takes_a_null_reading_alone() -> None:
    cut = cut_of(values("Parks", "12 7", "3", "14", "4", "2"), confidence={})
    for read in ("127", "12.7"):
        joined = reading(cut, "12", "7", seen="12 7", read=read, source=SourceKind.OCR)
        built = assembled(cut, CellRecords((joined,), (), FLOOR))
        assert codes(built) == ["reading_refused", "unreadable_cell"], read
    null = reading(cut, "12", "7", seen="12 7", read=None, source=SourceKind.OCR)
    accepted = assembled(cut, CellRecords((null,), (), FLOOR))
    assert codes(accepted) == []
    cell = first_cell(accepted)
    assert isinstance(cell, Unreadable) and cell.accepted_by == "r1"


def test_a_correction_in_a_count_column_is_applied() -> None:
    cut = cut_of(values("Parks", "63", "3", "14", "4", "2"), confidence={"63": 77.3})
    assert codes(assembled(cut)) == ["unreadable_cell"]
    box = Box.around(word.box for word in words_of(cut, "63"))
    record = CorrectedReading(
        "c1", SHA, "staff", 3, box, "63", "53", "ink", "owner", date(2026, 12, 11)
    )
    built = assembled(cut, CellRecords((record,), (), FLOOR))
    assert codes(built) == []
    assert built.used == frozenset({"c1"})
    cell = first_cell(built)
    assert cell == Amount(
        Decimal(53), "63", refs(cut, 0, 0), SourceKind.OCR, Reading.CORRECTED, "c1"
    )


def test_a_correction_prints_the_decimals_its_column_declares() -> None:
    for decimals, text, read, applies in (
        (0, "1.816", "1,816", True),
        (0, "63", "53", True),
        (0, "1.816", "18.16", False),
        (0, "63", "5.3", False),
        (1, "29.8", "29.6", True),
        (1, "63", "5.3", True),
        (1, "29.8", "298", False),
        (None, "1.816", "1,816", True),
        (None, "63", "53", True),
        (None, "1.816", "18.16", True),
        (None, "63", "5.3", True),
        (None, "29.8", "29.6", True),
        (None, "29.8", "298", True),
    ):
        money = replace(ERA.columns[0], kind=ValueKind.MONEY, fmt=NumberFormat(decimals))
        era = replace(ERA, columns=(money, *ERA.columns[1:]))
        cut = cut_of(values("Parks", text, "3", "14", "4", "2"), confidence={}, era=era)
        box = Box.around(word.box for word in words_of(cut, text))
        record = CorrectedReading(
            "c1", SHA, "staff", 3, box, text, read, "ink", "owner", date(2026, 12, 21)
        )
        built = assembled(cut, CellRecords((record,), (), FLOOR))
        cell = first_cell(built)
        case = (decimals, text, read)
        if applies:
            assert "reading_refused" not in codes(built), case
            assert isinstance(cell, Amount) and cell.reading is Reading.CORRECTED, case
            assert built.used == frozenset({"c1"}), case
        else:
            assert "reading_refused" in codes(built), case
            assert not (isinstance(cell, Amount) and cell.reading is Reading.CORRECTED), case
            assert built.used == frozenset(), case


def untested_cut(
    decimals: int | None, text: str, read: str, confidence: float
) -> tuple[CutPages, CellRecords]:
    money = replace(ERA.columns[0], kind=ValueKind.MONEY, fmt=NumberFormat(decimals))
    era = replace(ERA, columns=(money, *ERA.columns[1:]))
    cut = cut_of(values("Parks", text, "3", "14", "4", "2"), confidence={text: confidence}, era=era)
    box = Box.around(word.box for word in words_of(cut, text))
    record = UntestedReading(
        "u1", SHA, "staff", 3, box, text, read, "ink", "owner", date(2026, 12, 21)
    )
    return cut, CellRecords((record,), (), FLOOR)


def test_an_untested_reading_gives_an_untested_amount() -> None:
    for confidence in (100.0, 77.3):
        cut, records = untested_cut(None, "5.6", "5.8", confidence)
        built = assembled(cut, records)
        assert "reading_refused" not in codes(built)
        assert built.used == frozenset({"u1"})
        assert first_cell(built) == Amount(
            Decimal("5.8"), "5.6", refs(cut, 0, 0), SourceKind.OCR, Reading.UNTESTED, "u1"
        )


def test_an_untested_reading_is_refused_where_a_correction_is() -> None:
    for decimals, text, read, applies in (
        (1, "29.8", "29.6", True),
        (1, "29.8", "298", False),
        (0, "63", "53", True),
        (0, "63", "5.3", False),
        (None, "29.8", "298", True),
    ):
        cut, records = untested_cut(decimals, text, read, 100.0)
        built = assembled(cut, records)
        case = (decimals, text, read)
        cell = first_cell(built)
        assert isinstance(cell, Amount), case
        assert cell.reading is (Reading.UNTESTED if applies else Reading.DIRECT), case
        assert ("reading_refused" in codes(built)) is not applies, case
        assert built.used == (frozenset({"u1"}) if applies else frozenset()), case


def test_an_unreadable_cell_takes_no_untested_reading() -> None:
    cut, records = untested_cut(None, "3.810.1", "3870.1", 100.0)
    built = assembled(cut, records)
    assert codes(built) == ["reading_refused", "unreadable_cell"]
    assert isinstance(first_cell(built), Unreadable)
    assert built.used == frozenset()


def test_a_panel_record_gives_its_cell_the_reading_of_its_grade() -> None:
    for decimals, text, read, applies in (
        (1, "29.8", "29.6", True),
        (1, "29.8", "29.8", True),
        (1, "298", "29.8", True),
        (1, "29.8", "298", False),
        (0, "63", "5.3", False),
        (None, "3.810.1", "3870.1", True),
    ):
        money = replace(ERA.columns[0], kind=ValueKind.MONEY, fmt=NumberFormat(decimals))
        era = replace(ERA, columns=(money, *ERA.columns[1:]))
        row = values("Parks", text, "3", "14", "4", "2")
        cut = cut_of(row, confidence={text: 77.3}, era=era)
        box = Box.around(word.box for word in words_of(cut, text))
        for grade, how in zip(Grade, tuple(Reading)[-3:], strict=True):
            record = PanelReading("p1", SHA, "staff", 3, box, text, read, grade, ("1.1",), "code")
            built = assembled(cut, CellRecords((record,), (), FLOOR))
            cell = first_cell(built)
            case = (decimals, text, read, grade)
            if applies:
                expected = Amount(Decimal(read), text, refs(cut, 0, 0), SourceKind.OCR, how, "p1")
                assert cell == expected, case
                assert built.used == frozenset({"p1"}), case
            else:
                assert "reading_refused" in codes(built), case
                assert isinstance(cell, Unreadable), case
                assert built.used == frozenset(), case


def test_an_ocr_dash_under_the_floor_is_low_confidence_whatever_a_dash_rule_says() -> None:
    cut = cut_of(values("Parks", "-", "3", "14", "4", "2"), confidence={"-": 10.0})
    zero = DashRule("d1", "staff", ("first_general",), EveryRow(), DashMeaning.ZERO, "page 2")
    built = assembled(cut, CellRecords((), (zero,), FLOOR))
    assert codes(built) == ["unreadable_cell"]
    assert first_cell(built) == Unreadable("-", refs(cut, 0, 0), UnreadableReason.LOW_CONFIDENCE)
    na = cut_of(values("Parks", "N/A", "3", "14", "4", "2"), confidence={"N/A": 10.0})
    assert codes(assembled(na)) == ["unreadable_cell"]


def test_a_listed_ocr_word_is_a_dash_over_and_under_the_floor() -> None:
    listing = replace(ERA.columns[0], ocr_dashes=("--", ":", ";", "I"))
    era = replace(ERA, columns=(listing, *ERA.columns[1:]))
    zero = DashRule("d1", "staff", ("first_general",), EveryRow(), DashMeaning.ZERO, "page 2")
    for seen in ("--", ":", ";", "I"):
        row = values("Parks", seen, "3", "14", "4", "2")
        for confidence in (10.0, 94.9, 95.0, 99.0):
            cut = cut_of(row, confidence={seen: confidence}, era=era)
            built = assembled(cut)
            assert built.findings == (), (seen, confidence)
            assert first_cell(built) == Dash(seen, refs(cut, 0, 0), DashMeaning.NO_VALUE)
            ruled = assembled(cut, CellRecords((), (zero,), FLOOR))
            assert first_cell(ruled) == Dash(seen, refs(cut, 0, 0), DashMeaning.ZERO, "d1")
        unlisted = values("Parks", "3", seen, "14", "4", "2")
        assert codes(assembled(cut_of(unlisted, confidence={seen: 10.0}, era=era))) == [
            "unreadable_cell"
        ]


def test_a_record_of_a_listed_dash_is_refused_and_the_dash_stays() -> None:
    listing = replace(ERA.columns[0], ocr_dashes=(":",))
    era = replace(ERA, columns=(listing, *ERA.columns[1:]))
    cut = cut_of(values("Parks", ":", "3", "14", "4", "2"), confidence={":": 44.0}, era=era)
    null = reading(cut, ":", seen=":", read=None, source=SourceKind.OCR)
    built = assembled(cut, CellRecords((null,), (), FLOOR))
    assert codes(built) == ["reading_refused"]
    assert first_cell(built) == Dash(":", refs(cut, 0, 0), DashMeaning.NO_VALUE)


def with_no_text(cut: CutPages, text: str) -> CutPages:
    def unread(words: tuple[Word, ...]) -> tuple[Word, ...]:
        return tuple(replace(word, text="") if word.text == text else word for word in words)

    (page,) = cut.pages
    raws = [replace(raw, cells=tuple((c, unread(ws)) for c, ws in raw.cells)) for raw in page.raws]
    return replace(cut, pages=(replace(page, raws=tuple(raws)),))


@pytest.mark.parametrize("meaning", DashMeaning)
def test_a_dash_read_where_ocr_read_no_word_means_what_its_column_says(
    meaning: DashMeaning,
) -> None:
    row = values("Parks", "9", "3", "14", "4", "2")
    for listed in (("--", ":"), (":",), ()):
        column = replace(ERA.columns[0], dash=meaning, ocr_dashes=listed)
        era = replace(ERA, columns=(column, *ERA.columns[1:]))
        cut = cut_of(row, confidence={"9": 0.0}, era=era)
        dash = reading(cut, "9", seen="", read="--", source=SourceKind.OCR)
        built = assembled(with_no_text(cut, "9"), CellRecords((dash,), (), FLOOR))
        if "--" in listed:
            assert built.findings == (), listed
            assert built.used == frozenset({"r1"}), listed
            assert first_cell(built) == Dash("", refs(cut, 0, 0), meaning, review_id="r1"), listed
        else:
            assert codes(built) == ["reading_refused", "unreadable_cell"], listed
            assert built.used == frozenset(), listed
            assert isinstance(first_cell(built), Unreadable), listed


def test_one_ocr_word_of_a_cell_under_the_floor_makes_the_cell_low_confidence() -> None:
    cut = cut_of(values("Parks", "12 *", "3", "14", "4", "2"), confidence={"*": 50.0})
    built = assembled(cut)
    assert codes(built) == ["unreadable_cell"]
    assert first_cell(built) == Unreadable("12 *", refs(cut, 0, 0), UnreadableReason.LOW_CONFIDENCE)


def test_a_refused_or_stale_reading_leaves_a_cell_under_the_floor_unreadable() -> None:
    cut = cut_of(values("Parks", "12", "3", "14", "4", "2"), confidence={"12": 94.9})
    refused = reading(cut, "12", seen="12", read="13", source=SourceKind.OCR)
    stale = reading(cut, "Parks", "12", seen="12", read="12", source=SourceKind.OCR)
    for record, code in ((refused, "reading_refused"), (stale, "stale_reading")):
        built = assembled(cut, CellRecords((record,), (), FLOOR))
        assert codes(built) == [code, "unreadable_cell"], code
        low = Unreadable("12", refs(cut, 0, 0), UnreadableReason.LOW_CONFIDENCE)
        assert first_cell(built) == low, code


def test_each_cell_is_lexed_with_the_source_of_its_own_page() -> None:
    def lines_of(number: int, ocr: str, *rows: str) -> PageLines:
        text = "\n".join((header(), *rows))
        built = page_from_text(f"{ocr}{text}", SHA, number)
        rules = tuple(Rule(Box(x, 12.0, x, 12.0 * (text.count("\n") + 1))) for x in RULE_XS)
        return page_lines(replace(built, rules=rules))

    parks = values("Parks", "12", "3", "14", "4", "2")
    roads = values("Roads", "120", "30", "140", "40", "20")
    pages = (lines_of(3, "", parks), lines_of(4, "#ocr\n", roads, TOTAL))
    cut = cut_pages(Layout("staff", (ERA,), BODY), pages, ON)
    assert isinstance(cut, CutPages), cut
    built = assembled(cut)
    assert built.table is not None
    sources = {
        (row.page, cell.source)
        for row in built.table.rows
        for cell in row.cells
        if isinstance(cell, Amount)
    }
    assert sources == {(3, SourceKind.TEXT_LAYER), (4, SourceKind.OCR)}
