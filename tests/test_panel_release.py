import shutil
from collections.abc import Iterable, Mapping
from dataclasses import replace
from functools import cache
from hashlib import sha256
from pathlib import Path

import pytest
from packages.datadesk.tests.core.test_release_plan import inputs, planned
from packages.datadesk.tests.shell.fakes import DictCache, DictStore, FakePdf
from packages.datadesk.tests.shell.test_release_command import RELEASE
from tests.test_panel_reads import FIRST_BATCH, PANEL, score_cells
from tests.test_qcmr_cash import SCAN_BY_EDITION, context, job
from tests.test_qcmr_cash import scan_document as cash_scan_document
from tests.test_qcmr_names import CASH, FY2008_Q1, repo
from tests.test_registry_data import REPO, versions

from checkedtables.cells import Reading
from checkedtables.records import PanelReading
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.panel.cells import ScoreCell, Stratum, rule_cells
from datadesk.core.panel.ink import InkRead
from datadesk.core.panel.reads import RUNS, PanelCell, PanelRead, Reader
from datadesk.core.panel.rule import AgreedReads, InkUse, Thresholds
from datadesk.core.panel.score import tell_share
from datadesk.core.parse_plan import run_parse_job
from datadesk.core.release.plan import plan_release
from datadesk.shell import cli, run_panel
from datadesk.shell.cli import main
from datadesk.shell.gather import RECORDS_PATH, gather_repo
from datadesk.shell.loaders.panel import (
    APPROVAL,
    INK_READS,
    READS,
    SCORE_CELLS,
    SCORES,
    render_ink_reads,
    render_reads,
)
from datadesk.shell.ports import Deps
from datadesk.shell.run_panel import (
    PANEL_PATH,
    decide_command,
    panel_notes,
    read_scans,
    score_command,
)
from phillyledger.manifest import parse_manifest

CASH_FILE = f"{RECORDS_PATH}/qcmr/qcmr_2007_09_30.toml"
DATA = "packages/datadesk/src/datadesk/data"
NO_STORE = Deps(None, DictStore({}), FakePdf({}), DictCache(), None, None)
PICK_OF_THE_MADE_UP_READS = Thresholds(AgreedReads.ALL, 1, InkUse.RANK)
RELEASE_ID, NEXT_ID = "2026.12.30", "2026.12.31"
SALES, INCOME, DEBT = "m04", "m09", "m10"
MADE_UP = {SALES: ["11.8"] * 6, INCOME: ["23.6"] * 5 + ["28.6"], DEBT: ["3.6", "3.8"] * 3}


def parsed_cash(snapshot: RepoSnapshot) -> tuple[ParsedDocument, ...]:
    doc = cash_scan_document(SCAN_BY_EDITION[FY2008_Q1])
    return tuple(
        run_parse_job(job(FY2008_Q1, table), doc, context(FY2008_Q1, table, snapshot))
        for table in CASH
    )


def checked_cash(snapshot: RepoSnapshot) -> CheckedEdition:
    (edition,) = (
        each
        for each in check_all(parsed_cash(snapshot), snapshot)
        if (each.dataset, each.version.edition.id()) == ("qcmr_cash", FY2008_Q1)
    )
    return edition


@cache
def first_batch() -> tuple[PanelCell, ...]:
    cells = rule_cells(checked_cash(repo()), repo().catalog.dataset("qcmr_cash"))
    assert {cell.name.column for cell in cells} == {column for _, _, column in FIRST_BATCH}
    return cells


def checkout(root: Path) -> Path:
    shutil.copytree(REPO / DATA, root / DATA)
    return root


def snapshot_of(root: Path) -> RepoSnapshot:
    found = gather_repo(root)
    assert isinstance(found, RepoSnapshot), found
    return found


def made_up_text(each: ScoreCell, reader: Reader, run: int) -> str:
    if each.stratum is not Stratum.MISREAD or reader is Reader.SOL:
        return "blank"
    if reader is Reader.ASTRA:
        return str(each.value + 1)
    return str(each.value) if run == 1 and each.cell.name.order < "8" else "blank"


def write_reads(root: Path, texts: Mapping[str, Iterable[str]]) -> None:
    panel = root / PANEL_PATH
    (panel / "reads").mkdir(parents=True)
    (panel / SCORE_CELLS).write_bytes((PANEL / SCORE_CELLS).read_bytes())
    runs = [(reader, run) for reader in Reader for run in RUNS]
    of_batch = {
        (reader, run, cell.name): text
        for cell in first_batch()
        for (reader, run), text in zip(runs, texts[cell.name.column], strict=True)
    }
    of_score = {
        (*run, each.cell.name): made_up_text(each, *run) for each in score_cells() for run in runs
    }
    every = of_score | of_batch
    for reader in Reader:
        reads = [
            PanelRead(name, run, text) for (own, run, name), text in every.items() if own is reader
        ]
        (panel / READS[reader]).write_text(render_reads(reads), encoding="utf-8")
    ink = render_ink_reads(InkRead(name, None) for name in {name for _, _, name in every})
    (panel / INK_READS).write_text(ink, encoding="utf-8")


def put_the_panel_in(root: Path, printed: str) -> None:
    path = root / CASH_FILE
    blocks = path.read_text(encoding="utf-8").split("\n\n")
    ids = [line for line in printed.splitlines() if line.startswith("id = ")]
    kept = [block for block in blocks if not any(f"\n{own}\n" in block for own in ids)]
    assert len(ids) == len(blocks) - len(kept) > 0
    path.write_text("\n\n".join((*kept, printed)), encoding="utf-8")


@pytest.fixture
def reads_the_cash_scan(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_panel, "run_parse", lambda _, snapshot: parsed_cash(snapshot))
    monkeypatch.setattr(run_panel, "THRESHOLDS", PICK_OF_THE_MADE_UP_READS)


UNUSED = """
[[panel]]
id = "a_record_that_no_cell_uses"
doc_sha256 = "{sha}"
table = "qcmr_cash_expense"
page = 71
box = [1.0, 2.0, 3.0, 4.0]
seen = "1"
reading = "1"
grade = "agreed"
others = []
reason = "made up"
"""


def panel_records(snapshot: RepoSnapshot) -> dict[str, PanelReading]:
    return {
        reading.id: reading
        for file in snapshot.records.files
        for reading in file.readings
        if isinstance(reading, PanelReading)
    }


@pytest.mark.usefixtures("reads_the_cash_scan")
def test_the_first_batch_its_page_and_its_records_are_the_same_once_the_records_stand(
    tmp_path: Path,
) -> None:
    root = checkout(tmp_path)
    write_reads(root, MADE_UP)
    before = snapshot_of(root)
    batch = read_scans(NO_STORE, before, frozenset()).first_batch
    page = score_command(NO_STORE, before, root)
    printed = decide_command(NO_STORE, before, root)
    assert batch == first_batch()
    put_the_panel_in(root, printed)
    after = snapshot_of(root)
    assert len(panel_records(after)) == len(batch) == 3
    assert rule_cells(checked_cash(after), after.catalog.dataset("qcmr_cash")) == ()
    assert read_scans(NO_STORE, after, frozenset()).first_batch == batch
    assert score_command(NO_STORE, after, root) == page
    assert decide_command(NO_STORE, after, root) == printed


@pytest.fixture
def panel_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reads_the_cash_scan: None) -> Path:
    root = checkout(tmp_path)
    write_reads(root, MADE_UP)
    put_the_panel_in(root, decide_command(NO_STORE, snapshot_of(root), root))
    return root


def commanded(
    monkeypatch: pytest.MonkeyPatch, root: Path, parsed: tuple[ParsedDocument, ...]
) -> Deps:
    deps = Deps(None, DictStore({}), FakePdf({}), DictCache(), DictStore({}), None)
    monkeypatch.setattr(cli, "s3_store", lambda _: deps.store)
    monkeypatch.setattr(cli, "release_store", lambda _: deps.public)
    monkeypatch.setattr(cli, "run_parse", lambda *_: parsed)
    for name, value in RELEASE.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(root)
    return deps


def approve(root: Path, page: str, approved: str | None = None) -> None:
    panel = root / PANEL_PATH
    (panel / SCORES).write_text(page, encoding="utf-8")
    sha = sha256((page if approved is None else approved).encode()).hexdigest()
    (panel / APPROVAL).write_text(
        f"approved_on\tpage_sha256\twords\n2026-12-27\t{sha}\tyes\n", encoding="utf-8"
    )


def puts(deps: Deps) -> tuple[list[str], list[str]]:
    assert isinstance(deps.store, DictStore)
    assert isinstance(deps.public, DictStore)
    return deps.store.puts, deps.public.puts


OPENINGS = {
    "no_approval": lambda panel: (panel / APPROVAL).unlink(),
    "no_line": lambda panel: (panel / APPROVAL).write_text("approved_on\tpage_sha256\twords\n"),
    "two_lines": lambda panel: (panel / APPROVAL).write_text(
        (panel / APPROVAL).read_text() + f"2026-12-28\t{'1' * 64}\tyes\n"
    ),
    "no_words": lambda panel: (panel / APPROVAL).write_text(
        (panel / APPROVAL).read_text().replace("\tyes", "\t ")
    ),
    "no_text": lambda panel: (panel / APPROVAL).write_bytes(b"\xff"),
    "a_folder": lambda panel: ((panel / APPROVAL).unlink(), (panel / APPROVAL).mkdir()),
    "no_page": lambda panel: (panel / SCORES).unlink(),
    "a_page_that_is_a_folder": lambda panel: ((panel / SCORES).unlink(), (panel / SCORES).mkdir()),
    "another_page": lambda panel: (panel / SCORES).write_text("# Another page\n"),
}


@pytest.mark.parametrize("opening", OPENINGS)
def test_a_release_with_a_panel_row_is_not_published_without_his_approval_of_its_page(
    opening: str,
    panel_root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    deps = commanded(monkeypatch, panel_root, parsed_cash(snapshot_of(panel_root)))
    approve(panel_root, "# A page\n")
    OPENINGS[opening](panel_root / PANEL_PATH)
    assert main(["release", RELEASE_ID, "--publish"]) == 1
    out, err = capsys.readouterr()
    assert err == ""
    assert f"block panel_not_approved release:{RELEASE_ID}: the release has 3 rows" in out
    assert puts(deps) == ([], [])
    assert main(["release", RELEASE_ID]) == 0
    out, _ = capsys.readouterr()
    assert f"block panel_not_approved release:{RELEASE_ID}: " in out
    assert puts(deps) == ([], [])


def test_the_dry_run_and_the_manifest_hold_the_same_notes(
    panel_root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    deps = commanded(monkeypatch, panel_root, parsed_cash(snapshot_of(panel_root)))
    approve(panel_root, "# A page\n")
    assert main(["release", RELEASE_ID]) == 0
    out, _ = capsys.readouterr()
    assert "panel_not_approved" not in out
    dry = [line for line in out.splitlines() if line.startswith("note qcmr_cash: ")]
    assert main(["release", RELEASE_ID, "--publish"]) == 0
    assert deps.public is not None
    manifest = parse_manifest(deps.public.get(f"releases/{RELEASE_ID}/manifest.json").decode())
    (cash,) = manifest.datasets
    assert [f"note qcmr_cash: {note}" for note in cash.notes] == dry
    assert [reading for reading in Reading if f"reading is {reading} " in "".join(dry)] == [
        Reading.CORRECTED,
        Reading.UNTESTED,
        Reading.PANEL_PROVEN,
        Reading.PANEL_UNCERTAIN,
    ]


def test_a_panel_row_kept_from_the_last_release_still_needs_his_approval(
    panel_root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    deps = commanded(monkeypatch, panel_root, parsed_cash(snapshot_of(panel_root)))
    approve(panel_root, "# A page\n")
    assert main(["release", RELEASE_ID, "--publish"]) == 0
    before = [list(each) for each in puts(deps)]
    unused = UNUSED.format(sha=versions()[FY2008_Q1].sha256)
    path = panel_root / CASH_FILE
    path.write_text(path.read_text(encoding="utf-8") + unused, encoding="utf-8")
    (panel_root / PANEL_PATH / APPROVAL).unlink()
    capsys.readouterr()
    assert main(["release", NEXT_ID, "--publish"]) == 1
    out, _ = capsys.readouterr()
    assert f"blocked qcmr_cash {FY2008_Q1}" in out
    assert "the release has 3 rows that the panel rule read" in out
    assert [list(each) for each in puts(deps)] == before


def test_the_uncertain_note_gives_the_share_of_the_score_page(panel_root: Path) -> None:
    snapshot = snapshot_of(panel_root)
    page = score_command(NO_STORE, snapshot, panel_root)
    notes = panel_notes(panel_root, snapshot.records)
    assert notes is not None
    assert 0 < notes.uncertain.right < notes.uncertain.holding < notes.uncertain.cells
    assert tell_share(notes.uncertain) in page
    cash = checked_cash(snapshot)
    release = planned(
        plan_release(replace(inputs([cash], datasets=snapshot.catalog.datasets), panel=notes))
    )
    (dataset,) = release.plan.manifest.datasets
    assert tell_share(notes.uncertain) in dataset.notes[-1]
