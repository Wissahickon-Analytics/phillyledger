from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from packages.checkedtables.tests.built import row
from packages.datadesk.tests.core.test_panel_rule import reads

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
from datadesk.core.panel import batch
from datadesk.core.panel.batch import DecidedBatch, decide_batch
from datadesk.core.panel.cells import BatchCell, BatchKind, column_of
from datadesk.core.panel.reads import CellName, PanelCell
from datadesk.core.panel.rule import (
    AgreedReads,
    CellReads,
    Decided,
    Decision,
    InkUse,
    NoCandidate,
    Thresholds,
    candidates,
    decide,
    glyphs_of,
    sums_of,
    try_candidates,
)
from datadesk.core.tables.catalog import entry

READS_ALONE = Thresholds(AgreedReads.MODELS, 2, InkUse.RANK)
SHA = Sha256("d" * 64)
Q2 = Period(date(2007, 10, 1), date(2007, 12, 31))
O2, O3 = "qcmr_obligations", "qcmr_personal_services"
TOTAL = "total_general_fund"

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


def told(decision: Decision) -> tuple[str, str]:
    match decision:
        case Decided():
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
                    if isinstance(decision, Decided):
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


def failing_reads(own: CheckedEdition) -> set[tuple[str, str, str]]:
    return {
        (str(each.table), str(each.row), each.column)
        for result in own.report.results
        if result.outcome in {Outcome.FAIL, Outcome.MISSING_TOTAL}
        for each in (result.total, *result.parts)
    }


def replayed(
    own: CheckedEdition, cells: Mapping[BatchCell, CellReads], at: Thresholds
) -> tuple[list[tuple[Decision, ...]], CheckedEdition]:
    left = sorted(cells, key=lambda each: each.cell.name.order)
    held: dict[BatchCell, Decision] = {}
    steps: list[tuple[Decision, ...]] = []

    def take(state: CheckedEdition, taken: Mapping[BatchCell, Decision]) -> CheckedEdition:
        held.update(taken)
        steps.append(tuple(taken.values()))
        for decision in taken.values():
            state = with_record(state, decision)
        return state

    while settled := {
        each: decision
        for each in left
        if told(decision := decided_on(own, each, cells[each], at))[0] in {"proven", "agreed"}
    }:
        own = take(own, settled)
        left = [each for each in left if each not in settled]
    for each in left:
        own = take(own, {each: decided_on(own, each, cells[each], at)})
    before: dict[BatchCell, Decision] = {}
    while before != held:
        before = dict(held)
        for each in sorted(cells, key=lambda each: each.cell.name.order):
            name = each.cell.name
            again = decided_on(own, each, cells[each], at)
            fails = (name.table, name.row_key, name.column) in failing_reads(own)
            fallen = told(held[each])[0] == "proven" and told(again) != told(held[each])
            if (fails and again != held[each]) or fallen:
                own = take(own, {each: again})
    return steps, own


SMALL = st.sampled_from(("1", "2", "3"))
READ = st.one_of(SMALL.map(reads), st.tuples(SMALL, SMALL).map(lambda two: split(*two)))
GRID = tuple(
    (name, column)
    for name in (TOTAL, "fire", "police")
    for column in ("ytd_target", "ytd_actual", "ytd_variance")
)


@settings(max_examples=60, deadline=None)
@given(
    st.fixed_dictionaries({at: st.one_of(SMALL, st.just("t"), st.just("2?")) for at in GRID}),
    st.fixed_dictionaries(dict.fromkeys(GRID, READ)),
)
def test_every_step_is_decide_s_on_the_records_before_it(
    printed: dict[tuple[str, str], str], texts: dict[tuple[str, str], CellReads]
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
    decided = decide_batch(own, cells, READS_ALONE)
    steps, last = replayed(own, cells, READS_ALONE)
    assert list(decided.steps) == steps
    assert {
        (name.table, name.row_key, name.column)
        for each in decided.decisions
        if told(each)[0] in {"proven", "agreed"}
        for name in (each.cell.name,)
    }.isdisjoint(failing_reads(last))
