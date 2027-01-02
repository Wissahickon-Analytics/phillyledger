from collections.abc import Callable, Sequence
from dataclasses import replace
from decimal import Decimal
from itertools import pairwise, product
from re import compile
from string import ascii_letters, digits, punctuation

from hypothesis import assume, example, given, settings
from hypothesis import strategies as st

from checkedtables.cells import Amount, Blank, Cell, Dash, NotApplicable, Text, Unreadable
from checkedtables.columns import ColumnSpec, NumberFormat
from checkedtables.kinds import (
    DashMeaning,
    PercentSign,
    Pieces,
    SourceKind,
    UnreadableReason,
    ValueKind,
)
from checkedtables.lex import (
    correction_ok,
    digits_kept,
    keeps_digits,
    lex_cell,
    prints_confusable,
    split_numeric_runs,
    transliteration_ok,
    untested_ok,
)
from checkedtables.lines import group_lines, has_values
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.testing import page_from_text
from checkedtables.words import Word

SHA = Sha256("a" * 64)
MONEY = ColumnSpec("money", "Money", ValueKind.MONEY, NumberFormat(decimals=None))
CASH = ColumnSpec("cash", "Cash", ValueKind.MONEY, NumberFormat(decimals=1))
CENTS = ColumnSpec("cents", "Cents", ValueKind.MONEY, NumberFormat(decimals=2))
COUNT_COLUMN = ColumnSpec("count", "Count", ValueKind.COUNT)
PERCENT = ColumnSpec(
    "percent", "Percent", ValueKind.PERCENT, NumberFormat(None, PercentSign.OPTIONAL)
)
PIECES = NumberFormat(None, PercentSign.OPTIONAL, Pieces.JOIN)
PIECED_MONEY = ColumnSpec("money", "Money", ValueKind.MONEY, PIECES)
PIECED_PERCENT = ColumnSpec("percent", "Percent", ValueKind.PERCENT, PIECES)
YEAR = ColumnSpec("year", "Year", ValueKind.YEAR)
CODE = ColumnSpec("code", "Code", ValueKind.CODE)
LABEL = ColumnSpec("label", "Label", ValueKind.TEXT)
FONT_CODE_CELLS = (
    ("10(cid:28)",),
    ("(cid:21)",),
    ("(cid:21)", "1,234"),
    ("(cid:7)", "Taxes"),
    ("$", "(cid:21)", "1,234"),
    ("Wage", "(cid:7)", "Tax"),
    ("$", "10(cid:28)"),
    ("1,234", "(cid:21)"),
    ("Taxes", "12(cid:3)"),
    ("E(cid:121)PENSES",),
)
MINUS_GLYPHS = ("-", "\u2212", "\u2013", "\u2014")
DASHES = ("-", "--", "\u2013", "\u2014")
OCR_DASHES = ("--", ":", ";", "I")
GROUPINGS = ("", ",")
NEGATIVES = ("()", *MINUS_GLYPHS)
DOLLARS = (("", ""), ("$", ""), ("", "$"), ("$ ", ""))
EDGE_VALUES = (Decimal("-0.00"), Decimal("12345678901234567890.123456789"))
FIRST_LINE = {SourceKind.TEXT_LAYER: "", SourceKind.OCR: "#ocr\n"}
NO_CONFIDENCES = (None, None, None, None)
JOIN_FORMS = (
    ("1 23,456", "123456.0", "123456", "Amount 123456"),
    ("(1 23,456)", "-123456.0", "-123456", "Amount -123456"),
    ("-1 23,456", "None", "None", "Unreadable two_tokens"),
    ("$1 23,456", "None", "None", "Unreadable two_tokens"),
    ("-$1 23,456", "None", "-123456", "Unreadable two_tokens"),
    ("1.2 3", "1.23", "1.23", "Amount 1.23"),
    ("(1.2 3)", "-1.23", "-1.23", "Amount -1.23"),
    ("-1.2 3", "-1.23", "-1.23", "Amount -1.23"),
    ("$1.2 3", "1.23", "1.23", "Amount 1.23"),
    ("-$1.2 3", "None", "-1.23", "Amount -1.23"),
    ("67,215,504.0 0", "67215504.0", "67215504.00", "Amount 67215504.00"),
    ("(67,215,504.0 0)", "-67215504.0", "-67215504.00", "Amount -67215504.00"),
    ("-67,215,504.0 0", "-67215504.0", "-67215504.00", "Amount -67215504.00"),
    ("$67,215,504.0 0", "67215504.0", "67215504.00", "Amount 67215504.00"),
    ("-$67,215,504.0 0", "None", "-67215504.00", "Amount -67215504.00"),
    ("$ 1 23,456", "123456.0", "123456", "Amount 123456"),
    ("$ (1 23,456)", "None", "None", "Unreadable two_tokens"),
    ("$ -1 23,456", "-123456.0", "-123456", "Unreadable two_tokens"),
    ("$ $1 23,456", "None", "None", "Unreadable two_tokens"),
    ("$ -$1 23,456", "None", "None", "Unreadable two_tokens"),
    ("$ 1.2 3", "1.23", "1.23", "Amount 1.23"),
    ("$ (1.2 3)", "None", "None", "Unreadable two_tokens"),
    ("$ -1.2 3", "-1.23", "-1.23", "Amount -1.23"),
    ("$ $1.2 3", "None", "None", "Unreadable grouping"),
    ("$ -$1.2 3", "None", "None", "Unreadable grouping"),
    ("$ 67,215,504.0 0", "67215504.0", "67215504.00", "Amount 67215504.00"),
    ("$ (67,215,504.0 0)", "None", "None", "Unreadable two_tokens"),
    ("$ -67,215,504.0 0", "-67215504.0", "-67215504.00", "Amount -67215504.00"),
    ("$ $67,215,504.0 0", "None", "None", "Unreadable grouping"),
    ("$ -$67,215,504.0 0", "None", "None", "Unreadable grouping"),
)
MARKED_JOIN_FORMS = (
    ("1 23,456\xb9", "1 23,456", "123456.0", "123456", "Amount 123456"),
    ("1 23,456 *", "1 23,456", "123456.0", "123456", "Amount 123456"),
    ("1 23,456\xb9\xb2 **", "1 23,456", "123456.0", "123456", "Amount 123456"),
    ("(1 23,456)†", "(1 23,456)", "-123456.0", "-123456", "Amount -123456"),
    ("-1 23,456 \xb9", "-1 23,456", "None", "None", "Unreadable two_tokens"),
    ("$1 23,456*", "$1 23,456", "None", "None", "Unreadable two_tokens"),
    ("1.2 3\xb2", "1.2 3", "1.23", "1.23", "Unreadable two_tokens"),
    ("1.2 3*", "1.2 3", "1.23", "1.23", "Unreadable two_tokens"),
    ("1.2 3 *", "1.2 3", "1.23", "1.23", "Amount 1.23"),
    ("-$1.2 3 ‡", "-$1.2 3", "None", "-1.23", "Amount -1.23"),
    ("$ 1.2 3 #", "$ 1.2 3", "1.23", "1.23", "Amount 1.23"),
    ("$ (1.2 3) *", "$ (1.2 3)", "None", "None", "Unreadable two_tokens"),
    ("67,215,504.0 0 `", "67,215,504.0 0", "67215504.0", "67215504.00", "Amount 67215504.00"),
    ("67,215,504.0 0\xb9", "67,215,504.0 0", "67215504.0", "67215504.00", "Unreadable two_tokens"),
    (
        "(67,215,504.0 0)\xb9",
        "(67,215,504.0 0)",
        "-67215504.0",
        "-67215504.00",
        "Amount -67215504.00",
    ),
    ("1234.5 6 *", "1234.5 6", "None", "None", "Unreadable two_tokens"),
)
RAISED_MARKS = ("", "*", "**", "`", "\xb9", "†")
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
FRAGMENTS = (
    "0",
    "7",
    "12",
    "345",
    "1,234",
    "37,332,523",
    ".5",
    ",",
    ".",
    "$",
    "%",
    "(",
    ")",
    "+",
    *MINUS_GLYPHS,
    "o",
    "B",
    "TAX",
    " ",
    "*",
    "`",
    "\xb9",
    "\u2020",
)
NUMBERS = (
    "0",
    "7",
    "12",
    "007",
    "1234",
    "1,234",
    "1,23",
    "12.30",
    "0.05",
    "37,332,523",
    "67,215,504.0",
)
SIGNED = ("{}", "({})", "{}%", "({}%)", "-{}", "\u2212{}", "\u2013{}", "\u2014{}", "${}", "$({})")
SIGNED_MORE = (
    "(${})",
    "-${}",
    "$-{}",
    "+{}",
    "{}-",
    "({}",
    "--{}",
    "$${}",
    "{}*",
    "{}\xb9",
    "{}%*",
)
values = st.builds(
    lambda sign, number, decimals: Decimal((sign, tuple(map(int, str(number))), -decimals)),
    st.integers(0, 1),
    st.integers(0, 10**40),
    st.integers(0, 12),
)
number_words = st.builds(
    str.format, st.sampled_from(SIGNED) | st.sampled_from(SIGNED_MORE), st.sampled_from(NUMBERS)
)
word_texts = number_words | st.lists(st.sampled_from(FRAGMENTS), max_size=4).map("".join)
value_words = number_words | st.sampled_from((*DASHES, "N/A", "NA", "\u2212", "B", "%"))
raised_words = st.just("") | st.builds(
    str.__add__, st.sampled_from(digits), st.sampled_from(RAISED_MARKS)
)
printed_numbers = st.builds(
    lambda *form: printed(*form).split(" "),
    values,
    st.sampled_from(GROUPINGS),
    st.sampled_from(NEGATIVES),
    st.sampled_from(DOLLARS),
)
ocr_confidences = st.none() | st.floats(min_value=0.0, max_value=100.0)


def words(*texts: str) -> tuple[Word, ...]:
    return page_from_text(" ".join(texts), SHA, 1).words


def lexed(text: str, col: ColumnSpec = MONEY) -> Cell:
    page = page_from_text(text, SHA, 1)
    return lex_cell(page.words, col, page.source.kind)


def amount(text: str, col: ColumnSpec = MONEY) -> Amount:
    cell = lexed(text, col)
    assert isinstance(cell, Amount), (text, cell)
    return cell


def reason(text: str, col: ColumnSpec = MONEY) -> str:
    cell = lexed(text, col)
    assert isinstance(cell, Unreadable), (text, cell)
    return cell.reason


def described(cell: Cell) -> str:
    match cell:
        case Amount(printed=printed):
            return f"Amount {printed}"
        case Unreadable(reason=reason):
            return f"Unreadable {reason}"
        case _:
            return type(cell).__name__


def placed(index: int, text: str, size: float, bottom: float) -> Word:
    box = Box(12.0 * index, bottom - size, 12.0 * index + 6.0 * len(text), bottom)
    return Word(WordRef(SHA, 1, index), text, box, False, size, None)


def placed_cell(texts: list[str], raised: str) -> list[Word]:
    cell_words = [placed(index, text, 12.0, 12.0) for index, text in enumerate(texts)]
    if raised and decimal_digits(texts[-1]):
        cell_words.append(placed(len(texts), raised, 6.0, 6.0))
    return cell_words


def printed(value: Decimal, grouping: str, negative: str, dollar: tuple[str, str]) -> str:
    outside, inside = dollar
    magnitude = f"{inside}{format(value.copy_abs(), f'{grouping}f')}"
    if not value.is_signed():
        return f"{outside}{magnitude}"
    if negative == "()":
        return f"{outside}({magnitude})"
    return f"{outside}{negative}{magnitude}"


def decimal_digits(text: str) -> str:
    return "".join(character for character in text if character in digits)


def after_a_hyphen(text: str, gap: float) -> tuple[Word, ...]:
    number = placed(1, text, 12.0, 12.0)
    hyphen = replace(number, ref=WordRef(SHA, 1, 0), text="\u2010")
    x1 = number.box.x0 - gap
    return replace(hyphen, box=replace(number.box, x0=x1 - 4.0, x1=x1)), number


def prints_a_sign(text: str) -> bool:
    places = [index for index, character in enumerate(text) if character in digits]
    lead, tail = text[: places[0]], text[places[-1] + 1 :]
    return any(glyph in lead for glyph in MINUS_GLYPHS) or ("(" in lead and ")" in tail)


def fixed_column(text: str, col: ColumnSpec) -> ColumnSpec:
    fraction = text.rpartition(".")[2] if "." in text else ""
    return replace(col, fmt=replace(col.fmt, decimals=len(decimal_digits(fraction))))


def in_every_printed_form(test: Callable[..., None]) -> Callable[..., None]:
    for form in product(EDGE_VALUES, GROUPINGS, NEGATIVES, DOLLARS, SourceKind):
        test = example(*form)(test)
    return test


@given(
    values,
    st.sampled_from(GROUPINGS),
    st.sampled_from(NEGATIVES),
    st.sampled_from(DOLLARS),
    st.sampled_from(tuple(SourceKind)),
)
@in_every_printed_form
@example(Decimal("0.00001"), "", "-", ("", ""), SourceKind.TEXT_LAYER)
@example(Decimal("1234.567890"), ",", "()", ("$", ""), SourceKind.TEXT_LAYER)
@example(Decimal("-1234.567890"), "", "\u2014", ("", "$"), SourceKind.TEXT_LAYER)
@example(Decimal("-3.0"), "", "()", ("", ""), SourceKind.OCR)
@example(Decimal("828904.89"), ",", "()", ("", ""), SourceKind.OCR)
def test_lexer_round_trip(
    value: Decimal, grouping: str, negative: str, dollar: tuple[str, str], source: SourceKind
) -> None:
    text = printed(value, grouping, negative, dollar)
    page = page_from_text(f"{FIRST_LINE[source]}{text}", SHA, 1)
    for col in (MONEY, fixed_column(text, MONEY)):
        cell = lex_cell(page.words, col, page.source.kind)
        assert isinstance(cell, Amount), (text, source, col)
        assert (cell.printed.as_tuple(), cell.source) == (value.as_tuple(), source), (text, source)


@settings(max_examples=500)
@given(
    number_words.map(lambda text: [text])
    | st.lists(word_texts, min_size=1, max_size=3)
    | printed_numbers,
    raised_words,
    st.sampled_from((MONEY, CASH, COUNT_COLUMN, PERCENT)),
    st.sampled_from(tuple(SourceKind)),
    st.lists(ocr_confidences, min_size=4, max_size=4),
    st.sampled_from((False, None)),
)
@example(["007"], "", MONEY, SourceKind.TEXT_LAYER, NO_CONFIDENCES, False)
@example(["1", "37,332,523"], "", MONEY, SourceKind.TEXT_LAYER, NO_CONFIDENCES, False)
@example(["67,215,504.0", "0"], "", MONEY, SourceKind.TEXT_LAYER, NO_CONFIDENCES, False)
@example(["$", "2.8"], "1", CASH, SourceKind.TEXT_LAYER, NO_CONFIDENCES, False)
@example(["2.8"], "2", MONEY, SourceKind.TEXT_LAYER, NO_CONFIDENCES, False)
@example(["2.8"], "1*", MONEY, SourceKind.TEXT_LAYER, NO_CONFIDENCES, False)
@example(["0.05%*"], "", PERCENT, SourceKind.TEXT_LAYER, NO_CONFIDENCES, False)
@example(["5%"], "", PERCENT, SourceKind.TEXT_LAYER, NO_CONFIDENCES, False)
@example(["65.8"], "", CASH, SourceKind.OCR, (89.0, None, None, None), False)
@example(["$", "(828,904.89)"], "1", CENTS, SourceKind.OCR, (100.0, 0.0, 51.5, None), False)
@example(["5.6"], "", CASH, SourceKind.OCR, (99.21337127685547, None, None, None), None)
@example(["74.98"], "", PERCENT, SourceKind.TEXT_LAYER, NO_CONFIDENCES, False)
def test_amount_digits_are_the_digits_of_its_words(
    texts: list[str],
    raised: str,
    col: ColumnSpec,
    source: SourceKind,
    confidences: Sequence[float | None],
    bold: bool | None,
) -> None:
    cell_words = placed_cell(texts, raised)
    if source is SourceKind.OCR:
        cell_words = [
            replace(word, bold=bold, confidence=confidences[index])
            for index, word in enumerate(cell_words)
        ]
    joined = " ".join(texts)
    for column in (col, fixed_column(joined, col)):
        cell = lex_cell(cell_words, column, source)
        if isinstance(cell, Amount):
            fraction = joined.rpartition(".")[2] if "." in joined else ""
            assert decimal_digits(format(cell.printed.copy_abs(), "f")) == decimal_digits(joined)
            assert cell.printed.as_tuple().exponent == -len(decimal_digits(fraction))
            assert cell.printed.is_signed() == prints_a_sign(joined), (joined, source)


@settings(max_examples=500)
@given(
    st.lists(word_texts, min_size=1, max_size=3),
    st.sampled_from(("", "1")),
    st.sampled_from((MONEY, CASH, COUNT_COLUMN, PERCENT)),
    st.sampled_from(tuple(SourceKind)),
)
@example(["(29", "1)"], "", CASH, SourceKind.TEXT_LAYER)
@example(["$", "1", "37,332,523"], "1", MONEY, SourceKind.TEXT_LAYER)
@example(["$", "2.8", "`"], "", CASH, SourceKind.OCR)
@example(["10,", "936,", "234"], "", MONEY, SourceKind.TEXT_LAYER)
def test_a_cell_keeps_the_text_and_ref_of_every_word(
    texts: list[str], raised: str, col: ColumnSpec, source: SourceKind
) -> None:
    cell_words = placed_cell(texts, raised)
    cell = lex_cell(cell_words, col, source)
    if isinstance(cell, Amount | Unreadable):
        assert cell.text == " ".join(word.text for word in cell_words), (texts, cell)
        assert cell.words == tuple(word.ref for word in cell_words), (texts, cell)


@settings(max_examples=500)
@given(
    st.sampled_from(("", "$")),
    value_words.map(lambda text: [text]) | st.lists(value_words, min_size=1, max_size=2),
    st.sampled_from(("", "*", "`", "\xb9", "\u2020", "**")),
    st.sampled_from(("words", "one word")),
)
@example("$", ["1", "37,332,523"], "*", "words")
@example("", ["2.8"], "`", "words")
@example("$", ["-"], "", "one word")
def test_a_lexed_value_is_a_value_word(
    dollar: str, numbers: list[str], mark: str, spacing: str
) -> None:
    cell_text = " ".join(text for text in (dollar, *numbers, mark) if text)
    page = page_from_text(f"Taxes {cell_text}", SHA, 1)
    label, *cell_words = page.words
    if spacing == "one word":
        cell_words = [replace(cell_words[0], text=cell_text)]
    (line,) = group_lines(replace(page, words=(label, *cell_words)))
    cell = lex_cell(line.words[1:], PERCENT, page.source.kind)
    if isinstance(cell, Amount | Dash | NotApplicable):
        assert has_values(line), (cell_text, spacing)


def test_a_hyphen_alone_is_a_dash_in_every_number_column() -> None:
    # SUPOP-Q32: FY2013 to FY2019 and FY2021 print U+2010 for a dash.
    for column in (MONEY, CENTS, COUNT_COLUMN, PERCENT):
        for text in ("\u2010", "$ \u2010"):
            assert described(lexed(text, column)) == "Dash", (column.name, text)
    assert lexed("\u2010", LABEL) == Text("\u2010", (WordRef(SHA, 1, 0),))


def test_a_hyphen_that_touches_a_number_is_its_minus() -> None:
    # SUPOP-Q77: the percents of FY2021 pages 15 and 18, and a prior actual of FY2018 page 22.
    for text, column, value in (
        ("2.75", PERCENT, "-2.75"),
        ("435.43%", PERCENT, "-435.43"),
        ("49.88", CENTS, "-49.88"),
        ("26,600.00", CENTS, "-26600.00"),
    ):
        two = after_a_hyphen(text, 0.0)
        refs = tuple(word.ref for word in two)
        assert lex_cell(two, column, SourceKind.TEXT_LAYER) == Amount(
            Decimal(value), f"\u2010 {text}", refs, SourceKind.TEXT_LAYER
        )


def test_a_hyphen_is_no_minus_apart_from_a_number_or_before_a_sign() -> None:
    for two in (
        after_a_hyphen("2.75", 3.0),
        after_a_hyphen("(2.75)", 0.0),
        after_a_hyphen("-2.75", 0.0),
        after_a_hyphen("$2.75", 0.0),
    ):
        cell = lex_cell(two, PERCENT, SourceKind.TEXT_LAYER)
        assert isinstance(cell, Unreadable), two


def test_transliteration_refuses_a_digit_swap() -> None:
    # QCASH-Q22, MSCH-Q26
    assert transliteration_ok("1o4.o", "104.0")
    assert transliteration_ok("2918", "291.8")
    assert not transliteration_ok("65.8", "85.8")
    assert not transliteration_ok("77,500,000", "7,500,000")
    assert not transliteration_ok("7,500,000", "77,500,000")
    assert not transliteration_ok("291.8", "219.8")


def test_transliteration_refuses_digits_that_are_not_ascii() -> None:
    for seven in ("７", "٧"):
        assert not transliteration_ok(f"{seven}7,500,000", "7,500,000"), seven
        assert not transliteration_ok("7,500,000", f"{seven}7,500,000"), seven
        assert not transliteration_ok(seven, "7"), seven
        assert not transliteration_ok("7", seven), seven
    assert transliteration_ok("1,234\xb9", "1234")
    assert digits_kept("1234", "1,234\xb9")
    assert not transliteration_ok("1234", "1,234\xb9")


def test_a_font_code_is_no_evidence_of_a_digit() -> None:
    # VAL-Q05
    for reading in ("109", "10028", "1028", "10"):
        assert not transliteration_ok("10(cid:28)", reading), reading
    for reading in ("021", "21", "0", ""):
        assert not transliteration_ok("(cid:21)", reading), reading


def test_confusable_glyphs_are_pinned() -> None:
    confusable = dict(CONFUSABLE_GLYPHS)
    for glyph in f"{ascii_letters}{punctuation}\xb9\u2212\u039f\uff10":
        for digit in digits:
            expected = confusable.get(glyph) == digit
            assert transliteration_ok(f"1{glyph}", f"1{digit}") is expected, (glyph, digit)


def test_transliteration_reads_every_glyph_in_order() -> None:
    assert transliteration_ok("(59.8j", "(59.8)")
    assert transliteration_ok("1B&D", "1860")
    assert not transliteration_ok("1B&D", "1806")
    assert digits_kept("B&D", "860")
    assert not transliteration_ok("B&D", "860")
    assert not transliteration_ok("291.8", "2918.1")
    assert not transliteration_ok("291.8", "291.")
    assert not transliteration_ok("1,185.9", "1,165.9")


# Design section 16.2: each row of its table that clauses 1 to 5 decide, as seen, reading,
# whether the rule passes it, and the clause that fails.
SECTION_16_2 = (
    ("408,491,218 NET PROFITS TAX", "4084912180", False, 2),
    ("TOTAL TAX REVENUE *", "0", False, 2),
    ("#DIV/0!", "0.0%", False, 2),
    ("29l8", "29.8", False, 2),
    ("10( cid:28)", "10028", False, 2),
    ("Bob", "808", False, 2),
    ("5-3", "53", False, 2),
    ("408,491,218 1,234", "4084912181234", False, 3),
    ("110,626,142.01 92.31", "1106261420192.31", False, 3),
    ("29.18", "291.8", False, 4),
    ("29.", "2.9", False, 4),
    ("(29.1)", "29.1", False, 5),
    ("$-5", "5", False, 5),
    ("6 30,223", "630223", False, 3),
    ("B $23,014", "823014", False, 2),
    (".5", "5", False, 4),
    ("(29.8l", "(29.8)", False, 2),
    ("Q2", "0.2", False, 2),
    ("69,2", "6.92", False, 4),
    ("67:3", "673", False, 4),
    ("\u20102.75", "2.75", False, 5),
    ("2918", "291.8", True, None),
    ("1o4.o", "104.0", True, None),
    ("(29 1)", "(29.1)", True, None),
    ("67: 3", "67.3", True, None),
    ("69,2", "69.2", True, None),
    ("1,370,4", "1370.4", True, None),
    ("(59.8j", "(59.8)", True, None),
    ("$ 2.8", "2.8", True, None),
    ("$(1,234)", "(1234)", True, None),
    ("2Q", "20", True, None),
    ("15030B", "150308", True, None),
    ("\u2010435.43%", "-435.43%", True, None),
    ("65.8", "85.8", False, 1),
    ("77,500,000", "7,500,000", False, 1),
    ("O", "0", True, None),
    ("o", "0", True, None),
    ("O5", "0.5", False, 2),
    ("l2", "12", False, 1),
    ("B", "8", False, 2),
    ("Q", "0", False, 2),
    ("O O", "0.0", False, 2),
)


def test_the_reading_rule_gives_each_result_of_section_16_2() -> None:
    assert len(SECTION_16_2) == 42
    for seen, reading, passes, clause in SECTION_16_2:
        assert transliteration_ok(seen, reading) is passes, (seen, reading)
        assert digits_kept(seen, reading) is (clause != 1), (seen, reading)
    assert prints_confusable("15030B")
    assert not prints_confusable("150,308")


# Shape 1 of docs/plans/signed-scan-cells.md: seen, reading, whether a correction passes, and
# whether it keeps every digit, which only a correction that passes states.
CORRECTIONS = (
    ("63", "53", True, False),
    ("63", "43", True, False),
    ("4", "0", True, False),
    ("t", "0", True, False),
    ("6B", "58", True, False),
    ("63", "5.3", True, False),
    (".63", "53", True, False),
    ("(5,678)‡", "(5,688)", True, False),
    ("242,096 *", "242,098", True, False),
    (".1,816,142", "1,816,142", True, True),
    ("(4.920)", "(4,920)", True, True),
    ("12.037.221", "12,037,221", True, True),
    ("9.1,145", "91,145", True, True),
    ("29.18", "291.8", True, True),
    ("D", "0", True, True),
    ("6B", "68", True, True),
    ("-11.0", "11.0", True, False),
    ("\u221263 *", "63", True, False),
    ("63", "63", False, None),
    ("1*", "1", False, None),
    ("242,096 *", "242,096", False, None),
    ("63", "-63", False, None),
    ("(63)", "63", False, None),
    ("-63", "53", False, None),
    ("-6B", "68", False, None),
    ("-0", "0", False, None),
    ("-63", "(63)", False, None),
    ("(5,678)‡", "5,678", False, None),
    ("(6.436.292)", "6,436,292", False, None),
    ("Bob", "808", False, None),
    (".-63", "-63", False, None),
    ("408,491,218 1,234", "4084912181234", False, None),
    ("12 345", "12,345", False, None),
    ("(cid:3)", "5", False, None),
    ("63", "abc", False, None),
)


def test_a_correction_gives_each_result_of_its_rule() -> None:
    assert len(CORRECTIONS) == 35
    for seen, reading, passes, _ in CORRECTIONS:
        assert correction_ok(seen, reading) is passes, (seen, reading)


def test_keeps_digits_gives_each_result_of_its_rule() -> None:
    for seen, reading, passes, keeps in CORRECTIONS:
        if passes:
            assert keeps_digits(seen, reading) is keeps, (seen, reading)
    for seen, reading in (("Bob", "808"), ("408,491,218 1,234", "4084912181234")):
        assert digits_kept(seen, reading), (seen, reading)
        assert not keeps_digits(seen, reading), (seen, reading)


def test_untested_ok_reads_one_number_as_another() -> None:
    for seen, reading in (
        ("5.6", "5.8"),
        ("27.0", "27.6"),
        ("(5,678)‡", "(5,688)"),
        ("242,096 *", "242,098"),
    ):
        assert untested_ok(seen, reading), (seen, reading)
    refused = [(seen, reading) for seen, reading, passes, _ in CORRECTIONS if not passes]
    assert len(refused) == 17
    for seen, reading in refused:
        assert not untested_ok(seen, reading), (seen, reading)


def test_untested_ok_keeps_the_minus_that_a_correction_may_drop() -> None:
    for seen, reading in (("-11.0", "11.0"), ("\u221263 *", "63")):
        assert correction_ok(seen, reading), (seen, reading)
        assert not untested_ok(seen, reading), (seen, reading)


def test_untested_ok_refuses_a_text_that_reads_as_no_number() -> None:
    for seen, reading in (
        ("3.810.1", "3870.1"),
        ("t", "0"),
        (".1,816,142", "1,816,142"),
        ("6B", "58"),
    ):
        assert correction_ok(seen, reading), (seen, reading)
        assert not untested_ok(seen, reading), (seen, reading)


CONFUSABLE_TEXT = "".join(glyph for glyph, _ in CONFUSABLE_GLYPHS)
CORRECTION_LEADS = (("", False), ("$", False), ("(", True), ("-", True), ("\u2212", True))
LONE_GLYPHS = (*CONFUSABLE_TEXT, "t", "a", ",", ".", "*", "+")
LABEL_WORDS = ("Bob", "TAX", "Hith.", "(cid:3)", "Award", "FY", "l2")
END_GLYPHS = ("", "*", "\u2021", "\xb9", "*\u2020")
END_WORDS = ("", " *", " \u2021", " * #")


@st.composite
def number_word(draw: st.DrawFn) -> tuple[str, str, bool]:
    lead, signed = draw(st.sampled_from(CORRECTION_LEADS))
    first = draw(st.sampled_from(("", ".", ",")))
    body = draw(st.sampled_from(digits)) + draw(
        st.text(f"{digits}{CONFUSABLE_TEXT}.,:", max_size=7)
    )
    close = ")" if lead == "(" else ""
    word = f"{lead}{first}{body}{close}"
    return word, word + draw(st.sampled_from(END_GLYPHS)), signed


@st.composite
def seen_texts(draw: st.DrawFn) -> tuple[str, str, str, bool]:
    kind = draw(st.sampled_from(("number", "glyph", "label", "two")))
    if kind == "number":
        bare, word, signed = draw(number_word())
    elif kind == "glyph":
        bare = word = draw(st.sampled_from(LONE_GLYPHS))
        signed = False
    elif kind == "label":
        bare = word = draw(st.sampled_from(LABEL_WORDS))
        signed = False
    else:
        first, _, signed = draw(number_word())
        second, _, _ = draw(number_word())
        bare = word = f"{first} {second}"
    return f"{word}{draw(st.sampled_from(END_WORDS))}", kind, bare, signed


def readings_of(seen: str) -> st.SearchStrategy[str]:
    glyphs = "".join(_digit_of(glyph) for glyph in seen)
    return st.one_of(
        st.just(seen),
        st.just(glyphs),
        st.just(seen[1:].rstrip(" *\u2020\u2021\xb9#")),
        st.just(f"({glyphs})" if glyphs else glyphs),
        st.just(f"-{glyphs}"),
        st.builds(str, st.integers(-(10**9), 10**9)),
        st.builds(lambda whole, part: f"{whole}.{part}", st.integers(0, 10**6), st.integers(0, 99)),
        st.sampled_from(("0", "(0)", "1,234", "(1,234)", "5B", "", "abc", "1*")),
    )


def _digit_of(glyph: str) -> str:
    return glyph if glyph in digits else dict(CONFUSABLE_GLYPHS).get(glyph, "")


def one_number(reading: str) -> Amount | None:
    cell = lex_cell(words(reading), MONEY, SourceKind.OCR) if reading.strip() else None
    return cell if isinstance(cell, Amount) and not cell.marks and " " not in reading else None


@settings(max_examples=500)
@given(st.data())
def test_a_correction_never_confirms_what_ocr_read_and_changes_a_sign_only_by_dropping_a_minus(
    data: st.DataObject,
) -> None:
    seen, kind, bare, signed = data.draw(seen_texts())
    reading = data.draw(readings_of(seen))
    if not correction_ok(seen, reading):
        return
    read = one_number(reading)
    assert read is not None, (seen, reading)
    assert kind in ("number", "glyph"), (seen, reading)
    if kind == "number" and read.printed.is_signed() is not signed:
        assert bare[0] in "-\u2212" and bare[1:] == reading, (seen, reading)
    as_seen = lex_cell(words(bare), MONEY, SourceKind.OCR)
    if isinstance(as_seen, Amount):
        assert as_seen.printed != read.printed, (seen, reading)


@settings(max_examples=500)
@given(st.data())
def test_a_correction_that_keeps_its_digits_prints_the_digit_glyphs_ocr_saw(
    data: st.DataObject,
) -> None:
    seen, kind, bare, signed = data.draw(seen_texts())
    reading = data.draw(readings_of(seen))
    if not keeps_digits(seen, reading):
        return
    read = one_number(reading)
    assert read is not None, (seen, reading)
    assert digits_kept(seen, reading), (seen, reading)
    assert kind == "number" or (kind == "glyph" and bare in CONFUSABLE_TEXT), (seen, reading)
    assert read.printed.is_signed() is (signed and kind == "number"), (seen, reading)


def test_bare_integers_never_join() -> None:  # QPOS-Q27, VAL-Q21
    cell = lex_cell(words("12", "345"), COUNT_COLUMN, SourceKind.TEXT_LAYER)
    assert isinstance(cell, Unreadable)


def test_bare_integers_never_join_in_a_money_column() -> None:
    # VAL-Q21, QPOS-Q27
    for text in ("12 345", "1 2", "12 345 678", "12, 345"):
        assert reason(text) == "two_tokens", text


def test_two_amounts_in_one_cell_never_join() -> None:
    for text in ("4727 402.5", "1234.5 6", "12 3,456", "204,935 3,344", "746,066,499 726,847,660"):
        assert reason(text) == "two_tokens", text


def test_count_and_ocr_cells_never_join() -> None:
    assert isinstance(
        lex_cell(words("1", "23,456"), COUNT_COLUMN, SourceKind.TEXT_LAYER), Unreadable
    )
    assert reason("#ocr\n67,215,504.0 0") == "two_tokens"
    assert reason("-1 37,332,523") == "two_tokens"
    assert reason("$1 37,332,523") == "two_tokens"
    assert amount("1 23,456").printed == Decimal("123456")
    assert amount("67,215,504.0 0").printed.as_tuple() == Decimal("67215504.00").as_tuple()


def test_no_cell_joins_that_both_old_readers_refuse() -> None:
    # VAL-Q09, VAL-Q28
    for text, old_amount, old_decimal, new in JOIN_FORMS:
        cell = lexed(text)
        assert described(cell) == new, text
        assert isinstance(cell, Unreadable) or (old_amount, old_decimal) != ("None", "None"), text
    for text, unmarked, old_amount, old_decimal, new in MARKED_JOIN_FORMS:
        cell = lexed(text)
        assert text.startswith(unmarked), text
        assert described(cell) == new, text
        assert isinstance(cell, Unreadable) or (old_amount, old_decimal) != ("None", "None"), text
        if isinstance(cell, Amount):
            assert "".join(cell.marks) == text.removeprefix(unmarked).replace(" ", ""), text


def test_spaces_after_commas_never_join() -> None:
    # VAL-Q33
    assert reason("10, 936, 234") == "two_tokens"
    assert reason("(1, 130, 698)") == "two_tokens"


def test_join_shapes_keep_their_token_limits() -> None:
    assert amount("(1 37,332,523)").printed == Decimal("-137332523")
    assert amount("-67,215,504.0 0").printed == Decimal("-67215504.00")
    assert amount("$67,215,504.0 0").printed == Decimal("67215504.00")
    assert amount("123.5 6").printed == Decimal("123.56")
    assert amount("1 37,332,523", PERCENT).printed == Decimal("137332523")
    for text in (
        "1 2 37,332,523",
        "12 37,332,523",
        "1 37,332,52",
        "1 2,345%",
        "1,234.5 67",
        "1,234.5 6 7",
        "12.3 4%",
        "0 37,332,523",
        "(-67,215,504.0 0)",
        "1 $ 37,332,523",
        "- 5",
        "5 %",
        "12.3 %",
    ):
        assert reason(text) == "two_tokens", text
    assert reason("67,215,504.0 0", CASH) == "decimals"


@given(st.integers(-(10**12), 10**12), st.lists(st.integers(1, 19), min_size=1, max_size=5))
@example(-1130698, [1, 3, 7])
@example(12345, [3])
def test_a_number_in_pieces_reads_as_it_prints_where_its_column_declares_them(
    number: int, places: list[int]
) -> None:
    # MSCH-Q49
    text = f"({-number:,})" if number < 0 else f"{number:,}"
    cuts = sorted({0, len(text), *(place for place in places if place < len(text))})
    pieces = [text[start:end] for start, end in pairwise(cuts)]
    whole = compile(r"0|[1-9][0-9]{0,2}(,[0-9]{3})*|\([1-9][0-9]{0,2}(,[0-9]{3})*\)")
    assume(not all(whole.fullmatch(piece) for piece in pieces))
    cell = amount(" ".join(pieces), PIECED_MONEY)
    assert (cell.printed, cell.text) == (Decimal(number), " ".join(pieces))


def test_a_percent_in_pieces_is_read_only_where_its_column_declares_them() -> None:
    # MSCH-Q49
    assert amount("64. 63%", PIECED_PERCENT).printed == Decimal("64.63")
    assert amount("1 00.86%", PIECED_PERCENT).printed == Decimal("100.86")
    assert reason("64. 63%", PERCENT) == "two_tokens"


def test_each_split_number_of_the_summaries_reads_whole() -> None:
    # SUPOP-Q80: six of FY2025 page 11, and one of FY2020 page 12.
    for text, printed in (
        ("6,5 17 ,4 8 7,2 77 . 7 7", "6517487277.77"),
        ("4 53 , 91 3,2 66 . 8 6", "453913266.86"),
        ("11,7 11 , 56 3,92 8 . 9 1", "11711563928.91"),
        ("1,1 17 , 20 8,7 46 . 9 2", "1117208746.92"),
        ("1 ,737,957,000.00", "1737957000.00"),
    ):
        assert amount(text, PIECED_MONEY).printed == Decimal(printed)
        assert reason(text, MONEY) == "two_tokens", text
    for text, printed in (("101. 09 %", "101.09"), ("92. 25 %", "92.25")):
        assert amount(text, PIECED_PERCENT).printed == Decimal(printed)
        assert reason(text, PERCENT) == "two_tokens", text


def test_parentheses_after_a_dollar_word_wrap_no_number_in_pieces() -> None:
    for text in ("$ (1 23,456)", "$ (1.2 3)", "$ ( 1, 130, 698)"):
        for col in (PIECED_MONEY, PIECED_PERCENT):
            assert reason(text, col) == "two_tokens", text
    # MSCH-Q49
    assert amount("(202 , 220)", PIECED_MONEY).printed == Decimal("-202220")


def test_whole_numbers_a_minus_and_ocr_words_are_no_pieces() -> None:
    texts = ("12 345", "12 3,456", "204,935 3,344", "1 2 37,332,523", "1 2,345%", "- 5,000")
    for text in (*texts, "1,23 4,56", "#ocr\n10, 936, 234"):
        assert reason(text, PIECED_MONEY) == "two_tokens", text
    count = ColumnSpec("count", "Count", ValueKind.COUNT, PIECES)
    assert reason("10, 936, 234", count) == "two_tokens"


def test_a_raised_digit_after_a_small_dollar_sign_is_a_mark() -> None:
    # VAL-Q28
    cell_words = (placed(0, "$", 6.0, 12.0), placed(1, "2.8", 12.0, 12.0), placed(2, "1", 6.0, 6.0))
    cell = lex_cell(cell_words, CASH, SourceKind.TEXT_LAYER)
    assert isinstance(cell, Amount)
    assert (cell.printed, cell.marks, cell.text) == (Decimal("2.8"), ("1",), "$ 2.8 1")
    assert cell.words == tuple(word.ref for word in cell_words)


def test_a_digit_that_is_not_small_and_raised_is_no_mark() -> None:
    # VAL-Q28
    for size, bottom in ((12.0, 12.0), (6.0, 12.0), (12.0, 6.0), (9.0, 6.0)):
        cell_words = (placed(0, "2.8", 12.0, 12.0), placed(1, "1", size, bottom))
        cell = lex_cell(cell_words, MONEY, SourceKind.TEXT_LAYER)
        assert isinstance(cell, Amount)
        assert (cell.printed, cell.marks) == (Decimal("2.81"), ()), (size, bottom)
    ocr = tuple(replace(word, size=None) for word in cell_words)
    assert isinstance(lex_cell(ocr, MONEY, SourceKind.OCR), Unreadable)


def test_a_raised_footnote_reads_the_same_as_one_word_or_two() -> None:
    # VAL-Q28
    number = Word(WordRef(SHA, 1, 0), "2.8", Box(0.0, 0.0, 18.0, 12.0), False, 12.0, None)
    digit = Word(WordRef(SHA, 1, 1), "1", Box(18.0, 1.0, 21.0, 7.0), False, 6.0, None)
    star = Word(WordRef(SHA, 1, 2), "*", Box(21.0, 1.0, 24.0, 7.0), False, 6.0, None)
    fused = replace(digit, text="1*", box=Box(18.0, 1.0, 24.0, 7.0))
    for cell_words, marks in (((number, digit, star), ("1", "*")), ((number, fused), ("1*",))):
        cell = lex_cell(cell_words, MONEY, SourceKind.TEXT_LAYER)
        assert isinstance(cell, Amount), cell_words
        assert (cell.printed, cell.marks) == (Decimal("2.8"), marks)
        assert decimal_digits(format(cell.printed, "f")) == decimal_digits(number.text)
        assert cell.words == tuple(word.ref for word in cell_words)


def test_a_raised_footnote_of_any_digit_and_mark_is_one_mark() -> None:
    # VAL-Q28
    number = placed(0, "2.8", 12.0, 12.0)
    for digit, mark in product(digits, RAISED_MARKS):
        footnote = placed(1, f"{digit}{mark}", 6.0, 6.0)
        cell = lex_cell((number, footnote), MONEY, SourceKind.TEXT_LAYER)
        assert isinstance(cell, Amount), footnote.text
        assert (cell.printed, cell.marks) == (Decimal("2.8"), (footnote.text,)), footnote.text
    for text in ("12*", "12", "*1"):
        footnote = placed(1, text, 6.0, 6.0)
        assert isinstance(lex_cell((number, footnote), MONEY, SourceKind.TEXT_LAYER), Unreadable)


def test_a_full_size_digit_with_a_mark_joins_no_number() -> None:
    # VAL-Q28
    number = placed(0, "2.8", 12.0, 12.0)
    for size, bottom in ((12.0, 12.0), (6.0, 12.0), (12.0, 6.0), (9.0, 6.0)):
        footnote = Word(
            WordRef(SHA, 1, 1), "1*", Box(18.0, bottom - size, 30.0, bottom), False, size, None
        )
        cell = lex_cell((number, footnote), MONEY, SourceKind.TEXT_LAYER)
        assert cell == Unreadable(
            "2.8 1*", (number.ref, footnote.ref), UnreadableReason.TWO_TOKENS
        ), (
            size,
            bottom,
        )
    assert (amount("1*").printed, amount("1*").marks) == (Decimal("1"), ("*",))
    assert (amount("$ 1*").printed, amount("$ 1*").marks) == (Decimal("1"), ("*",))


def test_footnote_marks_leave_the_amount() -> None:
    # VAL-Q28
    assert amount("242,096*").marks == ("*",)
    assert amount("2.8 `", CASH).marks == ("`",)
    assert amount("1,234\xb9").marks == ("\xb9",)
    assert amount("1,234\xb9\xb2 \u2020").marks == ("\xb9\xb2", "\u2020")
    assert amount("(5,678)\u2021").printed == Decimal("-5678")
    assert amount("12.3%\xa7", PERCENT).marks == ("\xa7",)
    assert amount("1,234 # **").marks == ("#", "**")
    # SUPOP-Q101: FY2004 page 29.
    assert amount("86,569.00***").marks == ("***",)
    assert amount("86,569.00***").printed == Decimal("86569.00")
    cell = amount("242,096*")
    assert (cell.text, cell.words) == ("242,096*", (WordRef(SHA, 1, 0),))
    assert reason("2*42,096") == "grouping"
    assert reason("*") == "not_a_number"


def test_a_double_dash_is_a_dash_with_no_value() -> None:
    # BIB-Q50
    page = page_from_text("--", SHA, 1)
    assert lex_cell(page.words, MONEY, SourceKind.TEXT_LAYER) == Dash(
        "--", (WordRef(SHA, 1, 0),), DashMeaning.NO_VALUE
    )


def test_a_dash_in_a_count_column_means_no_count() -> None:
    # BSALES-Q38
    cell = lexed("-", COUNT_COLUMN)
    assert isinstance(cell, Dash)
    assert cell.meaning is DashMeaning.NO_VALUE


def test_a_dash_for_a_missing_count_is_a_dash() -> None:
    # RTT-Q39
    for dash in DASHES:
        assert lexed(dash, COUNT_COLUMN) == Dash(dash, (WordRef(SHA, 1, 0),), DashMeaning.NO_VALUE)


def test_a_dash_means_no_value_unless_the_column_declares_zero() -> None:
    # SUPCAP-Q28
    zero = ColumnSpec("enc", "Encumbrances", ValueKind.MONEY, dash=DashMeaning.ZERO)
    assert lexed("-") == Dash("-", (WordRef(SHA, 1, 0),), DashMeaning.NO_VALUE)
    assert lexed("-", zero) == Dash("-", (WordRef(SHA, 1, 0),), DashMeaning.ZERO)


def test_dashes_and_marks_are_never_zero() -> None:
    # QCASH-Q52
    for dash in DASHES:
        assert lexed(dash, CASH) == Dash(dash, (WordRef(SHA, 1, 0),), DashMeaning.NO_VALUE), dash
    for text in ("*", "---", "\u2212", "- -"):
        assert isinstance(lexed(text, CASH), Unreadable), text


def test_a_word_that_its_column_lists_is_a_dash_alone_on_an_ocr_page() -> None:
    ref = (WordRef(SHA, 1, 0),)
    listing = replace(CASH, dash=DashMeaning.ZERO, ocr_dashes=OCR_DASHES)
    for seen in OCR_DASHES:
        assert lexed(f"#ocr\n{seen}", listing) == Dash(seen, ref, DashMeaning.ZERO), seen
    for seen in OCR_DASHES[1:]:
        unread = Unreadable(seen, ref, UnreadableReason.NOT_A_NUMBER)
        assert lexed(seen, listing) == unread, seen
        assert lexed(f"#ocr\n{seen}", CASH) == unread, seen
        for text in (f"{seen} 5.0", f"5.0 {seen}", f"{seen} *", f"$ {seen}", f"{seen} {seen}"):
            assert isinstance(lexed(f"#ocr\n{text}", listing), Unreadable), text


def test_not_applicable_cells_are_never_numbers() -> None:
    # MCITY-Q34
    row = page_from_text("N/A N/A NA", SHA, 1).words
    for word in row:
        cell = lex_cell((word,), MONEY, SourceKind.TEXT_LAYER)
        assert cell == NotApplicable(word.text, (word.ref,))


def test_a_lower_case_n_a_is_not_applicable() -> None:
    # Fact 13 of docs/plans/step-10.md: 271 percent cells of the realty transfer reports.
    assert lexed("n/a", PERCENT) == NotApplicable("n/a", (WordRef(SHA, 1, 0),))
    (line,) = group_lines(page_from_text("Unclassified 184 $ 5,205 n/a n/a", SHA, 1))
    assert has_values(line)


def test_a_fund_that_prints_n_a_is_not_applicable() -> None:
    # SUPCAP-Q34
    assert lexed("N/A", CASH) == NotApplicable("N/A", (WordRef(SHA, 1, 0),))


def test_a_spreadsheet_error_is_not_applicable_and_keeps_its_text() -> None:
    # MCITY-Q59, MSCH-Q39
    for error in ("#DIV/0!", "#VALUE!", "#REF!"):
        assert lexed(error, CASH) == NotApplicable(error, (WordRef(SHA, 1, 0),)), error


def test_err_is_not_applicable_and_keeps_its_text() -> None:
    # SUPOP-Q106
    assert lexed("ERR", CASH) == NotApplicable("ERR", (WordRef(SHA, 1, 0),))


def test_a_fused_money_lane_is_unreadable() -> None:
    # MSCH-Q29
    assert reason("1,234 5") == "two_tokens"
    assert reason("5,678,901 (12,345)") == "two_tokens"


def test_parentheses_and_a_leading_minus_are_negative() -> None:
    # MSCH-Q34
    assert amount("(5,678)").printed == Decimal("-5678")
    for minus in MINUS_GLYPHS:
        assert amount(f"{minus}5,678").printed == Decimal("-5678"), minus


def test_cash_negatives_keep_their_decimal() -> None:
    # QCASH-Q53
    assert amount("(3.0)", CASH).printed.as_tuple() == Decimal("-3.0").as_tuple()
    assert amount("-4.5", CASH).printed == Decimal("-4.5")
    assert amount("\u221211.0", CASH).printed.as_tuple() == Decimal("-11.0").as_tuple()
    assert reason("(3)", CASH) == "decimals"


def test_an_ocr_amount_keeps_the_decimals_it_prints() -> None:
    # QCASH-Q22
    cell = amount("#ocr\n65.8", CASH)
    assert (cell.printed.as_tuple(), cell.source) == (Decimal("65.8").as_tuple(), SourceKind.OCR)
    cell = amount("#ocr\n828,904.89", CENTS)
    assert (cell.printed.as_tuple(), cell.source) == (
        Decimal("828904.89").as_tuple(),
        SourceKind.OCR,
    )


def test_a_style_free_ocr_word_below_full_confidence_keeps_its_decimals() -> None:
    # QCASH-Q22
    box = Box(0.0, 0.0, 18.0, 12.0)
    word = Word(WordRef(SHA, 1, 0), "5.6", box, None, None, 99.21337127685547)
    cell = lex_cell((word,), CASH, SourceKind.OCR)
    assert isinstance(cell, Amount), cell
    assert (cell.printed.as_tuple(), cell.source) == (Decimal("5.6").as_tuple(), SourceKind.OCR)


def test_an_ocr_word_under_the_confidence_floor_keeps_its_decimals() -> None:
    # QCASH-Q22
    box = Box(0.0, 0.0, 24.0, 12.0)
    word = Word(WordRef(SHA, 1, 0), "65.8", box, None, None, 60.890262603759766)
    cell = lex_cell((word,), CASH, SourceKind.OCR)
    assert isinstance(cell, Amount), cell
    assert (cell.printed.as_tuple(), cell.source) == (Decimal("65.8").as_tuple(), SourceKind.OCR)


def test_a_blank_lane_cell_is_blank() -> None:
    # QPOS-Q21
    assert lex_cell((), COUNT_COLUMN, SourceKind.TEXT_LAYER) == Blank()
    assert lex_cell((), MONEY, SourceKind.OCR) == Blank()


def test_a_percent_sign_follows_the_column_format() -> None:
    # SUPOP-Q12
    absent = ColumnSpec("rate", "Rate", ValueKind.PERCENT, NumberFormat(None, PercentSign.ABSENT))
    required = ColumnSpec("rate", "Rate", ValueKind.PERCENT, NumberFormat(2, PercentSign.REQUIRED))
    assert amount("74.98", PERCENT).printed == Decimal("74.98")
    assert amount("74.98%", PERCENT).printed == Decimal("74.98")
    assert amount("74.98", absent).printed == Decimal("74.98")
    assert reason("74.98%", absent) == "percent_sign"
    assert amount("74.98%", required).printed == Decimal("74.98")
    assert reason("74.98", required) == "percent_sign"
    assert reason("74.9%", required) == "decimals"
    assert reason("1,234%") == "percent_sign"


def test_a_bare_percent_keeps_the_decimals_its_column_declares() -> None:
    # SUPOP-Q12
    for sign in (PercentSign.OPTIONAL, PercentSign.ABSENT):
        rate = ColumnSpec("rate", "Rate", ValueKind.PERCENT, NumberFormat(2, sign))
        assert amount("74.98", rate).printed.as_tuple() == Decimal("74.98").as_tuple(), sign


def test_a_bare_percent_above_one_hundred_is_read() -> None:
    # SUPOP-Q12
    for sign in (PercentSign.OPTIONAL, PercentSign.ABSENT):
        rate = ColumnSpec("rate", "Rate", ValueKind.PERCENT, NumberFormat(2, sign))
        assert amount("116.17", rate).printed.as_tuple() == Decimal("116.17").as_tuple(), sign


def test_a_dollar_sign_leaves_the_number() -> None:
    # VAL-Q09
    for text in ("$1,234", "$ 1,234"):
        cell = amount(text)
        assert (cell.printed, cell.text) == (Decimal("1234"), text)
        assert cell.words == tuple(WordRef(SHA, 1, index) for index in range(len(text.split())))
    for text in ("-$61,397,587", "$-61,397,587", "$(61,397,587)", "($61,397,587)"):
        assert amount(text).printed == Decimal("-61397587"), text
    for text in ("$$1,234", "1,234$", "$-$1,234", "1,234 $"):
        assert isinstance(lexed(text), Unreadable), text


def test_a_dollar_word_and_a_second_dollar_sign_are_unreadable() -> None:
    # VAL-Q09
    for text in ("$ $5", "$ -$5", "$ $(5)", "$ ($5)", "$ $1,234", "$ $67,215,504.0 0"):
        assert reason(text) == "grouping", text
    for text, value in (("$ 5", "5"), ("$ (1,234)", "-1234"), ("$ 1 37,332,523", "137332523")):
        cell = amount(text)
        assert (cell.printed, cell.text) == (Decimal(value), text)
        assert cell.words == tuple(WordRef(SHA, 1, index) for index in range(len(text.split())))


def test_a_dollar_word_before_a_dash_is_a_dash() -> None:
    # VAL-Q09, RTT-Q39
    zero = ColumnSpec("tax", "Local tax", ValueKind.MONEY, dash=DashMeaning.ZERO)
    refs = (WordRef(SHA, 1, 0), WordRef(SHA, 1, 1))
    for dash in DASHES:
        text = f"$ {dash}"
        assert lexed(text) == Dash(text, refs, DashMeaning.NO_VALUE), text
        assert lexed(text, zero) == Dash(text, refs, DashMeaning.ZERO), text
        assert lexed(text, COUNT_COLUMN) == Dash(text, refs, DashMeaning.NO_VALUE), text
    for text in ("$ - *", "- *", "$ N/A", "$ - -", "$ $ -", "- $"):
        assert reason(text) == "not_a_number", text
    assert reason("- 0") == "two_tokens"


def test_a_dash_and_n_a_are_read_from_whole_words() -> None:
    # VAL-Q09, RTT-Q39, MCITY-Q34
    (word,) = words("x")
    for text in (*(f"$ {dash}" for dash in DASHES), "N/A N/A", "NA NA", "$ N/A"):
        cell = lex_cell((replace(word, text=text),), MONEY, SourceKind.TEXT_LAYER)
        assert cell == Unreadable(text, (word.ref,), UnreadableReason.NOT_A_NUMBER), text
    for text in ("N/A", "NA", *DASHES):
        cell = lex_cell((replace(word, text=text),), MONEY, SourceKind.TEXT_LAYER)
        assert isinstance(cell, NotApplicable | Dash), text
    for text in ("N/A NA", "NA N/A", "N/A *"):
        assert reason(text) == "not_a_number", text


def test_a_trailing_minus_or_a_plus_sign_is_unreadable() -> None:
    # VAL-Q26
    for text in (
        "123-",
        "+12.3%",
        "+5",
        "1,234\u2212",
        "(5,678",
        "5,678)",
        "-(5,678)",
        "--5",
        "(1).23",
        "(1)2",
        "1)",
    ):
        assert reason(text, PERCENT) == "sign", text


def test_a_percent_reads_as_printed() -> None:
    # VAL-Q27
    assert amount("12.3%", PERCENT).printed.as_tuple() == Decimal("12.3").as_tuple()
    assert amount("12.30%", PERCENT).printed.as_tuple() == Decimal("12.30").as_tuple()
    assert amount("(12.3%)", PERCENT).printed == Decimal("-12.3")
    assert reason("(12.3)%", PERCENT) == "grouping"


def test_strict_grouping() -> None:
    for text in ("007", "0,123", "1,23", "1234,567", "12,3456", ".5", "5.", "1..2", "1.2.3"):
        assert reason(text) == "grouping", text
    for text in ("0", "0.5", "1234567", "1,234,567", "999"):
        assert amount(text).printed == Decimal(text.replace(",", "")), text


def test_digits_that_are_not_ascii_never_read() -> None:
    for text in ("\uff11,234", "\u0661\u0662", "1\xa0234", "1o4.o"):
        assert reason(text) == "not_a_number", text


def test_text_columns_give_text() -> None:
    for kind in (ValueKind.YEAR, ValueKind.CODE, ValueKind.TEXT):
        column = ColumnSpec("code", "Code", kind)
        assert lexed("FY2016 1,234", column) == Text(
            "FY2016 1,234", (WordRef(SHA, 1, 0), WordRef(SHA, 1, 1))
        )


def test_a_percent_and_a_tax_cell_fused_split_apart() -> None:
    # BSALES-Q36
    (word,) = words("12.3%45,678")
    assert [child.text for child in split_numeric_runs(word)] == ["12.3%", "45,678"]


def test_two_percents_in_one_cell_split_apart() -> None:
    # RTT-Q22
    (word,) = words("12.3%4.5%")
    assert [child.text for child in split_numeric_runs(word)] == ["12.3%", "4.5%"]


def test_a_percent_fused_to_the_amount_before_it_splits_off() -> None:
    # MSCH-Q49
    cases = {
        "6,962,27288.46%": ["6,962,272", "88.46%"],
        "1,234100%": ["1,234", "100%"],
        "(302,132)106.96%": ["(302,132)", "106.96%"],
    }
    for text, children in cases.items():
        (word,) = words(text)
        assert [child.text for child in split_numeric_runs(word)] == children, text
    for text in ("6,962,27288", "6,962,272%", "12,34588.46", "1234,56788.46%"):
        (word,) = words(text)
        assert split_numeric_runs(word) == (word,), text


def test_split_children_carry_their_parent_and_a_cut_box() -> None:
    # VAL-Q08
    (word,) = page_from_text("    TAX434,605,553", SHA, 2).words
    first, second = split_numeric_runs(word)
    assert (first.ref, second.ref) == (WordRef(SHA, 2, 0, 0), WordRef(SHA, 2, 0, 1))
    assert (first.box, second.box) == (Box(24.0, 0.0, 42.0, 12.0), Box(42.0, 0.0, 108.0, 12.0))
    assert (first.bold, first.size, first.confidence) == (word.bold, word.size, word.confidence)


def test_two_amounts_in_one_word_split_apart() -> None:
    # VAL-Q33
    (word,) = words("(1,234)(5,678)")
    assert [child.text for child in split_numeric_runs(word)] == ["(1,234)", "(5,678)"]
    (word,) = words("1,234)$5")
    assert [child.text for child in split_numeric_runs(word)] == ["1,234)", "$5"]


def test_an_amount_fused_to_a_label_splits_on_either_side() -> None:
    # VAL-Q34
    cases = {
        "TAX434,605,553": ["TAX", "434,605,553"],
        "TAX(434,605.5)": ["TAX", "(434,605.5)"],
        "TAX$434,605": ["TAX", "$434,605"],
        "408,491,218NET": ["408,491,218", "NET"],
        "(408,491.2)NET": ["(408,491.2)", "NET"],
        "A1,234B": ["A", "1,234", "B"],
    }
    for text, children in cases.items():
        (word,) = words(text)
        assert [child.text for child in split_numeric_runs(word)] == children, text


def test_a_cell_with_a_font_code_is_unreadable_in_every_column() -> None:
    # VAL-Q05
    columns = (MONEY, COUNT_COLUMN, PERCENT, YEAR, CODE, LABEL)
    assert {column.kind for column in columns} == set(ValueKind)
    for texts, column, source in product(FONT_CODE_CELLS, columns, SourceKind):
        page = page_from_text(f"{FIRST_LINE[source]}{' '.join(texts)}", SHA, 1)
        expected = Unreadable(
            " ".join(texts),
            tuple(word.ref for word in page.words),
            UnreadableReason.FONT_CODE,
        )
        cell = lex_cell(page.words, column, page.source.kind)
        assert cell == expected, (texts, column.kind, source)


def test_cid_in_upper_case_is_no_font_code_and_lexes_as_text() -> None:
    page = page_from_text("(CID:21)", SHA, 1)
    cell = lex_cell(page.words, LABEL, page.source.kind)
    assert cell == Text("(CID:21)", (page.words[0].ref,))


def test_a_word_with_a_font_code_never_splits() -> None:
    # VAL-Q05
    for text in ("(cid:21)5", "12(cid:3)45,678", "TAX(cid:7)434,605"):
        (word,) = words(text)
        children = split_numeric_runs(word)
        assert children == (word,), text
        for child in children:
            for column in (MONEY, COUNT_COLUMN, PERCENT):
                cell = lex_cell((child,), column, SourceKind.TEXT_LAYER)
                assert cell == Unreadable(text, (word.ref,), UnreadableReason.FONT_CODE), (
                    text,
                    column,
                )


def test_a_word_with_one_run_comes_back_unchanged() -> None:
    for text in (
        "FY2016",
        "1,234",
        "TAX",
        "12.3%",
        "TAX1234,567",
        "TAX12,34",
        "(1,234)",
        "12.3%TAX",
    ):
        (word,) = words(text)
        assert split_numeric_runs(word) == (word,), text
