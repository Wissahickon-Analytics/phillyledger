"""The release plan: every byte of one release folder and the move of its pointer (shape 13).

A release is one folder and one pointer. Under ``releases/<release id>/`` the folder holds
`manifest.json`, each dataset's two rows files and its checks file, and `SHA256SUMS`, and
``releases/latest.json`` names the newest release. `plan_release` gives every byte of them, or
the findings that stop the release, so the executor only copies bytes and two runs on equal
inputs give equal bytes (design sections 4.5 and 10).
"""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from hashlib import sha256
from json import dumps
from types import MappingProxyType
from typing import assert_never

from checkedtables.cells import Reading
from checkedtables.checks.acks import match_acknowledgments
from checkedtables.checks.engine import CheckReport, Outcome
from checkedtables.checks.report import report_rows
from checkedtables.pipeline import CutPages
from checkedtables.table import Finding, RowKey, Severity, Table
from datadesk.core.catalog import DatasetSpec
from datadesk.core.checks.run import CheckedEdition, cells_read, uncertain_cells
from datadesk.core.context import Failed, Parsed, ParsedDocument, Refused, Waiting
from datadesk.core.measures import MeasureSet, Scope, measure_for, scope_for
from datadesk.core.panel.rule import named
from datadesk.core.panel.score import GradeCount, tell_share
from datadesk.core.records import EditionNote
from datadesk.core.release.diff import RowDiff, diff_rows, key_of
from datadesk.core.release.encode import (
    decode_csv,
    decode_parquet,
    encode_checks,
    encode_csv,
    encode_parquet,
    release_vocabulary,
)
from datadesk.core.release.proof import ProofMap, proof_of
from datadesk.core.release.rows import ReleaseRow, to_release_rows
from datadesk.core.tables.catalog import entry, series_of
from datadesk.core.vintage import select_canonical
from phillyledger.manifest import (
    FORMAT,
    FORMAT_VERSION,
    BlockedEdition,
    DatasetEntry,
    FileEntry,
    FileFormat,
    FileRole,
    Manifest,
    ReleaseId,
    Sha256,
    WithheldCells,
    WithheldEntries,
    render_manifest,
    vocabulary_problems,
)

POINTER_KEY = "releases/latest.json"
MANIFEST = "manifest.json"
SUMS = "SHA256SUMS"
VERIFY = f"shasum -a 256 -c {SUMS}"


@dataclass(frozen=True, slots=True)
class PreviousRelease:
    """The release that the pointer names when the plan is made.

    Attributes
    ----------
    rows : tuple[ReleaseRow, ...]
        Every row of the release, of every dataset, as either of its rows files reads back.
    pointer_etag : str
        The etag of ``releases/latest.json`` read with the manifest, which the pointer's move
        requires.
    """

    manifest: Manifest
    rows: tuple[ReleaseRow, ...]
    pointer_etag: str


@dataclass(frozen=True, slots=True)
class PanelNotes:
    """What the note on uncertain rows says and no row holds (decision 52).

    Attributes
    ----------
    others : Mapping[str, tuple[str, ...]]
        The other candidates of each panel record, by the record's id, as the page prints them.
    scored : GradeCount
        The uncertain cells of the scoring half in the two scans of FY2008.
    proven : GradeCount
        The uncertain cells among those that the panel's records grade `proven`, each decided again
        with no sum.
    """

    others: Mapping[str, tuple[str, ...]]
    scored: GradeCount
    proven: GradeCount


@dataclass(frozen=True, slots=True)
class ReleaseInputs:
    """Everything one release is planned from, and nothing read from a clock or a store.

    Attributes
    ----------
    checked : tuple[CheckedEdition, ...]
        The editions `check_all` gives, each with its gate.
    notes : tuple[EditionNote, ...]
        The notes of every records file, as `check_all` read them. A CUTOFF note moves the
        scope of its file and table, so the release dates each cell as the check did.
    datasets : tuple[DatasetSpec, ...]
        The catalog's datasets: what each writes, withholds and marks canonical.
    previous : PreviousRelease or None
        The release the pointer names. None for the first release.
    created_at : datetime
        When the release is planned, in UTC, as the manifest publishes it.
    accepted_diff : Sha256 or None
        The sha of the diff the owner accepts, when there is one to accept.
    panel : PanelNotes or None
        What the note on uncertain rows needs. None when no record is graded uncertain.

    Raises
    ------
    ValueError
        When two datasets have one id, an edition of a dataset is checked twice, or an edition
        or a previous row names a dataset that `datasets` lacks.
    """

    checked: tuple[CheckedEdition, ...]
    notes: tuple[EditionNote, ...]
    datasets: tuple[DatasetSpec, ...]
    previous: PreviousRelease | None
    release_id: ReleaseId
    created_at: datetime
    accepted_diff: Sha256 | None
    panel: PanelNotes | None = None

    def __post_init__(self) -> None:
        """Refuse inputs that name a dataset twice, an edition twice or a dataset with no spec."""
        ids = [spec.id for spec in self.datasets]
        editions = [(each.dataset, each.version.edition) for each in self.checked]
        if len(set(ids)) < len(ids) or len(set(editions)) < len(editions):
            raise ValueError("a dataset or an edition of a dataset is given twice")
        named = {each.dataset for each in self.checked} | {row.dataset for row in _previous(self)}
        if unknown := sorted(named - set(ids)):
            raise ValueError(f"no dataset is given for {', '.join(unknown)}")


@dataclass(frozen=True, slots=True)
class PointerAbsent:
    """The pointer must not exist yet, as before the first release."""


@dataclass(frozen=True, slots=True)
class PointerAt:
    """The pointer must still be the object read when the release was planned.

    Attributes
    ----------
    etag : str
        The etag of ``releases/latest.json`` that `PreviousRelease` holds.
    """

    etag: str


type PointerPrecondition = PointerAbsent | PointerAt


@dataclass(frozen=True, slots=True)
class PointerMove:
    """The write of the pointer that makes this release the newest.

    Attributes
    ----------
    key : str
        `POINTER_KEY`, from the bucket's root.
    new_sha256 : Sha256
        The sha of the pointer's new bytes, a key of `ReleasePlanned.blobs`. They are JSON of
        `release_id` and `manifest_sha256`, with sorted keys, two spaces to a level and a final
        newline.
    precondition : PointerPrecondition
        What the pointer must be for the move to take place, so a slower run cannot undo a
        newer release.
    """

    key: str
    new_sha256: Sha256
    precondition: PointerPrecondition


@dataclass(frozen=True, slots=True)
class ReleaseFile:
    """One file of the release folder.

    Attributes
    ----------
    path : str
        The file's path from the release folder, as "qcmr_positions.parquet".
    sha256 : Sha256
        The sha of its bytes, a key of `ReleasePlanned.blobs`.
    size : int
        Its length in bytes.
    """

    path: str
    sha256: Sha256
    size: int


@dataclass(frozen=True, slots=True)
class ReleasePlan:
    """What one release writes, without the bytes, so it prints in a few lines.

    Attributes
    ----------
    files : tuple[ReleaseFile, ...]
        Every file of the release folder, sorted by path: the manifest, each dataset's files and
        `SHA256SUMS`.
    diff : RowDiff
        The change from the previous release's rows to this one's.
    withheld : WithheldEntries
        The blocked editions and the withheld cells, as the manifest lists them.
    panel_rows : int
        How many rows of the release the panel rule read, the kept ones among them. With one or
        more the owner's approval is needed, as `approval_problem` holds it.
    """

    release_id: ReleaseId
    files: tuple[ReleaseFile, ...]
    manifest: Manifest
    diff: RowDiff
    withheld: WithheldEntries
    pointer: PointerMove
    panel_rows: int


@dataclass(frozen=True, slots=True)
class ReleasePlanned:
    """A release to write: its plan, and the bytes of each file and of the pointer by sha."""

    plan: ReleasePlan
    blobs: MappingProxyType[Sha256, bytes]


@dataclass(frozen=True, slots=True)
class ReleaseBlocked:
    """The BLOCK findings that stop a release, sorted, and the diff the release would have had.

    The diff names each key and entity that changed, which the owner reads before he accepts
    its sha.
    """

    findings: tuple[Finding, ...]
    diff: RowDiff


@dataclass(frozen=True, slots=True)
class _DatasetFiles:
    """One dataset's entry in the manifest, the bytes of its files, and its rows read back."""

    entry: DatasetEntry
    data: MappingProxyType[str, bytes]
    read: tuple[ReleaseRow, ...]


def plan_release(inputs: ReleaseInputs) -> ReleasePlanned | ReleaseBlocked:
    """Plan one release from the checked editions and the previous release.

    An edition whose gate passes releases the rows `to_release_rows` gives it, less the cells
    its dataset withholds in it (decision 23). An edition whose gate does not pass keeps the
    previous release's rows, or is absent when it had none (decision 7), and the manifest lists
    it. `check_all` gives each edition the index holds a gate, so an edition that no parse gave
    is listed too (finding 3 of ``docs/reviews/codex-2026-12-03.md``). A previous edition that
    `checked` lacks keeps its rows too, since only a `Withdrawal` removes published rows (step
    13). A kept row is never a withheld cell. `select_canonical` marks each dataset's rows over
    the whole release, the kept ones among them.

    The release is blocked when its diff has a key or entity change and `accepted_diff` is not
    the diff's sha, when `accepted_diff` is given and is not the diff's sha, when the previous
    release has its id, when `panel` lacks the other candidates of an uncertain row, or when no
    dataset has a row. A dataset with no row is absent from the
    release, with no entry and no files, and the manifest still lists its blocked editions and
    its withheld cells (design section 4.5, decision 7).

    Each other dataset writes ``<id>.parquet`` and ``<id>.csv``, one line for each row, and
    ``<id>.checks.parquet``, the `report_rows` of the editions whose rows this run releases, in
    the order of their ids. The manifest lists each with its sha, and `SHA256SUMS` lists the
    manifest and every data file, sorted by path, as ``shasum -a 256 -c`` reads it.

    Raises
    ------
    ValueError
        When a rows file does not read back as its rows, or the manifest's vocabulary lacks a
        word of a row, each a bug of this module or of the encoders. Also when `created_at` is
        not in UTC, the previous release has two rows of one key, or `to_release_rows` or
        `select_canonical` raises.
    KeyError
        When a table's entry has no era of the name the table gives, a bug of its parser, or
        when `checked` lacks a kept edition of a dataset whose policy reads upload stamps.
    """
    released = sorted(
        (e for e in inputs.checked if e.gate.passed),
        key=lambda e: (e.dataset, e.version.edition.id()),
    )
    specs = sorted(inputs.datasets, key=lambda spec: spec.id)
    repeats = _repeats(inputs.checked, inputs.notes)
    listed_at = {each.version.edition.id(): each.version.listed_at for each in inputs.checked}
    rows = {
        spec.id: _release_rows(spec, released, _previous(inputs), inputs.notes, repeats, listed_at)
        for spec in specs
    }
    diff = diff_rows(_previous(inputs), [row for each in rows.values() for row in each])
    if findings := _findings(inputs, diff, rows):
        return ReleaseBlocked(tuple(sorted(findings)), diff)
    blocked = (
        BlockedEdition(each.dataset, each.version.edition.id())
        for each in inputs.checked
        if not each.gate.passed
    )
    withheld = WithheldEntries(
        tuple(sorted(blocked, key=lambda edition: (edition.dataset, edition.edition))),
        _withheld_records(specs),
    )
    datasets = [
        _dataset_files(spec, rows[spec.id], released, inputs.panel)
        for spec in specs
        if rows[spec.id]
    ]
    manifest = Manifest(
        format=FORMAT,
        format_version=FORMAT_VERSION,
        release_id=inputs.release_id,
        created_at=inputs.created_at,
        previous=None if inputs.previous is None else inputs.previous.manifest.release_id,
        datasets=tuple(each.entry for each in datasets),
        vocabulary=release_vocabulary(),
        withheld=withheld,
        verify=VERIFY,
    )
    if problems := vocabulary_problems(manifest, (_words(r) for d in datasets for r in d.read)):
        named = ", ".join(f"{problem.vocabulary} {problem.value!r}" for problem in problems)
        raise ValueError(f"the manifest's vocabulary lacks {named}")
    folder = {MANIFEST: render_manifest(manifest).encode()}
    for each in datasets:
        folder |= each.data
    folder[SUMS] = "".join(f"{_sha(b)}  {path}\n" for path, b in sorted(folder.items())).encode()
    files = tuple(ReleaseFile(path, _sha(b), len(b)) for path, b in sorted(folder.items()))
    latest = _pointer_bytes(inputs.release_id, _sha(folder[MANIFEST]))
    pointer = PointerMove(POINTER_KEY, _sha(latest), _precondition(inputs.previous))
    blobs = {**{file.sha256: folder[file.path] for file in files}, pointer.new_sha256: latest}
    paneled = sum(row.reading in _PANEL_NOTES for each in rows.values() for row in each)
    plan = ReleasePlan(inputs.release_id, files, manifest, diff, withheld, pointer, paneled)
    return ReleasePlanned(plan, MappingProxyType(blobs))


@dataclass(frozen=True, slots=True)
class Approval:
    """The owner's yes to the score page of the panel rule, one line of ``approval.tsv``.

    Attributes
    ----------
    approved_on : date
        The day he said it.
    page_sha256 : Sha256
        The sha of the page he read.
    words : str
        His words.

    Raises
    ------
    ValueError
        When `words` is blank.
    """

    approved_on: date
    page_sha256: Sha256
    words: str

    def __post_init__(self) -> None:
        """Refuse an approval that quotes no word of his."""
        if not self.words.strip():
            raise ValueError("an approval quotes the owner's words")


def approval_problem(
    planned: ReleasePlanned, approval: Approval | Refused | None, page_sha256: Sha256 | None
) -> Finding | None:
    """Return the ``panel_not_approved`` finding of a release that he has not approved.

    A release with no row that the panel rule read needs no approval. Any other needs one of the
    page as it is now, so a change of a threshold, a read or a record that the page shows asks
    him again (design section 16.6, clause 9).

    Parameters
    ----------
    approval : Approval or Refused or None
        What ``approval.tsv`` holds: his approval, the findings of a file that cannot be read, or
        None when there is no file.
    page_sha256 : Sha256 or None
        The sha of ``scores.md``, or None when the page is missing or cannot be read.
    """
    rows = planned.plan.panel_rows
    if not rows:
        return None
    match approval:
        case None:
            why = "there is no approval.tsv"
        case Refused(findings=findings):
            why = f"approval.tsv is refused: {findings[0].message}"
        case Approval() if page_sha256 is None:
            why = "scores.md cannot be read"
        case Approval(page_sha256=approved) if approved != page_sha256:
            why = f"he approved the page {approved}, and scores.md is {page_sha256}"
        case Approval():
            return None
        case _:
            assert_never(approval)
    counted = f"{rows} row{'' if rows == 1 else 's'}"
    return Finding(
        Severity.BLOCK,
        "panel_not_approved",
        f"release:{planned.plan.release_id}",
        f"the release has {counted} that the panel rule read, and {why}",
    )


def _previous(inputs: ReleaseInputs) -> tuple[ReleaseRow, ...]:
    """Return the previous release's rows, none for a first release."""
    return () if inputs.previous is None else inputs.previous.rows


def _release_rows(
    spec: DatasetSpec,
    released: Sequence[CheckedEdition],
    previous: Sequence[ReleaseRow],
    notes: Sequence[EditionNote],
    repeats: Mapping[tuple[str, str, str], str],
    listed_at: Mapping[str, str],
) -> tuple[ReleaseRow, ...]:
    """Return every row one dataset's release holds, with its canonical marks.

    The rows are the new rows of each released edition and the previous rows of every other
    edition, less the cells the dataset withholds.
    """
    fresh = {each.version.edition.id() for each in released if each.dataset == spec.id}
    withheld = {
        (edition, str(row), column)
        for record in spec.withheld
        for edition in record.editions
        for row in record.rows
        for column in record.columns
    }
    kept = (
        row
        for row in previous
        if row.dataset == spec.id
        and row.edition_id not in fresh
        and (row.edition_id, row.row_key, row.column) not in withheld
    )
    new = (
        row
        for each in released
        if each.dataset == spec.id
        for row in edition_rows(each, spec, notes)
    )
    return select_canonical(spec.vintage, (*new, *kept), repeats, listed_at, series_of)


def _repeats(
    checked: Sequence[CheckedEdition], notes: Sequence[EditionNote]
) -> dict[tuple[str, str, str], str]:
    """Return the monthly column that each annual cell prints again, by table, row key and column.

    Each table that an edition parsed, whether its gate passed or not, gives the cells whose
    `MeasureSpec.repeats` names a column, read from the measures its release rows are written
    from. The key holds no edition, so a row kept from the previous release finds its cell in
    its own edition's parse or in that of any edition that prints the same table, row and column
    (shape 11 of ``docs/plans/step-08.md``).
    """
    found: dict[tuple[str, str, str], str] = {}
    for edition in checked:
        for document in edition.parsed:
            for table, _ in _cut_tables(document):
                _, measures = _measures(edition, table, notes)
                specs = (*measures.columns, *(override.spec for override in measures.rows))
                for column in {spec.column for spec in specs if spec.repeats is not None}:
                    for row in table.rows:
                        if (repeated := measure_for(measures, row.key, column).repeats) is not None:
                            found[(table.id.name, str(row.key), column)] = repeated
    return found


def edition_rows(
    edition: CheckedEdition, spec: DatasetSpec, notes: Sequence[EditionNote]
) -> tuple[ReleaseRow, ...]:
    """Write the release rows of each table of an edition whose gate passed.

    Each table's scope reads the CUTOFF note of its file and table, as its parse did.
    """
    tables = tuple(table for document in edition.parsed for table in document.tables)
    docs = [document.doc for document in edition.parsed]
    proof = proof_of(edition.report, edition.gate, tables, docs)
    withheld = spec.withheld_in(edition.version.edition)
    return tuple(
        row
        for document in edition.parsed
        for table, cut in _cut_tables(document)
        for row in _table_rows(edition, document, table, cut, proof, withheld, notes)
    )


def _cut_tables(document: ParsedDocument) -> tuple[tuple[Table, CutPages], ...]:
    """Return each table of a parse with the cut it was assembled from."""
    match document.result:
        case Parsed(tables=tables, cuts=cuts):
            return tuple(zip(tables, cuts, strict=True))
        case Failed() | Waiting():
            return ()
        case _:
            assert_never(document.result)


def _table_rows(
    edition: CheckedEdition,
    document: ParsedDocument,
    table: Table,
    cut: CutPages,
    proof: ProofMap,
    withheld: frozenset[tuple[RowKey, str]],
    notes: Sequence[EditionNote],
) -> tuple[ReleaseRow, ...]:
    """Write the release rows of one table, with the measures of its era and scope.

    Raises
    ------
    KeyError
        When the table's entry has no era of the name the table gives, a bug of its parser.
    """
    scope, measures = _measures(edition, table, notes)
    return to_release_rows(
        edition.dataset, scope, table, cut, document.doc, measures, proof, withheld
    )


def _measures(
    edition: CheckedEdition, table: Table, notes: Sequence[EditionNote]
) -> tuple[Scope, MeasureSet]:
    """Return a parsed table's scope and the measures of its era, as its parse read them.

    Raises
    ------
    KeyError
        When the table's entry has no era of the name the table gives, a bug of its parser.
    """
    table_entry = entry(table.id.name)
    printed = frozenset(column.name for column in table.columns if column.printed)
    scope, _ = scope_for(edition.version, table.id, printed, notes)
    eras = {era.name: era for era in table_entry.eras}
    return scope, table_entry.measures(eras[table.era], scope)


def _findings(
    inputs: ReleaseInputs, diff: RowDiff, rows: dict[str, tuple[ReleaseRow, ...]]
) -> list[Finding]:
    """Return the BLOCK findings that stop the release, with the release id as their subject."""
    subject = f"release:{inputs.release_id}"
    found: list[Finding] = []
    if inputs.accepted_diff is not None and inputs.accepted_diff != diff.sha:
        message = f"the accepted diff {inputs.accepted_diff} is not this release's diff {diff.sha}"
        found.append(Finding(Severity.BLOCK, "accepted_diff_differs", subject, message))
    elif inputs.accepted_diff is None and (diff.key_changed or diff.entity_changed):
        changes = f"{len(diff.key_changed)} key and {len(diff.entity_changed)} entity changes"
        message = f"{changes} release only when the diff {diff.sha} is accepted"
        found.append(Finding(Severity.BLOCK, "diff_not_accepted", subject, message))
    if inputs.previous is not None and inputs.previous.manifest.release_id == inputs.release_id:
        message = "the previous release has this id"
        found.append(Finding(Severity.BLOCK, "release_id_taken", subject, message))
    known = {} if inputs.panel is None else inputs.panel.others
    uncertain = {str(row.review_id) for each in rows.values() for row in _uncertain(each)}
    if missing := sorted(uncertain - known.keys()):
        message = (
            f"no note can give the other candidates of the uncertain rows {', '.join(missing)}"
        )
        found.append(Finding(Severity.BLOCK, "panel_candidates_missing", subject, message))
    if not any(rows.values()):
        message = "no dataset has a row to release"
        found.append(Finding(Severity.BLOCK, "release_without_rows", subject, message))
    return found


def _withheld_records(specs: Iterable[DatasetSpec]) -> tuple[WithheldCells, ...]:
    """Return each withheld record of each dataset as the manifest lists it, sorted."""
    records = (
        WithheldCells(
            spec.id,
            tuple(str(row) for row in record.rows),
            record.columns,
            record.editions,
            record.reason,
        )
        for spec in specs
        for record in spec.withheld
    )
    return tuple(
        sorted(records, key=lambda c: (c.dataset, c.rows, c.columns, c.editions, c.reason))
    )


def _dataset_files(
    spec: DatasetSpec,
    rows: Sequence[ReleaseRow],
    released: Sequence[CheckedEdition],
    panel: PanelNotes | None,
) -> _DatasetFiles:
    """Write one dataset's three files and its manifest entry, and read its rows files back.

    Raises
    ------
    ValueError
        When a rows file does not read back as `rows` in key order, as a file cut short does.
    """
    ran = [each for each in released if each.dataset == spec.id]
    places = spec.value_places
    parquet, csv = encode_parquet(rows, places), encode_csv(rows, places)
    ordered = tuple(sorted(rows, key=key_of))
    read = decode_csv(csv, places)
    for name, decoded in (("parquet", decode_parquet(parquet)), ("csv", read)):
        if decoded != ordered:
            raise ValueError(f"the {name} file of {spec.id} does not read back as its rows")
    files = (
        (f"{spec.id}.checks.parquet", encode_checks(_check_rows(ran)), FileRole.CHECKS),
        (f"{spec.id}.csv", csv, FileRole.ROWS),
        (f"{spec.id}.parquet", parquet, FileRole.ROWS),
    )
    entry = DatasetEntry(
        id=spec.id,
        editions=tuple(sorted({row.edition_id for row in rows})),
        rows=len(rows),
        vintage=spec.vintage.value,
        checks=tuple(sorted({r.key.check_id for each in ran for r in each.report.results})),
        notes=(*spec.notes, *_null_notes(rows), *_panel_notes(rows, panel), *_sum_notes(ran)),
        files=tuple(
            FileEntry(path, _sha(data), len(data), role, FileFormat(path.rpartition(".")[2]))
            for path, data, role in files
        ),
    )
    return _DatasetFiles(entry, MappingProxyType({path: data for path, data, _ in files}), read)


def _null_notes(rows: Sequence[ReleaseRow]) -> tuple[str, ...]:
    """Return one note for each kind of row whose value is not read from its words, with its count.

    A blank cell that a BLANK_CELL note names, and a cell that a null reading accepted, each
    publish a row whose value is null (shape 9 of docs/plans/step-07.md). A cell where OCR read no
    word has a note of its own, with a value or without one, and those two leave it out. A corrected
    cell publishes the value a named reader gave, beside the scan's words (decision 36), and so does
    an untested cell, which no sum tells from what the scan read (decision 51). A dataset with
    none of them gets no note, so its manifest entry is as it was.
    """
    empty = [row for row in rows if row.value is None]
    blank = sum(row.printed is None and row.review_id is None for row in empty)
    null = sum(row.printed is not None and row.review_id is not None for row in empty)
    no_word = sum(row.printed is None and row.review_id is not None for row in rows)
    corrected = sum(row.reading is Reading.CORRECTED for row in rows)
    untested = sum(row.reading is Reading.UNTESTED for row in rows)
    counted = (
        (blank, _BLANK_NOTE),
        (null, _NULL_NOTE),
        (no_word, _NO_WORD_NOTE),
        (corrected, _CORRECTED_NOTE),
        (untested, _UNTESTED_NOTE),
    )
    return tuple(f"{text}: {count}." for count, text in counted if count)


_BLANK_NOTE = "Rows with no value and no printed text, since the page prints the cell blank"
_NULL_NOTE = (
    "Rows whose cell a record leaves with no value, so printed holds the words read and "
    "review_id names the record"
)
_NO_WORD_NOTE = (
    "Rows of a cell where OCR read no word, so printed is null and review_id names the record "
    "that reads the cell or leaves it with no value"
)
_CORRECTED_NOTE = (
    "Rows whose value a named reader gave in place of the scan's words, so printed holds those "
    "words, reading is corrected and review_id names the record"
)
_UNTESTED_NOTE = (
    "Rows whose value a named reader gave in place of the scan's words, where each sum that reads "
    "the cell holds with either, so printed holds those words, reading is untested and review_id "
    "names the record"
)


def _panel_notes(rows: Sequence[ReleaseRow], panel: PanelNotes | None) -> tuple[str, ...]:
    """Return one note for each grade that the panel rule gave a row, with its count.

    The note on uncertain rows also gives the two counts of `PanelNotes`, says what they do not
    measure, and lists each row's other candidates, since no column of a row holds them. It names
    each printed row that OCR read in part and the panel read a number of, since no scored cell is
    one of such a row. A dataset with no panel row gets no note.
    """
    counts = Counter(row.reading for row in rows)
    no_word = [row for row in rows if row.printed is None and row.review_id is not None]
    nulls = {row.reading for row in no_word}
    notes = [
        f"{text}, so printed holds the scan's words{_OR_NULL if reading in nulls else ''}, reading"
        f" is {reading} and review_id names the record: {counts[reading]}."
        for reading, text in _PANEL_NOTES.items()
        if counts[reading]
    ]
    if panel is None or not (uncertain := _uncertain(rows)):
        return tuple(notes)
    others = {str(row.review_id): panel.others[str(row.review_id)] for row in uncertain}
    listed = "; ".join(
        f"{record} {', '.join(values) or 'none'}" for record, values in sorted(others.items())
    )
    paneled = {_line_of(row) for row in rows if row.reading in _PANEL_NOTES}
    unread = sorted({(row.edition_id, row.row_key) for row in no_word if _line_of(row) in paneled})
    in_part = "; ".join(f"{row} of {edition}" for edition, row in unread)
    *before, last = notes
    return (
        *before,
        f"{last} The rule was scored on other scanned cells, whose value an exact sum proves, and"
        " these counts are of the ones in the two scanned reports of FY2008."
        f" {tell_share(panel.scored)} The cells of the panel's own batches that a sum proves are"
        " harder, and their proven value is the rule's own choice among the reads. Decided again"
        f" with their sums withheld, {panel.proven.cells} of them are uncertain, and in"
        f" {panel.proven.right} of those the value is the proven one. No sum ranked the cells of"
        " either count, and the sums rank these rows first, so neither count measures these rows."
        f"{f'{_IN_PART_NOTE}: {in_part}.' if unread else ''}"
        " The other candidates of each row, as the page prints them and in its unit, by review_id:"
        f" {listed}.",
    )


def _line_of(row: ReleaseRow) -> tuple[str, str, str, str]:
    """Return the printed row that a release row is a cell of."""
    return row.edition_id, row.table, row.table_instance, row.row_key


_OR_NULL = ", or is null where OCR read none"
_IN_PART_NOTE = (
    " OCR read no word in some cell of each of these rows, and no test measures a number that the"
    " panel read in one"
)


def _sum_notes(editions: Sequence[CheckedEdition]) -> tuple[str, ...]:
    """Return one note that names each failing sum that reads an uncertain row, with its residual.

    Such a sum does not hold its table back, so the release says which it is and how far off
    (decision 57). One of severity ``WARN`` never did, and it is named too. `editions` holds those
    whose rows this run releases, as the checks file does, so an edition kept from the previous
    release is not named. A dataset with no such sum gets no note.
    """
    told = []
    for each in editions:
        uncertain = uncertain_cells(each)
        sums = [
            f"{named(result)}, residual {result.residual}"
            for result in each.report.results
            if result.outcome is Outcome.FAIL and uncertain & cells_read(result)
        ]
        if sums:
            told.append(f" In {each.version.edition.id()}: {'; '.join(sums)}.")
    return (f"{_SUMS_NOTE}{''.join(told)}",) if told else ()


_SUMS_NOTE = (
    "Sums that fail and that read a number whose reading is panel_uncertain. A misreading or the"
    " report's own arithmetic may be the reason, and which one is not known. Each is named by its"
    " check and by the row_key and the column of the number it checks. Its residual is that number"
    " less what the other numbers of the sum give, in the page's unit. The checks file has a line"
    " for each, with the id of the record that covers it, if any, in its acknowledgment column."
)


def _uncertain(rows: Iterable[ReleaseRow]) -> tuple[ReleaseRow, ...]:
    return tuple(row for row in rows if row.reading is Reading.PANEL_UNCERTAIN)


_PANEL_NOTES = MappingProxyType(
    {
        Reading.PANEL_PROVEN: (
            "Rows whose value the panel rule took from blind reads of the scan and one sum proves"
        ),
        Reading.PANEL_AGREED: (
            "Rows whose value the panel rule took from blind reads of the scan, where the models"
            " and the digit classifier agree or other reports print the value, and no sum that"
            " reads the cell fails"
        ),
        Reading.PANEL_UNCERTAIN: (
            "Rows whose value the panel rule could not settle, so it is the candidate that the"
            " rule takes among those that blind reads of the scan give"
        ),
    }
)


def _check_rows(editions: Sequence[CheckedEdition]) -> tuple[tuple[str, ...], ...]:
    """Return the header of `report_rows` once, then the result rows of each edition in order.

    The header comes from an empty report, so a dataset whose editions are all kept from the
    previous release still has it.
    """
    empty = CheckReport((), ())
    (header,) = report_rows(empty, match_acknowledgments(empty, (), frozenset()))
    return (header, *(row for each in editions for row in report_rows(each.report, each.gate)[1:]))


def _words(row: ReleaseRow) -> dict[str, str | None]:
    """Return the fields of a row's description as a reader reads them from a release file."""
    return {
        "kind": row.kind,
        "version": row.version,
        "window": row.window,
        "quantity": row.quantity,
        "how": row.how,
        "dims": row.dims,
    }


def _precondition(previous: PreviousRelease | None) -> PointerPrecondition:
    """Return what the pointer must be: absent for a first release, else as it was read."""
    return PointerAbsent() if previous is None else PointerAt(previous.pointer_etag)


def _pointer_bytes(release_id: ReleaseId, manifest_sha: Sha256) -> bytes:
    """Write ``releases/latest.json``: sorted keys, two spaces to a level, a final newline."""
    pointer = {"manifest_sha256": manifest_sha, "release_id": release_id}
    return (dumps(pointer, indent=2, sort_keys=True) + "\n").encode()


def _sha(data: bytes) -> Sha256:
    return Sha256(sha256(data).hexdigest())
