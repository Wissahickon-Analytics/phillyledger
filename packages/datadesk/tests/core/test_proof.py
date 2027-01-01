from dataclasses import replace
from decimal import Decimal

import pytest
from packages.checkedtables.tests.built import BLANK, SHA, WORDS, ZERO, T, key, n, row, table
from packages.checkedtables.tests.gated import OTHER, SCOPE, ack, expect, failure_of

from checkedtables.cells import Amount, Dash, Reading
from checkedtables.checks.acks import match_acknowledgments
from checkedtables.checks.dsl import EXACT, Keys, RowSum, declare
from checkedtables.checks.engine import run_checks
from checkedtables.kinds import DashMeaning, SourceKind
from checkedtables.table import RowKey, TableId
from checkedtables.testing import doc_of, page_from_text
from datadesk.core.release.proof import CellProof, Proof, proof_of

COLUMNS = ("total", "general", "other", "extra")
SPLIT = RowSum("split", "total", ("general", "other"))
MIRROR = RowSum("mirror", "general", ("other",), rows=Keys((key("shared"), key("open"))))
REVIEWED = Amount(Decimal(2), "2", WORDS, SourceKind.OCR, Reading.REVIEWED, "r1")
TABLE = table(
    row("text", n("7"), n("3"), n("4"), n("1")),
    row("ocr", n("6"), n("2", SourceKind.OCR), n("4")),
    row("reviewed", n("5"), REVIEWED, n("3")),
    row("missing", n("5"), BLANK, n("5")),
    row("shared", n("9"), n("4"), n("4")),
    row("open", n("9"), n("4"), n("3")),
    columns=COLUMNS,
)
REPORT = run_checks([TABLE], [declare("t", EXACT).add(SPLIT).add(MIRROR)])
GATE = match_acknowledgments(
    REPORT,
    (
        ack("a", expect(failure_of(REPORT, "shared"))),
        ack("b", expect(failure_of(REPORT, "open"))),
    ),
    SCOPE,
)


def proven(proof: Proof, checks: tuple[str, ...] = (), acks: tuple[str, ...] = ()) -> CellProof:
    return CellProof(proof, checks, acks)


def at(name: str, column: str) -> tuple[TableId, RowKey, str]:
    return (T, key(name), column)


def test_each_amount_gets_the_proof_of_the_checks_that_read_it() -> None:
    split = proven(Proof.ARITHMETIC, ("split",))
    assert dict(proof_of(REPORT, GATE, [TABLE])) == {
        at("text", "total"): split,
        at("text", "general"): split,
        at("text", "other"): split,
        at("text", "extra"): proven(Proof.UNCHECKED),
        at("ocr", "total"): split,
        at("ocr", "general"): proven(Proof.OCR_ARITHMETIC, ("split",)),
        at("ocr", "other"): split,
        at("reviewed", "total"): split,
        at("reviewed", "general"): split,
        at("reviewed", "other"): split,
        at("missing", "total"): proven(Proof.UNCHECKED),
        at("missing", "other"): proven(Proof.UNCHECKED),
        at("shared", "total"): proven(Proof.ACKNOWLEDGED, (), ("a",)),
        at("shared", "general"): proven(Proof.ACKNOWLEDGED, ("mirror",), ("a",)),
        at("shared", "other"): proven(Proof.ACKNOWLEDGED, ("mirror",), ("a",)),
        at("open", "total"): proven(Proof.ACKNOWLEDGED, (), ("b",)),
        at("open", "general"): proven(Proof.UNCHECKED, (), ("b",)),
        at("open", "other"): proven(Proof.UNCHECKED, (), ("b",)),
    }


def test_an_untested_cell_is_unchecked_and_keeps_its_check_ids() -> None:
    cell = Amount(Decimal(4), "9", WORDS, SourceKind.OCR, Reading.UNTESTED, "u1")
    held = table(
        row("text", n("7"), n("3"), cell),
        row("shared", n("9"), n("4"), cell),
        row("alone", n("5"), BLANK, cell),
        columns=COLUMNS,
    )
    report = run_checks([held], [declare("t", EXACT).add(SPLIT).add(MIRROR)])
    gate = match_acknowledgments(report, (ack("a", expect(failure_of(report, "shared"))),), SCOPE)
    proofs = proof_of(report, gate, [held])
    assert {name: proofs[at(name, "other")] for name in ("text", "shared", "alone")} == {
        "text": proven(Proof.UNCHECKED, ("split",)),
        "shared": proven(Proof.UNCHECKED, ("mirror",), ("a",)),
        "alone": proven(Proof.UNCHECKED),
    }
    assert proofs[at("text", "general")] == proven(Proof.ARITHMETIC, ("split",))


def test_the_proof_of_each_grade() -> None:
    grades = {
        "text": Reading.PANEL_PROVEN,
        "shared": Reading.PANEL_AGREED,
        "ocr": Reading.PANEL_UNCERTAIN,
        "alone": Reading.PANEL_AGREED,
    }
    cells = {
        name: Amount(Decimal(4), "9", WORDS, SourceKind.OCR, reading, name)
        for name, reading in grades.items()
    }
    held = table(
        row("text", n("7"), n("3"), cells["text"]),
        row("shared", n("9"), n("4"), cells["shared"]),
        row("ocr", n("8"), n("4"), cells["ocr"]),
        row("alone", n("5"), BLANK, cells["alone"]),
        columns=COLUMNS,
    )
    report = run_checks([held], [declare("t", EXACT).add(SPLIT).add(MIRROR)])
    gate = match_acknowledgments(report, (ack("a", expect(failure_of(report, "shared"))),), SCOPE)
    proofs = proof_of(report, gate, [held])
    assert {name: proofs[at(name, "other")] for name in grades} == {
        "text": proven(Proof.ARITHMETIC, ("split",)),
        "shared": proven(Proof.ACKNOWLEDGED, ("mirror",), ("a",)),
        "ocr": proven(Proof.UNCHECKED, ("split",)),
        "alone": proven(Proof.UNCHECKED),
    }
    assert proofs[at("ocr", "general")] == proven(Proof.ARITHMETIC, ("split",))


def test_a_sum_does_not_prove_the_glyph_of_a_dash_that_ocr_read() -> None:
    record = Dash("", WORDS, DashMeaning.ZERO, review_id="r1")
    held = table(
        row("text", n("3"), n("3"), ZERO),
        row("ocr", n("3"), n("3"), ZERO, page=2),
        row("record", n("3"), n("3"), record, page=2),
        row("shared", n("9"), n("4"), ZERO, page=2),
        row("alone", n("5"), BLANK, ZERO, page=2),
        columns=COLUMNS,
    )
    report = run_checks([held], [declare("t", EXACT).add(SPLIT)])
    gate = match_acknowledgments(report, (ack("a", expect(failure_of(report, "shared"))),), SCOPE)
    words = doc_of(page_from_text("-", SHA, 1), page_from_text("#ocr\n-", SHA, 2))
    proofs = proof_of(report, gate, [held], [words])
    assert {name: proofs[at(name, "other")] for name in ("text", "ocr", "record")} == {
        "text": proven(Proof.ARITHMETIC, ("split",)),
        "ocr": proven(Proof.OCR_ARITHMETIC, ("split",)),
        "record": proven(Proof.ARITHMETIC, ("split",)),
    }
    assert proofs[at("shared", "other")] == proven(Proof.ACKNOWLEDGED, (), ("a",))
    assert proofs[at("alone", "other")] == proven(Proof.UNCHECKED)
    assert proofs[at("ocr", "general")] == proven(Proof.ARITHMETIC, ("split",))
    with pytest.raises(KeyError):
        proof_of(report, gate, [held])


def test_an_open_failure_proves_nothing_and_takes_nothing_from_a_pass() -> None:
    gate = match_acknowledgments(REPORT, (), SCOPE)
    proofs = proof_of(REPORT, gate, [TABLE])
    assert proofs[at("shared", "total")] == proven(Proof.UNCHECKED)
    assert proofs[at("shared", "general")] == proven(Proof.ARITHMETIC, ("mirror",))
    assert proofs[at("open", "general")] == proven(Proof.UNCHECKED)


def test_proof_of_refuses_a_report_of_another_file() -> None:
    other = replace(TABLE, doc_sha256=OTHER)
    with pytest.raises(ValueError, match=OTHER[:8]):
        proof_of(run_checks([other], [declare("t", EXACT).add(SPLIT)]), GATE, [TABLE])


def test_proof_of_refuses_the_gate_of_another_report_of_the_same_file() -> None:
    changed = table(
        *TABLE.rows[:5],
        row("open", n("9"), n("4"), n("2")),
        columns=COLUMNS,
    )
    report = run_checks([changed], [declare("t", EXACT).add(SPLIT).add(MIRROR)])
    (moved,) = [
        f for f in report.failures() if (f.key.check_id, f.key.row) == ("split", key("open"))
    ]
    (covered,) = [result for result, _ in GATE.covered if result.key == moved.key]
    assert moved.residual != covered.residual
    with pytest.raises(ValueError, match="the gate covers"):
        proof_of(report, GATE, [changed])
