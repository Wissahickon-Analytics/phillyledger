"""The commands of the panel: three take its reads, and two score and decide from them.

A release also reads the panel's files here: `panel_notes` for the note on its uncertain rows, and
`panel_approval` for the owner's yes.

No function here calls a model. `batches_command` prints the line of each call, a person or a
session runs it, and `collect_command` takes what its log holds (docs/plans/panel-readings.md,
shapes 3, 4 and 11). The pictures are drawn one page at a time. `score_command` and
`decide_command` stop when a read is missing, so no page and no record rests on part of the reads.
Each command reads the cells of a batch from ``batch_cells.tsv`` and the checkout as
`before_the_panel` gives it, so it draws and scores the same before and after the records of that
batch, or of a later one, are written.
"""

from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import astuple, dataclass, replace
from datetime import date
from decimal import Decimal
from functools import partial
from hashlib import sha256
from io import BytesIO
from itertools import groupby
from pathlib import Path
from shlex import quote
from statistics import median
from types import MappingProxyType
from typing import assert_never

from PIL import Image

from checkedtables.kinds import Grade
from checkedtables.records import CellReading, PanelReading, ReviewedReading
from checkedtables.refs import Box, Sha256
from checkedtables.table import Finding, Severity
from checkedtables.words import Word
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import ParsedDocument, Refused, RepoSnapshot, Waiting
from datadesk.core.domain import ArchiveIndex
from datadesk.core.fetch import pdf_key
from datadesk.core.ocr import OCR_DPI
from datadesk.core.panel.batch import DecidedBatch, decide_batch
from datadesk.core.panel.cells import (
    BatchCell,
    PageAt,
    PanelScans,
    ScoreCell,
    before_the_panel,
    calls_of,
    cells_read,
    column_of,
    examples,
    is_read_again,
    opening_batch,
    panel_scans,
    record_reads,
    scanned_pages,
)
from datadesk.core.panel.clauses import Rewritten, rewritten_clauses
from datadesk.core.panel.ink import InkRead, KnownDigit, count_votes, ink_text, is_digit_glyph
from datadesk.core.panel.joint import TooMany
from datadesk.core.panel.reads import (
    MODELS,
    PROMPT,
    RUNS,
    Answer,
    Batch,
    Call,
    CallRefused,
    CellName,
    CodexAnswer,
    PanelCell,
    PanelRead,
    Reader,
    batch_folder,
    batch_name,
    claude_answer,
    codex_answer,
    codex_session,
    model_of,
    numbers,
    parse_answer,
)
from datadesk.core.panel.rule import (
    THRESHOLDS,
    CellReads,
    ModelRun,
    Thresholds,
    render_panel,
)
from datadesk.core.panel.score import (
    ReadCell,
    choose_thresholds,
    count_grade,
    count_without_sums,
    of_fy2008,
    score_page,
)
from datadesk.core.records import RepoRecords, Turn
from datadesk.core.release.plan import Approval, PanelNotes, ReleasePlanned, approval_problem
from datadesk.shell.loaders.panel import (
    APPROVAL,
    BATCH_CELLS,
    CALLS,
    INK_READS,
    READS,
    SCORE_CELLS,
    SCORES,
    load_approval,
    load_batch_cells,
    load_calls,
    load_ink_reads,
    load_reads,
    load_score_cells,
    render_calls,
    render_ink_reads,
    render_reads,
)
from datadesk.shell.ports import Deps, IntegrityError, ObjectStore, PdfReader
from datadesk.shell.report import panel_image, panel_pixels
from datadesk.shell.run_fetch import retried
from datadesk.shell.run_parse import run_parse
from phillyledger.manifest import Sha256 as ManifestSha256

PANEL_PATH = "docs/evidence/panel"
DESIGN_PATH = "docs/design.md"
CLAUSES_BEFORE = "clauses_before.md"
KEY = "key.tsv"

_GRID = (16, 24)
_INK = 128
_SPECK = 4
_SMALL = 0.6
_BROKEN = 0.95
_BEARING = 0.15
_LOW = 0.95
_DASH = "--"
_NONE_HELD: Mapping[CellName, str] = MappingProxyType({})
_MARKS = MappingProxyType({",": 0.5, ".": 0.5, "-": 0.6, "(": 0.6, ")": 0.6})


class PanelStopped(Exception):
    """A panel command stopped before it wrote a file. The message says why."""


@dataclass(frozen=True, slots=True)
class Collected:
    """What one collect took: each call it wrote, and each it refused, as its log's name and why."""

    taken: tuple[Call, ...]
    refused: tuple[tuple[str, str], ...]


def read_scans(
    deps: Deps,
    repo: RepoSnapshot,
    score: Sequence[PanelCell],
    cells: Sequence[BatchCell],
    batch: int,
) -> PanelScans:
    """Parse every scan of the index, and no other file, as it stood before a batch.

    `score` holds the score cells and `cells` every line of ``batch_cells.tsv``. A batch that is
    decided with an earlier one stands where that one does (`opening_batch`), and no word of either
    is a clear one.

    Raises
    ------
    PanelStopped
        When a scan has no parse, since the archive lacks the envelope of a declared page. The
        classifier would have no known digit of that report, and the page no example.
    """
    first = opening_batch(batch)
    repo = before_the_panel(repo, cells, first)
    scans = tuple(v for v in repo.index.versions if scanned_pages(repo, v))
    parsed = run_parse(deps, replace(repo, index=ArchiveIndex(scans)))
    if lacking := _lacking(parsed):
        raise PanelStopped(f"the archive has no OCR envelope of {', '.join(lacking)}")
    own = {each.cell.name for each in cells if first <= each.batch <= batch}
    return panel_scans(parsed, repo, frozenset(own.union(cell.name for cell in score)))


def _lacking(parsed: Sequence[ParsedDocument]) -> list[str]:
    """Name each page that a scan's table waits for, once, by its edition and its number."""
    pages = {
        (document.version.edition.id(), page.number)
        for document in parsed
        if isinstance(document.result, Waiting)
        for page in document.result.pages
    }
    return [f"{edition} page {number}" for edition, number in sorted(pages)]


def panel_cells(panel: Path) -> tuple[tuple[ScoreCell, ...], tuple[BatchCell, ...]]:
    """Read the two lists of cells that the panel reads: the scored ones, and those of a batch."""
    score = loaded(load_score_cells((panel / SCORE_CELLS).read_text(encoding="utf-8")))
    return score, loaded(load_batch_cells((panel / BATCH_CELLS).read_text(encoding="utf-8")))


def batches_command(deps: Deps, repo: RepoSnapshot, root: Path, folder: Path) -> tuple[str, ...]:
    """Draw each call of the last batch that ``runs.tsv`` lacks, and return the line of each call.

    The batch folders and the key from number to cell go in `folder`, which must be outside the
    checkout `root`, so nothing of the repository is beside an image. It must also hold nothing, so
    an image, a prompt or a log of an earlier draw is never taken for one of this draw.

    Raises
    ------
    PanelStopped
        When `folder` is inside `root` or holds a file, a file of the panel cannot be read, or the
        archive lacks an envelope (`read_scans`).
    """
    refuse_a_used_folder(root, folder)
    panel = root / PANEL_PATH
    made = {(call.reader, call.run, call.batch) for call in calls_taken(panel)}
    scored, cells = panel_cells(panel)
    score = [each.cell for each in scored]
    last = max(each.batch for each in cells)
    calls = [call for run in RUNS for call in calls_of(score, cells, last, run)]
    lacking = [
        (reader, call)
        for reader in Reader
        for call in calls
        if (reader, call.run, call.number) not in made
    ]
    scans = read_scans(deps, repo, score, cells, last)
    prompt = (panel / PROMPT).read_bytes()
    write_file(folder / KEY, _key(calls))
    wanted = tuple(dict.fromkeys(call for _, call in lacking))
    write_batches(deps.store, deps.pdf, scans, wanted, prompt, folder)
    return tuple(call_line(reader, call, prompt, folder.resolve()) for reader, call in lacking)


def refuse_a_used_folder(root: Path, folder: Path) -> None:
    """Stop a draw into a folder that is inside the checkout or that holds a file."""
    if folder.resolve().is_relative_to(root.resolve()):
        raise PanelStopped(f"{folder} is inside the checkout, and a reader must not be")
    if folder.exists() and any(folder.iterdir()):
        raise PanelStopped(f"{folder} is not empty, and each draw goes in a folder of its own")


def write_batches(
    store: ObjectStore,
    pdf: PdfReader,
    scans: PanelScans,
    batches: Sequence[Batch],
    prompt: bytes,
    folder: Path,
    held: Mapping[CellName, str] = _NONE_HELD,
) -> None:
    """Write one folder for each batch, with an image under each number and the prompt alone.

    An image shows a cell's text of `held` beside its number. No blind read is given one.
    """
    places: dict[PageAt, list[tuple[Path, str, PanelCell]]] = defaultdict(list)
    for batch in batches:
        own = folder / batch_folder(batch.run, batch.number, prompt)
        own.mkdir(parents=True, exist_ok=True)
        (own / PROMPT).write_bytes(prompt)
        for number, cell in zip(numbers(len(batch.cells)), batch.cells, strict=True):
            places[cell.name.doc_sha256, cell.page].append((own, number, cell))
    for at, page in _drawn(store, pdf, scans.turns, places):
        shown = examples(scans.clear[at])
        for own, number, cell in places[at]:
            caption = "  ".join(filter(None, (number, held.get(cell.name))))
            image = panel_image(caption, page, cell.box, shown, OCR_DPI)
            (own / f"{number}.png").write_bytes(image)


def _key(batches: Iterable[Batch]) -> str:
    """Return ``key.tsv``, which says which cell each number of each batch is.

    It sits beside the batch folders and in none of them.
    """
    return "".join(
        "\t".join((batch.name, number, *astuple(cell.name))) + "\n"
        for batch in batches
        for number, cell in zip(numbers(len(batch.cells)), batch.cells, strict=True)
    )


def _cells_of(key: str) -> dict[tuple[int, int], tuple[CellName, ...]]:
    """Return the cells of each batch of ``key.tsv``, by run and number, in the order of the key.

    Raises
    ------
    PanelStopped
        When the numbers of a batch are not the ones `numbers` gives it, each once.
    """
    lines: dict[tuple[int, int], list[tuple[str, CellName]]] = defaultdict(list)
    for line in key.splitlines():
        named, number, sha, *name = line.split("\t")
        run, _, batch = named.removeprefix("r").partition("_b")
        lines[int(run), int(batch)].append((number, CellName(Sha256(sha), *name)))
    for at, cells in lines.items():
        cells.sort()
        if tuple(number for number, _ in cells) != numbers(len(cells)):
            named = batch_name(*at)
            raise PanelStopped(f"{KEY} does not number the {len(cells)} cells of {named} from 001")
    return {at: tuple(name for _, name in cells) for at, cells in lines.items()}


def call_line(reader: Reader, batch: Batch, prompt: bytes, folder: Path) -> str:
    """Return the shell line that asks one reader for one batch and keeps its log.

    The line runs in the batch folder. The OpenAI readers get the images attached and Opus opens
    them, as the plan's section "The readers" says. The OpenAI lines name their effort, since the
    log does not say it. The log goes to `folder` and not to the batch folder.
    """
    model = MODELS[reader]
    match reader:
        case Reader.ASTRA | Reader.SOL:
            attached = " ".join(batch.images)
            call = (
                f"codex exec --sandbox read-only --skip-git-repo-check -m {model} "
                f"-c model_reasoning_effort=xhigh -i {attached} --json -"
            )
        case Reader.OPUS:
            call = (
                f"claude -p --model {model} --tools Read --allowedTools Read "
                "--disable-slash-commands --strict-mcp-config --no-session-persistence "
                "--output-format stream-json --verbose"
            )
        case _:
            assert_never(reader)
    log = folder / log_name(reader, batch.run, batch.number)
    place = quote(str(folder / batch_folder(batch.run, batch.number, prompt)))
    return f"(cd {place} && {call} < {PROMPT} > {quote(str(log))})"


def collect_command(root: Path, folder: Path, sessions: Path) -> Collected:
    """Take each new answer whose log keeps the rules of form, and write it to the read files.

    `folder` is the one that `batches_command` wrote and `sessions` the folder of Codex's session
    files, which name the model of each call. A refused call is written nowhere. It is never
    refused for what it read.

    Raises
    ------
    PanelStopped
        When a file of the panel cannot be read, or the key does not number the cells of a batch
        from ``001``, each once. No file is written then.
    """
    panel = root / PANEL_PATH
    key = _cells_of((folder / KEY).read_text(encoding="utf-8"))
    prompt = (panel / PROMPT).read_bytes()
    calls = list(calls_taken(panel))
    made = {(call.reader, call.run, call.batch) for call in calls}
    taken: list[Call] = []
    reads: dict[Reader, list[PanelRead]] = defaultdict(list)
    refused: list[tuple[str, str]] = []
    for reader in Reader:
        for run, number in sorted(key):
            log = folder / log_name(reader, run, number)
            if (reader, run, number) in made or not log.exists():
                continue
            names = key[run, number]
            answer = answer_of(reader, run, number, len(names), prompt, folder, sessions)
            if isinstance(answer, CallRefused):
                refused.append((log.name, answer.why))
                continue
            day = date.fromtimestamp(log.stat().st_mtime)
            sha = Sha256(sha256(prompt).hexdigest())
            taken.append(Call(reader, run, model_of(reader, run, number), number, day, sha))
            reads[reader] += (
                PanelRead(name, run, text) for name, text in zip(names, answer, strict=True)
            )
    files = {panel / READS[reader]: _joined(panel, reader, new) for reader, new in reads.items()}
    for path, text in files.items():
        write_file(path, text)
    if taken:
        write_file(panel / CALLS, render_calls((*calls, *taken)))
    return Collected(tuple(taken), tuple(refused))


def _joined(panel: Path, reader: Reader, new: Sequence[PanelRead]) -> str:
    """Return a reader's file with its new reads, each in place of one held of its cell and run.

    Such a held read is of a call that ``runs.tsv`` does not list, from a collect that stopped
    before it wrote that file, and the call is now taken again.
    """
    text = _text_of(panel / READS[reader])
    held = loaded(load_reads(reader, text, None)) if text else ()
    again = {(each.cell, each.run) for each in new}
    return render_reads((*(each for each in held if (each.cell, each.run) not in again), *new))


def ink_command(deps: Deps, repo: RepoSnapshot, root: Path) -> Path:
    """Write the classifier's read of each cell of each batch, the score cells among the first's.

    Each batch is read from the scans as they stood before it, so the lines of a batch are the
    same whatever a later batch decides.

    Raises
    ------
    PanelStopped
        When a file of the panel cannot be read, or the archive lacks an envelope (`read_scans`).
    """
    panel = root / PANEL_PATH
    scored, cells = panel_cells(panel)
    score = [each.cell for each in scored]
    found: list[InkRead] = []
    for batch in range(1, max(each.batch for each in cells) + 1):
        scans = read_scans(deps, repo, score, cells, batch)
        found += ink_reads(deps.store, deps.pdf, scans, cells_read(score, cells, batch))
    target = panel / INK_READS
    write_file(target, render_ink_reads(found))
    return target


def panel_reads(panel: Path, cells: Sequence[PanelCell]) -> dict[PanelCell, CellReads]:
    """Read every read of each cell from the read files under `panel`.

    Raises
    ------
    PanelStopped
        When a reader lacks one of its reads of a cell. It names each such reader. Also when a file
        holds a line of a cell that is no score cell and in no batch.
    """
    score, batches = panel_cells(panel)
    known = {each.cell.name for each in (*score, *batches)}
    names = {cell.name for cell in cells}
    texts: dict[CellName, dict[ModelRun, str]] = defaultdict(dict)
    lacking = []
    for reader in Reader:
        text = _text_of(panel / READS[reader])
        every = loaded(load_reads(reader, text, known)) if text else ()
        reads = [each for each in every if each.cell in names]
        for each in reads:
            texts[each.cell][ModelRun(reader, each.run)] = each.text
        if missing := len(names) * len(RUNS) - len(reads):
            lacking.append(f"{MODELS[reader]} lacks {missing}")
    text = _text_of(panel / INK_READS)
    votes = {
        each.cell: each.glyphs for each in (loaded(load_ink_reads(text, known)) if text else ())
    }
    if missing := len(names - votes.keys()):
        lacking.append(f"the digit classifier lacks {missing}")
    if lacking:
        raise PanelStopped(f"the panel's reads are not all in: {', '.join(lacking)}")
    return {cell: CellReads(texts[cell.name], votes[cell.name]) for cell in cells}


def _text_of(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def scored_cells(panel: Path) -> tuple[ReadCell, ...]:
    """Return each scored cell with its reads.

    Raises
    ------
    PanelStopped
        When a file of the panel cannot be read, or `panel_reads` finds a read missing.
    """
    score, _ = panel_cells(panel)
    reads = panel_reads(panel, [each.cell for each in score])
    return tuple(ReadCell(each, reads[each.cell]) for each in score)


def decided_panel(
    panel: Path,
    checked: Sequence[CheckedEdition],
    readings: Iterable[CellReading],
    batch: int,
    thresholds: Thresholds,
) -> tuple[tuple[CheckedEdition, DecidedBatch], ...]:
    """Return each edition that prints a cell of a batch, with what the rule gives those cells.

    A batch is decided with each one from its `opening_batch` on. `checked` holds each such edition
    as it stood before that one, and `readings` the records of that checkout, as `before_the_panel`
    gives it. A cell that a person's record still gives a value there is not the rule's, so it goes
    to no decision and is never blank (clause 9 of section 16.6). The other reports of a
    cell come from its line of ``batch_cells.tsv``, so no other edition is asked for. The commands
    decide at `THRESHOLDS`. `DRAWN_BY` gives what batch 2 left when batch 3 was drawn.

    Raises
    ------
    PanelStopped
        When a file of the panel cannot be read, when `panel_reads` finds a read missing, or when
        `decide_batch` finds a row with too many combinations.
    """
    given = [each for each in readings if each.reading is not None]
    own = [
        each
        for each in panel_cells(panel)[1]
        if opening_batch(batch) <= each.batch <= batch
        and not any(
            record_reads(record, each.cell) and not is_read_again(each.cell.name, record)
            for record in given
        )
    ]
    reads = panel_reads(panel, [each.cell for each in own])
    found = []
    for edition in checked:
        tables = {
            (table.doc_sha256, str(table.id))
            for document in edition.parsed
            for table in document.tables
        }
        printed = {
            each: reads[each.cell]
            for each in own
            if (each.cell.name.doc_sha256, each.cell.name.table) in tables
        }
        if printed:
            decided = decide_batch(edition, printed, thresholds)
            if isinstance(decided, TooMany):
                raise PanelStopped(
                    f"the open cells of {decided.row} have {decided.combinations} combinations, "
                    "more than a decision tries"
                )
            found.append((edition, decided))
    return tuple(found)


def score_command(deps: Deps, repo: RepoSnapshot, root: Path) -> str:
    """Return the score page, from the read files and a parse and check of every edition.

    Raises
    ------
    PanelStopped
        When a file of the panel cannot be read or lacks a read, or when the thresholds that the
        setting half picks are not `THRESHOLDS`, since the page would then score another rule than
        the one that decides.
    """
    panel = root / PANEL_PATH
    _refuse_a_missing_file(panel)
    clauses = panel_clauses(root)
    cells = scored_cells(panel)
    _refuse_another_pick(cells)
    repo = before_the_panel(repo, panel_cells(panel)[1], 1)
    checked = check_all(run_parse(deps, repo), repo)
    first = decided_panel(panel, checked, _readings(repo), 1, THRESHOLDS)
    batch = [decision for _, decided in first for decision in decided.decisions]
    return score_page(cells, batch, repo.records, clauses)


def panel_clauses(root: Path) -> tuple[Rewritten, ...]:
    """Return each clause of the panel reading that the piece rewrote, from the checkout's texts.

    ``clauses_before.md`` is the section as it stood at the commit ``f09d0e1``, before the piece.
    """
    before = (root / PANEL_PATH / CLAUSES_BEFORE).read_text(encoding="utf-8")
    return rewritten_clauses(before, (root / DESIGN_PATH).read_text(encoding="utf-8"))


def panel_notes(panel: Path, records: RepoRecords) -> PanelNotes | None:
    """Return what the note on uncertain rows says, or None when no record is graded uncertain.

    Both counts come from the read files and need no parse: one of the scored cells of the scans of
    FY2008, and one of each cell of a batch whose record is graded proven. The score page does not
    give the second, which a later batch changes.

    Raises
    ------
    PanelStopped
        When a file of the panel cannot be read or lacks a read of a cell that is counted, or
        when the thresholds that the setting half picks are not `THRESHOLDS`.
    """
    own = [
        each for file in records.files for each in file.readings if isinstance(each, PanelReading)
    ]
    if not any(each.grade is Grade.UNCERTAIN for each in own):
        return None
    _refuse_a_missing_file(panel)
    cells = scored_cells(panel)
    _refuse_another_pick(cells)
    proven = [
        (line, Decimal(record.reading))
        for line in panel_cells(panel)[1]
        for record in own
        if record.grade is Grade.PROVEN and record_reads(record, line.cell)
    ]
    reads = panel_reads(panel, [line.cell for line, _ in proven])
    return PanelNotes(
        {each.id: each.others for each in own},
        count_grade(of_fy2008(cells), THRESHOLDS, Grade.UNCERTAIN),
        count_without_sums([(line, value, reads[line.cell]) for line, value in proven], THRESHOLDS),
    )


def refuse_unread_dashes(panel: Path, records: RepoRecords) -> None:
    """Stop a release for a record of a dash that the panel's reads of its cell do not all give.

    Where OCR read no word, such a record is all that makes the cell a dash, so each of the six
    reads must be two hyphens (decision 72). The parse reads no file of the panel, so the release
    makes this test and `datadesk check` does not.

    Raises
    ------
    PanelStopped
        When a read of the cell gives anything else or is missing, or when no batch holds the cell.
    """
    dashes = [
        each
        for file in records.files
        for each in file.readings
        if isinstance(each, ReviewedReading) and each.reading == _DASH
    ]
    if not dashes:
        return
    cells = [line.cell for line in panel_cells(panel)[1]]
    reads = panel_reads(panel, [c for c in cells if any(record_reads(each, c) for each in dashes)])
    read = [cell for cell, own in reads.items() if set(own.models.values()) == {_DASH}]
    if unread := [each.id for each in dashes if not any(record_reads(each, c) for c in read)]:
        raise PanelStopped(f"six reads of the panel do not give {_DASH} for {', '.join(unread)}")


def panel_approval(root: Path, planned: ReleasePlanned) -> Finding | None:
    """Return the ``panel_not_approved`` finding of a planned release, from the checkout's files.

    A file that is there and cannot be read stops the release as a missing one does.
    """
    panel = root / PANEL_PATH
    approval: Approval | Refused | None
    try:
        approval = load_approval((panel / APPROVAL).read_text(encoding="utf-8"))
    except FileNotFoundError:
        approval = None
    except (OSError, UnicodeDecodeError) as error:
        problem = Finding(Severity.BLOCK, "panel_unreadable", APPROVAL, type(error).__name__)
        approval = Refused((problem,))
    try:
        page = ManifestSha256(sha256((panel / SCORES).read_bytes()).hexdigest())
    except OSError:
        page = None
    return approval_problem(planned, approval, page)


def _refuse_another_pick(cells: Sequence[ReadCell]) -> None:
    if (pick := choose_thresholds(cells)) != THRESHOLDS:
        raise PanelStopped(f"the setting half picks {pick}, and the rule decides at {THRESHOLDS}")


def decide_command(deps: Deps, repo: RepoSnapshot, root: Path) -> str:
    """Return the record of each cell of the last batch that is the rule's, and write no file.

    The batches that are decided with it come with it (`opening_batch`). A cell that has taken its
    value from a record of the owner's since the batch was drawn gets none (clause 9 of section
    16.6). The one of `is_read_again` had a build's record then, and gets one while it has no
    record of a person.

    Raises
    ------
    PanelStopped
        When `decided_panel` stops.
    """
    panel = root / PANEL_PATH
    _refuse_a_missing_file(panel)
    signed = [
        reading
        for reading in _readings(repo)
        if reading.reading is not None and not isinstance(reading, PanelReading)
    ]
    cells = panel_cells(panel)[1]
    last = max(each.batch for each in cells)
    repo = before_the_panel(repo, cells, opening_batch(last))
    checked = check_all(run_parse(deps, repo), repo)
    readings = _readings(repo)
    decided = [each for _, each in decided_panel(panel, checked, readings, last, THRESHOLDS)]
    unsigned = [
        each
        for batch in decided
        for each in batch.decisions
        if not any(
            record_reads(reading, each.cell) and not is_read_again(each.cell.name, reading)
            for reading in signed
        )
    ]
    stems = {version.sha256: version.edition.stem() for version in repo.index.versions}
    doubts = {name: why for batch in decided for name, why in batch.doubts.items()}
    return render_panel(unsigned, readings, stems, doubts)


def _readings(repo: RepoSnapshot) -> list[CellReading]:
    return [reading for file in repo.records.files for reading in file.readings]


def _refuse_a_missing_file(panel: Path) -> None:
    """Stop before the parse of every edition, which takes minutes, when a model has no file."""
    if missing := [MODELS[reader] for reader in Reader if not (panel / READS[reader]).exists()]:
        raise PanelStopped(f"the panel has no reads of {' and '.join(missing)}")


def ink_reads(
    store: ObjectStore, pdf: PdfReader, scans: PanelScans, cells: Sequence[PanelCell]
) -> tuple[InkRead, ...]:
    """Return the classifier's read of each cell, from the known digits of the cell's own report."""
    files = {cell.name.doc_sha256 for cell in cells}
    grids: dict[CellName, tuple[int, ...]] = {}
    known: dict[Sha256, list[KnownDigit]] = defaultdict(list)
    for (sha, number), page in _drawn(
        store, pdf, scans.turns, [at for at in scans.clear if at[0] in files]
    ):
        ink = page.point(lambda value: 255 if value < _INK else 0)
        words = scans.clear[sha, number]
        advance = _advance(ink, words)
        if advance is None:
            continue
        for word in words:
            digits = [glyph for glyph in word.text if is_digit_glyph(glyph)]
            if (cut := _cut(ink, word.box, word.text, advance)) is not None:
                known[sha] += map(KnownDigit, digits, cut)
        for cell in cells:
            if (cell.name.doc_sha256, cell.page) == (sha, number):
                cut = _cut(ink, cell.box, cell.seen, advance)
                grids[cell.name] = () if cut is None else cut
    reads = []
    for cell in cells:
        glyphs = tuple(
            count_votes(grid, known[cell.name.doc_sha256]) for grid in grids.get(cell.name, ())
        )
        read = glyphs and ink_text(cell, glyphs, column_of(cell.name)) is not None
        reads.append(InkRead(cell.name, glyphs if read else None))
    return tuple(reads)


def _drawn(
    store: ObjectStore, pdf: PdfReader, turns: Mapping[PageAt, Turn], pages: Iterable[PageAt]
) -> Iterator[tuple[PageAt, Image.Image]]:
    """Draw each page in gray at `OCR_DPI`, the scans' own resolution, one at a time."""
    for sha, numbered in groupby(sorted(pages), key=lambda at: at[0]):
        data = retried(partial(store.get, pdf_key(sha)))
        if (held := sha256(data).hexdigest()) != sha:
            raise IntegrityError(f"{pdf_key(sha)} holds bytes of sha256 {held}")
        for at in numbered:
            png = pdf.render(data, at[1], OCR_DPI, turns[at]).png
            yield at, Image.open(BytesIO(png)).convert("L")


@dataclass(frozen=True, slots=True)
class _Piece:
    """A run of inked columns of a word, in pixels of its crop, with the rows its ink spans."""

    left: int
    right: int
    top: int
    bottom: int


def _crop(ink: Image.Image, box: Box, widest: float) -> Image.Image:
    """Cut out a word, less each printed rule: a row whose ink runs as wide as `widest`."""
    left, top, right, bottom = panel_pixels(box, OCR_DPI)
    crop = ink.crop((left - 3, top - 1, right + 3, bottom + 1))
    width, height = crop.size
    data = bytearray(crop.tobytes())
    for start in range(0, width * height, width):
        row = bytes(data[start : start + width])
        if len(max(row.split(b"\x00"))) >= min(width, widest):
            data[start : start + width] = bytes(width)
    return Image.frombytes("L", crop.size, bytes(data))


def _pieces(crop: Image.Image) -> list[_Piece]:
    """Cut a word at its columns with no ink, and drop its specks."""
    data = crop.tobytes()
    inked = [x for x in range(crop.width) if any(data[x :: crop.width])]
    runs = groupby(enumerate(inked), key=lambda each: each[1] - each[0])
    columns = [[x for _, x in run] for _, run in runs]
    pieces = [_piece(crop, run[0], run[-1] + 1) for run in columns]
    return [piece for piece in pieces if piece is not None]


def _without_marks(crop: Image.Image, advance: float) -> Image.Image:
    """Blank each column whose ink is all low on the line, so a comma parts from its neighbours.

    A digit is about 1.3 advances high, and a comma that blurs into the digits beside it starts
    lower than `_LOW` of an advance (Table O-2 of FY2008 Q2).
    """
    found = _pieces(crop)
    if not found:
        return crop
    data = bytearray(crop.tobytes())
    low = round(min(piece.top for piece in found) + _LOW * advance)
    for x in range(crop.width):
        if not any(data[x : low * crop.width : crop.width]):
            data[x :: crop.width] = bytes(len(data[x :: crop.width]))
    return Image.frombytes("L", crop.size, bytes(data))


def _piece(crop: Image.Image, left: int, right: int) -> _Piece | None:
    """Return the piece of ink between two columns, or None for a speck."""
    part = crop.crop((left, 0, right, crop.height))
    bounds = part.getbbox()
    if bounds is None or part.histogram()[255] < _SPECK:
        return None
    return _Piece(left + bounds[0], left + bounds[2], bounds[1], bounds[3])


def _advance(ink: Image.Image, words: Sequence[Word]) -> float | None:
    """Return the font's advance for a digit on one page, in pixels, or None when no word shows it.

    It is the middle one of what the words of two or more digits give, each from the width of its
    ink. That width is an advance for each digit and the part of one that `_MARKS` gives for each
    mark, less the blank at the two ends.
    """
    found = []
    for word in words:
        steps = sum(_MARKS.get(glyph, 1) for glyph in word.text) - _BEARING
        bounds = _crop(ink, word.box, float("inf")).getbbox()
        if bounds is not None and steps > 1:
            found.append((bounds[2] - bounds[0]) / steps)
    return median(found) if found else None


def _cut(ink: Image.Image, box: Box, text: str, advance: float) -> tuple[int, ...] | None:
    """Return the grid of each digit glyph of a word, or None when the ink has another count.

    Two pieces that together are no wider than a digit are one broken glyph, and a piece as wide
    as several digits is cut at the font's advance, each time where the ink is thinnest. A piece
    under `_SMALL` of the tallest is a point or a comma.
    """
    crop = _without_marks(_crop(ink, box, 3 * advance), advance)
    joined: list[_Piece] = []
    for piece in _pieces(crop):
        if joined and piece.right - joined[-1].left <= _BROKEN * advance:
            last = joined.pop()
            piece = _Piece(
                last.left, piece.right, min(last.top, piece.top), max(last.bottom, piece.bottom)
            )
        joined.append(piece)
    tallest = max((piece.bottom - piece.top for piece in joined), default=0)
    tall: list[_Piece] = []
    for piece in joined:
        if piece.bottom - piece.top >= _SMALL * tallest:
            tall += _parted(crop, piece, advance)
    wanted = [glyph for glyph in text if is_digit_glyph(glyph) or glyph in "()"]
    if len(tall) != len(wanted):
        return None
    return tuple(
        _grid(crop, piece)
        for piece, glyph in zip(tall, wanted, strict=True)
        if is_digit_glyph(glyph)
    )


def _parted(crop: Image.Image, piece: _Piece, advance: float) -> list[_Piece]:
    """Cut a piece of touching digits into one piece for each digit."""
    width = piece.right - piece.left
    count = max(1, round(width / advance + _BEARING))
    reach = max(1, round(advance / 5))
    cuts = [piece.left]
    for index in range(1, count):
        near = round(piece.left + width * index / count)
        columns = range(near - reach, near + reach + 1)
        cuts.append(
            min(
                columns,
                key=lambda x: (
                    crop.crop((x, 0, x + 1, crop.height)).histogram()[255],
                    abs(x - near),
                ),
            )
        )
    parts = [_piece(crop, a, b) for a, b in zip(cuts, (*cuts[1:], piece.right), strict=True)]
    return [part for part in parts if part is not None]


def _grid(crop: Image.Image, piece: _Piece) -> int:
    """Scale a glyph to the grid's height, its shape kept, and hold the points as one integer."""
    width, height = _GRID
    glyph = crop.crop((piece.left, piece.top, piece.right, piece.bottom))
    across = min(width, max(1, round(glyph.width * height / glyph.height)))
    grid = Image.new("L", _GRID)
    grid.paste(glyph.resize((across, height), Image.Resampling.BOX), ((width - across) // 2, 0))
    black = "".join("1" if value >= _INK else "0" for value in grid.tobytes())
    return int(black, 2)


def answer_of(
    reader: Reader, run: int, batch: int, count: int, prompt: bytes, folder: Path, sessions: Path
) -> tuple[str, ...] | CallRefused:
    """Return the read of each of the `count` numbers of one call, or why the call is refused.

    `folder` holds the batch folders and the logs of a draw. The batch folder must hold `prompt`.
    """
    place = folder / batch_folder(run, batch, prompt)
    if not place.is_dir():
        return CallRefused("the draw has no folder of this prompt")
    if (place / PROMPT).read_bytes() != prompt:
        return CallRefused("the batch holds another prompt")
    log = folder / log_name(reader, run, batch)
    model = model_of(reader, run, batch)
    return _answered(reader, log, place.resolve(), numbers(count), sessions, model)


def _answered(
    reader: Reader, log: Path, folder: Path, named: Sequence[str], sessions: Path, model: str
) -> tuple[str, ...] | CallRefused:
    """Return the read of each number of one call, or why the call is refused.

    `folder` is the batch folder's real path, where the reader's own log must say that it ran. So a
    log of another batch, run or prompt is refused. `model` is the one that `model_of` gives it.
    """
    text = log.read_text(encoding="utf-8")
    match reader:
        case Reader.ASTRA | Reader.SOL:
            answer = codex_answer(text)
            if isinstance(answer, CodexAnswer):
                files = sorted(sessions.rglob(f"*{answer.thread}.jsonl"))
                if len(files) != 1:
                    return CallRefused("the call's thread has no one session file")
                session = codex_session(files[0].read_text(encoding="utf-8"))
                if isinstance(session, CallRefused):
                    return session
                if session.models != {model}:
                    named = ", ".join(sorted(session.models))
                    return CallRefused(f"the session names the models {named}")
                if session.folders != {str(folder)}:
                    return CallRefused("the session is of a call in another folder")
        case Reader.OPUS:
            images = [f"{number}.png" for number in named]
            answer = claude_answer(text, str(folder), images, model)
        case _:
            assert_never(reader)
    match answer:
        case CallRefused():
            return answer
        case Answer(text=said) | CodexAnswer(text=said):
            return parse_answer(said, len(named))
        case _:
            assert_never(answer)


def log_name(reader: Reader, run: int, batch: int) -> str:
    """Return the name of a call's log, such as ``astra_r1_b01.jsonl``."""
    return f"{reader}_{batch_name(run, batch)}.jsonl"


def calls_taken(panel: Path) -> tuple[Call, ...]:
    """Return each line of ``runs.tsv``, or none before the first `collect` writes it."""
    path = panel / CALLS
    return loaded(load_calls(path.read_text(encoding="utf-8"))) if path.exists() else ()


def loaded[T](records: tuple[T, ...] | Refused) -> tuple[T, ...]:
    """Return a loader's records, or stop the command with each of its findings."""
    match records:
        case Refused(findings=findings):
            said = "; ".join(f"{f.code} {f.subject}: {f.message}" for f in findings)
            raise PanelStopped(said)
        case tuple():
            return records
        case _:
            assert_never(records)


def write_file(target: Path, text: str) -> None:
    """Write a file through a temporary one with a fixed name in its folder."""
    target.parent.mkdir(parents=True, exist_ok=True)
    written = target.with_name(f".{target.name}.tmp")
    written.write_text(text, encoding="utf-8", newline="")
    written.replace(target)
