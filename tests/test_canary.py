import os
import shlex
import subprocess
from collections import Counter
from csv import DictReader
from dataclasses import replace
from hashlib import sha256
from io import StringIO
from json import loads
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from packages.datadesk.tests.shell.canary import (
    CREATED,
    EDITIONS,
    RELEASE_ID,
    canary_catalog,
    fetched,
    fixture_reader,
    full_catalog,
    listed,
    parse_the_served_tables_alone,
)
from packages.datadesk.tests.shell.fakes import DictCache, DictStore
from packages.datadesk.tests.shell.test_fetch_command import Report
from pyarrow import BufferReader
from tests.test_registry_data import versions

from checkedtables.checks.engine import Outcome
from checkedtables.refs import Sha256
from checkedtables.table import Severity
from datadesk.core.catalog import SourceCatalog
from datadesk.core.release.plan import MANIFEST, POINTER_KEY, SUMS, ReleaseBlocked, ReleasePlanned
from datadesk.core.vocab import Kind, Version
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.cli import check_command, release_command
from datadesk.shell.loaders.catalog import load_catalog
from datadesk.shell.ports import Deps, PdfReader
from datadesk.shell.run_release import Released, run_release
from phillyledger.manifest import FileFormat, FileRole, WithheldEntries, parse_manifest

GOLDEN = Path(__file__).parent / "golden" / "canary_manifest.json"
HELD_PDFS = "DATADESK_HELD_PDFS"
FOLDER = f"releases/{RELEASE_ID}"
DATA_FILES = ("qcmr_positions.checks.parquet", "qcmr_positions.csv", "qcmr_positions.parquet")
EACH_EDITION = dict.fromkeys(EDITIONS, 63 * 10)
BOTH_EDITIONS = {
    "editions": EDITIONS,
    "rows": 2 * 63 * 10,
    "withheld": WithheldEntries((), ()),
    "csv rows": EACH_EDITION,
    "parquet rows": EACH_EDITION,
}


@pytest.fixture(autouse=True)
def served_tables(monkeypatch: pytest.MonkeyPatch) -> None:
    parse_the_served_tables_alone(monkeypatch)


def released(root: Path, served: list[Report], reader: PdfReader) -> Deps:
    deps = fetched(root, served, reader, canary_catalog())
    planned = release_command(deps, root, RELEASE_ID, CREATED, None)
    assert isinstance(planned, ReleasePlanned), planned
    assert run_release(deps, planned) == Released(planned.plan.manifest)
    return deps


def canary(root: Path) -> DictStore:
    public = released(root, listed(), fixture_reader(listed())).public
    assert isinstance(public, DictStore)
    return public


def manifest_bytes(public: DictStore) -> bytes:
    return public.objects[f"{FOLDER}/{MANIFEST}"]


def what_was_released(public: DictStore) -> dict[str, object]:
    manifest = parse_manifest(manifest_bytes(public).decode())
    (dataset,) = manifest.datasets
    csv = DictReader(StringIO(public.objects[f"{FOLDER}/qcmr_positions.csv"].decode()))
    parquet = pq.read_table(BufferReader(public.objects[f"{FOLDER}/qcmr_positions.parquet"]))
    return {
        "editions": dataset.editions,
        "rows": dataset.rows,
        "withheld": manifest.withheld,
        "csv rows": Counter(row["edition_id"] for row in csv),
        "parquet rows": Counter(parquet.column("edition_id").to_pylist()),
    }


def test_the_canary_runs_from_bytes_to_a_release(tmp_path: Path) -> None:
    public = canary(tmp_path)
    assert manifest_bytes(public) == GOLDEN.read_bytes()
    assert what_was_released(public) == BOTH_EDITIONS
    manifest = parse_manifest(GOLDEN.read_text(encoding="utf-8"))
    (dataset,) = manifest.datasets
    assert dataset.checks == (
        "all_funds_total",
        "civilian_plus_uniform",
        "fund_split_actual",
        "fund_split_adopted",
        "fund_split_prior",
        "variance",
    )
    assert manifest.previous is None


def test_the_canary_s_catalog_drops_only_the_withheld_records_of_editions_it_does_not_index() -> (
    None
):
    full, cut = load_catalog(full_catalog()), load_catalog(canary_catalog())
    assert isinstance(full, SourceCatalog)
    assert isinstance(cut, SourceCatalog)
    assert [record for spec in full.datasets for record in spec.withheld]
    assert not {e for spec in full.datasets for r in spec.withheld for e in r.editions} & {
        *EDITIONS
    }
    assert cut == replace(full, datasets=tuple(replace(s, withheld=()) for s in full.datasets))


def test_a_withheld_record_of_an_edition_the_index_lacks_still_blocks_every_gate(
    tmp_path: Path,
) -> None:
    deps = fetched(tmp_path, listed(), fixture_reader(listed()), full_catalog())
    checked = check_command(deps, tmp_path).checked
    assert [each.version.edition.id() for each in checked] == list(EDITIONS)
    for each in checked:
        assert not each.gate.passed
        assert {finding.code for finding in each.gate.findings} == {"unused_record"}
        assert len(each.gate.findings) == 24
        assert (each.gate.blocking, each.gate.covered) == ((), ())
    planned = release_command(deps, tmp_path, RELEASE_ID, CREATED, None)
    assert isinstance(planned, ReleaseBlocked)
    assert [finding.code for finding in planned.findings] == ["release_without_rows"]


def test_the_check_compares_the_canary_s_two_editions_at_warn(tmp_path: Path) -> None:
    deps = fetched(tmp_path, listed(), fixture_reader(listed()), canary_catalog())
    run = check_command(deps, tmp_path)
    assert [each.version.edition.id() for each in run.checked] == list(EDITIONS)
    assert all(each.gate.passed for each in run.checked)
    assert [each.dataset for each in run.series] == ["qcmr_positions"]
    (report,) = run.series
    earlier, later = EDITIONS
    compared = Counter(
        (
            each.later.edition.id(),
            each.earlier.edition.id(),
            each.subject.kind,
            each.subject.version,
            each.result.outcome,
            each.result.severity,
        )
        for each in report.comparisons
    )
    assert compared == {
        (later, earlier, Kind.ACTUAL, Version.NONE, Outcome.PASS, Severity.WARN): 189,
        (later, earlier, Kind.BUDGET, Version.ADOPTED, Outcome.PASS, Severity.WARN): 189,
    }


def test_a_release_holds_its_files_its_manifest_and_a_checksum_list(tmp_path: Path) -> None:
    public = canary(tmp_path)
    files = {key: data for key, data in public.objects.items() if key != POINTER_KEY}
    assert sorted(files) == [f"{FOLDER}/{path}" for path in (SUMS, MANIFEST, *DATA_FILES)]
    sums = files[f"{FOLDER}/{SUMS}"].decode()
    assert sums.splitlines() == [
        f"{sha256(files[f'{FOLDER}/{path}']).hexdigest()}  {path}"
        for path in (MANIFEST, *DATA_FILES)
    ]
    manifest = parse_manifest(manifest_bytes(public).decode())
    (dataset,) = manifest.datasets
    assert [(f.path, f.sha256, f.size, f.role, f.format) for f in dataset.files] == [
        (path, sha256(data).hexdigest(), len(data), role, form)
        for path, role, form in (
            (DATA_FILES[0], FileRole.CHECKS, FileFormat.PARQUET),
            (DATA_FILES[1], FileRole.ROWS, FileFormat.CSV),
            (DATA_FILES[2], FileRole.ROWS, FileFormat.PARQUET),
        )
        for data in (files[f"{FOLDER}/{path}"],)
    ]
    assert manifest.verify == "shasum -a 256 -c SHA256SUMS"
    assert loads(public.objects[POINTER_KEY]) == {
        "manifest_sha256": sha256(manifest_bytes(public)).hexdigest(),
        "release_id": RELEASE_ID,
    }


def test_the_checksum_command_accepts_the_release_and_refuses_a_changed_byte(
    tmp_path: Path,
) -> None:
    public = canary(tmp_path / "canary")
    folder = tmp_path / "reader" / FOLDER
    folder.mkdir(parents=True)
    for key, data in public.objects.items():
        if key.startswith(f"{FOLDER}/"):
            (folder / key.removeprefix(f"{FOLDER}/")).write_bytes(data)
    command = shlex.split(parse_manifest(manifest_bytes(public).decode()).verify)
    accepted = subprocess.run(command, cwd=folder, capture_output=True, text=True, check=False)
    assert accepted.returncode == 0, accepted.stdout + accepted.stderr
    changed = folder / "qcmr_positions.csv"
    data = changed.read_bytes()
    changed.write_bytes(data[:100] + bytes([data[100] ^ 1]) + data[101:])
    refused = subprocess.run(command, cwd=folder, capture_output=True, text=True, check=False)
    assert refused.returncode != 0
    assert "qcmr_positions.csv: FAILED" in refused.stdout


def held(folder: str) -> list[Report]:
    indexed = {name: version.sha256 for name, version in versions().items()}
    by_sha = {
        Sha256(sha256(path.read_bytes()).hexdigest()): path for path in Path(folder).glob("*.pdf")
    }
    served = []
    for report in listed():
        sha = indexed[report.edition.id()]
        assert sha in by_sha, f"{HELD_PDFS} holds no file of {report.edition.id()}"
        served.append(replace(report, body=by_sha[sha].read_bytes()))
    assert sorted((report.edition.id(), report.sha) for report in served) == [
        (edition, indexed[edition]) for edition in EDITIONS
    ]
    return served


def test_the_canary_on_the_two_held_reports_gives_the_same_release(tmp_path: Path) -> None:
    folder = os.environ.get(HELD_PDFS)
    if not folder:
        pytest.skip(f"set {HELD_PDFS} to a folder that holds the archived QCMR reports")
    served = held(folder)
    real = released(tmp_path / "real", served, PdfPlumberReader())
    fixtures = released(tmp_path / "fixtures", served, fixture_reader(served))
    assert isinstance(real.public, DictStore)
    assert isinstance(fixtures.public, DictStore)
    assert what_was_released(real.public) == BOTH_EDITIONS
    assert manifest_bytes(real.public) == manifest_bytes(fixtures.public)
    assert real.public.objects == fixtures.public.objects
    assert isinstance(real.cache, DictCache)
    assert len(real.cache.keys()) == len(served)
