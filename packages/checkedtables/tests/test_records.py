from collections.abc import Sequence
from dataclasses import fields, replace
from datetime import date
from decimal import Decimal
from string import digits
from typing import Any, get_args

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from checkedtables.cells import Amount, Blank, Dash, NotApplicable, Reading, Text, Unreadable
from checkedtables.columns import ColumnSpec, NumberFormat
from checkedtables.kinds import DashMeaning, Grade, SourceKind, UnreadableReason, ValueKind
from checkedtables.lex import digits_kept, lex_cell, transliteration_ok
from checkedtables.records import (
    CellReading,
    CellRecords,
    CorrectedReading,
    DashRule,
    EveryRow,
    PanelReading,
    ReviewedReading,
    UntestedReading,
    apply_reading,
    correction_keeps_digits,
    faint_dash,
    floored,
    left_by_floor,
    pinnable,
    reading_for,
    seen_value,
)
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.table import Finding, Severity
from checkedtables.testing import page_from_text
from checkedtables.words import Page, Word

SHA = Sha256("0123456789abcdef" * 4)
OTHER_SHA = Sha256("f" * 64)
PAGE = 4
OCR = SourceKind.OCR
TEXT_LAYER = SourceKind.TEXT_LAYER
CASH = ColumnSpec("cash", "Cash", ValueKind.MONEY, NumberFormat(decimals=1))
MONEY = ColumnSpec("money", "Money", ValueKind.MONEY, NumberFormat(decimals=None))
COUNT = ColumnSpec("general", "General", ValueKind.COUNT)
LABEL = ColumnSpec("label", "Label", ValueKind.TEXT)
BLANKS = ("", " ", "\t", "\n")
CONFUSABLE_GLYPHS = (
    ("B", "8"),
    ("b", "8"),
    ("D", "0"),
    ("d", "0"),
    ("O", "0"),
    ("o", "0"),
    ("Q", "0"),
    ("q", "0"),
    ("&", "6"),
)
SEEN_SEPARATORS = ("", " ", ",", ".", ": ")
SIGNED = ("{}", "({})", "-{}", "−{}", "–{}", "${}", "$({})", "(${})", "$-{}")
DASH_RULE = DashRule("d1", "cash", ("cash",), EveryRow(), DashMeaning.ZERO, "confirmed on page 2")
CONFUSABLE_TEXT = "".join(glyph for glyph, _ in CONFUSABLE_GLYPHS)


def cash_row(cell: str, page: int = PAGE) -> tuple[Page, tuple[Word, ...]]:
    laid_out = page_from_text(f"#ocr\nTaxes {cell}", SHA, page)
    return laid_out, laid_out.words[1:]


def record(
    seen: str, reading: str | None, held: Sequence[Word], review: str = "r1"
) -> ReviewedReading:
    box = Box.around(word.box for word in held)
    return ReviewedReading(
        review, SHA, "t", PAGE, box, OCR, seen, reading, "read on the rendered page"
    )


def text_word(index: int, text: str, size: float, bottom: float) -> Word:
    box = Box(12.0 * index, bottom - size, 12.0 * index + 6.0 * len(text), bottom)
    return Word(WordRef(SHA, PAGE, index), text, box, False, size, None)


def reviewed(text: str, reading: str | None, col: ColumnSpec = CASH) -> object:
    page, cell_words = cash_row(text)
    found = reading_for(cell_words, page.words, OCR, (record(text, reading, cell_words),))
    assert isinstance(found, ReviewedReading), found
    return apply_reading(lex_cell(cell_words, col, OCR), cell_words, OCR, found)


def assert_finding(
    result: object,
    code: str,
    review: str = "r1",
    page: int = PAGE,
    sha: str = SHA,
    kind: str = "reading",
) -> None:
    assert isinstance(result, Finding), result
    subject = f"{sha[:8]}:{kind}:{review}"
    assert (result.severity, result.code, result.subject, result.page) == (
        Severity.BLOCK,
        code,
        subject,
        page,
    )


def transliterated(seen: str) -> str:
    confusable = dict(CONFUSABLE_GLYPHS)
    return "".join(glyph if glyph in digits else confusable.get(glyph, "") for glyph in seen)


def test_a_reading_restores_a_lost_separator() -> None:
    # VAL-Q35
    page, cell_words = cash_row("2918")
    cell = lex_cell(cell_words, CASH, OCR)
    assert isinstance(cell, Unreadable)
    reading = record("2918", "291.8", cell_words)
    assert reading_for(cell_words, page.words, OCR, (reading,)) == reading
    refs = tuple(word.ref for word in cell_words)
    expected = Amount(Decimal("291.8"), "2918", refs, OCR, Reading.REVIEWED, "r1")
    assert apply_reading(cell, cell_words, OCR, reading) == expected


def test_a_reading_replaces_letters_with_digits() -> None:
    # VAL-Q36
    result = reviewed("1o4.o", "104.0")
    assert isinstance(result, Amount)
    assert str(result.printed) == "104.0"
    assert (result.text, result.source, result.reading, result.review_id) == (
        "1o4.o",
        OCR,
        Reading.REVIEWED,
        "r1",
    )


def test_a_reading_cannot_change_a_digit() -> None:
    # QCASH-Q22, MSCH-Q26
    assert_finding(reviewed("65.8", "85.8"), "reading_refused")
    assert_finding(reviewed("77,500,000", "7,500,000", MONEY), "reading_refused")


def test_moved_text_makes_a_reading_stale() -> None:
    _, before = cash_row("2918")
    reading = record("2918", "291.8", before)
    for after in ("2913", "29 18"):
        page, cell_words = cash_row(after)
        assert_finding(reading_for(cell_words, page.words, OCR, (reading,)), "stale_reading")


def test_a_box_that_holds_part_of_a_cell_is_stale() -> None:
    page, cell_words = cash_row("(29 1)")
    reading = record("1)", "(29.1)", cell_words[1:])
    assert_finding(reading_for(cell_words, page.words, OCR, (reading,)), "stale_reading")


def test_two_readings_for_one_cell_is_a_finding() -> None:
    page, cell_words = cash_row("2918")
    cell_box = record("2918", "291.8", cell_words, "r2")
    row_box = record("Taxes 2918", None, page.words, "r1")
    result = reading_for(cell_words, page.words, OCR, (cell_box, row_box))
    assert_finding(result, "duplicate_reading")
    assert isinstance(result, Finding)
    assert "r1" in result.message and "r2" in result.message


def test_a_reading_on_another_page_or_source_is_no_candidate() -> None:
    page, cell_words = cash_row("2918")
    reading = record("2918", "291.8", cell_words)
    label_box = Box.around(word.box for word in page.words[:1])
    for other in (
        replace(reading, page=PAGE + 1),
        replace(reading, doc_sha256=OTHER_SHA),
        replace(reading, source=SourceKind.TEXT_LAYER),
        replace(reading, box=label_box),
    ):
        assert reading_for(cell_words, page.words, OCR, (other,)) is None, other
    assert reading_for(cell_words, page.words, OCR, ()) is None
    assert reading_for(cell_words, page.words, OCR, (reading,)) == reading


def test_a_box_holds_a_word_within_one_point_of_it() -> None:
    page, cell_words = cash_row("2918")
    reading = record("2918", "291.8", cell_words)
    box = reading.box
    for outside, found in ((1.0, True), (1.01, False)):
        for side in (
            replace(box, x0=box.x0 + outside),
            replace(box, x1=box.x1 - outside),
            replace(box, top=box.top + outside),
            replace(box, bottom=box.bottom - outside),
        ):
            moved = replace(reading, box=side)
            expected = moved if found else None
            assert reading_for(cell_words, page.words, OCR, (moved,)) == expected, side


def test_a_null_reading_accepts_an_unreadable_cell() -> None:
    # VAL-Q36
    _, cell_words = cash_row("B")
    cell = lex_cell(cell_words, CASH, OCR)
    assert isinstance(cell, Unreadable)
    assert apply_reading(cell, cell_words, OCR, record("B", None, cell_words)) == replace(
        cell, accepted_by="r1"
    )


def test_a_box_that_holds_two_cells_is_stale() -> None:
    page = page_from_text("#ocr\nTaxes 7 7", SHA, PAGE)
    first, second = page.words[1:]
    for seen in ("7", "7 7"):
        reading = record(seen, seen, (first, second))
        for cell_words in ((first,), (second,)):
            result = reading_for(cell_words, page.words, OCR, (reading,))
            assert_finding(result, "stale_reading")
            assert isinstance(result, Finding)
            assert result.message == "the words in the box, '7 7', are not the cell's words, '7'"


def test_a_reading_never_lends_its_value_to_another_cell() -> None:
    _, cell_words = cash_row("65.8")
    cell = lex_cell(cell_words, CASH, OCR)
    assert_finding(
        apply_reading(cell, cell_words, OCR, record("85.8", "85.8", cell_words)), "stale_reading"
    )
    elsewhere = replace(record("65.8", "65.8", cell_words), page=PAGE + 1)
    assert_finding(apply_reading(cell, cell_words, OCR, elsewhere), "stale_reading", page=PAGE + 1)


def test_a_negative_reading_is_read() -> None:
    # VAL-Q35
    page, cell_words = cash_row("(29 1)")
    cell = lex_cell(cell_words, CASH, OCR)
    assert isinstance(cell, Unreadable)
    reading = record("(29 1)", "(29.1)", cell_words)
    assert reading_for(cell_words, page.words[::-1], OCR, (reading,)) == reading
    result = apply_reading(cell, cell_words, OCR, reading)
    assert isinstance(result, Amount)
    assert str(result.printed) == "-29.1"


def test_a_reading_with_a_minus_gives_a_negative_amount() -> None:
    _, cell_words = cash_row("45")
    cell = lex_cell(cell_words, CASH, OCR)
    refs = tuple(word.ref for word in cell_words)
    expected = Amount(Decimal("-4.5"), "45", refs, OCR, Reading.REVIEWED, "r1")
    assert apply_reading(cell, cell_words, OCR, record("45", "-4.5", cell_words)) == expected


def test_a_reading_places_the_decimal_point_it_reads() -> None:
    # VAL-Q35
    for reading, expected, exponent in (
        ("29.18", Decimal("29.18"), -2),
        ("291.8", Decimal("291.8"), -1),
    ):
        result = reviewed("2918", reading)
        assert isinstance(result, Amount), (reading, result)
        assert (result.printed, result.printed.as_tuple().exponent) == (expected, exponent), reading


def test_a_reviewed_cell_names_the_record_that_was_applied() -> None:
    # VAL-Q35
    _, cell_words = cash_row("2918")
    cell = lex_cell(cell_words, CASH, OCR)
    refs = tuple(word.ref for word in cell_words)
    for review in ("cash-fy07-q3", "cash-fy08-q1"):
        read = apply_reading(cell, cell_words, OCR, record("2918", "291.8", cell_words, review))
        accepted = apply_reading(cell, cell_words, OCR, record("2918", None, cell_words, review))
        assert read == Amount(Decimal("291.8"), "2918", refs, OCR, Reading.REVIEWED, review)
        assert accepted == replace(cell, accepted_by=review)


def test_a_reviewed_amount_names_the_record_that_was_applied() -> None:
    _, cell_words = cash_row("291.8")
    cell = lex_cell(cell_words, CASH, OCR)
    assert isinstance(cell, Amount), cell
    read = apply_reading(
        cell, cell_words, OCR, record("291.8", "291.8", cell_words, "second-record")
    )
    accepted = apply_reading(
        cell, cell_words, OCR, record("291.8", None, cell_words, "second-record")
    )
    assert read == Amount(
        Decimal("291.8"), "291.8", cell.words, OCR, Reading.REVIEWED, "second-record"
    )
    assert accepted == Unreadable(
        "291.8", cell.words, UnreadableReason.REVIEWED_NULL, "second-record"
    )


def test_a_cell_takes_the_record_boxed_on_it_and_not_the_first_record() -> None:
    page = page_from_text("#ocr\nTaxes 2918 2918", SHA, PAGE)
    left, right = page.words[1:]
    left_record = record("2918", "29.18", (left,), "left")
    right_record = record("2918", "291.8", (right,), "right")
    readings = (left_record, right_record)
    for word, expected, value in (
        (right, right_record, Decimal("291.8")),
        (left, left_record, Decimal("29.18")),
    ):
        found = reading_for((word,), page.words, OCR, readings)
        assert found == expected, (word, found)
        cell = lex_cell((word,), CASH, OCR)
        assert apply_reading(cell, (word,), OCR, found) == Amount(
            value, "2918", (word.ref,), OCR, Reading.REVIEWED, expected.id
        )


def test_a_reviewed_zero_keeps_its_sign() -> None:
    # QCASH-Q53
    result = reviewed("(0.0)", "(0.0)")
    assert isinstance(result, Amount), result
    assert result.printed.as_tuple() == Decimal("-0.0").as_tuple()


def test_a_null_reading_on_an_amount_gives_reviewed_null() -> None:
    _, cell_words = cash_row("65.8")
    cell = lex_cell(cell_words, CASH, OCR)
    assert isinstance(cell, Amount)
    expected = Unreadable("65.8", cell.words, UnreadableReason.REVIEWED_NULL, "r1")
    assert apply_reading(cell, cell_words, OCR, record("65.8", None, cell_words)) == expected


def test_only_an_amount_or_an_unreadable_cell_takes_a_reading() -> None:
    _, cell_words = cash_row("2918")
    refs = tuple(word.ref for word in cell_words)
    for seen, cell in (
        ("", Blank()),
        ("-", Dash("-", refs, DashMeaning.NO_VALUE)),
        ("N/A", NotApplicable("N/A", refs)),
        ("2918", Text("2918", refs)),
    ):
        assert_finding(
            apply_reading(cell, cell_words, OCR, record(seen, None, cell_words)), "reading_refused"
        )
    text_cell = Text("2918", refs)
    assert_finding(
        apply_reading(text_cell, cell_words, OCR, record("2918", "291.8", cell_words)),
        "reading_refused",
    )


def unread_row() -> tuple[Word, ...]:
    _, cell_words = cash_row("--")
    return tuple(replace(word, text="", confidence=0.0) for word in cell_words)


def test_a_dash_is_read_in_a_cell_that_ocr_read_no_word_in() -> None:
    unread = unread_row()
    cell = lex_cell(unread, CASH, OCR)
    refs = tuple(word.ref for word in unread)
    assert isinstance(cell, Unreadable)
    for dash in ("-", "--", "–", "—"):
        found = apply_reading(cell, unread, OCR, record("", dash, unread))
        assert found == Dash("", refs, DashMeaning.NO_VALUE, review_id="r1"), dash
    for other in (":", "I", "", "O", "- -", "---"):
        refused = apply_reading(cell, unread, OCR, record("", other, unread))
        assert_finding(refused, "reading_refused")


def test_a_dash_is_read_in_no_cell_with_a_word_and_on_no_text_layer() -> None:
    for text in ("2918", "1o4.o", "--", ":", "I"):
        _, cell_words = cash_row(text)
        cell = lex_cell(cell_words, CASH, OCR)
        refused = apply_reading(cell, cell_words, OCR, record(text, "--", cell_words))
        assert_finding(refused, "reading_refused")
    unread = unread_row()
    cell = lex_cell(unread, CASH, OCR)
    of_the_layer = replace(record("", "--", unread), source=TEXT_LAYER)
    assert_finding(apply_reading(cell, unread, TEXT_LAYER, of_the_layer), "reading_refused")


def test_a_reading_that_is_not_one_signed_number_is_refused() -> None:
    _, cell_words = cash_row("2918")
    cell = lex_cell(cell_words, CASH, OCR)
    for reading in ("29,18", "+291.8", "291.8-", "2 91.8", "((291.8))", "2.9.18", "291.8 B"):
        assert digits_kept("2918", reading), reading
        assert not transliteration_ok("2918", reading), reading
        result = apply_reading(cell, cell_words, OCR, record("2918", reading, cell_words))
        assert_finding(result, "reading_refused")


def test_a_raised_footnote_digit_stays_out_of_a_reviewed_amount() -> None:
    # VAL-Q28
    cell_words = (
        text_word(0, "$", 6.0, 12.0),
        text_word(1, "2.8", 12.0, 12.0),
        text_word(2, "1", 6.0, 6.0),
    )
    cell = lex_cell(cell_words, CASH, TEXT_LAYER)
    assert isinstance(cell, Amount)
    assert (cell.text, cell.marks) == ("$ 2.8 1", ("1",))
    box = Box.around(word.box for word in cell_words)
    reading = ReviewedReading("r1", SHA, "t", PAGE, box, TEXT_LAYER, "$ 2.8 1", "2.8", "footnote 1")
    assert reading_for(cell_words, cell_words, TEXT_LAYER, (reading,)) == reading
    expected = Amount(
        Decimal("2.8"), "$ 2.8 1", cell.words, TEXT_LAYER, Reading.REVIEWED, "r1", ("1",)
    )
    assert apply_reading(cell, cell_words, TEXT_LAYER, reading) == expected
    assert_finding(
        apply_reading(cell, cell_words, TEXT_LAYER, replace(reading, reading="2.81")),
        "reading_refused",
    )


def test_a_reviewed_amount_keeps_the_marks_of_its_cell() -> None:
    # VAL-Q28
    for text, col, reading, marks in (
        ("242,096*", MONEY, "242096", ("*",)),
        ("2.8 `", CASH, "2.8", ("`",)),
        ("65.8", CASH, "65.8", ()),
    ):
        result = reviewed(text, reading, col)
        assert isinstance(result, Amount), (text, result)
        assert (result.printed, result.marks) == (Decimal(reading), marks), text


def test_a_reading_joins_the_cell_words_in_the_order_given() -> None:
    page, (seven, eight) = cash_row("7 8")
    seven = replace(seven, box=Box(36.0, 1.0, 42.0, 13.0))
    eight = replace(eight, box=Box(36.0, 0.0, 42.0, 12.0))
    page = replace(page, words=(seven, eight))
    words = (eight, seven)
    cell = lex_cell(words, CASH, OCR)
    assert isinstance(cell, Unreadable)
    assert cell.text == "8 7"
    accepted = record("8 7", None, words)
    assert reading_for(words, page.words, OCR, (accepted,)) == accepted
    assert apply_reading(cell, words, OCR, accepted) == replace(cell, accepted_by="r1")
    stale = record("7 8", None, words)
    assert_finding(reading_for(words, page.words, OCR, (stale,)), "stale_reading")


def test_a_word_given_twice_is_not_the_cell() -> None:
    page, (word,) = cash_row("7")
    reading = record("7", None, (word,))
    assert reading_for((word,), page.words, OCR, (reading,)) == reading
    assert_finding(reading_for((word, word), page.words, OCR, (reading,)), "stale_reading")
    assert_finding(reading_for((word,), (*page.words, word), OCR, (reading,)), "stale_reading")


def test_a_word_given_twice_cannot_stand_for_another_word() -> None:
    page, (seven, eight) = cash_row("7 8")
    reading = record("7 7", "77", (seven, eight))
    assert_finding(reading_for((seven, seven), page.words, OCR, (reading,)), "stale_reading")
    printed = replace(reading, seen="7 8")
    assert reading_for((seven, eight), page.words, OCR, (printed,)) == printed


def test_a_reading_cannot_drop_or_add_a_digit_of_another_script() -> None:
    for seen, reading in (
        ("１,234", "234"),
        ("1234", "１２３４"),
        ("１２３４", "１２３４"),
    ):
        assert_finding(reviewed(seen, reading, MONEY), "reading_refused")


def test_a_null_reading_of_other_text_is_stale() -> None:
    _, cell_words = cash_row("65.8")
    cell = lex_cell(cell_words, CASH, OCR)
    assert_finding(
        apply_reading(cell, cell_words, OCR, record("85.8", None, cell_words)), "stale_reading"
    )


def test_a_reading_of_another_file_is_stale() -> None:
    _, cell_words = cash_row("65.8")
    cell = lex_cell(cell_words, CASH, OCR)
    elsewhere = replace(record("65.8", "65.8", cell_words), doc_sha256=OTHER_SHA)
    assert_finding(apply_reading(cell, cell_words, OCR, elsewhere), "stale_reading", sha=OTHER_SHA)


def test_a_cell_with_a_word_on_another_page_is_stale() -> None:
    _, here = cash_row("(29 1)")
    _, there = cash_row("(29 1)", PAGE + 1)
    cell = lex_cell((here[0], there[1]), CASH, OCR)
    for page in (PAGE, PAGE + 1):
        reading = replace(record("(29 1)", "(29.1)", here), page=page)
        assert_finding(
            apply_reading(cell, (here[0], there[1]), OCR, reading), "stale_reading", page=page
        )


def test_a_reading_needs_an_id() -> None:
    _, cell_words = cash_row("2918")
    for blank in BLANKS:
        with pytest.raises(ValueError, match="id"):
            record("2918", "291.8", cell_words, blank)


@pytest.mark.parametrize(
    "sha",
    [
        pytest.param("0123456789abcdef" * 4, id="64_hex_characters_of_plain_text"),
        pytest.param("", id="empty"),
        pytest.param(None, id="none"),
    ],
)
def test_reviewed_reading_refuses_a_sha_that_is_not_a_sha256(sha: Any) -> None:
    box = Box(0.0, 0.0, 10.0, 10.0)
    with pytest.raises(ValueError, match="not a Sha256"):
        ReviewedReading("r1", sha, "t", PAGE, box, OCR, "1", "1", "read on the rendered page")
    reading = ReviewedReading("r1", SHA, "t", PAGE, box, OCR, "1", "1", "read on the rendered page")
    assert reading.doc_sha256 == SHA


def test_a_reading_needs_a_reason() -> None:
    _, cell_words = cash_row("2918")
    for blank in (*BLANKS, " \t "):
        with pytest.raises(ValueError, match="reason"):
            replace(record("2918", "291.8", cell_words), reason=blank)


def test_a_dash_rule_needs_an_id() -> None:
    for blank in BLANKS:
        with pytest.raises(ValueError, match="id"):
            replace(DASH_RULE, id=blank)


def test_one_id_names_one_record() -> None:
    _, cell_words = cash_row("2918")
    reading = record("2918", "291.8", cell_words)
    CellRecords(
        (reading, replace(reading, id="r2")), (DASH_RULE, replace(DASH_RULE, id="d2")), 90.0
    )
    with pytest.raises(ValueError, match="r1"):
        CellRecords((reading, replace(reading, reading="29.18")), (), 90.0)
    with pytest.raises(ValueError, match="d1"):
        CellRecords((), (DASH_RULE, replace(DASH_RULE, columns=("other",))), 90.0)


def test_a_reading_and_a_dash_rule_never_share_an_id() -> None:
    _, cell_words = cash_row("2918")
    reading = record("2918", "291.8", cell_words, DASH_RULE.id)
    with pytest.raises(ValueError, match="d1"):
        CellRecords((reading,), (DASH_RULE,), 90.0)


def test_a_font_code_never_becomes_a_reviewed_number() -> None:
    # VAL-Q05
    page = page_from_text("10(cid:28)", SHA, PAGE)
    refs = tuple(word.ref for word in page.words)
    for column in (COUNT, LABEL):
        cell = lex_cell(page.words, column, TEXT_LAYER)
        assert cell == Unreadable("10(cid:28)", refs, UnreadableReason.FONT_CODE), column.kind
        for value in ("109", "10028", None):
            reading = replace(record("10(cid:28)", value, page.words), source=TEXT_LAYER)
            assert reading_for(page.words, page.words, TEXT_LAYER, (reading,)) == reading
            result = apply_reading(cell, page.words, TEXT_LAYER, reading)
            if value is None:
                expected = Unreadable("10(cid:28)", refs, UnreadableReason.FONT_CODE, "r1")
                assert result == expected, column.kind
            else:
                assert_finding(result, "reading_refused")


def test_a_reviewed_amount_keeps_a_raised_digit_and_a_mark_after_it() -> None:
    # VAL-Q28
    cell_words = (
        text_word(0, "2.8", 12.0, 12.0),
        text_word(1, "1", 6.0, 6.0),
        text_word(2, "*", 12.0, 12.0),
    )
    cell = lex_cell(cell_words, CASH, TEXT_LAYER)
    assert isinstance(cell, Amount)
    assert (cell.printed, cell.text, cell.marks) == (Decimal("2.8"), "2.8 1 *", ("1", "*"))
    box = Box.around(word.box for word in cell_words)
    reading = ReviewedReading("r1", SHA, "t", PAGE, box, TEXT_LAYER, "2.8 1 *", "2.8", "footnote 1")
    assert reading_for(cell_words, cell_words, TEXT_LAYER, (reading,)) == reading
    result = apply_reading(cell, cell_words, TEXT_LAYER, reading)
    assert isinstance(result, Amount), result
    assert (result.printed, result.marks) == (Decimal("2.8"), ("1", "*"))
    assert_finding(
        apply_reading(cell, cell_words, TEXT_LAYER, replace(reading, reading="2.81")),
        "reading_refused",
    )


def test_only_the_mark_words_that_end_a_cell_leave_its_digits() -> None:
    # VAL-Q28
    for texts, accepted, refused in (
        (("1", "1"), "1", "11"),
        (("$", "1", "1"), "1", "11"),
        (("$", "10", "1"), "10", "101"),
    ):
        *number, mark = texts
        cell_words = (
            *(text_word(index, text, 12.0, 12.0) for index, text in enumerate(number)),
            text_word(len(number), mark, 6.0, 6.0),
        )
        cell = lex_cell(cell_words, MONEY, TEXT_LAYER)
        assert isinstance(cell, Amount), texts
        assert cell.marks == (mark,), texts
        seen = " ".join(texts)
        box = Box.around(word.box for word in cell_words)
        reading = ReviewedReading("r1", SHA, "t", PAGE, box, TEXT_LAYER, seen, accepted, "footnote")
        result = apply_reading(cell, cell_words, TEXT_LAYER, reading)
        assert isinstance(result, Amount), (texts, result)
        assert (result.printed, result.marks) == (Decimal(accepted), (mark,)), texts
        assert_finding(
            apply_reading(cell, cell_words, TEXT_LAYER, replace(reading, reading=refused)),
            "reading_refused",
        )


def test_a_box_over_a_word_of_the_next_line_is_stale() -> None:
    first, second = text_word(0, "29", 12.0, 12.0), text_word(1, "1", 12.0, 12.0)
    below = replace(text_word(2, "7", 12.0, 26.0), box=Box(0.0, 14.0, 6.0, 26.0))
    box = Box.around((first.box, below.box))
    assert not box.contains(second.box, 1.0)
    reading = ReviewedReading("r1", SHA, "t", PAGE, box, TEXT_LAYER, "29 1", "29.1", "lost point")
    result = reading_for((first, second), (first, second, below), TEXT_LAYER, (reading,))
    assert_finding(result, "stale_reading")


def test_a_reading_joins_the_cell_words_as_given_and_not_by_left_edge() -> None:
    left, right = text_word(0, "7", 12.0, 12.0), text_word(1, "8", 12.0, 12.0)
    cell_words = (right, left)
    box = Box.around(word.box for word in cell_words)
    accepted = ReviewedReading("r1", SHA, "t", PAGE, box, TEXT_LAYER, "8 7", None, "printed 8 7")
    assert reading_for(cell_words, cell_words, TEXT_LAYER, (accepted,)) == accepted
    stale = replace(accepted, seen="7 8")
    assert_finding(reading_for(cell_words, cell_words, TEXT_LAYER, (stale,)), "stale_reading")


@given(
    st.sampled_from("123456789"),
    st.text(digits + CONFUSABLE_TEXT, max_size=3),
    st.sampled_from(SEEN_SEPARATORS),
    st.sampled_from(digits),
    st.text(digits + CONFUSABLE_TEXT, max_size=3),
    st.integers(1, 8),
    st.sampled_from(("", ",")),
    st.sampled_from(SIGNED),
)
@example("2", "918", "", "0", "", 3, "", "{}")
@example("2", "9", " ", "1", "", 2, "", "({})")
@example("6", "9", ",", "2", "", 2, ",", "{}")
@example("6", "7", ": ", "3", "", 2, "", "-{}")
@example("1", "o4", ".", "0", "", 3, "", "{}")
@example("1", "", ",", "2", "34", 2, ",", "$({})")
def test_a_reading_the_rule_accepts_keeps_the_digits_seen(
    first: str,
    rest: str,
    separator: str,
    second: str,
    tail: str,
    point: int,
    grouping: str,
    sign: str,
) -> None:
    head, after = first + rest, second + tail
    seen = head + separator + after
    seen_digits = transliterated(seen)
    grouped = separator == "," and len(after) == 3
    printed = separator not in ("", ",") or (separator == "," and not grouped)
    whole = len(transliterated(head)) if printed else min(point, len(seen_digits))
    number = format(int(seen_digits[:whole]), grouping)
    fraction = seen_digits[whole:]
    reading = sign.format(f"{number}.{fraction}" if fraction else number)
    assert transliteration_ok(seen, reading), (seen, reading)
    page, cell_words = cash_row(seen)
    found = reading_for(cell_words, page.words, OCR, (record(seen, reading, cell_words),))
    assert isinstance(found, ReviewedReading), (seen, found)
    result = apply_reading(lex_cell(cell_words, CASH, OCR), cell_words, OCR, found)
    assert isinstance(result, Amount), (seen, reading, result)
    assert transliterated(format(result.printed.copy_abs(), "f")) == seen_digits, (seen, reading)
    minus = "" if sign in ("{}", "${}") else "-"
    expected = Decimal(minus + seen_digits[:whole] + (f".{fraction}" if fraction else ""))
    assert (result.printed, result.printed.as_tuple()) == (expected, expected.as_tuple()), (
        seen,
        reading,
    )


def test_a_reading_of_another_source_or_box_is_stale_for_the_cell() -> None:
    _, cell_words = cash_row("2918")
    cell = lex_cell(cell_words, CASH, OCR)
    reading = record("2918", "291.8", cell_words)
    assert isinstance(apply_reading(cell, cell_words, OCR, reading), Amount)
    other_layer = replace(reading, source=TEXT_LAYER)
    assert_finding(apply_reading(cell, cell_words, OCR, other_layer), "stale_reading")
    assert_finding(apply_reading(cell, cell_words, TEXT_LAYER, reading), "stale_reading")
    beside = replace(reading, box=Box(200.0, 0.0, 230.0, 12.0))
    assert_finding(apply_reading(cell, cell_words, OCR, beside), "stale_reading")


def test_apply_reading_refuses_words_that_are_not_the_cell_s() -> None:
    _, cell_words = cash_row("29 18")
    cell = lex_cell(cell_words, CASH, OCR)
    with pytest.raises(ValueError, match="not the words of the cell"):
        apply_reading(cell, cell_words[:1], OCR, record("29 18", None, cell_words))


def test_a_text_layer_reading_of_a_confusable_is_refused_and_an_ocr_one_is_not() -> None:
    page = page_from_text("15030B", SHA, PAGE)
    cell = lex_cell(page.words, MONEY, TEXT_LAYER)
    printed = replace(record("15030B", "150308", page.words), source=TEXT_LAYER)
    assert_finding(apply_reading(cell, page.words, TEXT_LAYER, printed), "reading_refused")
    ocr = page_from_text("#ocr\n15030B", SHA, PAGE)
    scanned = apply_reading(cell, ocr.words, OCR, record("15030B", "150308", ocr.words))
    assert isinstance(scanned, Amount)


def test_a_lone_o_reads_as_zero_through_an_ocr_reading_alone() -> None:
    for letter in ("O", "o"):
        ocr = page_from_text(f"#ocr\n{letter}", SHA, PAGE)
        cell = lex_cell(ocr.words, COUNT, OCR)
        assert cell == Unreadable(letter, (ocr.words[0].ref,), UnreadableReason.NOT_A_NUMBER)
        read = apply_reading(cell, ocr.words, OCR, record(letter, "0", ocr.words))
        assert isinstance(read, Amount), read
        assert (read.printed, read.reading, read.review_id) == (Decimal(0), Reading.REVIEWED, "r1")
        printed = page_from_text(letter, SHA, PAGE)
        on_text = replace(record(letter, "0", printed.words), source=TEXT_LAYER)
        text_cell = lex_cell(printed.words, COUNT, TEXT_LAYER)
        assert_finding(
            apply_reading(text_cell, printed.words, TEXT_LAYER, on_text), "reading_refused"
        )
    for seen, read in (("O5", "0.5"), ("O5", "5"), ("B", "8"), ("Q", "0"), ("D", "0")):
        ocr = page_from_text(f"#ocr\n{seen}", SHA, PAGE)
        cell = lex_cell(ocr.words, COUNT, OCR)
        result = apply_reading(cell, ocr.words, OCR, record(seen, read, ocr.words))
        assert_finding(result, "reading_refused")


def test_a_confirmation_on_a_text_layer_waits_for_step_8() -> None:
    # Rows 36 and 37 of VAL section 3.2.1, which join on a text layer
    for texts in (("1", "37,332,523"), ("67,215,504.0", "0")):
        page = page_from_text(" ".join(texts), SHA, PAGE)
        cell = lex_cell(page.words, MONEY, TEXT_LAYER)
        assert isinstance(cell, Amount), texts
        seen, value = " ".join(texts), format(cell.printed, "f")
        assert not transliteration_ok(seen, value), texts
        found = replace(record(seen, value, page.words), source=TEXT_LAYER)
        assert_finding(apply_reading(cell, page.words, TEXT_LAYER, found), "reading_refused")


def test_an_ocr_reading_that_confirms_its_amount_keeps_its_number_and_sign() -> None:
    for text in ("(0.0)", "-0.0", "1,234.5 *", "291.8"):
        page = page_from_text(f"#ocr\n{text}", SHA, PAGE)
        cell = lex_cell(page.words, CASH, OCR)
        assert isinstance(cell, Amount), text
        value = format(cell.printed, "f")
        result = apply_reading(cell, page.words, OCR, record(text, value, page.words))
        assert isinstance(result, Amount), (text, result)
        assert result.printed.as_tuple() == cell.printed.as_tuple(), text
        assert (result.reading, result.marks) == (Reading.REVIEWED, cell.marks), text


def test_floored_makes_a_number_dash_or_mark_with_a_word_under_the_floor_unreadable() -> None:
    page = page_from_text("#ocr\n12 - N/A 1o4", SHA, PAGE)
    for word in page.words:
        low = replace(word, confidence=94.9)
        cell = lex_cell((low,), COUNT, OCR)
        result = floored(cell, (low,), 95.0)
        if isinstance(cell, Amount | Dash | NotApplicable):
            assert result == Unreadable(word.text, cell.words, UnreadableReason.LOW_CONFIDENCE)
        else:
            assert result == cell
        assert floored(cell, (replace(word, confidence=95.0),), 95.0) == cell


def test_floored_keeps_a_number_under_the_floor_at_or_over_the_pinned_floor() -> None:
    page = page_from_text("#ocr\n0 0.0 (0) 10 1,912,500 (3,627) - N/A O o 7,4 1o4", SHA, PAGE)
    numbers = {"0", "0.0", "(0)", "10", "1,912,500", "(3,627)"}
    for word in page.words:
        for confidence in (0.0, 12.5, 49.9, 94.9):
            low = replace(word, confidence=confidence)
            cell = lex_cell((low,), MONEY, OCR)
            plain = floored(cell, (low,), 95.0)
            assert isinstance(cell, Amount) is (word.text in numbers), word.text
            if word.text in numbers:
                assert floored(cell, (low,), 95.0, pinned_floor=0.0) == cell, word.text
                assert pinnable(cell, (low,), 95.0, 0.0), word.text
                assert isinstance(plain, Unreadable), word.text
            else:
                assert floored(cell, (low,), 95.0, pinned_floor=0.0) == plain, word.text
                assert not pinnable(cell, (low,), 95.0, 0.0), word.text
            under = confidence < 12.5
            kept = floored(cell, (low,), 95.0, pinned_floor=12.5)
            assert kept == (plain if under or word.text not in numbers else cell), word.text
            assert pinnable(cell, (low,), 95.0, 12.5) is (word.text in numbers and not under)
        sure = replace(word, confidence=95.0)
        cell = lex_cell((sure,), MONEY, OCR)
        assert floored(cell, (sure,), 95.0, pinned_floor=0.0) == cell, word.text
        assert not pinnable(cell, (sure,), 95.0, 0.0), word.text


def test_a_dash_under_the_floor_stays_a_dash_only_where_its_column_lists_its_word() -> None:
    for text in ("--", "-", "$ --", "12", "N/A"):
        page = page_from_text(f"#ocr\n{text}", SHA, PAGE)
        low = tuple(replace(word, confidence=40.0) for word in page.words)
        cell = lex_cell(low, MONEY, OCR)
        unread = floored(cell, low, 95.0)
        assert isinstance(unread, Unreadable), text
        for listed in ((), (":",), ("--", ":")):
            col = replace(MONEY, ocr_dashes=listed)
            left = left_by_floor(cell, low, col, CellRecords((), (), 95.0))
            assert left == (cell if text in listed else unread), (text, listed)


def test_a_dash_is_faint_when_only_its_columns_list_makes_it_one() -> None:
    listing = replace(MONEY, ocr_dashes=("--", ":"))
    for text, confidence, faint in (
        ("--", 94.9, True),
        ("--", 95.0, False),
        (":", 44.0, True),
        (":", 99.0, True),
        ("$ --", 95.0, False),
        ("0", 44.0, False),
    ):
        page = page_from_text(f"#ocr\n{text}", SHA, PAGE)
        words = tuple(replace(word, confidence=confidence) for word in page.words)
        assert faint_dash(lex_cell(words, listing, OCR), words, 95.0) is faint, (text, confidence)
    layer = page_from_text("--", SHA, PAGE).words
    assert not faint_dash(lex_cell(layer, listing, TEXT_LAYER), layer, 95.0)


def test_a_value_that_a_record_gave_or_a_text_layer_prints_is_never_pinnable() -> None:
    ocr = page_from_text("#ocr\n1,912,500", SHA, PAGE).words
    low = tuple(replace(word, confidence=40.0) for word in ocr)
    cell = lex_cell(low, MONEY, OCR)
    assert isinstance(cell, Amount)
    assert pinnable(cell, low, 95.0, 0.0)
    reviewed_cell = apply_reading(cell, low, OCR, record("1,912,500", "1912500", low))
    assert isinstance(reviewed_cell, Amount)
    assert not pinnable(reviewed_cell, low, 95.0, 0.0)
    layer = page_from_text("1,912,500", SHA, PAGE).words
    assert not pinnable(lex_cell(layer, MONEY, TEXT_LAYER), layer, 95.0, 0.0)


def test_the_pinned_floor_is_never_over_the_confidence_floor() -> None:
    assert CellRecords((), (), 95.0, pinned_floor=95.0).pinned_floor == 95.0
    assert CellRecords((), (), 95.0).pinned_floor is None
    with pytest.raises(ValueError, match="pinned floor"):
        CellRecords((), (), 95.0, pinned_floor=95.1)


def correction(
    seen: str, reading: str, held: Sequence[Word], review: str = "c1"
) -> CorrectedReading:
    box = Box.around(word.box for word in held)
    reason = "ink fills the glyph, and the row's sum gives 53"
    day = date(2026, 12, 11)
    return CorrectedReading(review, SHA, "t", PAGE, box, seen, reading, reason, "owner", day)


def untested(seen: str, reading: str, held: Sequence[Word], review: str = "u1") -> UntestedReading:
    made = correction(seen, reading, held, review)
    return UntestedReading(*(getattr(made, field.name) for field in fields(made)))


def corrected(text: str, reading: str, confidence: float = 100.0) -> object:
    page, cell_words = cash_row(text)
    low = tuple(replace(word, confidence=confidence) for word in cell_words)
    words = (page.words[0], *low)
    record = correction(text, reading, low)
    assert reading_for(low, words, OCR, (record,)) == record
    return apply_reading(lex_cell(low, COUNT, OCR), low, OCR, record)


def test_a_correction_gives_a_corrected_amount_that_names_it() -> None:
    for confidence in (96.8, 77.3):
        result = corrected("63", "53", confidence)
        _, cell_words = cash_row("63")
        refs = tuple(word.ref for word in cell_words)
        expected = Amount(Decimal(53), "63", refs, OCR, Reading.CORRECTED, "c1")
        assert result == expected, confidence
    result = corrected("1,766", "1,756")
    assert isinstance(result, Amount)
    assert (result.printed, result.text, result.review_id) == (Decimal(1756), "1,766", "c1")


def test_a_correction_of_an_unreadable_cell_gives_a_corrected_amount() -> None:
    for text, reading, reason, value in (
        (".1,816,142", "1,816,142", UnreadableReason.GROUPING, Decimal(1816142)),
        (".63", "53", UnreadableReason.GROUPING, Decimal(53)),
        ("6.3", "5.3", UnreadableReason.DECIMALS, Decimal("5.3")),
        ("63%", "53", UnreadableReason.PERCENT_SIGN, Decimal(53)),
    ):
        page, cell_words = cash_row(text)
        cell = lex_cell(cell_words, COUNT, OCR)
        assert isinstance(cell, Unreadable) and cell.reason is reason, text
        record = correction(text, reading, cell_words)
        assert reading_for(cell_words, page.words, OCR, (record,)) == record
        refs = tuple(word.ref for word in cell_words)
        expected = Amount(value, text, refs, OCR, Reading.CORRECTED, "c1")
        assert apply_reading(cell, cell_words, OCR, record) == expected, text


def test_only_an_amount_or_an_unreadable_cell_takes_a_correction() -> None:
    _, cell_words = cash_row("63")
    refs = tuple(word.ref for word in cell_words)
    record = correction("63", "53", cell_words)
    for cell in (
        Blank(),
        Dash("63", refs, DashMeaning.NO_VALUE),
        NotApplicable("63", refs),
        Text("63", refs),
    ):
        found = apply_reading(cell, cell_words, OCR, record)
        assert_finding(found, "reading_refused", "c1", kind="correction")


def test_a_correction_of_an_unreadable_cell_that_fails_its_rule_is_refused() -> None:
    for text, reading in (
        ("Bob", "808"),
        ("408,491,218 1,234", "4084912181234"),
        (".63", ".63"),
        ("63%", "63"),
    ):
        page, cell_words = cash_row(text)
        cell = lex_cell(cell_words, COUNT, OCR)
        assert isinstance(cell, Unreadable), text
        record = correction(text, reading, cell_words)
        assert reading_for(cell_words, page.words, OCR, (record,)) == record
        found = apply_reading(cell, cell_words, OCR, record)
        assert_finding(found, "reading_refused", "c1", kind="correction")


def test_a_correction_on_a_text_layer_is_no_candidate_and_is_stale_when_applied() -> None:
    page = page_from_text("Taxes 63", SHA, PAGE)
    cell_words = page.words[1:]
    record = correction("63", "53", cell_words)
    assert reading_for(cell_words, page.words, TEXT_LAYER, (record,)) is None
    cell = lex_cell(cell_words, COUNT, TEXT_LAYER)
    found = apply_reading(cell, cell_words, TEXT_LAYER, record)
    assert_finding(found, "stale_reading", "c1", kind="correction")


def test_a_correction_whose_box_or_seen_is_off_is_stale() -> None:
    page, cell_words = cash_row("63")
    cell = lex_cell(cell_words, COUNT, OCR)
    other_seen = correction("68", "58", cell_words)
    both_words = correction("63", "53", page.words)
    elsewhere = replace(correction("63", "53", cell_words), box=Box(0.0, 0.0, 6.0, 12.0))
    for record in (other_seen, both_words):
        found = reading_for(cell_words, page.words, OCR, (record,))
        assert_finding(found, "stale_reading", "c1", kind="correction")
    for record in (other_seen, elsewhere):
        found = apply_reading(cell, cell_words, OCR, record)
        assert_finding(found, "stale_reading", "c1", kind="correction")


def test_a_correction_that_changes_another_digit_is_applied() -> None:
    for text, reading, value in (
        ("63", "43", Decimal(43)),
        ("63", "530", Decimal(530)),
        ("63", "5.3", Decimal("5.3")),
        ("4", "0", Decimal(0)),
        ("13,553", "13,563", Decimal(13563)),
        ("t", "0", Decimal(0)),
        ("6B", "58", Decimal(58)),
    ):
        result = corrected(text, reading)
        assert isinstance(result, Amount), (text, reading, result)
        assert (result.printed, result.text, result.reading) == (value, text, Reading.CORRECTED)
    for reading in ("63", "-53", "(53)", "5B"):
        assert_finding(corrected("63", reading), "reading_refused", "c1", kind="correction")


def test_a_correction_that_confirms_an_amount_with_a_mark_is_refused() -> None:
    for text, reading in (("1*", "1"), ("1,234 *", "1,234"), ("(5,678)\u2021", "(5,678)")):
        page, cell_words = cash_row(text)
        cell = lex_cell(cell_words, COUNT, OCR)
        assert isinstance(cell, Amount) and cell.marks, (text, cell)
        record = correction(text, reading, cell_words)
        assert reading_for(cell_words, page.words, OCR, (record,)) == record
        found = apply_reading(cell, cell_words, OCR, record)
        assert_finding(found, "reading_refused", "c1", kind="correction")


def test_a_correction_that_changes_the_sign_of_an_amount_is_refused() -> None:
    for text, reading in (("(5,678)\u2021", "5,678"), ("5,678 *", "(5,688)"), ("(63)", "53")):
        _, cell_words = cash_row(text)
        cell = lex_cell(cell_words, COUNT, OCR)
        assert isinstance(cell, Amount), (text, cell)
        found = apply_reading(cell, cell_words, OCR, correction(text, reading, cell_words))
        assert_finding(found, "reading_refused", "c1", kind="correction")


def test_a_correction_may_drop_the_minus_of_an_amount_and_change_nothing_else() -> None:
    result = corrected("-11.0", "11.0")
    assert isinstance(result, Amount), result
    assert (result.printed, result.text, result.reading) == (
        Decimal("11.0"),
        "-11.0",
        Reading.CORRECTED,
    )
    assert seen_value(result) == Decimal("-11.0")
    assert not correction_keeps_digits(result)
    for reading in ("(11.0)", "11.1", "-11.0"):
        refused = corrected("-11.0", reading)
        assert_finding(refused, "reading_refused", "c1", kind="correction")


def test_a_correction_that_confirms_the_number_an_earlier_record_gave_is_refused() -> None:
    _, cell_words = cash_row("63")
    cell = corrected("63", "53")
    assert isinstance(cell, Amount)
    assert (cell.text, cell.printed) == ("63", Decimal(53))
    found = apply_reading(cell, cell_words, OCR, correction("63", "53", cell_words))
    assert_finding(found, "reading_refused", "c1", kind="correction")


def test_a_correction_that_changes_the_sign_an_earlier_record_gave_is_refused() -> None:
    _, cell_words = cash_row("63")
    cell = reviewed("63", "-63", COUNT)
    assert isinstance(cell, Amount)
    assert (cell.text, cell.printed) == ("63", Decimal(-63))
    found = apply_reading(cell, cell_words, OCR, correction("63", "53", cell_words))
    assert_finding(found, "reading_refused", "c1", kind="correction")


def test_seen_value_reads_a_cell_less_a_mark_with_no_space() -> None:
    for text, reading, value, seen in (
        ("(5,678)\u2021", "(5,688)", Decimal(-5688), Decimal(-5678)),
        ("242,096 *", "242,098", Decimal(242098), Decimal(242096)),
        ("13,553\xb9", "13,563", Decimal(13563), Decimal(13553)),
    ):
        result = corrected(text, reading)
        assert isinstance(result, Amount), (text, result)
        assert result.printed == value, text
        assert seen_value(result) == seen, text


def test_a_corrected_amount_tells_whether_it_keeps_its_digits() -> None:
    for text, reading, keeps in (
        ("(4.920)\u2021", "(4,920)", True),
        ("4.524 *", "4,524", True),
        ("(55.000)", "(55,000)", True),
        ("12.037.221", "12,037,221", True),
        ("D", "0", True),
        ("4", "0", False),
        ("13,553", "13,563", False),
        ("(5,678)\u2021", "(5,688)", False),
        ("63 *", "53", False),
    ):
        _, cell_words = cash_row(text)
        cell = lex_cell(cell_words, MONEY, OCR)
        result = apply_reading(cell, cell_words, OCR, correction(text, reading, cell_words))
        assert isinstance(result, Amount), (text, result)
        assert correction_keeps_digits(result) is keeps, (text, reading)
    _, cell_words = cash_row("1,234")
    direct = lex_cell(cell_words, MONEY, OCR)
    assert isinstance(direct, Amount)
    reviewed_cell = apply_reading(direct, cell_words, OCR, record("1,234", "1234", cell_words))
    assert isinstance(reviewed_cell, Amount)
    untested_cell = apply_reading(direct, cell_words, OCR, untested("1,234", "1,284", cell_words))
    assert isinstance(untested_cell, Amount)
    for uncorrected in (direct, reviewed_cell, untested_cell):
        with pytest.raises(ValueError, match="corrected"):
            correction_keeps_digits(uncorrected)


def test_a_reading_and_a_correction_on_one_cell_are_duplicates() -> None:
    page, cell_words = cash_row("63")
    both = (correction("63", "53", cell_words), record("63", "63", cell_words))
    found = reading_for(cell_words, page.words, OCR, both)
    assert_finding(found, "duplicate_reading", "c1", kind="correction")
    assert isinstance(found, Finding)
    assert "c1" in found.message and "r1" in found.message


def test_a_correction_needs_an_id_a_reason_and_a_reader() -> None:
    _, cell_words = cash_row("63")
    made = correction("63", "53", cell_words)
    for blank in BLANKS:
        for field in ("id", "reason", "read_by"):
            with pytest.raises(ValueError, match="needs"):
                replace(made, **{field: blank})
    with pytest.raises(ValueError, match="Sha256"):
        replace(made, doc_sha256="a" * 64)
    with pytest.raises(ValueError, match="c1"):
        CellRecords((made, replace(record("63", "63", cell_words), id="c1")), (), 95.0)


def test_cell_reading_is_the_four_records() -> None:
    assert get_args(CellReading) == (
        ReviewedReading,
        CorrectedReading,
        UntestedReading,
        PanelReading,
    )
    shapes = [
        [(field.name, field.type) for field in fields(kind)]
        for kind in (CorrectedReading, UntestedReading)
    ]
    assert shapes[0] == shapes[1]


def test_an_untested_reading_gives_an_untested_amount() -> None:
    for text, reading, value, seen, marks in (
        ("5.6", "5.8", Decimal("5.8"), Decimal("5.6"), ()),
        ("(5.6)\u2021", "(5.8)", Decimal("-5.8"), Decimal("-5.6"), ("\u2021",)),
        ("5.6 *", "5.8", Decimal("5.8"), Decimal("5.6"), ("*",)),
    ):
        page, laid_out = cash_row(text)
        cell_words = tuple(replace(word, confidence=77.3) for word in laid_out)
        made = untested(text, reading, cell_words)
        page_words = (page.words[0], *cell_words)
        assert reading_for(cell_words, page_words, OCR, (made,)) == made, text
        result = apply_reading(lex_cell(cell_words, CASH, OCR), cell_words, OCR, made)
        refs = tuple(word.ref for word in cell_words)
        assert result == Amount(value, text, refs, OCR, Reading.UNTESTED, "u1", marks), text
        assert isinstance(result, Amount)
        assert seen_value(result) == seen, text


def test_an_untested_reading_is_refused_where_a_correction_is() -> None:
    page, cell_words = cash_row("63")
    refs = tuple(word.ref for word in cell_words)
    cell = lex_cell(cell_words, COUNT, OCR)
    made = untested("63", "53", cell_words)
    for other in (
        Blank(),
        Dash("63", refs, DashMeaning.NO_VALUE),
        NotApplicable("63", refs),
        Text("63", refs),
    ):
        found = apply_reading(other, cell_words, OCR, made)
        assert_finding(found, "reading_refused", "u1", kind="untested")
    for reading in ("63", "-53", "(53)", "5B"):
        found = apply_reading(cell, cell_words, OCR, untested("63", reading, cell_words))
        assert_finding(found, "reading_refused", "u1", kind="untested")
    for earlier, reading in ((corrected("63", "53"), "53"), (reviewed("63", "-63", COUNT), "53")):
        assert isinstance(earlier, Amount)
        found = apply_reading(earlier, cell_words, OCR, untested("63", reading, cell_words))
        assert_finding(found, "reading_refused", "u1", kind="untested")
    elsewhere = replace(made, box=Box(0.0, 0.0, 6.0, 12.0))
    for stale in (untested("68", "58", cell_words), elsewhere):
        found = apply_reading(cell, cell_words, OCR, stale)
        assert_finding(found, "stale_reading", "u1", kind="untested")
    found = reading_for(cell_words, page.words, OCR, (untested("63", "53", page.words),))
    assert_finding(found, "stale_reading", "u1", kind="untested")
    layer = page_from_text("Taxes 63", SHA, PAGE)
    on_layer = untested("63", "53", layer.words[1:])
    assert reading_for(layer.words[1:], layer.words, TEXT_LAYER, (on_layer,)) is None
    layer_cell = lex_cell(layer.words[1:], COUNT, TEXT_LAYER)
    found = apply_reading(layer_cell, layer.words[1:], TEXT_LAYER, on_layer)
    assert_finding(found, "stale_reading", "u1", kind="untested")


def test_an_unreadable_cell_takes_no_untested_reading() -> None:
    for text, reading in (("6.3", "5.3"), ("63%", "53"), (".63", "53"), ("3.810.1", "3870.1")):
        _, cell_words = cash_row(text)
        cell = lex_cell(cell_words, COUNT, OCR)
        assert isinstance(cell, Unreadable), text
        applied = apply_reading(cell, cell_words, OCR, correction(text, reading, cell_words))
        assert isinstance(applied, Amount), text
        found = apply_reading(cell, cell_words, OCR, untested(text, reading, cell_words))
        assert_finding(found, "reading_refused", "u1", kind="untested")


def test_an_untested_reading_beside_another_record_of_its_cell_is_a_duplicate() -> None:
    page, cell_words = cash_row("63")
    made = untested("63", "53", cell_words)
    for other in (
        record("63", "63", cell_words, "z1"),
        correction("63", "53", cell_words, "z1"),
        untested("63", "58", cell_words, "z1"),
    ):
        for both in ((made, other), (other, made)):
            found = reading_for(cell_words, page.words, OCR, both)
            assert_finding(found, "duplicate_reading", "u1", kind="untested")
            assert isinstance(found, Finding)
            assert "u1" in found.message and "z1" in found.message


def test_an_untested_reading_needs_an_id_a_reason_and_a_reader() -> None:
    _, cell_words = cash_row("63")
    made = untested("63", "53", cell_words)
    for blank in BLANKS:
        for field in ("id", "table", "reason", "read_by"):
            with pytest.raises(ValueError, match="needs"):
                replace(made, **{field: blank})
    with pytest.raises(ValueError, match="Sha256"):
        replace(made, doc_sha256="a" * 64)


def panel(
    seen: str,
    reading: str,
    held: Sequence[Word],
    grade: Grade = Grade.AGREED,
    others: tuple[str, ...] = (),
) -> PanelReading:
    box = Box.around(word.box for word in held)
    return PanelReading("p1", SHA, "t", PAGE, box, seen, reading, grade, others, "code wrote it")


def test_a_panel_reading_gives_an_amount_of_its_grade() -> None:
    graded = {
        Grade.PROVEN: Reading.PANEL_PROVEN,
        Grade.AGREED: Reading.PANEL_AGREED,
        Grade.UNCERTAIN: Reading.PANEL_UNCERTAIN,
    }
    assert graded.keys() == set(Grade)
    for text, reading, value, marks in (
        ("5.6", "5.8", Decimal("5.8"), ()),
        ("5.6", "5.6", Decimal("5.6"), ()),
        ("(5.6)\u2021", "-5.8", Decimal("-5.8"), ("\u2021",)),
        ("(5.6)", "5.6", Decimal("5.6"), ()),
        (".5.6", "5.6", Decimal("5.6"), ()),
        ("t", "0", Decimal(0), ()),
    ):
        page, laid_out = cash_row(text)
        cell_words = tuple(replace(word, confidence=77.3) for word in laid_out)
        refs = tuple(word.ref for word in cell_words)
        for grade, how in graded.items():
            made = panel(text, reading, cell_words, grade, ("9.9",))
            page_words = (page.words[0], *cell_words)
            assert reading_for(cell_words, page_words, OCR, (made,)) == made, text
            result = apply_reading(lex_cell(cell_words, CASH, OCR), cell_words, OCR, made)
            assert result == Amount(value, text, refs, OCR, how, "p1", marks), (text, grade)


def test_a_panel_record_applies_to_its_document_box_and_seen_text_alone() -> None:
    page, cell_words = cash_row("63")
    cell = lex_cell(cell_words, COUNT, OCR)
    made = panel("63", "53", cell_words)
    assert reading_for(cell_words, page.words, OCR, (made,)) == made
    for elsewhere in (replace(made, doc_sha256=OTHER_SHA), replace(made, page=PAGE + 1)):
        assert reading_for(cell_words, page.words, OCR, (elsewhere,)) is None
        found = apply_reading(cell, cell_words, OCR, elsewhere)
        assert_finding(
            found,
            "stale_reading",
            "p1",
            kind="panel",
            sha=elsewhere.doc_sha256,
            page=elsewhere.page,
        )
    off = replace(made, box=Box(0.0, 0.0, 6.0, 12.0))
    assert reading_for(cell_words, page.words, OCR, (off,)) is None
    assert_finding(apply_reading(cell, cell_words, OCR, off), "stale_reading", "p1", kind="panel")
    wide = panel("63", "53", page.words)
    found = reading_for(cell_words, page.words, OCR, (wide,))
    assert_finding(found, "stale_reading", "p1", kind="panel")
    other_text = panel("68", "53", cell_words)
    for found in (
        reading_for(cell_words, page.words, OCR, (other_text,)),
        apply_reading(cell, cell_words, OCR, other_text),
    ):
        assert_finding(found, "stale_reading", "p1", kind="panel")


def test_a_panel_record_on_a_text_layer_is_no_candidate_and_is_stale_when_applied() -> None:
    page = page_from_text("Taxes 63", SHA, PAGE)
    cell_words = page.words[1:]
    made = panel("63", "53", cell_words)
    assert reading_for(cell_words, page.words, TEXT_LAYER, (made,)) is None
    cell = lex_cell(cell_words, COUNT, TEXT_LAYER)
    found = apply_reading(cell, cell_words, TEXT_LAYER, made)
    assert_finding(found, "stale_reading", "p1", kind="panel")


def test_only_an_amount_or_an_unreadable_cell_takes_a_panel_record() -> None:
    _, cell_words = cash_row("63")
    refs = tuple(word.ref for word in cell_words)
    made = panel("63", "53", cell_words)
    for cell in (
        Blank(),
        Dash("63", refs, DashMeaning.NO_VALUE),
        NotApplicable("63", refs),
        Text("63", refs),
    ):
        found = apply_reading(cell, cell_words, OCR, made)
        assert_finding(found, "reading_refused", "p1", kind="panel")


def test_a_panel_record_beside_a_record_of_any_kind_on_its_cell_is_a_duplicate() -> None:
    page, cell_words = cash_row("63")
    made = panel("63", "53", cell_words)
    for other in (
        record("63", "63", cell_words, "z1"),
        correction("63", "53", cell_words, "z1"),
        untested("63", "53", cell_words, "z1"),
        replace(made, id="z1"),
    ):
        for both in ((made, other), (other, made)):
            found = reading_for(cell_words, page.words, OCR, both)
            assert_finding(found, "duplicate_reading", "p1", kind="panel")
            assert isinstance(found, Finding)
            assert "p1" in found.message and "z1" in found.message


def test_a_panel_record_needs_its_words_and_one_number_for_each_candidate() -> None:
    _, cell_words = cash_row("63")
    made = panel("63", "53", cell_words, others=("58", "-53"))
    assert made.values == (Decimal(53), Decimal(58), Decimal(-53))
    for blank in BLANKS:
        for field in ("id", "table", "reason"):
            with pytest.raises(ValueError, match="needs"):
                replace(made, **{field: blank})
    with pytest.raises(ValueError, match="Sha256"):
        replace(made, doc_sha256="a" * 64)
    for change in ({"reading": "5B"}, {"reading": ""}, {"others": ("58", "t")}):
        with pytest.raises(ValueError, match="no number"):
            replace(made, **change)
    for change in ({"others": ("53",)}, {"others": ("58", "58.0")}):
        with pytest.raises(ValueError, match="twice"):
            replace(made, **change)
