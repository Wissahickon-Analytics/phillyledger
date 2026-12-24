"""The check of the sums that still fail once a batch has its records.

One model is shown each operand that no record gives, with the value that the edition holds beside
it, and says what the image prints (shape 6 of docs/plans/panel-fy2008.md). That is no blind read,
so no value here comes from it. Its answers say which numbers the panel reads next, and which sums
are the City's own.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from checkedtables.cells import Amount, Reading
from checkedtables.checks.acks import AckKind, Acknowledgment, ExpectedFailure
from checkedtables.checks.engine import Result
from checkedtables.refs import Sha256
from datadesk.core.catalog import DatasetSpec
from datadesk.core.checks.run import CheckedEdition, with_cells
from datadesk.core.panel.cells import (
    PANEL_READINGS,
    BatchKind,
    blank_cell,
    column_of,
    is_read_again,
    rule_cells,
    scanned_cells,
)
from datadesk.core.panel.reads import CellName, PanelCell, Reader, parse_read
from datadesk.core.panel.rule import ModelRun, Read, Source, candidates, listed, named
from datadesk.core.periods import fiscal_quarter

CHECKED_BY = "datadesk panel sums"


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
        read: dict[Source, Read] = {ModelRun(Reader.ASTRA, 1): parse_read(self.read)}
        found = candidates(read, column_of(self.cell))
        return [each.value for each in found if each.given] == [self.held]


@dataclass(frozen=True, slots=True)
class CitysOwn:
    """An open sum whose every operand reads as held, with the acknowledgment that it may take."""

    failure: Result
    acknowledgment: Acknowledgment


@dataclass(frozen=True, slots=True)
class Holds:
    """An open sum that holds its edition, and why it takes no acknowledgment."""

    failure: Result
    why: str


type OpenSum = CitysOwn | Holds


def unread_operands(edition: CheckedEdition) -> tuple[HeldOperand, ...]:
    """Return each number with no record that an open ``BLOCK`` failure of an edition reads, once.

    A failure is open when no acknowledgment covers it. A cell with a record of any kind is left
    out, so a sum that reads one is never the City's own (`open_sums`). The cell of
    `is_read_again` alone is shown with a record, until it has one of the panel.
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
    if is_read_again(name):
        return cell.reading not in PANEL_READINGS.values()
    return cell.reading is Reading.DIRECT


def third_batch(
    edition: CheckedEdition,
    spec: DatasetSpec,
    checks: Mapping[CellName, SumCheck],
    read: frozenset[CellName],
) -> dict[PanelCell, BatchKind]:
    """Return the cells of an edition that the panel reads in its one second pass.

    They are each operand that the check reads otherwise, and each number under the floor that has
    no proof once those are blank. `read` names the cells that the panel has read. None of them is
    asked for again, so one that needs a value holds its edition.
    """
    doubted = {
        each.cell: BatchKind.DOUBTED
        for each in unread_operands(edition)
        if (check := checks.get(each.cell.name)) and not check.as_held and check.cell not in read
    }
    if not doubted:
        return {}
    blank = {
        at: blank_cell(cell, "doubted")
        for at, (cell, shown) in scanned_cells(edition).items()
        if shown in doubted
    }
    freed = {
        cell: BatchKind.FREED
        for cell in rule_cells(with_cells(edition, blank), spec)
        if cell not in doubted and cell.name not in read
    }
    return doubted | freed


def open_sums(edition: CheckedEdition, checks: Mapping[CellName, SumCheck]) -> tuple[OpenSum, ...]:
    """Say of each open ``BLOCK`` failure of an edition whether it is the City's own.

    It is when it reads no cell with a panel record and the check read each operand as the value
    that the edition now holds. Any other holds its edition.
    """
    panel = {
        shown.name
        for cell, shown in scanned_cells(edition).values()
        if isinstance(cell, Amount) and cell.reading in PANEL_READINGS.values()
    }
    found: list[OpenSum] = []
    for failure in edition.gate.blocking:
        operands = {
            CellName(failure.key.doc_sha256, str(each.table), str(each.row), each.column): each
            for each in (failure.total, *failure.parts)
        }
        own = [checks[name] for name in operands if name in checks]
        as_held = {
            each.cell for each in own if each.as_held and each.held == operands[each.cell].value
        }
        if decided := panel & operands.keys():
            why = f"it reads {_counted(len(decided), 'cell')} with a panel record"
        elif other := [name for name in operands if name not in as_held]:
            places = listed([f"{name.column} of {name.row_key}" for name in other])
            why = f"the check does not read {places} as held"
        else:
            found.append(CitysOwn(failure, _acknowledged(edition, failure, own)))
            continue
        found.append(Holds(failure, why))
    return tuple(found)


def _acknowledged(
    edition: CheckedEdition, failure: Result, checks: Sequence[SumCheck]
) -> Acknowledgment:
    """Write the acknowledgment of a sum that is the City's own. It names the check's calls."""
    year, quarter = fiscal_quarter(edition.version.edition.period.end)
    row = (value for _, value in failure.total.row.parts)
    place = (failure.key.check_id, *row, failure.total.column)
    calls = sorted({each.call for each in checks})
    reason = (
        f"On page {failure.total.page}, {named(failure)} leaves a residual of {failure.residual}."
        f" The check of failing sums read each of its {len(checks)} operands as held, in"
        f" {'calls' if len(calls) > 1 else 'call'} {listed([str(call) for call in calls])} of"
        " docs/evidence/panel/sum_checks.tsv, and none has a panel record."
    )
    return Acknowledgment(
        "-".join((edition.dataset, f"fy{year}", f"q{quarter}", *place)).replace("_", "-"),
        AckKind.SOURCE_ARITHMETIC,
        (ExpectedFailure.of(failure),),
        reason,
        CHECKED_BY,
        max(each.read_on for each in checks),
    )


def _counted(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"
