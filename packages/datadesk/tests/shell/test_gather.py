import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

from datadesk.core.context import Refused, RepoSnapshot
from datadesk.core.fetch import INDEX_PATH
from datadesk.core.index import parse_index
from datadesk.shell.gather import CATALOG_PATH, REGISTRY_PATH, ROWS_PATH, gather_repo
from datadesk.shell.loaders.catalog import load_catalog
from datadesk.shell.loaders.registry import load_registry
from datadesk.shell.loaders.rows import load_row_schema

REPO = Path(__file__).parents[4]
ROWS_FILE = f"{ROWS_PATH}/qcmr_positions.toml"
REGISTRY_FILE = f"{REGISTRY_PATH}/departments.toml"


def checkout(root: Path) -> Path:
    for path in (CATALOG_PATH, INDEX_PATH):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / path, root / path)
    for folder in (REGISTRY_PATH, ROWS_PATH):
        shutil.copytree(REPO / folder, root / folder)
    return root


def text(path: str) -> str:
    return (REPO / path).read_text(encoding="utf-8")


def test_gather_repo_loads_the_catalog_the_index_the_registry_and_the_row_schemas(
    tmp_path: Path,
) -> None:
    repo = gather_repo(checkout(tmp_path))
    assert isinstance(repo, RepoSnapshot), repo
    registry_files = sorted((REPO / REGISTRY_PATH).rglob("*.toml"))
    assert registry_files and REPO / REGISTRY_FILE in registry_files
    texts = [(str(path.relative_to(REPO)), path.read_text("utf-8")) for path in registry_files]
    assert repo.catalog == load_catalog(text(CATALOG_PATH))
    assert repo.index == parse_index(text(INDEX_PATH))
    assert repo.registry == load_registry(texts)
    assert repo.rows == (load_row_schema("qcmr_positions", text(ROWS_FILE)),)


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        pytest.param(
            lambda root: shutil.rmtree(root / REGISTRY_PATH),
            [("registry_unreadable", REGISTRY_PATH)],
            id="no_registry_folder",
        ),
        pytest.param(
            lambda root: shutil.rmtree(root / ROWS_PATH),
            [("rowschema_unreadable", ROWS_PATH)],
            id="no_rows_folder",
        ),
        pytest.param(
            lambda root: (root / REGISTRY_FILE).write_bytes(b"\xff\n"),
            [("registry_unreadable", REGISTRY_FILE)],
            id="a_registry_file_that_is_not_utf_8",
        ),
        pytest.param(
            lambda root: (root / ROWS_FILE).write_text('table = "qcmr_cash"\n'),
            [("rowschema_wrong_table", "qcmr_positions")],
            id="a_row_schema_the_loader_refuses",
        ),
        pytest.param(
            lambda root: (root / REGISTRY_FILE).write_text("[[department]\n"),
            [("registry_not_toml", REGISTRY_FILE)],
            id="a_registry_file_the_loader_refuses",
        ),
    ],
)
def test_gather_repo_refuses_a_registry_or_row_schema_it_cannot_load(
    change: Callable[[Path], object], expected: list[tuple[str, str]], tmp_path: Path
) -> None:
    root = checkout(tmp_path)
    change(root)
    refused = gather_repo(root)
    assert isinstance(refused, Refused), refused
    assert [(finding.code, finding.subject) for finding in refused.findings] == expected


def test_gather_repo_gives_every_finding_of_the_checkout_at_once(tmp_path: Path) -> None:
    root = checkout(tmp_path)
    (root / CATALOG_PATH).write_text("[[source]\n")
    shutil.rmtree(root / ROWS_PATH)
    refused = gather_repo(root)
    assert isinstance(refused, Refused), refused
    assert [finding.code for finding in refused.findings] == [
        "catalog_not_toml",
        "rowschema_unreadable",
    ]
