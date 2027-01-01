import shutil
from collections.abc import Iterable, Mapping
from dataclasses import fields, replace
from decimal import Decimal
from functools import cache, partial
from hashlib import sha256
from itertools import product
from json import dumps
from pathlib import Path
from tomllib import loads

import pytest
from packages.datadesk.tests.core.test_release_plan import (
    blob,
    inputs,
    parquet_rows,
    planned,
    previous_of,
)
from packages.datadesk.tests.shell.fakes import DictCache, DictStore, FakePdf
from packages.datadesk.tests.shell.test_release_command import RELEASE
from tests.test_fy2007_pages import DECEMBER, JUNE, MARCH, SEPTEMBER, TABLES
from tests.test_panel_reads import (
    FIRST_BATCH,
    FY2008,
    PANEL,
    batch,
    batch_cells,
    cells_of_the_first_batch,
    documents_of_2006,
    documents_of_2007,
    documents_of_2023,
    documents_of_the_scans,
    first_batch,
    held_deps,
    put_the_earlier_lines_in,
    readings_of,
    reparsed,
    score_cells,
    told,
    unread_checked,
    unread_repo,
    with_records,
)
from tests.test_panel_sums import ZONING, ZONING_RECORD
from tests.test_qcmr_cash import SCAN_BY_EDITION, context, job
from tests.test_qcmr_cash import scan_document as cash_scan_document
from tests.test_qcmr_names import CASH, FY2008_Q1, document_of, repo
from tests.test_registry_data import REPO, versions
from tests.wage_reports import WAGE

from checkedtables.cells import Amount, Reading
from checkedtables.kinds import Grade, SourceKind
from checkedtables.records import PanelReading, ReviewedReading
from checkedtables.refs import Box
from checkedtables.words import Document
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.panel import joint
from datadesk.core.panel.batch import DecidedBatch, decide_batch
from datadesk.core.panel.cells import (
    BatchCell,
    ScoreCell,
    Stratum,
    column_of,
    opening_batch,
    record_reads,
    rule_cells,
    scanned_cells,
)
from datadesk.core.panel.ink import InkRead
from datadesk.core.panel.joint import TooMany
from datadesk.core.panel.reads import RUNS, PanelCell, PanelRead, Reader
from datadesk.core.panel.rule import (
    THRESHOLDS,
    AgreedReads,
    CellReads,
    Decided,
    InkUse,
    Thresholds,
    candidates,
    decide,
    glyphs_of,
    render_panel,
)
from datadesk.core.panel.score import GradeCount, count_grade, tell_share
from datadesk.core.panel.sums import second_pass
from datadesk.core.parse_plan import run_parse_job
from datadesk.core.records import RepoRecords
from datadesk.core.release.diff import diff_rows, key_of
from datadesk.core.release.encode import decode_csv
from datadesk.core.release.plan import ReleasePlanned, plan_release
from datadesk.core.release.proof import Proof
from datadesk.core.release.rows import ReleaseRow
from datadesk.shell import cli, run_panel
from datadesk.shell.cli import main
from datadesk.shell.gather import RECORDS_PATH, gather_repo
from datadesk.shell.loaders.panel import (
    APPROVAL,
    BATCH_CELLS,
    INK_READS,
    READS,
    SCORE_CELLS,
    SCORES,
    load_reads,
    render_batch_cells,
    render_ink_reads,
    render_reads,
)
from datadesk.shell.loaders.records import load_records
from datadesk.shell.ports import Deps
from datadesk.shell.run_panel import (
    DESIGN_PATH,
    PANEL_PATH,
    PanelStopped,
    decide_command,
    decided_panel,
    panel_notes,
    panel_reads,
    read_scans,
    refuse_unread_dashes,
    score_command,
    scored_cells,
)
from phillyledger.manifest import ReleaseId, parse_manifest

Q1 = "qcmr_2007_09_30"
CASH_FILE = f"{RECORDS_PATH}/qcmr/{Q1}.toml"
DASH_FILES = [f"{RECORDS_PATH}/bib/bib_{year}_06_30_adopted.toml" for year in (2011, 2013)]
DATA = "packages/datadesk/src/datadesk/data"
CELL_FILES = ("clauses_before.md", SCORE_CELLS, BATCH_CELLS)
NO_STORE = Deps(None, DictStore({}), FakePdf({}), DictCache(), None, None)
PICK_OF_THE_MADE_UP_READS = Thresholds(AgreedReads.MODELS_OCR, 1, InkUse.OPEN_2)
RELEASE_ID, NEXT_ID = "2026.12.30", "2026.12.31"
SALES, INCOME, DEBT = "m04", "m09", "m10"
MADE_UP = {SALES: ["11.8"] * 6, INCOME: ["23.6"] * 5 + ["28.6"], DEBT: ["3.6", "3.8"] * 3}


@cache
def cash_scan() -> Document:
    return cash_scan_document(SCAN_BY_EDITION[FY2008_Q1])


def parsed_cash(snapshot: RepoSnapshot, doc: Document | None = None) -> tuple[ParsedDocument, ...]:
    return tuple(
        run_parse_job(
            job(FY2008_Q1, table), doc or cash_scan(), context(FY2008_Q1, table, snapshot)
        )
        for table in CASH
    )


def checked_cash(snapshot: RepoSnapshot, doc: Document | None = None) -> CheckedEdition:
    (edition,) = (
        each
        for each in check_all(parsed_cash(snapshot, doc), snapshot)
        if (each.dataset, each.version.edition.id()) == ("qcmr_cash", FY2008_Q1)
    )
    return edition


def checkout(root: Path) -> Path:
    shutil.copytree(REPO / DATA, root / DATA)
    put_the_nulls_back(root)
    for name in DASH_FILES:
        text = (root / name).read_text(encoding="utf-8")
        (root / name).write_text(text.replace('reading = "--"\n', ""), encoding="utf-8")
    for path in (DESIGN_PATH, *(f"{PANEL_PATH}/{name}" for name in CELL_FILES)):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes((REPO / path).read_bytes())
    (root / PANEL_PATH / BATCH_CELLS).write_text(cells_of_the_first_batch(), encoding="utf-8")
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
    (panel / "reads").mkdir()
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


def put_in(root: Path, blocks: Mapping[str, str]) -> None:
    path = root / CASH_FILE
    found = []
    for block in path.read_text(encoding="utf-8").split("\n\n"):
        own = [record for record in blocks if f'\nid = "{record}"\n' in block]
        found.append(blocks[own[0]] if own else block)
    assert set(blocks.values()) <= set(found)
    path.write_text("\n\n".join(found), encoding="utf-8")


def put_the_panel_in(root: Path, printed: str) -> None:
    put_in(root, {loads(block)["panel"][0]["id"]: block for block in printed.split("\n\n")})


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
        if isinstance(reading, PanelReading) and reading.id.startswith(Q1)
    }


def drawn_from(snapshot: RepoSnapshot) -> tuple[PanelCell, ...]:
    score = [each.cell for each in score_cells()]
    return read_scans(NO_STORE, snapshot, score, batch_cells(), 1).rule


@pytest.mark.usefixtures("reads_the_cash_scan")
def test_the_first_batch_its_page_and_its_records_are_the_same_once_the_records_stand(
    tmp_path: Path,
) -> None:
    root = checkout(tmp_path)
    write_reads(root, MADE_UP)
    before = snapshot_of(root)
    batch = drawn_from(before)
    page = score_command(NO_STORE, before, root)
    printed = decide_command(NO_STORE, before, root)
    assert {(cell.name, told(cell)) for cell in batch} == {
        (cell.name, told(cell)) for cell in first_batch()
    }
    put_the_panel_in(root, printed)
    after = snapshot_of(root)
    assert len(panel_records(after)) == len(batch) == 3
    assert rule_cells(checked_cash(after), after.catalog.dataset("qcmr_cash")) == ()
    assert drawn_from(after) == batch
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


def diff_sha(printed: str) -> str:
    (line,) = [line for line in printed.splitlines() if line.startswith("diff ")]
    return line.removeprefix("diff ").partition(":")[0]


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
    assert main(["release", RELEASE_ID, "--publish", "--accept-diff", diff_sha(out)]) == 1
    out, err = capsys.readouterr()
    assert err == ""
    assert f"block panel_not_approved release:{RELEASE_ID}: the release has 3 rows" in out
    assert puts(deps) == ([], [])


def test_a_release_with_an_approved_page_is_published_with_the_accepted_diff(
    panel_root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    deps = commanded(monkeypatch, panel_root, parsed_cash(snapshot_of(panel_root)))
    approve(panel_root, "# A page\n")
    assert main(["release", RELEASE_ID]) == 0
    accepted = diff_sha(capsys.readouterr().out)
    assert puts(deps) == ([], [])
    assert main(["release", RELEASE_ID, "--publish", "--accept-diff", accepted]) == 0
    assert f"released {RELEASE_ID}: the pointer names it" in capsys.readouterr().out
    archived, published = puts(deps)
    assert f"releases/{RELEASE_ID}/manifest.json" in published
    assert published[-1] == "releases/latest.json"
    assert archived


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


def test_the_uncertain_note_counts_the_scored_cells_of_the_fy2008_scans_alone(
    panel_root: Path,
) -> None:
    snapshot = snapshot_of(panel_root)
    page = score_command(NO_STORE, snapshot, panel_root)
    notes = panel_notes(panel_root / PANEL_PATH, snapshot.records)
    assert notes is not None
    cells = scored_cells(panel_root / PANEL_PATH)
    count = partial(count_grade, pick=PICK_OF_THE_MADE_UP_READS, grade=Grade.UNCERTAIN)
    every = count(cells)
    assert notes.scored == count([each for each in cells if each.score.edition in FY2008])
    assert 0 < notes.scored.right < notes.scored.holding < notes.scored.cells < every.cells
    assert tell_share(every) in page
    assert tell_share(notes.scored) not in page
    assert tell_share(notes.scored) in cash_notes(planned_from(panel_root))[-1]


@pytest.mark.parametrize(
    ("income", "reports", "again"),
    [
        pytest.param(["23.6"] * 5 + ["28.6"], "", (1, 1, 1), id="ranked_first"),
        pytest.param(["28.6"] * 5 + ["23.6"], "", (1, 0, 1), id="outranked"),
        pytest.param(
            ["23.6"] * 5 + ["28.6"], "qcmr:2008-06-30:none=23.6", (0, 0, 0), id="a_report_agrees"
        ),
    ],
)
def test_the_uncertain_note_counts_the_proven_cells_again_with_no_sum(
    income: list[str],
    reports: str,
    again: tuple[int, int, int],
    tmp_path: Path,
    reads_the_cash_scan: None,
) -> None:
    root = checkout(tmp_path)
    path = root / PANEL_PATH / BATCH_CELLS
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text(
        "".join(
            f"{line.rstrip(chr(9))}{chr(9)}{reports}\n" if "\tm09\t" in line else f"{line}\n"
            for line in lines
        ),
        encoding="utf-8",
    )
    write_reads(root, MADE_UP | {INCOME: income})
    put_the_panel_in(root, decide_command(NO_STORE, snapshot_of(root), root))
    snapshot = snapshot_of(root)
    grades = {record.id: record.grade for record in panel_records(snapshot).values()}
    assert grades[ROW_OF[INCOME]] is Grade.PROVEN
    notes = panel_notes(root / PANEL_PATH, snapshot.records)
    assert notes is not None
    assert notes.proven == GradeCount(*again)
    said = f"{again[0]} of them are uncertain, and in {again[1]} of those the value is"
    assert said in cash_notes(planned_from(root))[-1]


def test_the_counts_of_the_note_are_the_checkout_s() -> None:
    notes = panel_notes(PANEL, repo().records)
    assert notes is not None
    reads = panel_reads(PANEL, [each.cell for each in batch_cells()])
    records = [
        record
        for file in repo().records.files
        for record in file.readings
        if isinstance(record, PanelReading) and record.grade is Grade.PROVEN
    ]
    left = {}
    for record in records:
        (line,) = (each for each in batch_cells() if record_reads(record, each.cell))
        found = candidates(
            glyphs_of(line.cell, reads[line.cell], THRESHOLDS.ink), column_of(line.cell.name)
        )
        decision = decide(
            line.cell, reads[line.cell], dict.fromkeys(found, ()), line.other_reports, THRESHOLDS
        )
        assert isinstance(decision, Decided)
        if decision.grade is Grade.UNCERTAIN:
            left[record.id] = str(decision.value) == record.reading
    assert notes.proven == GradeCount(len(left), sum(left.values()), len(left))
    fy2008 = [each for each in scored_cells(PANEL) if each.score.edition in FY2008]
    assert notes.scored == count_grade(fy2008, THRESHOLDS, Grade.UNCERTAIN)
    assert (notes.scored, notes.proven) == (GradeCount(103, 88, 103), GradeCount(321, 271, 321))


@pytest.mark.parametrize("fault", ["another_pick", "a_missing_file"])
def test_a_release_with_an_uncertain_row_stops_when_its_share_is_not_the_page_s(
    fault: str,
    panel_root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    deps = commanded(monkeypatch, panel_root, parsed_cash(snapshot_of(panel_root)))
    approve(panel_root, "# A page\n")
    if fault == "another_pick":
        monkeypatch.setattr(run_panel, "THRESHOLDS", replace(PICK_OF_THE_MADE_UP_READS, reports=2))
    else:
        (panel_root / PANEL_PATH / READS[Reader.SOL]).unlink()
    assert main(["release", RELEASE_ID, "--publish"]) == 1
    said = {"another_pick": "the setting half picks", "a_missing_file": "gpt-6.2-sol"}[fault]
    assert said in capsys.readouterr().err
    assert puts(deps) == ([], [])


def test_a_dash_stops_the_release_when_one_read_of_its_cell_gives_no_dash(tmp_path: Path) -> None:
    records = repo().records
    refuse_unread_dashes(PANEL, records)
    shutil.copytree(PANEL, tmp_path / PANEL_PATH)
    sha = versions()["bib:2011-06-30:adopted"].sha256
    fund = "bib_fund_summary|fund=phl_fund_wage_tax_reduction"
    cell = f"{sha}\t{fund}\tline=commitments_cancelled\tcurrent_estimate"
    for reader, run, other in product(Reader, RUNS, ("blank", "0", "-")):
        path = tmp_path / PANEL_PATH / READS[reader]
        text = path.read_text(encoding="utf-8")
        assert text.count(f"{cell}\t{run}\t--\n") == 1
        path.write_text(text.replace(f"{cell}\t{run}\t--\n", f"{cell}\t{run}\t{other}\n"))
        with pytest.raises(PanelStopped, match="wage_tax_reduction_commitments_cancelled") as said:
            refuse_unread_dashes(tmp_path / PANEL_PATH, records)
        assert str(said.value).count("bib_") == 1, (reader, run, other)
        path.write_text(text, encoding="utf-8")


def test_a_release_stops_for_a_dash_of_a_cell_that_no_batch_holds(
    panel_root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for name in DASH_FILES:
        shutil.copy(REPO / name, panel_root / name)
    deps = commanded(monkeypatch, panel_root, parsed_cash(snapshot_of(panel_root)))
    approve(panel_root, "# A page\n")
    assert main(["release", RELEASE_ID, "--publish"]) == 1
    said = capsys.readouterr().err
    assert said.count("bib_2011_06_30_adopted_") == 3
    assert said.count("bib_2013_06_30_adopted_") == 4
    assert puts(deps) == ([], [])


def planned_from(
    root: Path, doc: Document | None = None, previous: ReleasePlanned | None = None
) -> ReleasePlanned:
    snapshot = snapshot_of(root)
    given = inputs(
        [checked_cash(snapshot, doc)],
        None if previous is None else previous_of(previous, cash_rows(previous)),
        ReleaseId(RELEASE_ID if previous is None else NEXT_ID),
        snapshot.catalog.datasets,
        tuple(note for file in snapshot.records.files for note in file.notes),
    )
    return planned(
        plan_release(replace(given, panel=panel_notes(root / PANEL_PATH, snapshot.records)))
    )


def cash_rows(release: ReleasePlanned) -> tuple[ReleaseRow, ...]:
    return parquet_rows(release, "qcmr_cash")


def cash_notes(release: ReleasePlanned) -> tuple[str, ...]:
    (dataset,) = release.plan.manifest.datasets
    return dataset.notes


def block_of(root: Path, record: str) -> str:
    blocks = (root / CASH_FILE).read_text(encoding="utf-8").split("\n\n")
    (found,) = [block for block in blocks if f'\nid = "{record}"\n' in block]
    return found


ROW_OF = {
    SALES: f"{Q1}_cash_revenue_sales_tax_m04",
    INCOME: f"{Q1}_cash_revenue_business_income_receipts_tax_m09",
    DEBT: f"{Q1}_cash_expense_debt_service_long_term_m10",
}


def test_a_panel_row_has_its_grade_its_printed_words_and_its_record(panel_root: Path) -> None:
    sales = block_of(panel_root, ROW_OF[SALES])
    agreed = sales.replace('grade = "uncertain"', 'grade = "agreed"')
    put_in(panel_root, {ROW_OF[SALES]: agreed})
    release = planned_from(panel_root)
    assert release.plan.panel_rows == 3
    for rows in (cash_rows(release), decode_csv(blob(release, "qcmr_cash.csv"))):
        found = {row.review_id: row for row in rows if row.review_id in ROW_OF.values()}
        assert {
            column: (row.value, row.printed, row.reading, row.proof)
            for column, row in ((own, found[record]) for own, record in ROW_OF.items())
        } == {
            SALES: (Decimal(11_800_000), "11.8", Reading.PANEL_AGREED, Proof.ARITHMETIC),
            INCOME: (Decimal(23_600_000), "23.6", Reading.PANEL_PROVEN, Proof.ARITHMETIC),
            DEBT: (Decimal(3_600_000), "3.6", Reading.PANEL_UNCERTAIN, Proof.UNCHECKED),
        }
    assert cash_notes(release)[-1].endswith(f"by review_id: {ROW_OF[DEBT]} 3.8.")


@pytest.mark.usefixtures("reads_the_cash_scan")
def test_a_panel_row_keeps_the_scan_s_words_when_the_rule_reads_another_number(
    tmp_path: Path,
) -> None:
    root = checkout(tmp_path)
    write_reads(root, {**MADE_UP, SALES: ["11.6"] * 6})
    put_the_panel_in(root, decide_command(NO_STORE, snapshot_of(root), root))
    release = planned_from(root)
    for rows in (cash_rows(release), decode_csv(blob(release, "qcmr_cash.csv"))):
        (sales,) = [row for row in rows if row.review_id == ROW_OF[SALES]]
        assert (sales.value, sales.printed) == (Decimal(11_600_000), "11.8")
        assert sales.reading is Reading.PANEL_UNCERTAIN


HIS_REASON = 'Asked on December 28, 2026 "What does the cell print?", the owner answered "23.6".'


def his(record: str, root: Path) -> str:
    lines = [
        line
        for line in block_of(root, ROW_OF[INCOME]).splitlines()
        if line.partition(" = ")[0] in {"doc_sha256", "table", "page", "box", "seen"}
    ]
    own = (
        "[[reading]]",
        f'id = "{record}"',
        *lines,
        'source = "ocr"',
        'reading = "23.6"',
        f"reason = {dumps(HIS_REASON)}",
    )
    return "\n".join(own)


@pytest.mark.usefixtures("reads_the_cash_scan")
def test_a_signed_cell_takes_no_panel_record(tmp_path: Path) -> None:
    root = checkout(tmp_path)
    write_reads(root, MADE_UP)
    page = score_command(NO_STORE, snapshot_of(root), root)
    put_in(root, {ROW_OF[INCOME]: his("his", root)})
    snapshot = snapshot_of(root)
    cells = rule_cells(checked_cash(snapshot), snapshot.catalog.dataset("qcmr_cash"))
    assert {cell.name.column for cell in cells} == {SALES, DEBT}
    assert score_command(NO_STORE, snapshot, root) == page
    printed = loads(decide_command(NO_STORE, snapshot, root))["panel"]
    assert {record["id"] for record in printed} == {ROW_OF[SALES], ROW_OF[DEBT]}


def test_a_record_of_the_owner_s_replaces_the_panel_s(panel_root: Path) -> None:
    before = planned_from(panel_root)
    own = block_of(panel_root, ROW_OF[INCOME])
    signed = his("his", panel_root)
    put_in(panel_root, {ROW_OF[INCOME]: f"{own}\n\n{signed}"})
    both = checked_cash(snapshot_of(panel_root))
    assert "duplicate_reading" in {finding.code for finding in both.gate.findings}
    put_in(panel_root, {ROW_OF[INCOME]: "", "his": signed})
    after = planned_from(panel_root)
    (row,) = [each for each in cash_rows(after) if each.review_id == "his"]
    assert (row.value, row.reading) == (Decimal(23_600_000), Reading.REVIEWED)
    assert (before.plan.panel_rows, after.plan.panel_rows) == (3, 2)
    assert ROW_OF[INCOME] not in {each.review_id for each in cash_rows(after)}
    assert any("panel_proven" in note for note in cash_notes(before))
    assert not any("panel_proven" in note for note in cash_notes(after))


def test_a_block_sum_that_fails_with_every_candidate_holds_the_edition_and_its_earlier_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = checkout(tmp_path)
    (income,) = [cell for cell in first_batch() if cell.name.column == INCOME]
    pages = tuple(
        replace(
            page,
            words=tuple(
                replace(word, text="99.6")
                if page.number == income.page and income.box.contains(word.box, 0.01)
                else word
                for word in page.words
            ),
        )
        for page in cash_scan().pages
    )
    misread = replace(cash_scan(), pages=pages)
    own = block_of(root, ROW_OF[INCOME]).replace('seen = "23.6"', 'seen = "99.6"')
    put_in(root, {ROW_OF[INCOME]: own})
    cells = root / PANEL_PATH / BATCH_CELLS
    pinned = cells.read_text(encoding="utf-8")
    assert pinned.count("\t23.6\t") == 1
    cells.write_text(pinned.replace("\t23.6\t", "\t99.6\t"), encoding="utf-8")
    monkeypatch.setattr(run_panel, "run_parse", lambda _, snapshot: parsed_cash(snapshot, misread))
    monkeypatch.setattr(run_panel, "THRESHOLDS", PICK_OF_THE_MADE_UP_READS)
    write_reads(root, {**MADE_UP, INCOME: ["99.6", "89.6"] * 3})
    earlier = planned_from(root, misread)
    assert earlier.plan.panel_rows == 0
    page = score_command(NO_STORE, snapshot_of(root), root)
    assert "A `BLOCK` sum that fails with the value holds the edition at its earlier rows" in page
    put_the_panel_in(root, decide_command(NO_STORE, snapshot_of(root), root))
    checked = checked_cash(snapshot_of(root), misread)
    assert {result.key.check_id for result in checked.gate.blocking} == {
        "lines_add_up",
        "months_add_to_total",
    }
    held = planned_from(root, misread, earlier)
    assert [each.edition for each in held.plan.withheld.editions] == [FY2008_Q1]
    assert cash_rows(held) == cash_rows(earlier)
    assert held.plan.panel_rows == 0
    assert cash_notes(held) == cash_notes(earlier)


@pytest.fixture
def root_at_batch_3(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    def parsed(_: Deps, snapshot: RepoSnapshot) -> tuple[ParsedDocument, ...]:
        return reparsed([document_of(ZONING.table, FY2008[1])], repo(), snapshot)

    monkeypatch.setattr(run_panel, "run_parse", parsed)
    shutil.copytree(REPO / DATA, tmp_path / DATA)
    shutil.copytree(PANEL, tmp_path / PANEL_PATH)
    put_the_earlier_lines_in(tmp_path)
    return tmp_path


def test_decide_prints_the_row_past_the_bound_and_writes_no_file(
    root_at_batch_3: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    commanded(monkeypatch, root_at_batch_3, ())
    monkeypatch.setattr(joint, "MOST_TOGETHER", 100)
    held = {path: path.read_bytes() for path in root_at_batch_3.rglob("*") if path.is_file()}
    assert main(["panel", "decide"]) == 1
    out, err = capsys.readouterr()
    assert (out, err) == (
        "",
        "datadesk: the open cells of dept=phl_dept_district_attorney have 252 combinations, more"
        " than a decision tries\n",
    )
    after = {path: path.read_bytes() for path in root_at_batch_3.rglob("*") if path.is_file()}
    assert after == held


@pytest.mark.parametrize(
    "his",
    [
        pytest.param({"id": "his"}, id="a_new_id_with_the_build_s_reason"),
        pytest.param({"reason": HIS_REASON}, id="the_build_s_id_with_a_new_reason"),
        pytest.param({"reading": "167440"}, id="the_build_s_id_and_reason_with_a_new_reading"),
        pytest.param({"box": Box(344.0, 473.0, 368.0, 481.0)}, id="the_build_s_words_in_a_new_box"),
    ],
)
def test_the_owner_s_reading_of_the_cell_that_is_read_again_is_kept(
    his: Mapping[str, str | Box], root_at_batch_3: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    handed = []

    def spied(
        own: CheckedEdition, cells: Mapping[BatchCell, CellReads], at: Thresholds
    ) -> DecidedBatch | TooMany:
        handed.append((own, cells))
        return decide_batch(own, cells, at)

    monkeypatch.setattr(run_panel, "decide_batch", spied)
    printed = {
        each["id"]: each
        for each in loads(decide_command(NO_STORE, repo(), root_at_batch_3))["panel"]
    }
    assert (printed[ZONING_RECORD]["reading"], printed[ZONING_RECORD]["seen"]) == (
        "157440",
        "167,440",
    )
    build = ReviewedReading(
        ZONING_RECORD,
        ZONING.doc_sha256,
        "qcmr_obligations",
        21,
        Box(345.06, 473.81, 367.25, 479.94),
        SourceKind.OCR,
        "167,440",
        "167,440",
        "The crop prints 167,440, as Textract read.",
    )
    assert [each for each in readings_of(unread_repo(3)) if each.id == ZONING_RECORD] == [build]
    signed = replace(build, **his)
    after = loads(
        decide_command(NO_STORE, with_records(repo(), {ZONING_RECORD: signed}), root_at_batch_3)
    )
    assert {each["id"] for each in after["panel"]} == printed.keys() - {ZONING_RECORD}
    assert "reading" not in after
    own, cells = handed[-1]
    assert ZONING not in {each.cell.name for each in cells}
    ((cell, _),) = (each for each in scanned_cells(own).values() if each[1].name == ZONING)
    assert isinstance(cell, Amount)
    assert (cell.printed, cell.reading, cell.review_id) == (167_440, Reading.REVIEWED, signed.id)


type Record = dict[str, object]


def records_that_differ(held: Iterable[Record], ruled: Iterable[Record]) -> dict[str, list[str]]:
    stood, made = ({str(each["id"]): each for each in own} for own in (held, ruled))
    return {
        own: [
            field
            for field in {**stood.get(own, {}), **made.get(own, {})}
            if stood.get(own, {}).get(field) != made.get(own, {}).get(field)
        ]
        for own in sorted({*stood, *made})
        if stood.get(own) != made.get(own)
    }


KINDS = ("panel", "reading")
CORRECTED_OF_2007 = "qcmr_2007_03_31_cash_balances_other_funds_m10"  # Decision 69.
# What the sums between the statements of a whole book give these records, and the word fixtures of
# a few pages do not. test_the_records_of_the_scanned_books_are_what_decide_prints holds their text.
BETWEEN_STATEMENTS = {
    f"bib_{year}_06_30_adopted_fund_summary_{cell}": fields
    for year, cell, fields in (
        (2011, "aviation_advances_misc_payments_increase", ["reason"]),
        (2011, "car_rental_tax_locally_generated_non_tax_increase", ["reason"]),
        (2011, "car_rental_tax_purchase_of_services_increase", ["reason"]),
        (2011, "car_rental_tax_subtotal_before_payments_to_other_funds_increase", ["reason"]),
        (2011, "car_rental_tax_total_obligations_increase", ["reason"]),
        (2012, "community_development_commitments_cancelled_budget", ["reason"]),
        (2012, "community_development_commitments_cancelled_increase", ["reason"]),
        (2012, "community_development_fund_balance_june_30_original_budget", ["grade", "reason"]),
        (2013, "grants_revenue_prior_period_adjustments_actual", ["reason"]),
    )
}
DOCUMENTS_OF = {
    4: documents_of_2006,
    6: documents_of_2007,
    8: documents_of_2023,
    9: documents_of_the_scans,
}


def held_records(root: Path, kind: str = "panel") -> list[Record]:
    return [
        record
        for path in sorted((root / RECORDS_PATH).rglob("*.toml"))
        for record in loads(path.read_text(encoding="utf-8")).get(kind, [])
    ]


def batches_with_reads() -> tuple[int, ...]:
    text = (PANEL / READS[Reader.ASTRA]).read_text(encoding="utf-8")
    read = load_reads(Reader.ASTRA, text, None)
    assert isinstance(read, tuple)
    lacking = {each.cell.name for each in batch_cells()} - {each.cell for each in read}
    waits = {each.batch for each in batch_cells() if each.cell.name in lacking}
    return tuple(sorted({each.batch for each in batch_cells()} - waits))


def batches_decided() -> tuple[int, ...]:
    return tuple({opening_batch(number): number for number in batches_with_reads()}.values())


@cache
def rule_s_records(number: int) -> str:
    first = opening_batch(number)
    snapshot = unread_repo(first)
    if first in DOCUMENTS_OF:
        documents = reparsed(DOCUMENTS_OF[first](), repo(), snapshot)
        checked = tuple(each for each in check_all(documents, snapshot) if each.parsed)
    else:
        checked = unread_checked(first)
    decided = [
        each for _, each in decided_panel(PANEL, checked, readings_of(snapshot), number, THRESHOLDS)
    ]
    readings = [
        replace(each, reason="The reason of a null reading.") if each.reading is None else each
        for file in snapshot.records.files
        for each in file.readings
    ]
    stems = {version.sha256: version.edition.stem() for version in snapshot.index.versions}
    doubts = {name: why for each in decided for name, why in each.doubts.items()}
    decisions = [decision for each in decided for decision in each.decisions]
    return render_panel(decisions, readings, stems, doubts)


def test_the_panel_records_are_the_rule_s_and_no_other() -> None:
    ruled = [loads(rule_s_records(number)) for number in batches_decided()]
    panel, blank = ([one for each in ruled for one in each.get(kind, [])] for kind in KINDS)
    (his,) = (each for each in panel if each["id"] == CORRECTED_OF_2007)
    assert (his["reading"], his["grade"]) == ("-11.0", "uncertain")
    assert records_that_differ(held_records(REPO), panel) == BETWEEN_STATEMENTS | {
        CORRECTED_OF_2007: list(his)
    }
    assert held_records(REPO)
    brought = {str(each["id"]) for each in blank}
    held = [each for each in held_records(REPO, "reading") if each["id"] in brought]
    assert records_that_differ(held, blank) == {}


def assert_the_files_end_with(printed: str, counts: Mapping[str, int]) -> None:
    blocks = printed.removesuffix("\n").split("\n\n")
    found = {}
    for edition in counts:
        version = versions()[edition]
        own = [block for block in blocks if f'doc_sha256 = "{version.sha256}"' in block]
        path = REPO / RECORDS_PATH / "qcmr" / f"{version.edition.stem()}.toml"
        text = path.read_text(encoding="utf-8")
        assert text[text.index("[[panel]]") :] == "\n\n".join(own) + "\n"
        corrected = [each["id"] for each in loads(text).get("correction", [])]
        assert corrected == ([CORRECTED_OF_2007] if edition == MARCH else [])
        kinds = {"word_source", "table_pages", "note", "panel"}
        assert loads(text).keys() - {"reading", "correction"} == kinds
        found[edition] = len(own)
    assert found == counts
    assert sum(found.values()) == len(blocks)


def test_the_files_of_2006_end_with_the_records_of_the_rule() -> None:
    assert_the_files_end_with(rule_s_records(5), {SEPTEMBER: 354, DECEMBER: 257})


@pytest.mark.enable_socket
def test_fy2007_records_are_what_decide_prints(tmp_path: Path) -> None:
    shutil.copytree(PANEL, tmp_path / PANEL_PATH)
    put_the_earlier_lines_in(tmp_path, 7)
    printed = decide_command(held_deps(), repo(), tmp_path)
    assert_the_files_end_with(printed, {MARCH: 895, JUNE: 1_510})


@pytest.mark.enable_socket
def test_the_records_of_december_2023_are_what_decide_prints(tmp_path: Path) -> None:
    shutil.copytree(PANEL, tmp_path / PANEL_PATH)
    put_the_earlier_lines_in(tmp_path, 8)
    printed = decide_command(held_deps(), repo(), tmp_path)
    text = (REPO / RECORDS_PATH / WAGE / f"{WAGE}_2023_12_31.toml").read_text(encoding="utf-8")
    assert text[text.index("[[panel]]") :] == printed
    counts = {kind: len(each) for kind, each in loads(printed).items()}
    assert counts == {"panel": 95, "reading": 14}


@pytest.mark.enable_socket
def test_the_records_of_the_scanned_books_are_what_decide_prints(tmp_path: Path) -> None:
    shutil.copytree(PANEL, tmp_path / PANEL_PATH)
    put_the_earlier_lines_in(tmp_path, 9)
    blocks = decide_command(held_deps(), repo(), tmp_path).removesuffix("\n").split("\n\n")
    printed = []
    for year, count in {2011: 6, 2012: 3, 2013: 1, 2014: 1, 2015: 1}.items():
        version = versions()[f"bib:{year}-06-30:adopted"]
        own = [block for block in blocks if f'doc_sha256 = "{version.sha256}"' in block]
        path = REPO / RECORDS_PATH / "bib" / f"{version.edition.stem()}.toml"
        assert path.read_text(encoding="utf-8").endswith("\n\n" + "\n\n".join(own) + "\n")
        assert len(own) == count
        printed += own
    assert sorted(printed) == sorted(blocks)


def assert_the_next_batch_is_the_second_pass(first: int, records: int) -> None:
    before = unread_repo(first)
    blocks = rule_s_records(first).split("\n\n")
    own = {
        version.edition.stem(): version.sha256
        for version in versions().values()
        if any(version.sha256 in block for block in blocks)
    }
    texts = [
        (f"{stem}.toml", "\n\n".join(block for block in blocks if sha in block))
        for stem, sha in own.items()
    ]
    loaded = load_records(texts, before.index, frozenset(TABLES))
    assert isinstance(loaded, RepoRecords), loaded
    read = {file.stem: file.readings for file in loaded.files}
    files = tuple(
        replace(file, readings=(*file.readings, *read.get(file.stem, ())))
        for file in before.records.files
    )
    after = replace(before, records=RepoRecords(files))
    assert len(readings_of(after)) == len(readings_of(before)) + records
    score = frozenset(each.cell.name for each in score_cells())
    drawn = frozenset(each.cell.name for each in batch_cells() if each.batch <= first)
    documents = reparsed(DOCUMENTS_OF[first](), repo(), after)
    found = [
        BatchCell(first + 1, kind, cell, None, ())
        for edition in check_all(documents, after)
        if edition.parsed
        for cell, kind in second_pass(
            edition, after.catalog.dataset(edition.dataset), score, drawn
        ).items()
    ]
    held = [replace(each, before=None, other_reports=()) for each in batch(first + 1)]
    assert held
    assert sorted(render_batch_cells(found).splitlines()) == sorted(
        render_batch_cells(held).splitlines()
    )


def test_batch_5_is_the_second_pass() -> None:
    assert_the_next_batch_is_the_second_pass(4, 611)


def test_batch_7_is_the_second_pass() -> None:
    assert_the_next_batch_is_the_second_pass(6, 2_364)


def test_each_field_of_a_panel_record_is_told_from_the_rule_s(panel_root: Path) -> None:
    ruled = loads(decide_command(NO_STORE, snapshot_of(panel_root), panel_root))["panel"]
    held = [each for each in held_records(panel_root) if str(each["id"]).startswith(Q1)]
    assert records_that_differ(held, ruled) == {}
    assert records_that_differ(held[1:], ruled) == {held[0]["id"]: list(held[0])}
    for field in held[0]:
        changed = {**held[0], field: "changed"}
        assert field in records_that_differ([changed, *held[1:]], ruled)[str(changed["id"])]


FIRST_BATCH_HEADER = "table\trow_key\tcolumn\tfield\tbefore\tafter"


def first_batch_text(before: Iterable[ReleaseRow], after: Iterable[ReleaseRow]) -> str:
    old, new = ({key_of(row): row for row in rows} for rows in (before, after))
    assert old.keys() == new.keys()

    def told(value: object) -> str:
        return "" if value is None else f"{value:f}" if isinstance(value, Decimal) else str(value)

    lines = [
        (key.table, key.row_key, key.column, field.name, told(was), told(now))
        for key in old
        for field in fields(ReleaseRow)
        if (was := getattr(old[key], field.name)) != (now := getattr(new[key], field.name))
    ]
    return "".join(f"{line}\n" for line in (FIRST_BATCH_HEADER, *map("\t".join, sorted(lines))))


def assert_three_values_change_and_no_key(
    before: tuple[ReleaseRow, ...], after: tuple[ReleaseRow, ...]
) -> None:
    diff = diff_rows(before, after)
    assert (diff.added, diff.removed, diff.entity_changed, diff.key_changed) == ((),) * 4
    changed = {(own.key.table, own.key.row_key, own.key.column) for own in diff.value_changed}
    assert changed == set(FIRST_BATCH)
    assert {own.before.value for own in diff.value_changed if own.before} == {None}
    lines = [line.split("\t") for line in first_batch_text(before, after).splitlines()[1:]]
    others = [line for line in lines if (line[0], line[1], line[2]) not in changed]
    assert {line[3] for line in others} <= {"proof", "check_ids"}
    assert len({tuple(line[:3]) for line in others}) == 64


def test_the_first_batch_changes_three_values_and_no_key(tmp_path: Path) -> None:
    decided_panel(PANEL, unread_checked(), readings_of(unread_repo()), 1, THRESHOLDS)
    shutil.copytree(REPO / DATA, tmp_path / DATA)
    shutil.copytree(PANEL, tmp_path / PANEL_PATH)
    after = cash_rows(planned_from(tmp_path))
    put_the_nulls_back(tmp_path)
    before = cash_rows(planned_from(tmp_path))
    assert_three_values_change_and_no_key(before, after)
    held = (PANEL / "first_batch.tsv").read_text(encoding="utf-8")
    assert held == first_batch_text(before, after)


def test_a_made_up_first_batch_changes_three_values_and_no_key(panel_root: Path) -> None:
    after = cash_rows(planned_from(panel_root))
    put_the_nulls_back(panel_root)
    assert_three_values_change_and_no_key(cash_rows(planned_from(panel_root)), after)


def put_the_nulls_back(root: Path) -> None:
    blocks = {}
    for record in loads((root / CASH_FILE).read_text(encoding="utf-8")).get("panel", []):
        lines = block_of(root, str(record["id"])).splitlines()
        dropped = {"reading", "grade", "others"}
        kept = [line for line in lines[1:] if line.partition(" = ")[0] not in dropped]
        blocks[str(record["id"])] = "\n".join(("[[reading]]", *kept, 'source = "ocr"'))
    put_in(root, blocks)
