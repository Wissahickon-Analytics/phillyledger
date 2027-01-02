"""Read the words of one cell as a typed cell, and check a person's reading of a cell."""

from collections.abc import Sequence
from dataclasses import replace
from decimal import Decimal
from re import Match, compile
from typing import assert_never

from checkedtables.cells import Amount, Blank, Cell, Dash, NotApplicable, Text, Unreadable
from checkedtables.columns import ColumnSpec
from checkedtables.kinds import PercentSign, Pieces, SourceKind, UnreadableReason, ValueKind
from checkedtables.lines import (
    _FOOTNOTE,
    _HYPHEN,
    _NOT_APPLICABLE,
    _are_pieces,
    _is_minus_of,
    _is_raised_digit,
)
from checkedtables.words import Word

_DIGITS = "0123456789"
_MINUS = "-\u2212\u2013\u2014"
_MARKS = "*\u2020\u2021\xa7#`\u2070\xb9\xb2\xb3\u2074\u2075\u2076\u2077\u2078\u2079"
_GLYPHS = f"{_DIGITS},.$%()+{_MINUS}{_MARKS}"
_DASHES = ("-", "--", _HYPHEN, "\u2013", "\u2014")
_TEXT_KINDS = (ValueKind.YEAR, ValueKind.CODE, ValueKind.TEXT)
_JOIN_KINDS = (ValueKind.MONEY, ValueKind.PERCENT)
_PERCENT_ALLOWED = (
    (PercentSign.ABSENT, False),
    (PercentSign.OPTIONAL, False),
    (PercentSign.OPTIONAL, True),
    (PercentSign.REQUIRED, True),
)
_CONFUSABLES = (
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
_NUMBER = compile(
    r"(?!.*\$.*\$)\$?(?:(?P<open>\()|(?P<minus>[" + _MINUS + r"]))?\$?"
    r"(?P<digits>(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*|[1-9][0-9]*)(?:\.[0-9]+)?)%?(?(open)\))"
)
_MARK_WORD = compile(f"[{_MARKS}]+")
_MINUS_GLYPHS = f"{_MINUS}{_HYPHEN}"
_CONFUSABLE_GLYPHS = "".join(glyph for glyph, _ in _CONFUSABLES)
_DIGIT_GLYPHS = compile(f"[0-9{_CONFUSABLE_GLYPHS}]+")
_NUMBER_WORD = compile(
    f"(?P<lead>[($\\{_MINUS_GLYPHS}]{{0,3}})"
    f"(?P<body>[.,:]*[0-9][0-9{_CONFUSABLE_GLYPHS}.,:]*)"
    f"(?P<percent>%?)(?P<close>[)j]?)(?P<marks>[{_MARKS}]*)"
)
_LONE_ZEROS = ("O", "o")
_ONE_DIGIT = compile("[0-9]")
_JOINS = (
    (_ONE_DIGIT, compile("[0-9]{1,2}(?:,[0-9]{3})+")),
    (compile("[" + _MINUS + r"$]{0,2}[0-9]{1,3}(?:,[0-9]{3})*\.[0-9]+"), _ONE_DIGIT),
)
_LABEL_THEN_NUMBER = compile(r"(?<=[A-Za-z])(?=\(?\$?[0-9]{1,3}(?:,[0-9]{3})+(?![0-9]))")
_NUMBER_THEN_LABEL = compile(r"(?<![0-9,.])[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?\)?(?=[A-Za-z])")
_NUMBER_THEN_PERCENT = compile(r"(?<![0-9,.])[0-9]{1,3}(?:,[0-9]{3})+(?=[0-9]+(?:\.[0-9]+)?%)")
_AFTER_CLOSE = compile(r"(?<=[%)])(?=[0-9($])")


def _read_number(token: str) -> Decimal | None:
    found = _NUMBER.fullmatch(token)
    if found is None:
        return None
    sign = "-" if found["open"] or found["minus"] else ""
    return Decimal(sign + found["digits"].replace(",", ""))


def _tokens_and_marks(words: Sequence[Word]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    kept = list(words)
    marks: list[str] = []
    # VAL-Q28: footnote marks, superscript digits and a small raised digit, alone or with marks
    # after it, end the cell.
    while kept and (_MARK_WORD.fullmatch(kept[-1].text) or _is_raised_digit(kept)):
        marks.insert(0, kept.pop().text)
    tokens = [word.text for word in kept]
    if len(kept) > 1 and _is_minus_of(kept[-2], kept[-1]):
        tokens[-2:] = [f"-{tokens[-1]}"]
    footnote_after_a_number = (
        tokens[:-1] not in ([], ["$"]) and _FOOTNOTE.fullmatch(tokens[-1]) is not None
    )
    if (
        tokens
        and not footnote_after_a_number
        and (number := tokens[-1].rstrip(_MARKS)) != tokens[-1]
    ):
        marks.insert(0, tokens[-1][len(number) :])
        tokens[-1] = number
    return tuple(tokens), tuple(marks)


def _joined(dollar: str, tokens: Sequence[str], col: ColumnSpec, source: SourceKind) -> str | None:
    """Join words into the one number they print, in a form `lex_cell` lists, or None."""
    if col.kind not in _JOIN_KINDS or source is not SourceKind.TEXT_LAYER:
        return None
    if dollar and tokens[0].startswith("("):
        return None
    if col.fmt.pieces is Pieces.JOIN and _are_pieces(tokens):
        return "".join(tokens)
    if len(tokens) != 2:
        return None
    wrapped = tokens[0].startswith("(") and tokens[1].endswith(")")
    opening, closing = ("(", ")") if wrapped else ("", "")
    head, tail = tokens[0].removeprefix(opening), tokens[1].removesuffix(closing)
    for head_shape, tail_shape in _JOINS:
        if head_shape.fullmatch(head) and tail_shape.fullmatch(tail):
            joined = f"{opening}{head}{tail}{closing}"
            return joined if _read_number(joined) is not None else None
    return None


def _sign_trouble(token: str) -> bool:
    """Whether a token's signs break a rule that `lex_cell` lists under "sign"."""
    start = next((index for index, glyph in enumerate(token) if glyph in _DIGITS), len(token))
    lead, rest = token[:start], token[start:]
    opens = token.count("(")
    return (
        "+" in token
        or any(glyph in rest for glyph in _MINUS)
        or opens != token.count(")")
        or "(" in rest
        or ")" in lead
        or any(glyph in _DIGITS for glyph in rest.partition(")")[2])
        or opens + sum(lead.count(glyph) for glyph in _MINUS) > 1
    )


def _read_cell(
    tokens: Sequence[str], col: ColumnSpec, source: SourceKind
) -> Decimal | UnreadableReason:
    """Read a cell's tokens as a number, or return the reason the cell is `Unreadable`."""
    glyphs = "".join(tokens)
    if not any(glyph in _DIGITS for glyph in glyphs) or any(g not in _GLYPHS for g in glyphs):
        return UnreadableReason.NOT_A_NUMBER
    # VAL-Q09: a "$" set as its own word before the number.
    dollar = "$" if tokens[0] == "$" else ""
    number_tokens = tokens[len(dollar) :]
    joined = (
        number_tokens[0] if len(number_tokens) == 1 else _joined(dollar, number_tokens, col, source)
    )
    if joined is None:
        return UnreadableReason.TWO_TOKENS
    token = dollar + joined
    if _sign_trouble(token):
        return UnreadableReason.SIGN
    if (col.fmt.percent, "%" in token) not in _PERCENT_ALLOWED:
        return UnreadableReason.PERCENT_SIGN
    number = _read_number(token)
    if number is None:
        return UnreadableReason.GROUPING
    if col.fmt.decimals is not None and len(f"{number:f}".partition(".")[2]) != col.fmt.decimals:
        return UnreadableReason.DECIMALS
    return number


def split_numeric_runs(word: Word) -> tuple[Word, ...]:
    """Cut a word where a label and a number, or two numbers, were printed with no space.

    A cut falls between an ASCII letter and a comma-grouped number on either side, so ``FY2016``
    stays one word. Before the number a ``(`` or ``$`` may follow the letter, as in
    "TAX$434,605", and after it a decimal part and a ``)`` may come before the letter, as in
    "(408,491.2)NET". A cut also falls after a ``%`` or a ``)`` that a digit, a ``(`` or a
    ``$`` follows, and after the last whole group of three digits of a number that a percent
    follows, as in "6,962,27288.46%" (MSCH-Q49). A word that holds ``(cid:``, the start of a font
    code, is never cut.

    Parameters
    ----------
    word : Word
        The word as the source read it.

    Returns
    -------
    tuple[Word, ...]
        The word itself when it holds one run. Otherwise one child per run, left to right, such
        as "TAX" and "434,605,553" for "TAX434,605,553" or "12.3%" and "45,678" for
        "12.3%45,678". Child ``k`` has ``ref.child == k`` and the part of the word's box that its
        characters take, in proportion to the character count, so its box is approximate.
    """
    text = word.text
    # VAL-Q05: a font code in the word holds a ")" that no number printed.
    if "(cid:" in text:
        return (word,)
    cuts = sorted(
        {found.start() for found in _LABEL_THEN_NUMBER.finditer(text)}
        | {found.end() for found in _NUMBER_THEN_LABEL.finditer(text)}
        | {found.end() for found in _NUMBER_THEN_PERCENT.finditer(text)}
        | {found.start() for found in _AFTER_CLOSE.finditer(text)}
    )
    if not cuts:
        return (word,)
    width = word.box.x1 - word.box.x0
    return tuple(
        replace(
            word,
            ref=replace(word.ref, child=child),
            text=text[start:end],
            box=replace(
                word.box,
                x0=word.box.x0 + width * start / len(text),
                x1=word.box.x0 + width * end / len(text),
            ),
        )
        for child, (start, end) in enumerate(zip((0, *cuts), (*cuts, len(text)), strict=True))
    )


def lex_cell(words: Sequence[Word], col: ColumnSpec, source: SourceKind) -> Cell:
    """Read the words of one cell as a typed cell, only from what the words print.

    The rules apply in order. No words give `Blank`. A word that holds ``(cid:``, a font code
    that extraction could not decode, makes the cell `Unreadable` with "font_code" in every
    column (VAL-Q05). A year, code or text column gives `Text`. One word "N/A", "NA", "n/a",
    "#DIV/0!", "#VALUE!", "#REF!" or "ERR" gives `NotApplicable` with its text kept (decision 15).
    One word "-", "--", U+2010, an en dash or an em dash, alone or after one ``$`` word, gives a
    `Dash` with the column's meaning, so one word that holds a space, such as "$ -", is neither. On
    an OCR page a word that ``col.ocr_dashes`` lists, alone in the cell, gives a `Dash` too, with
    the text OCR read (decision 71). A number may end in marks, which the `Amount` keeps apart from
    its value: the glyphs ``*``, ``†``, ``‡``, ``§``, ``#``, a backtick and superscript digits, and
    a last word of one digit, alone or with those glyphs after it as in "1*", under 0.7 of the size
    of the number word just before it whose bottom is above that word's bottom. That word is one
    mark as it prints. Such a word that is not small and raised reads only alone or after one ``$``
    word, so "1*" is 1 with the mark ``*`` and "2.8 1*" is `Unreadable` with "two_tokens". A ``$``
    word may stand first in the cell. It is the one ``$`` that the number may print, so "$ $1,234"
    prints two.

    A word reads as a number when paired parentheses around it or one leading minus glyph
    (``-``, U+2212, an en dash or an em dash, or a word U+2010 that touches the digits of the next
    word, SUPOP-Q77) give its sign, a ``$`` stands at most once before the digits on either side of
    that sign, the digits are ASCII, 1 to 3 then comma groups of 3, or plain, then an optional point
    and digits, with a leading zero only as the whole integer part, and a ``%``, if any, follows the
    digits inside the parentheses. Several
    words read as one number only in a money or percent column on a text layer. Two words do in
    two printed forms, each of which may sit inside one pair of parentheses around the whole
    cell: one bare digit, then 1 or 2 digits and comma groups ("1 37,332,523"), or a number with
    a point whose integer part is 1 to 3 digits or comma-grouped, with an optional ``$`` and
    minus glyph, then one digit ("67,215,504.0 0"). Parentheses after a ``$`` word do not wrap
    the whole cell, so "$ (1 23,456)" joins in no column. Where ``col.fmt.pieces`` is
    `Pieces.JOIN`, any count of words do when together they are one comma-grouped number and one
    of them alone is not, as "10, 708, 259" (MSCH-Q49). Two whole numbers, as "12 345", never do.
    Whether a ``%`` may or must be printed follows ``col.fmt.percent``, and the printed decimals
    must equal ``col.fmt.decimals`` unless it is None.

    Parameters
    ----------
    words : Sequence[Word]
        The words of the cell, left to right.
    col : ColumnSpec
        The column the cell sits in.
    source : SourceKind
        The source of the page's words.

    Returns
    -------
    Cell
        An `Amount` whose `printed` is a Decimal built from the printed digits, sign and point,
        with its marks. A cell with a font code is `Unreadable` with "font_code". A cell of a
        number column that is not blank, N/A or a dash and does not read as a number is
        `Unreadable`, with the first reason that applies of "not_a_number" (a character that no
        number, sign, mark or separator uses, or no digit), "two_tokens" (two or more words in
        no form that reads as one number), "sign" (a plus sign, a minus after a digit, an
        unpaired or misplaced parenthesis, or two signs), "percent_sign", "grouping" (what is
        left is not one strictly grouped number, a misplaced ``$``, ``%`` or mark included) and
        "decimals". An `Amount` and an `Unreadable` keep the word texts joined by one space and
        the ref of every word, the ``$`` and mark words included.
    """
    if not words:
        return Blank()
    texts = tuple(word.text for word in words)
    text = " ".join(texts)
    refs = tuple(word.ref for word in words)
    if any("(cid:" in word_text for word_text in texts):
        return Unreadable(text, refs, UnreadableReason.FONT_CODE)
    if col.kind in _TEXT_KINDS:
        return Text(text, refs)
    if len(texts) == 1 and text in _NOT_APPLICABLE:
        return NotApplicable(text, refs)
    listed = source is SourceKind.OCR and text in col.ocr_dashes
    if listed or (texts[-1] in _DASHES and texts[:-1] in ((), ("$",))):
        return Dash(text, refs, col.dash)
    tokens, marks = _tokens_and_marks(words)
    match _read_cell(tokens, col, source):
        case UnreadableReason() as reason:
            return Unreadable(text, refs, reason)
        case Decimal() as number:
            return Amount(number, text, refs, source, marks=marks)
        case unhandled:
            assert_never(unhandled)


def transliteration_ok(seen: str, reading: str) -> bool:
    """Return whether a reading of an OCR cell passes clauses 1 to 5 of the reading rule.

    The rule is decision 13's, as design section 16.2 states it. `reading` must read as one
    signed number through the reader of `lex_cell`, and five clauses must hold. A digit glyph
    of `seen` is an ASCII digit or one of the OCR confusables ``B`` and ``b`` for 8, ``D``,
    ``d``, ``O``, ``o``, ``Q`` and ``q`` for 0, and ``&`` for 6.

    1. Digits: the digits of `reading`, in order, equal the digit glyphs of `seen`. A font code
       or a decimal digit that is not ASCII, in either text, fails.
    2. Word shape: every word of `seen`, cut at single spaces, is a number word: a lead of at
       most one ``(``, one ``$`` and one minus glyph, a body of digit glyphs, ``.``, ``,`` and
       ``:`` whose first digit glyph is ASCII, then an optional ``%``, an optional ``)`` (or
       ``j`` after a lead ``(``, VAL-Q36) and mark glyphs. The first word may be ``$`` alone,
       and a word after the last number word may be ``%`` alone or marks. A `seen` that is
       one ``O`` or ``o`` alone is a number word too, so it reads as 0 (decision 34), and
       clause 6 still refuses it on a text layer.
    3. One number: one number word, or two that stand for one number whose point was lost at
       the break, the first ending with its body and the second with no lead and a body of
       digit glyphs only (VAL-Q35).
    4. The point: `seen` prints a point at each ``.``, at each ``,`` or ``:`` between two digit
       glyphs that is not a grouping comma, and at the break between two words. With one
       point, `reading` has as many digits before its point, or before its end when it has
       none. With two or more no reading passes, and with none the point may go anywhere.
    5. The sign: when a number word of `seen` holds a minus glyph, ``(``, ``)`` or the ``j``
       that stands for one, `reading` is negative, a negative zero included.

    Clauses 6 and 8 need the cell and its source, so `apply_reading` makes them. Clause 7
    waits for step 8.

    Parameters
    ----------
    seen : str
        What extraction returns inside the reviewed box, less the mark words that end an
        `Amount`, such as "1o4.o".
    reading : str
        What a person reads on the rendered page, such as "104.0".

    Returns
    -------
    bool
        True when every clause holds, so "2918" to "291.8", "(29 1)" to "(29.1)" and "69,2" to
        "69.2" pass, and "65.8" to "85.8", "Bob" to "808", "29.18" to "291.8" and "(29.1)" to
        "29.1" fail.
    """
    number = _read_number(reading)
    shaped = _number_words(seen)
    if number is None or shaped is None or not digits_kept(seen, reading):
        return False
    bodies, signed = shaped
    points = _points(bodies)
    if len(points) > 1 or (signed and not number.is_signed()):
        return False
    whole, point, _ = reading.partition(".")
    before = sum(glyph in _DIGITS for glyph in (whole if point else reading))
    return not points or points[0] == before


def digits_kept(seen: str, reading: str) -> bool:
    """Return whether a reading keeps every digit that extraction saw, in order: clause 1.

    Each glyph of `seen` counts as its digit when it is an ASCII digit or an OCR confusable, as
    `transliteration_ok` lists them. A decimal digit of another script, such as a fullwidth or
    an Arabic-Indic seven, in either text fails, since no ASCII digit can stand for it. Every
    other glyph of either text counts as nothing, a superscript digit included. A `seen` that
    holds ``(cid:``, a font code that extraction could not decode, fails against every reading,
    since the code is no evidence of any digit. `load_records` makes this test with a record's
    two texts alone, before any cell exists.
    """
    if "(cid:" in seen:
        return False
    foreign = any(glyph.isdecimal() and glyph not in _DIGITS for glyph in f"{seen}{reading}")
    read = "".join(glyph for glyph in reading if glyph in _DIGITS)
    return not foreign and "".join(_transliterated(glyph) for glyph in seen) == read


def prints_confusable(seen: str) -> bool:
    """Return whether a text holds an OCR confusable glyph, which clause 6 refuses on a text layer.

    A text layer that the publisher's software wrote prints its own letters, so ``15030B`` there
    is a project number and not 150308 (design section 16.2, clause 6).
    """
    return any(glyph == confusable for glyph in seen for confusable, _ in _CONFUSABLES)


def correction_ok(seen: str, reading: str) -> bool:
    """Return whether a named reader may read a scan's cell as the number `reading` gives.

    A scan can fill a glyph with ink, read a printed 0 as a comma or a letter, or read a comma
    as a point, so a person who looks at the page may read its one number word, or its one
    glyph, as another number (decisions 36, 41 and 49, design section 16.4). Unlike a reviewed
    reading, a correction may change a digit, and the sums that read the cell then prove it,
    unless it keeps every digit OCR saw (`keeps_digits`, section 16.4, clause 4). It never
    confirms what OCR read. It changes a sign in one way alone, by dropping a minus that is a
    speck and changing nothing else (decision 69), which a sum must prove.

    Parameters
    ----------
    seen : str
        What OCR returns inside the record's box, with the mark words that end it.
    reading : str
        What the reader reads on the rendered page.

    Returns
    -------
    bool
        True when each of four rules holds. `reading` reads as one signed number through the
        reader of `lex_cell`. `seen`, less the mark words that end it, is one number word, as
        clause 2 of the reading rule tells one, or one glyph alone, so a label word, a font
        code and two amounts in one cell take none (VAL, "Two count cells in one lane"). For
        a number word, `reading` has the sign the word prints, or is the word less the minus
        that leads it. When the word, less the mark glyphs that end it, reads as a number
        through the same reader, `reading` is another number. So "63" to "43", "t" to "0",
        "(5,678)‡" to "(5,688)", "(4.920)" to "(4,920)" and "-11.0" to "11.0" pass, and "63"
        to "63", "1*" to "1", "(63)" to "63", "-63" to "53", "Bob" to "808" and "12 345" to
        "12,345" fail.
    """
    after, word = _read_number(reading), _ending_unmarked(seen)
    signed = _one_word_sign(word)
    if after is None or (signed is None and len(word) != 1):
        return False
    if signed is not None and after.is_signed() is not signed and not _drops_a_minus(word, reading):
        return False
    before = _read_number(word.rstrip(_MARKS))
    return before is None or before != after


def untested_ok(seen: str, reading: str) -> bool:
    """Return whether a named reader may read a scan's number as another that no sum can test.

    An untested reading is held to the sums with the scan's number in its place too (design
    section 16.5), so there must be such a number: `correction_ok` holds, and `seen`, less the
    mark glyphs that end it, reads as a number through the reader of `lex_cell`. It keeps the
    sign, since only a sum can tell a minus from a speck. So "5.6" to "5.8" and "(5,678)‡" to
    "(5,688)" pass, and "3.810.1" to "3870.1", "t" to "0", ".1,816,142" to "1,816,142" and
    "-11.0" to "11.0" fail, though each is a correction.
    """
    word = _ending_unmarked(seen)
    number = _read_number(word.rstrip(_MARKS))
    return number is not None and correction_ok(seen, reading) and not _drops_a_minus(word, reading)


def keeps_digits(seen: str, reading: str) -> bool:
    """Return whether a correction keeps every digit and the sign of what OCR saw.

    Such a correction changes only a point, a comma or a confusable letter, so in a column
    that declares its decimals its digits leave one value, and it needs no passing sum (design
    section 16.4, clause 4). `assemble` holds its reading to those decimals.

    Returns
    -------
    bool
        True when `seen`, less the mark words that end it, is one number word or one OCR
        confusable alone, such as ``D`` for 0 (decision 34 reads a lone ``O`` so in a plain
        reading), `digits_kept` holds, and `reading` reads as one signed number with the sign
        the word prints, and no sign for a confusable alone. So "(4.920)" to "(4,920)",
        "9.1,145" to "91,145" and "D" to "0" keep their digits, and "63" to "53", "t" to "0",
        "Bob" to "808" and "408,491,218 1,234" to "4084912181234" do not.
    """
    after, word = _read_number(reading), _ending_unmarked(seen)
    signed = _one_word_sign(word)
    if signed is None and (len(word) != 1 or word not in _CONFUSABLE_GLYPHS):
        return False
    return after is not None and digits_kept(seen, reading) and after.is_signed() is bool(signed)


def _ending_unmarked(seen: str) -> str:
    """Return `seen` less the mark words that end it, keeping its first word."""
    words = seen.split(" ")
    while len(words) > 1 and _MARK_WORD.fullmatch(words[-1]):
        words.pop()
    return " ".join(words)


def _drops_a_minus(word: str, reading: str) -> bool:
    """Return whether `reading` is a number word less the minus that leads it and its marks."""
    return word[0] in _MINUS_GLYPHS and reading == word[1:].rstrip(_MARKS)


def _one_word_sign(word: str) -> bool | None:
    """Return whether one number word prints a sign, or None when `word` is no one number word."""
    shaped = None if " " in word else _number_words(word)
    return shaped[1] if shaped is not None and len(shaped[0]) == 1 else None


def _number_words(seen: str) -> tuple[tuple[str, ...], bool] | None:
    """Return the bodies of the number words of `seen` and whether it prints a sign.

    None when clause 2 or clause 3 of `transliteration_ok` fails. A `seen` that is one ``O`` or
    ``o`` alone is one number word, a zero that OCR read as a letter (decision 34).
    """
    if seen in _LONE_ZEROS:
        return (seen,), False
    words = seen.split(" ")
    if words[0] == "$":
        words = words[1:]
    while words and (words[-1] == "%" or _MARK_WORD.fullmatch(words[-1])):
        words.pop()
    found = [_NUMBER_WORD.fullmatch(word) for word in words]
    if not 1 <= len(found) <= 2:
        return None
    shapes = [match for match in found if match is not None and _lead_ok(match)]
    if len(shapes) != len(found):
        return None
    if len(shapes) == 2:
        first, second = shapes
        if first["percent"] or first["close"] or first["marks"] or second["lead"]:
            return None
        if not _DIGIT_GLYPHS.fullmatch(second["body"]):
            return None
    signed = any(
        "(" in shape["lead"] or shape["close"] or any(g in _MINUS_GLYPHS for g in shape["lead"])
        for shape in shapes
    )
    return tuple(shape["body"] for shape in shapes), signed


def _lead_ok(shape: Match[str]) -> bool:
    """Return whether a number word's lead holds each of its glyphs once, and a j closes a (."""
    lead = shape["lead"]
    minus = sum(glyph in _MINUS_GLYPHS for glyph in lead)
    once = lead.count("(") <= 1 and lead.count("$") <= 1 and minus <= 1
    return once and (shape["close"] != "j" or "(" in lead)


def _points(bodies: Sequence[str]) -> list[int]:
    """Return how many digit glyphs come before each point that the bodies print: clause 4."""
    points: list[int] = []
    count = 0
    for index, body in enumerate(bodies):
        if index:
            points.append(count)
        for at, glyph in enumerate(body):
            if _is_digit_glyph(glyph):
                count += 1
            elif glyph == "." or (_between_digits(body, at) and not _grouping(body, at)):
                points.append(count)
    return points


def _between_digits(body: str, at: int) -> bool:
    return (
        0 < at < len(body) - 1 and _is_digit_glyph(body[at - 1]) and _is_digit_glyph(body[at + 1])
    )


def _grouping(body: str, at: int) -> bool:
    """Return whether the glyph at `at` is a comma that exactly three digit glyphs follow."""
    after = body[at + 1 : at + 4]
    ends = at + 4 >= len(body) or not _is_digit_glyph(body[at + 4])
    return body[at] == "," and len(after) == 3 and all(map(_is_digit_glyph, after)) and ends


def _is_digit_glyph(glyph: str) -> bool:
    return glyph in _DIGITS or any(glyph == confusable for confusable, _ in _CONFUSABLES)


def _transliterated(glyph: str) -> str:
    if glyph in _DIGITS:
        return glyph
    return next((digit for confusable, digit in _CONFUSABLES if confusable == glyph), "")
