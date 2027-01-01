"""The cells the panel reads: the ones the rule must decide, and the ones that score it.

Design section 16.6, clauses 1 and 8, as docs/plans/panel-readings.md settles them. The rule's
cells come in pinned batches, each drawn from the checkout as it stood before the batch
(docs/plans/panel-fy2008.md, shape 2). This module also picks the clear words of a page, which show
a reader the page's font and give the classifier its known digits. None of them is a word of a cell
that the panel reads.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from enum import StrEnum
from itertools import product
from types import MappingProxyType

from checkedtables.cells import Amount, Cell, Reading, Unreadable
from checkedtables.checks.acks import Acknowledgment
from checkedtables.columns import ColumnSpec
from checkedtables.kinds import Grade, SourceKind, UnreadableReason
from checkedtables.pipeline import CutPages
from checkedtables.records import CellReading, PanelReading, ReviewedReading
from checkedtables.refs import Box, Sha256
from checkedtables.table import Column, Row, RowKey, Table
from checkedtables.words import Page, Word
from datadesk.core.catalog import DatasetSpec
from datadesk.core.checks.run import CheckedEdition, check_all, unpinned_cells
from datadesk.core.context import Parsed, ParsedDocument, RepoSnapshot
from datadesk.core.domain import ArchiveIndex, DocumentVersion
from datadesk.core.ocr import OcrPage, ocr_pages
from datadesk.core.panel.reads import (
    RUNS,
    Batch,
    Call,
    CellName,
    PanelCell,
    Reader,
    plan_batches,
)
from datadesk.core.records import (
    EditionNote,
    NoteKind,
    RecordsFile,
    RepoRecords,
    Turn,
    lane_box,
    records_for,
)
from datadesk.core.release.proof import CellAt
from datadesk.core.tables.catalog import entry

CLEAR = 99
SHOWN_DIGITS = "035689"
CHECKED_BY = "datadesk panel sums"
PANEL_READINGS = MappingProxyType(
    {
        Grade.PROVEN: Reading.PANEL_PROVEN,
        Grade.AGREED: Reading.PANEL_AGREED,
        Grade.UNCERTAIN: Reading.PANEL_UNCERTAIN,
    }
)


class Stratum(StrEnum):
    """Which group of proven cells a score cell was drawn from, as fact 2 of the plan tells them.

    Attributes
    ----------
    MISREAD
        OCR misread the cell, its record is a correction, and an exact sum reads it.
    NUMBER_FY2008, NUMBER_LATER
        A number of two or more digits with no correction, which OCR read under the floor or
        whose value a record gives, in the reports of FY2008 Q1 and Q2 or in a later one.
    DIGIT_FY2008, DIGIT_LATER
        The same for a number of one digit.
    """

    MISREAD = "misread"
    NUMBER_FY2008 = "number_fy2008"
    NUMBER_LATER = "number_later"
    DIGIT_FY2008 = "digit_fy2008"
    DIGIT_LATER = "digit_later"


class Half(StrEnum):
    """Whether a score cell helps to set the thresholds of the rule or scores the rule."""

    SET = "set"
    SCORE = "score"


@dataclass(frozen=True, slots=True)
class ScoreCell:
    """One line of ``score_cells.tsv``: a cell whose digits an exact sum proves.

    Attributes
    ----------
    edition : str
        The id of the edition whose file holds the cell.
    value : Decimal
        The number that the sum proves. No reader and no image is given it.
    other_reports : tuple[tuple[str, Decimal], ...]
        Each other edition that prints the figure in sure words, with the number it prints.
    """

    stratum: Stratum
    half: Half
    edition: str
    cell: PanelCell
    value: Decimal
    other_reports: tuple[tuple[str, Decimal], ...]


_READ_AGAIN = CellName(
    Sha256("27abb15278d16ba05605d62eb6b14f8e38646d6039382f6b9b9b8382938f1182"),
    "qcmr_obligations",
    "dept=phl_dept_l_and_i_zoning_board_of_adjustment",
    "ytd_actual",
)
_BUILDS_RECORD = ReviewedReading(
    "qcmr_2007_12_31_o2_l_and_i_zoning_board_of_adjustment_ytd_actual",
    _READ_AGAIN.doc_sha256,
    "qcmr_obligations",
    21,
    Box(345.06, 473.81, 367.25, 479.94),
    SourceKind.OCR,
    "167,440",
    "167,440",
    "The crop prints 167,440, as Textract read.",
)
_TOLD_OF = frozenset(
    {
        _READ_AGAIN,
        replace(_READ_AGAIN, row_key="dept=phl_dept_district_attorney"),
        replace(_READ_AGAIN, row_key="dept=phl_dept_records"),
        CellName(
            _READ_AGAIN.doc_sha256,
            "qcmr_personal_services",
            "metric=class_100|section=phl_dept_city_council",
            "ytd_actual",
        ),
        CellName(
            _READ_AGAIN.doc_sha256,
            "qcmr_personal_services",
            "metric=positions|section=phl_dept_l_and_i_zoning_board_of_adjustment",
            "projection",
        ),
    }
)
_DECIDED_WITH = MappingProxyType({3: 2, 5: 4, 7: 6})
_UNREAD_FROM = MappingProxyType(
    {Sha256("7b7bae79629090785261508bdbb8fc931e6b78da077d63595a18606b1b6ba6a2"): 4}
)
_ARCHIVED_FROM = MappingProxyType(
    {
        Sha256("0982cbda9888f79abd22049590eef307fa39cba8606cfe710a9cfeee55e559ab"): 4,
        Sha256("da8242369d9c68f3854958837354b807911ba735b633e0431f80b07e044a7ba5"): 4,
        Sha256("b46ca89db76f9d2f75bd084556cc228dcc165fa666b1e4d0a9ee3450869534cb"): 6,
        Sha256("05696ad2acd46fb37021a054f4005c7de2fbeb3f8f9901b5f3002f8ed1ca3d20"): 6,
        Sha256("6dc2cb07ff082ad9aa91615a9688f150c804dbd63728671916e69aba0773bad0"): 8,
    }
)
_DECLARED_FROM = MappingProxyType({"bib_fund_summary": 9, "bib_revenue_schedule": 9})


class BatchKind(StrEnum):
    """Why a batch holds a cell.

    Attributes
    ----------
    RULE
        A cell that clause 1 of section 16.6 names (`rule_cells`).
    DOUBTED
        A sure number with no record that something else on paper contradicts: a ``BLOCK`` sum that
        fails with it and reads no rule cell, or another report, when one prints the figure in sure
        words and none prints it the same. A tax of wage by industry is not one for another report's
        number, since later reports restate it (WAGE-Q47). The fund statements of the Budget in
        Brief have none, since two blind reads hold the numbers of their failing sums and the next
        book restates a budget (docs/deviations/step-11.md). From the fourth batch on, a sure number
        of a cash table in whose word OCR read no decimal point is one too, since OCR drops the
        point of some numbers (QCASH-Q21).
        In the third batch it is a number that the check of the sums reads otherwise, or one that
        `is_told_of` names.
    FREED
        A number under the floor whose one proof reads a doubted number, so it has none when that
        number is blank, and may have none once the panel decides that number.
    """

    RULE = "rule"
    DOUBTED = "doubted"
    FREED = "freed"


@dataclass(frozen=True, slots=True)
class BatchCell:
    """One line of ``batch_cells.tsv``: a cell of a batch, fixed before any reader reads it.

    A batch here is all the cells of one piece of work. The `Batch` of `reads` is the cells of one
    call.

    Attributes
    ----------
    batch : int
        The number of the batch, from 1.
    before : str or None
        The id of the record that the cell had when the batch was drawn, or None when it had none.
        It is a null reading of each cell but the one of `is_read_again`.
    other_reports : tuple[tuple[str, Decimal], ...]
        Each other edition that prints the figure in sure words, with the number it prints.
    """

    batch: int
    kind: BatchKind
    cell: PanelCell
    before: str | None
    other_reports: tuple[tuple[str, Decimal], ...]


type PageAt = tuple[Sha256, int]


@dataclass(frozen=True, slots=True)
class PanelScans:
    """What the archived scans give the panel, from one parse and check of each.

    Attributes
    ----------
    rule : tuple[PanelCell, ...]
        Every cell that the rule must give a value, one of a held edition too.
    clear : Mapping[PageAt, tuple[Word, ...]]
        The clear words of each page with a table, with none of a rule cell or of a cell read.
    turns : Mapping[PageAt, Turn]
        The turn that sets each page with a table upright.
    """

    rule: tuple[PanelCell, ...]
    clear: Mapping[PageAt, tuple[Word, ...]]
    turns: Mapping[PageAt, Turn]


def scanned_pages(repo: RepoSnapshot, version: DocumentVersion) -> tuple[OcrPage, ...]:
    """Return each page of a file that OCR reads, which is none for a file with its own text."""
    return ocr_pages(records_for(repo.records, version.sha256, version.edition.period))


def panel_scans(
    parsed: Sequence[ParsedDocument], repo: RepoSnapshot, read: frozenset[CellName]
) -> PanelScans:
    """Check the parsed scans against the whole checkout, and find what the panel needs in them.

    `read` names the score cells and the cells of the batch at hand. No clear word is one of them.
    """
    every = [
        cell
        for edition in check_all(parsed, repo)
        for cell in rule_cells(edition, repo.catalog.dataset(edition.dataset))
    ]
    clear: dict[PageAt, list[Word]] = {}
    for word in clear_words(parsed, read.union(cell.name for cell in every)):
        clear.setdefault((word.ref.doc_sha256, word.ref.page), []).append(word)
    turns = {
        (page.doc_sha256, page.number): page.turn
        for version in repo.index.versions
        for page in scanned_pages(repo, version)
    }
    shown = {at: tuple(words) for at, words in clear.items()}
    return PanelScans(tuple(every), shown, turns)


def is_read_again(cell: CellName, record: CellReading) -> bool:
    """Return whether the panel reads a cell though a record gives it a value, as one cell is.

    A build recorded 167,440 in it as Textract read it, and the sums that read it fail. The owner
    said yes to a second read of it by the panel (decision 57). Clause 1 of section 16.6 leaves out
    every other cell with such a record. It leaves out this one too once its record is neither the
    panel's nor the build's in every field, since a person gave it.
    """
    return cell == _READ_AGAIN and (isinstance(record, PanelReading) or record == _BUILDS_RECORD)


def is_told_of(cell: CellName) -> bool:
    """Return whether the third batch holds a number whatever the check of the sums reads.

    Five do. The owner was told that the sums point to five sure numbers as misread, and that the
    panel would read each with no word of the sums (decision 57). The check then read all five as
    held, with the held value beside each, so it alone would send none of them to the panel.
    """
    return cell in _TOLD_OF


def opening_batch(batch: int) -> int:
    """Return the first of the batches that are decided as one with a batch and stand before it.

    The third holds numbers that the second kept as the scan gave them. The two are decided from the
    checkout as it stood before the second, and the third is drawn from it, so deciding both again
    moves no word that a reader of the third was shown. The fifth goes with the fourth so, and the
    seventh with the sixth.
    """
    return _DECIDED_WITH.get(batch, batch)


def before_the_panel(repo: RepoSnapshot, cells: Sequence[BatchCell], batch: int) -> RepoSnapshot:
    """Return the checkout as it stood before a batch, from every line of ``batch_cells.tsv``.

    Each cell of that batch or a later one has the record that its `before` names, and any other
    record of the cell is gone, a null reading that the batch brought included. So is a BLANK_CELL
    note of it, which a build writes once the reads say `blank` (BIB-Q83). A person's record of
    the cell of `is_read_again` stays, since the panel no longer reads it. Gone too are the
    acknowledgments that ``datadesk panel sums`` wrote for a file with such a cell, since it writes
    them from the values of the batch, what the checkout gained after the batch
    (`without_later_additions`), and each reading of a file archived after it.

    A cell that takes its value from a record is no rule cell, and its word is no clear word. So
    from the checkout as it stands, the records of a batch would change what the readers of that
    batch and of each earlier one were shown, the classifier's votes, and the page that the owner
    approved by its sha256. Every panel command and every test that builds one of them starts here.
    """
    undone: dict[PageAt, list[BatchCell]] = {}
    for each in cells:
        if each.batch >= batch:
            undone.setdefault((each.cell.name.doc_sha256, each.cell.page), []).append(each)
    late = _late_files(batch + 1)
    files = tuple(
        _undo(
            replace(file, readings=tuple(r for r in file.readings if r.doc_sha256 not in late)),
            undone,
        )
        for file in repo.records.files
    )
    scans = frozenset(sha for sha, _ in undone)
    acks = tuple(
        replace(file, acknowledgments=kept)
        for file in repo.acks
        if (kept := tuple(ack for ack in file.acknowledgments if not _follows(ack, scans)))
    )
    return without_later_additions(replace(repo, records=RepoRecords(files), acks=acks), batch + 1)


def without_later_additions(repo: RepoSnapshot, batch: int) -> RepoSnapshot:
    """Return the checkout without the places, files and tables that a batch was drawn before.

    An unread place is a LABEL_UNREAD note, or a record that saw no word (`unread_places`). The rows
    that they bind in Table O-2 of FY2008 Q1 give the classifier other known digits of that report
    and the cells of FY2008 Q2 another report that prints their figure. So they are left out of
    `_UNREAD_FROM`'s files for each batch before the one it names, the first drawn with them.

    The four reports of FY2007 print actuals that each other and FY2008 repeat. Their proven cells
    would enter the score's sample, and their numbers the lists of the batches drawn before them.
    The wage report of December 2023 was archived after the seventh batch. So the index leaves out
    each file of `_ARCHIVED_FROM` for each batch before the one it names, the first drawn with the
    file in the archive.

    The five scans of the Budget in Brief were in the archive before the first batch, and their fund
    statements came with the ninth. Six score cells sit in the history of two of the books, and the
    numbers of the statements would join the known digits that vote on them. So the pages and the
    readings of a table of `_DECLARED_FROM` are left out for each batch before the one it names.
    With no page declared, a scan's table gives no cell and no known digit.

    Parameters
    ----------
    batch : int
        The number of the batch. The places of a file, the file or the pages of a table stay when
        the first batch with them is an earlier one.
    """
    late = _late_files(batch)
    undeclared = {table for table, first in _DECLARED_FROM.items() if first >= batch}
    index = ArchiveIndex(tuple(each for each in repo.index.versions if each.sha256 not in late))
    gone = {sha for sha, first in _UNREAD_FROM.items() if first >= batch}
    files = tuple(
        replace(
            file,
            table_pages=tuple(each for each in file.table_pages if each.table not in undeclared),
            notes=tuple(
                note
                for note in file.notes
                if note.kind is not NoteKind.LABEL_UNREAD or note.doc_sha256 not in gone
            ),
            readings=tuple(
                reading
                for reading in file.readings
                if (reading.seen or reading.doc_sha256 not in gone)
                and reading.table not in undeclared
            ),
        )
        for file in repo.records.files
    )
    return replace(repo, index=index, records=RepoRecords(files))


def _late_files(batch: int) -> frozenset[Sha256]:
    """Return the files of `_ARCHIVED_FROM` that a batch or a later one is the first drawn with."""
    return frozenset(sha for sha, first in _ARCHIVED_FROM.items() if first >= batch)


def _follows(ack: Acknowledgment, scans: frozenset[Sha256]) -> bool:
    """Return whether ``datadesk panel sums`` wrote an acknowledgment for one of some scans."""
    return ack.reviewed_by == CHECKED_BY and any(
        expected.key.doc_sha256 in scans for expected in ack.expects
    )


def _undo(file: RecordsFile, undone: Mapping[PageAt, Sequence[BatchCell]]) -> RecordsFile:
    """Return a records file with the first record of each undone cell as it stood before.

    A BLANK_CELL note of such a cell becomes the null reading that stood there, over the cell's box.
    """
    kept: list[CellReading] = []
    stood: set[str] = set()
    for record in file.readings:
        own = undone.get((record.doc_sha256, record.page), ())
        cell = next((each for each in own if record_reads(record, each.cell)), None)
        if cell is None or (
            cell.cell.name == _READ_AGAIN and not is_read_again(_READ_AGAIN, record)
        ):
            kept.append(record)
        elif cell.before is not None and cell.before not in stood:
            kept.append(_unread(record, cell.before, cell.cell.name))
            stood.add(cell.before)
    notes = []
    for note in file.notes:
        own = () if note.page is None else undone.get((note.doc_sha256, note.page), ())
        before = _reading_before(note, own)
        if before is None:
            notes.append(note)
        else:
            kept.append(before)
    return replace(file, notes=tuple(notes), readings=tuple(kept))


def _reading_before(note: EditionNote, own: Sequence[BatchCell]) -> CellReading | None:
    """Return the null reading that a BLANK_CELL note of a batch's cell took the place of."""
    if note.kind is not NoteKind.BLANK_CELL or note.row is None:
        return None
    for each in own:
        name = each.cell.name
        at = (name.table.partition("|")[0], RowKey.parse(name.row_key), name.column)
        if each.before is not None and at == (note.table, note.row, note.value):
            return ReviewedReading(
                each.before,
                note.doc_sha256,
                note.table,
                each.cell.page,
                each.cell.box,
                SourceKind.OCR,
                each.cell.seen,
                None,
                note.reason,
            )
    return None


def _unread(record: CellReading, before: str, cell: CellName) -> CellReading:
    """Return a record as the null reading it was, or the build's record of `is_read_again`."""
    if is_read_again(cell, record):
        return _BUILDS_RECORD
    return ReviewedReading(
        before,
        record.doc_sha256,
        record.table,
        record.page,
        record.box,
        SourceKind.OCR,
        record.seen,
        None,
        record.reason,
    )


def cells_read(
    score: Sequence[PanelCell], cells: Sequence[BatchCell], batch: int
) -> tuple[PanelCell, ...]:
    """Return the cells that a batch asks the readers for.

    They are its own cells, less each one that is a score cell, whose reads serve the batch too.
    The first batch also asked for the score cells, which stand before its own.
    """
    scored = {cell.name for cell in score}
    own = [each.cell for each in cells if each.batch == batch and each.cell.name not in scored]
    return (*score, *own) if batch == 1 else tuple(own)


def calls_of(
    score: Sequence[PanelCell], cells: Sequence[BatchCell], batch: int, run: int
) -> tuple[Batch, ...]:
    """Return the calls that ask one reader for a batch in one run.

    Their numbers go on from the last call of the batch before, so no two batches share a folder
    name or a line of ``runs.tsv``.
    """
    first = 1
    for earlier in range(1, batch):
        first += len(plan_batches(cells_read(score, cells, earlier), run))
    return plan_batches(cells_read(score, cells, batch), run, first)


def last_reads(
    score: Sequence[PanelCell], cells: Sequence[BatchCell], calls: Sequence[Call]
) -> dict[CellName, date]:
    """Return the day of the last read of each cell that the panel has read, a score cell too.

    `calls` holds the lines of ``runs.tsv``. The panel has read a cell when each reader has
    answered for it in each run, so a batch that is drawn and not all read gives no cell.
    """
    taken = {(each.batch, each.run, each.reader): each.read_on for each in calls}
    days: dict[CellName, list[date]] = {
        each.name: [] for each in (*score, *(each.cell for each in cells))
    }
    for run in RUNS:
        for number in sorted({each.batch for each in cells}):
            for call in calls_of(score, cells, number, run):
                read_on = [
                    taken[key] for reader in Reader if (key := (call.number, run, reader)) in taken
                ]
                for cell in call.cells:
                    days[cell.name] += read_on
    whole = len(RUNS) * len(Reader)
    return {name: max(found) for name, found in days.items() if len(found) == whole}


def rule_cells(edition: CheckedEdition, spec: DatasetSpec) -> tuple[PanelCell, ...]:
    """Return the cells of one checked edition that the panel's rule must give a value.

    Such a cell sits on a scanned page and has no value, or it is a number under the floor that
    no exact sum pins, as `unpinned_cells` tells it. A cell with a value from a record is not
    one, so a cell that the owner signed never is. Neither is a cell that `spec` withholds, nor
    one whose words are a label, which hold no digit and are more than one glyph. One that OCR
    read no word in is (`unread_places`), and a cell that a BLANK_CELL note says the page prints
    blank is not, since it holds no word.
    """
    unpinned = unpinned_cells(edition.parsed, edition.report)
    withheld = spec.withheld_in(edition.version.edition)
    return tuple(
        shown
        for at, (cell, shown) in scanned_cells(edition).items()
        if (isinstance(cell, Unreadable) or at in unpinned)
        and at[1:] not in withheld
        and (len(shown.seen) <= 1 or any("0" <= glyph <= "9" for glyph in shown.seen))
    )


def scanned_cells(edition: CheckedEdition) -> dict[CellAt, tuple[Cell, PanelCell]]:
    """Return each cell of an edition that prints words of a scanned page, as a reader is shown it.

    The cells come in the order the tables print them. A reader is shown the box round a cell's
    words. OCR read no more than a part of a row with a cell that it read no word in
    (`unread_places`), so each cell of such a row is shown at its lane across the row's line, drawn
    in by one point at the left and widened to hold the cell's own words.
    """
    return {
        (table.id, row.key, column.name): (
            cell,
            PanelCell(
                _name(table, row, column.name),
                words[0].ref.page,
                Box.around((*(word.box for word in words), *_unread_lane(cut, row, column.name))),
                " ".join(word.text for word in words),
            ),
        )
        for document in edition.parsed
        for table, cut, row, column, cell, words in _scanned(document)
    }


def _unread_lane(cut: CutPages, row: Row, column: str) -> tuple[Box, ...]:
    """Return the lane of a cell of a row in part unread, drawn in, and nothing for any other row.

    The box becomes that of the cell's record. Two whole lanes share a side, so the left one is
    drawn in. The right one stays, since the numbers of a column end there.
    """
    if all(getattr(cell, "text", None) != "" for cell in row.cells):
        return ()
    (page,) = (each for each in cut.pages if each.number == row.page)
    lane = lane_box(page, row, column)
    return () if lane is None else (replace(lane, x0=lane.x0 + 1),)


def blank_cell(cell: Cell, record: str) -> Cell:
    """Return a cell as the parse gives it once a null reading of it stands."""
    if not isinstance(cell, Amount | Unreadable):
        raise ValueError(f"a {type(cell).__name__} takes no null reading")
    why = cell.reason if isinstance(cell, Unreadable) else UnreadableReason.REVIEWED_NULL
    return Unreadable(cell.text, cell.words, why, record)


def clear_words(
    documents: Sequence[ParsedDocument], barred: frozenset[CellName]
) -> tuple[Word, ...]:
    """Return the words that OCR read at `CLEAR` or more in the documents' number cells.

    Each is the one word of a cell that reads as a number with no record. A word of a `barred`
    cell is left out, so no reader sees one beside a cell and no known digit is one. They come
    back in the order OCR read them on each page.
    """
    found = [
        words[0]
        for document in documents
        for table, _, row, column, cell, words in _scanned(document)
        if isinstance(cell, Amount)
        and cell.reading is Reading.DIRECT
        and len(words) == 1
        and (words[0].confidence or 0) >= CLEAR
        and _name(table, row, column.name) not in barred
    ]
    return tuple(sorted(found, key=lambda w: (w.ref.doc_sha256, w.ref.page, w.ref.index)))


def examples(clear: Sequence[Word]) -> tuple[Word, ...]:
    """Return six clear words of one page, one that holds each digit of `SHOWN_DIGITS` it can show.

    No word is shown twice. Each digit takes the first word, in reading order, that leaves one for
    each digit after it. That is one of its own first six, since the others take five at most. A
    digit that no clear word is left for takes none, and the first words not yet taken stand for
    it, so the image still shows six.

    Raises
    ------
    ValueError
        When the page has fewer than six clear words.
    """
    taken: tuple[Word, ...] = ()
    holding: list[list[Word]] = []
    for digit in SHOWN_DIGITS:
        own = [word for word in clear if digit in word.text][: len(SHOWN_DIGITS)]
        choices = product(*holding, own)
        if found := next((each for each in choices if len(set(each)) == len(each)), None):
            holding.append(own)
            taken = found
    shown = (*taken, *(word for word in clear if word not in taken))[: len(SHOWN_DIGITS)]
    if len(shown) < len(SHOWN_DIGITS):
        raise ValueError(f"a page shows {len(shown)} clear words and an image needs six")
    return shown


def column_of(name: CellName) -> ColumnSpec:
    """Return the column a cell sits in, from the table's catalog entry and no parse.

    A column has one kind and one number format in every era of its table, so the first era that
    has it tells how its numbers read.

    Raises
    ------
    KeyError
        When the table has no column of the name.
    """
    for era in entry(name.table.partition("|")[0]).eras:
        for column in era.columns:
            if column.name == name.column:
                return column
    raise KeyError(f"{name.table} has no column {name.column}")


def record_reads(record: CellReading, cell: PanelCell) -> bool:
    """Return whether a record is of a cell: its box holds the middle of the cell's words."""
    x, y = (cell.box.x0 + cell.box.x1) / 2, (cell.box.top + cell.box.bottom) / 2
    table = cell.name.table.partition("|")[0]
    return (
        (record.doc_sha256, record.table, record.page) == (cell.name.doc_sha256, table, cell.page)
        and record.box.x0 <= x <= record.box.x1
        and record.box.top <= y <= record.box.bottom
    )


def _name(table: Table, row: Row, column: str) -> CellName:
    return CellName(table.doc_sha256, str(table.id), str(row.key), column)


def _scanned(
    document: ParsedDocument,
) -> list[tuple[Table, CutPages, Row, Column, Cell, tuple[Word, ...]]]:
    """Return each cell of a document's tables that holds words of a scanned page, with its cut."""
    pages: list[Page] = [page for page in document.doc.pages if page.source.kind is SourceKind.OCR]
    words = {word.ref: word for page in pages for word in page.words}
    cuts = document.result.cuts if isinstance(document.result, Parsed) else ()
    return [
        (table, cut, row, column, cell, own)
        for table, cut in zip(document.tables, cuts, strict=True)
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if (own := tuple(words[ref] for ref in getattr(cell, "words", ()) if ref in words))
    ]
