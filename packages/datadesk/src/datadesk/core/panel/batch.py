"""The order in which the panel rule decides a batch, so each record rests on those before it.

Design section 16.6 leaves the order open, and shape 4 of docs/plans/panel-fy2008.md gives it.
`decide` in `rule` makes every decision. This module says which cells a step decides and which
records stand when it does.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from types import MappingProxyType

from checkedtables.cells import Amount, Cell, Reading, Unreadable
from checkedtables.checks.engine import CheckReport, Outcome, run_checks
from checkedtables.kinds import Grade, SourceKind, UnreadableReason
from checkedtables.refs import WordRef
from checkedtables.table import RowKey, Severity, TableId
from datadesk.core.checks.run import (
    CheckedEdition,
    cells_read,
    declared_checks,
    unpinned_cells,
    with_cell,
)
from datadesk.core.context import Parsed
from datadesk.core.panel.cells import BatchCell, BatchKind, column_of
from datadesk.core.panel.reads import CellName
from datadesk.core.panel.rule import (
    Candidate,
    CellReads,
    Decided,
    Decision,
    ModelRun,
    Sums,
    Thresholds,
    candidates,
    decide,
    glyphs_of,
    listed,
    named,
    sums_of,
    try_candidates,
)
from datadesk.core.release.proof import CellAt

type Step = tuple[Decision, ...]

_HOW = MappingProxyType(
    {
        Grade.PROVEN: Reading.PANEL_PROVEN,
        Grade.AGREED: Reading.PANEL_AGREED,
        Grade.UNCERTAIN: Reading.PANEL_UNCERTAIN,
    }
)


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
        the steps before it left. A step of the last pass replaces the record of its one cell.
    decisions : tuple[Decision, ...]
        The last decision on each cell that is the rule's, in the order the batch gives them.
    """

    doubts: Mapping[CellName, str]
    steps: tuple[Step, ...]
    decisions: tuple[Decision, ...]


@dataclass(frozen=True, slots=True)
class _Own:
    """A cell of the batch that is the rule's, with what no step changes.

    Attributes
    ----------
    found : tuple[Candidate, ...]
        Every value that its reads allow.
    rows : frozenset[tuple[TableId, RowKey]]
        Each row that a result which reads the cell reads.
    """

    cell: BatchCell
    reads: CellReads
    found: tuple[Candidate, ...]
    at: CellAt
    rows: frozenset[tuple[TableId, RowKey]]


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
) -> DecidedBatch:
    """Decide the cells of a batch that one edition prints, each on the records before it.

    First each doubted number that its reads put in question goes blank. It and each freed cell
    that then has no proof are the rule's. Rounds then decide every cell with no record, and each
    one that is proven or agreed takes its record, while a round settles one. The cells left take
    theirs one at a time, by the sha256 of their names. The last pass decides again each cell that
    a failing result reads, of any severity, and each proven cell whose proof no longer stands,
    until a pass changes no record.

    Parameters
    ----------
    edition : CheckedEdition
        The edition with every record that stood before the batch, and none of the batch.
    cells : Mapping[BatchCell, CellReads]
        The batch's cells in this edition with their reads. Each brings its own other reports.

    Raises
    ------
    ValueError
        When a pass returns to the records of an earlier one, so that no pass would be the last.
    KeyError
        When the edition does not print a cell.
    """
    doubts = _doubts(edition, cells, thresholds)
    places = [_place(edition, name) for name in doubts]
    before = _with_cells(edition, {at: _blank(_cell_at(edition, at), "doubted") for at in places})
    own = _rule_s_own(before, cells, doubts, thresholds)
    state = _settling_rounds(_State(before, sums_of(before), {}, ()), own, thresholds)
    for each in own:
        if each.at not in state.records:
            state = _after(state, {each.at: _decided(state, each, thresholds)})
    state = _last_passes(state, own, thresholds)
    last = {decision.cell.name: decision for decision in state.records.values()}
    decisions = tuple(last[each.cell.name] for each in cells if each.cell.name in last)
    return DecidedBatch(doubts, state.steps, decisions)


def _rule_s_own(
    edition: CheckedEdition,
    cells: Mapping[BatchCell, CellReads],
    doubts: Mapping[CellName, str],
    thresholds: Thresholds,
) -> tuple[_Own, ...]:
    """Return the cells that the rule decides, by the sha256 of their names.

    `edition` has the doubted numbers blank. A freed cell that a check still pins is not among them.
    """
    unpinned = unpinned_cells(edition.parsed, edition.report)
    ruled = {
        at: each
        for each in sorted(cells, key=lambda each: each.cell.name.order)
        if (at := _place(edition, each.cell.name)) in unpinned
        or each.kind is BatchKind.RULE
        or each.cell.name in doubts
    }
    word = WordRef(edition.version.sha256, 1, 0)
    filled = Amount(Decimal(0), "0", (word,), SourceKind.OCR)
    results = _with_cells(edition, dict.fromkeys(ruled, filled)).report.results
    rows: dict[CellAt, set[tuple[TableId, RowKey]]] = {at: {at[:2]} for at in ruled}
    for read in map(cells_read, results):
        for at in read & rows.keys():
            rows[at] |= {(table, row) for table, row, _ in read}
    return tuple(
        _Own(
            each,
            reads := cells[each],
            candidates(glyphs_of(each.cell, reads, thresholds.ink), column_of(each.cell.name)),
            at,
            frozenset(rows[at]),
        )
        for at, each in ruled.items()
    )


def _settling_rounds(state: _State, own: Sequence[_Own], thresholds: Thresholds) -> _State:
    """Give each cell that a round settles its record, until a round settles none.

    A cell is settled when it is proven or agreed.
    """
    while settled := {
        each.at: decision
        for each in own
        if each.at not in state.records
        and isinstance(decision := _decided(state, each, thresholds), Decided)
        and decision.grade is not Grade.UNCERTAIN
    }:
        state = _after(state, settled)
    return state


def _last_passes(state: _State, own: Sequence[_Own], thresholds: Thresholds) -> _State:
    """Decide again each cell whose record no longer stands, until a whole pass changes none."""
    seen: list[Mapping[CellAt, Decision]] = []
    while state.records not in seen[-1:]:
        if state.records in seen:
            raise ValueError("a last pass of the batch returned to the records of an earlier one")
        seen.append(state.records)
        for each in own:
            record = state.records[each.at]
            failing = any(
                each.at in cells_read(result)
                for result in state.edition.report.results
                if result.outcome in {Outcome.FAIL, Outcome.MISSING_TOTAL}
            )
            proven = isinstance(record, Decided) and record.grade is Grade.PROVEN
            if not failing and not proven:
                continue
            again = _decided(state, each, thresholds)
            if again != record if failing else _told(again) != _told(record):
                state = _after(state, {each.at: again})
    return state


def _told(decision: Decision) -> tuple[Grade, Decimal] | None:
    """Return the grade and the value of a decision, or None for a cell with no candidate."""
    return (decision.grade, decision.value) if isinstance(decision, Decided) else None


def _decided(state: _State, own: _Own, thresholds: Thresholds) -> Decision:
    """Return what `decide` gives a cell on the records of a state.

    The checks run on the cell's own rows alone. Each result that reads the cell is the same there,
    and a run of every check takes seven times as long in Table O-3.
    """
    tables = tuple(
        replace(
            table,
            rows=tuple(
                row if (table.id, row.parent) in own.rows else replace(row, parent=None)
                for row in table.rows
                if (table.id, row.key) in own.rows
            ),
        )
        for table in state.sums.tables
    )
    results = try_candidates(replace(state.sums, tables=tables), own.at, own.found)
    return decide(own.cell.cell, own.reads, results, own.cell.other_reports, thresholds)


def _after(state: _State, step: Mapping[CellAt, Decision]) -> _State:
    """Return the state once the decisions of a step are the records of their cells."""
    cells = {at: _recorded(_cell_at(state.edition, at), each) for at, each in step.items()}
    edition = _with_cells(state.edition, cells)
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
    if not isinstance(decision, Decided):
        return _blank(cell, str(decision.cell.name))
    if not isinstance(cell, Amount | Unreadable):
        raise ValueError(f"a {type(cell).__name__} takes no panel record")
    marks = cell.marks if isinstance(cell, Amount) else ()
    how, record = _HOW[decision.grade], str(decision.cell.name)
    return Amount(decision.value, cell.text, cell.words, SourceKind.OCR, how, record, marks)


def _blank(cell: Cell, record: str) -> Cell:
    """Return a cell as the parse gives it once a null reading of it stands."""
    if not isinstance(cell, Amount | Unreadable):
        raise ValueError(f"a {type(cell).__name__} takes no null reading")
    why = cell.reason if isinstance(cell, Unreadable) else UnreadableReason.REVIEWED_NULL
    return Unreadable(cell.text, cell.words, why, record)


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


def _with_cells(edition: CheckedEdition, cells: Mapping[CellAt, Cell]) -> CheckedEdition:
    """Return the edition with each of `cells` in its place, and its checks run again."""
    parsed = []
    for document in edition.parsed:
        if isinstance(result := document.result, Parsed):
            tables = result.tables
            for at, cell in cells.items():
                tables = tuple(with_cell(table, at, cell) for table in tables)
            document = replace(document, result=replace(result, tables=tables))
        parsed.append(document)
    tables = tuple(table for document in parsed for table in document.tables)
    results = run_checks(tables, declared_checks(parsed, edition.version.edition.period)).results
    report = CheckReport(results, edition.report.findings)
    return replace(edition, parsed=tuple(parsed), report=report)
