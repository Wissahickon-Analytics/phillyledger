from collections.abc import Iterable
from csv import DictReader
from dataclasses import replace
from functools import cache
from io import StringIO

import pyarrow.parquet as pq
from packages.datadesk.tests.core.test_release_plan import (
    CHECKS_HEADER,
    DATASET,
    NEXT,
    blob,
    blocked,
    edition_id,
    inputs,
    parquet_rows,
    planned,
    previous_of,
)
from packages.datadesk.tests.fixtures.p1 import RUNS
from pyarrow import BufferReader
from tests.test_positions_checks import parsed_document, repo
from tests.test_positions_release import WITHHELD, checked

from checkedtables.checks.engine import Outcome
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.release.encode import decode_csv
from datadesk.core.release.plan import ReleaseInputs, ReleasePlanned, plan_release
from datadesk.core.release.rows import ReleaseRow
from phillyledger.manifest import parse_manifest, vocabulary_problems

BLOCKED = "qcmr:2026-03-31:none"


@cache
def twenty() -> ReleasePlanned:
    return planned(plan_release(inputs(checked())))


def cells_of(release: ReleasePlanned) -> set[tuple[str, str, str]]:
    rows = (*parquet_rows(release), *decode_csv(blob(release, f"{DATASET}.csv")))
    return {(row.edition_id, row.row_key, row.column) for row in rows}


def next_inputs(
    editions: Iterable[CheckedEdition], rows: Iterable[ReleaseRow] | None
) -> ReleaseInputs:
    kept = (blocked(each) if edition_id(each) == BLOCKED else each for each in editions)
    return inputs(kept, previous_of(twenty(), rows), NEXT)


def test_the_plan_of_the_20_tables_holds_11704_rows_in_each_rows_file() -> None:
    manifest = parse_manifest(blob(twenty(), "manifest.json").decode())
    text = blob(twenty(), f"{DATASET}.csv").decode()
    read = list(DictReader(StringIO(text, newline="")))
    assert len(read) == len(parquet_rows(twenty())) == 11_704
    (dataset,) = manifest.datasets
    assert (dataset.id, dataset.rows) == (DATASET, 11_704)
    assert dataset.editions == tuple(run.edition for run in RUNS)
    assert vocabulary_problems(manifest, read) == ()


def test_no_file_of_the_plan_of_the_20_tables_holds_a_withheld_cell() -> None:
    assert len(WITHHELD) == 36
    assert len(cells_of(twenty())) == 11_704
    assert cells_of(twenty()) & WITHHELD == set()
    checks = pq.read_table(BufferReader(blob(twenty(), f"{DATASET}.checks.parquet")))
    assert tuple(checks.column_names) == CHECKS_HEADER
    assert checks.num_rows == 5_476
    assert set(checks.column("outcome").to_pylist()) == {Outcome.PASS.value}


def test_two_plans_of_the_20_tables_give_identical_bytes() -> None:
    apart = check_all([parsed_document(run.edition) for run in reversed(RUNS)], repo())
    first = planned(plan_release(inputs(reversed(apart))))
    assert dict(first.blobs) == dict(twenty().blobs)
    assert first.plan == twenty().plan
    a = planned(plan_release(next_inputs(checked(), None)))
    built = next_inputs(apart, reversed(decode_csv(blob(twenty(), f"{DATASET}.csv"))))
    b = planned(plan_release(replace(built, checked=tuple(reversed(built.checked)))))
    assert dict(a.blobs) == dict(b.blobs)
    assert a.plan == b.plan
    assert parquet_rows(a) == parquet_rows(twenty())
