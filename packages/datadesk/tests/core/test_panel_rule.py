from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from re import compile
from tomllib import loads

import pytest
from hypothesis import example, given
from hypothesis import strategies as st
from packages.checkedtables.tests.built import BLANK, T, key, n, root, row, table

from checkedtables.cells import Amount, Cell, Reading, Unreadable
from checkedtables.checks.acks import Gate
from checkedtables.checks.dsl import EXACT, ChildrenSum, Kinds, PerOperand, RowSum, declare
from checkedtables.checks.engine import (
    CellKind,
    CheckReport,
    FailureKey,
    Operand,
    Outcome,
    Result,
)
from checkedtables.columns import Binding
from checkedtables.kinds import SourceKind, UnreadableReason, ValueKind
from checkedtables.pipeline import CutPage, CutPages
from checkedtables.records import ReviewedReading
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.table import Column, Finding, RowKey, RowKind, Severity, Table, TableId
from checkedtables.words import Document, Page, Word, WordSource
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import Parsed, ParsedDocument
from datadesk.core.domain import DocumentVersion, EditionKey, Period
from datadesk.core.panel import batch
from datadesk.core.panel.batch import DecidedBatch
from datadesk.core.panel.cells import BatchCell, BatchKind, column_of
from datadesk.core.panel.ink import parse_votes
from datadesk.core.panel.reads import RUNS, CellName, PanelCell, Reader, parse_read
from datadesk.core.panel.rule import (
    DRAWN_BY,
    AgreedReads,
    Candidate,
    CellReads,
    Chosen,
    Decided,
    Decision,
    Grade,
    InkUse,
    JointChoice,
    Machine,
    ModelRun,
    NoCandidate,
    Read,
    Source,
    Sums,
    Thresholds,
    Tried,
    candidates,
    decide,
    glyphs_of,
    other_reports,
    render_panel,
    try_candidates,
    write_reason,
)
from datadesk.core.panel.score import SETTINGS
from datadesk.core.tables.catalog import TABLES, entry

SHA = Sha256("a" * 64)
NAME = CellName(SHA, "qcmr_cash_revenue", "grid=revenue|line=sales_tax", "m09")
MONTH = column_of(NAME)
WHOLE = column_of(CellName(SHA, "qcmr_obligations", "dept=d", "ytd_actual"))
RUNS_OF_ALL = tuple(ModelRun(reader, run) for reader in Reader for run in RUNS)
SIX = frozenset(RUNS_OF_ALL)
READS_ALONE = Thresholds(AgreedReads.MODELS, 2, InkUse.RANK)
NEVER_BY_READS = Thresholds(AgreedReads.ALL, 2, InkUse.RANK)
ROUNDED = PerOperand(Decimal("0.5"))
D = Decimal


def cell(seen: str = "6") -> PanelCell:
    return PanelCell(NAME, 71, Box(0, 0, 1, 1), seen)


def decide_batch(
    own: CheckedEdition, cells: Mapping[BatchCell, CellReads], thresholds: Thresholds
) -> DecidedBatch:
    decided = batch.decide_batch(own, cells, thresholds)
    assert isinstance(decided, DecidedBatch), decided
    return decided


def reads(*texts: str, votes: str = "none") -> CellReads:
    every = texts * len(RUNS_OF_ALL) if len(texts) == 1 else texts
    return CellReads(dict(zip(RUNS_OF_ALL, every, strict=True)), parse_votes(votes))


def found_in(seen: str, given: CellReads, ink: InkUse = InkUse.RANK) -> tuple[Candidate, ...]:
    return candidates(glyphs_of(cell(seen), given, ink), MONTH)


def decided(
    seen: str,
    given: CellReads,
    thresholds: Thresholds = READS_ALONE,
    results: Mapping[str, Sequence[Tried]] | None = None,
    reports: Sequence[tuple[str, Decimal]] = (),
) -> Decided:
    found = found_in(seen, given, thresholds.ink)
    tried = {each: (results or {}).get(str(each.value), ()) for each in found}
    decision = decide(cell(seen), given, tried, reports, thresholds)
    assert isinstance(decision, Decided)
    return decision


def graded(decision: Decision) -> tuple[Grade, str]:
    assert isinstance(decision, Decided)
    return decision.grade, str(decision.value)


def tried(
    outcome: Outcome,
    bound: str = "0",
    check: str = "adds",
    severity: Severity = Severity.BLOCK,
    beside: bool = False,
) -> Tried:
    total = Operand(T, key("root"), "total", 1, None, CellKind.AMOUNT, None)
    result = Result(
        FailureKey(SHA, check, T, key("root"), "total"),
        outcome,
        None,
        D(bound),
        total,
        (),
        severity,
    )
    return Tried(result, frozenset({(T, key("b"), "total")}) if beside else frozenset())


def test_the_scan_s_text_is_a_read() -> None:
    found = {each.value: each.given for each in found_in("23.8", reads("23.6"))}
    assert found == {D("23.6"): SIX, D("23.8"): {Machine.SCAN}}
    assert [each.value for each in found_in("t", reads("23.6"))] == [D("23.6")]
    asks = Thresholds(AgreedReads.MODELS_OCR, 2, InkUse.RANK)
    given = reads("23.6", votes="2:9|3:9|6:9")
    assert graded(decided("23.6", given, asks)) == (Grade.AGREED, "23.6")
    assert graded(decided("23.8", given, asks)) == (Grade.UNCERTAIN, "23.6")


def test_the_classifier_s_best_digits_are_a_read_only_where_the_setting_says_so() -> None:
    given = reads("23.6", votes="2:9|3:9|8:5,6:2,0:2")
    values = {use: [str(each.value) for each in found_in("23.6", given, use)] for use in InkUse}
    assert values == {
        InkUse.RANK: ["23.6"],
        InkUse.BEST: ["23.6", "23.8"],
        InkUse.OPEN_3: ["23.6", "23.8"],
        InkUse.OPEN_2: ["23.0", "23.6", "23.8"],
    }
    closed, opened = (found_in("23.6", given, use) for use in (InkUse.BEST, InkUse.OPEN_2))
    assert {str(each.value) for each in closed if Machine.INK in each.given} == {"23.8"}
    assert {str(each.value) for each in opened if Machine.INK in each.given} == set()
    four = reads("1111", votes="|".join(["1:5,7:4"] * 4))
    assert [str(each.value) for each in found_in("1111", four, InkUse.OPEN_3)] == ["111.1"]


PRINTED = compile(r"(0|[1-9]\d{0,2}(,\d{3})+|[1-9]\d*)(\.\d+)?")
GLYPHS = st.one_of(
    st.sampled_from("0123456789"),
    st.sampled_from(",.()-"),
    st.lists(st.sampled_from("035689,."), min_size=2, max_size=3, unique=True).map("".join),
    st.just("0123456789"),
)
WRITTEN = st.lists(GLYPHS, min_size=1, max_size=6).filter(
    lambda glyphs: sum(len(each) > 1 for each in glyphs) <= 3
)


def spelled(glyphs: Sequence[str]) -> set[Decimal]:
    texts = [""]
    for options in glyphs:
        texts = [text + glyph for text in texts for glyph in options]
    numbers = set()
    for text in texts:
        inside = text[1:-1] if text[0] == "(" and text[-1] == ")" else text.removeprefix("-")
        pointed = f"{inside[:-1]}.{inside[-1:]}"
        for printed in (pointed, inside):
            if PRINTED.fullmatch(printed):
                numbers.add(D(("" if inside == text else "-") + printed.replace(",", "")))
                break
    return numbers


@given(st.lists(WRITTEN, min_size=1, max_size=4))
@example([["1", ",", "1", "6", "5", "89"], ["1", ",", "2", "3", "4"], ["(", "1", "35", ")"]])
@example([["1", "1", ".", "68"]])
@example([["1", "1", ".", "68"], ["1", "1", ".", "8"], ["0123456789", "1"]])
def test_the_candidates_are_every_value_that_fits_a_read_and_no_other(
    written: list[list[str]],
) -> None:
    texts = ["".join(each if len(each) == 1 else f"[{each}]" for each in read) for read in written]
    given: dict[Source, Read] = {
        run: parse_read(text) for run, text in zip(RUNS_OF_ALL, texts, strict=False)
    }
    found = candidates(given, MONTH)
    fitting = [
        (run, all(len(each) == 1 for each in read), spelled(read))
        for run, read in zip(RUNS_OF_ALL, written, strict=False)
    ]
    assert {each.value for each in found} == {value for _, _, fits in fitting for value in fits}
    assert len(found) == len({each.value for each in found})
    for each in found:
        assert each.fits == {run for run, _, fits in fitting if each.value in fits}
        assert each.given == {run for run, closed, fits in fitting if closed and each.value in fits}


def test_a_blank_read_and_a_text_that_is_no_number_of_the_column_give_no_candidate() -> None:
    given: dict[Source, Read] = {
        run: parse_read(text)
        for run, text in zip(
            RUNS_OF_ALL, ("blank", "12.5", "1,23", "it says 4", "1,250"), strict=False
        )
    }
    assert [each.value for each in candidates(given, WHOLE)] == [1250]


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("24.101", "24101"),
        ("(55.000)", "-55000"),
        ("2.853,000", "2853000"),
        ("6.525.771", "6525771"),
        ("2.853[.,]000", "2853000"),
        ("24.10", None),
        ("24.1011", None),
        ("1234.567", None),
        ("0.101", None),
        (".101", None),
        ("524,", None),
    ],
)
def test_a_point_before_three_digits_is_a_comma_in_a_column_of_whole_numbers(
    text: str, value: str | None
) -> None:
    found = {str(each.value) for each in candidates({RUNS_OF_ALL[0]: parse_read(text)}, WHOLE)}
    assert found == ({value} if value else set())


def test_a_point_stays_a_point_in_a_column_that_may_print_decimals() -> None:
    assert MONTH.fmt.decimals is None
    found = candidates({RUNS_OF_ALL[0]: parse_read("24.101")}, MONTH)
    assert [str(each.value) for each in found] == ["24.101"]
    three = replace(WHOLE, fmt=replace(WHOLE.fmt, decimals=3))
    found = candidates({RUNS_OF_ALL[0]: parse_read("24.101")}, three)
    assert [str(each.value) for each in found] == ["24.101"]


@pytest.mark.parametrize(
    ("text", "values"),
    [
        ("13", {"1.3"}),
        ("3667", {"366.7"}),
        ("(151)", {"-15.1"}),
        ("-13", {"-1.3"}),
        ("1,1659", {"1165.9"}),
        ("1[38]", {"1.3", "1.8"}),
        ("3[.6]7", {"3.7", "36.7"}),
        ("384,0", set()),
        ("1,165,9", set()),
        ("1,234", {"1234"}),
        ("0", {"0"}),
        ("(5)", {"-5"}),
        ("36.7", {"36.7"}),
        ("861.974", {"861.974"}),
    ],
)
def test_a_cash_read_with_no_mark_for_the_point_has_it_before_its_last_digit(
    text: str, values: set[str]
) -> None:
    found = candidates({RUNS_OF_ALL[0]: parse_read(text)}, MONTH)
    assert {str(each.value) for each in found} == values


@pytest.mark.parametrize(
    ("seen", "values"),
    [("13", ["1.3"]), ("168 `", ["16.8"]), ("(151)`", ["-15.1"]), ("366 7", []), ("69,2", [])],
)
def test_ocr_s_text_is_a_read_that_may_lack_the_point_too(seen: str, values: list[str]) -> None:
    assert [str(each.value) for each in found_in(seen, reads("blank"))] == values


def test_the_point_is_placed_in_each_column_of_the_cash_tables_and_in_no_other() -> None:
    given: dict[Source, Read] = {RUNS_OF_ALL[0]: parse_read("13")}
    found: dict[str, set[str]] = {}
    for own in TABLES:
        for column in (column for era in own.eras for column in era.columns):
            values = {str(each.value) for each in candidates(given, column)} or {"no number"}
            found.setdefault(own.dataset, set()).update(values)
    assert found.pop("qcmr_cash") == {"1.3"}
    assert set.union(*found.values()) <= {"13", "no number"}
    as_printed = replace(WHOLE, fmt=replace(WHOLE.fmt, decimals=None))
    assert [str(each.value) for each in candidates(given, as_printed)] == ["13"]


def test_one_number_at_two_counts_of_decimals_is_one_candidate() -> None:
    for texts in (("23.60", "23.6"), ("23.6", "23.60")):
        given: dict[Source, Read] = dict(zip(RUNS_OF_ALL, map(parse_read, texts), strict=False))
        assert [str(each.value) for each in candidates(given, MONTH)] == ["23.6"]


@pytest.mark.parametrize(("other", "shown"), [("0.00", "-0.0"), ("0.0", "0.0"), ("0", "0")])
def test_a_zero_in_parentheses_and_one_without_are_one_candidate_in_either_order(
    other: str, shown: str
) -> None:
    for texts in (("(0.0)", other), (other, "(0.0)")):
        given: dict[Source, Read] = dict(zip(RUNS_OF_ALL, map(parse_read, texts), strict=False))
        assert [str(each.value) for each in candidates(given, MONTH)] == [shown]


ADDS = ChildrenSum("children", Kinds((RowKind.TOTAL,)), ("total", "general"))
AT = (T, key("own"), "general")


def unread(text: str) -> Unreadable:
    return Unreadable(text, (WordRef(SHA, 1, 0),), UnreadableReason.NOT_A_NUMBER, "null")


def summed(
    total: Cell,
    part: Cell,
    given: CellReads,
    check: ChildrenSum | None = None,
    unsure: frozenset[tuple[TableId, RowKey, str]] = frozenset(),
) -> Decided:
    rows = (root(BLANK, total), row("a", BLANK, part), row("own", BLANK, unread("t")))
    sums = Sums((table(*rows),), (declare(T.name, EXACT).add(check or ADDS),), unsure)
    found = found_in("t", given)
    decision = decide(cell("t"), given, try_candidates(sums, AT, found), (), READS_ALONE)
    assert isinstance(decision, Decided)
    return decision


@pytest.mark.parametrize("total", ["10", "12", "13", "99"])
def test_no_check_result_changes_the_candidates(total: str) -> None:
    given = reads("6", "6", "6", "6", "6", "8")
    asked = [each.value for each in found_in("t", given)]
    assert asked == [6, 8]
    decision = summed(n(total), n("4"), given)
    assert sorted(each.candidate.value for each in decision.ranked) == asked
    alone = summed(n(total), n("4"), reads("6"))
    assert [each.candidate.value for each in alone.ranked] == [6]


def test_each_result_that_reads_the_cell_runs_with_each_candidate() -> None:
    adds_up = RowSum("adds_up", "total", ("general", "other"), severity=Severity.WARN)
    rounds = ChildrenSum("rounds", Kinds((RowKind.TOTAL,)), ("general",), tolerance=ROUNDED)
    rows = (
        root(n("30"), n("10"), BLANK),
        row("a", n("5"), n("4"), n("1")),
        row("own", n("9"), unread("6"), n("1")),
    )
    unsure = frozenset({(T, key("a"), "general"), AT})
    checks = (declare(T.name, EXACT).add(ADDS).add(adds_up).add(rounds),)
    found = found_in("6", reads("[68]"))
    results = try_candidates(Sums((table(*rows),), checks, unsure), AT, found)
    assert list(results) == list(found)
    seen = {
        str(candidate.value): [
            (each.result.key.check_id, each.result.outcome, each.result.residual, each.beside)
            for each in outcomes
        ]
        for candidate, outcomes in results.items()
    }
    beside = {(T, key("a"), "general")}
    assert seen == {
        "6": [
            ("adds_up", Outcome.FAIL, 2, frozenset()),
            ("children", Outcome.PASS, 0, beside),
            ("rounds", Outcome.PASS, 0, beside),
        ],
        "8": [
            ("adds_up", Outcome.PASS, 0, frozenset()),
            ("children", Outcome.FAIL, -2, beside),
            ("rounds", Outcome.FAIL, -2, beside),
        ],
    }


PASSES, FAILS = tried(Outcome.PASS), tried(Outcome.FAIL)
NEAR, FAR = tried(Outcome.PASS, "0.65"), tried(Outcome.FAIL, "0.65")
SPLIT = reads("6", "6", "6", "8", "8", "8")


def test_the_first_grade_that_holds_is_the_cell_s() -> None:
    every_model = reads("8", votes="8:9")
    assert graded(decided("6", every_model)) == (Grade.AGREED, "8")
    proven = decided("6", every_model, results={"6": [PASSES], "8": [FAILS]})
    assert graded(proven) == (Grade.PROVEN, "6")
    both = decided("8", every_model, results={"8": [PASSES]})
    assert graded(both) == (Grade.PROVEN, "8")
    assert graded(decided("6", SPLIT)) == (Grade.UNCERTAIN, "6")
    assert [str(each.candidate.value) for each in proven.ranked] == ["6", "8"]


@pytest.mark.parametrize(
    ("six", "eight", "grade"),
    [
        pytest.param([PASSES], [FAILS], Grade.PROVEN, id="an_exact_pass"),
        pytest.param([NEAR], [FAR], Grade.PROVEN, id="a_rounded_pass_that_fails_with_the_other"),
        pytest.param([NEAR], [NEAR], Grade.UNCERTAIN, id="a_rounded_pass_with_both"),
        pytest.param(
            [NEAR],
            [tried(Outcome.MISSING_OPERAND, "0.65")],
            Grade.UNCERTAIN,
            id="a_rounded_pass_that_has_no_value_with_the_other",
        ),
        pytest.param(
            [tried(Outcome.MISSING_OPERAND)],
            [tried(Outcome.MISSING_OPERAND)],
            Grade.UNCERTAIN,
            id="a_result_that_misses_an_operand",
        ),
        pytest.param(
            [tried(Outcome.PASS, beside=True)],
            [FAILS],
            Grade.UNCERTAIN,
            id="an_exact_pass_beside_an_unsure_cell",
        ),
        pytest.param(
            [tried(Outcome.PASS, beside=True), tried(Outcome.PASS, "0.65", "rounds")],
            [FAILS, tried(Outcome.PASS, "0.65", "rounds")],
            Grade.UNCERTAIN,
            id="one_pass_refutes_and_another_stands_alone",
        ),
        pytest.param([PASSES], [PASSES], Grade.UNCERTAIN, id="an_exact_pass_with_both"),
        pytest.param(
            [PASSES, tried(Outcome.FAIL, "0", "warns", Severity.WARN)],
            [FAILS, tried(Outcome.FAIL, "0", "warns", Severity.WARN)],
            Grade.UNCERTAIN,
            id="a_warning_fails_with_the_value",
        ),
        pytest.param(
            [PASSES, tried(Outcome.MISSING_TOTAL, "0", "blank")],
            [FAILS, tried(Outcome.MISSING_TOTAL, "0", "blank")],
            Grade.UNCERTAIN,
            id="a_sum_has_no_printed_total",
        ),
    ],
)
def test_proven_asks_one_pass_that_stands_alone(
    six: list[Tried], eight: list[Tried], grade: Grade
) -> None:
    decision = decided("6", SPLIT, results={"6": six, "8": eight})
    assert graded(decision) == (grade, "6")


def test_a_rounded_pass_with_one_candidate_does_not_prove_it() -> None:
    given = reads("6", "blank", "blank", "blank", "blank", "blank")
    assert graded(decided("6", given, results={"6": [NEAR]})) == (Grade.UNCERTAIN, "6")
    assert graded(decided("6", given, results={"6": [PASSES]})) == (Grade.PROVEN, "6")


def test_a_rounded_pass_with_two_candidates_proves_neither() -> None:
    given = reads("6.0", "6.0", "6.0", "6.4", "6.4", "8.0")
    rounded = replace(ADDS, tolerance=ROUNDED)
    decision = summed(n("10.0"), n("4.0"), given, rounded)
    assert graded(decision) == (Grade.UNCERTAIN, "6.0")
    outcomes = {
        str(each.candidate.value): [one.result.outcome for one in each.tried]
        for each in decision.ranked
    }
    assert outcomes == {"6.0": [Outcome.PASS], "6.4": [Outcome.PASS], "8.0": [Outcome.FAIL]}
    apart = summed(n("10.0"), n("4.0"), reads("6.0", "6.0", "6.0", "8.0", "8.0", "8.0"), rounded)
    assert graded(apart) == (Grade.PROVEN, "6.0")


def test_a_rounded_pass_proves_only_when_that_one_sum_fails_with_each_other_candidate() -> None:
    given = reads("6", "6", "8", "8", "5", "5")
    months = [tried(outcome, "0.65", "months") for outcome in (Outcome.PASS, Outcome.FAIL)]
    results = {"6": [NEAR, months[0]], "8": [FAR, months[0]], "5": [NEAR, months[1]]}
    assert graded(decided("6", given, results=results)) == (Grade.UNCERTAIN, "6")
    results["5"] = [FAR, months[1]]
    assert graded(decided("6", given, results=results)) == (Grade.PROVEN, "6")


def test_a_sum_beside_a_cell_that_needs_one_proves_nothing() -> None:
    assert graded(summed(n("10"), n("4"), SPLIT)) == (Grade.PROVEN, "6")
    unsure = frozenset({(T, key("a"), "general")})
    assert graded(summed(n("10"), n("4"), SPLIT, unsure=unsure)) == (Grade.UNCERTAIN, "6")
    assert graded(summed(n("10"), unread("t"), SPLIT)) == (Grade.UNCERTAIN, "6")


@pytest.mark.parametrize(
    ("given", "results", "reports", "seen"),
    [
        pytest.param(
            reads("6", "6", "6", "6", "6", "8", votes="6:9"),
            {"8": [NEAR], "6": [tried(Outcome.MISSING_OPERAND, "0.65")]},
            [("e1", D(6))],
            "6",
            id="the_results_that_pass_come_first",
        ),
        pytest.param(
            reads("6", "6", "6", "6", "6", "8", votes="6:9"),
            {
                "8": [NEAR, tried(Outcome.PASS, "0.65", "months", beside=True)],
                "6": [NEAR, tried(Outcome.FAIL, "0.65", "months", beside=True)],
            },
            [("e1", D(6))],
            "6",
            id="and_two_that_pass_come_before_one",
        ),
        pytest.param(
            reads("6", "6", "6", "6", "6", "8", votes="6:9"),
            {"8": [NEAR], "6": [NEAR]},
            [("e1", D(8))],
            "6",
            id="then_the_other_reports",
        ),
        pytest.param(
            reads("6", "6", "6", "6", "6", "8", votes="8:5,6:4"),
            {"8": [NEAR], "6": [NEAR]},
            [("e1", D(8)), ("e2", D(6))],
            "6",
            id="then_the_classifier_s_votes",
        ),
        pytest.param(
            reads("6", "6", "8", "[38]", "8", "[89]", votes="0:9"),
            {},
            [],
            "6",
            id="then_the_model_reads_that_give_or_fit_it",
        ),
        pytest.param(
            reads("6", "6", "6", "8", "8", "8", votes="0:9"),
            {},
            [],
            "8",
            id="then_the_value_the_scan_read",
        ),
    ],
)
def test_each_tie_of_the_order_is_broken_by_the_next(
    given: CellReads,
    results: dict[str, list[Tried]],
    reports: list[tuple[str, Decimal]],
    seen: str,
) -> None:
    decision = decided(seen, given, NEVER_BY_READS, results, reports)
    assert graded(decision) == (Grade.UNCERTAIN, "8")


def test_the_last_tie_goes_to_the_lesser_number() -> None:
    decision = decided("t", SPLIT, NEVER_BY_READS)
    assert graded(decision) == (Grade.UNCERTAIN, "6")
    assert [str(each.candidate.value) for each in decision.ranked] == ["6", "8"]
    signed = decided("t", reads("(6)", "(6)", "(6)", "(8)", "(8)", "(8)"), NEVER_BY_READS)
    assert [str(each.candidate.value) for each in signed.ranked] == ["-8", "-6"]


def asks(agreed: AgreedReads, ink: InkUse = InkUse.BEST, reports: int = 2) -> Thresholds:
    return Thresholds(agreed, reports, ink)


EVERY_READ = reads("6", votes="6:9")
ONE_OPEN = reads("6", "6", "6", "6", "6", "[68]", votes="6:9")
ONE_BLANK = reads("6", "6", "6", "6", "6", "blank", votes="6:9")


@pytest.mark.parametrize(
    ("given", "thresholds", "reports", "expected"),
    [
        pytest.param(EVERY_READ, READS_ALONE, (), (Grade.AGREED, "6"), id="every_model_read"),
        pytest.param(ONE_OPEN, READS_ALONE, (), (Grade.UNCERTAIN, "6"), id="one_leaves_it_open"),
        pytest.param(ONE_BLANK, READS_ALONE, (), (Grade.UNCERTAIN, "6"), id="one_reads_none"),
        pytest.param(
            SPLIT,
            asks(AgreedReads.ALL, reports=1),
            (("e1", D(8)),),
            (Grade.AGREED, "8"),
            id="one_report_where_one_is_asked",
        ),
        pytest.param(
            SPLIT,
            asks(AgreedReads.ALL, reports=2),
            (("e1", D(8)),),
            (Grade.UNCERTAIN, "8"),
            id="one_report_where_two_are_asked",
        ),
        pytest.param(
            SPLIT,
            asks(AgreedReads.ALL, reports=2),
            (("e1", D(8)), ("e2", D(8))),
            (Grade.AGREED, "8"),
            id="two_reports_where_two_are_asked",
        ),
        pytest.param(
            EVERY_READ,
            asks(AgreedReads.MODELS, reports=1),
            (("e1", D(8)),),
            (Grade.UNCERTAIN, "8"),
            id="the_reads_give_one_and_a_report_prints_another",
        ),
        pytest.param(
            EVERY_READ,
            asks(AgreedReads.MODELS, reports=1),
            (("e1", D(9)),),
            (Grade.AGREED, "6"),
            id="a_report_prints_a_value_that_no_read_allows",
        ),
        pytest.param(
            EVERY_READ,
            asks(AgreedReads.MODELS_INK),
            (),
            (Grade.AGREED, "6"),
            id="the_classifier_agrees",
        ),
        pytest.param(
            reads("6", votes="8:9"),
            asks(AgreedReads.MODELS_INK),
            (),
            (Grade.UNCERTAIN, "8"),
            id="the_classifier_reads_another",
        ),
        pytest.param(
            reads("6"),
            asks(AgreedReads.MODELS_INK),
            (),
            (Grade.UNCERTAIN, "6"),
            id="the_classifier_has_no_read",
        ),
        pytest.param(
            reads("6", votes="6:6,8:3"),
            asks(AgreedReads.MODELS_INK, InkUse.OPEN_3),
            (),
            (Grade.UNCERTAIN, "6"),
            id="the_classifier_leaves_it_open",
        ),
        pytest.param(
            EVERY_READ,
            asks(AgreedReads.MODELS_INK, InkUse.RANK),
            (),
            (Grade.UNCERTAIN, "6"),
            id="the_classifier_only_ranks",
        ),
        pytest.param(
            EVERY_READ,
            asks(AgreedReads.ALL),
            (),
            (Grade.UNCERTAIN, "6"),
            id="the_scan_reads_another",
        ),
    ],
)
def test_agreed_asks_one_candidate_alone_with_support(
    given: CellReads,
    thresholds: Thresholds,
    reports: tuple[tuple[str, Decimal], ...],
    expected: tuple[Grade, str],
) -> None:
    assert graded(decided("8", given, thresholds, reports=reports)) == expected


@pytest.mark.parametrize("outcome", [Outcome.FAIL, Outcome.MISSING_TOTAL])
def test_no_value_that_a_result_fails_with_is_agreed(outcome: Outcome) -> None:
    fails = {"6": [tried(outcome, severity=Severity.WARN)]}
    assert graded(decided("6", EVERY_READ, results=fails)) == (Grade.UNCERTAIN, "6")
    waits = {"6": [tried(Outcome.MISSING_OPERAND)]}
    assert graded(decided("6", EVERY_READ, results=waits)) == (Grade.AGREED, "6")


TWO_PRINT_IT = (("e1", D(8)), ("e2", D(8)))


@pytest.mark.parametrize(
    ("seen", "given", "results", "reports", "expected"),
    [
        pytest.param("8", reads("6", votes="6:5,8:4"), {}, (), (Grade.AGREED, "6"), id="given"),
        pytest.param("8", reads("6", votes="8:9"), {}, (), (Grade.UNCERTAIN, "6"), id="refused"),
        pytest.param("8", reads("6"), {}, (), (Grade.UNCERTAIN, "6"), id="no_read"),
        pytest.param(
            "23.8",
            reads("23.60", votes="2:9|3:9|6:9"),
            {},
            (),
            (Grade.AGREED, "23.6"),
            id="the_same_value_in_other_digits",
        ),
        pytest.param(
            "8",
            reads("8", votes="6:9"),
            {},
            TWO_PRINT_IT[:1],
            (Grade.UNCERTAIN, "8"),
            id="too_few_reports_print_it",
        ),
        pytest.param(
            "8",
            reads("8", votes="6:9"),
            {},
            TWO_PRINT_IT,
            (Grade.AGREED, "8"),
            id="enough_reports_print_it",
        ),
        pytest.param(
            "8",
            reads("6", votes="8:9"),
            {},
            TWO_PRINT_IT,
            (Grade.UNCERTAIN, "8"),
            id="enough_reports_print_another",
        ),
        pytest.param(
            "8",
            reads("6", votes="8:9"),
            {"6": [PASSES], "8": [FAILS]},
            (),
            (Grade.PROVEN, "6"),
            id="a_sum_proves_it",
        ),
    ],
)
def test_reads_that_agree_need_the_consent_of_the_classifier(
    seen: str,
    given: CellReads,
    results: Mapping[str, Sequence[Tried]],
    reports: tuple[tuple[str, Decimal], ...],
    expected: tuple[Grade, str],
) -> None:
    for ink in InkUse:
        setting = asks(AgreedReads.MODELS, ink)
        decision = decided(seen, given, setting, results, reports)
        assert (decision.grade, decision.value) == (expected[0], D(expected[1]))


@pytest.mark.parametrize("thresholds", SETTINGS)
def test_no_setting_agrees_a_value_by_reads_without_the_consent(thresholds: Thresholds) -> None:
    for votes in ("none", "8:9"):
        decision = decided("6", reads("6", votes=votes), thresholds)
        assert decision.grade is Grade.UNCERTAIN


def test_the_rule_that_drew_the_lists_asks_for_no_consent() -> None:
    assert DRAWN_BY not in SETTINGS
    assert DRAWN_BY.ink is InkUse.OPEN_3
    for votes in ("none", "8:9"):
        assert graded(decided("8", reads("6", votes=votes), DRAWN_BY)) == (Grade.AGREED, "6")
    open_at_two = reads("blank", votes="8:7,6:2")
    assert [str(each.value) for each in found_in("8", open_at_two, DRAWN_BY.ink)] == ["8"]


def test_a_cell_with_no_candidate_has_no_grade() -> None:
    given = reads("blank")
    assert decide(cell("t"), given, {}, (("e1", D(6)),), READS_ALONE) == NoCandidate(
        cell("t"), given
    )


READ_TEXTS = st.sampled_from(
    ["6", "8", "6.0", "[68]", "?", "blank", "(6)", "3[56].8", "none", "0.00", "(0.0)"]
)


@given(
    st.lists(READ_TEXTS, min_size=6, max_size=6),
    st.permutations(range(6)),
    st.sampled_from(["none", "6:5,8:4", "8:9"]),
    st.lists(st.tuples(st.sampled_from(["e1", "e2", "e3"]), st.sampled_from([D(6), D(8)]))),
    st.sampled_from([READS_ALONE, NEVER_BY_READS, asks(AgreedReads.MODELS, InkUse.OPEN_2, 1)]),
)
@example(
    ["(0.0)", "0.00", "1.8", "1.8", "1.8", "1.8"],
    [5, 4, 3, 2, 1, 0],
    "1:7,0:2|0:9",
    [("e1", D(0)), ("e2", D("1.8"))],
    READS_ALONE,
)
def test_reads_in_any_order_give_the_same_decision(
    texts: list[str],
    order: list[int],
    votes: str,
    reports: list[tuple[str, Decimal]],
    thresholds: Thresholds,
) -> None:
    def decision(places: Sequence[int], printed: Sequence[tuple[str, Decimal]]) -> Decided:
        models = {RUNS_OF_ALL[place]: texts[place] for place in places}
        given = CellReads(models, parse_votes(votes))
        found = found_in("8", given, thresholds.ink)
        results = dict.fromkeys(found if places[0] else found[::-1], (NEAR,))
        made = decide(cell("8"), given, results, printed, thresholds)
        assert isinstance(made, Decided)
        return made

    first, second = decision(range(6), reports), decision(order, reports[::-1])
    assert second == first
    assert [str(each.candidate.value) for each in second.ranked] == [
        str(each.candidate.value) for each in first.ranked
    ]
    assert write_reason(second) == write_reason(first)


def test_a_cell_s_reads_name_each_of_the_three_models() -> None:
    with pytest.raises(ValueError, match="sol"):
        CellReads({ModelRun(Reader.ASTRA, 1): "6", ModelRun(Reader.OPUS, 1): "6"}, None)


def test_a_reason_names_its_reads_its_candidates_and_its_results() -> None:
    texts = ("23.6", "23.[68]", "23.8", "blank", "23.6", "2?.6")
    near = replace(
        NEAR, result=replace(NEAR.result, key=replace(NEAR.result.key, check_id="months_add"))
    )
    given = reads(*texts, votes="2:9|3:9|6:5,8:4")
    decision = decided(
        "23.8",
        given,
        results={"23.6": [near, tried(Outcome.FAIL, "0", "warns", Severity.WARN)], "23.8": [near]},
        reports=[("qcmr:2008-06-30:none", D("23.8"))],
    )
    reason = write_reason(decision)
    assert decision.grade in reason
    for reader, pair in zip(Reader, zip(texts[::2], texts[1::2], strict=True), strict=True):
        assert f"{reader} {pair[0]} and {pair[1]}" in reason
    assert "OCR 23.8" in reason
    assert "2:9|3:9|6:5,8:4" in reason
    values = [str(each.candidate.value) for each in decision.ranked]
    assert len(values) == 11
    at = [reason.index(f"With {value}, ") for value in values]
    assert at == sorted(at)
    parts = (reason[a:b] for a, b in zip(at, [*at[1:], None], strict=True))
    told = dict(zip(values, parts, strict=True))
    assert "months_add of line=root in total passes" in told["23.6"]
    assert "warns of line=root in total fails" in told["23.6"]
    assert "months_add of line=root in total passes" in told["23.8"]
    assert "warns" not in told["23.8"]
    assert "qcmr:2008-06-30:none" in told["23.8"]
    assert "qcmr:2008-06-30:none" not in told["23.6"]
    assert "no sum" in told["20.6"]


POINT_PLACED = "shows its point, so the rule puts it before the last digit (decision 61)."


@pytest.mark.parametrize(
    ("seen", "given", "value", "told"),
    [
        pytest.param("366 7", reads("3667"), "366.7", True, id="no_read_shows_it"),
        pytest.param("366.7", reads("3667"), "366.7", False, id="ocr_shows_it"),
        pytest.param("13", reads(*["13"] * 5, "1.3"), "1.3", False, id="one_model_shows_it"),
        pytest.param("13", reads(*["13"] * 5, "1.8"), "1.3", True, id="a_read_of_another_does"),
        pytest.param(
            "3.6",
            reads("38", votes="3:9|8:5,6:4"),
            "3.8",
            False,
            id="the_classifier_s_read_keeps_the_scan_s_point",
        ),
        pytest.param("t", reads("3[.6]7", *["367"] * 5), "36.7", True, id="an_open_glyph_may"),
        pytest.param("1,234", reads("1,234"), "1234", False, id="the_value_has_none"),
        pytest.param("5", reads("5"), "5", False, id="one_digit"),
    ],
)
def test_a_reason_says_when_no_read_of_the_value_shows_its_point(
    seen: str, given: CellReads, value: str, told: bool
) -> None:
    decision = decided(seen, given)
    assert str(decision.value) == value
    choice = JointChoice(RowKey.of(line="root"), (("m09", D(value)),), ("one",), ())
    together = Chosen(cell(seen), given, D(value), (), choice)
    for own in (decision, together):
        assert (f"No read of {value} {POINT_PLACED}" in write_reason(own)) is told
        assert ("decision 61" in write_reason(own)) is told


STEMS = {SHA: "qcmr_2007_12_31"}


def of_cell(name: CellName, decision: Decision) -> Decision:
    return replace(decision, cell=replace(decision.cell, name=name))


def null(record: str, reading: str | None = None) -> ReviewedReading:
    return ReviewedReading(
        record, SHA, NAME.table, 71, Box(0, 0, 1, 1), SourceKind.OCR, "6", reading, "no digit"
    )


@pytest.mark.parametrize(
    ("table", "row_key", "column", "record"),
    [
        (
            "qcmr_obligations",
            "dept=phl_finance_indemnities",
            "ytd_variance",
            "o2_phl_finance_indemnities_ytd_variance",
        ),
        (
            "qcmr_obligations",
            "dept=phl_dept_art_museum",
            "prior_actual",
            "o2_art_museum_prior_actual",
        ),
        (
            "qcmr_personal_services",
            "line=sanitation|metric=positions|section=phl_dept_streets",
            "actual_fy1",
            "o3_streets_sanitation_positions_actual_fy1",
        ),
        (
            "qcmr_cash_revenue",
            "grid=revenue|line=sales_tax",
            "m09",
            "cash_revenue_sales_tax_m09",
        ),
        (
            "qcmr_positions",
            "breakdown=uniform|dept=phl_dept_police",
            "actual_general",
            "p1_police_uniform_actual_general",
        ),
    ],
)
def test_a_cell_with_no_null_reading_takes_a_panel_record(
    table: str, row_key: str, column: str, record: str
) -> None:
    decision = of_cell(CellName(SHA, table, row_key, column), decided("6", EVERY_READ))
    (written,) = loads(render_panel([decision], [], STEMS, {}))["panel"]
    assert isinstance(decision, Decided)
    assert written == {
        "id": f"qcmr_2007_12_31_{record}",
        "doc_sha256": SHA,
        "table": table,
        "page": 71,
        "box": [0.0, 0.0, 1.0, 1.0],
        "seen": "6",
        "reading": "6",
        "grade": "agreed",
        "others": [],
        "reason": write_reason(decision),
    }


def test_a_cell_with_no_candidate_takes_a_null_reading() -> None:
    texts = ("blank", "don't know", "6 or 8", "????", "blank", "blank")
    given = reads(*texts, votes="6:9")
    blank = NoCandidate(cell("t"), given)
    (written,) = loads(render_panel([blank], [], STEMS, {}))["reading"]
    reason = written.pop("reason")
    assert written == {
        "id": "qcmr_2007_12_31_cash_revenue_sales_tax_m09",
        "doc_sha256": SHA,
        "table": NAME.table,
        "page": 71,
        "box": [0.0, 0.0, 1.0, 1.0],
        "source": "ocr",
        "seen": "t",
    }
    for reader, pair in zip(Reader, zip(texts[::2], texts[1::2], strict=True), strict=True):
        assert f"{reader} {pair[0]} and {pair[1]}" in reason
    assert "OCR t" in reason
    assert "6:9" in reason
    assert render_panel([blank], [null("a_null")], STEMS, {}) == ""


def test_a_cell_that_ocr_read_no_word_in_takes_a_value_from_the_models_alone() -> None:
    decision = decided("", reads("6"))
    (written,) = loads(render_panel([decision], [], STEMS, {}))["panel"]
    assert (written["seen"], written["reading"], written["others"]) == ("", "6", [])
    assert "OCR no word and no read of the classifier." in written["reason"]
    assert found_in("", reads("blank")) == ()


def test_a_record_takes_the_id_of_the_null_reading_and_no_cell_with_a_value() -> None:
    decision = decided("6", reads("6"))
    (written,) = loads(render_panel([decision], [null("a_null")], STEMS, {}))["panel"]
    assert written["id"] == "a_null"
    with pytest.raises(ValueError, match="signed"):
        render_panel([decision], [null("signed", "6")], STEMS, {})


@pytest.mark.parametrize(
    ("after", "told"),
    [
        ((), "With these, none fails."),
        (
            ("months_add of line=root in total",),
            "With these, months_add of line=root in total fails.",
        ),
    ],
)
def test_the_record_of_a_cell_that_changed_with_its_row_tells_the_whole_combination(
    after: tuple[str, ...], told: str
) -> None:
    before = ("months_add of line=root in total", "months_add of line=root in m09")
    choice = JointChoice(RowKey.of(line="root"), (("m08", D("3")), ("m09", D("6"))), before, after)
    given = reads("6", "8", "6", "8", "8", "8")
    decision = Chosen(cell("8"), given, D("6"), (D("5"), D("8")), choice)
    (written,) = loads(render_panel([decision], [null("a_null")], STEMS, {}))["panel"]
    reason = written.pop("reason")
    assert {name: written[name] for name in ("id", "seen", "reading", "grade", "others")} == {
        "id": "a_null",
        "seen": "8",
        "reading": "6",
        "grade": "uncertain",
        "others": ["5", "8"],
    }
    assert reason == " ".join(
        (
            "The panel rule reads 6 and grades it uncertain.",
            "The reads are astra 6 and 8, sol 6 and 8, opus 8 and 8, OCR 8 and no read of"
            " the classifier.",
            "The open cells of line=root were chosen together: 3 in m08 and 6 in m09.",
            "No other combination of values that the reads allow leaves as few failing results.",
            "With the values that stood, months_add of line=root in total and months_add of"
            " line=root in m09 fail.",
            told,
            "The other candidates of this cell: 5 and 8.",
        )
    )


def test_the_record_of_a_doubted_number_says_first_why_the_scan_s_number_went() -> None:
    decision = decided("6", reads("6"))
    why = "The scan's 8 is in doubt: no model reads it."
    (written,) = loads(render_panel([decision], [], STEMS, {decision.cell.name: why}))["panel"]
    assert written["reason"] == f"{why} {write_reason(decision)}"


Q1, Q2, Q3 = (
    Period(date(2007, 7, 1), date(2007, 9, 30)),
    Period(date(2007, 10, 1), date(2007, 12, 31)),
    Period(date(2008, 1, 1), date(2008, 3, 31)),
)
O2 = "qcmr_obligations"
DEPT = RowKey.of(dept="phl_dept_police")
HELD = Finding(Severity.BLOCK, "held", "a gate that stops", "for another reason")


def edition(
    letter: str,
    period: Period,
    cells: Mapping[str, tuple[str, float | None]],
    reading: Reading = Reading.DIRECT,
    held: tuple[Finding, ...] = (),
) -> CheckedEdition:
    sha = Sha256(letter * 64)
    version = DocumentVersion(sha, EditionKey("qcmr", period), "1", (), "title", period, None)
    faint = any(confidence is not None for _, confidence in cells.values())
    kind = SourceKind.OCR if faint else SourceKind.TEXT_LAYER
    words = tuple(
        Word(WordRef(sha, 1, index), text, Box(index, 0, index + 1, 1), None, None, confidence)
        for index, (text, confidence) in enumerate(cells.values())
    )
    record = None if reading is Reading.DIRECT else "record"
    printed: list[Cell] = [
        Amount(D(word.text), word.text, (word.ref,), kind, reading, record)
        if word.text.isdigit()
        else Unreadable(word.text, (word.ref,), UnreadableReason.NOT_A_NUMBER, "null")
        for word in words
    ]
    names = tuple(Column(name, ValueKind.MONEY, name, True) for name in cells)
    own = replace(row("police", *printed, parent=None), key=DEPT)
    made = Table(TableId(O2), sha, "nine", (1,), names, (own,))
    (era, _) = entry(O2).eras
    binding = Binding(era.name, (), 0.0)
    cut = CutPages(era, binding, (CutPage(1, kind, (), binding, (), ()),), ())
    document = Document(sha, (Page(sha, 1, 612, 792, 0, WordSource(kind, "a test"), words),))
    parsed = ParsedDocument(version, O2, document, Parsed((made,), (cut,), (), frozenset()))
    gate = Gate((), (), held, (), (), (), ())
    return CheckedEdition(O2, version, (parsed,), CheckReport((), held), gate)


def printed_by(own: CheckedEdition, *others: CheckedEdition, column: str = "adopted") -> object:
    name = CellName(own.version.sha256, O2, str(DEPT), column)
    return other_reports((*others, own), (), frozenset({name}))[name]


def test_another_report_counts_when_read_direct_from_text_or_sure_words() -> None:
    own = edition("a", Q1, {"adopted": ("520", 40.0)})
    text = edition("b", Q2, {"adopted": ("524", None)})
    sure = edition("c", Q3, {"adopted": ("524", 95.0)})
    assert printed_by(own, text, sure) == (
        ("qcmr:2007-12-31:none", D(524)),
        ("qcmr:2008-03-31:none", D(524)),
    )
    faint = edition("b", Q2, {"adopted": ("524", 94.9)})
    read = edition("c", Q3, {"adopted": ("524", 99.0)}, reading=Reading.CORRECTED)
    assert printed_by(own, faint, read) == ()
    assert printed_by(own, edition("b", Q2, {"adopted": ("t", 99.0)})) == ()


@pytest.mark.parametrize("column", ["target", "ytd_actual"])
def test_a_figure_that_a_later_report_restates_or_counts_anew_is_not_the_same(column: str) -> None:
    own = edition("a", Q1, {column: ("520", 40.0)})
    assert printed_by(own, edition("b", Q2, {column: ("524", None)}), column=column) == ()


def test_a_null_cell_is_matched_and_an_edition_counts_once() -> None:
    own = edition("a", Q1, {"adopted": ("t", 40.0)})
    text = edition("b", Q2, {"adopted": ("524", None)})
    once = (("qcmr:2007-12-31:none", D(524)),)
    assert printed_by(own, text) == once
    assert printed_by(own, text, text) == once
    held = edition("b", Q2, {"adopted": ("524", None)}, held=(HELD,))
    assert not held.gate.passed
    assert printed_by(own, held) == once
    assert printed_by(edition("a", Q1, {"adopted": ("520", 99.0)})) == ()


@pytest.mark.parametrize(
    ("printed", "expected"),
    [
        (("524", "524"), (Grade.AGREED, "524")),
        (("524", "530"), (Grade.UNCERTAIN, "524")),
        (("520", "520"), (Grade.AGREED, "520")),
    ],
)
def test_two_other_reports_of_the_checked_editions_make_a_cell_agreed(
    printed: tuple[str, str], expected: tuple[Grade, str]
) -> None:
    own = edition("a", Q1, {"adopted": ("t", 40.0)})
    others = [
        edition(letter, period, {"adopted": (text, None)})
        for letter, period, text in zip("bc", (Q2, Q3), printed, strict=True)
    ]
    name = CellName(own.version.sha256, O2, str(DEPT), "adopted")
    reports = other_reports([own, *others], (), frozenset({name}))[name]
    split = BatchCell(1, BatchKind.RULE, PanelCell(name, 1, Box(0, 0, 1, 1), "t"), None, reports)
    texts = reads(*["520"] * 3, *["524"] * 3)
    (decision,) = decide_batch(own, {split: texts}, READS_ALONE).decisions
    assert graded(decision) == expected
