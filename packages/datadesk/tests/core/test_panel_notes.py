from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from datetime import date

import pyarrow.parquet as pq
import pytest
from packages.datadesk.tests.core.test_release_plan import (
    DATASET,
    FIVE,
    JUNE,
    NEXT,
    blob,
    blocked,
    checked,
    edition_id,
    first,
    inputs,
    parquet_rows,
    planned,
    previous_of,
)
from pyarrow import BufferReader

from checkedtables.cells import Amount, Cell, Reading
from checkedtables.checks.acks import (
    AckKind,
    Acknowledgment,
    ExpectedFailure,
    match_acknowledgments,
)
from checkedtables.table import Finding, Severity
from datadesk.core.checks.run import CheckedEdition, with_cells
from datadesk.core.context import Refused
from datadesk.core.panel.score import GradeCount
from datadesk.core.release.plan import (
    Approval,
    PanelNotes,
    ReleaseBlocked,
    ReleaseInputs,
    ReleasePlanned,
    approval_problem,
    plan_release,
)
from datadesk.core.release.proof import CellAt, Proof
from datadesk.core.release.rows import ReleaseRow
from phillyledger.manifest import Sha256

SHARE, AGAIN = GradeCount(40, 21, 30), GradeCount(12, 7, 12)
PROVEN, AGREED, UNCERTAIN = (
    Reading.PANEL_PROVEN,
    Reading.PANEL_AGREED,
    Reading.PANEL_UNCERTAIN,
)
PAGE, ANOTHER = Sha256("1" * 64), Sha256("2" * 64)
YES = Approval(date(2026, 12, 27), PAGE, "yes")


def kept(readings: Sequence[Reading]) -> tuple[ReleaseRow, ...]:
    rows = list(parquet_rows(first()))
    places = [at for at, row in enumerate(rows) if row.edition_id == JUNE]
    for number, (at, reading) in enumerate(zip(places, readings, strict=False), 1):
        proof = Proof.UNCHECKED if reading is UNCERTAIN else Proof.ARITHMETIC
        rows[at] = replace(
            rows[at], printed="t", reading=reading, review_id=f"p{number}", proof=proof
        )
    return tuple(rows)


def held_with(*readings: Reading, panel: PanelNotes | None = None) -> ReleaseInputs:
    return held_on(kept(readings), panel)


def held_on(rows: Iterable[ReleaseRow], panel: PanelNotes | None) -> ReleaseInputs:
    editions = [blocked(e) if edition_id(e) == JUNE else e for e in checked(*FIVE)]
    return replace(inputs(editions, previous_of(first(), rows), NEXT), panel=panel)


def notes_of(outcome: object) -> tuple[str, ...]:
    (dataset,) = planned(outcome).plan.manifest.datasets
    return dataset.notes


def test_the_notes_count_each_grade_and_list_the_other_candidates() -> None:
    others = {"p6": ("23.8", "28.6"), "p5": (), "p9": ("1",)}
    readings = (PROVEN, PROVEN, PROVEN, AGREED, UNCERTAIN, UNCERTAIN)
    outcome = plan_release(held_with(*readings, panel=PanelNotes(others, SHARE, AGAIN)))
    before = notes_of(first())
    proven, agreed, uncertain = notes_of(outcome)[len(before) :]
    assert notes_of(outcome)[: len(before)] == before
    assert proven.endswith("reading is panel_proven and review_id names the record: 3.")
    assert agreed.endswith("reading is panel_agreed and review_id names the record: 1.")
    head, _, tail = uncertain.partition(": 2. ")
    assert head.endswith("reading is panel_uncertain and review_id names the record")
    assert "In 21 of the 40 uncertain cells the value is the proven one." in tail
    assert "The candidates of 30 of the 40 uncertain cells hold the proven value (75.0%)." in tail
    assert "of the ones in the two scanned reports of FY2008" in tail
    assert "The cells of the panel's own batches that a sum proves are harder" in tail
    assert "their proven value is the rule's own choice among the reads" in tail
    assert "12 of them are uncertain, and in 7 of those the value is the proven one." in tail
    assert "No sum ranked the cells of either count, and the sums rank these rows first" in tail
    assert "neither count measures these rows" in tail
    assert "error" not in uncertain
    assert tail.endswith("by review_id: p5 none; p6 23.8, 28.6.")


def test_the_uncertain_note_names_a_row_with_no_word_only_where_the_panel_read_a_number() -> None:
    rows = kept((UNCERTAIN,))
    (read,) = (row for row in rows if row.reading is UNCERTAIN)
    others = [row for row in rows if row.edition_id == JUNE and row is not read]
    beside = next(row for row in others if row.row_key == read.row_key)
    apart = next(row for row in others if row.row_key != read.row_key)
    told = {}
    for blank in (beside, apart):
        null = replace(
            blank,
            value=None,
            printed=None,
            reading=Reading.REVIEWED,
            review_id="n1",
            proof=Proof.UNCHECKED,
        )
        held = [null if row is blank else row for row in rows]
        outcome = plan_release(held_on(held, PanelNotes({"p1": ()}, SHARE, AGAIN)))
        (note,) = (each for each in notes_of(outcome) if "reading is panel_uncertain" in each)
        _, _, told[blank] = note.partition(" OCR read no word in some cell of each of these rows,")
    assert f": {read.row_key} of {JUNE}. " in told[beside]
    assert told[apart] == ""


def test_a_release_with_no_panel_row_has_no_panel_note() -> None:
    notes = PanelNotes({"p1": ()}, SHARE, AGAIN)
    assert plan_release(replace(inputs(checked(*FIVE)), panel=notes)) == first()


@pytest.mark.parametrize("panel", [None, PanelNotes({"p2": ("1",)}, SHARE, AGAIN)])
def test_an_uncertain_row_whose_other_candidates_are_unknown_blocks_the_release(
    panel: PanelNotes | None,
) -> None:
    outcome = plan_release(held_with(PROVEN, AGREED, UNCERTAIN, panel=panel))
    assert isinstance(outcome, ReleaseBlocked)
    assert outcome.findings == (
        Finding(
            Severity.BLOCK,
            "panel_candidates_missing",
            f"release:{NEXT}",
            "no note can give the other candidates of the uncertain rows p3",
        ),
    )


AT = "dept=phl_dept_aviation"


def off(at: tuple[str, str], by: int, reading: Reading, record: str) -> dict[CellAt, Cell]:
    (june,) = [each for each in checked(*FIVE) if edition_id(each) == JUNE]
    (table,) = june.parsed[0].tables
    return {
        (table.id, row.key, column.name): replace(
            cell, printed=cell.printed + by, reading=reading, review_id=record
        )
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if (str(row.key), column.name) == at and isinstance(cell, Amount)
    }


def with_failing_sums(
    cells: Mapping[CellAt, Cell], uncertain: str, warned: str = "none"
) -> CheckedEdition:
    (june,) = [each for each in checked(*FIVE) if edition_id(each) == JUNE]
    changed = with_cells(june, cells)
    results = tuple(
        replace(each, severity=Severity.WARN) if each.key.check_id == warned else each
        for each in changed.report.results
    )
    changed = replace(changed, report=replace(changed.report, results=results))
    acks = [
        Acknowledgment(
            f"ack-{number}",
            AckKind.UNCERTAIN_READING
            if (AT, uncertain) in {(row, column) for _, row, column, _ in expected.operands}
            else AckKind.SOURCE_ARITHMETIC,
            (expected,),
            "r",
            "s",
            date(2026, 12, 24),
        )
        for number, expected in enumerate(
            ExpectedFailure.of(each)
            for each in changed.report.failures()
            if each.severity is Severity.BLOCK
        )
    ]
    gate = match_acknowledgments(changed.report, acks, frozenset({june.version.sha256}))
    assert gate.passed
    return replace(changed, gate=gate)


def test_the_notes_name_each_failing_sum_that_reads_an_uncertain_row_with_its_residual() -> None:
    unsure = off((AT, "actual_general"), 7, UNCERTAIN, "p1")
    sure = off((AT, "prior_other"), 3, Reading.REVIEWED, "r1")
    own = with_failing_sums({**unsure, **sure}, "actual_general")
    editions = [own if edition_id(each) == JUNE else each for each in checked(*FIVE)]
    given = replace(inputs(editions), panel=PanelNotes({"p1": ("5",)}, SHARE, AGAIN))
    release = planned(plan_release(given))
    note = notes_of(release)[-1]
    assert "reading is panel_uncertain" in note
    assert "is not known" in note
    head, _, tail = note.partition(f"In {JUNE}: ")
    assert head
    assert tail.removesuffix(".").split("; ") == [
        "all_funds_total of line=total_all_funds in actual_general, residual -7",
        f"fund_split_actual of {AT} in actual_total, residual -7",
    ]
    checks = pq.read_table(BufferReader(blob(release, f"{DATASET}.checks.parquet"))).to_pylist()
    failed = {
        (row["check_id"], row["row"], row["column"], row["residual"], row["acknowledgment"])
        for row in checks
        if row["outcome"] == "fail"
    }
    covered = {
        (r.key.check_id, str(r.total.row), r.total.column, str(r.residual), ack)
        for r, ack in own.gate.covered
    }
    assert failed == covered
    assert len(failed) > 2


def test_the_notes_name_a_failing_sum_that_no_record_covers_since_it_never_blocks() -> None:
    unsure = off((AT, "actual_general"), 7, UNCERTAIN, "p1")
    own = with_failing_sums(unsure, "actual_general", warned="fund_split_actual")
    assert len(own.gate.covered) == 1
    editions = [own if edition_id(each) == JUNE else each for each in checked(*FIVE)]
    given = replace(inputs(editions), panel=PanelNotes({"p1": ("5",)}, SHARE, AGAIN))
    assert (
        f"; fund_split_actual of {AT} in actual_total, residual -7."
        in (notes_of(plan_release(given))[-1])
    )


def test_a_sure_number_that_such_a_sum_reads_is_acknowledged_and_the_uncertain_one_unchecked() -> (
    None
):
    own = with_failing_sums(off((AT, "actual_general"), 7, UNCERTAIN, "p1"), "actual_general")
    editions = [own if edition_id(each) == JUNE else each for each in checked(*FIVE)]
    given = replace(inputs(editions), panel=PanelNotes({"p1": ("5",)}, SHARE, AGAIN))
    rows = {
        (row.row_key, row.column): row
        for row in parquet_rows(planned(plan_release(given)))
        if row.edition_id == JUNE
    }
    acks = {(str(result.total.row), result.total.column): ack for result, ack in own.gate.covered}
    total, split = ("line=total_all_funds", "actual_general"), (AT, "actual_total")
    assert acks.keys() == {total, split}
    unsure, beside = rows[AT, "actual_general"], rows[AT, "actual_other"]
    assert (unsure.proof, unsure.ack_ids) == (
        Proof.UNCHECKED,
        ",".join(sorted(acks.values())),
    )
    assert (beside.proof, beside.ack_ids) == (Proof.ACKNOWLEDGED, acks[split])
    assert "all_funds_total" in beside.check_ids
    for at, ack in acks.items():
        assert (rows[at].proof, rows[at].ack_ids) == (Proof.ACKNOWLEDGED, ack)


def test_a_release_whose_sums_read_no_uncertain_row_does_not_name_one() -> None:
    sure = off((AT, "prior_other"), 3, Reading.REVIEWED, "r1")
    own = with_failing_sums(sure, "none")
    editions = [own if edition_id(each) == JUNE else each for each in checked(*FIVE)]
    assert len(own.gate.covered) > 0
    assert notes_of(plan_release(inputs(editions))) == notes_of(first())


def panel_release() -> ReleasePlanned:
    return planned(plan_release(held_with(PROVEN)))


def test_a_release_counts_its_panel_rows_the_kept_ones_too() -> None:
    assert first().plan.panel_rows == 0
    assert panel_release().plan.panel_rows == 1
    notes = PanelNotes({"p3": ()}, SHARE, AGAIN)
    assert (
        planned(plan_release(held_with(PROVEN, AGREED, UNCERTAIN, panel=notes))).plan.panel_rows
        == 3
    )


BROKEN = Refused((Finding(Severity.BLOCK, "panel_bad_header", "approval.tsv", "no header"),))


@pytest.mark.parametrize(
    ("approval", "page", "why"),
    [
        (None, PAGE, "there is no approval.tsv"),
        (BROKEN, PAGE, "approval.tsv is refused: no header"),
        (YES, None, "scores.md cannot be read"),
        (YES, ANOTHER, f"he approved the page {PAGE}, and scores.md is {ANOTHER}"),
        (None, None, "there is no approval.tsv"),
    ],
)
def test_a_release_with_a_panel_row_needs_his_approval_of_its_page(
    approval: Approval | Refused | None, page: Sha256 | None, why: str
) -> None:
    found = approval_problem(panel_release(), approval, page)
    message = f"the release has 1 row that the panel rule read, and {why}"
    assert found == Finding(Severity.BLOCK, "panel_not_approved", f"release:{NEXT}", message)
    assert approval_problem(first(), approval, page) is None


def test_the_approval_of_the_page_lets_the_release_go() -> None:
    assert approval_problem(panel_release(), YES, PAGE) is None
    with pytest.raises(ValueError, match="words"):
        Approval(date(2026, 12, 27), PAGE, " ")
