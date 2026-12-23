import shutil
from collections.abc import Iterable, Mapping
from functools import cache
from pathlib import Path

import pytest
from packages.datadesk.tests.shell.fakes import DictCache, DictStore, FakePdf
from tests.test_panel_reads import FIRST_BATCH, PANEL, score_cells
from tests.test_qcmr_cash import SCAN_BY_EDITION, context, job
from tests.test_qcmr_cash import scan_document as cash_scan_document
from tests.test_qcmr_names import CASH, FY2008_Q1, repo
from tests.test_registry_data import REPO

from checkedtables.records import PanelReading
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.panel.cells import rule_cells
from datadesk.core.panel.ink import InkRead
from datadesk.core.panel.reads import RUNS, PanelCell, PanelRead, Reader
from datadesk.core.parse_plan import run_parse_job
from datadesk.shell import run_panel
from datadesk.shell.gather import RECORDS_PATH, gather_repo
from datadesk.shell.loaders.panel import (
    INK_READS,
    READS,
    SCORE_CELLS,
    render_ink_reads,
    render_reads,
)
from datadesk.shell.ports import Deps
from datadesk.shell.run_panel import PANEL_PATH, decide_command, read_scans, score_command

CASH_FILE = f"{RECORDS_PATH}/qcmr/qcmr_2007_09_30.toml"
DATA = "packages/datadesk/src/datadesk/data"
NO_STORE = Deps(None, DictStore({}), FakePdf({}), DictCache(), None, None)
SALES, INCOME, DEBT = "m04", "m09", "m10"
SURE = {SALES: ["11.8"] * 6, INCOME: ["23.6"] * 5 + ["28.6"], DEBT: ["3.6", "3.8"] * 3}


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
    of_score = {(*run, each.cell.name): "blank" for each in score_cells() for run in runs}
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
def parses_the_cash_scan(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_panel, "run_parse", lambda _, snapshot: parsed_cash(snapshot))


def panel_records(snapshot: RepoSnapshot) -> dict[str, PanelReading]:
    return {
        reading.id: reading
        for file in snapshot.records.files
        for reading in file.readings
        if isinstance(reading, PanelReading)
    }


@pytest.mark.usefixtures("parses_the_cash_scan")
def test_the_first_batch_its_page_and_its_records_are_the_same_once_the_records_stand(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = checkout(tmp_path)
    write_reads(root, SURE)
    monkeypatch.setattr(run_panel, "choose_thresholds", lambda _: run_panel.THRESHOLDS)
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
