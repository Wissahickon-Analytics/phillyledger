"""The typed cell: what the words of one table cell print."""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from checkedtables.kinds import DashMeaning, SourceKind, UnreadableReason
from checkedtables.refs import WordRef


class Reading(StrEnum):
    """How an Amount got its value: from its words, or from a record of the cell.

    Attributes
    ----------
    DIRECT
        Read from the cell's words.
    REVIEWED
        Supplied by a `ReviewedReading`, which keeps every digit the words print.
    CORRECTED
        Supplied by a `CorrectedReading`: a named reader's reading of a scanned cell's one
        number word or one glyph as another number, with the word's sign (decisions 36, 41 and
        49).
    UNTESTED
        Supplied by an `UntestedReading`: a named reader's reading of one scanned number as
        another, which no sum on the page can tell from what the scan read (decision 51).
    PANEL_PROVEN, PANEL_AGREED, PANEL_UNCERTAIN
        Supplied by a `PanelReading`: the number that a panel of readers gives a scanned cell, with
        its `Grade` (decision 52).
    """

    DIRECT = "direct"
    REVIEWED = "reviewed"
    CORRECTED = "corrected"
    UNTESTED = "untested"
    PANEL_PROVEN = "panel_proven"
    PANEL_AGREED = "panel_agreed"
    PANEL_UNCERTAIN = "panel_uncertain"


@dataclass(frozen=True, slots=True)
class Amount:
    """A number read from the words of one cell.

    Attributes
    ----------
    printed : Decimal
        The number as printed, before any unit scale.
    text : str
        The word text joined verbatim.
    words : tuple[WordRef, ...]
        The words the number was read from. Never empty.
    source : SourceKind
        The source of the words. It decides whether a passing check can prove the number.
    reading : Reading
        How the number was read.
    review_id : str or None
        The record that supplied the number, set exactly when `reading` is not DIRECT, and
        never empty.
    marks : tuple[str, ...]
        Marks printed with the number, such as the "*" of "242,096*" or a superscript digit.

    Raises
    ------
    ValueError
        When `words` is empty, when `review_id` is empty, or when `review_id` is set with a
        DIRECT reading or missing from another.
    """

    printed: Decimal
    text: str
    words: tuple[WordRef, ...]
    source: SourceKind
    reading: Reading = Reading.DIRECT
    review_id: str | None = None
    marks: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Refuse no words, an empty review id, or a review id the reading does not match."""
        if not self.words:
            raise ValueError("an Amount needs the words it was read from")
        if self.review_id == "":
            raise ValueError("an Amount names an empty review id")
        if (self.reading is not Reading.DIRECT) != (self.review_id is not None):
            raise ValueError("an Amount not read direct names its review, and only then")


@dataclass(frozen=True, slots=True)
class Dash:
    """A cell that prints only a dash.

    Attributes
    ----------
    text : str
        The dash as printed, or the word that OCR read for it where the column lists that word
        (`ColumnSpec.ocr_dashes`). Empty where OCR read no word and a record's readers saw the dash.
    words : tuple[WordRef, ...]
        The words of the dash. Never empty.
    meaning : DashMeaning
        What the dash means.
    rule_id : str or None
        The DashRule that set ZERO, if one did.
    review_id : str or None
        The `ReviewedReading` that read the dash where OCR read no word, if one did. Never empty.

    Raises
    ------
    ValueError
        When `words` or `review_id` is empty.
    """

    text: str
    words: tuple[WordRef, ...]
    meaning: DashMeaning
    rule_id: str | None = None
    review_id: str | None = None

    def __post_init__(self) -> None:
        """Refuse a Dash with no words, or one that names a record by an empty id."""
        if not self.words:
            raise ValueError("a Dash needs the words it was read from")
        if self.review_id == "":
            raise ValueError("a Dash names its record, never an empty review id")


@dataclass(frozen=True, slots=True)
class NotApplicable:
    """A cell that prints a not-applicable marker, such as "N/A" or "n/a"."""

    text: str
    words: tuple[WordRef, ...]


@dataclass(frozen=True, slots=True)
class Blank:
    """A cell with no words."""


@dataclass(frozen=True, slots=True)
class Unreadable:
    """A cell whose words read as no value of its column.

    Attributes
    ----------
    text : str
        The word text joined verbatim.
    words : tuple[WordRef, ...]
        The words of the cell.
    reason : UnreadableReason
        Why the words did not read.
    accepted_by : str or None
        The review id that accepts publishing the cell as null.
    """

    text: str
    words: tuple[WordRef, ...]
    reason: UnreadableReason
    accepted_by: str | None = None


@dataclass(frozen=True, slots=True)
class Text:
    """A cell of a text column."""

    text: str
    words: tuple[WordRef, ...]


Cell = Amount | Dash | NotApplicable | Blank | Unreadable | Text
