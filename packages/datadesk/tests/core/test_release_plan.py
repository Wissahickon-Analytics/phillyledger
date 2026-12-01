import os
import sys
from collections.abc import Callable, Iterable
from dataclasses import replace
from datetime import UTC, datetime
from decimal import (
    Clamped,
    Context,
    DefaultContext,
    DivisionByZero,
    Inexact,
    InvalidOperation,
    Overflow,
    Rounded,
    localcontext,
)
from functools import cache
from hashlib import sha256
from json import loads
from pathlib import Path
from subprocess import PIPE, Popen

import pyarrow.parquet as pq
import pytest
from packages.datadesk.tests.core.editions import ROOT, checked_editions, repo
from pyarrow import BufferReader

from checkedtables.table import Finding, Severity
from datadesk.core.catalog import DatasetSpec
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.release import plan as release_plan
from datadesk.core.release.encode import decode_csv, decode_parquet, release_vocabulary
from datadesk.core.release.plan import (
    PointerAbsent,
    PointerAt,
    PointerMove,
    PreviousRelease,
    ReleaseBlocked,
    ReleaseInputs,
    ReleasePlanned,
    plan_release,
)
from datadesk.core.release.rows import ReleaseRow
from phillyledger.manifest import BlockedEdition, ReleaseId, Sha256, parse_manifest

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
FINANCE = "dept=phl_dept_finance"
EDUCATION = "dept=phl_dept_office_of_education"
PRIOR = ("prior_general", "prior_other", "prior_total")
CHECKS_HEADER = (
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
)
FILES = {
    "manifest.json",
    "SHA256SUMS",
    *(f"{dataset}.{end}" for dataset in (DATASET, COPY) for end in ("parquet", "csv")),
    *(f"{dataset}.checks.parquet" for dataset in (DATASET, COPY)),
}
Encoder = Callable[[list[ReleaseRow]], bytes]


def spec() -> DatasetSpec:
    return repo().catalog.dataset(DATASET)


def edition_id(edition: CheckedEdition) -> str:
    return edition.version.edition.id()


@cache
def checked(*ids: str) -> tuple[CheckedEdition, ...]:
    return checked_editions(ids)


def blocked(edition: CheckedEdition) -> CheckedEdition:
    finding = Finding(Severity.BLOCK, "planted", f"{edition.version.sha256[:8]}:p1", "planted")
    return replace(edition, gate=replace(edition.gate, findings=(finding,)))


def inputs(
    checked_editions: Iterable[CheckedEdition],
    previous: PreviousRelease | None = None,
    release_id: ReleaseId = FIRST,
    datasets: tuple[DatasetSpec, ...] | None = None,
) -> ReleaseInputs:
    return ReleaseInputs(
        checked=tuple(checked_editions),
        datasets=(spec(),) if datasets is None else datasets,
        previous=previous,
        release_id=release_id,
        created_at=CREATED,
        accepted_diff=None,
    )


def planned(outcome: object) -> ReleasePlanned:
    assert isinstance(outcome, ReleasePlanned), outcome
    return outcome


def findings(outcome: object) -> list[tuple[str, str]]:
    assert isinstance(outcome, ReleaseBlocked), outcome
    return [(finding.code, finding.message) for finding in outcome.findings]


def sha_in(message: str) -> Sha256:
    (sha,) = [word for word in message.split() if len(word) == 64]
    return Sha256(sha)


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


def rows_of(release: ReleasePlanned, edition: str) -> list[ReleaseRow]:
    return [row for row in parquet_rows(release) if row.edition_id == edition]


def cell(row: ReleaseRow) -> tuple[str, str, str]:
    return (row.edition_id, row.row_key, row.column)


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
    env = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONPATH": str(ROOT)}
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


def test_no_file_of_a_plan_holds_a_withheld_cell_and_the_checks_file_has_no_value() -> None:
    withheld = {(FY2025[3], EDUCATION, column) for column in PRIOR}
    (june,) = checked(FY2025[3])
    printed = {
        (FY2025[3], str(row.key), column.name)
        for document in june.parsed
        for table in document.tables
        for row in table.rows
        for column in table.columns
    }
    assert withheld <= printed
    cells = {cell(row) for row in parquet_rows(first())}
    cells |= {cell(row) for row in decode_csv(blob(first(), f"{DATASET}.csv"))}
    assert cells & withheld == set()
    assert (FY2025[3], EDUCATION, "actual_total") in cells
    checks = pq.read_table(BufferReader(blob(first(), f"{DATASET}.checks.parquet")))
    assert tuple(checks.column_names) == CHECKS_HEADER
    assert set(checks.column("outcome").to_pylist()) == {"pass"}
    assert checks.num_rows == sum(len(each.report.results) for each in checked(*FIVE))


def test_sha256sums_names_every_other_file_of_the_folder_with_its_sha() -> None:
    lines = blob(first(), "SHA256SUMS").decode().splitlines(keepends=True)
    others = sorted(file.path for file in first().plan.files if file.path != "SHA256SUMS")
    data = ("checks.parquet", "csv", "parquet")
    assert others == ["manifest.json", *(f"{DATASET}.{end}" for end in data)]
    assert lines == [f"{sha256(blob(first(), path)).hexdigest()}  {path}\n" for path in others]
    manifest = parse_manifest(blob(first(), "manifest.json").decode())
    assert manifest.verify == "shasum -a 256 -c SHA256SUMS"
    for file in manifest.datasets[0].files:
        assert (file.sha256, file.size) == (
            sha256(blob(first(), file.path)).hexdigest(),
            len(blob(first(), file.path)),
        )


def test_the_plan_of_a_first_release_has_no_previous_and_a_pointer_that_must_not_exist() -> None:
    plan = first().plan
    manifest_sha = sha256(blob(first(), "manifest.json")).hexdigest()
    latest = (
        '{\n  "manifest_sha256": "' + manifest_sha + '",\n  "release_id": "2026.12.01"\n}\n'
    ).encode()
    assert plan.manifest.previous is None
    assert plan.pointer == PointerMove(
        "releases/latest.json", Sha256(sha256(latest).hexdigest()), PointerAbsent()
    )
    assert first().blobs[plan.pointer.new_sha256] == latest
    assert len(plan.diff.added) == len(parquet_rows(first()))
    assert (plan.diff.removed, plan.diff.value_changed, plan.diff.key_changed) == ((), (), ())


def test_the_plan_of_a_later_release_names_the_previous_and_the_etag_it_read() -> None:
    previous = previous_of(first(), rows_of(first(), JUNE))
    later = planned(plan_release(inputs(checked(JUNE), previous, NEXT)))
    assert later.plan.manifest.previous == FIRST
    assert later.plan.pointer.precondition == PointerAt(ETAG)
    assert loads(later.blobs[later.plan.pointer.new_sha256]) == {
        "manifest_sha256": sha256(blob(later, "manifest.json")).hexdigest(),
        "release_id": "2026.12.02",
    }


def test_a_blocked_edition_keeps_its_previous_rows_and_is_absent_when_it_had_none() -> None:
    kept = [replace(row, label_printed="planted") for row in rows_of(first(), JUNE)]
    blocked_editions = (blocked(checked(JUNE)[0]), blocked(checked(FY2025[2])[0]))
    given = inputs((*blocked_editions, *checked(MARCH)), previous_of(first(), kept), NEXT)
    release = planned(plan_release(given))
    rows = parquet_rows(release)
    assert {row.edition_id for row in rows} == {MARCH, JUNE}
    assert sorted(cell(row) for row in rows if row.edition_id == JUNE) == sorted(
        cell(row) for row in kept
    )
    assert {row.label_printed for row in rows if row.edition_id == JUNE} == {"planted"}
    assert release.plan.withheld.editions == (
        BlockedEdition(DATASET, FY2025[2]),
        BlockedEdition(DATASET, JUNE),
    )
    assert release.plan.manifest.withheld == release.plan.withheld


def test_a_previous_edition_that_is_not_checked_keeps_its_rows_and_its_mark_is_decided_again() -> (
    None
):
    stale = [
        replace(row, is_canonical=True) for row in parquet_rows(first()) if row.edition_id != JUNE
    ]
    release = planned(plan_release(inputs(checked(JUNE), previous_of(first(), stale), NEXT)))
    rows = {cell(row): row for row in parquet_rows(release)}
    assert {edition for edition, _, _ in rows} == set(FIVE)
    assert [rows[(edition, FINANCE, "prior_total")].is_canonical for edition in FY2026] == [
        False,
        False,
        False,
        True,
    ]
    assert rows[(FY2025[3], FINANCE, "actual_total")].is_canonical


def changed_previous(field: str, text: str) -> PreviousRelease:
    edited = [
        replace(row, **{field: text}) if cell(row) == (JUNE, FINANCE, "actual_total") else row
        for row in rows_of(first(), JUNE)
    ]
    return previous_of(first(), edited)


@pytest.mark.parametrize(
    ("field", "text", "listed"),
    [
        pytest.param("row_key", "dept=phl_dept_planted", "key_changed", id="key"),
        pytest.param("entity_id", "phl_dept_planted", "entity_changed", id="entity"),
    ],
)
def test_a_key_or_entity_change_blocks_until_the_diff_s_sha_is_accepted(
    field: str, text: str, listed: str
) -> None:
    unaccepted = inputs(checked(JUNE), changed_previous(field, text), NEXT)
    [(code, message)] = findings(plan_release(unaccepted))
    assert code == "diff_not_accepted"
    accepted = planned(plan_release(replace(unaccepted, accepted_diff=sha_in(message))))
    assert accepted.plan.diff.sha == sha_in(message)
    changes = getattr(accepted.plan.diff, listed)
    assert len(changes) == {"key_changed": 2, "entity_changed": 1}[listed]
    blocked = plan_release(unaccepted)
    assert isinstance(blocked, ReleaseBlocked)
    assert blocked.diff == accepted.plan.diff
    wrong = replace(unaccepted, accepted_diff=Sha256("0" * 64))
    assert [code for code, _ in findings(plan_release(wrong))] == ["accepted_diff_differs"]


def test_an_accepted_diff_that_is_not_the_diff_s_sha_blocks_with_nothing_to_accept() -> None:
    nothing = replace(inputs(checked(JUNE)), accepted_diff=Sha256("0" * 64))
    [(code, message)] = findings(plan_release(nothing))
    assert code == "accepted_diff_differs"
    assert "0" * 64 in message


def test_a_value_change_and_an_added_edition_never_block() -> None:
    rows = rows_of(first(), JUNE)
    raised = [replace(row, value=row.value + 1) if row.value is not None else row for row in rows]
    given = inputs(checked(FY2025[2], JUNE), previous_of(first(), raised), NEXT)
    release = planned(plan_release(given))
    assert len(release.plan.diff.value_changed) == len(rows)
    assert {change.key.edition_id for change in release.plan.diff.added} == {FY2025[2]}


def test_a_kept_row_of_a_withheld_cell_is_not_written_and_its_removal_needs_acceptance() -> None:
    rows = rows_of(first(), FY2025[3])
    (finance,) = [row for row in rows if (row.row_key, row.column) == (FINANCE, "prior_total")]
    education = "phl_dept_office_of_education"
    printed = replace(finance, row_key=f"dept={education}", entity_id=education)
    assert cell(printed) not in {cell(row) for row in rows}
    previous = previous_of(first(), [*rows, printed])
    unaccepted = inputs([blocked(checked(FY2025[3])[0])], previous, NEXT)
    [(code, message)] = findings(plan_release(unaccepted))
    assert code == "diff_not_accepted"
    release = planned(plan_release(replace(unaccepted, accepted_diff=sha_in(message))))
    assert cell(printed) not in {cell(row) for row in parquet_rows(release)}
    assert [change.key.column for change in release.plan.diff.key_changed] == ["prior_total"]


def test_a_release_id_the_previous_release_holds_blocks() -> None:
    again = inputs(checked(JUNE), previous_of(first()), FIRST)
    assert [code for code, _ in findings(plan_release(again))] == ["release_id_taken"]


def test_a_dataset_with_no_rows_is_absent_and_its_blocked_edition_is_withheld() -> None:
    (june,), (march,) = checked(JUNE), checked(MARCH)
    copy = replace(march, dataset=COPY)
    given = inputs([june, blocked(copy)], datasets=(spec(), replace(spec(), id=COPY)))
    release = planned(plan_release(given))
    manifest = parse_manifest(blob(release, "manifest.json").decode())
    assert [dataset.id for dataset in manifest.datasets] == [DATASET]
    assert {file.path for file in release.plan.files} == {
        "manifest.json",
        "SHA256SUMS",
        *(f"{DATASET}.{end}" for end in ("parquet", "csv", "checks.parquet")),
    }
    assert manifest.withheld.editions == (BlockedEdition(COPY, MARCH),)
    assert {cells.dataset for cells in manifest.withheld.cells} == {DATASET, COPY}
    assert manifest == release.plan.manifest


def test_a_release_with_no_row_in_any_dataset_blocks() -> None:
    outcome = plan_release(inputs([blocked(checked(JUNE)[0])]))
    assert [code for code, _ in findings(outcome)] == ["release_without_rows"]


def test_release_inputs_refuse_an_edition_of_a_dataset_they_do_not_describe() -> None:
    (june,) = checked(JUNE)
    with pytest.raises(ValueError, match=COPY):
        inputs([replace(june, dataset=COPY)])
    with pytest.raises(ValueError, match="twice"):
        inputs([june, june])


def last_line_cut(encode: Encoder, rows: list[ReleaseRow]) -> bytes:
    data = encode(rows)
    return data[: data.rindex(b"\n", 0, -1) + 1]


def last_row_dropped(encode: Encoder, rows: list[ReleaseRow]) -> bytes:
    return encode(rows[:-1])


@pytest.mark.parametrize(
    ("encoder", "short"),
    [
        pytest.param("encode_csv", last_line_cut, id="csv_cut_short"),
        pytest.param("encode_parquet", last_row_dropped, id="parquet_of_other_rows"),
    ],
)
def test_plan_release_raises_when_a_rows_file_is_not_its_rows(
    encoder: str,
    short: Callable[[Encoder, list[ReleaseRow]], bytes],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real = getattr(release_plan, encoder)
    monkeypatch.setattr(release_plan, encoder, lambda rows: short(real, list(rows)))
    with pytest.raises(ValueError, match=f"the {encoder.removeprefix('encode_')} file"):
        plan_release(inputs(checked(JUNE)))


def test_plan_release_raises_when_the_manifest_s_vocabulary_lacks_a_word(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    full = release_vocabulary()
    kinds = {name: line for name, line in full.kind.items() if name != "derived"}
    lacking = replace(full, kind=type(full.kind)(kinds))
    monkeypatch.setattr(release_plan, "release_vocabulary", lambda: lacking)
    with pytest.raises(ValueError, match="kind 'derived'"):
        plan_release(inputs(checked(JUNE)))


def hostile() -> Context:
    traps = [Clamped, DivisionByZero, Inexact, InvalidOperation, Overflow, Rounded]
    return Context(prec=3, Emin=-2, Emax=3, capitals=0, clamp=1, traps=traps)


def test_the_caller_s_decimal_context_changes_no_byte_and_no_diff_sha() -> None:
    rows = rows_of(first(), JUNE)
    raised = [
        replace(row, value=row.value * 3 + 1) if row.value is not None else row for row in rows
    ]
    given = inputs(checked(MARCH, JUNE), previous_of(first(), raised), NEXT)
    expected = planned(plan_release(given))
    assert expected.plan.diff.value_changed
    accepted = replace(given, accepted_diff=expected.plan.diff.sha)
    with localcontext(hostile()):
        local = planned(plan_release(accepted))
        shas = [local.plan.diff.sha]
    saved = (
        DefaultContext.prec,
        DefaultContext.capitals,
        DefaultContext.clamp,
        dict(DefaultContext.traps),
    )
    DefaultContext.prec, DefaultContext.capitals, DefaultContext.clamp = 3, 0, 1
    DefaultContext.traps.update({Inexact: True, Rounded: True, Clamped: True})
    try:
        default = planned(plan_release(accepted))
        shas.append(default.plan.diff.sha)
    finally:
        DefaultContext.prec, DefaultContext.capitals, DefaultContext.clamp = saved[:3]
        DefaultContext.traps.update(saved[3])
    assert dict(local.blobs) == dict(default.blobs) == dict(expected.blobs)
    assert shas == [expected.plan.diff.sha] * 2
