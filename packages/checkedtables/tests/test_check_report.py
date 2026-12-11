from dataclasses import replace
from decimal import ROUND_FLOOR, Context, Decimal, Inexact, Rounded, localcontext

from packages.checkedtables.tests.built import SHA, n, row, table
from packages.checkedtables.tests.gated import (
    SCENARIO,
    SCENARIO_ACKS,
    SCOPE,
    SPLIT,
    WARNED,
    ack,
    checked,
    expect,
    failure_of,
)

from checkedtables.checks.acks import Gate, match_acknowledgments
from checkedtables.checks.dsl import EXACT, Absolute, declare
from checkedtables.checks.report import render_text, report_rows

REPORT = checked(
    table(
        row("pass", n("7354621"), n("3125498"), n("4229123"), page=37),
        row("covered", n("8642097"), n("2581346"), n("6060750"), page=37),
        row("open", n("6421357"), n("1234578"), n("5186775"), page=37),
    )
)
GATE = match_acknowledgments(REPORT, [ack("ack-1", expect(failure_of(REPORT, "covered")))], SCOPE)
SMALL = checked(
    table(
        row("covered", n("0.000000125"), n("0.000000061"), n("0.000000062")),
        row("open", n("0.000000135"), n("0.000000061"), n("0.000000062")),
    ),
    checks=declare("t", EXACT).add(replace(SPLIT, tolerance=Absolute(Decimal("0.0000000005")))),
)
SMALL_ACKS = (
    ack("small", expect(failure_of(SMALL, "covered"))),
    ack("stale", replace(expect(failure_of(SMALL, "open")), residual=Decimal("0.000000011"))),
)


def small_gate() -> tuple[Gate, tuple[tuple[str, ...], ...], str]:
    gate = match_acknowledgments(SMALL, SMALL_ACKS, SCOPE)
    return gate, report_rows(SMALL, gate), render_text(SMALL, gate)


def test_report_rows_give_the_header_then_one_row_for_each_result() -> None:
    assert report_rows(REPORT, GATE) == (
        (
            "doc_sha256",
            "check_id",
            "table",
            "row",
            "column",
            "outcome",
            "severity",
            "residual",
            "bound",
            "page",
            "n_parts",
            "acknowledgment",
        ),
        (SHA, "split", "t", "line=covered", "total", "fail", "block", "1", "0", "37", "2", "ack-1"),
        (SHA, "split", "t", "line=open", "total", "fail", "block", "4", "0", "37", "2", ""),
        (SHA, "split", "t", "line=pass", "total", "pass", "block", "0", "0", "37", "2", ""),
    )


def test_no_report_row_holds_an_operands_value() -> None:
    values = {
        operand.value
        for result in REPORT.results
        for operand in (result.total, *result.parts)
        if operand.value is not None
    }
    assert len(values) == 9 and all(value >= Decimal(10**6) for value in values)
    texts = {f"{value}" for value in values} | {f"{value:,}" for value in values}
    fields = [field for line in report_rows(REPORT, GATE) for field in line]
    assert [(text, field) for text in texts for field in fields if text in field] == []


def test_a_row_names_no_acknowledgment_for_a_failure_two_expectations_claim() -> None:
    covered = failure_of(REPORT, "covered")
    acks = [ack("ack-1", expect(covered)), ack("ack-2", expect(covered))]
    gate = match_acknowledgments(REPORT, acks, SCOPE)
    assert [line[-1] for line in report_rows(REPORT, gate)[1:]] == ["", "", ""]


def test_render_text_prints_the_verdict_and_the_open_items() -> None:
    assert render_text(REPORT, GATE) == (
        "gate blocked: results 3, failures 2, covered 1\n"
        "aaaaaaaa\n"
        "  split\n"
        "    blocking t line=open total: fail, residual 4, bound 0, page 37\n"
    )


def test_render_text_prints_a_passed_gate_alone() -> None:
    report = checked(table(row("a", n("9"), n("4"), n("5"))))
    gate = match_acknowledgments(report, [], SCOPE)
    assert render_text(report, gate) == "gate passed: results 1, failures 0, covered 0\n"


def test_render_text_groups_every_kind_of_open_item_by_document_and_check() -> None:
    gate = match_acknowledgments(SCENARIO, SCENARIO_ACKS, SCOPE)
    assert render_text(SCENARIO, gate) == (
        "gate blocked: results 8, failures 6, covered 1\n"
        "aaaaaaaa\n"
        "  findings\n"
        "    unknown_row aaaaaaaa:t:x: m, page 4\n"
        "  split\n"
        "    blocking t line=blocking total: fail, residual 3, bound 0, page 1\n"
        "    blocking t line=mismatched total: fail, residual 5, bound 0, page 1\n"
        "    double covered t line=double total: fail, residual 5, bound 0, page 1\n"
        "    mismatched d t line=mismatched total: expects residual 6, page 1;"
        " differs in residual\n"
        "    unused e t: expects residual 1, page 1; no failure has this key\n"
        "    unused e t line=passing total: expects residual 1, page 1; no failure has this key\n"
        "    unused e t line=passing total: expects residual 2, page 1; no failure has this key\n"
        "    refused f t line=x|occurrence=2 total: expects residual 1, page 1;"
        " its row key has an occurrence part\n"
        "  warned\n"
        "    warning t line=warned total: fail, residual 5, bound 0, page 1\n"
        "no document\n"
        "  findings\n"
        "    missing_row :t:line=x: m\n"
    )


def test_render_text_leaves_out_a_warn_failure_that_an_acknowledgment_covers() -> None:
    report = checked(
        table(row("warned", n("9"), n("4"), n("5"))), checks=declare("t", EXACT).add(WARNED)
    )
    [warned] = report.failures()
    assert render_text(report, match_acknowledgments(report, [], SCOPE)) == (
        "gate passed: results 1, failures 1, covered 0\n"
        "aaaaaaaa\n"
        "  warned\n"
        "    warning t line=warned total: fail, residual 5, bound 0, page 1\n"
    )
    gate = match_acknowledgments(report, [ack("ack", expect(warned))], SCOPE)
    assert render_text(report, gate) == "gate passed: results 1, failures 1, covered 1\n"


def test_the_callers_decimal_context_changes_no_gate_row_or_text() -> None:
    gate, rows, text = small_gate()
    assert ([ack_id for _, ack_id in gate.covered], len(gate.mismatched)) == (["small"], 1)
    caller = Context(prec=2, rounding=ROUND_FLOOR, capitals=0, traps=[Inexact, Rounded])
    with localcontext(caller):
        assert small_gate() == (gate, rows, text)


def test_a_residual_and_a_bound_are_written_in_fixed_point() -> None:
    _, rows, text = small_gate()
    assert [line[7:9] for line in rows[1:]] == [
        ("0.000000002", "0.0000000005"),
        ("0.000000012", "0.0000000005"),
    ]
    assert text == (
        "gate blocked: results 2, failures 2, covered 1\n"
        "aaaaaaaa\n"
        "  split\n"
        "    blocking t line=open total: fail, residual 0.000000012, bound 0.0000000005, page 1\n"
        "    mismatched stale t line=open total: expects residual 0.000000011, page 1;"
        " differs in residual\n"
    )
