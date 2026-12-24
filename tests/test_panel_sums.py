from collections.abc import Iterable, Mapping
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256

from tests.test_panel_batch import (
    O2,
    Q2,
    all_say,
    cells_of,
    edition_of,
    made_up,
    with_the_records_of,
)
from tests.test_panel_reads import PANEL, batch, batch_cells, score_cells, unread_checked
from tests.test_qcmr_names import document_of, fixture_checked, repo

from checkedtables.cells import Amount, Reading
from checkedtables.checks.acks import Acknowledgment, ExpectedFailure, match_acknowledgments
from checkedtables.checks.engine import Outcome
from checkedtables.refs import Sha256
from datadesk.core.checks.run import CheckedEdition, with_cells
from datadesk.core.panel.batch import decide_batch
from datadesk.core.panel.cells import BatchCell, BatchKind
from datadesk.core.panel.reads import CellName, PanelCell
from datadesk.core.panel.rule import THRESHOLDS, Decided
from datadesk.core.panel.sums import (
    CitysOwn,
    HeldOperand,
    SumCheck,
    open_sums,
    third_batch,
    unread_operands,
)
from datadesk.shell.loaders.panel import (
    BATCH_CELLS,
    SUM_CHECKS,
    load_sum_checks,
    render_batch_cells,
)
from datadesk.shell.run_batch import SUMS_PROMPT

type Checks = Mapping[CellName, SumCheck]

DAY = date(2026, 12, 24)
LEASE = "dept=phl_dept_fleet_vehicle_lease_purchase"
RENTALS = "dept=phl_dept_public_property_space_rentals"


@cache
def sum_checks() -> Checks:
    path = PANEL / SUM_CHECKS
    if not path.exists():
        return {}
    found = load_sum_checks(path.read_text(encoding="utf-8"))
    assert isinstance(found, tuple), found
    return {each.cell: each for each in found}


def of_the_batches(editions: Iterable[CheckedEdition]) -> list[CheckedEdition]:
    own = {
        (each.cell.name.doc_sha256, each.cell.name.table)
        for each in batch_cells()
        if each.batch > 1
    }
    return [
        edition
        for edition in editions
        for document in edition.parsed
        for table in document.tables
        if (table.doc_sha256, str(table.id)) in own
    ]


def made_up_checks(own: CheckedEdition, **otherwise: str) -> dict[CellName, SumCheck]:
    prompt = Sha256("e" * 64)
    return {
        each.cell.name: SumCheck(
            each.cell.name,
            each.held,
            each.sums,
            otherwise.get(each.cell.name.column, f"{each.held:,}")
            if each.cell.name.row_key == LEASE
            else f"{each.held:,}",
            1,
            DAY,
            prompt,
        )
        for each in unread_operands(own)
    }


def wrongly_acknowledged(editions: Iterable[CheckedEdition], checks: Checks) -> list[str]:
    wrong = []
    for edition in editions:
        cells = cells_of(edition)
        for failure, ack in edition.gate.covered:
            for each in (failure.total, *failure.parts):
                name = CellName(failure.key.doc_sha256, str(each.table), str(each.row), each.column)
                _, cell = cells[name.row_key, name.column]
                check = checks.get(name)
                if (
                    not isinstance(cell, Amount)
                    or cell.reading is not Reading.DIRECT
                    or check is None
                    or not check.as_held
                    or check.held != cell.printed
                ):
                    wrong.append(ack)
                    break
    return wrong


def acknowledged(own: CheckedEdition, acks: list[Acknowledgment]) -> CheckedEdition:
    gate = match_acknowledgments(own.report, acks, frozenset({own.version.sha256}))
    return replace(own, gate=gate)


def test_each_acknowledgment_of_the_batch_has_every_operand_read_as_held() -> None:
    assert wrongly_acknowledged(of_the_batches(fixture_checked()), sum_checks()) == []
    own = made_up().checked
    checks = made_up_checks(own)
    sums = open_sums(own, checks)
    acks = [each.acknowledgment for each in sums if isinstance(each, CitysOwn)]
    assert {str(ack.expects[0].key.row) for ack in acks} == {LEASE, RENTALS}
    after = acknowledged(own, acks)
    assert len(after.gate.covered) == 2
    assert not after.gate.unused
    assert wrongly_acknowledged([after], checks) == []
    (lease,) = [ack for ack in acks if str(ack.expects[0].key.row) == LEASE]
    otherwise = made_up_checks(own, ytd_actual="12,477,964")
    assert wrongly_acknowledged([after], otherwise) == [lease.id]
    of_the_panel = next(
        each for each in sums if not isinstance(each, CitysOwn) and "panel record" in each.why
    )
    pinned = ExpectedFailure.of(of_the_panel.failure)
    forced = acknowledged(own, [replace(lease, id="forced", expects=(pinned,))])
    assert wrongly_acknowledged([forced], checks) == ["forced"]


def test_the_prompt_of_the_check_is_the_one_its_file_names() -> None:
    prompt = sha256((PANEL / SUMS_PROMPT).read_bytes()).hexdigest()
    assert {each.prompt_sha256 for each in sum_checks().values()} <= {prompt}


def thirds(editions: Iterable[CheckedEdition], checks: Checks) -> dict[PanelCell, BatchKind]:
    earlier = [each.cell.name for each in batch_cells() if each.batch < 3]
    read = {*earlier, *(each.cell.name for each in score_cells())}
    return {
        cell: kind
        for edition in editions
        for cell, kind in third_batch(
            edition, repo().catalog.dataset(edition.dataset), checks, frozenset(read)
        ).items()
    }


def test_the_third_batch_of_the_checkout_is_what_its_sum_checks_give() -> None:
    assert {each.batch for each in batch_cells()} <= {1, 2, 3}
    held = {each.cell: each.kind for each in batch(3)}
    assert thirds(of_the_batches(unread_checked(3)), sum_checks()) == held


def test_the_batch_cells_are_written_as_the_file_holds_them() -> None:
    held = (PANEL / BATCH_CELLS).read_text(encoding="utf-8")
    assert render_batch_cells(batch_cells()) == held


def mended(own: CheckedEdition) -> tuple[HeldOperand, Decimal]:
    read = {each.cell.name for each in (*batch_cells(), *score_cells())}
    held = {each.cell.name: each for each in unread_operands(own) if each.cell.name not in read}
    for failure in own.gate.blocking:
        for operand in (failure.total, *failure.parts):
            name = CellName(own.version.sha256, O2, str(operand.row), operand.column)
            if name not in held or failure.residual is None or len(failure.parts) > 2:
                continue
            at, cell = cells_of(own)[name.row_key, name.column]
            assert isinstance(cell, Amount)
            for value in (cell.printed - failure.residual, cell.printed + failure.residual):
                results = with_cells(own, {at: replace(cell, printed=value)}).report.results
                (tried,) = (each for each in results if each.key == failure.key)
                if value > 0 and tried.outcome is Outcome.PASS:
                    return held[name], value
    raise AssertionError("no open sum of this edition has an operand that the panel has not read")


def test_a_third_batch_is_decided_on_the_records_of_the_second() -> None:
    own = made_up()
    operand, value = mended(own.checked)
    checks = made_up_checks(own.checked)
    name = operand.cell.name
    checks[name] = replace(checks[name], read=f"{value:,}")
    ((cell, kind),) = thirds([own.checked], checks).items()
    assert (cell, kind) == (operand.cell, BatchKind.DOUBTED)
    each = BatchCell(3, kind, cell, None, ())
    decided = decide_batch(own.checked, {each: all_say(f"{value:,}")}, THRESHOLDS)
    (decision,) = decided.decisions
    assert isinstance(decision, Decided)
    assert (decision.value, set(decided.doubts)) == (value, {name})
    after = edition_of(document_of(O2, Q2), with_the_records_of(decided, own.after))
    earlier, now = cells_of(own.checked), cells_of(after)
    assert {place for place in now if now[place] != earlier[place]} == {(name.row_key, name.column)}
    assert after.gate.findings == ()
    failing = {each.key for each in after.gate.blocking}
    assert {each.key for each in own.checked.gate.blocking} - failing
    assert name not in {each.cell.name for each in unread_operands(after)}
