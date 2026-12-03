"""The release manifest: what a release holds, the words its rows use, and how to check its files.

A release folder holds `manifest.json` beside its data files. The manifest names each dataset
with its editions and files, the cells and editions the release withholds, and the vocabulary:
each member of the six lists that a release row's description draws on, with its definition.
`render_manifest` writes it as JSON with its keys sorted at every level, and `parse_manifest`
reads that text back into an equal `Manifest`. `vocabulary_problems` names each word of a
release file that the manifest does not define. The module imports the standard library alone,
since the reader installs without the kit (design section 12.5).
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from json import dumps, loads
from re import compile
from types import MappingProxyType
from typing import Self

FORMAT = "phillyledger-release"
FORMAT_VERSION = 1
_SHA256 = compile(r"[0-9a-f]{64}")
_RELEASE_ID = compile(r"([0-9]{4})\.([0-9]{2})\.([0-9]{2})(\.[1-9][0-9]*)?")
_UTC = "+00:00"

Terms = MappingProxyType[str, str]


class Sha256(str):
    """The sha256 of a file's bytes, as the 64 lowercase hex characters `hexdigest()` writes.

    The reader may not import the kit, so this is the kit's rule written again. A `Sha256`
    equals its text, and the constructor is the one builder that checks the rule.

    Raises
    ------
    ValueError
        When the value is not a `str` of 64 lowercase hex characters.
    """

    __slots__ = ()

    def __new__(cls, text: str) -> Self:
        """Build the hash from the 64 characters the check matched."""
        checked = _SHA256.fullmatch(text) if isinstance(text, str) else None
        if checked is None:
            raise ValueError(f"sha256 {text!r} is not 64 lowercase hex characters")
        return super().__new__(cls, checked.group())

    def __repr__(self) -> str:
        """Return the expression that rebuilds this hash, such as ``Sha256('7c4a...')``."""
        return f"Sha256({super().__repr__()})"


class ReleaseId(str):
    """The name of one release, part of the key of every file it holds (shape 13).

    It is a day as ``YYYY.MM.DD``, with an optional ``.N`` where N is a whole number from 1
    with no leading zero, as "2026.11.30" or "2026.11.30.2". So one name has one spelling.

    Raises
    ------
    ValueError
        When the value is not a `str` of that form, or its date is no day of the calendar.
    """

    __slots__ = ()

    def __new__(cls, text: str) -> Self:
        """Build the name from the text the check matched."""
        checked = _RELEASE_ID.fullmatch(text) if isinstance(text, str) else None
        if checked is None:
            raise ValueError(f"release id {text!r} is not YYYY.MM.DD with an optional .N")
        try:
            date(int(checked[1]), int(checked[2]), int(checked[3]))
        except ValueError:
            raise ValueError(f"release id {text!r} names no day") from None
        return super().__new__(cls, checked.group())

    def __repr__(self) -> str:
        """Return the expression that rebuilds this name, such as ``ReleaseId('2026.11.30')``."""
        return f"ReleaseId({super().__repr__()})"


class FileRole(StrEnum):
    """What a dataset's file holds.

    Attributes
    ----------
    ROWS
        One line for each release row of the dataset.
    CHECKS
        One line for each result of the checks the dataset's editions ran.
    """

    ROWS = "rows"
    CHECKS = "checks"


class FileFormat(StrEnum):
    """How a dataset's file is written."""

    PARQUET = "parquet"
    CSV = "csv"


@dataclass(frozen=True, slots=True)
class FileEntry:
    """One file of a dataset, by its path in the release folder and the sha of its bytes.

    Attributes
    ----------
    path : str
        The file's path from the release folder, as "qcmr_positions.parquet".
    size : int
        The file's length in bytes.

    Raises
    ------
    ValueError
        For an empty path or a negative size.
    """

    path: str
    sha256: Sha256
    size: int
    role: FileRole
    format: FileFormat

    def __post_init__(self) -> None:
        """Refuse an empty path and a negative size."""
        if not self.path or self.size < 0:
            raise ValueError(f"file {self.path!r} needs a path and a size of 0 or more")


@dataclass(frozen=True, slots=True)
class DatasetEntry:
    """One dataset of a release.

    Attributes
    ----------
    editions : tuple[str, ...]
        The editions its rows come from, each as "qcmr:2024-06-30:none".
    rows : int
        How many release rows each of its rows files holds.
    vintage : str
        How its canonical rows were chosen, as "all_vintages".
    checks : tuple[str, ...]
        The ids of the checks its report holds.
    notes : tuple[str, ...]
        Lines a reader should know before using the rows.

    Raises
    ------
    ValueError
        For a negative count of rows.
    """

    id: str
    editions: tuple[str, ...]
    rows: int
    vintage: str
    checks: tuple[str, ...]
    notes: tuple[str, ...]
    files: tuple[FileEntry, ...]

    def __post_init__(self) -> None:
        """Refuse a negative count of rows."""
        if self.rows < 0:
            raise ValueError(f"dataset {self.id} has {self.rows} rows")


@dataclass(frozen=True, slots=True)
class Vocabulary:
    """Each word a release row's description may hold, with its definition, by list.

    Each field maps a member of one list to its one-line definition. `kind` holds the kinds of
    a release row, `derived` among them, and `dim` the names a row's `dims` may hold.

    Raises
    ------
    ValueError
        When a member or a definition is empty.
    """

    kind: Terms
    version: Terms
    window: Terms
    quantity: Terms
    how: Terms
    dim: Terms

    def __post_init__(self) -> None:
        """Refuse an empty member or definition."""
        for name, terms in _lists(self):
            if not all(member and line for member, line in terms.items()):
                raise ValueError(f"vocabulary {name} has an empty member or definition")


@dataclass(frozen=True, slots=True)
class BlockedEdition:
    """An edition whose gate did not pass, so the release writes none of its new rows."""

    dataset: str
    edition: str


@dataclass(frozen=True, slots=True)
class WithheldCells:
    """Cells a dataset parses and checks and never writes, with the reason (decision 23).

    Attributes
    ----------
    rows : tuple[str, ...]
        The row keys, as "dept=phl_dept_commerce".
    editions : tuple[str, ...]
        The editions, each as "qcmr:2023-09-30:none".
    """

    dataset: str
    rows: tuple[str, ...]
    columns: tuple[str, ...]
    editions: tuple[str, ...]
    reason: str


@dataclass(frozen=True, slots=True)
class WithheldEntries:
    """What a release does not write: each blocked edition and each record of withheld cells."""

    editions: tuple[BlockedEdition, ...]
    cells: tuple[WithheldCells, ...]


@dataclass(frozen=True, slots=True)
class Manifest:
    """What one release holds and how a reader checks it.

    Attributes
    ----------
    format, format_version
        `FORMAT` and `FORMAT_VERSION`, the one format this module reads.
    created_at : datetime
        When the release was planned, in UTC.
    previous : ReleaseId or None
        The release this one follows. None for the first.
    verify : str
        The command that checks every file of the release folder against its sha.

    Raises
    ------
    ValueError
        For another format or version, a `created_at` that is not in UTC, two datasets with
        one id, or two files with one path.
    """

    format: str
    format_version: int
    release_id: ReleaseId
    created_at: datetime
    previous: ReleaseId | None
    datasets: tuple[DatasetEntry, ...]
    vocabulary: Vocabulary
    withheld: WithheldEntries
    verify: str

    def __post_init__(self) -> None:
        """Refuse another format, a time not in UTC, and an id or a path given twice."""
        if (self.format, self.format_version) != (FORMAT, FORMAT_VERSION):
            raise ValueError(f"format {self.format} {self.format_version} is not read here")
        if self.created_at.utcoffset() != timedelta(0):
            raise ValueError(f"created_at {self.created_at} is not in UTC")
        ids = [dataset.id for dataset in self.datasets]
        paths = [file.path for dataset in self.datasets for file in dataset.files]
        if len(set(ids)) < len(ids) or len(set(paths)) < len(paths):
            raise ValueError("a dataset id or a file path is given twice")


@dataclass(frozen=True, slots=True, order=True)
class VocabularyProblem:
    """A word that a release row holds and the manifest's vocabulary does not define.

    Attributes
    ----------
    vocabulary : str
        The list the word belongs to: kind, version, window, quantity, how or dim.
    value : str
        The word, "" for a row with no kind, version or window.
    """

    vocabulary: str
    value: str


def render_manifest(m: Manifest) -> str:
    """Write a manifest as JSON, two spaces to a level, keys sorted at every level, then a newline.

    `created_at` is written as ISO 8601 in UTC with a final "Z", as "2026-11-30T12:00:00Z".
    """
    tree = {
        "format": m.format,
        "format_version": m.format_version,
        "release_id": m.release_id,
        "created_at": m.created_at.isoformat().removesuffix(_UTC) + "Z",
        "previous": m.previous,
        "datasets": [_dataset_json(dataset) for dataset in m.datasets],
        "vocabulary": {name: dict(terms) for name, terms in _lists(m.vocabulary)},
        "withheld": {
            "editions": [{"dataset": e.dataset, "edition": e.edition} for e in m.withheld.editions],
            "cells": [_cells_json(cells) for cells in m.withheld.cells],
        },
        "verify": m.verify,
    }
    return dumps(tree, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def parse_manifest(text: str) -> Manifest:
    """Read the text `render_manifest` writes back into the manifest it was written from.

    Every object must hold exactly its keys, each once, a count must be a whole number of 0
    or more, and `created_at` must be written as `render_manifest` writes it.

    Raises
    ------
    ValueError
        When the text is not JSON, or a value is missing, of the wrong type, or breaks a rule
        of the type it builds. The message names where.
    """
    fields = _object(loads(text, object_pairs_hook=_unique), _MANIFEST, "manifest")
    stamp = _text(fields["created_at"], "created_at")
    created_at = datetime.fromisoformat(stamp)
    if created_at.isoformat().removesuffix(_UTC) + "Z" != stamp:
        raise ValueError(f"created_at {stamp!r} is not ISO 8601 in UTC with a final Z")
    previous = fields["previous"]
    vocabulary = _object(fields["vocabulary"], _LISTS, "vocabulary")
    withheld = _object(fields["withheld"], ("editions", "cells"), "withheld")
    return Manifest(
        format=_text(fields["format"], "format"),
        format_version=_count(fields["format_version"], "format_version"),
        release_id=ReleaseId(_text(fields["release_id"], "release_id")),
        created_at=created_at,
        previous=None if previous is None else ReleaseId(_text(previous, "previous")),
        datasets=tuple(
            _dataset(item, f"datasets[{n}]") for n, item in _items(fields["datasets"], "datasets")
        ),
        vocabulary=Vocabulary(**{name: _terms(vocabulary[name], name) for name in _LISTS}),
        withheld=WithheldEntries(
            editions=tuple(
                BlockedEdition(**_texts_of(item, ("dataset", "edition"), f"editions[{n}]"))
                for n, item in _items(withheld["editions"], "withheld.editions")
            ),
            cells=tuple(
                _withheld(item, f"cells[{n}]") for n, item in _items(withheld["cells"], "cells")
            ),
        ),
        verify=_text(fields["verify"], "verify"),
    )


def vocabulary_problems(
    manifest: Manifest, rows: Iterable[Mapping[str, str | None]]
) -> tuple[VocabularyProblem, ...]:
    """Name each word of the rows' descriptions that the manifest's vocabulary does not define.

    A row is read as a reader reads it from a release file: a field's name to its text. A row's
    `kind`, `version` and `window` must each be a member, and its `quantity` and `how` a member
    or empty. Each part of its `dims`, as "fund=phl_fund_general|residency=all", must start with
    a member of `dim`, and an empty `dims` holds none. An empty text and None are alike.

    Returns
    -------
    tuple[VocabularyProblem, ...]
        Each word and its list once, sorted. Empty when the manifest defines every word.
    """
    words = manifest.vocabulary
    found: set[VocabularyProblem] = set()
    for row in rows:
        stated = {"kind": words.kind, "version": words.version, "window": words.window}
        for name, terms in stated.items():
            if (value := row.get(name) or "") not in terms:
                found.add(VocabularyProblem(name, value))
        for name, terms in (("quantity", words.quantity), ("how", words.how)):
            if (value := row.get(name)) and value not in terms:
                found.add(VocabularyProblem(name, value))
        for part in filter(None, (row.get("dims") or "").split("|")):
            if (name := part.partition("=")[0]) not in words.dim:
                found.add(VocabularyProblem("dim", name))
    return tuple(sorted(found))


_MANIFEST = (
    "format",
    "format_version",
    "release_id",
    "created_at",
    "previous",
    "datasets",
    "vocabulary",
    "withheld",
    "verify",
)
_DATASET = ("id", "editions", "rows", "vintage", "checks", "notes", "files")
_FILE = ("path", "sha256", "size", "role", "format")
_CELLS = ("dataset", "rows", "columns", "editions", "reason")
_LISTS = ("kind", "version", "window", "quantity", "how", "dim")


def _lists(vocabulary: Vocabulary) -> tuple[tuple[str, Terms], ...]:
    """Return each list of a vocabulary under its name, in the order of `_LISTS`."""
    return tuple((name, getattr(vocabulary, name)) for name in _LISTS)


def _dataset_json(dataset: DatasetEntry) -> dict[str, object]:
    files = [
        {"path": f.path, "sha256": f.sha256, "size": f.size, "role": f.role, "format": f.format}
        for f in dataset.files
    ]
    return {
        "id": dataset.id,
        "editions": list(dataset.editions),
        "rows": dataset.rows,
        "vintage": dataset.vintage,
        "checks": list(dataset.checks),
        "notes": list(dataset.notes),
        "files": files,
    }


def _cells_json(cells: WithheldCells) -> dict[str, object]:
    return {
        "dataset": cells.dataset,
        "rows": list(cells.rows),
        "columns": list(cells.columns),
        "editions": list(cells.editions),
        "reason": cells.reason,
    }


def _dataset(value: object, where: str) -> DatasetEntry:
    fields = _object(value, _DATASET, where)
    return DatasetEntry(
        id=_text(fields["id"], f"{where}.id"),
        editions=_texts(fields["editions"], f"{where}.editions"),
        rows=_count(fields["rows"], f"{where}.rows"),
        vintage=_text(fields["vintage"], f"{where}.vintage"),
        checks=_texts(fields["checks"], f"{where}.checks"),
        notes=_texts(fields["notes"], f"{where}.notes"),
        files=tuple(
            _file(item, f"{where}.files[{n}]")
            for n, item in _items(fields["files"], f"{where}.files")
        ),
    )


def _file(value: object, where: str) -> FileEntry:
    fields = _object(value, _FILE, where)
    return FileEntry(
        path=_text(fields["path"], f"{where}.path"),
        sha256=Sha256(_text(fields["sha256"], f"{where}.sha256")),
        size=_count(fields["size"], f"{where}.size"),
        role=FileRole(_text(fields["role"], f"{where}.role")),
        format=FileFormat(_text(fields["format"], f"{where}.format")),
    )


def _withheld(value: object, where: str) -> WithheldCells:
    fields = _object(value, _CELLS, where)
    return WithheldCells(
        dataset=_text(fields["dataset"], f"{where}.dataset"),
        rows=_texts(fields["rows"], f"{where}.rows"),
        columns=_texts(fields["columns"], f"{where}.columns"),
        editions=_texts(fields["editions"], f"{where}.editions"),
        reason=_text(fields["reason"], f"{where}.reason"),
    )


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Build a JSON object, refusing a key given twice, which `json` would keep the last of."""
    keys = [key for key, _ in pairs]
    if len(set(keys)) < len(keys):
        raise ValueError(f"an object gives a key twice: {sorted(keys)}")
    return dict(pairs)


def _object(value: object, keys: tuple[str, ...], where: str) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{where} is not an object with the keys {', '.join(sorted(keys))}")
    return value


def _items(value: object, where: str) -> Iterable[tuple[int, object]]:
    if not isinstance(value, list):
        raise ValueError(f"{where} is not a list")
    return enumerate(value)


def _text(value: object, where: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{where} is not text")
    return value


def _texts(value: object, where: str) -> tuple[str, ...]:
    return tuple(_text(item, f"{where}[{n}]") for n, item in _items(value, where))


def _texts_of(value: object, keys: tuple[str, ...], where: str) -> dict[str, str]:
    fields = _object(value, keys, where)
    return {key: _text(fields[key], f"{where}.{key}") for key in keys}


def _count(value: object, where: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{where} is not a whole number of 0 or more")
    return value


def _terms(value: object, where: str) -> Terms:
    if not isinstance(value, dict):
        raise ValueError(f"vocabulary {where} is not an object")
    return MappingProxyType(_texts_of(value, tuple(value), f"vocabulary {where}"))
