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
)
from packages.datadesk.tests.shell.fakes import DictCache, DictStore
from packages.datadesk.tests.shell.test_fetch_command import Report
from pyarrow import BufferReader
from tests.test_registry_data import versions

from checkedtables.checks.engine import Outcome
from checkedtables.refs import Sha256
from checkedtables.table import Severity
from datadesk.core.catalog import SourceCatalog
from datadesk.core.release.plan import MANIFEST, POINTER_KEY, SUMS, ReleasePlanned
from datadesk.core.vocab import Kind, Version
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.cli import check_command, release_command
from datadesk.shell.loaders.catalog import load_catalog
from datadesk.shell.ports import Deps, PdfReader
from datadesk.shell.run_release import Released, run_release
from phillyledger.manifest import (
    BlockedEdition,
    FileFormat,
    FileRole,
    WithheldEntries,
    parse_manifest,
)

GOLDEN = Path(__file__).parent / "golden" / "canary_manifest.json"
HELD_PDFS = "DATADESK_HELD_PDFS"
FOLDER = f"releases/{RELEASE_ID}"
P1, CASH, O2, O3 = (
    "qcmr_positions",
    "qcmr_cash",
    "qcmr_obligations",
    "qcmr_personal_services",
)
DATASETS = tuple(sorted((P1, CASH, O2, O3)))
DATA_FILES = tuple(
    f"{dataset}.{end}" for dataset in DATASETS for end in ("checks.parquet", "csv", "parquet")
)
# The rows of FY2026 Q3 and Q4: 63 departments of Table P-1 in ten columns; 91 lines of Table
# O-2 in the nine columns of its third quarter and the six of its year-end form; the 183 metric
# rows of Table O-3, three for each of its 61 blocks, in its eleven in-year columns and its eight
# year-end ones; and the 664 rows of the four cash tables in each.
EACH_EDITION = {
    P1: (63 * 10, 63 * 10),
    CASH: (664, 664),
    O2: (91 * 9, 91 * 6),
    O3: (183 * 11, 183 * 8),
}
BOTH_EDITIONS = {
    dataset: {
        "editions": EDITIONS,
        "rows": sum(rows),
        "csv rows": dict(zip(EDITIONS, rows, strict=True)),
        "parquet rows": dict(zip(EDITIONS, rows, strict=True)),
    }
    for dataset, rows in EACH_EDITION.items()
}
CHECKS = {
    CASH: (
        "classes_add_up",
        "closing_balance_adds_up",
        "closing_is_general",
        "disbursements_add_up",
        "estimate_adds_total_and_accruals",
        "funds_add_up",
        "lines_add_up",
        "months_add_to_total",
        "opens_at_last_close",
        "receipts_add_up",
    ),
    O2: (
        "components_add_up",
        "departments_add_up",
        "projection_vs_adopted",
        "projection_vs_target",
        "ytd_variance",
    ),
    O3: (
        "departments_add_up",
        "parent_is_sub_blocks",
        "projection_vs_adopted",
        "projection_vs_target",
        "ytd_variance",
    ),
    P1: (
        "all_funds_total",
        "civilian_plus_uniform",
        "fund_split_actual",
        "fund_split_adopted",
        "fund_split_prior",
        "variance",
    ),
}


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


def what_was_released(public: DictStore) -> dict[str, dict[str, object]]:
    manifest = parse_manifest(manifest_bytes(public).decode())
    assert manifest.withheld == WithheldEntries((), ())
    released: dict[str, dict[str, object]] = {}
    for dataset in manifest.datasets:
        csv = DictReader(StringIO(public.objects[f"{FOLDER}/{dataset.id}.csv"].decode()))
        parquet = pq.read_table(BufferReader(public.objects[f"{FOLDER}/{dataset.id}.parquet"]))
        released[dataset.id] = {
            "editions": dataset.editions,
            "rows": dataset.rows,
            "csv rows": Counter(row["edition_id"] for row in csv),
            "parquet rows": Counter(parquet.column("edition_id").to_pylist()),
        }
    return released


def test_the_canary_runs_from_bytes_to_a_release(tmp_path: Path) -> None:
    public = canary(tmp_path)
    assert manifest_bytes(public) == GOLDEN.read_bytes()
    assert what_was_released(public) == BOTH_EDITIONS
    manifest = parse_manifest(GOLDEN.read_text(encoding="utf-8"))
    assert {dataset.id: dataset.checks for dataset in manifest.datasets} == CHECKS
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


def test_a_withheld_record_of_an_edition_the_index_lacks_blocks_every_gate_of_its_dataset(
    tmp_path: Path,
) -> None:
    deps = fetched(tmp_path, listed(), fixture_reader(listed()), full_catalog())
    checked = check_command(deps, tmp_path).checked
    assert [(each.dataset, each.version.edition.id()) for each in checked] == [
        (dataset, edition) for dataset in DATASETS for edition in EDITIONS
    ]
    unused = {P1: 24, CASH: 1}
    for each in checked:
        assert each.gate.passed is (each.dataset not in unused), each.dataset
        assert [finding.code for finding in each.gate.findings] == ["unused_record"] * unused.get(
            each.dataset, 0
        )
        assert (each.gate.blocking, each.gate.covered) == ((), ())
    planned = release_command(deps, tmp_path, RELEASE_ID, CREATED, None)
    assert isinstance(planned, ReleasePlanned)
    assert planned.plan.withheld.editions == tuple(
        BlockedEdition(dataset, edition) for dataset in sorted(unused) for edition in EDITIONS
    )
    assert [dataset.id for dataset in planned.plan.manifest.datasets] == [O2, O3]


def test_the_check_compares_the_canary_s_two_editions_at_warn(tmp_path: Path) -> None:
    deps = fetched(tmp_path, listed(), fixture_reader(listed()), canary_catalog())
    run = check_command(deps, tmp_path)
    assert [(each.dataset, each.version.edition.id()) for each in run.checked] == [
        (dataset, edition) for dataset in DATASETS for edition in EDITIONS
    ]
    assert all(each.gate.passed for each in run.checked)
    assert [each.dataset for each in run.series] == list(DATASETS)
    earlier, later = EDITIONS
    compared = {
        report.dataset: Counter(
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
        for report in run.series
    }
    actual = (later, earlier, Kind.ACTUAL, Version.NONE, Outcome.PASS, Severity.WARN)
    adopted = (later, earlier, Kind.BUDGET, Version.ADOPTED, Outcome.PASS, Severity.WARN)
    assert compared == {
        CASH: {actual: 415},
        O2: {actual: 91, adopted: 91},
        O3: {actual: 183 * 3, adopted: 183},
        P1: {actual: 189, adopted: 189},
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
    roles = (
        (FileRole.CHECKS, FileFormat.PARQUET),
        (FileRole.ROWS, FileFormat.CSV),
        (FileRole.ROWS, FileFormat.PARQUET),
    )
    assert [
        (f.path, f.sha256, f.size, f.role, f.format)
        for dataset in manifest.datasets
        for f in dataset.files
    ] == [
        (path, sha256(data).hexdigest(), len(data), role, form)
        for path, (role, form) in zip(DATA_FILES, roles * len(DATASETS), strict=True)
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
