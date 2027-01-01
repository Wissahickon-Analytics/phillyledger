"""The two commands of a batch of the panel that has its records: its failing sums, and its page.

`sums_command` calls no model, as no command of `run_panel` does. Its first run draws the calls and
prints the line of each. Its next, with every log in, writes ``sum_checks.tsv``. From then on it
says what becomes of each sum (shape 6 of docs/plans/panel-fy2008.md). `page_command` writes the
list of the figures that other reports print otherwise, and returns the page (shape 7).
"""

from collections.abc import Container, Mapping, Sequence
from dataclasses import astuple, replace
from datetime import date
from hashlib import sha256
from pathlib import Path
from typing import assert_never

from checkedtables.records import PanelReading
from checkedtables.refs import Sha256
from datadesk.core.acks_migrate import render_acks
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.domain import ArchiveIndex
from datadesk.core.panel.cells import (
    BatchCell,
    BatchKind,
    calls_of,
    cells_read,
    last_reads,
    opening_batch,
    panel_scans,
    record_reads,
    scanned_cells,
    without_later_additions,
)
from datadesk.core.panel.page import PageEdition, batch_page, other_figures
from datadesk.core.panel.reads import (
    RUNS,
    Batch,
    CallRefused,
    CellName,
    PanelCell,
    Reader,
    numbers,
    plan_batches,
)
from datadesk.core.panel.rule import named, other_reports
from datadesk.core.panel.sums import (
    CitysOwn,
    HeldOperand,
    Holds,
    OpenSum,
    ReadsUncertain,
    SumCheck,
    blind_reads,
    open_sums,
    second_pass,
    third_batch,
    unfit,
    unread_operands,
)
from datadesk.core.records import AcksFile
from datadesk.core.release.plan import edition_rows
from datadesk.shell.loaders.panel import (
    BATCH_CELLS,
    OTHER_FIGURES,
    READS,
    SUM_CHECKS,
    load_other_figures,
    load_reads,
    load_sum_checks,
    render_batch_cells,
    render_other_figures,
    render_sum_checks,
)
from datadesk.shell.ports import Deps
from datadesk.shell.run_panel import (
    KEY,
    PANEL_PATH,
    PanelStopped,
    answer_of,
    call_line,
    calls_taken,
    loaded,
    log_name,
    panel_cells,
    refuse_a_used_folder,
    write_batches,
    write_file,
)
from datadesk.shell.run_parse import run_parse

SUMS_PROMPT = "sum_check_prompt.md"
_CHECKED_PIECE = 2


def sums_command(
    deps: Deps, repo: RepoSnapshot, root: Path, folder: Path, sessions: Path
) -> tuple[str, ...]:
    """Draw the second pass of the last piece, or say what becomes of its sums, in lines to print.

    Run it once the last batch has its records. It takes every edition of the reports that the piece
    reads, one with no drawn cell too. The first lines name each acknowledgment that no longer fits
    (`unfit`). Those are left out of all that follows, so their sums are open.

    The piece of the second batch is checked first. The checkout has no ``sum_checks.tsv`` then. A
    `folder` that is empty or not there gets the image of each operand, and the lines are those of
    the calls to make. A `folder` that a draw filled must hold the log of every call, whose answers
    become that file. Once it is there, each number that the check reads otherwise, and each that it
    frees, goes in ``batch_cells.tsv`` as the third batch.

    A later piece has no check and leaves `folder` as it is. While it has one batch, `second_pass`
    gives the next. A score cell that a second pass frees is among its cells, and no reader is asked
    for it again. When there is no cell to draw, the lines are, for each edition, each sum that
    holds it and then the acknowledgments file of its other open sums, the City's own and those that
    read an uncertain cell alike.

    Raises
    ------
    PanelStopped
        When a file of the panel cannot be read, when a draw's folder is inside the checkout or
        holds a file, or when a log is missing or refused, which stops before a file is written.
    """
    panel = root / PANEL_PATH
    score, cells = panel_cells(panel)
    last = max(each.batch for each in cells)
    first = opening_batch(last)
    parsed = run_parse(deps, repo)
    checked = check_all(parsed, repo)
    editions = _of_its_reports(checked, cells, first)
    left_out = [(own, name) for own in editions for name in sorted(unfit(own))]
    told = [f"unfit {own.dataset} {own.version.edition.id()}: {name}" for own, name in left_out]
    if left_out:
        repo = replace(repo, acks=_without(repo.acks, {name for _, name in left_out}))
        checked = check_all(parsed, repo)
        editions = _of_its_reports(checked, cells, first)
    path = panel / SUM_CHECKS
    operands = {each.cell.name: each for own in editions for each in unread_operands(own)}
    if first == _CHECKED_PIECE and operands and not path.exists():
        calls = plan_batches([each.cell for each in operands.values()], 1)
        prompt = (panel / SUMS_PROMPT).read_bytes()
        key = _key(calls, operands)
        if not (folder / KEY).exists():
            refuse_a_used_folder(root, folder)
            write_file(folder / KEY, key)
            _draw(deps, repo, parsed, calls, operands, prompt, folder)
            lines = (call_line(Reader.ASTRA, each, prompt, folder.resolve()) for each in calls)
            return (*told, *lines)
        if (folder / KEY).read_text(encoding="utf-8") != key:
            raise PanelStopped(f"the draw in {folder} is of other cells or other values")
        found = _collected(calls, operands, prompt, folder, sessions)
        write_file(path, render_sum_checks(found))
    checks = _sum_checks(panel)
    scored = [each.cell for each in score]
    read = frozenset(each.name for each in scored)
    drawn = frozenset(each.cell.name for each in cells)
    added: dict[PanelCell, BatchKind] = {}
    for own in editions:
        spec = repo.catalog.dataset(own.dataset)
        if first == _CHECKED_PIECE:
            added |= third_batch(own, spec, checks, read, drawn)
        elif last == first:
            added |= second_pass(own, spec, read, drawn)
    if not added:
        sums = open_sums_of(panel, repo, editions)
        fates = (
            line for own, each in zip(editions, sums, strict=True) for line in _fates(own, each)
        )
        return (*told, *fates)
    notes = [note for file in repo.records.files for note in file.notes]
    reports = other_reports(checked, notes, frozenset(cell.name for cell in added))
    number = last + 1
    readings = [reading for file in repo.records.files for reading in file.readings]
    new = [
        BatchCell(
            number,
            kind,
            cell,
            next((each.id for each in readings if record_reads(each, cell)), None),
            reports[cell.name],
        )
        for cell, kind in added.items()
    ]
    write_file(panel / BATCH_CELLS, render_batch_cells((*cells, *new)))
    asked = len(cells_read(scored, new, number))
    return (
        *told,
        f"wrote batch {number} to {BATCH_CELLS}. Cells to decide: {len(new)}. Cells to read first:"
        f" {asked}",
    )


def page_command(deps: Deps, repo: RepoSnapshot, root: Path) -> str:
    """Write ``other_figures.tsv`` from a parse and check of every edition, and return the page.

    Both are of the last piece, drawn from its `piece_repo`. The lines of an earlier piece stay as
    that piece left them, since a report that a later piece adds would change them.

    Raises
    ------
    PanelStopped
        When a file of the panel cannot be read.
    """
    panel = root / PANEL_PATH
    cells = panel_cells(panel)[1]
    first = opening_batch(max(each.batch for each in cells))
    repo = piece_repo(repo, cells)
    checked = check_all(run_parse(deps, repo), repo)
    editions = _of_the_piece(checked, cells, first)
    notes = [note for file in repo.records.files for note in file.notes]
    names = [shown.name for each in editions for _, shown in scanned_cells(each).values()]
    reports = other_reports(checked, notes, frozenset(names))
    figures = [figure for each in editions for figure in other_figures(each, reports)]
    path = panel / OTHER_FIGURES
    held = loaded(load_other_figures(path.read_text(encoding="utf-8"))) if path.exists() else ()
    tables = {(name.doc_sha256, name.table) for name in names}
    earlier = [each for each in held if (each.cell.doc_sha256, each.cell.table) not in tables]
    write_file(path, render_other_figures((*earlier, *figures)))
    return piece_page(panel, repo, checked, first)


def piece_repo(repo: RepoSnapshot, cells: Sequence[BatchCell]) -> RepoSnapshot:
    """Return the checkout that the page and the figures of the last piece of `cells` come from.

    It leaves out the unread places of a file, a file archived after the piece, and a table of the
    scans whose pages were declared after it, until a batch is drawn with them
    (`without_later_additions`). The first two each add a report of the piece's figures.
    """
    return without_later_additions(repo, max(each.batch for each in cells) + 1)


def piece_page(
    panel: Path, repo: RepoSnapshot, checked: Sequence[CheckedEdition], first: int
) -> str:
    """Return the page of the piece whose first batch is `first`, with its second pass.

    It is built from the files under `panel` and from `checked`, which need hold only the editions
    that print a cell of the piece.
    """
    score, cells = panel_cells(panel)
    notes = [note for file in repo.records.files for note in file.notes]
    others = _others(repo)
    of_the_piece = _of_the_piece(checked, cells, first)
    editions = []
    for each, sums in zip(of_the_piece, open_sums_of(panel, repo, of_the_piece), strict=True):
        spec = repo.catalog.dataset(each.dataset)
        rows = len(edition_rows(each, spec, notes)) if each.gate.passed else 0
        editions.append(PageEdition(each, rows, others, sums))
    figures = loaded(load_other_figures((panel / OTHER_FIGURES).read_text(encoding="utf-8")))
    own = [each for each in cells if opening_batch(each.batch) == first]
    asked = [
        call
        for number in sorted({each.batch for each in own})
        for run in RUNS
        for call in calls_of([each.cell for each in score], cells, number, run)
    ]
    return batch_page(editions, own, asked, calls_taken(panel), _sum_checks(panel), figures)


def open_sums_of(
    panel: Path, repo: RepoSnapshot, editions: Sequence[CheckedEdition]
) -> list[tuple[OpenSum, ...]]:
    """Return what `open_sums` says of each edition, from the files under `panel` and the records.

    The check of the sums decides for the reports of the piece that has one, whatever a blind read
    of theirs gives. The blind reads decide for any other (`BlindReads`).

    Raises
    ------
    PanelStopped
        When a file of the panel cannot be read.
    """
    score, cells = panel_cells(panel)
    scored, calls = [each.cell for each in score], calls_taken(panel)
    held = {
        reader: loaded(load_reads(reader, path.read_text(encoding="utf-8"), None))
        for reader in Reader
        if (path := panel / READS[reader]).exists()
    }
    blind = blind_reads(scored, cells, calls, held)
    checks, others = _sum_checks(panel), _others(repo)
    read, has_a_check = last_reads(scored, cells, calls), _reports(cells, _CHECKED_PIECE)
    return [
        open_sums(each, checks if each.version.sha256 in has_a_check else blind, read, others)
        for each in editions
    ]


def _others(repo: RepoSnapshot) -> dict[str, tuple[str, ...]]:
    """Return the other candidates of each panel record, by its id."""
    readings = [reading for file in repo.records.files for reading in file.readings]
    return {each.id: each.others for each in readings if isinstance(each, PanelReading)}


def _without(acks: Sequence[AcksFile], names: Container[str]) -> tuple[AcksFile, ...]:
    """Return the acknowledgments files with none of the named ones."""
    return tuple(
        replace(file, acknowledgments=kept)
        for file in acks
        if (kept := tuple(ack for ack in file.acknowledgments if ack.id not in names))
    )


def _of_the_piece(
    checked: Sequence[CheckedEdition], cells: Sequence[BatchCell], first: int
) -> list[CheckedEdition]:
    """Return each edition that prints a cell of the piece whose first batch is `first`."""
    own = {
        (each.cell.name.doc_sha256, each.cell.name.table)
        for each in cells
        if opening_batch(each.batch) == first
    }
    found = [
        edition
        for edition in checked
        if any(
            (table.doc_sha256, str(table.id)) in own
            for document in edition.parsed
            for table in document.tables
        )
    ]
    return sorted(found, key=lambda each: (each.dataset, each.version.edition.id()))


def _of_its_reports(
    checked: Sequence[CheckedEdition], cells: Sequence[BatchCell], first: int
) -> list[CheckedEdition]:
    """Return each edition of a report with a cell of the piece whose first batch is `first`."""
    own = _reports(cells, first)
    found = [edition for edition in checked if edition.version.sha256 in own]
    return sorted(found, key=lambda each: (each.dataset, each.version.edition.id()))


def _reports(cells: Sequence[BatchCell], first: int) -> frozenset[Sha256]:
    """Return the file of each report that the piece whose first batch is `first` reads."""
    return frozenset(
        each.cell.name.doc_sha256 for each in cells if opening_batch(each.batch) == first
    )


def _sum_checks(panel: Path) -> dict[CellName, SumCheck]:
    path = panel / SUM_CHECKS
    held = loaded(load_sum_checks(path.read_text(encoding="utf-8"))) if path.exists() else ()
    return {each.cell: each for each in held}


def _key(calls: Sequence[Batch], operands: Mapping[CellName, HeldOperand]) -> str:
    """Return the key of a draw: the cell and the held value of each number of each call."""
    return "".join(
        "\t".join((call.name, number, *astuple(cell.name), str(operands[cell.name].held))) + "\n"
        for call in calls
        for number, cell in zip(numbers(len(call.cells)), call.cells, strict=True)
    )


def _draw(
    deps: Deps,
    repo: RepoSnapshot,
    parsed: Sequence[ParsedDocument],
    calls: Sequence[Batch],
    operands: Mapping[CellName, HeldOperand],
    prompt: bytes,
    folder: Path,
) -> None:
    """Draw each operand as the panel draws a cell, with the value that the edition holds."""
    files = {name.doc_sha256 for name in operands}
    index = ArchiveIndex(tuple(each for each in repo.index.versions if each.sha256 in files))
    scans = panel_scans(
        [each for each in parsed if each.version.sha256 in files],
        replace(repo, index=index),
        frozenset(operands),
    )
    held = {name: f"our table holds {each.held:,}" for name, each in operands.items()}
    write_batches(deps.store, deps.pdf, scans, calls, prompt, folder, held)


def _collected(
    calls: Sequence[Batch],
    operands: Mapping[CellName, HeldOperand],
    prompt: bytes,
    folder: Path,
    sessions: Path,
) -> list[SumCheck]:
    """Take the answer of every call of a draw, or stop with each log that is missing or refused."""
    found: list[SumCheck] = []
    refused: list[str] = []
    sha = Sha256(sha256(prompt).hexdigest())
    for call in calls:
        log = folder / log_name(Reader.ASTRA, call.run, call.number)
        if not log.exists():
            refused.append(f"{log.name}: there is no log")
            continue
        answer = answer_of(
            Reader.ASTRA, call.run, call.number, len(call.cells), prompt, folder, sessions
        )
        if isinstance(answer, CallRefused):
            refused.append(f"{log.name}: {answer.why}")
            continue
        day = date.fromtimestamp(log.stat().st_mtime)
        for cell, text in zip(call.cells, answer, strict=True):
            own = operands[cell.name]
            found.append(SumCheck(cell.name, own.held, own.sums, text, call.number, day, sha))
    if refused:
        raise PanelStopped(f"the check of the sums is not all in: {'; '.join(refused)}")
    return found


def _fates(edition: CheckedEdition, sums: Sequence[OpenSum]) -> list[str]:
    """Return the acknowledgments file of an edition, and a line for each sum that holds it."""
    key = edition.version.edition
    acks, holds = [], []
    for each in sums:
        match each:
            case CitysOwn(acknowledgment=ack) | ReadsUncertain(acknowledgment=ack):
                acks.append(ack)
            case Holds(failure=failure, why=why):
                holds.append(f"holds {edition.dataset} {key.id()}: {named(failure)}: {why}")
            case _:
                assert_never(each)
    written = [f"# {edition.dataset}/{key.stem()}.toml\n{render_acks(acks)}"] if acks else []
    return [*holds, *written]
