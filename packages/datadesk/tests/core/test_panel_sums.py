from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from packages.datadesk.tests.core.test_panel_batch import (
    O2,
    READS_ALONE,
    SHA,
    TOTAL,
    Printed,
    batch_cell,
    edition,
    key,
    split,
    with_record,
)
from packages.datadesk.tests.core.test_panel_rule import reads

from checkedtables.cells import Amount, Reading
from checkedtables.checks.acks import AckKind, Acknowledgment, match_acknowledgments
from checkedtables.refs import Sha256
from datadesk.core.catalog import DatasetSpec, VintagePolicy
from datadesk.core.checks.run import CheckedEdition, with_cells
from datadesk.core.panel.batch import decide_batch
from datadesk.core.panel.cells import BatchKind, scanned_cells
from datadesk.core.panel.reads import CellName
from datadesk.core.panel.sums import (
    CitysOwn,
    Holds,
    SumCheck,
    open_sums,
    third_batch,
    unread_operands,
)

DAY = date(2026, 12, 24)
PROMPT = Sha256("e" * 64)
SPEC = DatasetSpec(O2, (O2,), VintagePolicy.ALL_VINTAGES, (), ())
SHORT = {TOTAL: {"adopted": "12"}, "fire": {"adopted": "1"}, "police": {"adopted": "10"}}


def gated(own: CheckedEdition, acks: Sequence[Acknowledgment] = ()) -> CheckedEdition:
    return replace(
        own, gate=match_acknowledgments(own.report, acks, frozenset({own.version.sha256}))
    )


def checks_of(own: CheckedEdition, **otherwise: str) -> dict[CellName, SumCheck]:
    found = {}
    for number, each in enumerate(unread_operands(own)):
        name = each.cell.name
        text = otherwise.get(f"{dept(name)}_{name.column}", f"{each.held:,}")
        call = 1 + number // 2
        found[name] = SumCheck(name, each.held, each.sums, text, call, DAY, PROMPT)
    return found


def dept(name: CellName) -> str:
    return name.row_key.partition("=")[2]


def fates(own: CheckedEdition, checks: Mapping[CellName, SumCheck]) -> dict[str, str | None]:
    return {
        f"{each.failure.key.check_id}:{each.failure.key.column}": each.why
        if isinstance(each, Holds)
        else None
        for each in open_sums(own, checks)
    }


@pytest.mark.parametrize(
    ("column", "held", "read", "as_held"),
    [
        ("adopted", "4626003", "4,626,003", True),
        ("adopted", "4626003", "4.626,003", True),
        ("ytd_variance", "-979231", "(979,231)", True),
        ("ytd_variance", "-979231", "979,231", False),
        ("adopted", "4626003", "4,628,003", False),
        ("adopted", "4626003", "4,62[68],003", False),
        ("adopted", "4626003", "blank", False),
        ("adopted", "4626003", "as shown", False),
    ],
)
def test_the_check_reads_a_number_as_held_only_when_it_gives_that_number_and_no_other(
    column: str, held: str, read: str, as_held: bool
) -> None:
    name = CellName(SHA, O2, str(key("police")), column)
    assert SumCheck(name, Decimal(held), (), read, 1, DAY, PROMPT).as_held is as_held


def test_the_check_is_shown_each_operand_of_a_failing_sum_that_no_record_gives_once() -> None:
    rows: dict[str, Printed] = {
        TOTAL: {"ytd_target": "12", "ytd_actual": "9", "ytd_variance": "3"},
        "fire": {"ytd_target": "t", "ytd_actual": "2", "ytd_variance": "0"},
        "police": {"ytd_target": "11", "ytd_actual": "7", "ytd_variance": "3"},
    }
    own = edition(rows)
    fire = batch_cell("fire", "ytd_target")
    (decision,) = decide_batch(own, {fire: reads("2")}, READS_ALONE).decisions
    own = gated(with_record(own, decision))
    failing = {(each.key.check_id, str(each.key.column)) for each in own.gate.blocking}
    assert failing == {("ytd_variance", "ytd_variance"), ("departments_add_up", "ytd_target")}
    shown = unread_operands(own)
    columns = f"departments_add_up of dept={TOTAL} in ytd_target"
    police = "ytd_variance of dept=police in ytd_variance"
    assert {
        (dept(each.cell.name), each.cell.name.column): (each.cell.seen, str(each.held), each.sums)
        for each in shown
    } == {
        (TOTAL, "ytd_target"): ("12", "12", (columns,)),
        ("police", "ytd_target"): ("11", "11", (columns, police)),
        ("police", "ytd_actual"): ("7", "7", (police,)),
        ("police", "ytd_variance"): ("3", "3", (police,)),
    }
    assert len(shown) == 4
    (document,) = own.parsed
    boxes = {word.box: word.text for page in document.doc.pages for word in page.words}
    assert all(boxes[each.cell.box] == each.cell.seen for each in shown)


ZONING = "phl_dept_l_and_i_zoning_board_of_adjustment"
OF_THE_ZONING_BOARD = Sha256("27abb15278d16ba05605d62eb6b14f8e38646d6039382f6b9b9b8382938f1182")
OF_THE_PANEL = {Reading.PANEL_PROVEN, Reading.PANEL_AGREED, Reading.PANEL_UNCERTAIN}


def with_readings(own: CheckedEdition, reading: Reading) -> CheckedEdition:
    record = None if reading is Reading.DIRECT else "a_record"
    cells = {
        at: replace(cell, reading=reading, review_id=record)
        for at, (cell, _) in scanned_cells(own).items()
        if isinstance(cell, Amount)
    }
    return gated(with_cells(own, cells))


@pytest.mark.parametrize("reading", set(Reading) - {Reading.DIRECT})
def test_the_check_is_shown_one_cell_with_a_build_s_record_and_no_other(reading: Reading) -> None:
    fails = {"ytd_target": "10", "ytd_actual": "7", "ytd_variance": "4"}
    shown = {
        (sha == OF_THE_ZONING_BOARD, dept(each.cell.name), each.cell.name.column)
        for sha in (OF_THE_ZONING_BOARD, SHA)
        for each in unread_operands(
            with_readings(edition({ZONING: fails, "phl_dept_police": fails}, sha=sha), reading)
        )
    }
    assert shown == (set() if reading in OF_THE_PANEL else {(True, ZONING, "ytd_actual")})


def test_a_sum_whose_every_operand_is_read_as_held_is_the_city_s_own() -> None:
    own = gated(edition(SHORT))
    (sum_,) = open_sums(own, checks_of(own))
    assert isinstance(sum_, CitysOwn)
    ack = sum_.acknowledgment
    assert ack.kind is AckKind.SOURCE_ARITHMETIC
    assert ack.id == "qcmr-obligations-fy2008-q2-departments-add-up-total-general-fund-adopted"
    assert [value for expected in ack.expects for *_, value in expected.operands] == [
        "12",
        "1",
        "10",
    ]
    assert "sum_checks.tsv" in ack.reason
    assert "calls 1 and 2" in ack.reason
    assert (ack.reviewed_by, ack.reviewed_on) == ("datadesk panel sums", DAY)
    assert gated(own, [ack]).gate.blocking == ()
    assert open_sums(gated(own, [ack]), checks_of(own)) == ()


def test_a_sum_with_an_operand_that_is_not_read_as_held_holds_its_edition() -> None:
    own = gated(edition(SHORT))
    as_held = checks_of(own)
    police = CellName(SHA, O2, str(key("police")), "adopted")
    moved = {**as_held, police: replace(as_held[police], held=Decimal(11), read="11")}
    without = {name: each for name, each in as_held.items() if name != police}
    for checks in (checks_of(own, police_adopted="11"), without, moved):
        (why,) = fates(own, checks).values()
        assert why is not None
        assert str(police.row_key) in why


@pytest.mark.parametrize("read", ["10", "[17]0", "11"])
def test_a_failing_sum_that_reads_a_panel_cell_takes_no_acknowledgment(read: str) -> None:
    own = edition(SHORT | {"police": {"adopted": "t"}})
    as_held = checks_of(gated(edition(SHORT)))
    cells = {batch_cell("police", "adopted"): reads(read) if read != "11" else split("10", "14")}
    (decision,) = decide_batch(own, cells, READS_ALONE).decisions
    own = gated(with_record(own, decision))
    (sum_,) = open_sums(own, as_held)
    assert isinstance(sum_, Holds)
    assert "reads 1 cell with a panel record" in sum_.why


THIRD = {
    TOTAL: {"adopted": "12", "projection": "7", "projection_vs_adopted": "5"},
    "police": {"adopted": "10", "projection": "6?", "projection_vs_adopted": "4"},
}


def third(checks: Mapping[CellName, SumCheck], *read: str) -> dict[str, BatchKind]:
    own = gated(edition(THIRD))
    known = {CellName(SHA, O2, str(key("police")), column) for column in read}
    return {
        cell.name.column: kind
        for cell, kind in third_batch(own, SPEC, checks, frozenset(known)).items()
    }


def test_the_third_batch_is_what_the_check_reads_otherwise_and_what_it_frees() -> None:
    own = gated(edition(THIRD))
    assert third(checks_of(own)) == {}
    otherwise = checks_of(own, police_adopted="12")
    both = {"adopted": BatchKind.DOUBTED, "projection": BatchKind.FREED}
    assert third(otherwise) == both
    assert third(otherwise, "projection") == {"adopted": BatchKind.DOUBTED}
    assert third(otherwise, "adopted") == {}
    assert third({}) == {}
    variance = checks_of(own, police_projection_vs_adopted="5")
    assert third(variance) == {
        "projection_vs_adopted": BatchKind.DOUBTED,
        "projection": BatchKind.FREED,
    }
