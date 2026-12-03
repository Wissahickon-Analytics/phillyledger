"""The release executor: stage a planned release, verify it, publish it and move the pointer.

`run_release` is the sketch of design section 4.5. It copies the bytes `plan_release` gave and
decides nothing. The staged manifest claims the release id: it is put first, create-only, so a
second run of one id with other bytes stops there, before any public put (shape 14). The
pointer's put is the last put, under the condition the plan gives, so it comes after every
published file reads back with the plan's sha, and a slower run cannot undo a newer release.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from json import loads
from typing import assert_never

from checkedtables import refs
from datadesk.core.release.encode import decode_parquet
from datadesk.core.release.plan import (
    MANIFEST,
    POINTER_KEY,
    PointerAbsent,
    PointerAt,
    PointerMove,
    PreviousRelease,
    ReleaseFile,
    ReleasePlanned,
)
from datadesk.core.release.rows import ReleaseRow
from datadesk.shell.ports import (
    Condition,
    CreateOnly,
    Deps,
    EffectError,
    IfMatch,
    IntegrityError,
    ObjectStore,
    PreconditionFailed,
    given,
)
from datadesk.shell.run_fetch import TRIES, put_immutable, retried
from phillyledger.manifest import (
    DatasetEntry,
    FileFormat,
    FileRole,
    Manifest,
    ReleaseId,
    Sha256,
    parse_manifest,
)


@dataclass(frozen=True, slots=True)
class Released:
    """A release that the pointer now names, by its manifest."""

    manifest: Manifest


class StagingCorrupted(Exception):
    """A staged file reads back with another sha than the plan gives. The message is its key."""


def staged_key(release_id: ReleaseId, path: str) -> str:
    """Return the key in the archive bucket under which a file of a release is staged."""
    return f"releases/{release_id}/staged/{path}"


def release_key(release_id: ReleaseId, path: str) -> str:
    """Return the key in the release bucket of a file of a release folder."""
    return f"releases/{release_id}/{path}"


def run_release(deps: Deps, planned: ReleasePlanned) -> Released:
    """Stage and publish every file of a planned release, check each copy, then move the pointer.

    The files are staged in the archive bucket and published in the release bucket, the
    manifest first and then the others in the plan's order. Each published file is read back
    from the release bucket before the pointer's put. Each put and each read is tried up to
    `TRIES` times while it raises EffectError. When the pointer's put is refused and the pointer
    already holds this release's pointer bytes, the move is done, since a put whose reply was
    lost looks the same.

    Raises
    ------
    PreconditionFailed
        When a staged or published key holds other bytes, as when another run of this id
        staged its manifest first, or when the pointer is no longer what the plan read and
        holds another release. Plan again, with a new id for the first.
    StagingCorrupted
        When a staged file reads back with another sha, before any public put.
    IntegrityError
        When a published file reads back with another sha, before the pointer moves.
    ValueError
        When `deps` holds no release bucket.
    EffectError
        When an effect fails on its last try.
    """
    public = given(deps.public, "the release bucket")
    plan, blobs = planned.plan, planned.blobs
    files = _manifest_first(plan.files)
    for file in files:
        key = staged_key(plan.release_id, file.path)
        retried(partial(put_immutable, deps.store, key, blobs[file.sha256], _kit(file.sha256)))
    for file in files:
        key = staged_key(plan.release_id, file.path)
        if _sha(retried(partial(deps.store.get, key))) != file.sha256:
            raise StagingCorrupted(key)
    for file in files:
        key = release_key(plan.release_id, file.path)
        retried(partial(put_immutable, public, key, blobs[file.sha256], _kit(file.sha256)))
    for file in files:
        _checked(public, release_key(plan.release_id, file.path), file.sha256)
    _move(public, plan.pointer, blobs[plan.pointer.new_sha256])
    return Released(plan.manifest)


def load_previous_release(public: ObjectStore) -> PreviousRelease | None:
    """Read the release the pointer names, checked against what names each of its parts.

    The pointer's etag is read before and after its body, and the whole read is made again
    when the two differ, so the etag kept is that of the body read. The manifest's bytes must
    have the sha the pointer gives, and each dataset's Parquet rows file the sha the manifest
    gives. Its rows must be of that dataset, as many as the manifest's count, and of exactly
    the manifest's editions, since a file cut short can decode with fewer rows and no error.

    Returns
    -------
    PreviousRelease or None
        The release with every row of its Parquet files, or None when there is no pointer,
        before the first release.

    Raises
    ------
    IntegrityError
        When a part does not match what names it.
    EffectError
        When a read fails on its last try, or the pointer changed under each of `TRIES` reads.
    ValueError
        When the pointer or the manifest is not one that `plan_release` writes.
    """
    for _ in range(TRIES):
        etag = retried(partial(public.head, POINTER_KEY))
        if etag is None:
            return None
        body = retried(partial(public.get, POINTER_KEY))
        if retried(partial(public.head, POINTER_KEY)) == etag:
            return _previous(public, body, etag)
    raise EffectError(f"{POINTER_KEY} changed under each of {TRIES} reads")


def _manifest_first(files: Sequence[ReleaseFile]) -> tuple[ReleaseFile, ...]:
    """Order a plan's files with the manifest first, the claim on the release id."""
    return tuple(sorted(files, key=lambda file: file.path != MANIFEST))


def _move(public: ObjectStore, pointer: PointerMove, data: bytes) -> None:
    """Put the pointer's new bytes under the plan's condition.

    Raises
    ------
    PreconditionFailed
        When the condition does not hold and the pointer holds other bytes.
    """
    match pointer.precondition:
        case PointerAbsent():
            condition: Condition = CreateOnly()
        case PointerAt(etag=etag):
            condition = IfMatch(etag)
        case unhandled:
            assert_never(unhandled)
    try:
        retried(partial(public.put, pointer.key, data, condition))
    except PreconditionFailed:
        if retried(partial(public.get, pointer.key)) != data:
            raise


def _previous(public: ObjectStore, body: bytes, etag: str) -> PreviousRelease:
    """Read the release a pointer's body names, and check each part against what names it."""
    named = loads(body)
    release_id, manifest_sha = ReleaseId(named["release_id"]), Sha256(named["manifest_sha256"])
    data = _checked(public, release_key(release_id, MANIFEST), manifest_sha)
    manifest = parse_manifest(data.decode("utf-8"))
    rows = tuple(row for dataset in manifest.datasets for row in _rows(public, manifest, dataset))
    return PreviousRelease(manifest, rows, etag)


def _rows(public: ObjectStore, manifest: Manifest, dataset: DatasetEntry) -> tuple[ReleaseRow, ...]:
    """Read one dataset's rows from its Parquet file, held to the manifest's count and editions.

    Raises
    ------
    IntegrityError
        When the file's sha, its row count, its editions or a row's dataset is not the
        manifest's.
    """
    (file,) = (
        file
        for file in dataset.files
        if file.role is FileRole.ROWS and file.format is FileFormat.PARQUET
    )
    key = release_key(manifest.release_id, file.path)
    rows = decode_parquet(_checked(public, key, file.sha256))
    if len(rows) != dataset.rows:
        raise IntegrityError(f"{key} holds {len(rows)} rows, and the manifest says {dataset.rows}")
    if {row.dataset for row in rows} - {dataset.id}:
        raise IntegrityError(f"{key} holds rows of another dataset than {dataset.id}")
    if (editions := sorted({row.edition_id for row in rows})) != sorted(dataset.editions):
        raise IntegrityError(f"{key} holds the editions {editions}, not the manifest's")
    return rows


def _checked(public: ObjectStore, key: str, sha: Sha256) -> bytes:
    """Read the bytes under a key and require the sha that names them.

    Raises
    ------
    IntegrityError
        When the bytes have another sha.
    """
    data = retried(partial(public.get, key))
    if (read := _sha(data)) != sha:
        raise IntegrityError(f"{key} holds bytes of sha256 {read}, not {sha}")
    return data


def _kit(sha: Sha256) -> refs.Sha256:
    """Give a plan's sha, of the reader's `Sha256`, the kit's type, which `put_immutable` takes."""
    return refs.Sha256(sha)


def _sha(data: bytes) -> str:
    return sha256(data).hexdigest()
