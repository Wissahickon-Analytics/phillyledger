"""Group a page's words into printed lines."""

from collections.abc import Sequence
from dataclasses import dataclass
from re import compile
from statistics import median
from typing import assert_never

from checkedtables.kinds import SourceKind
from checkedtables.refs import Box
from checkedtables.text import normalize_space
from checkedtables.words import Page, Rule, Word

_TOLERANCE = 0.35
_RAISED_SIZE = 0.7
_GRAZE = 0.1
_DIGITS = "0123456789"
_DOLLAR = "$"
_HYPHEN = "\u2010"
_TOUCH = 0.5
_MARKS = "*\u2020\u2021\xa7#`\u2070\xb9\xb2\xb3\u2074-\u2079"
_VALUE_GLYPHS = r"\d,.$%()\-\u2212\u2013\u2014"
_MARK_WORD = compile(f"[{_MARKS}]+")
_FOOTNOTE = compile(f"[0-9][{_MARKS}]*")
_SPREADSHEET_ERRORS = ("#DIV/0!", "#VALUE!", "#REF!", "ERR")
_NOT_APPLICABLE = ("N/A", "NA", "n/a", *_SPREADSHEET_ERRORS)
_VALUE_WORD = compile(
    rf"{'|'.join(_NOT_APPLICABLE)}|-|--|{_HYPHEN}|\u2013|\u2014|"
    rf"[{_VALUE_GLYPHS}]*\d[{_VALUE_GLYPHS}]*[{_MARKS}]*"
)
_GROUPED = compile(r"(?P<open>\()?(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)(?:\.[0-9]+)?%?(?(open)\))")


@dataclass(frozen=True, slots=True)
class Line:
    """The words of one printed line of a page.

    Attributes
    ----------
    page : int
        The 1-based page number.
    words : tuple[Word, ...]
        The words, left to right.
    box : Box
        The box around the words that `group_lines` found on the line.
    """

    page: int
    words: tuple[Word, ...]
    box: Box

    @property
    def text(self) -> str:
        """Return the words joined by spaces, after `normalize_space`."""
        return normalize_space(" ".join(word.text for word in self.words))


@dataclass(frozen=True, slots=True)
class PageLines:
    """The lines of one page, with the source of its words and the rules drawn on it.

    Attributes
    ----------
    number : int
        The 1-based page number.
    source : SourceKind
        The text layer or OCR.
    lines : tuple[Line, ...]
        The lines, top to bottom.
    rules : tuple[Rule, ...]
        The page's drawn lines, as the `Page` holds them. `cut_pages` finds the bands of a
        table's group captions between them.
    """

    number: int
    source: SourceKind
    lines: tuple[Line, ...]
    rules: tuple[Rule, ...] = ()


def _line(page: int, words: Sequence[Word]) -> Line:
    ordered = tuple(sorted(words, key=lambda word: word.box.x0))
    return Line(page, ordered, Box.around(word.box for word in ordered))


def _height(word: Word) -> float:
    return word.box.bottom - word.box.top


def _holder(word: Word, own: int, lines: Sequence[Line], medians: Sequence[float]) -> int:
    """Return the index of the nearest line that holds a word small for it, else `own`."""
    holders = [
        index
        for index, line in enumerate(lines)
        if line.box.top < word.box.bottom <= line.box.bottom
        and _height(word) < _RAISED_SIZE * medians[index]
    ]
    return min(holders, key=lambda index: lines[index].box.bottom, default=own)


def group_lines(page: Page) -> tuple[Line, ...]:
    """Group a page's words into its printed lines, by the rule of the page's word source.

    A text layer page takes the text rule of `_text_lines`. An OCR page takes the rule of
    `_ocr_lines`, which follows the page's tilt. `Page` holds the two apart: every word of an
    OCR page carries a confidence and no word of a text layer page does.

    Parameters
    ----------
    page : Page
        The page.

    Returns
    -------
    tuple[Line, ...]
        The lines, top to bottom, each with its words sorted by `x0`. Every word of the page is
        in exactly one line.
    """
    match page.source.kind:
        case SourceKind.TEXT_LAYER:
            return _text_lines(page)
        case SourceKind.OCR:
            return _ocr_lines(page)
        case _:
            assert_never(page.source.kind)


def _text_lines(page: Page) -> tuple[Line, ...]:
    """Group a page's words into lines by their bottoms, then move each small raised word.

    The words are taken by bottom, then `x0`, then ref. The first word opens a line. A later
    word joins the open line when its bottom is within 0.35 of the page's median word height
    of the bottom of the word that opened the line, and opens a new line otherwise. So lines
    never chain, and a tall word cannot bridge two lines.

    Then a line holds a word when the line's top is above the word's bottom, the line's bottom
    is at or below it, and the word's height is under 0.7 of the line's median word height,
    the ratio of the lexer's raised-digit rule (decision 14). Heights are box heights, in the
    page's units. Every line keeps the box and the median it had before any word moved, so
    moves never chain. Of the lines that hold a word, it joins the one with the nearest bottom.
    No two lines share a bottom, so no tie can occur. A line that loses all its words is gone.
    QPOS-Q11: from FY2024 Q1, the bottom of the mark after "Human Services" in Table P-1 is
    about 4.2 points above the label's, past the tolerance of 2.60, and this puts the mark back
    on its row.

    Parameters
    ----------
    page : Page
        The page.

    Returns
    -------
    tuple[Line, ...]
        The lines sorted by top, each with its words sorted by `x0`. Every word of the page is
        in exactly one line.
    """
    if not page.words:
        return ()
    tolerance = _TOLERANCE * median(_height(word) for word in page.words)
    groups: list[list[Word]] = []
    for word in sorted(page.words, key=lambda word: (word.box.bottom, word.box.x0, word.ref)):
        if groups and word.box.bottom - groups[-1][0].box.bottom <= tolerance:
            groups[-1].append(word)
        else:
            groups.append([word])
    clusters = [_line(page.number, group) for group in groups]
    medians = [median(_height(word) for word in cluster.words) for cluster in clusters]
    members: list[list[Word]] = [[] for _ in clusters]
    for own, cluster in enumerate(clusters):
        for word in cluster.words:
            members[_holder(word, own, clusters, medians)].append(word)
    lines = (_line(page.number, words) for words in members if words)
    return tuple(sorted(lines, key=lambda line: line.box.top))


def _ocr_lines(page: Page) -> tuple[Line, ...]:
    """Group an OCR page's words into lines that follow the page's tilt.

    A scanned page lies at a slight angle, and OCR gives each word a box with no angle that
    sits tight to its ink. On the 52 scanned P-1 pages the tilt runs to about 3 points across
    a row, past the text rule's tolerance, and a lone "-" or "(1)" does not share its line's
    bottom. So the text rule cuts rows in two there.

    The page's tilt is the one slope that best fits the bottoms of the lines that the text rule
    finds, by least squares within each line. A word's span is its top and bottom less the tilt
    times the middle of its box, which is where the word would sit on an upright page. The
    words are taken by `x0`, then bottom, then ref, and each joins a line whose last word ends
    no more than the text rule's tolerance right of the word's left edge and whose span meets
    the word's span. Two spans meet when they share more than a tenth of the shorter one's
    height. Of those lines it joins the one whose last word's span has the nearest middle, and
    the first opened on a tie. A word that joins none opens a line. So a line grows left to
    right along the tilt, and a margin word that meets several rows holds none of them past its
    own right edge.

    A span that shares a tenth or less only grazes the other. On page 24 of the scan of FY2008
    Q1's Table O-2, OCR reads no label on a gray-shaded row and a tall word of its shade grazes
    the label of the row below by 0.18 points of 5.88, which took that label from its values.
    Of the 86,093 joins on the 195 OCR pages of December 18, 2026, that one and a margin page
    number's graze of 0.16 share under a tenth, and the next shares 0.13.

    Lines sort by the median middle of their words' spans, so a tall word in the margin does
    not move its line up or down the page.
    """
    if not page.words:
        return ()
    tilt = _tilt(_text_lines(page))
    tolerance = _TOLERANCE * median(_height(word) for word in page.words)

    def span(word: Word) -> tuple[float, float]:
        shift = tilt * (word.box.x0 + word.box.x1) / 2
        return word.box.top - shift, word.box.bottom - shift

    def middle(word: Word) -> float:
        return sum(span(word)) / 2

    lines: list[list[Word]] = []
    for word in sorted(page.words, key=lambda word: (word.box.x0, word.box.bottom, word.ref)):
        top, bottom = span(word)
        meets = [
            line
            for line in lines
            if line[-1].box.x1 <= word.box.x0 + tolerance and _meets((top, bottom), span(line[-1]))
        ]
        if meets:
            min(meets, key=lambda line: abs(middle(line[-1]) - middle(word))).append(word)
        else:
            lines.append([word])
    grouped = (_line(page.number, words) for words in lines)
    return tuple(sorted(grouped, key=lambda line: median(middle(word) for word in line.words)))


def _meets(one: tuple[float, float], other: tuple[float, float]) -> bool:
    """Return whether two spans, each a top and a bottom, share more than a graze."""
    shared = min(one[1], other[1]) - max(one[0], other[0])
    return shared > _GRAZE * min(one[1] - one[0], other[1] - other[0])


def _tilt(lines: Sequence[Line]) -> float:
    """Return the slope of word bottoms against the middles of their boxes, pooled over lines."""
    across = along = 0.0
    for line in lines:
        xs = [(word.box.x0 + word.box.x1) / 2 for word in line.words]
        ys = [word.box.bottom for word in line.words]
        mean_x, mean_y = sum(xs) / len(xs), sum(ys) / len(ys)
        across += sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True))
        along += sum((x - mean_x) ** 2 for x in xs)
    return across / along if along else 0.0


def _are_pieces(texts: Sequence[str]) -> bool:
    """Return whether words are the pieces of one number that a text layer prints apart.

    Read together they are one number in groups of three digits, with its parentheses or its
    percent sign, and at least one of them alone is not, as ``597,7`` before ``31,111``. So two
    whole numbers are never pieces. Nor is a minus, which may be the dash of another cell.
    """
    return _GROUPED.fullmatch("".join(texts)) is not None and not all(
        _GROUPED.fullmatch(text) for text in texts
    )


def page_lines(page: Page) -> PageLines:
    """Return a page's lines with its number and the source of its words.

    Parameters
    ----------
    page : Page
        The page.

    Returns
    -------
    PageLines
        The lines that `group_lines` finds, and the page's rules.
    """
    return PageLines(page.number, page.source.kind, group_lines(page), page.rules)


def has_values(line: Line) -> bool:
    """Return whether a line ends in a value word.

    The last word that is not a mark word decides. A mark word holds only ``*``, ``†``, ``‡``,
    ``§``, ``#``, a backtick and superscript digits. A value word is ``N/A``, ``NA``, ``n/a``, a
    spreadsheet error (``#DIV/0!``, ``#VALUE!`` or ``#REF!``, MCITY-Q59, or ``ERR``, SUPOP-Q106),
    a dash placeholder (``-``, ``--``, U+2010, an en dash or an em dash), or a digit with nothing
    else but ``,``, ``.``, ``$``, ``%``, parentheses, minus glyphs and trailing marks.

    Parameters
    ----------
    line : Line
        The line.

    Returns
    -------
    bool
        True when the line ends in a value word, so "Class 100 Total" has no values.
    """
    return bool(_value_words(line.words))


def _value_words(words: Sequence[Word]) -> tuple[Word, ...]:
    """Return the value words that end a line, left to right, without its mark and ``$`` words.

    A value word joins only while each word right of it is a value word, a mark word, the minus of
    the number right of it, or a ``$`` that opens an amount, as between the count and the amount of
    a sales tax row (F015). A ``$`` with no value word right of it opens none, and ends the walk.
    """
    found: list[Word] = []
    for word in reversed(words):
        opens = bool(found) and (word.text == _DOLLAR or _is_minus_of(word, found[-1]))
        if _MARK_WORD.fullmatch(word.text) or opens:
            continue
        if not _VALUE_WORD.fullmatch(word.text):
            break
        found.append(word)
    return tuple(reversed(found))


def _is_minus_of(word: Word, number: Word) -> bool:
    """Return whether a word is the U+2010 that prints the minus of the number it touches.

    Alone it is a dash. A text layer gives it as a word of its own before the digits, with no gap
    (SUPOP-Q77).
    """
    return (
        word.text == _HYPHEN
        and number.text.startswith(tuple(_DIGITS))
        and number.box.x0 - word.box.x1 < _TOUCH
    )


def _is_raised_digit(words: Sequence[Word]) -> bool:
    """Return whether the last word is a raised digit after a number, which is its mark.

    The last word is one digit, alone or with mark glyphs after it, under 0.7 of the size of
    the word before it, which holds a digit, and its bottom is above that word's bottom
    (VAL-Q28). `lex_cell` reads it as a mark, and `lanes_from_values` lets it join the cell of
    its number.
    """
    if len(words) < 2:
        return False
    number, digit = words[-2], words[-1]
    return (
        _FOOTNOTE.fullmatch(digit.text) is not None
        and any(glyph in _DIGITS for glyph in number.text)
        and digit.size is not None
        and number.size is not None
        and digit.size < _RAISED_SIZE * number.size
        and digit.box.bottom < number.box.bottom
    )


def lines_text(lines: Sequence[Line]) -> str:
    """Return the text of each line, joined with a newline.

    Parameters
    ----------
    lines : Sequence[Line]
        The lines.

    Returns
    -------
    str
        The `Line.text` of each line in order, one per text line.
    """
    return "\n".join(line.text for line in lines)
