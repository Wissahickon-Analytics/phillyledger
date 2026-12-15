"""Read the checkout's files once, and hand their text to the loaders."""

from pathlib import Path
from typing import assert_never

from checkedtables.table import Finding, Severity
from datadesk.core.catalog import SourceCatalog
from datadesk.core.context import Refused, RepoSnapshot
from datadesk.core.domain import ArchiveIndex
from datadesk.core.fetch import INDEX_PATH
from datadesk.core.index import parse_index
from datadesk.core.records import AcksFile, RepoRecords
from datadesk.core.registry.model import Registry
from datadesk.core.rowschemas import RowSchemaSource
from datadesk.core.tables.catalog import TABLES
from datadesk.shell.loaders.acks import load_acks
from datadesk.shell.loaders.catalog import load_catalog
from datadesk.shell.loaders.records import load_records
from datadesk.shell.loaders.registry import load_registry
from datadesk.shell.loaders.rows import load_row_schema

CATALOG_PATH = "packages/datadesk/src/datadesk/data/catalog.toml"
REGISTRY_PATH = "packages/datadesk/src/datadesk/data/registry"
ROWS_PATH = "packages/datadesk/src/datadesk/data/rows"
RECORDS_PATH = "packages/datadesk/src/datadesk/data/records"
ACKS_PATH = "packages/datadesk/src/datadesk/data/acks"


def gather_repo(root: Path) -> RepoSnapshot | Refused:
    """Read the catalog, the index, the registry, the row schemas, the records and the acks.

    The registry is every ``.toml`` file under `REGISTRY_PATH`, in path order, the row schemas
    are the ``<table>.toml`` files of `ROWS_PATH`, each named by its table, and the records and
    the acknowledgments are every ``.toml`` file under `RECORDS_PATH` and `ACKS_PATH`, in path
    order, held to the index. When the index cannot be read, they are held to an empty index, so
    their own problems still show.

    Returns
    -------
    RepoSnapshot or Refused
        The snapshot, or every problem of the checkout as a BLOCK finding: catalog_unreadable,
        index_unreadable, registry_unreadable, rowschema_unreadable, records_unreadable or
        acks_unreadable for a file that cannot be read or is not UTF-8, and for a registry,
        rows, records or acks folder that is not there; each finding of `load_catalog`,
        `load_registry`, `load_row_schema`, `load_records` and `load_acks`; and
        index_unreadable for an index that `parse_index` refuses.
    """
    catalog = _catalog(root)
    index = _index(root)
    registry = _registry(root)
    rows = _rows(root)
    records = _records(root, index)
    acks = _acks(root, index)
    match catalog, index, registry, rows, records, acks:
        case SourceCatalog(), ArchiveIndex(), Registry(), tuple(), RepoRecords(), tuple():
            return RepoSnapshot(catalog, index, registry, rows, records, acks)
        case (
            (Refused(), _, _, _, _, _)
            | (_, Refused(), _, _, _, _)
            | (_, _, Refused(), _, _, _)
            | (_, _, _, Refused(), _, _)
            | (_, _, _, _, Refused(), _)
            | (_, _, _, _, _, Refused())
        ):
            parts = (catalog, index, registry, rows, records, acks)
            refused = (part for part in parts if isinstance(part, Refused))
            return Refused(tuple(finding for part in refused for finding in part.findings))
        case unhandled:
            assert_never(unhandled)


def _catalog(root: Path) -> SourceCatalog | Refused:
    match _read(root, CATALOG_PATH, "catalog_unreadable"):
        case str() as text:
            pass
        case Finding() as finding:
            return Refused((finding,))
        case unhandled:
            assert_never(unhandled)
    match load_catalog(text):
        case SourceCatalog() | Refused() as loaded:
            return loaded
        case unhandled:
            assert_never(unhandled)


def _index(root: Path) -> ArchiveIndex | Refused:
    match _read(root, INDEX_PATH, "index_unreadable"):
        case str() as text:
            try:
                return parse_index(text)
            except (KeyError, TypeError, ValueError) as error:
                return Refused((_unreadable("index_unreadable", INDEX_PATH, error),))
        case Finding() as finding:
            return Refused((finding,))
        case unhandled:
            assert_never(unhandled)


def _registry(root: Path) -> Registry | Refused:
    match _texts(root, REGISTRY_PATH, "**/*.toml", "registry_unreadable"):
        case tuple() as texts:
            pass
        case Refused() as refused:
            return refused
        case unhandled:
            assert_never(unhandled)
    match load_registry(texts):
        case Registry() | Refused() as loaded:
            return loaded
        case unhandled:
            assert_never(unhandled)


def _records(root: Path, index: ArchiveIndex | Refused) -> RepoRecords | Refused:
    """Load the records files, held to the index, or to no index when it cannot be read.

    They are held to the tables of `TABLES`, each of which names the dataset it feeds.
    """
    match _texts(root, RECORDS_PATH, "**/*.toml", "records_unreadable"):
        case tuple() as texts:
            pass
        case Refused() as refused:
            return refused
        case unhandled:
            assert_never(unhandled)
    tables = frozenset(table.name for table in TABLES)
    match load_records(texts, _held(index), tables):
        case RepoRecords() | Refused() as loaded:
            return loaded
        case unhandled:
            assert_never(unhandled)


def _acks(root: Path, index: ArchiveIndex | Refused) -> tuple[AcksFile, ...] | Refused:
    """Load the acknowledgments files, held to the index, or to no index when it is refused."""
    match _texts(root, ACKS_PATH, "**/*.toml", "acks_unreadable"):
        case tuple() as texts:
            pass
        case Refused() as refused:
            return refused
        case unhandled:
            assert_never(unhandled)
    match load_acks(texts, _held(index)):
        case tuple() | Refused() as loaded:
            return loaded
        case unhandled:
            assert_never(unhandled)


def _held(index: ArchiveIndex | Refused) -> ArchiveIndex:
    """Return the index that records are held to, which is empty when the index is refused."""
    match index:
        case ArchiveIndex():
            return index
        case Refused():
            return ArchiveIndex(())
        case unhandled:
            assert_never(unhandled)


def _rows(root: Path) -> tuple[RowSchemaSource, ...] | Refused:
    """Load each row schema file under the name of its table, or refuse every file that fails."""
    match _texts(root, ROWS_PATH, "*.toml", "rowschema_unreadable"):
        case tuple() as texts:
            pass
        case Refused() as refused:
            return refused
        case unhandled:
            assert_never(unhandled)
    sources: list[RowSchemaSource] = []
    findings: list[Finding] = []
    for path, text in texts:
        match load_row_schema(Path(path).stem, text):
            case RowSchemaSource() as source:
                sources.append(source)
            case Refused() as refused:
                findings += refused.findings
            case unhandled:
                assert_never(unhandled)
    return Refused(tuple(findings)) if findings else tuple(sources)


def _texts(
    root: Path, folder: str, pattern: str, code: str
) -> tuple[tuple[str, str], ...] | Refused:
    """Read each file of a checkout folder that `pattern` matches, as its path and its text.

    The paths are relative to `root`, in order. A folder that is not there is one finding, and
    so is each file that cannot be read.
    """
    if not (root / folder).is_dir():
        return Refused((Finding(Severity.BLOCK, code, folder, "no such folder"),))
    paths = sorted(str(path.relative_to(root)) for path in (root / folder).glob(pattern))
    texts: list[tuple[str, str]] = []
    findings: list[Finding] = []
    for path in paths:
        match _read(root, path, code):
            case str() as text:
                texts.append((path, text))
            case Finding() as finding:
                findings.append(finding)
            case unhandled:
                assert_never(unhandled)
    return Refused(tuple(findings)) if findings else tuple(texts)


def _read(root: Path, path: str, code: str) -> str | Finding:
    try:
        return (root / path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return _unreadable(code, path, error)


def _unreadable(code: str, path: str, error: Exception) -> Finding:
    return Finding(Severity.BLOCK, code, path, f"{type(error).__name__}: {error}")
