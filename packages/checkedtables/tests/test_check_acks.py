from dataclasses import replace
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st
from packages.checkedtables.tests.built import BLANK, ROOT, SHA, T, key, n, root, row, table
from packages.checkedtables.tests.gated import (
    FOUND_HERE,
    FOUND_NOWHERE,
    MISMATCHED,
    NOWHERE,
    OCCURRENCE,
    OTHER,
    PASSING_1,
    PASSING_2,
    SCENARIO,
    SCENARIO_ACKS,
    SCOPE,
    ack,
    checked,
    expect,
    failure_of,
)

from checkedtables.checks.acks import Acknowledgment, ExpectedFailure, Gate, match_acknowledgments
from checkedtables.checks.dsl import (
    EXACT,
    CellSel,
    CellsEqual,
    ColumnSum,
    Keys,
    Plus,
    declare,
)
from checkedtables.checks.engine import CheckReport, FailureKey, run_checks
from checkedtables.refs import Sha256
from checkedtables.table import Finding, RowKey, Severity, TableId

EMPTY = Gate((), (), (), (), (), (), ())
ONE_OVER = checked(table(row("a", n("10"), n("4"), n("5"))))
[FAILURE] = ONE_OVER.failures()


def test_an_expectation_that_matches_its_failure_covers_it() -> None:
    gate = match_acknowledgments(ONE_OVER, [ack("ack", expect(FAILURE))], SCOPE)
    assert gate == replace(EMPTY, covered=((FAILURE, "ack"),))
    assert gate.passed


def test_an_expectation_names_each_operand_by_row_key_column_and_signed_printed_value() -> None:
    report = checked(table(row("a", n("10"), n("15"), n("-4"))))
    [failure] = report.failures()
    operands = (("t", "line=a", "total", "10"), ("t", "line=a", "general", "15"))
    operands += (("t", "line=a", "other", "-4"),)
    expected = ExpectedFailure(failure.key, Decimal(-1), 1, operands)
    gate = match_acknowledgments(report, [ack("ack", expected)], SCOPE)
    assert gate == replace(EMPTY, covered=((failure, "ack"),))


def test_an_operand_with_no_value_is_named_by_its_cell_kind_and_parts_are_sorted() -> None:
    total = ColumnSum("sum", ROOT, (Plus(Keys((key("b"), key("a")))),), ("total",))
    report = run_checks(
        [table(root(BLANK), row("b", n("4")), row("a", n("3")))], [declare("t", EXACT).add(total)]
    )
    [failure] = report.failures()
    operands = (("t", "line=root", "total", "blank"), ("t", "line=a", "total", "3"))
    operands += (("t", "line=b", "total", "4"),)
    expected = ExpectedFailure(failure.key, None, 1, operands)
    gate = match_acknowledgments(report, [ack("ack", expected)], SCOPE)
    assert gate == replace(EMPTY, covered=((failure, "ack"),))


def test_a_block_failure_that_no_expectation_claims_blocks() -> None:
    gate = match_acknowledgments(ONE_OVER, [], SCOPE)
    assert gate == replace(EMPTY, blocking=(FAILURE,))
    assert not gate.passed


def test_a_warn_failure_that_no_expectation_claims_is_in_no_list() -> None:
    warned = replace(FAILURE, severity=Severity.WARN)
    report = replace(ONE_OVER, results=(warned,))
    assert match_acknowledgments(report, [], SCOPE) == EMPTY
    gate = match_acknowledgments(report, [ack("ack", expect(warned))], SCOPE)
    assert gate == replace(EMPTY, covered=((warned, "ack"),))


def test_a_finding_of_a_file_whose_sha_opens_like_the_gate_s_is_out_of_its_scope() -> None:
    twin = Sha256(SHA[:8] + "b" * 56)
    found = Finding(Severity.BLOCK, "unknown_row", f"{twin[:8]}:t:x", "m", 4, twin)
    report = CheckReport((), (found, FOUND_HERE))
    assert match_acknowledgments(report, [], SCOPE).findings == (FOUND_HERE,)
    assert match_acknowledgments(report, [], frozenset({twin})).findings == (found,)


def test_block_findings_go_to_the_gate_unless_they_name_another_document() -> None:
    another = Finding(Severity.BLOCK, "unknown_row", f"{OTHER[:8]}:t:x", "m", 4, OTHER)
    no_colon = Finding(Severity.BLOCK, "era_not_found", "p1_ten_columns", "m")
    warned = Finding(Severity.WARN, "stray_word", f"{SHA[:8]}:t:x", "m", 4, SHA)
    report = CheckReport((), (another, FOUND_HERE, FOUND_NOWHERE, no_colon, warned))
    gate = match_acknowledgments(report, [], SCOPE)
    assert gate == replace(EMPTY, findings=(no_colon, FOUND_NOWHERE, FOUND_HERE))
    assert match_acknowledgments(report, [], frozenset({OTHER})).findings == (
        no_colon,
        FOUND_NOWHERE,
        another,
    )


def test_an_expectation_whose_key_names_no_failure_is_unused() -> None:
    report = checked(table(row("a", n("9"), n("4"), n("5"))))
    [passing] = report.results
    expected = expect(passing)
    gate = match_acknowledgments(report, [ack("ack", expected)], SCOPE)
    assert gate == replace(EMPTY, unused=(("ack", expected),))
    assert not gate.passed


def test_an_expectation_with_no_row_or_column_is_unused_and_sorts_before_keyed_ones() -> None:
    report = checked(table(row("a", n("9"), n("4"), n("5"))))
    [passing] = report.results
    keyed = expect(passing)
    bare = replace(keyed, key=replace(keyed.key, row=None, column=None))
    gate = match_acknowledgments(report, [ack("ack", keyed, bare)], SCOPE)
    assert gate.unused == (("ack", bare), ("ack", keyed))


@pytest.mark.parametrize(
    "expected",
    [
        replace(expect(FAILURE), residual=Decimal(2)),
        replace(expect(FAILURE), residual=None),
        replace(expect(FAILURE), page=2),
        replace(
            expect(FAILURE),
            operands=(("t", "line=a", "total", "11"), *expect(FAILURE).operands[1:]),
        ),
        replace(expect(FAILURE), operands=expect(FAILURE).operands[:2]),
    ],
    ids=("residual", "no_residual", "page", "operand", "fewer_operands"),
)
def test_an_expectation_that_differs_from_its_failure_is_mismatched(
    expected: ExpectedFailure,
) -> None:
    gate = match_acknowledgments(ONE_OVER, [ack("ack", expected)], SCOPE)
    assert gate == replace(EMPTY, blocking=(FAILURE,), mismatched=(("ack", expected, FAILURE),))


def test_a_swap_of_two_values_between_tables_at_one_row_and_column_reopens_the_failure() -> None:
    summary = table(root(n("100")), table_id=TableId("summary"))
    east, west = TableId("east"), TableId("west")
    feeds = CellsEqual(
        "feeds",
        left=(CellSel(summary.id, ROOT, "total"),),
        right=(CellSel(east, key("a"), "total"), CellSel(west, key("a"), "total")),
        tolerance=EXACT,
    )
    checks = declare("summary", EXACT).add(feeds)

    def report(east_value: str, west_value: str) -> CheckReport:
        parts = (
            table(row("a", n(east_value)), table_id=east),
            table(row("a", n(west_value)), table_id=west),
        )
        return run_checks([summary, *parts], [checks])

    [before] = report("40", "50").failures()
    after_report = report("50", "40")
    [after] = after_report.failures()
    expected = expect(before)
    assert (after.key, after.residual, after.total.page) == (
        expected.key,
        expected.residual,
        expected.page,
    )
    gate = match_acknowledgments(after_report, [ack("ack", expected)], SCOPE)
    assert gate == replace(EMPTY, blocking=(after,), mismatched=(("ack", expected, after),))


def test_operands_that_change_by_amounts_that_cancel_reopen_the_failure() -> None:
    [before] = checked(table(row("a", n("100"), n("40"), n("50")))).failures()
    report = checked(table(row("a", n("100"), n("45"), n("45"))))
    [after] = report.failures()
    expected = expect(before)
    assert (after.key, after.residual, after.total.page) == (
        expected.key,
        expected.residual,
        expected.page,
    )
    gate = match_acknowledgments(report, [ack("ack", expected)], SCOPE)
    assert gate == replace(EMPTY, blocking=(after,), mismatched=(("ack", expected, after),))


@pytest.mark.parametrize(
    "acks",
    [
        [ack("a", expect(FAILURE)), ack("b", expect(FAILURE))],
        [ack("a", expect(FAILURE), expect(FAILURE))],
    ],
    ids=("two_acknowledgments", "one_acknowledgment_twice"),
)
def test_a_failure_that_two_expectations_claim_is_double_covered_and_not_covered(
    acks: list[Acknowledgment],
) -> None:
    gate = match_acknowledgments(ONE_OVER, acks, SCOPE)
    assert gate == replace(EMPTY, double_covered=(FAILURE,))
    assert not gate.passed


def test_ack_on_an_occurrence_key_is_refused() -> None:
    listed = row("acme", n("10"), n("4"), n("5"))
    report = checked(table(replace(listed, key=RowKey.of(label="acme", occurrence="2"))))
    [failure] = report.failures()
    expected = expect(failure)
    gate = match_acknowledgments(report, [ack("ack", expected)], SCOPE)
    assert gate == replace(EMPTY, blocking=(failure,), refused=(("ack", expected),))
    assert gate.refused and not gate.passed


def test_failures_and_expectations_of_another_document_are_in_no_list() -> None:
    report = checked(replace(table(row("a", n("10"), n("4"), n("5"))), doc_sha256=OTHER))
    [failure] = report.failures()
    listed = replace(expect(failure), key=replace(failure.key, row=RowKey.of(line="a", n="2")))
    occurrence = replace(listed, key=replace(failure.key, row=RowKey.of(occurrence="2")))
    acks = [ack("ack", expect(failure), listed, occurrence)]
    assert match_acknowledgments(report, acks, SCOPE) == EMPTY
    assert match_acknowledgments(report, acks, frozenset({OTHER})) == replace(
        EMPTY,
        covered=((failure, "ack"),),
        unused=(("ack", listed),),
        refused=(("ack", occurrence),),
    )


def test_two_failures_of_one_key_in_scope_raise() -> None:
    twice = replace(ONE_OVER, results=(FAILURE, replace(FAILURE, residual=Decimal(2))))
    with pytest.raises(ValueError, match="share"):
        match_acknowledgments(twice, [], SCOPE)
    assert match_acknowledgments(twice, [], frozenset({OTHER})) == EMPTY


def test_an_acknowledgment_must_name_what_it_covers() -> None:
    with pytest.raises(ValueError, match="must name what it covers"):
        ack("ack")


@pytest.mark.parametrize("ack_id", ["", "  "])
def test_an_acknowledgment_needs_an_id(ack_id: str) -> None:
    with pytest.raises(ValueError, match="needs an id"):
        ack(ack_id, EXPECTED)


def test_the_expectation_of_a_failure_names_it_as_a_person_writes_it() -> None:
    signed = checked(table(row("a", n("10"), n("15"), n("-4"))))
    total = ColumnSum("sum", ROOT, (Plus(Keys((key("b"), key("a")))),), ("total",))
    blank = run_checks(
        [table(root(BLANK), row("b", n("4")), row("a", n("3")))], [declare("t", EXACT).add(total)]
    )
    for failure in (FAILURE, *signed.failures(), *blank.failures()):
        assert ExpectedFailure.of(failure) == expect(failure)
        gate = match_acknowledgments(
            CheckReport((failure,), ()), [ack("ack", ExpectedFailure.of(failure))], SCOPE
        )
        assert gate == replace(EMPTY, covered=((failure, "ack"),))


def test_the_scenario_fills_each_list() -> None:
    gate = match_acknowledgments(SCENARIO, SCENARIO_ACKS, SCOPE)
    assert gate == Gate(
        covered=((failure_of(SCENARIO, "covered"), "a"),),
        blocking=(failure_of(SCENARIO, "blocking"), failure_of(SCENARIO, "mismatched")),
        findings=(FOUND_NOWHERE, FOUND_HERE),
        unused=(("e", NOWHERE), ("e", PASSING_1), ("e", PASSING_2)),
        mismatched=(("d", MISMATCHED, failure_of(SCENARIO, "mismatched")),),
        double_covered=(failure_of(SCENARIO, "double"),),
        refused=(("f", OCCURRENCE),),
    )


FINDING = Finding(Severity.BLOCK, "unknown_row", f"{SHA[:8]}:t:x", "m", None, SHA)
EXPECTED = expect(FAILURE)


@pytest.mark.parametrize(
    "gate",
    [
        replace(EMPTY, blocking=(FAILURE,)),
        replace(EMPTY, findings=(FINDING,)),
        replace(EMPTY, unused=(("ack", EXPECTED),)),
        replace(EMPTY, mismatched=(("ack", EXPECTED, FAILURE),)),
        replace(EMPTY, double_covered=(FAILURE,)),
        replace(EMPTY, refused=(("ack", EXPECTED),)),
    ],
    ids=("blocking", "findings", "unused", "mismatched", "double_covered", "refused"),
)
def test_a_gate_with_any_open_item_does_not_pass(gate: Gate) -> None:
    assert not replace(gate, covered=((FAILURE, "ack"),)).passed


def test_a_gate_with_covered_failures_alone_passes() -> None:
    assert EMPTY.passed
    assert replace(EMPTY, covered=((FAILURE, "ack"),)).passed


BASE = table(row("covered", n("10"), n("4"), n("5")), row("open", n("20"), n("8"), n("9")))
BASE_ACKS = [ack("ack", expect(failure_of(checked(BASE), "covered")))]
NAMES = st.text(alphabet="abcdefghij", min_size=1, max_size=8)
COUNTS = st.integers(min_value=-(10**6), max_value=10**6)


@given(st.lists(st.tuples(NAMES, COUNTS, COUNTS), unique_by=lambda drawn: drawn[0], max_size=8))
def test_unrelated_rows_above_a_failing_row_leave_the_gate_unchanged(
    drawn: list[tuple[str, int, int]],
) -> None:
    before = match_acknowledgments(checked(BASE), BASE_ACKS, SCOPE)
    assert (len(before.covered), len(before.blocking)) == (1, 1)
    above = tuple(row(name, n(str(a + b)), n(str(a)), n(str(b))) for name, a, b in drawn)
    moved = table(*above, *BASE.rows)
    assert match_acknowledgments(checked(moved), BASE_ACKS, SCOPE) == before


@given(st.data())
def test_any_order_of_acknowledgments_expectations_or_results_leaves_the_gate_unchanged(
    data: st.DataObject,
) -> None:
    before = match_acknowledgments(SCENARIO, SCENARIO_ACKS, SCOPE)
    acks = [
        replace(each, expects=tuple(data.draw(st.permutations(each.expects))))
        for each in data.draw(st.permutations(SCENARIO_ACKS))
    ]
    report = CheckReport(
        tuple(data.draw(st.permutations(SCENARIO.results))),
        tuple(data.draw(st.permutations(SCENARIO.findings))),
    )
    assert match_acknowledgments(report, acks, SCOPE) == before


def test_failures_whose_keys_hold_no_row_sort_before_keyed_ones() -> None:
    bare = replace(FAILURE, key=FailureKey(SHA, "split", T, None, None))
    report = replace(ONE_OVER, results=(FAILURE, bare))
    assert match_acknowledgments(report, [], SCOPE).blocking == (bare, FAILURE)
