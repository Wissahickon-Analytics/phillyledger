"""What the City and the School District tables of monthly collections share.

Both statements print one row for each tax and total, with one form of columns and the same print
faults. Some pages print a line twice over itself, a label over the number columns, or a cell off
the line of its row. `read_statement` reads either table. Each helper it calls takes one fault away
before the rows are matched. It drops, cuts, moves or spaces a printed word, and changes no glyph.
"""

from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from itertools import takewhile
from re import compile

from checkedtables.assemble import assemble
from checkedtables.columns import Binding, Era, lanes_from_extents
from checkedtables.kinds import Uncaptioned
from checkedtables.lex import split_numeric_runs
from checkedtables.lines import Line, PageLines, group_lines, has_values
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPage, CutPages, Layout, cut_pages
from checkedtables.refs import Sha256
from checkedtables.rows import KeyedRow, RawRow, RowSchema, join_rows, match_rows, stray_findings
from checkedtables.table import Finding, Severity, TableId
from checkedtables.text import normalize_label, parse_label
from checkedtables.words import Document, Page, Word
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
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
from datadesk.core.records import EditionNote, NoteKind, blank_cells, drop_noted_lines
from datadesk.core.vocab import How, Kind, Quantity, Version, Window

# To November 2015 both statements print each row's label on the line above its amounts (MCITY-Q20,
# MSCH-Q30).
STACKED_LABELS = Period(date(2014, 7, 1), date(2015, 11, 30))
_FISCAL_MONTHS_FROM = date(2021, 7, 1)
_PRINTED_YEAR = compile(r"20\d\d|2,0\d\d")
# MSCH-Q49: the text layer of six School reports cuts these words, and the page draws them whole.
_CUT_WORDS = compile(r"\b(D ATE|INCREA SE|Fi nal)\b")
_WELDED_YEAR = compile(r"20\d\d[A-Z]+")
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
_PAIRS = (
    ("month", "month_prior"),
    ("fytd_pre_accrual", "fytd_prior_pre_accrual"),
    ("net_accrual", "net_accrual_prior"),
    ("fytd", "fytd_prior"),
)
_TO_DATE = Stated(Kind.ACTUAL, Window.FISCAL_YTD)
_TO_DATE_PRIOR = Stated(Kind.ACTUAL, Window.FISCAL_YTD, year=-1)
_MEANINGS: tuple[tuple[str, Meaning], ...] = (
    ("prior_year_final", Stated(Kind.ACTUAL, Window.FISCAL_YEAR, year=-1)),
    ("budget", Stated(Kind.BUDGET, Window.FISCAL_YEAR, version=Version.ADOPTED)),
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


def read_statement(
    table: str, eras: tuple[Era, ...], doc: Document, ctx: ParseContext
) -> ParseResult:
    """Read one of the two statements from every page of one report.

    The words of each page are cleaned first: an overprint is dropped, and a label welded to its
    number is cut (MCITY-Q18, MCITY-Q62). A line that a DROP_LINE note names is left out. A page
    with no caption goes on with the page before it (MCITY-Q61). To November 2015 each label is
    joined to the amounts under it (MCITY-Q20, MSCH-Q30), and in every report a cell printed off
    its row's line is joined to its row (MCITY-Q63, MSCH-Q41).

    Returns
    -------
    ParseResult
        `Parsed` with the table, the cut it was assembled from, every finding, sorted, and the
        ids of the records used. The pages of the cut hold the rows as joined, whose lines
        `lane_box` reads for a blank cell. `Failed` when the cut stops or the assembly builds no
        table.
    """
    schema = ctx.schema(table)
    pages: list[PageLines] = []
    used: set[str] = set()
    for page in doc.pages:
        cleaned = split_welds(dedupe_overprint(page))
        lines, dropped = drop_noted_lines(group_lines(cleaned), ctx.notes, page.number)
        pages.append(PageLines(page.number, page.source.kind, lines))
        used |= dropped
    layout = Layout(
        table,
        eras,
        BodyRule(opens_known_row(schema), None, schema.drop),
        lanes=lanes_from_extents,
        uncaptioned=Uncaptioned.CONTINUE,
    )
    cut = cut_pages(layout, pages, ctx.period.end)
    if isinstance(cut, Finding):
        return Failed((cut,))
    cut = whole_captions(cut)
    findings = list(cut.findings)
    for page in cut.pages:
        years, excused = caption_year_findings(page.binding, page.header, ctx.period, ctx.notes)
        findings += years
        used |= excused
    raws = lift_label_words(cut.raws)
    if STACKED_LABELS.holds(ctx.period.end):
        raws = attach_stacked_labels(raws)
    raws = join_displaced_cells(raws)
    matched = match_rows(raws, schema)
    joined = _with_rows(cut, matched.rows)
    built = assemble(TableId(table), joined, matched.rows, ctx.cell_records)
    findings += (*orphan_findings(raws), *stray_findings(raws), *matched.findings, *built.findings)
    if built.table is None:
        return Failed(tuple(sorted(findings)))
    blanks, noted = blank_cells(built.table, ctx.notes)
    return Parsed(
        (built.table,), (joined,), tuple(sorted((*findings, *blanks))), built.used | used | noted
    )


def dedupe_overprint(page: Page) -> Page:
    """Drop each word that a page prints a second time over itself (MCITY-Q18).

    Three shapes are dropped, each only where one word covers nine tenths of the other's box. Of
    two words that differ in commas, points and colons alone, as ``134.09%`` over ``13409%`` or
    ``TAX:`` over ``TAX`` (MSCH-Q25), the longer stays, and of two equal words the first. A piece
    with no letter is dropped, as the ``(`` and the ``,`` over ``(595,089)``. A label painted
    without its spaces is dropped, as PICAWAGETAX over PICA, WAGE and TAX. One that alone prints a
    hyphen or another mark stays in place of the words under it, and takes their spaces
    (`_spaced`).
    """
    kept = {word.ref: word for line in group_lines(page) for word in _printed_once(line.words)}
    return replace(page, words=tuple(kept[word.ref] for word in page.words if word.ref in kept))


def split_welds(page: Page) -> Page:
    """Cut each word that joins two cells, as ``TAX434,600,417`` or ``6,962,27288.46%``.

    The City's January 2016 joins a label to its number on page 2 (MCITY-Q62), and three School
    pages do too (MSCH-Q40). May and June 2017 of the School join two numbers (MSCH-Q49). Each part
    is a child of the word, as `split_numeric_runs` cuts it.
    """
    return replace(
        page, words=tuple(part for word in page.words for part in split_numeric_runs(word))
    )


def opens_known_row(schema: RowSchema) -> Callable[[Line], bool]:
    """Return a test for the first body line of a page: one that prints a row's label.

    The label is the words left of the line's first value, whole or as the start of one, since
    page 2 of the City's April 2016 opens with TOTAL WAGE,EARNINGS,AND NET PRO (MCITY-Q21).
    """
    labels = {normalize_label(text) for row in schema.rows for text in row.labels}

    def opens(line: Line) -> bool:
        words = tuple(takewhile(lambda word: not _is_value(line.page, word), line.words))
        printed = parse_label((), words).norm
        return printed != "" and any(label.startswith(printed) for label in labels)

    return opens


def lift_label_words(raws: Sequence[RawRow]) -> tuple[RawRow, ...]:
    """Move the words of a label that runs on over the number columns back to the label.

    A label on a line of its own crosses the first columns, as TOTAL PICA AND CITY WAGE TAX does,
    and page 2 of the City's January 2016 prints a label on both sides of its first number
    (MCITY-Q62). A cell keeps its numbers, dashes and ``N/A``, and a comma or a parenthesis that is
    a piece of a number (MSCH-Q49), and gives the label the rest. The label also takes a word that
    starts with ``*`` and that `cut_line` left stray, as TOTAL TAX REVENUE's does, alone in a number
    lane on page 3 of the City's September 2014.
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

    A dash gives way to a number of the other line, and its word is dropped. Page 4 of the City's
    March 2016 prints a dash and ``652,403`` above HOSPITALITY TAX, whose estimate prints on its own
    line, and page 2 of July 2017 prints ``40905296`` above the dash of PRIOR YEARS. The totals
    under both add up with the number (MCITY-Q63).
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
            rows[upper : lower + 1] = [
                join_rows(
                    _without_dashes_over(rows[upper], rows[lower]),
                    _without_dashes_over(rows[lower], rows[upper]),
                )
            ]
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


def whole_captions(cut: CutPages) -> CutPages:
    """Return the cut with the caption of each column as the page prints it, from its first line.

    The kit starts a caption at the first line that a column's regex matches, so a month and a
    year to date would both be published as ``2027``. Here a caption starts at the line that
    prints NECESSARY, the first under the title, and ends at the line of the years. Two columns
    of years share the heading over them, so August 2026 gives ``MONTH OF AUGUST 2027`` and
    ``FISCAL YEAR TO DATE 2027``. October 2018 prints a date there and no month heading. Each
    word goes to the lane that holds its middle, and one left of every lane, as ``JULY,`` is, to
    the first. A word that the text layer cuts or welds to the next column's is published as the
    page draws it (MSCH-Q49). A page that prints no caption keeps none.
    """
    pages = tuple(
        replace(page, binding=replace(page.binding, captions=_whole_captions(page)))
        if page.binding.captions
        else page
        for page in cut.pages
    )
    return replace(cut, binding=pages[0].binding, pages=pages)


def caption_year_findings(
    binding: Binding, header: Sequence[Line], period: Period, notes: Sequence[EditionNote]
) -> tuple[tuple[Finding, ...], frozenset[str]]:
    """Hold the heading and the year printed over each month and year to date to its column.

    The captions are those of `whole_captions`. A year to date prints FISCAL YEAR TO DATE over its
    years, and no other column does. The two headings share one form of year, so the order of the
    columns alone would pass a page that prints them the other way round.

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
        A BLOCK ``heading_mismatch`` for each column under the heading of another, and for each
        that prints another year or none and that no note excuses, with the subject
        ``"<doc sha8>:<column>"``, and the ids of the notes that excused one.
    """
    fiscal = fiscal_year_of(period.end)
    month = fiscal if period.end >= _FISCAL_MONTHS_FROM else period.end.year
    captions = dict(binding.captions)
    findings: list[Finding] = []
    used: set[str] = set()
    for column, back in _YEARS_BACK:
        if column not in captions:
            continue
        page, doc = header[0].page, header[0].words[0].ref.doc_sha256
        subject = f"{doc[:8]}:{column}"
        if ("YEAR TO DATE" in captions[column]) != column.startswith("fytd"):
            message = f"the heading over {column} is that of {captions[column]!r}"
            findings.append(_block("heading_mismatch", subject, message, page, doc))
        expected = str((month if column.startswith("month") else fiscal) - back)
        years = _PRINTED_YEAR.findall(captions[column])
        printed = years[-1] if years else ""
        if printed.replace(",", "") == expected:
            continue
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
            findings.append(_block("heading_mismatch", subject, message, page, doc))
    return tuple(findings), frozenset(used)


def budget_columns(end: date) -> tuple[str, ...]:
    """Return the columns that `remaining` and `pct` read, where the first one printed counts.

    They read the revised budget, else the estimate of the year, else the budget (MCITY-Q26,
    MSCH-Q32). The estimate is that of March, so one printed from July to December is of the year
    before, and no row reads it: the City's August 2016 captions it "March 2016" (MCITY-Q14).
    """
    estimate = () if end.month >= _FISCAL_MONTHS_FROM.month else ("current_estimate",)
    return ("revised_budget", *estimate, "budget")


def money_measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of either table's era in one edition.

    The budget is the adopted one and the current estimate a projection of its year, which is the
    year before in a report of July to December. A June close prints the year to date in cash, the
    accruals of the year, and the two together. `remaining` and `pct` read the first column of
    `budget_columns` that the edition prints. Each derived column is published under the period of
    the month or the year to date it reads.

    Raises
    ------
    KeyError
        When the era declares a column that neither table prints.
    """
    bases = budget_columns(scope.edition.period.end)
    base = next((column for column in bases if column in scope.printed), "budget")
    estimated = 0 if "current_estimate" in bases else -1
    meanings = dict(_MEANINGS) | {
        "current_estimate": Stated(Kind.PROJECTION, Window.FISCAL_YEAR, year=estimated),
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


def _whole_captions(page: CutPage) -> tuple[tuple[str, str], ...]:
    """Return the caption of each bound column of a page that prints captions."""
    lanes = {spec.name: lane for spec, lane in page.binding.columns if lane is not None}

    def column_under(word: Word) -> str:
        middle = (word.box.x0 + word.box.x1) / 2
        after = (name for name, lane in reversed(lanes.items()) if lane.x0 < middle)
        return next(after, next(iter(lanes)))

    def over(columns: Sequence[str], printed: Sequence[Sequence[Word]]) -> list[str]:
        return [word.text for line in printed for word in line if column_under(word) in columns]

    first = next(at for at, line in enumerate(page.header) if "NECESSARY" in line.text)
    lines = [
        [part for word in line.words for part in _cut_after_year(word)]
        for line in page.header[first:]
    ]
    dated = (
        at
        for at, line in enumerate(lines)
        if any(map(_PRINTED_YEAR.fullmatch, over(("fytd",), (line,))))
    )
    years = max(dated, default=0)
    captions: list[tuple[str, str]] = []
    for name in lanes:
        together = next((pair for pair in _PAIRS if name in pair), (name,))
        words = (*over(together, lines[:years]), *over((name,), (lines[years],)))
        whole = _CUT_WORDS.sub(lambda cut: cut[0].replace(" ", ""), " ".join(words))
        captions.append((name, whole))
    return tuple(captions)


def _cut_after_year(word: Word) -> tuple[Word, ...]:
    """Cut the year that ends one column's caption off the word of the next column welded to it.

    May 2016 and May 2017 of the School print ``2015BUDGET`` and ``2016BUDGET`` (MSCH-Q49). Each
    part takes the share of the box that its characters do.
    """
    if _WELDED_YEAR.fullmatch(word.text) is None:
        return (word,)
    cut = word.box.x0 + (word.box.x1 - word.box.x0) * 4 / len(word.text)
    return (
        replace(word, text=word.text[:4], box=replace(word.box, x1=cut)),
        replace(word, text=word.text[4:], box=replace(word.box, x0=cut)),
    )


def _with_rows(cut: CutPages, rows: Sequence[KeyedRow]) -> CutPages:
    """Return a cut whose pages hold the matched rows, two lines joined in one among them."""
    return replace(
        cut,
        pages=tuple(
            replace(page, raws=tuple(row.raw for row in rows if row.raw.page == page.number))
            for page in cut.pages
        ),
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
        return of.text.replace(",", "").replace(".", "").replace(":", "")

    return (
        glyphs(word) == glyphs(other)
        and (-len(other.text), other.ref) < (-len(word.text), word.ref)
        and _covers(other, word)
    )


def _is_piece(word: Word, words: Sequence[Word]) -> bool:
    """Return whether a word is a part, with no letter, of a word that is printed whole over it."""
    return not any(glyph.isalpha() for glyph in word.text) and any(
        word.text in other.text and word.ref != other.ref and _covers(other, word)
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


def _is_value(page: int, word: Word) -> bool:
    return has_values(Line(page, (word,), word.box))


def _lifted(raw: RawRow) -> RawRow:
    kept: list[tuple[str, tuple[Word, ...]]] = []
    lifted: list[Word] = []
    for name, words in raw.cells:
        values = tuple(
            word for word in words if _is_value(raw.page, word) or not word.text.strip("(),.%")
        )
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
    """Return whether a labeled row with a value prints nothing against a line of amounts."""
    return (
        row.page == line.page
        and bool(row.label_words)
        and row.has_values()
        and not any(
            own and other and not (_yields(own, other) or _yields(other, own))
            for (_, own), (_, other) in zip(row.cells, line.cells, strict=True)
        )
    )


def _yields(words: Sequence[Word], other: Sequence[Word]) -> bool:
    """Return whether a cell prints a dash alone where the other line prints a number."""
    return [word.text for word in words] == ["-"] and any(
        glyph.isdigit() for word in other for glyph in word.text
    )


def _without_dashes_over(row: RawRow, other: RawRow) -> RawRow:
    cells = zip(row.cells, other.cells, strict=True)
    return replace(
        row,
        cells=tuple((name, () if _yields(own, over) else own) for (name, own), (_, over) in cells),
    )


def _block(code: str, subject: str, message: str, page: int, doc: Sha256) -> Finding:
    return Finding(Severity.BLOCK, code, subject, message, page, doc)
