from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from functools import cache
from hashlib import sha256
from json import dumps

import pytest
from packages.datadesk.tests.core.editions import checked_editions, repo
from packages.datadesk.tests.core.test_release_plan import FILES, FIVE, checked, two_datasets
from packages.datadesk.tests.shell.fakes import (
    DictCache,
    DictStore,
    FakePdf,
    FlakyStore,
    LostReplyStore,
)

from datadesk.core.release.encode import decode_parquet, encode_parquet
from datadesk.core.release.plan import (
    MANIFEST,
    POINTER_KEY,
    PreviousRelease,
    ReleaseInputs,
    ReleasePlanned,
    plan_release,
)
from datadesk.shell.ports import (
    Condition,
    Deps,
    EffectError,
    IntegrityError,
    ObjectStore,
    PreconditionFailed,
)
from datadesk.shell.run_release import (
    Released,
    StagingCorrupted,
    load_previous_release,
    run_release,
)
from phillyledger.manifest import Manifest, ReleaseId, parse_manifest, render_manifest

EDITION = "qcmr:2026-06-30:none"
CREATED = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 1, 13, 0, tzinfo=UTC)
FIRST_ID = "2026.12.01"


def planned(
    release_id: str, created_at: datetime = CREATED, previous: PreviousRelease | None = None
) -> ReleasePlanned:
    inputs = ReleaseInputs(
        checked_editions([EDITION]),
        (),
        repo().catalog.datasets,
        previous,
        ReleaseId(release_id),
        created_at,
        None,
    )
    outcome = plan_release(inputs)
    assert isinstance(outcome, ReleasePlanned), outcome
    return outcome


@cache
def first() -> ReleasePlanned:
    return planned(FIRST_ID)


def deps(store: ObjectStore, public: ObjectStore | None) -> Deps:
    return Deps(None, store, FakePdf({}), DictCache(), public, None)


def pointer(release: ReleasePlanned) -> bytes:
    return release.blobs[release.plan.pointer.new_sha256]


def holds(public: DictStore, release: ReleasePlanned) -> bool:
    folder = f"releases/{release.plan.release_id}"
    files = {f"{folder}/{file.path}": release.blobs[file.sha256] for file in release.plan.files}
    held = {key: data for key, data in public.objects.items() if key.startswith(f"{folder}/")}
    return held == files


def published() -> DictStore:
    public = DictStore()
    run_release(deps(DictStore(), public), first())
    return public


def test_a_slower_writer_cannot_move_the_pointer_back() -> None:
    store, public = DictStore(), published()
    previous = load_previous_release(public)
    faster = planned("2026.12.02", previous=previous)
    slower = planned("2026.12.03", previous=previous)
    run_release(deps(store, public), faster)
    with pytest.raises(PreconditionFailed, match=POINTER_KEY):
        run_release(deps(store, public), slower)
    assert public.objects[POINTER_KEY] == pointer(faster)
    assert holds(public, faster)
    after = load_previous_release(public)
    assert after is not None
    assert after.manifest == faster.plan.manifest


class RacedPointer(FlakyStore):
    def __init__(self, inner: DictStore, race: Callable[[], object]) -> None:
        super().__init__(inner, 1, POINTER_KEY)
        self.race = race

    def put(self, key: str, data: bytes, condition: Condition) -> str:
        if self.fails(key):
            self.race()
            raise EffectError(f"planted failure for {key}")
        return self.inner.put(key, data, condition)


def test_a_slower_writer_cannot_move_the_pointer_back_on_a_retry() -> None:
    store, public = DictStore(), published()
    previous = load_previous_release(public)
    faster = planned("2026.12.02", previous=previous)
    slower = planned("2026.12.03", previous=previous)
    raced = RacedPointer(public, lambda: run_release(deps(store, public), faster))
    with pytest.raises(PreconditionFailed, match=POINTER_KEY):
        run_release(deps(store, raced), slower)
    assert public.objects[POINTER_KEY] == pointer(faster)
    assert holds(public, faster)


def test_two_writers_of_one_release_id_never_mix_their_files() -> None:
    store, public = DictStore(), DictStore()
    one, other = first(), planned(FIRST_ID, LATER)
    assert one.plan.manifest.created_at != other.plan.manifest.created_at
    run_release(deps(store, public), one)
    staged, puts, objects = len(store.puts), list(public.puts), dict(public.objects)
    with pytest.raises(PreconditionFailed, match=f"releases/{FIRST_ID}/staged/{MANIFEST}"):
        run_release(deps(store, public), other)
    assert store.puts[staged:] == [f"releases/{FIRST_ID}/staged/{MANIFEST}"]
    assert (public.puts, public.objects) == (puts, objects)
    assert holds(public, one)
    assert public.objects[POINTER_KEY] == pointer(one)


def test_a_put_whose_reply_is_lost_is_tried_again_and_the_release_completes_once() -> None:
    store, public = FlakyStore(DictStore(), 1), LostReplyStore(DictStore(), 1)
    assert run_release(deps(store, public), first()) == Released(first().plan.manifest)
    assert isinstance(public.inner, DictStore)
    assert holds(public.inner, first())
    assert public.inner.objects[POINTER_KEY] == pointer(first())
    assert public.inner.puts.count(f"releases/{FIRST_ID}/{MANIFEST}") == 2


def test_a_lost_reply_on_the_pointer_counts_as_done_and_another_pointer_stands() -> None:
    public = LostReplyStore(DictStore(), 1, POINTER_KEY)
    assert run_release(deps(DictStore(), public), first()) == Released(first().plan.manifest)
    assert isinstance(public.inner, DictStore)
    assert public.inner.objects[POINTER_KEY] == pointer(first())
    other = DictStore({POINTER_KEY: b'{"release_id": "2026.11.30"}\n'})
    with pytest.raises(PreconditionFailed, match=POINTER_KEY):
        run_release(deps(DictStore(), other), first())
    assert other.objects[POINTER_KEY] == b'{"release_id": "2026.11.30"}\n'


class CorruptingStore(DictStore):
    def get(self, key: str) -> bytes:
        return super().get(key) + b"\n"


def test_a_staged_file_that_reads_back_changed_stops_the_release_before_any_public_put() -> None:
    public = DictStore()
    with pytest.raises(StagingCorrupted, match=f"releases/{FIRST_ID}/staged/{MANIFEST}"):
        run_release(deps(CorruptingStore(), public), first())
    assert public.puts == []


def test_run_release_refuses_deps_without_the_release_bucket() -> None:
    with pytest.raises(ValueError, match="the release bucket"):
        run_release(deps(DictStore(), None), first())


def test_load_previous_release_of_an_empty_bucket_is_none() -> None:
    assert load_previous_release(DictStore()) is None


def test_load_previous_release_reads_the_release_the_pointer_names_with_its_etag() -> None:
    public = published()
    previous = load_previous_release(public)
    assert previous is not None
    assert previous.manifest == first().plan.manifest
    assert previous.pointer_etag == public.head(POINTER_KEY)
    assert len(previous.rows) == first().plan.manifest.datasets[0].rows


class MovingPointer(DictStore):
    def __init__(self, objects: dict[str, bytes], then: bytes) -> None:
        super().__init__(objects)
        self.then: bytes | None = then

    def get(self, key: str) -> bytes:
        data = super().get(key)
        if key == POINTER_KEY and self.then is not None:
            self.objects[key], self.then = self.then, None
        return data


def test_load_previous_release_reads_again_when_the_pointer_s_etag_changed_under_it() -> None:
    public = published()
    second = planned("2026.12.02", previous=load_previous_release(public))
    run_release(deps(DictStore(), public), second)
    moving = MovingPointer({**public.objects, POINTER_KEY: pointer(first())}, pointer(second))
    previous = load_previous_release(moving)
    assert previous is not None
    assert previous.manifest == second.plan.manifest
    assert previous.pointer_etag == public.head(POINTER_KEY)


def renamed(public: DictStore, manifest: Manifest) -> None:
    text = render_manifest(manifest).encode()
    public.objects[f"releases/{FIRST_ID}/{MANIFEST}"] = text
    named = {"manifest_sha256": sha256(text).hexdigest(), "release_id": FIRST_ID}
    public.objects[POINTER_KEY] = (dumps(named, indent=2, sort_keys=True) + "\n").encode()


@pytest.mark.parametrize(
    ("part", "refused"),
    [
        pytest.param("manifest", f"{MANIFEST} holds bytes of sha256", id="manifest"),
        pytest.param("rows_file", "parquet holds bytes of sha256", id="rows_file"),
        pytest.param("row_count", "rows, and the manifest says", id="row_count"),
        pytest.param("editions", "editions", id="editions"),
    ],
)
def test_load_previous_release_refuses_a_part_that_does_not_match_what_names_it(
    part: str, refused: str
) -> None:
    public = published()
    folder = f"releases/{FIRST_ID}"
    manifest = parse_manifest(public.objects[f"{folder}/{MANIFEST}"].decode())
    (dataset,) = manifest.datasets
    match part:
        case "manifest":
            later = render_manifest(replace(manifest, created_at=LATER)).encode()
            public.objects[f"{folder}/{MANIFEST}"] = later
        case "rows_file":
            key = f"{folder}/qcmr_positions.parquet"
            first_row, *rest = decode_parquet(public.objects[key])
            assert first_row.value is not None
            changed = replace(first_row, value=first_row.value + 1)
            public.objects[key] = encode_parquet([changed, *rest])
        case "row_count":
            renamed(public, replace(manifest, datasets=(replace(dataset, rows=dataset.rows - 1),)))
        case "editions":
            editions = (*dataset.editions, "qcmr:2026-09-30:none")
            renamed(public, replace(manifest, datasets=(replace(dataset, editions=editions),)))
    with pytest.raises(IntegrityError, match=refused):
        load_previous_release(public)


class ChangedByteStore(DictStore):
    def __init__(self, objects: dict[str, bytes], changed: str) -> None:
        super().__init__(objects)
        self.changed = changed

    def get(self, key: str) -> bytes:
        data = super().get(key)
        if key != self.changed:
            return data
        return bytes([data[0] ^ 1]) + data[1:]


@cache
def of_two_datasets(later: bool) -> ReleasePlanned:
    previous = load_previous_release(published()) if later else None
    outcome = plan_release(two_datasets(checked(*FIVE), previous))
    assert isinstance(outcome, ReleasePlanned), outcome
    assert {file.path for file in outcome.plan.files} == FILES
    return outcome


@pytest.mark.parametrize("later", [False, True], ids=["first_release", "later_release"])
@pytest.mark.parametrize("path", sorted(FILES))
def test_a_published_file_that_reads_back_short_stops_before_the_pointer_moves(
    path: str, later: bool
) -> None:
    objects = published().objects if later else {}
    before = objects.get(POINTER_KEY)
    release = of_two_datasets(later)
    key = f"releases/{release.plan.release_id}/{path}"
    public = ChangedByteStore(objects, key)
    with pytest.raises(IntegrityError, match=key):
        run_release(deps(DictStore(), public), release)
    assert public.objects.get(POINTER_KEY) == before


class RecordingStore(DictStore):
    def __init__(self) -> None:
        super().__init__()
        self.calls: list[tuple[str, str]] = []

    def put(self, key: str, data: bytes, condition: Condition) -> str:
        self.calls.append(("put", key))
        return super().put(key, data, condition)

    def get(self, key: str) -> bytes:
        self.calls.append(("get", key))
        return super().get(key)


def test_the_pointer_moves_after_every_public_file() -> None:
    public, release = RecordingStore(), of_two_datasets(False)
    run_release(deps(DictStore(), public), release)
    calls = public.calls
    assert calls[-1] == ("put", POINTER_KEY)
    assert calls.count(("put", POINTER_KEY)) == 1
    for file in release.plan.files:
        key = f"releases/{release.plan.release_id}/{file.path}"
        put = calls.index(("put", key))
        assert ("get", key) in calls[put + 1 : -1], key
