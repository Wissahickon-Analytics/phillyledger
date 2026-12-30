"""Closed lists of where words came from, how cells print and read, and why one is unreadable."""

from enum import StrEnum


class SourceKind(StrEnum):
    """Where a page's words came from: the PDF's text layer or OCR of a rendered page."""

    TEXT_LAYER = "text_layer"
    OCR = "ocr"


class ValueKind(StrEnum):
    """What a column holds."""

    MONEY = "money"
    COUNT = "count"
    PERCENT = "percent"
    YEAR = "year"
    CODE = "code"
    TEXT = "text"


class DashMeaning(StrEnum):
    """What a dash in a cell means.

    `NO_VALUE` is the default everywhere. `ZERO` comes only from a `DashRule` or from an era
    column that declares it.
    """

    NO_VALUE = "no_value"
    ZERO = "zero"


class Presence(StrEnum):
    """Whether a declared column or row must be printed."""

    REQUIRED = "required"
    OPTIONAL = "optional"


class Density(StrEnum):
    """Whether a declared column prints a value on every row that holds one.

    Attributes
    ----------
    DENSE
        A cell that prints no word may be a value the words missed, so it is a finding.
    SPARSE
        The column prints a value on some rows alone, such as the accruals of a cash grid
        (fact 12 of ``docs/plans/step-08.md``). A cell that prints no word holds nothing, and a
        `RowSum`, a `ColumnSum` or a `ChildrenSum` leaves it out.
    """

    DENSE = "dense"
    SPARSE = "sparse"


class Uncaptioned(StrEnum):
    """What `cut_pages` does with a page after a grid page that prints no caption of its own.

    Attributes
    ----------
    STOP
        The page is commentary, and the table stops with a finding.
    CONTINUE
        The table runs on. The page takes the columns that the page before it bound, by position.
    """

    STOP = "stop"
    CONTINUE = "continue"


class Pieces(StrEnum):
    """What `lex_cell` makes of a number that a text layer prints as several words.

    Attributes
    ----------
    REFUSE
        The cell is unreadable, since ``12, 345`` may be one number or two (VAL-Q21).
    JOIN
        The words are one number when they read together as one and one of them reads as none
        alone, as ``10,`` ``936,`` ``234`` do. For a table whose pages print numbers so and whose
        sums prove them.
    """

    REFUSE = "refuse"
    JOIN = "join"


class PercentSign(StrEnum):
    """Whether a percent cell prints its ``%`` sign."""

    REQUIRED = "required"
    OPTIONAL = "optional"
    ABSENT = "absent"


class Grade(StrEnum):
    """How sure a panel of readers leaves the number of a scanned cell.

    The caller decides each grade. The kit carries it from a `PanelReading` to its `Amount`.

    Attributes
    ----------
    PROVEN
        A sum allows the number and no other that a reader read.
    AGREED
        The readers, or other reports, support the number and no other.
    UNCERTAIN
        Nothing settles the number. It is the one that ranks first.
    """

    PROVEN = "proven"
    AGREED = "agreed"
    UNCERTAIN = "uncertain"


class UnreadableReason(StrEnum):
    """Why the words of a cell give no value of its column.

    Attributes
    ----------
    NOT_A_NUMBER
        A glyph that no number, sign, mark or separator uses, or no digit.
    TWO_TOKENS
        Two or more words in no form that reads as one number.
    SIGN
        A plus sign, a minus after a digit, an unpaired or misplaced parenthesis, or two signs.
    PERCENT_SIGN
        A ``%`` that the column's format forbids, or none where it requires one.
    GROUPING
        What is left is not one strictly grouped number, a misplaced ``$``, ``%`` or mark
        included.
    DECIMALS
        A count of printed decimals other than the one the column declares.
    FONT_CODE
        A word holds ``(cid:``, a font code that extraction could not decode, which is no
        evidence of any glyph (VAL-Q05).
    REVIEWED_NULL
        A person read an `Amount` cell on the rendered page and accepted it as null. Only
        `apply_reading` gives it.
    LOW_CONFIDENCE
        An OCR word of a cell that reads as an `Amount` has a confidence under the floor of
        its records, and no reading covers the cell. Only `assemble` gives it.
    """

    NOT_A_NUMBER = "not_a_number"
    TWO_TOKENS = "two_tokens"
    SIGN = "sign"
    PERCENT_SIGN = "percent_sign"
    GROUPING = "grouping"
    DECIMALS = "decimals"
    FONT_CODE = "font_code"
    REVIEWED_NULL = "reviewed_null"
    LOW_CONFIDENCE = "low_confidence"
