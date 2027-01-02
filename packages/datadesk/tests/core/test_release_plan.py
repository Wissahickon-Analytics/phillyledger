import os
import sys
from collections.abc import Iterable
from dataclasses import replace
from datetime import UTC, datetime
from functools import cache
from json import loads
from pathlib import Path
from subprocess import PIPE, Popen

import pyarrow.parquet as pq
from packages.datadesk.tests.core.editions import ROOT, checked_editions, repo
from pyarrow import BufferReader

from checkedtables.table import Finding, Severity
from datadesk.core.catalog import DatasetSpec
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.records import EditionNote
from datadesk.core.release.encode import decode_csv, decode_parquet
from datadesk.core.release.plan import (
    PanelNotes,
    PreviousRelease,
    ReleaseInputs,
    ReleasePlanned,
    plan_release,
)
from datadesk.core.release.rows import ReleaseRow
from phillyledger.manifest import ReleaseId, parse_manifest

DATASET = "qcmr_positions"
COPY = "qcmr_positions_copy"
CREATED = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
FIRST, NEXT = ReleaseId("2026.12.01"), ReleaseId("2026.12.02")
ETAG = '"5d41402abc4b2a76b9719d911017c592"'
FY2025 = tuple(
    f"qcmr:{end}:none" for end in ("2024-09-30", "2024-12-31", "2025-03-31", "2025-06-30")
)
FY2026 = tuple(
    f"qcmr:{end}:none" for end in ("2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30")
)
MARCH, JUNE = FY2026[2], FY2026[3]
FIVE = (FY2025[3], *FY2026)
FILES = {
    "manifest.json",
    "SHA256SUMS",
    *(f"{dataset}.{end}" for dataset in (DATASET, COPY) for end in ("parquet", "csv")),
    *(f"{dataset}.checks.parquet" for dataset in (DATASET, COPY)),
}


def spec() -> DatasetSpec:
    return repo().catalog.dataset(DATASET)


def edition_id(edition: CheckedEdition) -> str:
    return edition.version.edition.id()


@cache
def checked(*ids: str) -> tuple[CheckedEdition, ...]:
    return checked_editions(ids)


def blocked(edition: CheckedEdition) -> CheckedEdition:
    sha = edition.version.sha256
    finding = Finding(Severity.BLOCK, "planted", f"{sha[:8]}:p1", "planted", None, sha)
    return replace(edition, gate=replace(edition.gate, findings=(finding,)))


def inputs(
    checked_editions: Iterable[CheckedEdition],
    previous: PreviousRelease | None = None,
    release_id: ReleaseId = FIRST,
    datasets: tuple[DatasetSpec, ...] | None = None,
    notes: tuple[EditionNote, ...] = (),
    panel: PanelNotes | None = None,
) -> ReleaseInputs:
    return ReleaseInputs(
        checked=tuple(checked_editions),
        notes=notes,
        datasets=(spec(),) if datasets is None else datasets,
        previous=previous,
        release_id=release_id,
        created_at=CREATED,
        accepted_diff=None,
        panel=panel,
    )


def planned(outcome: object) -> ReleasePlanned:
    assert isinstance(outcome, ReleasePlanned), outcome
    return outcome


def blob(release: ReleasePlanned, path: str) -> bytes:
    (sha,) = [file.sha256 for file in release.plan.files if file.path == path]
    return release.blobs[sha]


def parquet_rows(release: ReleasePlanned, dataset: str = DATASET) -> tuple[ReleaseRow, ...]:
    return decode_parquet(blob(release, f"{dataset}.parquet"))


def previous_of(
    release: ReleasePlanned, rows: Iterable[ReleaseRow] | None = None
) -> PreviousRelease:
    held = parquet_rows(release) if rows is None else tuple(rows)
    manifest = parse_manifest(blob(release, "manifest.json").decode())
    return PreviousRelease(manifest, tuple(held), ETAG)


@cache
def first() -> ReleasePlanned:
    return planned(plan_release(inputs(checked(*FIVE))))


def with_copy(positions: Iterable[CheckedEdition]) -> tuple[CheckedEdition, ...]:
    held = tuple(positions)
    copies = tuple(replace(e, dataset=COPY) for e in held if edition_id(e) in (MARCH, JUNE))
    return (*held, *copies)


def two_datasets(
    positions: Iterable[CheckedEdition], previous: PreviousRelease | None
) -> ReleaseInputs:
    edited = (blocked(e) if edition_id(e) == MARCH else e for e in with_copy(positions))
    release_id = FIRST if previous is None else NEXT
    return inputs(edited, previous, release_id, (spec(), replace(spec(), id=COPY)))


def built_apart(previous: PreviousRelease | None) -> ReleaseInputs:
    built = two_datasets(checked_editions(reversed(FIVE)), previous)
    return replace(
        built, checked=tuple(reversed(built.checked)), datasets=tuple(reversed(built.datasets))
    )


def first_inputs_a() -> ReleaseInputs:
    return two_datasets(checked(*FIVE), None)


def first_inputs_b() -> ReleaseInputs:
    return built_apart(None)


def next_inputs_a() -> ReleaseInputs:
    return two_datasets(checked(*FIVE), previous_of(first()))


def next_inputs_b() -> ReleaseInputs:
    rows = reversed(decode_csv(blob(first(), f"{DATASET}.csv")))
    return built_apart(previous_of(first(), rows))


def digests(release: ReleasePlanned) -> dict[str, str]:
    files = {file.path: str(file.sha256) for file in release.plan.files}
    return {**files, "latest.json": str(release.plan.pointer.new_sha256)}


def under_hash_seed(seed: str, folder: Path) -> Popen[str]:
    child = (
        "from json import dumps\n"
        "from packages.datadesk.tests.core.test_release_plan import (\n"
        "    digests, first_inputs_a, next_inputs_a\n"
        ")\n"
        "from datadesk.core.release.plan import plan_release\n"
        "print(dumps([digests(plan_release(f())) for f in (first_inputs_a, next_inputs_a)]))\n"
    )
    paths = os.pathsep.join(filter(None, (str(ROOT), os.environ.get("PYTHONPATH"))))
    env = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONPATH": paths}
    command = [sys.executable, "-c", child]
    return Popen(command, cwd=folder, env=env, stdout=PIPE, stderr=PIPE, text=True)


def test_release_bytes_are_deterministic(tmp_path: Path) -> None:
    children = {seed: under_hash_seed(seed, tmp_path) for seed in ("1", "2")}
    pairs = {"first": (first_inputs_a, first_inputs_b), "next": (next_inputs_a, next_inputs_b)}
    releases = []
    for name, (inputs_a, inputs_b) in pairs.items():
        a = planned(plan_release(inputs_a()))
        b = planned(plan_release(inputs_b()))
        assert {file.path for file in a.plan.files} == FILES
        for path in sorted(FILES):
            assert blob(a, path) == blob(b, path), f"{name} {path}"
        assert dict(a.blobs) == dict(b.blobs)
        assert a.plan == b.plan
        releases.append(digests(a))
    for seed, child in children.items():
        out, err = child.communicate(timeout=600)
        assert child.returncode == 0, err
        assert loads(out) == releases, f"PYTHONHASHSEED={seed}"


def test_a_dataset_s_rows_file_holds_the_places_its_spec_gives() -> None:
    wider = replace(spec(), value_places=7)
    release = planned(plan_release(inputs(checked(*FIVE), datasets=(wider,))))
    held = pq.read_schema(BufferReader(blob(release, f"{DATASET}.parquet")))
    assert str(held.field("value").type) == "decimal128(38, 7)"
    assert parquet_rows(release) == parquet_rows(first())
    assert blob(release, f"{DATASET}.csv") == blob(first(), f"{DATASET}.csv")
