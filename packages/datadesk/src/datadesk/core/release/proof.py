"""What the checks of an edition prove about each published cell (design section 8.3).

A proof says whether the sums that a cell is in tie. It never says that the number sits under
the right row or column, since a swap of two departments keeps every sum. `bound_by` and the
comparisons of design section 8.3 hold that evidence.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import assert_never

from checkedtables.cells import Amount, Dash, Reading
from checkedtables.checks.acks import Gate
from checkedtables.checks.engine import CheckReport, Outcome
from checkedtables.kinds import DashMeaning, SourceKind
from checkedtables.table import RowKey, Table, TableId
from checkedtables.words import Document


class Proof(StrEnum):
    """What the checks of its edition prove about one cell that publishes a value.

    Attributes
    ----------
    ARITHMETIC
        A text-layer, reviewed or corrected value, or a value that the panel rule graded proven or
        agreed, that is the total or a part of at least one PASS. The sums tie. A dash that means
        zero is such a value on a text page, and where a record read it.
    OCR_ARITHMETIC
        An OCR value with no reviewed reading in at least one PASS, a dash that means zero
        included. The totals tie, and a tie does not prove digits (change 4).
    ACKNOWLEDGED
        A value in a covered failure and in no open failure. It wins over a PASS. Under a record of
        the kind `AckKind.UNCERTAIN_READING` another value of the sum may be misread, so it does
        not say that the source is wrong (decision 57).
    UNCHECKED
        Any other value: in no instance, only in MISSING_OPERAND instances, or in an open
        failure and no PASS. An untested value too, whatever reads it, since each sum that
        reads it passes with the value OCR read as well (decision 51), and a value that the panel
        rule graded uncertain, since no sum settled it (decision 52).
    """

    ARITHMETIC = "arithmetic"
    OCR_ARITHMETIC = "ocr_arithmetic"
    ACKNOWLEDGED = "acknowledged"
    UNCHECKED = "unchecked"


CellAt = tuple[TableId, RowKey, str]


@dataclass(frozen=True, slots=True)
class CellProof:
    """The proof of one cell, with the checks and the acknowledgments behind it.

    Attributes
    ----------
    check_ids : tuple[str, ...]
        The ids of the checks with a PASS instance that reads the cell, sorted, each once.
    ack_ids : tuple[str, ...]
        The ids of the acknowledgments that cover a failure that reads the cell, sorted, each
        once.
    """

    proof: Proof
    check_ids: tuple[str, ...]
    ack_ids: tuple[str, ...]


ProofMap = MappingProxyType[CellAt, CellProof]


def proof_of(
    report: CheckReport, gate: Gate, tables: Sequence[Table], docs: Sequence[Document] = ()
) -> ProofMap:
    """Give each cell that publishes a value its proof from one edition's report and gate.

    Such a cell is an `Amount`, or a `Dash` that a rule or its column reads as zero.

    An instance reads a cell when the cell is its total or one of its parts. A failure is FAIL
    or MISSING_TOTAL, and it is covered when the gate lists that very result in `covered` and
    open otherwise.

    Parameters
    ----------
    docs : Sequence[Document]
        The words of the tables' files, whose pages say whether OCR read a dash. An `Amount` says
        so itself, so tables with no dash that means zero need none.

    Returns
    -------
    ProofMap
        The proof of each such cell, by table, row key and column. A cell of another kind has
        none, so the row of a blank cell or of a null reading is UNCHECKED.

    Raises
    ------
    ValueError
        When the report holds a result of a file that no table is of, since its cells would
        prove nothing about these, or when the gate covers a failure that the report does not
        hold, since a gate of another report could acknowledge a failure whose residual changed
        under the same key (69-3).
    KeyError
        When `docs` lacks the page of a dash that means zero.
    """
    files = {table.doc_sha256 for table in tables}
    if others := sorted({result.key.doc_sha256 for result in report.results} - files):
        raise ValueError(f"the report holds results of {', '.join(s[:8] for s in others)}")
    covered = dict(gate.covered)
    if stale := sorted(result.key for result in covered.keys() - set(report.results)):
        named = ", ".join(f"{key.check_id} {key.row} {key.column}" for key in stale)
        raise ValueError(f"the gate covers failures that the report does not hold: {named}")
    passes: dict[CellAt, set[str]] = {}
    acks: dict[CellAt, set[str]] = {}
    failing: set[CellAt] = set()
    for result in report.results:
        cells = [(each.table, each.row, each.column) for each in (result.total, *result.parts)]
        match result.outcome:
            case Outcome.PASS:
                for cell in cells:
                    passes.setdefault(cell, set()).add(result.key.check_id)
            case Outcome.FAIL | Outcome.MISSING_TOTAL if result in covered:
                for cell in cells:
                    acks.setdefault(cell, set()).add(covered[result])
            case Outcome.FAIL | Outcome.MISSING_TOTAL:
                failing.update(cells)
            case Outcome.MISSING_OPERAND:
                pass
            case _:
                assert_never(result.outcome)
    sources = {(doc.sha256, page.number): page.source.kind for doc in docs for page in doc.pages}
    proofs: dict[CellAt, CellProof] = {}
    for table in tables:
        for row in table.rows:
            for column, cell in zip(table.columns, row.cells, strict=True):
                at = (table.id, row.key, column.name)
                if isinstance(cell, Amount) or (
                    isinstance(cell, Dash) and cell.meaning is DashMeaning.ZERO
                ):
                    passed, acked = passes.get(at, set()), acks.get(at, set())
                    page = (table.doc_sha256, row.page)
                    source = sources[page] if isinstance(cell, Dash) else cell.source
                    proofs[at] = _proven(cell, source, passed, acked, at in failing)
    return MappingProxyType(proofs)


def _proven(
    cell: Amount | Dash, source: SourceKind, passed: set[str], acked: set[str], failing: bool
) -> CellProof:
    """Decide one cell's proof from the checks that passed and the acknowledgments it is in.

    Parameters
    ----------
    failing : bool
        Whether an open failure reads the cell, which keeps it from ACKNOWLEDGED.
    """
    reading = None if isinstance(cell, Dash) else cell.reading
    if reading in {Reading.UNTESTED, Reading.PANEL_UNCERTAIN}:
        proof = Proof.UNCHECKED
    elif acked and not failing:
        proof = Proof.ACKNOWLEDGED
    elif passed and cell.review_id is None and source is SourceKind.OCR:
        proof = Proof.OCR_ARITHMETIC
    elif passed:
        proof = Proof.ARITHMETIC
    else:
        proof = Proof.UNCHECKED
    return CellProof(proof, tuple(sorted(passed)), tuple(sorted(acked)))
