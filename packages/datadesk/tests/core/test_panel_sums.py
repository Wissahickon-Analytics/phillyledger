from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from packages.datadesk.tests.core.test_panel_batch import (
    O2,
    O3,
    READS_ALONE,
    SHA,
    TOTAL,
    Printed,
    batch_cell,
    column_and_told,
    edition,
    key,
    split,
    with_record,
)
from packages.datadesk.tests.core.test_panel_rule import decide_batch, reads

from checkedtables.cells import Amount, Reading
from checkedtables.checks.acks import (
    AckKind,
    Acknowledgment,
    ExpectedFailure,
    match_acknowledgments,
)
from checkedtables.checks.engine import Outcome
from checkedtables.refs import Sha256
from checkedtables.table import Severity
from datadesk.core.catalog import DatasetSpec, VintagePolicy
from datadesk.core.checks.run import CheckedEdition, with_cells
from datadesk.core.panel.cells import (
    BatchCell,
    BatchKind,
    calls_of,
    last_reads,
    scanned_cells,
)
from datadesk.core.panel.reads import MODELS, RUNS, Call, CellName, PanelRead, Reader
from datadesk.core.panel.sums import (
    BlindRead,
    BlindReads,
    CitysOwn,
    Holds,
    ReadsUncertain,
    SumCheck,
    blind_reads,
    open_sums,
    second_pass,
    third_batch,
    unfit,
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
        for each in open_sums(own, checks, {}, {})
    }


def with_records(printed: Mapping[str, Printed], reading: Reading, *records: str) -> CheckedEdition:
    own = edition(printed)
    cells = {
        at: replace(cell, reading=reading, review_id=record)
        for at, (cell, shown) in scanned_cells(own).items()
        if (record := f"{dept(shown.name)}_{shown.name.column}") in records
        and isinstance(cell, Amount)
    }
    assert len(cells) == len(records)
    return gated(with_cells(own, cells))


def adopted(name: str) -> CellName:
    return CellName(SHA, O2, str(key(name)), "adopted")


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
    (sum_,) = open_sums(own, checks_of(own), {}, {})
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
    assert open_sums(gated(own, [ack]), checks_of(own), {}, {}) == ()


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


CALLS_OF = {TOTAL: (79, 101), "fire": (80, 101), "police": (80, 102)}
AS_HELD = ("10", "10")
MISREAD = (("10", "18"), ("18", "10"), ("18", "18"), ("10", "1[08]"), ("blank", "10"))
OTHER_MODELS = (Reader.SOL, Reader.OPUS)


def by(reader: Reader, run: int, number: int) -> Call:
    return Call(reader, run, MODELS[reader], number, date(2026, 12, 27 + run), PROMPT)


def read_twice(
    own: CheckedEdition, seen: str = "10", **otherwise: tuple[str, str] | None
) -> BlindReads:
    shown = {each.cell.name: f"{each.held:,}" for each in unread_operands(own)}
    reads: dict[Reader, dict[CellName, tuple[BlindRead, BlindRead]]] = {}
    for reader in Reader:
        reads[reader] = {}
        for name, held in shown.items():
            told = otherwise.get(reader, AS_HELD) if dept(name) == "police" else (held, held)
            if told is not None:
                first, second = CALLS_OF[dept(name)]
                one, two = told
                reads[reader][name] = (
                    BlindRead(by(reader, 1, first), one),
                    BlindRead(by(reader, 2, second), two),
                )
    return BlindReads({**shown, adopted("police"): seen}, reads)


def test_a_sum_is_the_citys_own_when_both_reads_of_astra_give_each_operand() -> None:
    own = gated(edition(SHORT))
    (sum_,) = open_sums(own, read_twice(own), {}, {})
    assert isinstance(sum_, CitysOwn)
    ack = sum_.acknowledgment
    assert ack.kind is AckKind.SOURCE_ARITHMETIC
    assert (
        "The two blind reads of gpt-6.3-astra gave each of its 3 operands as held, in calls 79 and"
        " 80 of run 1 and calls 101 and 102 of run 2 of docs/evidence/panel/runs.tsv, and none has"
        " a panel record."
    ) in ack.reason
    assert (ack.reviewed_by, ack.reviewed_on) == ("datadesk panel sums", date(2026, 12, 29))
    assert gated(own, [ack]).gate.blocking == ()

    for astra_alone in (
        read_twice(own, "t0", sol=("18", "18"), opus=("blank", "1[08]")),
        read_twice(own, sol=None, opus=None),
    ):
        assert open_sums(own, astra_alone, {}, {}) == (sum_,)


@pytest.mark.parametrize("astra", MISREAD)
def test_a_number_that_astra_misreads_is_held_by_the_other_two_models_and_ocr(
    astra: tuple[str, str],
) -> None:
    own = gated(edition(SHORT))
    (sum_,) = open_sums(own, read_twice(own, astra=astra), {}, {})
    assert isinstance(sum_, CitysOwn)
    ack = sum_.acknowledgment
    assert ack.kind is AckKind.SOURCE_ARITHMETIC
    assert ack.reason.endswith(
        " The two blind reads of gpt-6.3-astra gave 2 of its 3 operands as held. They did not both"
        " give adopted of dept=police, which both blind reads of gpt-6.2-sol, both of"
        " claude-opus-5-6 and OCR gave as held. The reads are in calls 79 and 80 of run 1 and calls"
        " 101 and 102 of run 2 of docs/evidence/panel/runs.tsv, and no operand has a panel record."
    )
    assert (ack.reviewed_by, ack.reviewed_on) == ("datadesk panel sums", date(2026, 12, 29))
    assert gated(own, [ack]).gate.blocking == ()


NOT_ALL_FIVE: dict[str, dict[str, Any]] = {
    **{
        f"{reader} {told}": {reader.value: told}
        for reader in OTHER_MODELS
        for told in (*MISREAD, None)
    },
    **{f"ocr {seen}": {"seen": seen} for seen in ("18", "l0", "1 0", "")},
}


@pytest.mark.parametrize("otherwise", NOT_ALL_FIVE.values(), ids=NOT_ALL_FIVE)
def test_a_number_that_astra_misreads_holds_its_sum_unless_all_five_other_reads_give_it(
    otherwise: dict[str, Any],
) -> None:
    own = gated(edition(SHORT))
    (sum_,) = open_sums(own, read_twice(own, astra=("10", "18"), **otherwise), {}, {})
    assert isinstance(sum_, Holds)
    assert sum_.why == (
        "neither the two blind reads of gpt-6.3-astra nor those of the other two models and OCR"
        " give adopted of dept=police as held"
    )


def test_a_number_that_astra_has_not_read_twice_holds_its_sum() -> None:
    own = gated(edition(SHORT))
    (sum_,) = open_sums(own, read_twice(own, astra=None), {}, {})
    assert isinstance(sum_, Holds)
    assert "adopted of dept=police" in sum_.why


@pytest.mark.parametrize("astra", [AS_HELD, MISREAD[0]])
@pytest.mark.parametrize("reading", [Reading.PANEL_PROVEN, Reading.PANEL_AGREED])
def test_the_blind_reads_free_no_sum_that_reads_a_settled_cell(
    reading: Reading, astra: tuple[str, str]
) -> None:
    as_held = read_twice(gated(edition(SHORT)), astra=astra)
    own = with_records(SHORT, reading, "police_adopted")
    (sum_,) = open_sums(own, as_held, {adopted("police"): DAY}, {"police_adopted": ()})
    assert isinstance(sum_, Holds)
    assert "reads 1 cell with a panel record" in sum_.why


@pytest.mark.parametrize("astra", [AS_HELD, MISREAD[0]])
def test_the_blind_reads_free_no_sum_whose_value_has_moved(astra: tuple[str, str]) -> None:
    as_held = read_twice(gated(edition(SHORT)), astra=astra)
    moved = gated(edition(SHORT | {"police": {"adopted": "9"}}))
    (sum_,) = open_sums(moved, as_held, {}, {})
    assert isinstance(sum_, Holds)
    assert "adopted of dept=police" in sum_.why


def test_a_sum_that_only_warns_takes_no_record() -> None:
    parents = {"courts/clerk": "courts", "courts/judges": "courts"}
    rows = {"courts": "9", "courts/clerk": "3", "courts/judges": "5"}
    printed = {name: {"adopted": value} for name, value in rows.items()}
    own = gated(edition(printed, parents, O3))
    (failing,) = (each for each in own.report.results if each.outcome is Outcome.FAIL)
    assert failing.severity is Severity.WARN
    seen = {shown.name: shown.seen for _, shown in scanned_cells(own).values()}
    assert len(seen) == 3
    reads = {
        reader: {
            name: (BlindRead(by(reader, 1, 79), text), BlindRead(by(reader, 2, 101), text))
            for name, text in seen.items()
        }
        for reader in Reader
    }
    assert open_sums(own, BlindReads(seen, reads), {}, {}) == ()


@pytest.mark.parametrize("reader", Reader)
def test_a_cell_has_both_blind_reads_of_a_model_once_runs_tsv_names_the_call_of_each(
    reader: Reader,
) -> None:
    scored = batch_cell("zoo", "adopted").cell
    fourth = replace(batch_cell("fire", "adopted"), batch=4)
    fifth = replace(batch_cell("police", "adopted"), batch=5)
    cells = [replace(batch_cell("law", "adopted"), batch=1), fourth, fifth]
    texts = [
        PanelRead(cell.name, run, f"{run}")
        for cell in (scored, *(each.cell for each in cells))
        for run in RUNS
    ]
    reads = dict.fromkeys(Reader, texts)
    calls = calls_on(DAY, 1, 2, 3)
    every = blind_reads([scored], cells, calls, reads)
    assert every.seen == {each.name: each.seen for each in (scored, *(own.cell for own in cells))}
    assert {
        dept(name): [(each.call.reader, each.call.run, each.call.batch, each.text) for each in own]
        for name, own in every.reads[reader].items()
    } == {
        name: [(reader, 1, call, "1"), (reader, 2, call, "2")]
        for name, call in (("zoo", 1), ("law", 1), ("fire", 2), ("police", 3))
    }
    others = {each: every.reads[each] for each in Reader if each is not reader}

    def left(calls: Sequence[Call], reads: Mapping[Reader, Sequence[PanelRead]]) -> set[str]:
        found = blind_reads([scored], cells, calls, reads).reads
        assert {each: found[each] for each in others} == others
        return {dept(name) for name in found[reader]}

    for left_out in ((reader, 1, 3), (reader, 2, 3)):
        some = [call for call in calls if (call.reader, call.run, call.batch) != left_out]
        assert left(some, reads) == {"zoo", "law", "fire"}
    assert left([call for call in calls if call.reader is not reader], reads) == set()
    assert left(calls, {**reads, reader: texts[:-1]}) == {"zoo", "law", "fire"}
    assert left(calls, dict.fromkeys(others, texts)) == set()


@pytest.mark.parametrize("reading", [Reading.PANEL_PROVEN, Reading.PANEL_AGREED])
def test_a_failing_sum_that_reads_a_panel_cell_takes_no_acknowledgment(reading: Reading) -> None:
    own = with_records(SHORT, reading, "police_adopted")
    as_held = checks_of(gated(edition(SHORT)))
    (sum_,) = open_sums(own, as_held, {adopted("police"): DAY}, {"police_adopted": ()})
    assert isinstance(sum_, Holds)
    assert "reads 1 cell with a panel record" in sum_.why


@pytest.mark.parametrize("read", ["10", "[17]0", "11"])
def test_a_failing_sum_that_reads_an_uncertain_cell_takes_a_record_that_says_so(read: str) -> None:
    own = edition(SHORT | {"police": {"adopted": "t"}})
    as_held = checks_of(gated(edition(SHORT)))
    cells = {batch_cell("police", "adopted"): reads(read) if read != "11" else split("10", "14")}
    (decision,) = decide_batch(own, cells, READS_ALONE).decisions
    own = gated(with_record(own, decision))
    panel = {adopted("police"): DAY}, {"read": ("14",)}
    (sum_,) = open_sums(own, as_held, *panel)
    assert isinstance(sum_, ReadsUncertain)
    ack = sum_.acknowledgment
    assert ack.kind is AckKind.UNCERTAIN_READING
    assert ack.id == "qcmr-obligations-fy2008-q2-departments-add-up-total-general-fund-adopted"
    assert ack.expects == (ExpectedFailure.of(sum_.failure),)
    assert (ack.reviewed_by, ack.reviewed_on) == ("datadesk panel sums", DAY)
    covered = gated(own, [ack])
    assert covered.gate.covered == ((sum_.failure, ack.id),)
    assert covered.gate.blocking == ()
    assert open_sums(covered, as_held, *panel) == ()


def test_the_record_names_the_sum_its_residual_and_each_uncertain_cell_with_its_candidates() -> (
    None
):
    own = with_records(SHORT, Reading.PANEL_UNCERTAIN, "fire_adopted", "police_adopted")
    others = {"fire_adopted": (), "police_adopted": ("14", "18"), "another": ("99",)}
    read = {adopted("fire"): DAY, adopted("police"): DAY}
    (sum_,) = open_sums(own, checks_of(own), read, others)
    assert isinstance(sum_, ReadsUncertain)
    reason = sum_.acknowledgment.reason
    assert f"On page 1, departments_add_up of dept={TOTAL} in adopted" in reason
    assert "a residual of 1." in reason
    assert "2 cells that the panel rule graded uncertain" in reason
    assert "adopted of dept=fire is 1, with no other candidate" in reason
    assert "adopted of dept=police is 10, with the other candidates 14 and 18" in reason
    assert "does not know whether a reading or the City's sum is wrong" in reason
    assert "99" not in reason


def test_a_sum_whose_every_operand_has_a_record_takes_the_day_of_the_panel_s_last_read() -> None:
    records = (f"{TOTAL}_adopted", "fire_adopted", "police_adopted")
    own = with_records(SHORT, Reading.PANEL_UNCERTAIN, *records)
    assert unread_operands(own) == ()
    others = dict.fromkeys(records, ())
    read = {adopted(TOTAL): DAY, adopted("fire"): date(2026, 12, 25), adopted("police"): DAY}
    (sum_,) = open_sums(own, {}, read, others)
    assert isinstance(sum_, ReadsUncertain)
    assert sum_.acknowledgment.reviewed_on == date(2026, 12, 25)


def test_a_sum_that_the_check_saw_after_the_panel_s_last_read_takes_the_day_of_the_check() -> None:
    own = with_records(SHORT, Reading.PANEL_UNCERTAIN, "police_adopted")
    read = {adopted("police"): date(2026, 12, 23)}
    (sum_,) = open_sums(own, checks_of(own), read, {"police_adopted": ()})
    assert isinstance(sum_, ReadsUncertain)
    assert sum_.acknowledgment.reviewed_on == DAY


def test_an_uncertain_cell_frees_no_sum_with_an_operand_that_nothing_read_again() -> None:
    own = with_records(SHORT, Reading.PANEL_UNCERTAIN, "police_adopted")
    others = {"police_adopted": ()}
    as_held, otherwise = checks_of(own), checks_of(own, fire_adopted="7")
    police, both = {adopted("police"): DAY}, {adopted("police"): DAY, adopted("fire"): DAY}
    without = {name: each for name, each in as_held.items() if name != adopted("fire")}
    fire = replace(as_held[adopted("fire")], held=Decimal(7), read="7")
    moved = {**as_held, adopted("fire"): fire}
    for checks in (otherwise, without, moved):
        (held,) = open_sums(own, checks, police, others)
        assert isinstance(held, Holds)
        assert "adopted of dept=fire" in held.why
        assert "police" not in held.why
        (named,) = open_sums(own, checks, both, others)
        assert isinstance(named, ReadsUncertain)
    recorded = with_cells(
        own,
        {
            at: replace(cell, reading=Reading.REVIEWED, review_id="a_build")
            for at, (cell, shown) in scanned_cells(own).items()
            if shown.name == adopted("fire") and isinstance(cell, Amount)
        },
    )
    (named,) = open_sums(gated(recorded), without, police, others)
    assert isinstance(named, ReadsUncertain)


def test_a_sum_with_no_printed_total_holds_its_edition_whatever_it_reads() -> None:
    printed = {**SHORT, TOTAL: {"adopted": ""}}
    own = with_records(printed, Reading.PANEL_UNCERTAIN, "fire_adopted", "police_adopted")
    (failure,) = own.gate.blocking
    assert failure.outcome is Outcome.MISSING_TOTAL
    read = {adopted("fire"): DAY, adopted("police"): DAY}
    (sum_,) = open_sums(own, {}, read, {"fire_adopted": (), "police_adopted": ()})
    assert isinstance(sum_, Holds)
    assert "no residual" in sum_.why


def test_the_record_of_a_sum_covers_nothing_once_a_value_of_it_changes() -> None:
    own = with_records(SHORT, Reading.PANEL_UNCERTAIN, "police_adopted")
    read = {adopted("police"): DAY}
    (sum_,) = open_sums(own, checks_of(own), read, {"police_adopted": ()})
    assert isinstance(sum_, ReadsUncertain)
    for changed in ({"fire": {"adopted": "0"}}, {"police": {"adopted": "9"}}):
        after = with_records(SHORT | changed, Reading.PANEL_UNCERTAIN, "police_adopted")
        gate = gated(after, [sum_.acknowledgment]).gate
        assert gate.covered == ()
        assert len(gate.blocking) == len(gate.mismatched) == 1
        assert not gate.passed


def calls_on(day: date, *batches: int) -> list[Call]:
    return [
        Call(reader, run, "a model", number, day, PROMPT)
        for reader in Reader
        for run in RUNS
        for number in batches
    ]


def test_a_cell_of_a_batch_is_read_on_the_day_of_its_last_call_once_every_call_is_in() -> None:
    scored, alone = batch_cell("zoo", "adopted").cell, batch_cell("law", "adopted").cell
    first, second = batch_cell("fire", "adopted"), replace(batch_cell("police", "adopted"), batch=2)
    also = replace(batch_cell("zoo", "adopted"), batch=2)
    cells = [first, second, also]
    late = date(2026, 12, 26)
    *some, last = calls_on(DAY, 2)
    of_the_first = calls_on(date(2026, 12, 23), 1)
    read = last_reads([scored, alone], cells, [*of_the_first, *some, replace(last, read_on=late)])
    assert read == {
        alone.name: date(2026, 12, 23),
        first.cell.name: date(2026, 12, 23),
        also.cell.name: date(2026, 12, 23),
        second.cell.name: late,
    }
    assert last_reads([scored, alone], cells, [*of_the_first, *some]).keys() == {
        alone.name,
        first.cell.name,
        also.cell.name,
    }


THIRD = {
    TOTAL: {"adopted": "12", "projection": "7", "projection_vs_adopted": "5"},
    "police": {"adopted": "10", "projection": "6?", "projection_vs_adopted": "4"},
}


def of_police(*columns: str) -> frozenset[CellName]:
    return frozenset(CellName(SHA, O2, str(key("police")), column) for column in columns)


def third(
    checks: Mapping[CellName, SumCheck], score: Sequence[str] = (), drawn: Sequence[str] = ()
) -> dict[str, BatchKind]:
    own = gated(edition(THIRD))
    found = third_batch(own, SPEC, checks, of_police(*score), of_police(*drawn))
    return {cell.name.column: kind for cell, kind in found.items()}


def test_the_third_batch_is_what_the_check_reads_otherwise_and_what_it_frees() -> None:
    own = gated(edition(THIRD))
    assert third(checks_of(own)) == {}
    otherwise = checks_of(own, police_adopted="12")
    both = {"adopted": BatchKind.DOUBTED, "projection": BatchKind.FREED}
    assert third(otherwise) == both
    assert third(otherwise, drawn=["projection"]) == {"adopted": BatchKind.DOUBTED}
    assert third(otherwise, score=["projection"]) == both
    for asked in ({"score": ["adopted"]}, {"drawn": ["adopted"]}):
        assert third(otherwise, **asked) == {}
    assert third({}) == {}
    variance = checks_of(own, police_projection_vs_adopted="5")
    assert third(variance) == {
        "projection_vs_adopted": BatchKind.DOUBTED,
        "projection": BatchKind.FREED,
    }


def test_a_freed_cell_that_the_panel_has_read_is_in_no_call_and_is_decided_on_those_reads() -> None:
    own = gated(edition(THIRD))
    (scored,) = (
        shown for _, shown in scanned_cells(own).values() if shown.name in of_police("projection")
    )
    checks = checks_of(own, police_adopted="12")
    found = third_batch(own, SPEC, checks, frozenset({scored.name}), frozenset())
    cells = [BatchCell(3, kind, cell, None, ()) for cell, kind in found.items()]
    asked = [
        cell.name.column
        for run in RUNS
        for call in calls_of([scored], cells, 3, run)
        for cell in call.cells
    ]
    assert asked == ["adopted"] * len(RUNS)
    given = {"adopted": reads("12"), "projection": reads("8")}
    decided = decide_batch(own, {each: given[each.cell.name.column] for each in cells}, READS_ALONE)
    assert column_and_told(decided.decisions) == {
        "adopted": ("proven", "12"),
        "projection": ("uncertain", "8"),
    }


OFF_BY_ONE = {
    TOTAL: {"ytd_target": "16", "ytd_actual": "9", "ytd_variance": "6"},
    "police": {"ytd_target": "10", "ytd_actual": "7?", "ytd_variance": "3"},
    "fire": {"ytd_target": "5", "ytd_actual": "2?", "ytd_variance": "3"},
}


def second(
    printed: Mapping[str, Printed], score: Sequence[str] = (), drawn: Sequence[str] = ()
) -> dict[tuple[str, str], BatchKind]:
    own = gated(edition(printed))
    found = second_pass(own, SPEC, of_police(*score), of_police(*drawn))
    return {(dept(cell.name), cell.name.column): kind for cell, kind in found.items()}


def test_the_second_pass_holds_every_unread_operand_of_an_open_failure() -> None:
    own = gated(edition(OFF_BY_ONE))
    failing = {(each.key.check_id, each.key.column) for each in own.gate.blocking}
    assert failing == {("ytd_variance", "ytd_variance"), ("departments_add_up", "ytd_target")}
    operands = {
        *((TOTAL, column) for column in OFF_BY_ONE[TOTAL]),
        ("police", "ytd_target"),
        ("fire", "ytd_target"),
    }
    assert {
        (dept(each.cell.name), each.cell.name.column) for each in unread_operands(own)
    } == operands
    fire, police = ("fire", "ytd_actual"), ("police", "ytd_actual")
    freed = {fire: BatchKind.FREED, police: BatchKind.FREED}
    whole = dict.fromkeys(operands, BatchKind.DOUBTED) | freed
    assert second(OFF_BY_ONE) == whole
    assert second(OFF_BY_ONE, score=["ytd_actual"]) == whole
    del whole[police]
    assert second(OFF_BY_ONE, drawn=["ytd_actual"]) == whole
    del whole["police", "ytd_target"]
    assert second(OFF_BY_ONE, score=["ytd_target"]) == whole
    assert second(OFF_BY_ONE, drawn=["ytd_target"]) == whole
    mended = {**OFF_BY_ONE, TOTAL: {**OFF_BY_ONE[TOTAL], "ytd_target": "15"}}
    assert second(mended) == {}


def test_the_second_pass_holds_a_rule_cell_that_no_batch_holds_though_no_sum_is_open() -> None:
    printed = {"police": {"adopted": "10", "projection": "6?", "projection_vs_adopted": "4"}}
    assert second(printed) == {}
    own = with_records(printed, Reading.PANEL_UNCERTAIN, "police_adopted")
    assert own.gate.blocking == ()
    (adopted, projection) = (of_police(column) for column in ("adopted", "projection"))
    for score in (frozenset[CellName](), projection):
        found = second_pass(own, SPEC, score, adopted)
        assert {cell.name: kind for cell, kind in found.items()} == dict.fromkeys(
            projection, BatchKind.FREED
        )
    assert second_pass(own, SPEC, frozenset(), adopted | projection) == {}


def test_a_record_that_no_longer_fits_its_sum_is_unfit() -> None:
    own = gated(edition(SHORT))
    (sum_,) = open_sums(own, checks_of(own), {}, {})
    assert isinstance(sum_, CitysOwn)
    ack = sum_.acknowledgment
    assert unfit(gated(own, [ack])) == frozenset()
    moved = {**SHORT, "police": {"adopted": "9"}}
    mended = {**SHORT, "police": {"adopted": "11"}}
    for printed in (moved, mended):
        assert unfit(gated(edition(printed), [ack])) == {ack.id}


@pytest.mark.parametrize("sha", [OF_THE_ZONING_BOARD, SHA])
def test_the_third_batch_holds_a_number_that_the_owner_was_told_of_though_read_as_held(
    sha: Sha256,
) -> None:
    fails = {"ytd_target": "10", "ytd_actual": "7", "ytd_variance": "4"}
    own = gated(edition({ZONING: fails, "phl_dept_police": fails}, sha=sha))
    checks = checks_of(own)
    assert all(each.as_held for each in checks.values())
    named = CellName(sha, O2, str(key(ZONING)), "ytd_actual")
    found = third_batch(own, SPEC, checks, frozenset(), frozenset())
    assert {cell.name: kind for cell, kind in found.items()} == (
        {named: BatchKind.DOUBTED} if sha == OF_THE_ZONING_BOARD else {}
    )
    assert third_batch(own, SPEC, checks, frozenset({named}), frozenset()) == {}
    assert third_batch(own, SPEC, checks, frozenset(), frozenset({named})) == {}
