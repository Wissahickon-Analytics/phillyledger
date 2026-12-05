import ast
import importlib
import importlib.metadata
import tomllib
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest
from hypothesis import settings
from packaging.requirements import Requirement

REPO = Path(__file__).parents[1]
ROOT_CONFTEST = REPO / "conftest.py"
DATADESK_PROJECT = REPO / "packages/datadesk/pyproject.toml"
EXPERIMENTAL = "pydantic.experimental"


def imports_experimental(node: ast.Import | ast.ImportFrom) -> bool:
    match node:
        case ast.Import(names=aliases):
            names = [alias.name for alias in aliases]
        case ast.ImportFrom(module=str(module), names=aliases, level=0):
            names = [module, *(f"{module}.{alias.name}" for alias in aliases)]
        case _:
            names = []
    return any(name == EXPERIMENTAL or name.startswith(f"{EXPERIMENTAL}.") for name in names)


def test_workspace_packages_import() -> None:
    for name in ("checkedtables", "phillyledger", "datadesk.core", "datadesk.shell"):
        importlib.import_module(name)


def test_datadesk_requires_pydantic_and_typer_with_no_upper_bound() -> None:
    project = tomllib.loads(DATADESK_PROJECT.read_text(encoding="utf-8"))["project"]
    named = {
        requirement.name: requirement for requirement in map(Requirement, project["dependencies"])
    }
    assert (named["pydantic"].marker, named["typer"].marker) == (None, None)
    assert named["typer"].specifier.contains("1000")


def test_no_module_imports_pydantic_experimental() -> None:
    found = [
        f"{path.relative_to(REPO)}:{node.lineno}"
        for path in sorted(REPO.glob("packages/*/src/**/*.py"))
        for node in ast.walk(ast.parse(path.read_bytes(), filename=str(path)))
        if isinstance(node, ast.Import | ast.ImportFrom) and imports_experimental(node)
    ]
    assert found == []


def test_no_installed_package_is_a_pydantic_plugin() -> None:
    assert list(importlib.metadata.entry_points(group="pydantic")) == []


def test_hypothesis_profile_is_derandomized() -> None:
    assert settings.get_current_profile_name() == "phillyledger"
    loaded = settings.default
    assert loaded is not None
    assert loaded.derandomize
    assert loaded.database is None
    assert loaded.deadline is None


def test_teardown_removes_only_the_hypothesis_home_setup_made(
    pytestconfig: pytest.Config, tmp_path: Path
) -> None:
    conftest = pytestconfig.pluginmanager.get_plugin(str(ROOT_CONFTEST))
    assert isinstance(conftest, ModuleType)
    conftest.pytest_unconfigure(SimpleNamespace(stash=pytest.Stash()))
    home = tmp_path / "hypothesis-home"
    home.mkdir()
    stash = pytest.Stash()
    stash[conftest.HYPOTHESIS_HOME] = home
    conftest.pytest_unconfigure(SimpleNamespace(stash=stash))
    assert not home.exists()
