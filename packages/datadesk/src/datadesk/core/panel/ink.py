"""The digit classifier: it names each digit of a scanned cell from the ink alone.

A glyph is a grid of black and white held as one integer. Its nine nearest known digits of the
same report vote on it, by the count of grid points that differ. Every step is in whole numbers,
so the same grids give the same votes on every machine (docs/plans/panel-readings.md, shape 4).
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from re import compile

from checkedtables.cells import Amount
from checkedtables.columns import ColumnSpec
from checkedtables.kinds import SourceKind
from checkedtables.lex import lex_cell, prints_confusable
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.words import Word
from datadesk.core.panel.reads import CellName, PanelCell

VOTERS = 9
NO_INK_READ = "none"

_VOTE = compile(r"([0-9]):([1-9])")
_NO_FILE = Sha256("0" * 64)
_NO_BOX = Box(0.0, 0.0, 0.0, 0.0)


@dataclass(frozen=True, slots=True, order=True)
class KnownDigit:
    """The grid of one digit that OCR read at `CLEAR` or more, under the name OCR gave it."""

    digit: str
    grid: int


@dataclass(frozen=True, slots=True)
class Vote:
    """How many of a glyph's nearest known digits are one digit."""

    digit: str
    count: int


@dataclass(frozen=True, slots=True)
class GlyphVotes:
    """The votes on one glyph, the best digit first.

    Raises
    ------
    ValueError
        When there is no vote, a digit is twice, the votes are more than `VOTERS`, or they do
        not fall from the first to the last.
    """

    votes: tuple[Vote, ...]

    def __post_init__(self) -> None:
        """Refuse votes that `count_votes` never gives."""
        counts = [vote.count for vote in self.votes]
        if not counts or sum(counts) > VOTERS or counts != sorted(counts, reverse=True):
            raise ValueError(f"no glyph has the votes {counts}")
        if len({vote.digit for vote in self.votes}) != len(self.votes):
            raise ValueError("a glyph has two counts of one digit")


@dataclass(frozen=True, slots=True)
class InkRead:
    """The classifier's read of one cell: the votes on each digit glyph, or None for no read."""

    cell: CellName
    glyphs: tuple[GlyphVotes, ...] | None


def count_votes(grid: int, known: Sequence[KnownDigit]) -> GlyphVotes:
    """Return the votes of the `VOTERS` known digits nearest to a glyph.

    Near is few grid points that differ, and at an equal distance the lesser digit comes first.
    The digits are in the order of their votes. On equal votes the digit with the nearest
    neighbour comes first, and then the lesser, so the first digit is the classifier's best.

    Raises
    ------
    ValueError
        When no digit is known.
    """
    nearest = sorted(((each.grid ^ grid).bit_count(), each.digit) for each in known)[:VOTERS]
    counts = Counter(digit for _, digit in nearest)
    first = {digit: distance for distance, digit in reversed(nearest)}
    ranked = sorted(counts, key=lambda digit: (-counts[digit], first[digit], digit))
    return GlyphVotes(tuple(Vote(digit, counts[digit]) for digit in ranked))


def is_digit_glyph(glyph: str) -> bool:
    """Return whether OCR's character stands for a digit: a digit, or a letter it confuses for one.

    The letters are the kit's OCR confusables, so the ``B`` of ``12B`` is a glyph to name.
    """
    return glyph in "0123456789" or prints_confusable(glyph)


def ink_text(cell: PanelCell, glyphs: Sequence[GlyphVotes], column: ColumnSpec) -> str | None:
    """Return the cell's text with the best digit of each glyph, or None for no ink read.

    The classifier names digits alone, so each comma, point and parenthesis is the one OCR read.
    There is no read when the ink has another count of digits than OCR's text, or when the text
    is no number of the column, as with the comma that OCR read for the point of 505.8
    (QCASH-Q21).
    """
    if len(glyphs) != sum(map(is_digit_glyph, cell.seen)):
        return None
    named = iter(each.votes[0].digit for each in glyphs)
    text = "".join(next(named) if is_digit_glyph(mark) else mark for mark in cell.seen)
    return None if number_in(text, column) is None else text


def number_in(text: str, column: ColumnSpec) -> Decimal | None:
    """Return the one number of the column that a scan's text gives, or None for any other text.

    It is the number that `lex_cell` reads in a cell of the words that the spaces of `text` part,
    so the panel reads a text as the parser does. A letter that OCR took for a digit gives none.
    """
    words = [
        Word(WordRef(_NO_FILE, 1, index), part, _NO_BOX, None, None, None)
        for index, part in enumerate(text.split(" "))
    ]
    cell = lex_cell(words, column, SourceKind.OCR)
    return cell.printed if isinstance(cell, Amount) else None


def render_votes(glyphs: Sequence[GlyphVotes] | None) -> str:
    """Return the votes as a read file holds them, such as ``1:9|6:5,8:4``, or ``none``."""
    if glyphs is None:
        return NO_INK_READ
    return "|".join(",".join(f"{v.digit}:{v.count}" for v in each.votes) for each in glyphs)


def parse_votes(text: str) -> tuple[GlyphVotes, ...] | None:
    """Read back what `render_votes` wrote.

    Raises
    ------
    ValueError
        When the text is no such votes.
    """
    if text == NO_INK_READ:
        return None
    glyphs = []
    for glyph in text.split("|"):
        found = [_VOTE.fullmatch(vote) for vote in glyph.split(",")]
        votes = tuple(Vote(each[1], int(each[2])) for each in found if each is not None)
        if len(votes) != len(found):
            raise ValueError(f"{text!r} holds no votes of a glyph in {glyph!r}")
        glyphs.append(GlyphVotes(votes))
    return tuple(glyphs)
