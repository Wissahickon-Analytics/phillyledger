"""Records about an edition's file, such as a note on what it prints.

Step 5 builds `TablePages`, `declared_run` and `illegible_pages`, which the parsers call, and
step 7 `blank_cells`. Each kind of record joins `RecordsFile` and `EditionRecords` with its
loader, at the step that writes the first record of the kind (design section 2.2). Step 7
starts with `WordSourcePlan`, then `TablePages` joins with the turn of a scan's pages, and
notes and readings join for the scans' cells, and corrections for FY2008 Q2's (decision 36).
Untested readings join for the cash cells of FY2008 Q1 and Q2 (decision 51), and panel readings for
the cells that the panel rule decides (decision 52). `reread_headers` joins for four headings of
FY2008 Q2 that OCR misread, and `unread_places` for the shaded rows of FY2008 Q1 that OCR read no
word of. `GlyphNames` joins for the fonts of FY2027 Q1 that do not say which characters they draw,
`DashRuleRecord` for the dashes of the monthly collections, and `ExpectedTables` for the statements
of the supplemental reports.
The acknowledgments of a dataset's gate are kept apart, one `AcksFile` for each file of
``data/acks``, since no parse reads them.
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import IntEnum, StrEnum
from re import compile
from typing import assert_never

from checkedtables.cells import Blank
from checkedtables.checks.acks import Acknowledgment
from checkedtables.kinds import Density, SourceKind
from checkedtables.labels import Label
from checkedtables.lex import split_numeric_runs
from checkedtables.lines import Line, PageLines
from checkedtables.pages import BodyRule, PageRun, slice_body
from checkedtables.pipeline import CutPage
from checkedtables.records import (
    CellReading,
    CorrectedReading,
    DashRule,
    PanelReading,
    ReviewedReading,
    UntestedReading,
)
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.table import Finding, Row, RowKey, RowKind, Severity, Table
from checkedtables.words import Document, Page, Word
from datadesk.core.domain import Period

_CUTOFF_MONTH = compile(r"(\d{4})-(0[1-9]|1[0-2])")


def _names_a_month(value: str) -> bool:
    """Return whether a CUTOFF value is ``YYYY-MM`` of a month whose last day a date can hold.

    Year 0 and December of 9999 fit the pattern, and `scope_for` could not date either
    (follow-up 1 of pull request 111).
    """
    if (found := _CUTOFF_MONTH.fullmatch(value)) is None:
        return False
    year, month = int(found.group(1)), int(found.group(2))
    return year >= 1 and (year, month) != (9999, 12)


class NoteKind(StrEnum):
    """What an edition note says about its file.

    Attributes
    ----------
    PRINTED_PERIOD
        The file prints another period than the listing gave its edition.
    CUTOFF
        The last month of actual figures differs from the quarter's default.
    HEADER_MISPRINT
        A caption prints a wrong year.
    DROP_LINE
        One printed line is debris to drop.
    HEADER_ILLEGIBLE
        A scanned header cannot be read, so the page binds its columns by lane order.
    HEADER_MISREAD
        OCR misread words of a scanned header. Its `printed` is a run of words of one header
        line as OCR read them, and its `value` the same count of words as the page prints them,
        which another page of the table's run must print in its header (`reread_headers`).
    BLANK_CELL
        A value cell prints no word, and a person saw on the page that it is blank. Its
        `printed` is the row's label as printed less its line number, its `value` the
        column's name, and its `row` the row's key where the page prints the label on more
        than one row of the table.
    LABEL_UNREAD
        OCR read no word of a row's label on a scanned page. Its `value` is the label as the
        page prints it, its `box` the label's place, its `row` the key of the row that prints
        it, and its `printed` is empty, since OCR read nothing there (`unread_places`).
    """

    PRINTED_PERIOD = "printed_period"
    CUTOFF = "cutoff"
    HEADER_MISPRINT = "header_misprint"
    DROP_LINE = "drop_line"
    HEADER_ILLEGIBLE = "header_illegible"
    HEADER_MISREAD = "header_misread"
    BLANK_CELL = "blank_cell"
    LABEL_UNREAD = "label_unread"


@dataclass(frozen=True, slots=True)
class EditionNote:
    """A person's note on what one file prints, with the words it is about and why.

    Attributes
    ----------
    doc_sha256
        The `Sha256` of the file the note is about.
    table
        The name of the table the note is about. Only a parse of that table reads it, and only
        the gate of that table's dataset counts it as used or unused.
    page
        The 1-based page the note is about, or None for no one page.
    printed
        The exact printed words the note is about, which the page must print. Empty in a
        LABEL_UNREAD note, for which no page is searched.
    value
        What the note says the words mean. A PRINTED_PERIOD note gives the printed period's
        end in ISO form, such as "2014-03-31", and a CUTOFF note the last month of actual
        figures as ``YYYY-MM``, such as "2008-05" for `Actual thru May 2008`.
    row
        The key of the one row a BLANK_CELL note is about, which `blank_cells` needs when the
        page prints the note's label on more than one row of the table, or None. Of a
        LABEL_UNREAD note, the key of the row that prints its label. A note of another kind
        names no row.
    box
        The place on the page of a LABEL_UNREAD note's label, in points. A note of another kind
        names no box.

    Raises
    ------
    ValueError
        When a note of another kind than BLANK_CELL and LABEL_UNREAD names a row, a note of
        another kind than LABEL_UNREAD names a box, a LABEL_UNREAD note lacks its row or its box
        or has a `printed`, a CUTOFF note's value is no month as ``YYYY-MM`` (F076), or a
        HEADER_MISREAD note's value has another count of words than its `printed`.
    """

    id: str
    kind: NoteKind
    doc_sha256: Sha256
    table: str
    page: int | None
    printed: str
    value: str
    reason: str
    row: RowKey | None = None
    box: Box | None = None

    def __post_init__(self) -> None:
        """Refuse a row, a box, a month or a count of words that the note's kind does not take."""
        unread = self.kind is NoteKind.LABEL_UNREAD
        if self.row is not None and not unread and self.kind is not NoteKind.BLANK_CELL:
            raise ValueError(f"the {self.kind} note {self.id} names a row")
        if self.box is not None and not unread:
            raise ValueError(f"the {self.kind} note {self.id} names a box")
        if unread and (self.printed or self.row is None or self.box is None):
            raise ValueError(f"the label note {self.id} needs a row, a box and no printed words")
        if self.kind is NoteKind.CUTOFF and not _names_a_month(self.value):
            raise ValueError(f"the cutoff note {self.id} names no month as YYYY-MM: {self.value!r}")
        misread = self.kind is NoteKind.HEADER_MISREAD
        if misread and self.printed.count(" ") != self.value.count(" "):
            raise ValueError(
                f"the header note {self.id} gives another count of words than it reads"
            )


class Turn(IntEnum):
    """The clockwise turn, in degrees, that sets a page with no glyph upright.

    It is counted from the page as pdfium draws it with the file's ``/Rotate`` applied, so the
    page's frame is ``/Rotate`` plus the turn, modulo 360. A person reads it from the rendered
    page, since a scan has no glyph whose matrix could say it (docs/plans/step-07.md, fact 18).
    """

    NONE = 0
    QUARTER = 90
    HALF = 180
    THREE_QUARTERS = 270


class Renderer(StrEnum):
    """The library that drew a scan's pages for the Textract call whose words they take.

    ``datadesk ocr --spend`` draws with pdfium. The old repo drew with PyMuPDF, and a page it paid
    for takes that response, imported and not asked for again (docs/plans/step-11.md, fact 4).
    """

    PDFIUM = "pdfium"
    PYMUPDF = "pymupdf"


@dataclass(frozen=True, slots=True)
class TablePages:
    """A person's record of the pages that hold a table in one file, which code cannot find.

    It is for an older report, above all a scan, whose header band holds no text that
    `find_runs` can read (design section 2.2, decision 1). The parser then takes these pages
    and does not search.

    Attributes
    ----------
    doc_sha256
        The `Sha256` of the file the record is about.
    table
        The table's name, such as "qcmr_positions".
    first, last
        The first and the last page of the table, both included, 1-based in the whole report. The
        table is on every page between them, unless `pages` lists its pages.
    turn
        The `Turn` that sets each of the pages upright, but those that `other_turns` names. Only a
        page with no glyph reads it, since a page with glyphs takes its frame from them.
    reason
        Why code cannot find the pages, such as "scan; no text to find the TABLE P-1 band".
    other_turns
        Each page of the run that lies another way than the rest, with the `Turn` that sets it
        upright, strictly ascending by page. A report may be scanned with a few pages of one table
        on their side, as pages 24, 31 and 34 of the report of March 31, 2007 are.
    pages
        Every page of a table that prints on more than one run, strictly ascending from `first` to
        `last`. The fund summary of FY2011 is on pages 22, 24, 36 and twelve more, and the pages
        between are of another table. Empty for a table on one run.
    render
        The `Renderer` that drew the pages for OCR.

    Raises
    ------
    ValueError
        When `first` is under 1, `last` is before `first`, or a turn is not a `Turn`, when
        `other_turns` names a page that is not the table's, names one twice or out of order, or
        gives one the run's own turn, when `pages` does not climb from `first` to `last`, and when
        a page that PyMuPDF drew has a turn. The old repo drew each page with its ``/Rotate``
        alone, so its response holds no box of a turned page.
    """

    id: str
    doc_sha256: Sha256
    table: str
    first: int
    last: int
    turn: Turn
    reason: str
    other_turns: tuple[tuple[int, Turn], ...] = ()
    pages: tuple[int, ...] = ()
    render: Renderer = Renderer.PDFIUM

    def __post_init__(self) -> None:
        """Refuse pages that are not runs from page 1, and turns that its pages cannot take."""
        if not 1 <= self.first <= self.last:
            raise ValueError(f"{self.id}: pages {self.first} to {self.last} are not a run")
        listed = list(self.numbers)
        ends = listed[0], listed[-1]
        if listed != sorted(set(listed)) or ends != (self.first, self.last):
            raise ValueError(
                f"{self.id}: the pages {listed} are not strictly ascending from {self.first} "
                f"to {self.last}"
            )
        for turn in (self.turn, *(turn for _, turn in self.other_turns)):
            if not isinstance(turn, Turn):
                raise ValueError(f"{self.id}: the turn {turn!r} is not a Turn")
        turned = [page for page, _ in self.other_turns]
        if turned != sorted(set(turned).intersection(listed)):
            raise ValueError(
                f"{self.id}: the pages {turned} of the other turns are not strictly ascending "
                f"pages of the table from {self.first} to {self.last}"
            )
        if self.turn in (turn for _, turn in self.other_turns):
            raise ValueError(f"{self.id}: a page of the other turns takes the run's own turn")
        if self.render is Renderer.PYMUPDF and (self.turn is not Turn.NONE or self.other_turns):
            raise ValueError(f"{self.id}: PyMuPDF drew no page with a turn")

    @property
    def numbers(self) -> tuple[int, ...]:
        """The page numbers of the table, ascending: those that `pages` lists, or its whole run."""
        return self.pages or tuple(range(self.first, self.last + 1))

    def turn_of(self, page: int) -> Turn:
        """Return the turn that sets a page of the table upright, its own or the run's."""
        return dict(self.other_turns).get(page, self.turn)


@dataclass(frozen=True, slots=True)
class WordSourcePlan:
    """A person's record of where the words of one file come from, when not its text layer alone.

    A scan has no text layer, so its words come from OCR (docs/plans/step-07.md, fact 5).

    Attributes
    ----------
    doc_sha256 : Sha256
        The file the record is about.
    pages : tuple[int, ...]
        The 1-based pages the source reads, strictly ascending. Empty means every page.
    source : SourceKind
        The source that reads the pages.
    reason : str
        Why the file's words come from this source, such as "The report is a scan".

    Raises
    ------
    ValueError
        When `id` or `reason` is blank, a page is below 1, or the pages are not strictly
        ascending.
    """

    id: str
    doc_sha256: Sha256
    pages: tuple[int, ...]
    source: SourceKind
    reason: str

    def __post_init__(self) -> None:
        """Refuse a blank id or reason and pages no word job reads."""
        if not self.id.strip():
            raise ValueError("a word source record needs an id")
        if not self.reason.strip():
            raise ValueError(f"{self.id}: a word source record needs a reason")
        if any(page < 1 for page in self.pages):
            raise ValueError(f"{self.id}: a page below 1 in {self.pages}")
        if list(self.pages) != sorted(set(self.pages)):
            raise ValueError(f"{self.id}: pages {self.pages} are not strictly ascending")


@dataclass(frozen=True, slots=True)
class GlyphNames:
    """The characters that the codes of one font of one file draw, as ``datadesk glyphs`` prints it.

    Code writes the record from like files and no person types a name (`propose_names`).

    Attributes
    ----------
    doc_sha256 : Sha256
        The file whose words are read through the names, and no other file's are.
    font : str
        The font's name as the file writes it, subset tag included.
    like : tuple[Sha256, ...]
        The like files that the names come from.
    names : tuple[tuple[int, str], ...]
        Each code with its text, strictly ascending by code. A ligature's text has more than one
        character.
    reason : str
        Why the font needs names, and where they come from.

    Raises
    ------
    ValueError
        When `id` or `reason` is blank, there is no like file or no name, a code is below 0, the
        codes are not strictly ascending, as when one is given twice, or a text is empty or holds
        ``(cid:``, which is how a reader writes a code with no name.
    """

    id: str
    doc_sha256: Sha256
    font: str
    like: tuple[Sha256, ...]
    names: tuple[tuple[int, str], ...]
    reason: str

    def __post_init__(self) -> None:
        """Refuse a blank id or reason, no like file, and names that name no character."""
        if not self.id.strip():
            raise ValueError("a glyph names record needs an id")
        if not self.reason.strip():
            raise ValueError(f"{self.id}: a glyph names record needs a reason")
        if not self.like:
            raise ValueError(f"{self.id}: a glyph names record needs a like file")
        codes = [code for code, _ in self.names]
        if not codes or codes[0] < 0 or codes != sorted(set(codes)):
            raise ValueError(f"{self.id}: the codes are not strictly ascending from 0: {codes}")
        if bad := [code for code, text in self.names if not text or "(cid:" in text]:
            raise ValueError(f"{self.id}: the texts of the codes {bad} name no character")


@dataclass(frozen=True, slots=True)
class DashRuleRecord:
    """A dash rule of one file, as ``[[dash_rule]]`` writes it.

    The kit's `DashRule` names no file, since `CellRecords` holds the rules of one document. A
    records file may name a file that its edition replaced, so each record says which file its
    rule is for.
    """

    doc_sha256: Sha256
    rule: DashRule


@dataclass(frozen=True, slots=True)
class ExpectedTables:
    """A person's list of the statements of one table that one file prints.

    A whole statement can go unread and leave no sum that fails, so the gate holds the parsed tables
    to this list (design section 18.3).

    Attributes
    ----------
    doc_sha256 : Sha256
        The file the list is of.
    table : str
        The table's name, such as "supplemental_revenues".
    instances : tuple[str, ...]
        Each statement that the contents page lists or a page prints, as the `listed_as` of the
        table's entry names it, such as ``"I-D-2 phl_fund_general"``.
    absent : tuple[tuple[str, str], ...]
        Each of `instances` that the contents page lists and no page prints, with the reason that
        the gate lets it go.
    no_total : tuple[tuple[str, str], ...]
        Each of `instances` whose pages print no grand total, with the reason that the gate lets it
        pass without one, as FY2019 page 62 stops at "Total Taxes" (SUPOP-Q83).

    Raises
    ------
    ValueError
        When `instances` names a statement twice, `absent` or `no_total` names one that it lacks or
        gives a blank reason, or both name one.
    """

    id: str
    doc_sha256: Sha256
    table: str
    instances: tuple[str, ...]
    absent: tuple[tuple[str, str], ...] = ()
    no_total: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        """Refuse a statement named twice, and an exception not listed or not explained."""
        if len(set(self.instances)) != len(self.instances):
            raise ValueError(f"{self.id} lists a statement twice")
        for instance, reason in (*self.absent, *self.no_total):
            if instance not in self.instances or not reason.strip():
                raise ValueError(f"{self.id}: {instance!r} needs a reason and a listing")
        if both := dict(self.absent).keys() & dict(self.no_total).keys():
            raise ValueError(f"{self.id}: {min(both)!r} is absent and so prints no total")


@dataclass(frozen=True, slots=True)
class RecordsFile:
    """The records of one file ``data/records/<series>/<stem>.toml``, which names one edition.

    Attributes
    ----------
    stem : str
        The file's stem, which names its edition as `EditionKey.stem` writes it, such as
        "qcmr_2007_12_31".
    word_sources : tuple[WordSourcePlan, ...]
        Its ``[[word_source]]`` tables, in file order.
    table_pages : tuple[TablePages, ...]
        Its ``[[table_pages]]`` tables, in file order.
    notes : tuple[EditionNote, ...]
        Its ``[[note]]`` tables, in file order.
    readings : tuple[CellReading, ...]
        Its ``[[reading]]``, ``[[correction]]``, ``[[untested]]`` and ``[[panel]]`` tables, in file
        order.
    glyph_names : tuple[GlyphNames, ...]
        Its ``[[glyph_names]]`` tables, in file order.
    dash_rules : tuple[DashRuleRecord, ...]
        Its ``[[dash_rule]]`` tables, in file order.
    expected_tables : tuple[ExpectedTables, ...]
        Its ``[[expected_tables]]`` tables, in file order.
    """

    stem: str
    word_sources: tuple[WordSourcePlan, ...]
    table_pages: tuple[TablePages, ...] = ()
    notes: tuple[EditionNote, ...] = ()
    readings: tuple[CellReading, ...] = ()
    glyph_names: tuple[GlyphNames, ...] = ()
    dash_rules: tuple[DashRuleRecord, ...] = ()
    expected_tables: tuple[ExpectedTables, ...] = ()


@dataclass(frozen=True, slots=True)
class RepoRecords:
    """Every records file of the checkout, in path order."""

    files: tuple[RecordsFile, ...]


@dataclass(frozen=True, slots=True)
class AcksFile:
    """The acknowledgments of one file ``data/acks/<dataset>/<stem>.toml``, for one edition.

    Attributes
    ----------
    dataset : str
        The release dataset whose gate matches them, which names the file's folder.
    stem : str
        The file's stem, which names its edition as `EditionKey.stem` writes it, such as
        "qcmr_2010_12_31".
    acknowledgments : tuple[Acknowledgment, ...]
        Its ``[[acknowledgment]]`` tables, in file order.
    """

    dataset: str
    stem: str
    acknowledgments: tuple[Acknowledgment, ...]


@dataclass(frozen=True, slots=True)
class EditionRecords:
    """The records of one file, gathered from every records file, which its parse should use.

    Its readings hold the file's records of cells of every kind, which a parse applies alike.
    """

    word_sources: tuple[WordSourcePlan, ...]
    table_pages: tuple[TablePages, ...] = ()
    notes: tuple[EditionNote, ...] = ()
    readings: tuple[CellReading, ...] = ()
    glyph_names: tuple[GlyphNames, ...] = ()
    dash_rules: tuple[DashRuleRecord, ...] = ()
    expected_tables: tuple[ExpectedTables, ...] = ()

    def of_tables(self, tables: frozenset[str]) -> "EditionRecords":
        """Keep the `TablePages`, notes, readings, dash rules and lists of these tables alone.

        The word sources and the glyph names stay, since each holds for the whole file, which is
        read once for all its tables.
        """
        return EditionRecords(
            self.word_sources,
            tuple(pages for pages in self.table_pages if pages.table in tables),
            tuple(note for note in self.notes if note.table in tables),
            tuple(reading for reading in self.readings if reading.table in tables),
            self.glyph_names,
            tuple(record for record in self.dash_rules if record.rule.table in tables),
            tuple(record for record in self.expected_tables if record.table in tables),
        )


def records_for(records: RepoRecords, sha: Sha256, period: Period) -> EditionRecords:
    """Return the records of the file whose sha is `sha`, from every records file.

    `period` is the edition's, for the records of a period rather than a file, of which no kind
    is loaded yet.
    """
    return EditionRecords(
        tuple(
            plan for file in records.files for plan in file.word_sources if plan.doc_sha256 == sha
        ),
        tuple(
            pages for file in records.files for pages in file.table_pages if pages.doc_sha256 == sha
        ),
        tuple(note for file in records.files for note in file.notes if note.doc_sha256 == sha),
        tuple(
            reading
            for file in records.files
            for reading in file.readings
            if reading.doc_sha256 == sha
        ),
        tuple(
            names for file in records.files for names in file.glyph_names if names.doc_sha256 == sha
        ),
        tuple(
            record
            for file in records.files
            for record in file.dash_rules
            if record.doc_sha256 == sha
        ),
        tuple(
            record
            for file in records.files
            for record in file.expected_tables
            if record.doc_sha256 == sha
        ),
    )


def ocr_source(records: EditionRecords) -> WordSourcePlan | None:
    """Return the word source that sends a scan's declared pages to OCR, or None.

    It is the file's word source of source OCR with no pages named, when a `TablePages` record
    declares some of the file's pages. The plan then reads those pages alone, each from its
    archived OCR envelope (shape 7 of docs/plans/step-07.md). A word source of another form, or
    one with no declared page, changes no word job, so no parse uses it and it stays an
    ``unused_record``.
    """
    if not records.table_pages:
        return None
    return next(
        (plan for plan in records.word_sources if plan.source is SourceKind.OCR and not plan.pages),
        None,
    )


def unused_records(records: EditionRecords, used: frozenset[str]) -> tuple[Finding, ...]:
    """Return a BLOCK unused_record finding for each record whose id is not in `used`.

    A reading of any kind and a dash rule are used when they changed a cell, a note when a parser
    read it, and a list of statements when the gate held tables to it.

    A record passed in and not used blocks, like every record (design section 2.2). The finding
    names the record's file by its whole sha, so it stops that file's gate alone.
    """
    named = (
        *((plan.doc_sha256, plan.id, "word source") for plan in records.word_sources),
        *((pages.doc_sha256, pages.id, "table pages") for pages in records.table_pages),
        *((note.doc_sha256, note.id, "note") for note in records.notes),
        *((reading.doc_sha256, reading.id, _kind(reading)) for reading in records.readings),
        *((names.doc_sha256, names.id, "glyph names") for names in records.glyph_names),
        *((record.doc_sha256, record.rule.id, "dash rule") for record in records.dash_rules),
        *((record.doc_sha256, record.id, "expected tables") for record in records.expected_tables),
    )
    return tuple(
        Finding(
            Severity.BLOCK,
            "unused_record",
            f"{sha[:8]}:{id}",
            f"no parse used the {kind} record {id}",
            None,
            sha,
        )
        for sha, id, kind in named
        if id not in used
    )


def _kind(reading: CellReading) -> str:
    """Name the kind of a cell's record, as its array in the records file names it."""
    match reading:
        case ReviewedReading():
            return "reading"
        case CorrectedReading():
            return "correction"
        case UntestedReading():
            return "untested"
        case PanelReading():
            return "panel"
        case _:
            assert_never(reading)


def declared_run(
    records: Sequence[TablePages], table: str
) -> tuple[PageRun | None, frozenset[str]]:
    """Return the run of pages that a record names for a table, and the record's id.

    Parameters
    ----------
    records : Sequence[TablePages]
        The records of one file.
    table : str
        The table's name.

    Returns
    -------
    tuple[PageRun | None, frozenset[str]]
        The run and the id, for the parser's used set. None and no id when no record names the
        table, so the parser finds the run itself.

    Raises
    ------
    ValueError
        When two records name the table, or its record lists pages that are not one run. The parser
        of such a table reads `TablePages.numbers`.
    """
    match [record for record in records if record.table == table]:
        case []:
            return None, frozenset()
        case [record]:
            if len(record.numbers) != record.last - record.first + 1:
                raise ValueError(f"{record.id} names more than one run of pages of {table}")
            return PageRun(record.first, record.last), frozenset({record.id})
        case found:
            ids = ", ".join(record.id for record in found)
            raise ValueError(f"records {ids} each name the pages of {table}")


def drop_noted_lines(
    lines: Sequence[Line], notes: Sequence[EditionNote], page: int
) -> tuple[tuple[Line, ...], frozenset[str]]:
    """Return a page's lines without those that a DROP_LINE note names, and the ids of the notes.

    A note names the one line of its page whose whole text is the note's `printed`, such as the
    lone ``(359,304,205)`` on page 4 of the City's July 2023 (MCITY-Q29). A note whose text is on
    no line of its page, or on two, drops nothing and stays unused, which blocks.
    """
    texts = [line.text for line in lines]
    dropped = {
        note.id: note.printed
        for note in notes
        if note.kind is NoteKind.DROP_LINE and note.page == page and texts.count(note.printed) == 1
    }
    kept = tuple(line for line in lines if line.text not in dropped.values())
    return kept, frozenset(dropped)


def illegible_pages(
    notes: Sequence[EditionNote], sha: Sha256, run: Sequence[PageLines]
) -> tuple[frozenset[int], frozenset[str]]:
    """Return the pages of a table whose header a person recorded as illegible, and the note ids.

    A HEADER_ILLEGIBLE note names a scanned page whose captions cannot be read, so the parser
    binds that page's columns by lane order (`bind_by_position`). It names a page only when the
    page is in the table's run and a line of it prints the note's `printed` text, so a note on
    a wrong page binds nothing and stays unused (F065, F066). A note on no one page, or with
    no text, names no page.

    Parameters
    ----------
    notes : Sequence[EditionNote]
        The notes, of this file or of others.
    sha : Sha256
        The file.
    run : Sequence[PageLines]
        The pages of the table's run, as the parser cuts them.

    Returns
    -------
    tuple[frozenset[int], frozenset[str]]
        The 1-based pages, and the ids of the notes that name them, for the parser's used set.
    """
    texts = {page.number: [line.text for line in page.lines] for page in run}
    pages = {
        note.id: page
        for note in notes
        if note.kind is NoteKind.HEADER_ILLEGIBLE
        and note.doc_sha256 == sha
        and (page := note.page) in texts
        and note.printed
        and any(note.printed in text for text in texts[page])
    }
    return frozenset(pages.values()), frozenset(pages)


def reread_headers(
    notes: Sequence[EditionNote], sha: Sha256, run: Sequence[PageLines], body: BodyRule
) -> tuple[tuple[PageLines, ...], tuple[Finding, ...], frozenset[str]]:
    """Return a table's pages with each misread header word as the page prints it.

    A HEADER_MISREAD note stands only on a scanned page of the run whose header holds its `printed`
    on one line, once, and only when another page of the run holds its `value` in its header, word
    for word, as OCR read that page. So the report itself proves each note, and no person reads a
    heading. Any other note of the file, and a second note on the same words, changes no word and is
    a BLOCK ``header_note_unproven`` finding. No word below a header changes, so no note changes a
    value.

    Parameters
    ----------
    notes : Sequence[EditionNote]
        The notes, of this file or of others.
    run : Sequence[PageLines]
        The pages of the table's run, before they are cut.
    body : BodyRule
        The table's rule for its body, above which each page's lines are its header.

    Returns
    -------
    tuple[tuple[PageLines, ...], tuple[Finding, ...], frozenset[str]]
        The pages, each word with its own box and confidence, the findings, and the ids of the
        notes read, whether or not they stand.
    """
    headers = {page.number: slice_body(page.lines, body)[0] for page in run}
    scans = {page.number for page in run if page.source is SourceKind.OCR}
    own = [n for n in notes if n.kind is NoteKind.HEADER_MISREAD and n.doc_sha256 == sha]
    texts: dict[WordRef, str] = {}
    findings: list[Finding] = []
    for note in own:
        misread = _printed_in(headers[note.page], note.printed) if note.page in scans else []
        proven = any(
            _printed_in(lines, note.value) for at, lines in headers.items() if at != note.page
        )
        if len(misread) == 1 and proven and texts.keys().isdisjoint(misread[0]):
            texts |= zip(misread[0], note.value.split(" "), strict=True)
            continue
        message = (
            f"no other page prints {note.value!r} in its header, or this is no scanned page whose"
            f" header reads {note.printed!r} once, in words that no other note rereads"
        )
        subject = f"{sha[:8]}:{note.id}"
        findings.append(
            Finding(Severity.BLOCK, "header_note_unproven", subject, message, note.page, sha)
        )
    pages = tuple(
        replace(
            page,
            lines=tuple(
                replace(
                    line,
                    words=tuple(replace(w, text=texts.get(w.ref, w.text)) for w in line.words),
                )
                for line in page.lines
            ),
        )
        for page in run
    )
    return pages, tuple(findings), frozenset(note.id for note in own)


def _printed_in(lines: Sequence[Line], text: str) -> list[tuple[WordRef, ...]]:
    """Return the refs of each run of words of one line that reads `text`, word for word."""
    words = text.split(" ")
    runs = [
        line.words[start : start + len(words)]
        for line in lines
        for start in range(len(line.words) - len(words) + 1)
    ]
    return [tuple(w.ref for w in run) for run in runs if [w.text for w in run] == words]


def unread_places(
    doc: Document, table: str, notes: Sequence[EditionNote], readings: Sequence[CellReading]
) -> tuple[Document, tuple[Finding, ...], frozenset[str]]:
    """Return a file's words with a new one at each place of a table where OCR read none.

    FY2008 Q1 shades seven rows of Table O-2 with a pattern of dots, and OCR read no word of six
    labels and of 50 cells. Each word of a LABEL_UNREAD note's label goes in the note's box, left
    to right. One word with no text goes in the box of each record of the table whose `seen` is
    empty, so its cell names a word and the record is the cell's. Each new word has the next free
    index of its page and an OCR confidence of 0.

    A place stands only on a scanned page, and only when its box, grown by one point, holds the
    middle of no word that OCR read. Any other place adds no word and is a BLOCK
    ``unread_place_unproven`` finding.

    Returns
    -------
    tuple[Document, tuple[Finding, ...], frozenset[str]]
        The words, the findings, and the ids of the notes read, whether or not they stand. A record
        of a cell is used when it changes the cell, so its id is not among them.
    """
    labels = [
        note
        for note in notes
        if note.kind is NoteKind.LABEL_UNREAD
        and (note.doc_sha256, note.table) == (doc.sha256, table)
    ]
    cells = [
        reading
        for reading in readings
        if not reading.seen and (reading.doc_sha256, reading.table) == (doc.sha256, table)
    ]
    placed = [
        *((note.id, note.page, note.box, _label_words(note)) for note in labels),
        *((cell.id, cell.page, cell.box, (("", cell.box),)) for cell in cells),
    ]
    if not placed:
        return doc, (), frozenset()
    pages: list[Page] = []
    stood: set[str] = set()
    for page in doc.pages:
        added: list[Word] = []
        free = 1 + max((word.ref.index for word in page.words), default=-1)
        for id, number, box, words in placed:
            scanned = page.source.kind is SourceKind.OCR and number == page.number
            if not scanned or box is None or _holds_a_word(box, page):
                continue
            stood.add(id)
            for text, at in words:
                ref = WordRef(doc.sha256, page.number, free + len(added))
                added.append(Word(ref, text, at, None, None, 0.0))
        pages.append(replace(page, words=(*page.words, *added)))
    findings = tuple(
        Finding(
            Severity.BLOCK,
            "unread_place_unproven",
            f"{doc.sha256[:8]}:{id}",
            "the record names no scanned page, or OCR read a word in its box",
            number,
            doc.sha256,
        )
        for id, number, _, _ in placed
        if id not in stood
    )
    return replace(doc, pages=tuple(pages)), findings, frozenset(note.id for note in labels)


def _holds_a_word(box: Box, page: Page) -> bool:
    """Return whether a box, grown by one point, holds the middle of a word of a page."""
    return any(
        box.x0 - 1 <= (word.box.x0 + word.box.x1) / 2 <= box.x1 + 1
        and box.top - 1 <= (word.box.top + word.box.bottom) / 2 <= box.bottom + 1
        for word in page.words
    )


def _label_words(note: EditionNote) -> tuple[tuple[str, Box], ...]:
    """Return each word of a label note's label with its part of the note's box, by its letters."""
    if note.box is None:
        return ()
    step = (note.box.x1 - note.box.x0) / max(1, len(note.value))
    placed = []
    at = 0
    for word in note.value.split(" "):
        x0 = note.box.x0 + step * at
        box = Box(x0, note.box.top, x0 + step * len(word), note.box.bottom)
        placed.append((word, box))
        at += len(word) + 1
    return tuple(placed)


def words_of(doc: Document, tables: Sequence[Table]) -> dict[WordRef, Word]:
    """Return each word of a file by its ref, with the parts of each cut word that a table names.

    A cell or a label may name one part of a word that `split_numeric_runs` cut, such as the
    number of ``TAX434,600,417`` (MCITY-Q62), and the file holds the whole word alone. A ref that
    names no word of the file has no entry.
    """
    whole = {word.ref: word for page in doc.pages for word in page.words}
    named = (
        ref
        for table in tables
        for row in table.rows
        for refs in (row.label_words, *(c.words for c in row.cells if not isinstance(c, Blank)))
        for ref in refs
    )
    cut = {replace(ref, child=None) for ref in named if ref.child is not None}
    parts = (split_numeric_runs(whole[ref]) for ref in cut if ref in whole)
    return whole | {part.ref: part for each in parts for part in each}


def misplaced_labels(
    doc: Document, tables: Sequence[Table], notes: Sequence[EditionNote]
) -> tuple[Finding, ...]:
    """Return a BLOCK label_note_unproven finding for each label note that another row's label took.

    The words that `unread_places` put in `doc` for a LABEL_UNREAD note must be the whole label of
    the row that its `row` names, so a label at a wrong place gives no other row a name.
    """
    words = words_of(doc, tables)
    labels = {
        (row.key, tuple((words[ref].text, words[ref].box) for ref in row.label_words))
        for table in tables
        for row in table.rows
    }
    return tuple(
        Finding(
            Severity.BLOCK,
            "label_note_unproven",
            f"{doc.sha256[:8]}:{note.id}",
            f"{note.value!r} is not the whole label of the row {note.row}",
            note.page,
            doc.sha256,
        )
        for note in notes
        if note.kind is NoteKind.LABEL_UNREAD and (note.row, _label_words(note)) not in labels
    )


def lane_box(page: CutPage, row: Row, column: str) -> Box | None:
    """Return the box of a cell from its column's lane across its row's line on the page.

    It needs no word of the cell, so it is where a cell with no word prints. The line is found by
    the row's label, or by its other cells where it prints none, as the agencies' totals of the
    supplemental reports do (SUPOP-Q108). None when the page binds no lane to the column.
    """
    lane = {spec.name: lane for spec, lane in page.binding.columns}[column]
    if lane is None:
        return None
    held = {word for cell in row.cells if not isinstance(cell, Blank) for word in cell.words}
    (raw,) = [
        raw
        for raw in page.raws
        if tuple(word.ref for word in (*raw.prefix, *raw.label_words)) == row.label_words
        and (row.label_words or held <= {word.ref for _, cell in raw.cells for word in cell})
    ]
    line = Box.around(
        word.box
        for word in (*raw.prefix, *raw.label_words, *raw.stray)
        + tuple(word for _, cell in raw.cells for word in cell)
    )
    return Box(lane.x0, line.top, lane.x1, line.bottom)


def blank_cells(
    table: Table,
    notes: Sequence[EditionNote],
    unprinted: frozenset[tuple[RowKey, str]] = frozenset(),
) -> tuple[tuple[Finding, ...], frozenset[str]]:
    """Return a BLOCK blank_cell finding for each value cell that prints no word, unless noted.

    A cell of a printed column with no word may be a number that the words missed, which no
    check sees, since a check that lacks an operand does not fail (68-2). So it stops its
    edition's gate unless a BLANK_CELL note on the table's file names its page, its row's label
    as `label_printed` gives it, and its column. QPOS-Q21: the FY2010 scans print twelve truly
    blank variance cells. A heading row holds no value to add (`RowKind.HEADING`), so its cells
    are never blank cells, and nor is a cell of a column that the table declares sparse, which
    prints a value on some rows alone (fact 12 of ``docs/plans/step-08.md``). `unprinted` names
    the row and column of each other cell that no page of the table prints, such as the count of
    a sales report's Motor Vehicle Sales Tax (BSALES-Q38), and such a cell is no finding.

    A note that names a row excuses that row alone. A note that names none excuses the cell
    only where the page prints the label on one row of the table. Where it prints the label on
    more, as page 73 of the FY2009 Budget in Brief prints "Contrib., Indemnities & Taxes" under
    three departments, the cell stays a finding, so a note never excuses a row it was not
    written for (shape 14 of ``docs/plans/bib-obligation-history.md``).

    Returns
    -------
    tuple[tuple[Finding, ...], frozenset[str]]
        The findings, on each cell's page with the subject ``"<sha8>:<table>:<row key>"``, and
        the ids of the notes that named a blank cell, for the parser's used set.
    """
    noted = {
        (note.page, note.printed, note.value, note.row): note.id
        for note in notes
        if note.kind is NoteKind.BLANK_CELL and note.doc_sha256 == table.doc_sha256
    }
    printed_on = Counter((row.page, label_printed(row.label)) for row in table.rows)
    found: list[Finding] = []
    used: set[str] = set()
    for row in table.rows:
        if row.kind is RowKind.HEADING:
            continue
        for column, cell in zip(table.columns, row.cells, strict=True):
            if not (column.printed and isinstance(cell, Blank)) or column.density is Density.SPARSE:
                continue
            if (row.key, column.name) in unprinted:
                continue
            label = label_printed(row.label)
            times = printed_on[(row.page, label)]
            note = noted.get((row.page, label, column.name, row.key))
            if note is None and times == 1:
                note = noted.get((row.page, label, column.name, None))
            if note is not None:
                used.add(note)
                continue
            subject = f"{table.doc_sha256[:8]}:{table.id}:{row.key}"
            message = f"{column.name} of {label!r} prints no word, and no note says it is blank"
            if times > 1:
                message += (
                    f", and the page prints the label on {times} rows, so its note names its row"
                )
            found.append(
                Finding(Severity.BLOCK, "blank_cell", subject, message, row.page, table.doc_sha256)
            )
    return tuple(found), frozenset(used)


def label_printed(label: Label) -> str:
    """Return a row label's words as printed, marks kept and the line number that leads dropped.

    The two digits of a sideways page number that join a row are its line number, so they are
    not in it (QPOS-Q10).
    """
    if label.line_no is None:
        return label.printed
    return label.printed.removeprefix(label.line_no).lstrip(" ")
