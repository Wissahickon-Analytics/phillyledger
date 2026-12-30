"""What the City and the School District tables of monthly collections share.

Both statements print one row for each tax and total over four or fewer pages, with one form of
columns and the same print faults. Some pages print a line twice over itself, a label over the
number columns, or a cell off the line of its row. Each helper here takes one fault away before
the rows are matched. It drops, cuts, moves or spaces a printed word, and changes no glyph.
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from re import compile

from checkedtables.columns import Binding, Era
from checkedtables.lex import split_numeric_runs
from checkedtables.lines import Line, group_lines, has_values
from checkedtables.refs import Sha256
from checkedtables.rows import RawRow, join_rows
from checkedtables.table import Finding, Severity
from checkedtables.words import Page, Word
from datadesk.core.domain import Period
from datadesk.core.measures import (
    Basis,
    Derived,
    Meaning,
    MeasureSet,
    MeasureSpec,
    Scope,
    Stated,
)
from datadesk.core.periods import fiscal_year_of
from datadesk.core.records import EditionNote, NoteKind
from datadesk.core.vocab import How, Kind, Quantity, Version, Window

_FISCAL_MONTHS_FROM = date(2021, 7, 1)
_PRINTED_YEAR = compile(r"20\d\d|2,0\d\d")
_YEARS_BACK = (
    ("month", 0),
    ("month_prior", 1),
    ("fytd_pre_accrual", 0),
    ("fytd_prior_pre_accrual", 1),
    ("net_accrual", 0),
    ("net_accrual_prior", 1),
    ("fytd", 0),
    ("fytd_prior", 1),
)
_TO_DATE = Stated(Kind.ACTUAL, Window.FISCAL_YTD)
_TO_DATE_PRIOR = Stated(Kind.ACTUAL, Window.FISCAL_YTD, year=-1)
_MEANINGS: tuple[tuple[str, Meaning], ...] = (
    ("prior_year_final", Stated(Kind.ACTUAL, Window.FISCAL_YEAR, year=-1)),
    ("budget", Stated(Kind.BUDGET, Window.FISCAL_YEAR, version=Version.ADOPTED)),
    ("current_estimate", Stated(Kind.PROJECTION, Window.FISCAL_YEAR)),
    ("revised_budget", Stated(Kind.BUDGET, Window.FISCAL_YEAR, version=Version.REVISED)),
    ("month", Stated(Kind.ACTUAL, Window.MONTH)),
    ("month_prior", Stated(Kind.ACTUAL, Window.MONTH, year=-1)),
    ("month_increase", Derived(How.DIFFERENCE, ("month", "month_prior"), dated_by="month")),
    ("fytd_pre_accrual", replace(_TO_DATE, quantity=Quantity.CASH)),
    ("fytd_prior_pre_accrual", replace(_TO_DATE_PRIOR, quantity=Quantity.CASH)),
    ("net_accrual", replace(_TO_DATE, quantity=Quantity.ACCRUALS)),
    ("net_accrual_prior", replace(_TO_DATE_PRIOR, quantity=Quantity.ACCRUALS)),
    ("fytd", _TO_DATE),
    ("fytd_prior", _TO_DATE_PRIOR),
    ("increase", Derived(How.DIFFERENCE, ("fytd", "fytd_prior"), dated_by="fytd")),
)


def dedupe_overprint(page: Page) -> Page:
    """Drop each word that a page prints a second time over itself (MCITY-Q18).

    Three shapes are dropped, each only where one word covers nine tenths of the other's box. Of
    two words that differ in commas and points alone, as ``134.09%`` over ``13409%``, the longer
    stays, and of two equal words the first. A piece of a number is dropped, as the ``(`` and the
    ``,`` over ``(595,089)``. A label painted without its spaces is dropped, as PICAWAGETAX over
    PICA, WAGE and TAX. One that alone prints a hyphen or another mark stays in place of the words
    under it, and takes their spaces (`_spaced`).
    """
    kept = {word.ref: word for line in group_lines(page) for word in _printed_once(line.words)}
    return replace(page, words=tuple(kept[word.ref] for word in page.words if word.ref in kept))


def split_welds(page: Page) -> Page:
    """Cut each word that joins a label and the number right of it, as ``TAX434,600,417``.

    The City's January 2016 prints one on page 2 (MCITY-Q62), and three School pages print others
    (MSCH-Q40). Each part is a child of the word, as `split_numeric_runs` cuts it.
    """
    return replace(
        page, words=tuple(part for word in page.words for part in split_numeric_runs(word))
    )


def lift_label_words(raws: Sequence[RawRow]) -> tuple[RawRow, ...]:
    """Move the words of a label that runs on over the number columns back to the label.

    A label on a line of its own crosses the first columns, as TOTAL PICA AND CITY WAGE TAX does,
    and page 2 of the City's January 2016 prints a label on both sides of its first number
    (MCITY-Q62). A cell keeps its numbers, dashes and ``N/A``, and gives the label the rest. The
    label also takes a footnote mark that `cut_line` left stray, as it does the ``*`` of TOTAL TAX
    REVENUE, alone in a number lane on page 3 of the City's September 2014.
    """
    return tuple(_lifted(raw) for raw in raws)


def attach_stacked_labels(raws: Sequence[RawRow]) -> tuple[RawRow, ...]:
    """Join each line of amounts alone to the line just above it, when that is a label alone.

    Both tables print every row so from July 2014 to November 2015 (MCITY-Q20, MSCH-Q30). A
    table module calls this inside that window only, since after it a label above a line of
    amounts is a heading. The rows are those of `lift_label_words`.
    """
    joined: list[RawRow] = []
    for raw in raws:
        above = joined[-1] if joined else None
        if (
            above is not None
            and above.page == raw.page
            and not above.has_values()
            and _is_amounts_alone(raw)
        ):
            joined[-1] = join_rows(above, raw)
        else:
            joined.append(raw)
    return tuple(joined)


def join_displaced_cells(raws: Sequence[RawRow]) -> tuple[RawRow, ...]:
    """Join a line of amounts alone to the one neighbor row whose blank cells it fills.

    Some cells print 6 to 9 points above or below the line of their row, as ``11,065,000 605,713``
    above HOSPITALITY TAX on page 4 of the City's January 2016 (MCITY-Q63, MSCH-Q41). The line
    joins the row just above or just below it on its page when that row prints a label, a value,
    and nothing in each column the line fills. It stays alone when neither fits or both do. A
    heading and a stacked label print no value, so neither takes one.
    """
    rows = list(raws)
    for raw in raws:
        if not _is_amounts_alone(raw):
            continue
        at = rows.index(raw)
        fits = [
            near
            for near in (at - 1, at + 1)
            if 0 <= near < len(rows) and _is_blank_where(rows[near], raw)
        ]
        if len(fits) == 1:
            upper, lower = sorted((at, *fits))
            rows[upper : lower + 1] = [join_rows(rows[upper], rows[lower])]
    return tuple(rows)


def orphan_findings(raws: Sequence[RawRow]) -> tuple[Finding, ...]:
    """Return a BLOCK ``orphan_amounts`` for each row that prints amounts and no label.

    No label says what such amounts are, as ``(359,304,205)`` under TOTAL GENERAL FUND in July
    2023 (MCITY-Q29). A table module calls this after the joins. The subject is ``"<doc
    sha8>:orphan"``, and the message quotes the amounts, so a person finds the line on the page.
    """
    found: list[Finding] = []
    for raw in raws:
        if _is_amounts_alone(raw):
            words = [word for _, cell in raw.cells for word in cell]
            doc = words[0].ref.doc_sha256
            message = f"no label is on the line of {' '.join(word.text for word in words)}"
            found.append(_block("orphan_amounts", f"{doc[:8]}:orphan", message, raw.page, doc))
    return tuple(found)


def caption_year_findings(
    binding: Binding, header: Sequence[Line], period: Period, notes: Sequence[EditionNote]
) -> tuple[tuple[Finding, ...], frozenset[str]]:
    """Hold the year printed over each month and year to date column to the edition.

    The last year of a column's caption counts. A year to date prints its fiscal year. A month
    prints its calendar year before July 2021 and its fiscal year from then on, so September 2021
    is captioned 2022 (MCITY-Q11, MSCH-Q11).

    Parameters
    ----------
    binding : Binding
        The page's binding. One bound with no caption, as on a page that continues a table, gives
        no finding.
    header : Sequence[Line]
        The page's header lines, whose page and file the findings name.
    period : Period
        The edition's month.
    notes : Sequence[EditionNote]
        The notes of the edition for this table. A HEADER_MISPRINT note whose `printed` is the
        year on the page and whose `value` is the right one excuses it, on the note's page or, for
        a note with no page, on each. A note names no column, so it excuses each one that prints
        that year in place of that other.

    Returns
    -------
    tuple[tuple[Finding, ...], frozenset[str]]
        A BLOCK ``heading_mismatch`` for each column that prints another year or none and that no
        note excuses, with the subject ``"<doc sha8>:<column>"``, and the ids of the notes that
        excused one.
    """
    fiscal = fiscal_year_of(period.end)
    month = fiscal if period.end >= _FISCAL_MONTHS_FROM else period.end.year
    captions = dict(binding.captions)
    findings: list[Finding] = []
    used: set[str] = set()
    for column, back in _YEARS_BACK:
        if column not in captions:
            continue
        expected = str((month if column.startswith("month") else fiscal) - back)
        years = _PRINTED_YEAR.findall(captions[column])
        printed = years[-1] if years else ""
        if printed.replace(",", "") == expected:
            continue
        page, doc = header[0].page, header[0].words[0].ref.doc_sha256
        excuses = {
            note.id
            for note in notes
            if note.kind is NoteKind.HEADER_MISPRINT
            and note.page in (None, page)
            and (note.printed, note.value) == (printed, expected)
        }
        used |= excuses
        if not excuses:
            message = f"the caption over {column} is {captions[column]!r}, not of {expected}"
            findings.append(_block("heading_mismatch", f"{doc[:8]}:{column}", message, page, doc))
    return tuple(findings), frozenset(used)


def money_measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of either table's era in one edition.

    The budget is the adopted one and the current estimate a projection of the year. A June close
    prints the year to date in cash, the accruals of the year, and the two together. `remaining`
    and `pct` read the revised budget where the edition prints one, else the budget (MSCH-Q32).
    Each derived column is published under the period of the month or the year to date it reads.

    Raises
    ------
    KeyError
        When the era declares a column that neither table prints.
    """
    base = "revised_budget" if "revised_budget" in scope.printed else "budget"
    meanings = dict(_MEANINGS) | {
        "remaining": Derived(How.DIFFERENCE, (base, "fytd"), dated_by="fytd"),
        "pct": Derived(How.RATIO, ("fytd", base), dated_by="fytd"),
    }
    return MeasureSet(
        tuple(
            MeasureSpec(
                column.name,
                meanings[column.name],
                "percent" if column.name == "pct" else "USD",
                Decimal(1),
                Basis.FLOW,
            )
            for column in era.columns
        )
    )


def _printed_once(words: Sequence[Word]) -> list[Word]:
    """Return the words of a line without its second copies, its pieces and its joined labels."""
    once = [word for word in words if not any(_is_copy(word, other) for other in words)]
    kept: list[Word] = []
    under: list[Word] = []
    for word in once:
        copy = _split_copy(word, once)
        if copy and (spaced := _spaced(word, copy)):
            kept.append(spaced)
            under.extend(copy)
        elif not copy and not _is_piece(word, once):
            kept.append(word)
    return [word for word in kept if word not in under]


def _covers(over: Word, under: Word) -> bool:
    """Return whether a word's box holds nine tenths of another's."""
    a, b = over.box, under.box
    width = min(a.x1, b.x1) - max(a.x0, b.x0)
    height = min(a.bottom, b.bottom) - max(a.top, b.top)
    return width > 0 and height > 0 and width * height >= 0.9 * (b.x1 - b.x0) * (b.bottom - b.top)


def _is_copy(word: Word, other: Word) -> bool:
    """Return whether a word is the one to drop of two that print the same glyphs in one place."""

    def glyphs(of: Word) -> str:
        return of.text.replace(",", "").replace(".", "")

    return (
        glyphs(word) == glyphs(other)
        and (-len(other.text), other.ref) < (-len(word.text), word.ref)
        and _covers(other, word)
        and _covers(word, other)
    )


def _is_piece(word: Word, words: Sequence[Word]) -> bool:
    """Return whether a word is a part of a number that is printed whole over it."""
    return any(
        word.text in other.text
        and word.ref != other.ref
        and any(glyph.isdigit() for glyph in other.text)
        and _covers(other, word)
        for other in words
    )


def _split_copy(word: Word, words: Sequence[Word]) -> list[Word]:
    """Return the words under a joined label that print it with its spaces, or none.

    Only letters count, since a joined label may print a mark that its copy lacks (`_spaced`). So a
    number has no such copy.
    """

    def letters(of: Sequence[Word]) -> str:
        return "".join(glyph for each in of for glyph in each.text if glyph.isalpha())

    under = [other for other in words if other.ref != word.ref and _covers(word, other)]
    return under if len(under) > 1 and letters([word]) == letters(under) != "" else []


def _spaced(label: Word, copy: Sequence[Word]) -> Word | None:
    """Return a joined label with its copy's spaces, or None when it prints no mark of its own.

    January 2017 paints ALLOTHERLOCALNON-TAXES over ALL OTHER LOCAL NON TAXES, so the joined label
    alone prints the hyphen, where its copy prints a space (MCITY-Q18).
    """
    text, rest = "", label.text
    for word in copy:
        mark, _, rest = rest.partition(word.text)
        text += (mark or " ") + word.text
    text = (text + rest).strip()
    has_marks = text.replace(" ", "") == label.text != "".join(word.text for word in copy)
    return replace(label, text=text) if has_marks else None


def _lifted(raw: RawRow) -> RawRow:
    kept: list[tuple[str, tuple[Word, ...]]] = []
    lifted: list[Word] = []
    for name, words in raw.cells:
        values = tuple(word for word in words if has_values(Line(raw.page, (word,), word.box)))
        lifted.extend(word for word in words if word not in values)
        kept.append((name, values))
    marks = tuple(word for word in raw.stray if word.text.startswith("*"))
    lifted.extend(marks)
    if not lifted:
        return raw
    label = replace(raw, cells=tuple((name, ()) for name, _ in raw.cells), stray=())
    stray = tuple(word for word in raw.stray if word not in marks)
    rest = replace(raw, prefix=(), label_words=tuple(lifted), cells=tuple(kept), stray=stray)
    return join_rows(label, rest)


def _is_amounts_alone(raw: RawRow) -> bool:
    return raw.has_values() and not raw.label_words


def _is_blank_where(row: RawRow, line: RawRow) -> bool:
    """Return whether a labeled row with a value is blank in each column that a line fills."""
    return (
        row.page == line.page
        and bool(row.label_words)
        and row.has_values()
        and not any(
            own and other for (_, own), (_, other) in zip(row.cells, line.cells, strict=True)
        )
    )


def _block(code: str, subject: str, message: str, page: int, doc: Sha256) -> Finding:
    return Finding(Severity.BLOCK, code, subject, message, page, doc)
