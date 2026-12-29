import json
from collections.abc import Callable, Mapping
from dataclasses import astuple, replace
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import pytest
from packages.datadesk.tests.core.test_check_run import REPO
from packages.datadesk.tests.core.test_panel_batch import (
    O2,
    TOTAL,
    batch_cell,
    edition,
    key,
)
from packages.datadesk.tests.core.test_panel_sums import SPEC
from packages.datadesk.tests.shell.fakes import DictCache
from packages.datadesk.tests.shell.test_panel_commands import (
    SCORE_HEADER,
    PagePdf,
    codex_log,
    page,
    session,
    store,
)
from packages.datadesk.tests.shell.test_panel_commands import SHA as SCAN

from checkedtables.cells import Amount, Reading
from checkedtables.checks.acks import AckKind, Acknowledgment, ExpectedFailure
from checkedtables.kinds import Grade, SourceKind
from checkedtables.records import CellReading, PanelReading, ReviewedReading
from checkedtables.refs import Box, Sha256
from checkedtables.words import Page, Word
from datadesk.core.catalog import SourceCatalog
from datadesk.core.checks.run import CheckedEdition, check_all, with_cells
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.domain import ArchiveIndex
from datadesk.core.panel import cells
from datadesk.core.panel.cells import BatchKind, calls_of, examples, scanned_cells
from datadesk.core.panel.page import OtherFigure
from datadesk.core.panel.reads import (
    ANSWER_HEADER,
    MODELS,
    RUNS,
    Batch,
    Call,
    CellName,
    PanelRead,
    Reader,
    plan_batches,
)
from datadesk.core.panel.sums import HeldOperand, unread_operands
from datadesk.core.records import (
    AcksFile,
    RecordsFile,
    RepoRecords,
    TablePages,
    Turn,
    WordSourcePlan,
)
from datadesk.shell import run_batch
from datadesk.shell.loaders.acks import load_acks
from datadesk.shell.loaders.panel import (
    BATCH_CELLS,
    CALLS,
    OTHER_FIGURES,
    READS,
    SCORE_CELLS,
    SUM_CHECKS,
    load_batch_cells,
    load_other_figures,
    load_sum_checks,
    render_batch_cells,
    render_calls,
    render_other_figures,
    render_reads,
)
from datadesk.shell.ports import Deps
from datadesk.shell.report import panel_image
from datadesk.shell.run_batch import SUMS_PROMPT, page_command, sums_command
from datadesk.shell.run_panel import PANEL_PATH, PanelStopped, call_line

PROMPT = b"Say what is printed.\n"
ENDING = f"_{sha256(PROMPT).hexdigest()[:8]}"
CLEAR = ("1305", "3338", "15205", "2864", "8801", "9417")
NAMES = ("fire", "police", "water", "courts", "health", "streets")
WRONG = ("adopted", "ytd_target", "ytd_actual")
PRINTED = {
    TOTAL: {"prior_actual": "40930", **dict.fromkeys(WRONG, "22")},
    **{
        name: {"prior_actual": figure, "adopted": str(at), "ytd_target": str(at), "ytd_actual": "2"}
        for at, (name, figure) in enumerate(zip(NAMES, CLEAR, strict=True), 1)
    },
}


def placed(sheet: Page) -> Page:
    def at(word: Word) -> Word:
        x, y = 40 + 80 * (word.ref.index % 4), 20 + 30 * (word.ref.index // 4)
        ref = replace(word.ref, doc_sha256=SCAN)
        return replace(word, ref=ref, box=Box(x, y, x + 6 * len(word.text), y + 9))

    return replace(sheet, doc_sha256=SCAN, words=tuple(map(at, sheet.words)))


def scan(printed: Mapping[str, Mapping[str, str]] = PRINTED) -> ParsedDocument:
    (document,) = edition(printed, sha=SCAN).parsed
    pages = tuple(map(placed, document.doc.pages))
    return replace(document, doc=replace(document.doc, pages=pages))


def snapshot(document: ParsedDocument, readings: tuple[CellReading, ...] = ()) -> RepoSnapshot:
    source = WordSourcePlan("ocr", SCAN, (), SourceKind.OCR, "a scan")
    pages = TablePages("pages", SCAN, O2, 1, 1, Turn.NONE, "a scan")
    return replace(
        REPO,
        catalog=SourceCatalog((), (SPEC,)),
        index=ArchiveIndex((document.version,)),
        records=RepoRecords((RecordsFile("qcmr_2007_12_31", (source,), (pages,), (), readings),)),
    )


class Desk:
    def __init__(self, root: Path, monkeypatch: pytest.MonkeyPatch, document: ParsedDocument):
        self.root, self.document = root / "repo", document
        self.readings: tuple[CellReading, ...] = ()
        self.panel = self.root / PANEL_PATH
        self.folder, self.sessions = root / "out", root / "sessions"
        self.panel.mkdir(parents=True)
        (self.panel / SUMS_PROMPT).write_bytes(PROMPT)
        (self.panel / SCORE_CELLS).write_text(SCORE_HEADER, encoding="utf-8")
        self.acks: tuple[Acknowledgment, ...] = ()
        self.open_at(2)
        ((sheet,),) = (document.doc.pages,)
        self.image = page({word.box: word.text for word in sheet.words})
        monkeypatch.setattr(run_batch, "run_parse", lambda *_: (self.document,))

    def open_at(self, batch: int) -> None:
        first = replace(batch_cell("courts", "adopted"), batch=batch)
        name = replace(first.cell.name, doc_sha256=SCAN)
        first = replace(first, cell=replace(first.cell, name=name))
        (self.panel / BATCH_CELLS).write_text(render_batch_cells([first]), encoding="utf-8")

    def run(self) -> tuple[str, ...]:
        deps = Deps(None, store(), PagePdf(self.image), DictCache(), None, None)
        file = AcksFile(O2, self.document.version.edition.stem(), self.acks)
        repo = replace(snapshot(self.document, self.readings), acks=(file,) if self.acks else ())
        return sums_command(deps, repo, self.root, self.folder, self.sessions)

    def page(self) -> str:
        deps = Deps(None, store(), PagePdf(self.image), DictCache(), None, None)
        return page_command(deps, snapshot(self.document), self.root)

    def checked(self) -> CheckedEdition:
        (found,) = check_all([self.document], snapshot(self.document))
        return found

    def calls(self) -> dict[Batch, dict[CellName, HeldOperand]]:
        shown = {each.cell: each for each in unread_operands(self.checked())}
        calls = plan_batches([*shown], 1)
        return {call: {cell.name: shown[cell] for cell in call.cells} for call in calls}

    def operands(self) -> dict[CellName, HeldOperand]:
        return {name: each for shown in self.calls().values() for name, each in shown.items()}

    def answer(self, **otherwise: str) -> None:
        for call, shown in self.calls().items():
            lines = [ANSWER_HEADER]
            for image, (name, each) in zip(call.images, shown.items(), strict=True):
                text = otherwise.get(f"{name.row_key.partition('=')[2]}_{name.column}")
                lines.append(f"{image[:3]}\t{text or each.held}")
            codex_log(self.folder, "astra", "\n".join(lines), f"t{call.number}", call.name)
            place = self.folder / f"{call.name}{ENDING}"
            session(self.sessions, f"t{call.number}", "gpt-6.3-astra", place)

    def read_blind(self, **otherwise: Mapping[Reader, tuple[str, str]]) -> None:
        drawn = load_batch_cells((self.panel / BATCH_CELLS).read_text(encoding="utf-8"))
        assert isinstance(drawn, tuple), drawn
        held = self.operands()
        sha = Sha256(sha256(PROMPT).hexdigest())
        calls = []
        (self.panel / "reads").mkdir(exist_ok=True)
        for reader in Reader:
            reads = []
            for number in sorted({each.batch for each in drawn}):
                for run in RUNS:
                    for asked in calls_of([], drawn, number, run):
                        day = date(2026, 12, 27 + run)
                        calls.append(Call(reader, run, MODELS[reader], asked.number, day, sha))
                        for cell in asked.cells:
                            name = f"{cell.name.row_key.partition('=')[2]}_{cell.name.column}"
                            as_held = (str(held[cell.name].held),) * len(RUNS)
                            texts = otherwise.get(name, {}).get(reader, as_held)
                            reads.append(PanelRead(cell.name, run, texts[run - 1]))
            (self.panel / READS[reader]).write_text(render_reads(reads), encoding="utf-8")
        (self.panel / CALLS).write_text(render_calls(calls), encoding="utf-8")


@pytest.fixture
def desk(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Desk:
    return Desk(tmp_path, monkeypatch, scan())


def test_sums_draws_each_operand_with_its_held_value_and_prints_the_line_of_each_call(
    desk: Desk,
) -> None:
    lines = desk.run()
    calls = desk.calls()
    assert [len(call.cells) for call in calls] == [19, 2]
    assert lines == tuple(call_line(Reader.ASTRA, call, PROMPT, desk.folder) for call in calls)
    assert all("-m gpt-6.3-astra -c model_reasoning_effort=xhigh -i 001.png" in x for x in lines)
    assert all("codex exec --sandbox read-only" in line for line in lines)
    ((sheet,),) = (desk.document.doc.pages,)
    clear = examples([word for word in sheet.words if word.text in {"40930", *CLEAR}])
    for call, shown in calls.items():
        place = desk.folder / f"{call.name}{ENDING}"
        assert sorted(path.name for path in place.iterdir()) == [*call.images, "prompt.md"]
        assert (place / "prompt.md").read_bytes() == PROMPT
        for name, each in zip(call.images, shown.values(), strict=True):
            caption = f"{name[:3]}  our table holds {each.held:,}"
            drawn = panel_image(caption, desk.image, each.cell.box, clear, 300)
            assert (place / name).read_bytes() == drawn
    assert not (desk.panel / SUM_CHECKS).exists()


def test_the_check_is_written_once_every_log_is_in_and_the_sums_then_have_their_fate(
    desk: Desk,
) -> None:
    desk.run()
    desk.answer()
    log = desk.folder / "astra_r1_b02.jsonl"
    held = log.read_bytes()
    log.unlink()
    with pytest.raises(PanelStopped, match=r"astra_r1_b02\.jsonl: there is no log"):
        desk.run()
    assert not (desk.panel / SUM_CHECKS).exists()
    codex_log(desk.folder, "astra", "", "t2", "r1_b02").write_bytes(held)
    lines = desk.run()
    checks = load_sum_checks((desk.panel / SUM_CHECKS).read_text(encoding="utf-8"))
    assert isinstance(checks, tuple), checks
    assert {(each.cell, each.held, each.sums) for each in checks} == {
        (name, each.held, each.sums)
        for shown in desk.calls().values()
        for name, each in shown.items()
    }
    assert all(each.as_held for each in checks)
    assert {(each.call, each.prompt_sha256) for each in checks} == {
        (number, sha256(PROMPT).hexdigest()) for number in (1, 2)
    }
    (acks,) = lines
    assert acks.startswith(f"# {O2}/qcmr_2007_12_31.toml\n[[acknowledgment]]\n")
    assert acks.count('kind = "source_arithmetic"') == len(WRONG)
    assert desk.run() == lines


def tool_call(desk: Desk) -> None:
    log = desk.folder / "astra_r1_b01.jsonl"
    item = {"type": "item.completed", "item": {"type": "command_execution"}}
    log.write_text(f"{json.dumps(item)}\n{log.read_text(encoding='utf-8')}", encoding="utf-8")


def another_folder(desk: Desk) -> None:
    session(desk.sessions, "t1", "gpt-6.3-astra", desk.folder / f"r1_b02{ENDING}")


def another_model(desk: Desk) -> None:
    session(desk.sessions, "t1", "gpt-6.2-sol", desk.folder / f"r1_b01{ENDING}")


def another_prompt(desk: Desk) -> None:
    (desk.panel / SUMS_PROMPT).write_bytes(b"Say it again.\n")


def another_value(desk: Desk) -> None:
    printed = {**PRINTED, TOTAL: {**PRINTED[TOTAL], "adopted": "23"}}
    desk.document = scan(printed)


@pytest.mark.parametrize(
    ("change", "why"),
    [
        (tool_call, "the log shows the items command_execution"),
        (another_folder, "the session is of a call in another folder"),
        (another_model, "the session names the models gpt-6.2-sol"),
        (another_prompt, "the draw has no folder of this prompt"),
        (another_value, "is of other cells or other values"),
    ],
)
def test_a_log_of_the_check_with_a_tool_call_is_refused(
    desk: Desk, change: Callable[[Desk], None], why: str
) -> None:
    desk.run()
    desk.answer()
    change(desk)
    with pytest.raises(PanelStopped, match=why):
        desk.run()
    assert not (desk.panel / SUM_CHECKS).exists()


def test_what_the_check_reads_otherwise_becomes_the_third_batch(desk: Desk) -> None:
    desk.run()
    desk.answer(fire_adopted="7")
    before = (desk.panel / BATCH_CELLS).read_text(encoding="utf-8")
    (line,) = desk.run()
    assert line == "wrote batch 3 to batch_cells.tsv. Cells to decide: 1. Cells to read first: 1"
    text = (desk.panel / BATCH_CELLS).read_text(encoding="utf-8")
    assert text.startswith(before)
    cells = load_batch_cells(text)
    assert isinstance(cells, tuple), cells
    *_, third = cells
    assert (third.batch, third.kind, third.before) == (3, BatchKind.DOUBTED, None)
    assert third.cell == desk.operands()[CellName(SCAN, O2, str(key("fire")), "adopted")].cell
    holds, acks = desk.run()
    assert holds == (
        f"holds {O2} qcmr:2007-12-31:none: departments_add_up of dept={TOTAL} in adopted:"
        " the check does not read adopted of dept=fire as held"
    )
    assert acks.count("[[acknowledgment]]") == 2


def test_the_third_batch_holds_a_score_cell_that_it_frees_and_asks_no_reader_for_it(
    desk: Desk,
) -> None:
    police = {**PRINTED["police"], "ytd_actual": "2", "ytd_variance": "0?"}
    desk.document = scan({**PRINTED, "police": police})
    ((freed, box),) = (
        (shown.name, shown.box)
        for _, shown in scanned_cells(desk.checked()).values()
        if shown.name.column == "ytd_variance"
    )
    sides = ",".join(map(str, astuple(box)))
    line = ("misread", "set", "e", *astuple(freed), "1", sides, "0", "0", "", freed.order[:12])
    (desk.panel / SCORE_CELLS).write_text(SCORE_HEADER + "\t".join(line) + "\n", encoding="utf-8")
    desk.run()
    desk.answer(police_ytd_target="5")
    (told,) = desk.run()
    assert told == "wrote batch 3 to batch_cells.tsv. Cells to decide: 2. Cells to read first: 1"
    held = load_batch_cells((desk.panel / BATCH_CELLS).read_text(encoding="utf-8"))
    assert isinstance(held, tuple), held
    third = {each.cell.name: each.kind for each in held if each.batch == 3}
    asked = replace(freed, column="ytd_target")
    assert third == {asked: BatchKind.DOUBTED, freed: BatchKind.FREED}


def test_sums_prints_the_records_of_both_kinds_and_a_line_for_each_sum_that_still_holds(
    desk: Desk,
) -> None:
    desk.run()
    desk.answer(fire_adopted="7", police_ytd_target="5")
    desk.run()
    fire = desk.operands()[CellName(SCAN, O2, str(key("fire")), "adopted")].cell
    box = fire.box
    record = PanelReading("p1", SCAN, O2, 1, box, "1", "1", Grade.UNCERTAIN, ("7",), "code")
    cells = {
        at: replace(cell, reading=Reading.PANEL_UNCERTAIN, review_id="p1")
        for at, (cell, shown) in scanned_cells(desk.checked()).items()
        if shown.name == fire.name and isinstance(cell, Amount)
    }
    (desk.document,) = with_cells(desk.checked(), cells).parsed
    desk.readings = (record,)
    holds, file = desk.run()
    assert holds == (
        f"holds {O2} qcmr:2007-12-31:none: departments_add_up of dept={TOTAL} in ytd_target:"
        " the check does not read ytd_target of dept=police as held"
    )
    loaded = load_acks(
        [(f"{O2}/qcmr_2007_12_31.toml", file)], ArchiveIndex((desk.document.version,))
    )
    assert isinstance(loaded, tuple), loaded
    kinds = {ack.expects[0].key.column: ack.kind for ack in loaded[0].acknowledgments}
    assert kinds == {
        "adopted": AckKind.UNCERTAIN_READING,
        "ytd_actual": AckKind.SOURCE_ARITHMETIC,
    }
    assert "adopted of dept=fire is 1, with the other candidate 7." in file


def test_the_third_batch_names_the_build_s_record_of_the_cell_that_is_read_again(
    desk: Desk, monkeypatch: pytest.MonkeyPatch
) -> None:
    fire = desk.operands()[CellName(SCAN, O2, str(key("fire")), "adopted")].cell
    monkeypatch.setattr(cells, "_READ_AGAIN", fire.name)
    monkeypatch.setattr(cells, "_TOLD_OF", {fire.name})
    box, seen = fire.box, fire.seen
    record = ReviewedReading("a_build", SCAN, O2, 1, box, SourceKind.OCR, seen, seen, "made up")
    monkeypatch.setattr(cells, "_BUILDS_RECORD", record)
    own = desk.checked()
    ((at, cell),) = (
        (at, cell) for at, (cell, shown) in scanned_cells(own).items() if shown.name == fire.name
    )
    assert isinstance(cell, Amount)
    reviewed = replace(cell, reading=Reading.REVIEWED, review_id=record.id)
    (desk.document,) = with_cells(own, {at: reviewed}).parsed
    desk.readings = (record,)
    desk.run()
    desk.answer(fire_adopted="7")
    desk.run()
    held = load_batch_cells((desk.panel / BATCH_CELLS).read_text(encoding="utf-8"))
    assert isinstance(held, tuple), held
    assert [(each.cell, each.before) for each in held if each.batch == 3] == [(fire, "a_build")]


def batch_kinds(desk: Desk, number: int) -> dict[CellName, BatchKind]:
    held = load_batch_cells((desk.panel / BATCH_CELLS).read_text(encoding="utf-8"))
    assert isinstance(held, tuple), held
    return {each.cell.name: each.kind for each in held if each.batch == number}


def test_the_second_pass_of_a_later_piece_is_drawn_once_with_no_check(desk: Desk) -> None:
    desk.open_at(4)
    courts = CellName(SCAN, O2, str(key("courts")), "adopted")
    asked = desk.operands().keys() - {courts}
    count = len(asked)
    told = (
        f"wrote batch 5 to batch_cells.tsv. Cells to decide: {count}. Cells to read first: {count}"
    )
    assert desk.run() == (told,)
    assert batch_kinds(desk, 5) == dict.fromkeys(asked, BatchKind.DOUBTED)
    assert not desk.folder.exists()
    assert not (desk.panel / SUM_CHECKS).exists()
    lines = desk.run()
    assert [line.partition(" ")[0] for line in lines] == ["holds"] * len(WRONG)
    assert batch_kinds(desk, 6) == {}


def test_a_later_piece_takes_the_blind_reads_for_the_check(desk: Desk) -> None:
    desk.open_at(4)
    desk.run()
    desk.read_blind()
    (file,) = desk.run()
    assert file.startswith(f"# {O2}/qcmr_2007_12_31.toml\n[[acknowledgment]]\n")
    assert file.count('kind = "source_arithmetic"') == len(WRONG)
    assert file.count("of docs/evidence/panel/runs.tsv, and none has a panel record.") == len(WRONG)
    assert "sum_checks.tsv" not in file
    assert file.count("reviewed_on = 2026-12-29") == len(WRONG)
    loaded = load_acks(
        [(f"{O2}/qcmr_2007_12_31.toml", file)], ArchiveIndex((desk.document.version,))
    )
    assert isinstance(loaded, tuple), loaded
    desk.acks = loaded[0].acknowledgments
    assert desk.run() == ()

    desk.acks = ()
    misread = {"police_ytd_target": {Reader.ASTRA: ("2", "5")}}
    desk.read_blind(**misread, fire_adopted={Reader.ASTRA: ("7", "7")})
    (file,) = desk.run()
    assert file.count("[[acknowledgment]]") == len(WRONG)
    assert file.count(" gave each of its 7 operands as held") == 1
    for operand in ("ytd_target of dept=police", "adopted of dept=fire"):
        assert file.count(f"They did not both give {operand}, which both blind reads of ") == 1

    of_both = {Reader.ASTRA: ("7", "7"), Reader.OPUS: ("1", "7")}
    desk.read_blind(**misread, fire_adopted=of_both)
    adopted, file = desk.run()
    assert adopted == (
        f"holds {O2} qcmr:2007-12-31:none: departments_add_up of dept={TOTAL} in adopted: neither"
        " the two blind reads of gpt-6.3-astra nor those of the other two models and OCR give"
        " adopted of dept=fire as held"
    )
    assert file.count("[[acknowledgment]]") == 2


@pytest.mark.parametrize("first", [4, 6])
def test_the_page_of_a_later_piece_says_what_makes_a_sum_the_city_s_own(
    desk: Desk, first: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    desk.open_at(first)
    desk.run()
    desk.read_blind()
    monkeypatch.setattr(run_batch, "other_reports", lambda *_: {})
    page = desk.page()
    assert page.startswith(f"# Batch {first} of the panel\n")
    assert " of them are its second pass, and all were decided together." in page
    assert page.count("| may take an acknowledgment |") == len(WRONG)
    assert (
        " gave each of its numbers as held, or both of each of the other two models and OCR did"
    ) in page


def test_no_blind_read_stands_for_the_check_of_a_piece_that_has_one(desk: Desk) -> None:
    desk.run()
    desk.answer(fire_adopted="7")
    desk.run()
    checked = desk.run()
    assert checked[0].endswith("the check does not read adopted of dept=fire as held")
    desk.read_blind()
    assert desk.run() == checked


def test_sums_prints_each_record_that_no_longer_fits_and_opens_its_sum(desk: Desk) -> None:
    desk.open_at(4)
    failing = {each.key.column: each for each in desk.checked().gate.blocking}
    assert failing.keys() == {*WRONG}
    fits, moved = (
        Acknowledgment(
            f"of_{column}",
            AckKind.SOURCE_ARITHMETIC,
            (replace(expected, residual=residual or expected.residual),),
            "made up",
            "a person",
            date(2026, 12, 18),
        )
        for column, residual in (("adopted", None), ("ytd_target", Decimal(7)))
        for expected in (ExpectedFailure.of(failing[column]),)
    )
    desk.acks = (fits, moved)
    unfit, wrote = desk.run()
    assert unfit == f"unfit {O2} qcmr:2007-12-31:none: of_ytd_target"
    assert wrote.startswith("wrote batch 5 ")
    columns = {name.column for name in batch_kinds(desk, 5)}
    assert columns == {"ytd_target", "ytd_actual"}
    unfit, *holds = desk.run()
    assert unfit == f"unfit {O2} qcmr:2007-12-31:none: of_ytd_target"
    assert len(holds) == 2


def figures_of(desk: Desk) -> tuple[OtherFigure, ...]:
    held = load_other_figures((desk.panel / OTHER_FIGURES).read_text(encoding="utf-8"))
    assert isinstance(held, tuple), held
    return held


def test_page_keeps_the_figures_of_an_earlier_piece(
    desk: Desk, monkeypatch: pytest.MonkeyPatch
) -> None:
    own = CellName(SCAN, O2, str(key("fire")), "prior_actual")
    earlier = replace(own, doc_sha256=Sha256("d" * 64))
    others = (("qcmr:2008-03-31:none", Decimal(1306)),)
    held = [OtherFigure(name, Decimal(7), others) for name in (earlier, own)]
    (desk.panel / OTHER_FIGURES).write_text(render_other_figures(held), encoding="utf-8")
    monkeypatch.setattr(run_batch, "other_reports", lambda *_: {own: others})
    desk.open_at(4)
    assert desk.page().startswith("# Batch 4 of the panel\n")
    assert {each.cell: each.value for each in figures_of(desk)} == {earlier: 7, own: 1305}


def test_page_writes_the_list_of_other_figures_and_prints_the_page(
    desk: Desk, monkeypatch: pytest.MonkeyPatch
) -> None:
    name = CellName(SCAN, O2, str(key("fire")), "prior_actual")
    printed = {name: (("qcmr:2008-03-31:none", Decimal(1306)),)}
    monkeypatch.setattr(run_batch, "other_reports", lambda *_: printed)
    page = desk.page()
    of_this = OtherFigure(name, Decimal(1305), printed[name])
    assert figures_of(desk) == (of_this,)
    assert "| `dept=fire` | `prior_actual` | 1 | 1,305 | `qcmr:2008-03-31:none` 1,306 |" in page
    assert page.count("| holds the edition, since ") == len(WRONG)
