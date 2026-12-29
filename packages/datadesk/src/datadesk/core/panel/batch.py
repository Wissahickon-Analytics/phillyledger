"""The order in which the panel rule decides a batch, so each record rests on those before it.

Design section 16.6 leaves the order open, and shapes 4 and 9 of docs/plans/panel-fy2008.md give it,
with the start of decision 67 between the rounds of shape 4 and the cells that they leave.
`decide` in `rule` decides one cell, and `choose_together` in `joint` the open cells of a row. This
module says which cells a step decides and which records stand when it does.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from checkedtables.cells import Amount, Cell, Unreadable
from checkedtables.checks.engine import Outcome
from checkedtables.kinds import Grade, SourceKind
from checkedtables.refs import WordRef
from checkedtables.table import RowKey, Severity, TableId
from datadesk.core.checks.run import (
    CheckedEdition,
    cells_read,
    unpinned_cells,
    with_cells,
)
from datadesk.core.panel.cells import PANEL_READINGS, BatchCell, BatchKind, blank_cell, column_of
from datadesk.core.panel.joint import OpenCell, TooMany, choose_together, failing
from datadesk.core.panel.reads import CellName
from datadesk.core.panel.rule import (
    Candidate,
    CellReads,
    Chosen,
    Decided,
    Decision,
    JointChoice,
    ModelRun,
    NoCandidate,
    Sums,
    Thresholds,
    beside,
    candidates,
    decide,
    glyphs_of,
    listed,
    named,
    start_from_reads,
    sums_of,
    try_candidates,
)
from datadesk.core.release.proof import CellAt

type Step = tuple[Decision, ...]


@dataclass(frozen=True, slots=True)
class DecidedBatch:
    """What the rule gives the cells of one batch in one edition, and how it came to it.

    Attributes
    ----------
    doubts : Mapping[CellName, str]
        Why each doubted number that is now the rule's lost the number the scan read, as a sentence.
        A doubted number that is not here keeps that number and takes no record.
    steps : tuple[Step, ...]
        The decisions of each step, in the order taken. Those of one step rest on the records that
        the steps before it left. A step may replace the record that an earlier one gave a cell. One
        that a joint choice takes holds each cell whose value it changed.
    decisions : tuple[Decision, ...]
        The last decision on each cell that is the rule's, in the order the batch gives them.
    """

    doubts: Mapping[CellName, str]
    steps: tuple[Step, ...]
    decisions: tuple[Decision, ...]


@dataclass(frozen=True, slots=True)
class _Own:
    """A cell of the batch, with what no step changes.

    Attributes
    ----------
    found : tuple[Candidate, ...]
        Every value that its reads allow.
    beside : frozenset[CellAt]
        Each cell that a result which reads the cell reads, the cell among them.
    """

    cell: BatchCell
    reads: CellReads
    found: tuple[Candidate, ...]
    at: CellAt
    beside: frozenset[CellAt]


@dataclass(frozen=True, slots=True)
class _State:
    """What one step hands to the next: the edition with each record so far in its cell.

    Attributes
    ----------
    edition : CheckedEdition
        The results are those of its cells as they stand. The findings and the gate stay the ones
        it was given, and nothing here reads them.
    sums : Sums
        Its checks, its tables and its unsure cells.
    records : Mapping[CellAt, Decision]
        The decision whose record each cell holds.
    steps : tuple[Step, ...]
        The steps so far.
    """

    edition: CheckedEdition
    sums: Sums
    records: Mapping[CellAt, Decision]
    steps: tuple[Step, ...]


def decide_batch(
    edition: CheckedEdition, cells: Mapping[BatchCell, CellReads], thresholds: Thresholds
) -> DecidedBatch | TooMany:
    """Decide the cells of a batch that one edition prints, each on the records before it.

    First each doubted number that its reads put in question goes blank. It and each freed cell
    that then has no proof are the rule's. Rounds then decide every cell with no record, and each
    one that is proven or agreed takes its record, while a round settles one. Each cell left whose
    six model reads give one value then takes that value as uncertain, all at once, and the rounds
    run again (decision 67). The cells still left take their records one at a time, by the sha256 of
    their names. The last pass decides again each cell that a failing result reads, of any severity,
    and each proven cell whose proof no longer stands, until a pass changes no record.

    Then the open cells of each row are chosen together (`choose_together`), row after row, until no
    row takes a combination. A cell is open when it is uncertain, or a doubted number that keeps the
    scan's. The rounds and the last pass run again over the cells that no joint choice changed, and
    then the joint choice, until it takes nothing.

    Parameters
    ----------
    edition : CheckedEdition
        The edition with every record that stood before the batch, and none of the batch.
    cells : Mapping[BatchCell, CellReads]
        The batch's cells in this edition with their reads. Each brings its own other reports.

    Returns
    -------
    DecidedBatch or TooMany
        `TooMany` when a row with a failing result has more combinations than a joint choice tries,
        so no record of the batch is decided.

    Raises
    ------
    ValueError
        When the records of an earlier pass, or of an earlier joint choice, return, so that none
        would be the last. Also when a joint choice leaves no fewer results of the edition failing.
    KeyError
        When the edition does not print a cell.
    """
    doubts = _doubts(edition, cells, thresholds)
    places = [_place(edition, name) for name in doubts]
    before = with_cells(
        edition, {at: blank_cell(_cell_at(edition, at), "doubted") for at in places}
    )
    own = _own_cells(before, cells, thresholds)
    state = _each_decided(_State(before, sums_of(before), {}, ()), own, doubts, thresholds)
    seen = [state.records]
    while (chosen := _chosen_together(state, own)) is not state:
        if isinstance(chosen, TooMany):
            return chosen
        state = _each_decided(chosen, own, doubts, thresholds)
        if state.records in seen:
            raise ValueError("the batch returned to the records of an earlier joint choice")
        seen.append(state.records)
    last = {decision.cell.name: decision for decision in state.records.values()}
    decisions = tuple(last[each.cell.name] for each in cells if each.cell.name in last)
    chosen_too = {
        each.cell.name: f"The scan's {each.cell.seen} is in doubt: the open cells of its row leave"
        " fewer results failing with another number."
        for each in cells
        if each.kind is BatchKind.DOUBTED and each.cell.name in last.keys() - doubts.keys()
    }
    return DecidedBatch(doubts | chosen_too, state.steps, decisions)


def _own_cells(
    edition: CheckedEdition, cells: Mapping[BatchCell, CellReads], thresholds: Thresholds
) -> tuple[_Own, ...]:
    """Return the cells of the batch by the sha256 of their names.

    `edition` has the doubted numbers blank.
    """
    places = {
        _place(edition, each.cell.name): each
        for each in sorted(cells, key=lambda each: each.cell.name.order)
    }
    word = WordRef(edition.version.sha256, 1, 0)
    filled = Amount(Decimal(0), "0", (word,), SourceKind.OCR)
    results = with_cells(edition, dict.fromkeys(places, filled)).report.results
    together: dict[CellAt, set[CellAt]] = {at: {at} for at in places}
    for read in map(cells_read, results):
        for at in read & together.keys():
            together[at] |= read
    return tuple(
        _Own(
            each,
            reads := cells[each],
            candidates(glyphs_of(each.cell, reads, thresholds.ink), column_of(each.cell.name)),
            at,
            frozenset(together[at]),
        )
        for at, each in places.items()
    )


def _each_decided(
    state: _State,
    own: Sequence[_Own],
    doubts: Mapping[CellName, str],
    thresholds: Thresholds,
) -> _State:
    """Decide each cell of the rule in the order of shape 4, with the start of decision 67.

    A freed cell is the rule's once no check pins it. A cell that a joint choice changed keeps its
    record.
    """
    unpinned = unpinned_cells(state.edition.parsed, state.edition.report)
    ruled = [
        each
        for each in own
        if each.at in state.records
        or each.at in unpinned
        or each.cell.kind is BatchKind.RULE
        or each.cell.cell.name in doubts
    ]
    state = _settling_rounds(state, ruled, thresholds)
    if starts := _starts(state, ruled, thresholds):
        state = _settling_rounds(_after(state, starts), ruled, thresholds)
    for each in ruled:
        if each.at not in state.records:
            state = _after(state, {each.at: _decided(state, each, thresholds)})
    return _last_passes(state, ruled, thresholds)


def _starts(state: _State, own: Sequence[_Own], thresholds: Thresholds) -> dict[CellAt, Decided]:
    """Return the record that each cell with none starts from, where its six reads give one value.

    Each is decided on the same records, so no start rests on another.
    """
    found = {}
    for each in own:
        if each.at in state.records:
            continue
        decision = _decided(state, each, thresholds)
        if isinstance(decision, Decided) and (start := start_from_reads(decision)):
            found[each.at] = start
    return found


def _settling_rounds(state: _State, own: Sequence[_Own], thresholds: Thresholds) -> _State:
    """Give each cell that a round settles its record, until a round settles none.

    A cell is settled when it is proven or agreed. A round decides each one that is not, but for one
    that a joint choice changed.
    """
    while settled := {
        each.at: decision
        for each in own
        if not _is_settled(record := state.records.get(each.at))
        and not isinstance(record, Chosen)
        and _is_settled(decision := _decided(state, each, thresholds))
    }:
        state = _after(state, settled)
    return state


def _is_settled(decision: Decision | None) -> bool:
    return isinstance(decision, Decided) and decision.grade is not Grade.UNCERTAIN


def _last_passes(state: _State, own: Sequence[_Own], thresholds: Thresholds) -> _State:
    """Decide again each cell whose record no longer stands, until a whole pass changes none."""
    seen: list[Mapping[CellAt, Decision]] = []
    while state.records not in seen[-1:]:
        if state.records in seen:
            raise ValueError("a last pass of the batch returned to the records of an earlier one")
        seen.append(state.records)
        for each in own:
            record = state.records[each.at]
            if isinstance(record, Chosen):
                continue
            fails = any(
                each.at in cells_read(result) for result in failing(state.edition.report.results)
            )
            proven = isinstance(record, Decided) and record.grade is Grade.PROVEN
            if not fails and not proven:
                continue
            again = _decided(state, each, thresholds)
            if again != record if fails else _told(again) != _told(record):
                state = _after(state, {each.at: again})
    return state


def _chosen_together(state: _State, own: Sequence[_Own]) -> _State | TooMany:
    """Choose the open cells of each row together, until a whole pass over the rows takes nothing.

    A row stands where the first of its open cells does. Each combination taken leaves fewer results
    of the edition failing, so the passes end.
    """
    before = None
    while state is not before:
        before = state
        for row in _open_rows(state, own):
            cells = [OpenCell(each.at, tuple(one.value for one in each.found)) for each in row]
            choice = choose_together(state.sums, state.edition.report.results, cells)
            if isinstance(choice, TooMany):
                return choice
            if choice is None:
                continue
            after = _after(state, _changed(state, row, choice))
            if len(failing(after.edition.report.results)) >= len(
                failing(state.edition.report.results)
            ):
                raise ValueError(
                    f"the joint choice of {choice.row} leaves no fewer results failing"
                )
            state = after
    return state


def _open_rows(state: _State, own: Sequence[_Own]) -> list[list[_Own]]:
    """Return the open cells of each row, each row's in print order."""
    columns = {
        (table.id, column.name): place
        for table in state.sums.tables
        for place, column in enumerate(table.columns)
    }
    rows: dict[tuple[TableId, RowKey], list[_Own]] = {}
    for each in own:
        match state.records.get(each.at):
            case None:
                is_open = each.cell.kind is BatchKind.DOUBTED
            case Decided(grade=grade) | Chosen(grade=grade):
                is_open = grade is Grade.UNCERTAIN
            case NoCandidate():
                is_open = False
        if is_open:
            rows.setdefault(each.at[:2], []).append(each)
    return [sorted(row, key=lambda each: columns[each.at[0], each.at[2]]) for row in rows.values()]


def _changed(state: _State, row: Sequence[_Own], choice: JointChoice) -> dict[CellAt, Chosen]:
    """Return the record of each cell of a row whose value a joint choice changed."""
    values = dict(choice.values)
    found = {}
    for each in row:
        value, stood = values[each.at[2]], _cell_at(state.edition, each.at)
        if not isinstance(stood, Amount) or stood.printed != value:
            others = tuple(own.value for own in each.found if own.value != value)
            found[each.at] = Chosen(each.cell.cell, each.reads, value, others, choice)
    return found


def _told(decision: Decision) -> tuple[Grade, Decimal] | None:
    """Return the grade and the value of a decision, or None for a cell with no candidate."""
    return None if isinstance(decision, NoCandidate) else (decision.grade, decision.value)


def _decided(state: _State, own: _Own, thresholds: Thresholds) -> Decided | NoCandidate:
    """Return what `decide` gives a cell on the records of a state.

    The checks run on the rows that its results read alone (`beside`).
    """
    results = try_candidates(beside(state.sums, own.beside), own.at, own.found)
    return decide(own.cell.cell, own.reads, results, own.cell.other_reports, thresholds)


def _after(state: _State, step: Mapping[CellAt, Decision]) -> _State:
    """Return the state once the decisions of a step are the records of their cells."""
    cells = {at: _recorded(_cell_at(state.edition, at), each) for at, each in step.items()}
    edition = with_cells(state.edition, cells)
    steps = (*state.steps, tuple(step.values()))
    return _State(edition, sums_of(edition), {**state.records, **step}, steps)


def _doubts(
    edition: CheckedEdition, cells: Mapping[BatchCell, CellReads], thresholds: Thresholds
) -> dict[CellName, str]:
    """Say why each doubted number that the reads put in question goes blank (shape 3).

    One goes blank when its reads allow another value that mends what contradicts it, or when no
    model reads the number of the scan. What contradicts it is each ``BLOCK`` sum that fails with it
    and reads no rule cell of the batch, and the other reports when none prints that number.
    """
    rule = {_place(edition, each.cell.name) for each in cells if each.kind is BatchKind.RULE}
    failing = {
        result.key
        for result in edition.report.results
        if result.outcome is Outcome.FAIL
        and result.severity is Severity.BLOCK
        and rule.isdisjoint(cells_read(result))
    }
    sums = sums_of(edition)
    found: dict[CellName, str] = {}
    for each, reads in cells.items():
        if each.kind is not BatchKind.DOUBTED:
            continue
        at = _place(edition, each.cell.name)
        scan = _cell_at(edition, at)
        if not isinstance(scan, Amount):
            raise ValueError(f"the doubted cell {each.cell.name} holds no number")
        allowed = candidates(glyphs_of(each.cell, reads, thresholds.ink), column_of(each.cell.name))
        contradicted = scan.printed not in {value for _, value in each.other_reports}
        why = [
            f"{told} with {candidate.value}, which a read allows"
            for candidate, tried in try_candidates(sums, at, allowed).items()
            if candidate.value != scan.printed
            for told in (
                *(
                    f"{named(own.result)} passes"
                    for own in tried
                    if own.result.key in failing and own.result.outcome is Outcome.PASS
                ),
                *(
                    f"{report} agrees"
                    for report, value in each.other_reports
                    if contradicted and value == candidate.value
                ),
            )
        ]
        given = {source for own in allowed if own.value == scan.printed for source in own.given}
        if not any(isinstance(source, ModelRun) for source in given):
            why.append("no model reads it")
        if why:
            found[each.cell.name] = f"The scan's {scan.text} is in doubt: {listed(why)}."
    return found


def _recorded(cell: Cell, decision: Decision) -> Cell:
    """Return a cell as the parse gives it once the decision's record is in the records file."""
    if isinstance(decision, NoCandidate):
        return blank_cell(cell, str(decision.cell.name))
    if not isinstance(cell, Amount | Unreadable):
        raise ValueError(f"a {type(cell).__name__} takes no panel record")
    marks = cell.marks if isinstance(cell, Amount) else ()
    how, record = PANEL_READINGS[decision.grade], str(decision.cell.name)
    return Amount(decision.value, cell.text, cell.words, SourceKind.OCR, how, record, marks)


def _place(edition: CheckedEdition, name: CellName) -> CellAt:
    """Return the table, the row and the column of a cell, once the edition prints them."""
    for document in edition.parsed:
        for table in document.tables:
            if (table.doc_sha256, str(table.id)) == (name.doc_sha256, name.table):
                return table.id, RowKey.parse(name.row_key), name.column
    raise KeyError(f"{edition.version.edition.id()} does not print {name}")


def _cell_at(edition: CheckedEdition, at: CellAt) -> Cell:
    """Return the cell of an edition at one place, or raise a `KeyError`."""
    for document in edition.parsed:
        for table in document.tables:
            if table.id == at[0]:
                for row in table.rows:
                    if row.key == at[1]:
                        names = [column.name for column in table.columns]
                        return row.cells[names.index(at[2])]
    raise KeyError(at)
