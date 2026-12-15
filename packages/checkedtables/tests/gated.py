from dataclasses import replace
from datetime import date
from decimal import Decimal

from packages.checkedtables.tests.built import SHA, T, key, n, row, table

from checkedtables.checks.acks import AckKind, Acknowledgment, ExpectedFailure
from checkedtables.checks.dsl import EXACT, CheckSet, Keys, RowSum, declare
from checkedtables.checks.engine import CheckReport, FailureKey, Operand, Result, run_checks
from checkedtables.refs import Sha256
from checkedtables.table import Finding, RowKey, Severity, Table

OTHER = Sha256("b" * 64)
SCOPE = frozenset({SHA})
SPLIT = RowSum("split", "total", ("general", "other"))
CHECKS = declare("t", EXACT).add(SPLIT)


def checked(*tables: Table, checks: CheckSet = CHECKS) -> CheckReport:
    return run_checks(tables, [checks])


def ack(ack_id: str, *expects: ExpectedFailure) -> Acknowledgment:
    return Acknowledgment(
        ack_id,
        AckKind.SOURCE_ARITHMETIC,
        expects,
        "the page prints it",
        "owner",
        date(2026, 11, 30),
    )


def printed(operand: Operand) -> tuple[str, str, str, str]:
    value = operand.cell.value if operand.value is None else format(operand.value, "f")
    return (str(operand.table), str(operand.row), operand.column, value)


def expect(failure: Result) -> ExpectedFailure:
    operands = (printed(failure.total), *sorted(printed(part) for part in failure.parts))
    return ExpectedFailure(failure.key, failure.residual, failure.total.page, operands)


def failure_of(report: CheckReport, name: str, check: str = "split") -> Result:
    return next(
        failure
        for failure in report.failures()
        if (failure.key.doc_sha256, failure.key.check_id, failure.key.row)
        == (SHA, check, key(name))
    )


def expectation(doc: Sha256, row_key: RowKey | None, residual: str) -> ExpectedFailure:
    column = None if row_key is None else "total"
    return ExpectedFailure(FailureKey(doc, "split", T, row_key, column), Decimal(residual), 1, ())


WARNED = RowSum(
    "warned", "total", ("general",), rows=Keys((key("warned"),)), severity=Severity.WARN
)
_BASE = checked(
    table(
        row("covered", n("10"), n("4"), n("5")),
        row("blocking", n("20"), n("8"), n("9")),
        row("double", n("30"), n("10"), n("15")),
        row("mismatched", n("40"), n("20"), n("15")),
        row("passing", n("7"), n("3"), n("4")),
        row("warned", n("9"), n("4"), n("5")),
    ),
    replace(table(row("covered", n("10"), n("4"), n("5"))), doc_sha256=OTHER),
    checks=CHECKS.add(WARNED),
)
FOUND_HERE = Finding(Severity.BLOCK, "unknown_row", f"{SHA[:8]}:t:x", "m", 4, SHA)
FOUND_NOWHERE = Finding(Severity.BLOCK, "missing_row", ":t:line=x", "m")
SCENARIO = replace(
    _BASE,
    findings=tuple(
        sorted(
            (
                *_BASE.findings,
                FOUND_HERE,
                FOUND_NOWHERE,
                Finding(Severity.WARN, "stray_word", f"{SHA[:8]}:t:x", "m", 4, SHA),
            )
        )
    ),
)
OTHER_COVERED = next(f for f in SCENARIO.failures() if f.key.doc_sha256 == OTHER)
MISMATCHED = replace(expect(failure_of(SCENARIO, "mismatched")), residual=Decimal(6))
NOWHERE = expectation(SHA, None, "1")
PASSING_1 = expectation(SHA, key("passing"), "1")
PASSING_2 = expectation(SHA, key("passing"), "2")
OCCURRENCE = expectation(SHA, RowKey.of(line="x", occurrence="2"), "1")
SCENARIO_ACKS = (
    ack("a", expect(failure_of(SCENARIO, "covered"))),
    ack("b", expect(failure_of(SCENARIO, "double"))),
    ack("c", expect(failure_of(SCENARIO, "double"))),
    ack("d", MISMATCHED),
    ack("e", PASSING_2, NOWHERE, PASSING_1),
    ack("f", OCCURRENCE),
    ack(
        "g",
        expect(OTHER_COVERED),
        expectation(OTHER, RowKey.of(line="x", occurrence="2"), "1"),
        expectation(OTHER, key("passing"), "1"),
    ),
)
