from datetime import UTC, datetime
from decimal import Decimal

from packages.datadesk.tests.core.editions import checked_editions, repo

from checkedtables.table import Finding, Severity
from datadesk.core.release.diff import ReleaseKey, RowChange, RowDiff, RowState
from datadesk.core.release.plan import ReleaseBlocked, ReleaseInputs, ReleasePlanned, plan_release
from datadesk.shell.report import render_plan
from phillyledger.manifest import ReleaseId

DATASET = "qcmr_positions"
EDITION = "qcmr:2026-06-30:none"
KEY = ReleaseKey("qcmr_positions", EDITION, "qcmr_positions", "", "dept=phl_dept_a", "actual_total")


def test_a_blocked_plan_s_report_shows_each_key_and_entity_that_changed() -> None:
    moved = RowChange(KEY, RowState(Decimal("5"), "phl_dept_a"), RowState(Decimal("5"), "b"))
    gone = RowChange(KEY, RowState(Decimal("3.50"), None), None)
    added = RowChange(KEY, None, RowState(Decimal("1"), "phl_dept_a"))
    diff = RowDiff((added,), (), (), (moved,), (gone,))
    finding = Finding(Severity.BLOCK, "diff_not_accepted", "release:2026.12.02", "accept it")
    where = f"qcmr_positions {EDITION} qcmr_positions  dept=phl_dept_a actual_total"
    assert render_plan(ReleaseBlocked((finding,), diff)).splitlines() == [
        "release blocked",
        "block diff_not_accepted release:2026.12.02: accept it",
        f"diff {diff.sha}: added 1, removed 0, value changed 0, entity changed 1, key changed 1",
        f"key changed {where}: 3.50 entity none -> no row",
        f"entity changed {where}: 5 entity phl_dept_a -> 5 entity b",
    ]


def test_a_first_release_s_report_prints_counts_and_no_added_row() -> None:
    created = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
    inputs = ReleaseInputs(
        checked_editions([EDITION]),
        (),
        (repo().catalog.dataset(DATASET),),
        None,
        ReleaseId("2026.12.01"),
        created,
        None,
    )
    planned = plan_release(inputs)
    assert isinstance(planned, ReleasePlanned)
    plan = planned.plan
    lines = render_plan(planned).splitlines()
    (dataset,) = plan.manifest.datasets
    assert lines == [
        "release 2026.12.01, previous none",
        *(f"file {f.path}: {f.size} bytes, sha256 {f.sha256}" for f in plan.files),
        f"dataset qcmr_positions: 1 editions, {dataset.rows} rows, 6 checks",
        *(f"note qcmr_positions: {note}" for note in repo().catalog.dataset(DATASET).notes),
        *(
            f"withheld qcmr_positions {', '.join(c.rows)} in {', '.join(c.columns)} of "
            f"{len(c.editions)} editions: {c.reason}"
            for c in plan.withheld.cells
        ),
        f"diff {plan.diff.sha}: added {dataset.rows}, removed 0, value changed 0, "
        "entity changed 0, key changed 0",
        f"pointer releases/latest.json to sha256 {plan.pointer.new_sha256}, which must not exist",
    ]
    assert dataset.rows == len(plan.diff.added) > 500
