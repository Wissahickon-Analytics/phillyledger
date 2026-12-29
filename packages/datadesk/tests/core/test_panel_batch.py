from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from itertools import product

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from packages.checkedtables.tests.built import row
from packages.datadesk.tests.core.test_panel_rule import decide_batch, reads

from checkedtables.cells import Amount, Blank, Cell, Reading, Unreadable
from checkedtables.checks.acks import match_acknowledgments
from checkedtables.checks.engine import Outcome, run_checks
from checkedtables.columns import Binding
from checkedtables.kinds import Grade, SourceKind, UnreadableReason, ValueKind
from checkedtables.pipeline import CutPage, CutPages
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.table import Column, RowKey, RowKind, Severity, Table, TableId
from checkedtables.words import Document, Page, Word, WordSource
from datadesk.core.checks.run import CheckedEdition, declared_checks
from datadesk.core.context import Parsed, ParsedDocument
from datadesk.core.domain import DocumentVersion, EditionKey, Period
from datadesk.core.panel import batch, joint
from datadesk.core.panel.batch import DecidedBatch
from datadesk.core.panel.cells import BatchCell, BatchKind, column_of
from datadesk.core.panel.joint import OpenCell, TooMany, choose_together
from datadesk.core.panel.reads import CellName, PanelCell
from datadesk.core.panel.rule import (
    THRESHOLDS,
    AgreedReads,
    CellReads,
    Chosen,
    Decided,
    Decision,
    InkUse,
    JointChoice,
    NoCandidate,
    Thresholds,
    candidates,
    decide,
    glyphs_of,
    named,
    sums_of,
    try_candidates,
)
from datadesk.core.tables.catalog import entry

READS_ALONE = Thresholds(AgreedReads.MODELS_ALONE, 2, InkUse.RANK)
SHA = Sha256("d" * 64)
Q2 = Period(date(2007, 10, 1), date(2007, 12, 31))
O2, O3 = "qcmr_obligations", "qcmr_personal_services"
TOTAL = "total_general_fund"

IN_PRINT = ("ytd_target", "ytd_actual", "ytd_variance")

type Printed = Mapping[str, str]


def key(name: str, table: str = O2) -> RowKey:
    if table == O2:
        return RowKey.of(dept=name)
    section, _, line = name.partition("/")
    parts = {"line": line} if line else {}
    return RowKey.of(section=section, metric="class_100", **parts)


def edition(
    rows: Mapping[str, Printed],
    parents: Mapping[str, str] | None = None,
    table: str = O2,
    sha: Sha256 = SHA,
) -> CheckedEdition:
    version = DocumentVersion(sha, EditionKey("qcmr", Q2), "1", (), "title", Q2, None)
    words: list[Word] = []
    columns = tuple(dict.fromkeys(name for cells in rows.values() for name in cells))

    def printed(text: str) -> Cell:
        if not text:
            return Blank()
        faint = text.endswith("?")
        shown, ref = text.removesuffix("?"), WordRef(sha, 1, len(words))
        box = Box(len(words), 0, len(words) + 1, 1)
        words.append(Word(ref, shown, box, None, None, 80.0 if faint else 99.0))
        if not shown.lstrip("-").isdigit():
            return Unreadable(shown, (ref,), UnreadableReason.NOT_A_NUMBER, f"null_{len(words)}")
        return Amount(Decimal(shown), shown, (ref,), SourceKind.OCR)

    above = {name: (parents or {}).get(name, TOTAL) for name in rows}
    built = tuple(
        replace(
            row(name, *(printed(cells.get(column, "")) for column in columns)),
            key=key(name, table),
            kind=RowKind.TOTAL if name == TOTAL else RowKind.ITEM,
            parent=key(above[name], table) if above[name] in rows and name != TOTAL else None,
        )
        for name, cells in rows.items()
    )
    names = tuple(Column(name, ValueKind.MONEY, name, True) for name in columns)
    era = entry(table).eras[0]
    made = Table(TableId(table), sha, era.name, (1,), names, built)
    binding = Binding(era.name, (), 0.0)
    cut = CutPages(era, binding, (CutPage(1, SourceKind.OCR, (), binding, (), ()),), ())
    page = Page(sha, 1, 612, 792, 0, WordSource(SourceKind.OCR, "a test"), tuple(words))
    parsed = ParsedDocument(
        version, table, Document(sha, (page,)), Parsed((made,), (cut,), (), frozenset())
    )
    report = run_checks((made,), declared_checks((parsed,), Q2))
    gate = match_acknowledgments(report, (), frozenset({sha}))
    return CheckedEdition(table, version, (parsed,), report, gate)


def batch_cell(
    name: str,
    column: str,
    seen: str = "t",
    kind: BatchKind = BatchKind.RULE,
    reports: Sequence[tuple[str, int]] = (),
    table: str = O2,
) -> BatchCell:
    named = CellName(SHA, table, str(key(name, table)), column)
    printed = tuple((report, Decimal(value)) for report, value in reports)
    return BatchCell(1, kind, PanelCell(named, 1, Box(0, 0, 1, 1), seen), None, printed)


def split(*values: str) -> CellReads:
    return reads(*(value for value in values for _ in range(6 // len(values))))


def most(first: str, then: str) -> CellReads:
    return reads(first, first, first, first, then, then)


def told(decision: Decision) -> tuple[str, str]:
    match decision:
        case Decided() | Chosen():
            return str(decision.grade), str(decision.value)
        case NoCandidate():
            return "none", ""


def column_and_told(decisions: Sequence[Decision]) -> dict[str, tuple[str, str]]:
    return {each.cell.name.column: told(each) for each in decisions}


def by_row(decided: DecidedBatch) -> dict[str, tuple[str, str]]:
    return {
        dict(RowKey.parse(each.cell.name.row_key).parts)["dept"]: told(each)
        for each in decided.decisions
    }


def steps_of(decided: DecidedBatch) -> list[dict[str, tuple[str, str]]]:
    return [column_and_told(step) for step in decided.steps]


def test_a_round_gives_the_settled_cells_their_records_and_the_next_reads_them() -> None:
    own = edition({"police": {"ytd_target": "10", "ytd_actual": "t", "ytd_variance": "t"}})
    cells = {
        batch_cell("police", "ytd_actual"): split("6", "8"),
        batch_cell("police", "ytd_variance"): reads("4"),
    }
    decided = decide_batch(own, cells, READS_ALONE)
    assert steps_of(decided) == [
        {"ytd_variance": ("agreed", "4")},
        {"ytd_actual": ("proven", "6")},
    ]
    assert column_and_told(decided.decisions) == {
        "ytd_actual": ("proven", "6"),
        "ytd_variance": ("agreed", "4"),
    }


@pytest.mark.parametrize(
    ("votes", "expected"),
    [("4:9", ("agreed", "proven")), ("9:9", ("uncertain", "uncertain"))],
)
def test_a_cell_that_lacks_only_the_consent_keeps_its_value_and_proves_no_other(
    votes: str, expected: tuple[str, str]
) -> None:
    own = edition({"police": {"ytd_target": "10", "ytd_actual": "t", "ytd_variance": "t"}})
    cells = {
        batch_cell("police", "ytd_variance", seen="4"): reads("4", votes=votes),
        batch_cell("police", "ytd_actual"): split("6", "8"),
    }
    variance, actual = expected
    assert column_and_told(decide_batch(own, cells, THRESHOLDS).decisions) == {
        "ytd_variance": (variance, "4"),
        "ytd_actual": (actual, "6"),
    }


def test_the_cells_left_are_decided_one_at_a_time_in_order() -> None:
    own = edition({"police": {"ytd_target": "10", "ytd_actual": "t", "ytd_variance": "t"}})
    cells = {
        batch_cell("police", "ytd_actual"): split("6", "8"),
        batch_cell("police", "ytd_variance"): split("2", "4"),
    }
    first, second = sorted(cells, key=lambda each: each.cell.name.order)
    for order in (cells, dict(reversed(cells.items()))):
        decided = decide_batch(own, order, READS_ALONE)
        assert [[each.cell for each in step] for step in decided.steps] == [
            [first.cell],
            [second.cell],
        ]
        assert [each.cell for each in decided.decisions] == [each.cell for each in order]
        outcomes = [
            [tried.result.outcome for tried in decision.ranked[0].tried]
            for (decision,) in decided.steps
            if isinstance(decision, Decided)
        ]
        assert outcomes == [[Outcome.MISSING_OPERAND], [Outcome.PASS]]
        assert {told(each)[0] for each in decided.decisions} == {"uncertain"}


BOTH_WAYS = [("ytd_actual", "ytd_variance"), ("ytd_variance", "ytd_actual")]


@pytest.mark.parametrize(("apart", "alike"), BOTH_WAYS)
def test_a_cell_left_by_the_rounds_starts_from_the_value_of_all_six_reads_before_any_guess(
    apart: str, alike: str
) -> None:
    own = edition({"police": {"ytd_target": "10", "ytd_actual": "t", "ytd_variance": "t"}})
    cells = {
        batch_cell("police", apart): split("6", "8"),
        batch_cell("police", alike, seen="4"): reads("2", votes="4:9"),
    }
    decided = decide_batch(own, cells, THRESHOLDS)
    assert steps_of(decided) == [{alike: ("uncertain", "2")}, {apart: ("uncertain", "8")}]
    (start, _) = decided.steps
    assert [str(value) for each in start if isinstance(each, Decided) for value in each.others] == [
        "4"
    ]


@pytest.mark.parametrize("sixth", ["4", "?", "blank"])
def test_a_cell_whose_six_reads_do_not_all_give_one_value_starts_from_none(sixth: str) -> None:
    own = edition({"police": {"adopted": "t"}, "zoo": {"adopted": "t"}})
    police, zoo = batch_cell("police", "adopted"), batch_cell("zoo", "adopted")
    cells = {zoo: reads(*"22222", sixth), police: reads("3")}
    decided = decide_batch(own, cells, THRESHOLDS)
    assert [[each.cell for each in step] for step in decided.steps] == [[police.cell], [zoo.cell]]


def test_the_cells_that_start_do_so_at_once_and_a_sum_may_give_one_another_value() -> None:
    own = edition(
        {
            TOTAL: {"adopted": "10"},
            "fire": {"adopted": "t"},
            "police": {"adopted": "t"},
            "zoo": {"adopted": "t"},
        }
    )
    cells = {
        batch_cell("fire", "adopted"): most("2", "1"),
        batch_cell("police", "adopted", seen="7"): reads("6", votes="7:9"),
        batch_cell("zoo", "adopted"): reads("1"),
    }
    decided = decide_batch(own, cells, THRESHOLDS)
    assert by_row(replace(decided, decisions=decided.steps[0])) == {
        "police": ("uncertain", "6"),
        "zoo": ("uncertain", "1"),
    }
    assert by_row(decided) == {
        "fire": ("uncertain", "2"),
        "police": ("uncertain", "7"),
        "zoo": ("uncertain", "1"),
    }


@pytest.mark.parametrize(("misread", "sure"), BOTH_WAYS)
def test_the_rounds_settle_the_cells_that_started_from_their_reads(misread: str, sure: str) -> None:
    own = edition({"police": {"ytd_target": "10", misread: "6?", sure: "t"}})
    cells = {
        batch_cell("police", misread, seen="6"): reads("8", votes="6:9"),
        batch_cell("police", sure, seen="2"): reads("2", votes="2:9"),
    }
    decided = decide_batch(own, cells, THRESHOLDS)
    assert column_and_told(decided.decisions) == {
        misread: ("proven", "8"),
        sure: ("agreed", "2"),
    }


@pytest.mark.parametrize(
    ("beside", "how", "expected"),
    [
        ("20", "sure", "proven"),
        ("t", "proven", "uncertain"),
        ("t", "agreed", "proven"),
        ("t", "uncertain", "uncertain"),
    ],
)
def test_a_sum_that_reads_a_proven_or_an_uncertain_cell_proves_none(
    beside: str, how: str, expected: str
) -> None:
    printed = {"ytd_target": beside}
    if how == "proven":
        printed |= {"ytd_actual": "15", "ytd_variance": "5"}
    own = edition({TOTAL: {"ytd_target": "26"}, "fire": printed, "police": {"ytd_target": "t"}})
    fire, police = batch_cell("fire", "ytd_target"), batch_cell("police", "ytd_target")
    read = {"proven": split("20", "50"), "agreed": reads("20"), "uncertain": split("20", "?0")}
    cells = {police: split("6", "8")} | ({} if how == "sure" else {fire: read[how]})
    found = by_row(decide_batch(own, cells, READS_ALONE))
    assert found["police"] == (expected, "6")
    if how != "sure":
        assert found["fire"] == (how, "20")


def test_three_cells_that_agree_in_one_round_lose_the_grade_when_their_sum_fails() -> None:
    own = edition(
        {TOTAL: {"adopted": "9"}} | {name: {"adopted": "t"} for name in ("fire", "police", "zoo")}
    )
    cells = {
        batch_cell(name, "adopted"): reads(text)
        for name, text in (("fire", "1"), ("police", "2"), ("zoo", "3"))
    }
    decided = decide_batch(own, cells, READS_ALONE)
    assert {told(each)[0] for each in decided.steps[0]} == {"agreed"}
    assert len(decided.steps[0]) == 3
    assert by_row(decided) == {
        "fire": ("uncertain", "1"),
        "police": ("uncertain", "2"),
        "zoo": ("uncertain", "3"),
    }


def test_a_failing_warning_takes_the_grade_too() -> None:
    parents = {"courts/clerk": "courts", "courts/judges": "courts"}
    own = edition(
        {
            "courts": {"adopted": "9"},
            "courts/clerk": {"adopted": "t"},
            "courts/judges": {"adopted": "t"},
        },
        parents,
        O3,
    )
    cells = {
        batch_cell("courts/clerk", "adopted", table=O3): reads("1"),
        batch_cell("courts/judges", "adopted", table=O3): reads("2"),
    }
    decided = decide_batch(own, cells, READS_ALONE)
    assert {told(each) for each in decided.steps[0]} == {("agreed", "1"), ("agreed", "2")}
    failing = [
        tried
        for each in decided.decisions
        if isinstance(each, Decided)
        for tried in each.ranked[0].tried
        if tried.fails
    ]
    assert {each.result.severity for each in failing} == {Severity.WARN}
    assert {told(each)[0] for each in decided.decisions} == {"uncertain"}


def test_a_decision_changes_when_one_of_its_reports_is_removed() -> None:
    own = edition({"police": {"adopted": "t"}})
    both = (("qcmr:2008-03-31:none", 524), ("qcmr:2008-06-30:none", 524))
    for reports, expected in ((both, ("agreed", "524")), (both[:1], ("uncertain", "524"))):
        cells = {batch_cell("police", "adopted", reports=reports): split("520", "524")}
        (decision,) = decide_batch(own, cells, READS_ALONE).decisions
        assert told(decision) == expected


def test_a_proven_cell_whose_proof_falls_is_decided_again() -> None:
    own = edition(
        {
            TOTAL: {"ytd_variance": "9"},
            "fire": {"ytd_variance": "t"},
            "police": {"ytd_target": "10", "ytd_actual": "t", "ytd_variance": "t"},
        }
    )
    actual = batch_cell("police", "ytd_actual")
    cells = {
        batch_cell("fire", "ytd_variance"): reads("3"),
        actual: split("6", "8"),
        batch_cell("police", "ytd_variance"): reads("4"),
    }
    decided = decide_batch(own, cells, READS_ALONE)
    taken = [told(each) for step in decided.steps for each in step if each.cell == actual.cell]
    assert taken == [("proven", "6"), ("uncertain", "6")]
    assert not any(
        tried.fails
        for each in decided.decisions
        if each.cell == actual.cell and isinstance(each, Decided)
        for tried in each.ranked[0].tried
    )


def test_a_pass_that_returns_to_an_earlier_state_stops_with_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    own = edition({TOTAL: {"adopted": "9"}, "police": {"adopted": "t"}})
    real, turn = batch.decide, iter(range(100))

    def flips(*given: object) -> Decision:
        decision = real(*given)  # ty: ignore[invalid-argument-type]
        assert isinstance(decision, Decided)
        ranked = decision.ranked if next(turn) % 2 else decision.ranked[::-1]
        return replace(decision, grade=Grade.UNCERTAIN, ranked=ranked)

    monkeypatch.setattr(batch, "decide", flips)
    with pytest.raises(ValueError, match="an earlier one"):
        decide_batch(own, {batch_cell("police", "adopted"): split("6", "8")}, READS_ALONE)


DOUBTED = {"police": {"ytd_target": "10", "ytd_actual": "7", "ytd_variance": "4"}}


def doubted(actual: CellReads, **others: str) -> dict[BatchCell, CellReads]:
    printed = DOUBTED["police"]
    read = {name: reads(others.get(name, text)) for name, text in printed.items()}
    return {
        batch_cell("police", name, printed[name], BatchKind.DOUBTED): texts
        for name, texts in (read | {"ytd_actual": actual}).items()
    }


def test_a_sure_number_that_no_other_read_mends_keeps_the_scan_s_reading() -> None:
    for read in (reads("7"), split("7", "9"), split("7", "blank")):
        assert decide_batch(edition(DOUBTED), doubted(read), READS_ALONE) == DecidedBatch(
            {}, (), ()
        )


def test_a_sure_number_takes_a_null_reading_when_another_read_mends_the_sum() -> None:
    decided = decide_batch(edition(DOUBTED), doubted(reads(*"777776")), READS_ALONE)
    assert column_and_told(decided.decisions) == {"ytd_actual": ("proven", "6")}
    row_key = str(key("police"))
    assert decided.doubts == {
        CellName(SHA, O2, row_key, "ytd_actual"): (
            f"The scan's 7 is in doubt: ytd_variance of {row_key} in ytd_variance passes with 6,"
            " which a read allows."
        )
    }


def test_a_sure_number_that_no_read_gives_takes_a_null_reading() -> None:
    for text in ("9", "[78]", "blank"):
        decided = decide_batch(edition(DOUBTED), doubted(reads(text)), READS_ALONE)
        (why,) = decided.doubts.values()
        assert why == "The scan's 7 is in doubt: no model reads it."
        assert "7" in {
            str(each.candidate.value)
            for decision in decided.decisions
            if isinstance(decision, Decided)
            for each in decision.ranked
        }


@pytest.mark.parametrize(
    ("read", "printed", "expected"),
    [
        ("520", (524, 524), None),
        ("52[04]", (524, 524), ("agreed", "524")),
        ("52[04]", (520, 524), None),
    ],
)
def test_a_sure_number_that_another_report_contradicts(
    read: str, printed: tuple[int, int], expected: tuple[str, str] | None
) -> None:
    own = edition({"police": {"adopted": "520"}})
    reports = tuple(zip(("qcmr:2008-03-31:none", "qcmr:2008-06-30:none"), printed, strict=True))
    each = batch_cell("police", "adopted", "520", BatchKind.DOUBTED, reports)
    decided = decide_batch(own, {each: reads("520", *[read] * 5)}, READS_ALONE)
    assert [told(each) for each in decided.decisions] == ([expected] if expected else [])


@pytest.mark.parametrize(
    ("adopted", "expected"),
    [("10", {}), ("12", {"adopted": ("proven", "12"), "projection": ("agreed", "8")})],
)
def test_a_freed_cell_is_the_rule_s_only_once_it_has_lost_its_proof(
    adopted: str, expected: dict[str, tuple[str, str]]
) -> None:
    printed = {"adopted": "10", "projection": "6?", "projection_vs_adopted": "4"}
    reports = (("qcmr:2008-03-31:none", 12),)
    cells = {
        batch_cell("police", "adopted", "10", BatchKind.DOUBTED, reports): reads(adopted),
        batch_cell("police", "projection", "6", BatchKind.FREED): reads("8"),
    }
    decided = decide_batch(edition({"police": printed}), cells, READS_ALONE)
    assert column_and_told(decided.decisions) == expected


def row_of(target: str, actual: str, variance: str) -> dict[str, str]:
    return dict(zip(IN_PRINT, (target, actual, variance), strict=True))


HELD_IN_PLACE = {
    batch_cell("police", "ytd_actual"): most("3", "6"),
    batch_cell("police", "ytd_variance"): most("5", "4"),
}


def test_two_cells_of_a_row_that_mend_a_sum_only_together_both_change() -> None:
    own = edition({"police": row_of("10", "t", "t")})
    cells = HELD_IN_PLACE
    for order in (cells, dict(reversed(cells.items()))):
        decided = decide_batch(own, order, READS_ALONE)
        assert column_and_told(decided.decisions) == {
            "ytd_actual": ("uncertain", "6"),
            "ytd_variance": ("uncertain", "4"),
        }
        assert column_and_told(decided.steps[-1]) == column_and_told(decided.decisions)
        sum_of_row = f"ytd_variance of {key('police')} in ytd_variance"
        choice = JointChoice(
            key("police"),
            (("ytd_actual", Decimal(6)), ("ytd_variance", Decimal(4))),
            (sum_of_row,),
            (),
        )
        assert {type(each) for each in decided.decisions} == {Chosen}
        for each in decided.decisions:
            assert isinstance(each, Chosen)
            assert each.choice == choice


@pytest.mark.parametrize(
    ("actual", "variance"),
    [
        pytest.param(reads(*"333367"), reads(*"555543"), id="two_combinations_mend_it"),
        pytest.param(most("3", "6"), most("5", "2"), id="no_combination_mends_it"),
        pytest.param(reads("3"), reads("5"), id="no_read_gives_a_value_that_mends_it"),
    ],
)
def test_a_row_keeps_its_values_when_no_combination_alone_has_the_fewest(
    actual: CellReads, variance: CellReads
) -> None:
    own = edition({"police": row_of("10", "t", "t")})
    cells = {
        batch_cell("police", "ytd_actual"): actual,
        batch_cell("police", "ytd_variance"): variance,
    }
    decided = decide_batch(own, cells, READS_ALONE)
    assert column_and_told(decided.decisions) == {
        "ytd_actual": ("uncertain", "3"),
        "ytd_variance": ("uncertain", "5"),
    }
    assert {type(each) for step in decided.steps for each in step} == {Decided}


def test_a_combination_is_taken_only_when_it_has_fewer_failing_than_the_values_that_stand() -> None:
    own = edition({TOTAL: row_of("10", "9", "5"), "police": row_of("10", "t", "t")})
    decided = decide_batch(own, HELD_IN_PLACE, READS_ALONE)
    assert column_and_told(decided.decisions)["ytd_variance"] == ("uncertain", "5")


def no_check(*_: object) -> None:
    raise AssertionError("a check ran")


def linked(*counts: int) -> list[OpenCell]:
    return [
        OpenCell((TableId(O2), key("police"), column), tuple(map(Decimal, range(count))))
        for column, count in zip(IN_PRINT, counts, strict=True)
    ]


def test_a_row_with_more_combinations_than_the_bound_stops_the_decision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fails = edition({"police": row_of("10", "3", "5")})
    adopted = {"adopted": "10", "projection": "6", "projection_vs_adopted": "5"}
    fails_apart = edition({"police": row_of("10", "3", "7") | adopted})
    alone = OpenCell((TableId(O2), key("police"), "adopted"), (Decimal(10), Decimal(11)))
    with monkeypatch.context() as patched:
        patched.setattr(joint, "run_checks", no_check)
        for own, row, combinations in (
            (fails, linked(101, 101, 101), 1_030_301),
            (fails, linked(101, 9_901, 1), 1_000_001),
            (fails_apart, [alone, *linked(101, 101, 101)], 1_030_301),
        ):
            stopped = choose_together(sums_of(own), own.report.results, row)
            assert stopped == TooMany(key("police"), combinations)
        with pytest.raises(AssertionError, match="a check ran"):
            choose_together(sums_of(fails), fails.report.results, linked(100, 100, 100))
    unread = edition({"police": row_of("t", "t", "t")})
    cells = {batch_cell("police", column): split("1??", "900") for column in IN_PRINT}
    assert batch.decide_batch(unread, cells, READS_ALONE) == TooMany(key("police"), 1_030_301)
    unread = edition({"police": row_of("10", "t", "t")})
    monkeypatch.setattr(joint, "MOST_TOGETHER", 3)
    stopped = batch.decide_batch(unread, HELD_IN_PLACE, READS_ALONE)
    assert stopped == TooMany(key("police"), 4)


@pytest.mark.parametrize("count", [100, 101])
def test_a_row_with_no_failing_result_keeps_its_values_whatever_its_combinations(
    count: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    own = edition({"police": row_of("10", "3", "7")})
    monkeypatch.setattr(joint, "run_checks", no_check)
    assert choose_together(sums_of(own), own.report.results, linked(count, count, count)) is None


def test_a_cell_elsewhere_that_the_mended_sum_reads_gets_its_grade_back() -> None:
    own = edition(
        {
            TOTAL: {"ytd_actual": "13"},
            "fire": {"ytd_actual": "t"},
            "law": {"ytd_actual": "2?"},
            "zoo": row_of("10", "t", "t"),
        }
    )
    fire = batch_cell("fire", "ytd_actual")
    cells = {
        fire: reads("5"),
        batch_cell("zoo", "ytd_actual"): most("3", "6"),
        batch_cell("zoo", "ytd_variance"): most("7", "4"),
    }
    decided = decide_batch(own, cells, READS_ALONE)
    assert [told(each) for step in decided.steps for each in step if each.cell == fire.cell] == [
        ("agreed", "5"),
        ("uncertain", "5"),
        ("agreed", "5"),
    ]
    assert [(each.cell.name.column, *told(each)) for each in decided.decisions[1:]] == [
        ("ytd_actual", "uncertain", "6"),
        ("ytd_variance", "uncertain", "4"),
    ]


def test_a_cell_that_changed_with_its_row_stays_uncertain_though_every_reader_reads_it_so() -> None:
    own = edition(
        {
            TOTAL: {"ytd_variance": "7"},
            "fire": row_of("7", "t", "4?"),
            "zoo": row_of("7?", "7?", "2?"),
        }
    )
    zoo = batch_cell("zoo", "ytd_variance", "2")
    cells = {
        batch_cell("fire", "ytd_actual"): most("2", "3"),
        batch_cell("fire", "ytd_variance", "4"): reads("3"),
        batch_cell("zoo", "ytd_target", "7"): reads("6"),
        batch_cell("zoo", "ytd_actual", "7"): reads("4"),
        zoo: reads("3"),
    }
    decided = decide_batch(own, cells, READS_ALONE)
    assert [told(each) for each in decided.decisions] == [
        ("uncertain", "3"),
        ("uncertain", "4"),
        ("uncertain", "7"),
        ("uncertain", "4"),
        ("uncertain", "3"),
    ]
    taken = [each for step in decided.steps for each in step if each.cell == zoo.cell]
    assert [told(each)[1] for each in (taken[0], *taken[-2:])] == ["3", "2", "3"]
    assert isinstance(taken[-1], Chosen)


def test_a_sure_number_changes_with_the_open_cells_of_its_row() -> None:
    own = edition(
        {
            TOTAL: {"ytd_actual": "11"},
            "fire": {"ytd_actual": "t"},
            "police": row_of("10?", "7", "t"),
        }
    )
    actual = batch_cell("police", "ytd_actual", "7", BatchKind.DOUBTED)
    cells = {
        batch_cell("fire", "ytd_actual"): reads("5"),
        actual: most("7", "6"),
        batch_cell("police", "ytd_variance"): most("3", "4"),
    }
    decided = decide_batch(own, cells, READS_ALONE)
    assert [told(each) for each in decided.decisions] == [
        ("agreed", "5"),
        ("uncertain", "6"),
        ("uncertain", "4"),
    ]
    assert decided.doubts == {
        actual.cell.name: "The scan's 7 is in doubt: the open cells of its row leave fewer results"
        " failing with another number."
    }


def test_a_joint_choice_that_leaves_no_fewer_results_failing_stops_with_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    worse = JointChoice(key("police"), (("ytd_actual", Decimal(6)),), ("one",), ())
    monkeypatch.setattr(batch, "choose_together", lambda *_: worse)
    own = edition({"police": row_of("10", "t", "7?")})
    with pytest.raises(ValueError, match="leaves no fewer results failing"):
        decide_batch(own, {batch_cell("police", "ytd_actual"): split("3", "6")}, READS_ALONE)


def test_a_joint_choice_that_returns_to_an_earlier_state_stops_with_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(batch, "_chosen_together", lambda state, _: replace(state))
    own = edition({"police": {"adopted": "t"}})
    with pytest.raises(ValueError, match="an earlier joint choice"):
        decide_batch(own, {batch_cell("police", "adopted"): split("6", "8")}, READS_ALONE)


HOW = {
    Grade.PROVEN: Reading.PANEL_PROVEN,
    Grade.AGREED: Reading.PANEL_AGREED,
    Grade.UNCERTAIN: Reading.PANEL_UNCERTAIN,
}


def with_record(own: CheckedEdition, decision: Decision) -> CheckedEdition:
    name = decision.cell.name
    parsed = []
    for document in own.parsed:
        assert isinstance(document.result, Parsed)
        tables = []
        for table in document.tables:
            place = [column.name for column in table.columns].index(name.column)
            rows = []
            for each in table.rows:
                if (str(table.id), str(each.key)) == (name.table, name.row_key):
                    cells = list(each.cells)
                    was = cells[place]
                    assert isinstance(was, Amount | Unreadable)
                    cells[place] = Unreadable(
                        was.text, was.words, UnreadableReason.REVIEWED_NULL, "read"
                    )
                    if not isinstance(decision, NoCandidate):
                        how, value = HOW[decision.grade], decision.value
                        cells[place] = Amount(
                            value, was.text, was.words, SourceKind.OCR, how, "read"
                        )
                    each = replace(each, cells=tuple(cells))
                rows.append(each)
            tables.append(replace(table, rows=tuple(rows)))
        parsed.append(replace(document, result=replace(document.result, tables=tuple(tables))))
    every = tuple(table for document in parsed for table in document.tables)
    report = run_checks(every, declared_checks(parsed, own.version.edition.period))
    return replace(own, parsed=tuple(parsed), report=report)


def decided_on(own: CheckedEdition, each: BatchCell, texts: CellReads, at: Thresholds) -> Decision:
    name, sums = each.cell.name, sums_of(own)
    (table,) = {table.id for table in sums.tables if str(table.id) == name.table}
    found = candidates(glyphs_of(each.cell, texts, at.ink), column_of(name))
    place = (table, RowKey.parse(name.row_key), name.column)
    results = try_candidates(sums, place, found)
    return decide(each.cell, texts, results, each.other_reports, at)


def read_alike(texts: CellReads) -> bool:
    return len(set(texts.models.values())) == 1


def start_of(own: CheckedEdition, each: BatchCell, texts: CellReads, at: Thresholds) -> Decided:
    decision = decided_on(own, each, texts, at)
    assert isinstance(decision, Decided)
    (value,) = map(Decimal, set(texts.models.values()))
    first_then_others = sorted(decision.ranked, key=lambda one: one.candidate.value != value)
    return replace(decision, grade=Grade.UNCERTAIN, ranked=tuple(first_then_others))


def failing_reads(own: CheckedEdition) -> set[tuple[str, str, str]]:
    return {
        (str(each.table), str(each.row), each.column)
        for result in own.report.results
        if result.outcome in {Outcome.FAIL, Outcome.MISSING_TOTAL}
        for each in (result.total, *result.parts)
    }


def joint_choice(
    own: CheckedEdition, row: Sequence[BatchCell], cells: Mapping[BatchCell, CellReads]
) -> dict[BatchCell, Decision]:
    names = [each.cell.name for each in row]
    places = {(name.table, name.row_key, name.column) for name in names}
    found = [
        candidates(glyphs_of(each.cell, cells[each], InkUse.RANK), column_of(each.cell.name))
        for each in row
    ]

    def left(state: CheckedEdition) -> list[str]:
        return sorted(
            named(result)
            for result in state.report.results
            if result.outcome in {Outcome.FAIL, Outcome.MISSING_TOTAL}
            and not places.isdisjoint(
                (str(each.table), str(each.row), each.column)
                for each in (result.total, *result.parts)
            )
        )

    def chosen(values: Sequence[Decimal], after: Sequence[str]) -> list[Chosen]:
        choice = JointChoice(
            RowKey.parse(names[0].row_key),
            tuple((name.column, value) for name, value in zip(names, values, strict=True)),
            tuple(left(own)),
            tuple(after),
        )
        return [
            Chosen(
                each.cell,
                cells[each],
                value,
                tuple(one.value for one in allowed if one.value != value),
                choice,
            )
            for each, allowed, value in zip(row, found, values, strict=True)
        ]

    tried = []
    for values in product(*([one.value for one in allowed] for allowed in found)):
        state = own
        for decision in chosen(values, ()):
            state = with_record(state, decision)
        tried.append((left(state), values))
    after, values = min(tried, key=lambda each: len(each[0]))
    if sum(len(other) == len(after) for other, _ in tried) > 1 or len(after) >= len(left(own)):
        return {}
    held = {
        (str(table.id), str(line.key), column.name): cell.printed
        for document in own.parsed
        for table in document.tables
        for line in table.rows
        for column, cell in zip(table.columns, line.cells, strict=True)
        if isinstance(cell, Amount)
    }
    return {
        each: decision
        for each, decision in zip(row, chosen(values, after), strict=True)
        if held[each.cell.name.table, each.cell.name.row_key, each.cell.name.column]
        != decision.value
    }


def replayed(
    own: CheckedEdition, cells: Mapping[BatchCell, CellReads], at: Thresholds
) -> tuple[list[tuple[Decision, ...]], CheckedEdition]:
    ordered = sorted(cells, key=lambda each: each.cell.name.order)
    held: dict[BatchCell, Decision] = {}
    steps: list[tuple[Decision, ...]] = []
    (table,) = (table for document in own.parsed for table in document.tables)
    in_print = [column.name for column in table.columns]

    def take(state: CheckedEdition, taken: Mapping[BatchCell, Decision]) -> CheckedEdition:
        held.update(taken)
        steps.append(tuple(taken.values()))
        for decision in taken.values():
            state = with_record(state, decision)
        return state

    def shape_4(own: CheckedEdition) -> CheckedEdition:
        free = [each for each in ordered if not isinstance(held.get(each), Chosen)]
        for starts in (True, False):
            while settled := {
                each: decision
                for each in free
                if each not in held or told(held[each])[0] == "uncertain"
                if told(decision := decided_on(own, each, cells[each], at))[0]
                in {"proven", "agreed"}
            }:
                own = take(own, settled)
            left = [each for each in free if each not in held and read_alike(cells[each])]
            if starts and left:
                own = take(own, {each: start_of(own, each, cells[each], at) for each in left})
        for each in free:
            if each not in held:
                own = take(own, {each: decided_on(own, each, cells[each], at)})
        before: dict[BatchCell, Decision] = {}
        while before != held:
            before = dict(held)
            for each in free:
                name = each.cell.name
                again = decided_on(own, each, cells[each], at)
                fails = (name.table, name.row_key, name.column) in failing_reads(own)
                fallen = told(held[each])[0] == "proven" and told(again) != told(held[each])
                if (fails and again != held[each]) or fallen:
                    own = take(own, {each: again})
        return own

    def shape_9(own: CheckedEdition) -> CheckedEdition:
        opened = [each for each in ordered if told(held[each])[0] == "uncertain"]
        for row_key in dict.fromkeys(each.cell.name.row_key for each in opened):
            row = [each for each in opened if each.cell.name.row_key == row_key]
            row.sort(key=lambda each: in_print.index(each.cell.name.column))
            if changed := joint_choice(own, row, cells):
                own = take(own, changed)
        return own

    count = -1
    while count != len(steps):
        own = shape_4(own)
        count = len(steps)
        passed = -1
        while passed != len(steps):
            passed = len(steps)
            own = shape_9(own)
    return steps, own


SMALL = st.sampled_from(("1", "2", "3"))
READ = st.one_of(SMALL.map(reads), st.tuples(SMALL, SMALL).map(lambda two: split(*two)))
GRID = tuple((name, column) for name in (TOTAL, "fire", "police") for column in IN_PRINT)


@settings(max_examples=60, deadline=None)
@given(
    st.fixed_dictionaries({at: st.one_of(SMALL, st.just("t"), st.just("2?")) for at in GRID}),
    st.fixed_dictionaries(dict.fromkeys(GRID, READ)),
    st.sampled_from((READS_ALONE, THRESHOLDS)),
)
def test_every_step_is_decide_s_on_the_records_before_it(
    printed: dict[tuple[str, str], str],
    texts: dict[tuple[str, str], CellReads],
    thresholds: Thresholds,
) -> None:
    rows: dict[str, dict[str, str]] = {}
    for (name, column), text in printed.items():
        rows.setdefault(name, {})[column] = text
    own = edition(rows)
    cells = {
        batch_cell(*at, seen=text.removesuffix("?")): texts[at]
        for at, text in printed.items()
        if text in {"t", "2?"}
    }
    decided = decide_batch(own, cells, thresholds)
    steps, last = replayed(own, cells, thresholds)
    assert list(decided.steps) == steps
    assert {
        (name.table, name.row_key, name.column)
        for each in decided.decisions
        if told(each)[0] in {"proven", "agreed"}
        for name in (each.cell.name,)
    }.isdisjoint(failing_reads(last))
