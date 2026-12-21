import tomllib
from pathlib import Path

import pytest
from packages.datadesk.tests.shell.canary import (
    EDITIONS,
    RELEASE_ID,
    TABLE_HEADER,
    WITHHELD,
    canary_catalog,
    fetched,
    fixture_reader,
    full_catalog,
    listed,
)
from packages.datadesk.tests.shell.fakes import DictStore

from datadesk.core.release.plan import POINTER_KEY
from datadesk.shell import cli
from datadesk.shell.cli import main
from datadesk.shell.ports import Condition, Deps, EffectError

ACCESS_KEY = "access-key-PLANTED"
SECRET = "secret-key-PLANTED"
ARCHIVE = {
    "DATADESK_R2_ENDPOINT_URL": "http://store.invalid:9000",
    "DATADESK_R2_ACCESS_KEY_ID": ACCESS_KEY,
    "DATADESK_R2_SECRET_ACCESS_KEY": SECRET,
    "DATADESK_R2_ARCHIVE_BUCKET": "archive",
}
RELEASE = {**ARCHIVE, "DATADESK_R2_RELEASE_BUCKET": "releases"}
DATASET = "dataset]]\n"
DATASETS = ("qcmr_cash", "qcmr_obligations", "qcmr_personal_services", "qcmr_positions")
# A record for each dataset that full_catalog() leaves with none, of an edition the canary lacks.
UNUSED = {
    "qcmr_obligations": ("dept=phl_dept_police", "prior_actual"),
    "qcmr_personal_services": ("line=total_general_fund|metric=positions", "actual_fy1"),
}


def canary(root: Path, catalog: str) -> Deps:
    return fetched(root, listed(), fixture_reader(listed()), catalog)


def commanded(
    monkeypatch: pytest.MonkeyPatch, root: Path, deps: Deps, environ: dict[str, str]
) -> None:
    monkeypatch.setattr(cli, "s3_store", lambda settings: deps.store)
    monkeypatch.setattr(cli, "release_store", lambda settings: deps.public)
    monkeypatch.setattr(cli, "PdfPlumberReader", lambda: deps.pdf)
    for name in RELEASE:
        monkeypatch.delenv(name, raising=False)
    for name, value in environ.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(root)


def withheld_in_every_dataset() -> str:
    blocks: list[str] = []
    for block in full_catalog().split(TABLE_HEADER):
        blocks.append(block)
        if block.startswith(DATASET):
            dataset = tomllib.loads(block.removeprefix(DATASET))["id"]
            if dataset in UNUSED:
                row, column = UNUSED[dataset]
                blocks.append(
                    f'{WITHHELD}rows = ["{row}"]\ncolumns = ["{column}"]\n'
                    f'editions = ["qcmr:2010-06-30:none"]\nreason = "The canary lacks it."\n'
                )
    return TABLE_HEADER.join(blocks)


def gate_lines(out: str) -> list[str]:
    return [line.partition(" results")[0] for line in out.splitlines() if " gate " in line]


def test_check_exits_1_when_a_gate_does_not_pass_and_0_when_all_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    commanded(monkeypatch, tmp_path / "a", canary(tmp_path / "a", canary_catalog()), ARCHIVE)
    assert main(["check"]) == 0
    out, err = capsys.readouterr()
    assert gate_lines(out) == [
        f"{dataset} {edition} gate passed:" for dataset in DATASETS for edition in EDITIONS
    ]
    assert err == ""
    commanded(monkeypatch, tmp_path / "b", canary(tmp_path / "b", full_catalog()), ARCHIVE)
    assert main(["check"]) == 1
    out, _ = capsys.readouterr()
    blocked = ("qcmr_cash", "qcmr_positions")
    assert gate_lines(out) == [
        f"{dataset} {edition} gate {'blocked' if dataset in blocked else 'passed'}:"
        for dataset in DATASETS
        for edition in EDITIONS
    ]
    assert "unused_record" in out


def test_release_without_publish_puts_no_object_in_either_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    deps = canary(tmp_path, canary_catalog())
    assert isinstance(deps.store, DictStore)
    assert isinstance(deps.public, DictStore)
    fetched_puts = list(deps.store.puts)
    commanded(monkeypatch, tmp_path, deps, RELEASE)
    assert main(["release", RELEASE_ID]) == 0
    assert deps.store.puts == fetched_puts
    assert deps.public.puts == []
    out, err = capsys.readouterr()
    assert out.splitlines()[0] == f"release {RELEASE_ID}, previous none"
    assert out.splitlines()[-1] == "not published: run again with --publish"
    assert err == ""


def test_release_with_publish_moves_the_pointer_and_a_rerun_of_its_id_is_blocked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    deps = canary(tmp_path, canary_catalog())
    assert isinstance(deps.public, DictStore)
    commanded(monkeypatch, tmp_path, deps, RELEASE)
    assert main(["release", RELEASE_ID, "--publish"]) == 0
    out, _ = capsys.readouterr()
    assert out.splitlines()[-1] == f"released {RELEASE_ID}: the pointer names it"
    pointer, puts = deps.public.objects[POINTER_KEY], len(deps.public.puts)
    assert main(["release", RELEASE_ID, "--publish"]) == 1
    out, _ = capsys.readouterr()
    assert "release_id_taken" in out
    assert (deps.public.objects[POINTER_KEY], len(deps.public.puts)) == (pointer, puts)


def test_a_blocked_release_exits_1_and_puts_no_object(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    deps = canary(tmp_path, withheld_in_every_dataset())
    assert isinstance(deps.public, DictStore)
    commanded(monkeypatch, tmp_path, deps, RELEASE)
    assert main(["release", RELEASE_ID, "--publish"]) == 1
    out, _ = capsys.readouterr()
    assert out.splitlines()[:2] == [
        "release blocked",
        f"block release_without_rows release:{RELEASE_ID}: no dataset has a row to release",
    ]
    assert deps.public.puts == []


def test_check_needs_no_release_bucket_and_release_names_it_when_it_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    commanded(monkeypatch, tmp_path, canary(tmp_path, canary_catalog()), ARCHIVE)
    assert main(["check"]) == 0
    capsys.readouterr()
    assert main(["release", RELEASE_ID]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert err == "datadesk: set DATADESK_R2_RELEASE_BUCKET in the environment\n"


class EchoingStore(DictStore):
    def __init__(self, error: type[Exception], method: str) -> None:
        super().__init__()
        self.error = error
        self.method = method

    def echo(self, method: str) -> None:
        if method == self.method:
            raise self.error(f"no key {ACCESS_KEY} with secret {SECRET}")

    def put(self, key: str, data: bytes, condition: Condition) -> str:
        self.echo("put")
        return super().put(key, data, condition)

    def head(self, key: str) -> str | None:
        self.echo("head")
        return super().head(key)

    def get(self, key: str) -> bytes:
        self.echo("get")
        return super().get(key)


@pytest.mark.parametrize("error", [EffectError, RuntimeError])
@pytest.mark.parametrize(
    ("argv", "echoing", "method"),
    [
        pytest.param(["check"], "store", "get", id="check"),
        pytest.param(["release", RELEASE_ID], "public", "head", id="release"),
        pytest.param(["release", RELEASE_ID, "--publish"], "public", "put", id="publish"),
        pytest.param(["release", ACCESS_KEY + SECRET], "public", "head", id="release_id"),
        pytest.param(
            ["release", RELEASE_ID, "--accept-diff", ACCESS_KEY + SECRET],
            "public",
            "head",
            id="accept_diff",
        ),
    ],
)
def test_no_line_either_command_prints_holds_a_key(
    argv: list[str],
    echoing: str,
    method: str,
    error: type[Exception],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    deps = canary(tmp_path, canary_catalog())
    stores = {"store": deps.store, "public": deps.public, echoing: EchoingStore(error, method)}
    held = Deps(None, stores["store"], deps.pdf, deps.cache, stores["public"], None)
    commanded(monkeypatch, tmp_path, held, RELEASE)
    assert main(argv) == 1
    out, err = capsys.readouterr()
    assert "$DATADESK_R2_ACCESS_KEY_ID" in err
    assert "$DATADESK_R2_SECRET_ACCESS_KEY" in err
    assert not [key for key in (ACCESS_KEY, SECRET) if key in out + err]
