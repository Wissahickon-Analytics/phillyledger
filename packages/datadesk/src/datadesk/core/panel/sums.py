"""The check of the sums that still fail once a batch has its records.

One model is shown each operand that no record gives, with the value that the edition holds beside
it, and says what the image prints (shape 6 of docs/plans/panel-fy2008.md). That is no blind read,
so no value here comes from it. Its answers say which numbers the panel reads next, and which sums
are the City's own. A sum that reads an uncertain cell may be either's fault, so its record says
that nobody knows, and the release names the sum (decision 57).

A later piece has no such check. The panel reads each operand of its failing sums, and the blind
reads of a number stand for the check (docs/plans/fy2007.md, "The sums that fail").
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import assert_never

from checkedtables.cells import Amount, Reading
from checkedtables.checks.acks import AckKind, Acknowledgment, ExpectedFailure
from checkedtables.checks.engine import Operand, Result
from checkedtables.refs import Sha256
from datadesk.core.catalog import DatasetSpec
from datadesk.core.checks.run import CheckedEdition, with_cells
from datadesk.core.panel.cells import (
    CHECKED_BY,
    PANEL_READINGS,
    BatchCell,
    BatchKind,
    blank_cell,
    calls_of,
    column_of,
    is_told_of,
    rule_cells,
    scanned_cells,
)
from datadesk.core.panel.reads import (
    MODELS,
    RUNS,
    Call,
    CellName,
    Glyphs,
    PanelCell,
    PanelRead,
    Reader,
    parse_read,
)
from datadesk.core.panel.rule import ModelRun, Read, candidates, listed, named
from datadesk.core.periods import fiscal_quarter


@dataclass(frozen=True, slots=True)
class HeldOperand:
    """An operand that the check is shown, with the value that the edition holds.

    `sums` names each open sum that reads the cell, as `named` does.
    """

    cell: PanelCell
    held: Decimal
    sums: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SumCheck:
    """One line of ``sum_checks.tsv``: what the check said that one operand prints.

    Attributes
    ----------
    held : Decimal
        The value that the image showed beside the number.
    sums : tuple[str, ...]
        The sums that were open when the image was drawn and that read the cell.
    read : str
        What the check wrote, verbatim, in the form of a panel read.
    call : int
        The number of the call that asked, from 1.
    read_on : date
        The day the call's log was written.
    prompt_sha256 : Sha256
        The sha of the prompt that the call's folder holds.
    """

    cell: CellName
    held: Decimal
    sums: tuple[str, ...]
    read: str
    call: int
    read_on: date
    prompt_sha256: Sha256

    @property
    def as_held(self) -> bool:
        """Whether the check read the value that the edition holds, with no glyph left open."""
        return _gives(parse_read(self.read), self.cell, self.held)


@dataclass(frozen=True, slots=True)
class BlindRead:
    """One blind read of a cell, verbatim, and the call of ``runs.tsv`` that gave it."""

    call: Call
    text: str


@dataclass(frozen=True, slots=True)
class BlindReads:
    """The blind reads of a piece that has no check of its sums, which stand for one.

    Attributes
    ----------
    seen : Mapping[CellName, str]
        What OCR read in each cell.
    reads : Mapping[Reader, Mapping[CellName, tuple[BlindRead, BlindRead]]]
        Both reads that a model gave of a cell, by run. A cell that it has not read twice is left
        out.
    """

    seen: Mapping[CellName, str]
    reads: Mapping[Reader, Mapping[CellName, tuple[BlindRead, BlindRead]]]


type Checks = Mapping[CellName, SumCheck] | BlindReads


@dataclass(frozen=True, slots=True)
class _ReadAgain:
    """What the check, or the blind reads, say of the operands of one sum.

    Attributes
    ----------
    as_held : frozenset[CellName]
        The operands that it reads as the value that the edition holds.
    days : tuple[date, ...]
        The day of each of its reads of an operand.
    why : str
        Why the sum is the City's own when it reads every operand as held, and else which it does
        not.
    """

    as_held: frozenset[CellName]
    days: tuple[date, ...]
    why: str


@dataclass(frozen=True, slots=True)
class CitysOwn:
    """An open sum whose every operand reads as held, with the acknowledgment that it may take."""

    failure: Result
    acknowledgment: Acknowledgment


@dataclass(frozen=True, slots=True)
class ReadsUncertain:
    """An open sum that reads an uncertain cell, with the acknowledgment that it may take.

    A misreading or the City's own sum may be the reason it fails, so the acknowledgment has the
    kind `AckKind.UNCERTAIN_READING`, and the release names the sum and its residual (decision 57).
    """

    failure: Result
    acknowledgment: Acknowledgment


@dataclass(frozen=True, slots=True)
class Holds:
    """An open sum that holds its edition, and why it takes no acknowledgment."""

    failure: Result
    why: str


type OpenSum = CitysOwn | ReadsUncertain | Holds


def unread_operands(edition: CheckedEdition) -> tuple[HeldOperand, ...]:
    """Return each number with no record that an open ``BLOCK`` failure of an edition reads, once.

    A failure is open when no acknowledgment covers it. A cell with a record of any kind is left
    out, so the check never reads one as held (`open_sums`). Only a cell of `is_told_of` is shown
    with a record, until it has one of the panel. The build's record of `is_read_again` is the one
    there was.
    """
    scanned = scanned_cells(edition)
    sums: dict[PanelCell, list[str]] = {}
    values: dict[PanelCell, Decimal] = {}
    for failure in edition.gate.blocking:
        for operand in (failure.total, *failure.parts):
            cell, shown = scanned.get((operand.table, operand.row, operand.column), (None, None))
            if shown and isinstance(cell, Amount) and _is_asked(cell, shown.name):
                values[shown] = cell.printed
                sums.setdefault(shown, []).append(named(failure))
    return tuple(HeldOperand(cell, held, tuple(sums[cell])) for cell, held in values.items())


def _is_asked(cell: Amount, name: CellName) -> bool:
    return cell.reading is Reading.DIRECT or (
        is_told_of(name) and cell.reading not in PANEL_READINGS.values()
    )


def third_batch(
    edition: CheckedEdition,
    spec: DatasetSpec,
    checks: Mapping[CellName, SumCheck],
    score: frozenset[CellName],
    drawn: frozenset[CellName],
) -> dict[PanelCell, BatchKind]:
    """Return the cells of an edition that the panel decides in its one second pass.

    They are each operand that the check reads otherwise or that `is_told_of` names, and each number
    under the floor that has no proof once those are blank.

    Parameters
    ----------
    score : frozenset[CellName]
        The score cells. The panel has read them and asks for none again, so an operand among them
        is left out. A number that has lost its proof is not, since clause 1 of section 16.6 gives
        it to the rule, which decides it on the reads that it has.
    drawn : frozenset[CellName]
        The cells of the earlier batches, which are left out.
    """
    doubted = {
        each.cell: BatchKind.DOUBTED
        for each in unread_operands(edition)
        if (check := checks.get(each.cell.name))
        and (not check.as_held or is_told_of(check.cell))
        and check.cell not in score | drawn
    }
    return _with_the_freed(edition, spec, doubted, drawn)


def second_pass(
    edition: CheckedEdition,
    spec: DatasetSpec,
    score: frozenset[CellName],
    drawn: frozenset[CellName],
) -> dict[PanelCell, BatchKind]:
    """Return the cells of an edition that the panel decides in a second pass with no check first.

    They are each number that `unread_operands` gives, and each number under the floor that has no
    proof once those are blank. The one check read five misread numbers as held, with the held value
    beside each (`is_told_of`), so a later piece sends every such operand to the blind reads. A
    number that lost its proof to a record of the first batch is among them, though no sum is open.

    Parameters
    ----------
    score, drawn : frozenset[CellName]
        The score cells and the cells of the earlier batches, left out as `third_batch` leaves them
        out. A score cell that has lost its proof is kept, on the reads that it has.
    """
    doubted = {
        each.cell: BatchKind.DOUBTED
        for each in unread_operands(edition)
        if each.cell.name not in score | drawn
    }
    return _with_the_freed(edition, spec, doubted, drawn)


def _with_the_freed(
    edition: CheckedEdition,
    spec: DatasetSpec,
    doubted: Mapping[PanelCell, BatchKind],
    drawn: frozenset[CellName],
) -> dict[PanelCell, BatchKind]:
    """Return the doubted numbers with each cell that is the rule's once those are blank."""
    blank = {
        at: blank_cell(cell, "doubted")
        for at, (cell, shown) in scanned_cells(edition).items()
        if shown in doubted
    }
    freed = {
        cell: BatchKind.FREED
        for cell in rule_cells(with_cells(edition, blank), spec)
        if cell not in doubted and cell.name not in drawn
    }
    return {**doubted, **freed}


def unfit(edition: CheckedEdition) -> frozenset[str]:
    """Return the id of each acknowledgment of an edition that no longer fits its sum.

    The gate lists it as unused or mismatched once an operand has another value. One whose operand
    keeps its value and is now uncertain still covers its sum, and only the finding
    ``refused_acknowledgment`` tells (`refused_acknowledgments`).
    """
    gate = edition.gate
    refused = (each.subject for each in gate.findings if each.code == "refused_acknowledgment")
    return frozenset(
        (
            *(subject.partition(":ack:")[2] for subject in refused),
            *(own for own, _ in gate.unused),
            *(own for own, *_ in gate.mismatched),
        )
    )


def blind_reads(
    score: Sequence[PanelCell],
    cells: Sequence[BatchCell],
    calls: Sequence[Call],
    reads: Mapping[Reader, Sequence[PanelRead]],
) -> BlindReads:
    """Return both blind reads that each model gave of a cell, a score cell too, beside OCR's.

    A read counts only with the call that gave it, so one that `collect` left in a read file and
    ``runs.tsv`` does not list is no read.

    Parameters
    ----------
    calls : Sequence[Call]
        The lines of ``runs.tsv``, of every reader.
    reads : Mapping[Reader, Sequence[PanelRead]]
        The lines of each model's read file.
    """
    batches = sorted({each.batch for each in cells})
    asked = {
        run: [call for batch in batches for call in calls_of(score, cells, batch, run)]
        for run in RUNS
    }

    def twice(reader: Reader) -> dict[CellName, tuple[BlindRead, BlindRead]]:
        taken = {(call.run, call.batch): call for call in calls if call.reader is reader}
        texts = {(each.cell, each.run): each.text for each in reads.get(reader, ())}
        first, second = (
            {
                cell.name: BlindRead(taken[run, call.number], texts[cell.name, run])
                for call in asked[run]
                for cell in call.cells
                if (run, call.number) in taken and (cell.name, run) in texts
            }
            for run in RUNS
        )
        return {name: (first[name], second[name]) for name in first if name in second}

    seen = {cell.name: cell.seen for cell in (*score, *(each.cell for each in cells))}
    return BlindReads(seen, {reader: twice(reader) for reader in Reader})


def open_sums(
    edition: CheckedEdition,
    checks: Checks,
    read: Mapping[CellName, date],
    others: Mapping[str, tuple[str, ...]],
) -> tuple[OpenSum, ...]:
    """Say of each open ``BLOCK`` failure of an edition whether a record may cover it.

    A failure that reads an uncertain cell may take a record that names it, when something has read
    each other operand again and it has a residual to name. Any other is the City's own when it
    reads no cell with a panel record and the check read each operand as the value that the edition
    now holds. The rest hold their edition.

    Parameters
    ----------
    checks : Checks
        What the check of the edition's piece said of each operand. For a piece that has none it is
        `BlindReads`, and an operand is as held when both reads of Astra give its value, or when
        both reads of each of the other two models and OCR do (decision 62).
    read : Mapping[CellName, date]
        The day of the last read of each cell that the panel has read, as `last_reads` gives it.
    others : Mapping[str, tuple[str, ...]]
        The other candidates of each panel record, by its id.

    Raises
    ------
    ValueError
        When neither `checks` nor `read` names an operand of a sum that reads an uncertain cell, so
        its record would have no day. A panel record rests on reads, so no checkout gives this.
    """
    amounts = {
        shown.name: cell
        for cell, shown in scanned_cells(edition).values()
        if isinstance(cell, Amount)
    }
    found: list[OpenSum] = []
    for failure in edition.gate.blocking:
        operands = _operands(failure)
        again = _read_again(operands, checks)
        decided = {
            name: amounts[name]
            for name in operands
            if name in amounts and amounts[name].reading in PANEL_READINGS.values()
        }
        uncertain = {
            name: cell for name, cell in decided.items() if cell.reading is Reading.PANEL_UNCERTAIN
        }
        unread = unread_parts(failure, amounts, frozenset(again.as_held | read.keys()))
        if uncertain and failure.residual is None:
            why = "it has no residual, since its total has no value"
        elif uncertain and unread:
            why = f"nothing has read {_places(unread)} again"
        elif uncertain:
            days = [*again.days, *(read[n] for n in operands if n in read)]
            reason = _why_uncertain(uncertain, others)
            ack = _record(edition, failure, AckKind.UNCERTAIN_READING, reason, max(days))
            found.append(ReadsUncertain(failure, ack))
            continue
        elif decided:
            why = f"it reads {_counted(len(decided), 'cell')} with a panel record"
        elif operands.keys() - again.as_held:
            why = again.why
        else:
            day = max(again.days)
            ack = _record(edition, failure, AckKind.SOURCE_ARITHMETIC, again.why, day)
            found.append(CitysOwn(failure, ack))
            continue
        found.append(Holds(failure, why))
    return tuple(found)


def unread_parts(
    failure: Result, amounts: Mapping[CellName, Amount], read: frozenset[CellName]
) -> list[CellName]:
    """Return each operand of a failure that has no record and that is not in `read`.

    No acknowledgment of a sum that the panel touched rests on such a number, a person's record
    included. `amounts` holds each number of the edition, by its cell.
    """
    return [
        name
        for name in _operands(failure)
        if name not in read and (name not in amounts or amounts[name].review_id is None)
    ]


def _operands(failure: Result) -> dict[CellName, Operand]:
    sha = failure.key.doc_sha256
    return {
        CellName(sha, str(each.table), str(each.row), each.column): each
        for each in (failure.total, *failure.parts)
    }


def _record(
    edition: CheckedEdition, failure: Result, kind: AckKind, reason: str, day: date
) -> Acknowledgment:
    """Write the acknowledgment of one sum, whose id names its report, its check and its total."""
    year, quarter = fiscal_quarter(edition.version.edition.period.end)
    row = (value for _, value in failure.total.row.parts)
    place = (failure.key.check_id, *row, failure.total.column)
    return Acknowledgment(
        "-".join((edition.dataset, f"fy{year}", f"q{quarter}", *place)).replace("_", "-"),
        kind,
        (ExpectedFailure.of(failure),),
        f"On page {failure.total.page}, {named(failure)} leaves a residual of {failure.residual}."
        f" {reason}",
        CHECKED_BY,
        day,
    )


def _read_again(operands: Mapping[CellName, Operand], checks: Checks) -> _ReadAgain:
    match checks:
        case BlindReads():
            return _by_the_blind_reads(operands, checks)
        case Mapping():
            return _by_the_check(operands, checks)
        case _:
            assert_never(checks)


def _by_the_check(
    operands: Mapping[CellName, Operand], checks: Mapping[CellName, SumCheck]
) -> _ReadAgain:
    own = [checks[name] for name in operands if name in checks]
    as_held = frozenset(
        each.cell for each in own if each.as_held and each.held == operands[each.cell].value
    )
    if other := [name for name in operands if name not in as_held]:
        why = f"the check does not read {_places(other)} as held"
    else:
        why = (
            f"The check of failing sums read each of its {len(own)} operands as held, in"
            f" {_calls({each.call for each in own})} of docs/evidence/panel/sum_checks.tsv, and"
            " none has a panel record."
        )
    return _ReadAgain(as_held, tuple(each.read_on for each in own), why)


def _by_the_blind_reads(operands: Mapping[CellName, Operand], blind: BlindReads) -> _ReadAgain:
    """Take an operand as held on both reads of Astra, or on five others where it misreads one.

    Those five are both reads of each of the other two models, and OCR's (decision 62).
    """
    as_held = {
        reader: {
            name
            for name, operand in operands.items()
            if name in own
            and all(_gives(parse_read(each.text), name, operand.value) for each in own[name])
        }
        for reader, own in blind.reads.items()
    }
    of_astra, by_astra = blind.reads[Reader.ASTRA], as_held[Reader.ASTRA]
    others = [reader for reader in Reader if reader is not Reader.ASTRA]
    misread = [
        name
        for name, operand in operands.items()
        if name in of_astra
        and name not in by_astra
        and all(name in as_held[reader] for reader in others)
        and _gives(Glyphs(tuple(blind.seen[name])), name, operand.value)
    ]
    calls = [each.call for name in operands for each in of_astra.get(name, ())]
    calls += [each.call for own in others for name in misread for each in blind.reads[own][name]]
    asked = " and ".join(
        f"{_calls({call.batch for call in calls if call.run == run})} of run {run}" for run in RUNS
    )
    where = f"{asked} of docs/evidence/panel/runs.tsv"
    who = f"two blind reads of {MODELS[Reader.ASTRA]}"
    if other := [name for name in operands if name not in by_astra.union(misread)]:
        why = (
            f"neither the {who} nor those of the other two models and OCR give {_places(other)} as"
            " held"
        )
    elif misread:
        why = (
            f"The {who} gave {len(by_astra)} of its {len(operands)} operands as held. They did not"
            f" both give {_places(misread)}, which both blind reads of"
            f" {', both of '.join(MODELS[reader] for reader in others)} and OCR gave as held. The"
            f" reads are in {where}, and no operand has a panel record."
        )
    else:
        why = (
            f"The {who} gave each of its {len(operands)} operands as held, in {where}, and none has"
            " a panel record."
        )
    return _ReadAgain(
        frozenset(by_astra.union(misread)), tuple(call.read_on for call in calls), why
    )


def _calls(numbers: set[int]) -> str:
    return f"{'calls' if len(numbers) > 1 else 'call'} {listed([str(n) for n in sorted(numbers)])}"


def _gives(read: Read, name: CellName, value: Decimal | None) -> bool:
    """Return whether one read gives a value and no other, with no glyph left open."""
    found = candidates({ModelRun(Reader.ASTRA, 1): read}, column_of(name))
    return [each.value for each in found if each.given] == [value]


def _why_uncertain(
    uncertain: Mapping[CellName, Amount], others: Mapping[str, tuple[str, ...]]
) -> str:
    """Name each uncertain cell of a sum with its value and its other candidates."""
    cells = []
    for name, cell in uncertain.items():
        rest = others[str(cell.review_id)]
        noun = "candidate" if len(rest) == 1 else "candidates"
        beside = f"the other {noun} {listed(rest)}" if rest else "no other candidate"
        cells.append(f"{_place(name)} is {cell.printed}, with {beside}")
    return (
        f"It reads {_counted(len(cells), 'cell')} that the panel rule graded uncertain:"
        f" {'; '.join(cells)}. The run does not know whether a reading or the City's sum is wrong."
    )


def _places(names: Sequence[CellName]) -> str:
    return listed([_place(name) for name in names])


def _place(name: CellName) -> str:
    return f"{name.column} of {name.row_key}"


def _counted(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"
