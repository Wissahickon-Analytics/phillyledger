import json
from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date
from hashlib import sha256
from io import BytesIO
from itertools import cycle
from os import utime
from pathlib import Path
from random import Random
from typing import cast

import pytest
from packages.datadesk.tests.shell.fakes import FIXTURE_TOOL, DictCache, DictStore, FakePdf
from PIL import Image, ImageDraw, ImageFont

from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.words import Word
from datadesk.core.catalog import SourceCatalog
from datadesk.core.context import RepoSnapshot
from datadesk.core.domain import ArchiveIndex
from datadesk.core.fetch import pdf_key
from datadesk.core.panel.cells import PanelScans, examples
from datadesk.core.panel.ink import GlyphVotes, InkRead, Vote, parse_votes
from datadesk.core.panel.reads import (
    ANSWER_HEADER,
    MODELS,
    Batch,
    Call,
    CellName,
    PanelCell,
    PanelRead,
    Reader,
    numbers,
    plan_batches,
)
from datadesk.core.panel.rule import AgreedReads, InkUse, Thresholds
from datadesk.core.records import RepoRecords, Turn
from datadesk.core.registry.model import Registry
from datadesk.shell import run_panel
from datadesk.shell.loaders.panel import (
    load_calls,
    load_reads,
    render_calls,
    render_ink_reads,
    render_reads,
)
from datadesk.shell.ports import Deps, Rendered
from datadesk.shell.report import PANEL_ZOOM, READING_PAD, panel_image, panel_pixels
from datadesk.shell.run_panel import (
    DESIGN_PATH,
    PANEL_PATH,
    Collected,
    PanelStopped,
    batches_command,
    call_line,
    collect_command,
    ink_reads,
    panel_reads,
    score_command,
    write_batches,
)

PDF = b"%PDF-1.4 a scan"
SHA = Sha256(sha256(PDF).hexdigest())
AT = (SHA, 1)
SCALE = 300 / 72
CLEAR = ("1,305", "3,338", "15,205", "2,864", "8,801", "9,417", "7,777")
TABLE = "qcmr_obligations"
PROMPT = b"Read each image.\n"
ENDING = "_34d4d104"
PLACE = f"r1_b02{ENDING}"
DAY = date(2026, 12, 24)


def word(index: int, text: str, x: float, y: float) -> Word:
    box = Box(x, y, x + 5.6 * len(text), y + 9)
    return Word(WordRef(SHA, 1, index), text, box, None, None, 99.9)


SHOWN = tuple(word(index, text, 40, 20 + 30 * index) for index, text in enumerate(CLEAR))
CELLS = tuple(
    PanelCell(
        CellName(SHA, TABLE, f"dept=d{number:02d}", "ytd_actual"),
        1,
        Box(
            150 + 80 * (number % 5),
            20 + 40 * (number // 5),
            178 + 80 * (number % 5),
            29 + 40 * (number // 5),
        ),
        "4,680",
    )
    for number in range(21)
)
SCANS = PanelScans(CELLS, {AT: SHOWN}, {AT: Turn.NONE})


def page(texts: Mapping[Box, str]) -> Image.Image:
    sheet = Image.new("L", (round(612 * SCALE), round(792 * SCALE)), 255)
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=38)
    for box, text in texts.items():
        draw.text((box.x0 * SCALE, box.top * SCALE - 6), text, fill=0, font=font)
    return sheet


PRINTED = {each.box: each.text for each in SHOWN} | {cell.box: cell.seen for cell in CELLS}
FIGURES = {cell.name: f"{4_100 + index:,}" for index, cell in enumerate(CELLS)}
OF_FIGURES = PRINTED | {cell.box: FIGURES[cell.name] for cell in CELLS}


class PagePdf(FakePdf):
    def __init__(self, sheet: Image.Image) -> None:
        super().__init__({})
        self.sheet = sheet

    def render(self, pdf: bytes, page: int, dpi: int, turn: Turn) -> Rendered:
        assert (pdf, page, dpi, turn) == (PDF, 1, 300, Turn.NONE)
        image = BytesIO()
        self.sheet.save(image, "PNG")
        return Rendered(image.getvalue(), 612.0, 792.0, 0)


def store() -> DictStore:
    return DictStore({pdf_key(SHA): PDF})


def test_a_batch_folder_holds_numbered_images_and_the_prompt_alone(tmp_path: Path) -> None:
    batches = plan_batches(CELLS, 1)
    write_batches(store(), PagePdf(page(PRINTED)), SCANS, batches, PROMPT, tmp_path)
    assert sorted(path.name for path in tmp_path.iterdir()) == [f"r1_b01{ENDING}", PLACE]
    for batch in batches:
        folder = tmp_path / f"{batch.name}{ENDING}"
        held = sorted(path.name for path in folder.iterdir())
        assert held == [*(f"{number}.png" for number in numbers(len(batch.cells))), "prompt.md"]
        assert (folder / "prompt.md").read_bytes() == PROMPT


def test_an_image_of_a_batch_says_its_number_the_examples_and_the_crop_and_no_word_of_the_cell(
    tmp_path: Path,
) -> None:
    sheet = page(OF_FIGURES)
    renamed = tuple(
        Batch(
            batch.run,
            batch.number,
            tuple(
                replace(cell, name=CellName(SHA, "qcmr_cash", "fund=f1", "m04"), seen="9,999")
                for cell in batch.cells
            ),
        )
        for batch in plan_batches(CELLS, 1)
    )
    write_batches(store(), PagePdf(sheet), SCANS, plan_batches(CELLS, 1), PROMPT, tmp_path / "a")
    write_batches(store(), PagePdf(sheet), SCANS, renamed, PROMPT, tmp_path / "b")
    for batch in plan_batches(CELLS, 1):
        place = f"{batch.name}{ENDING}"
        for name, cell in zip(batch.images, batch.cells, strict=True):
            image = (tmp_path / "a" / place / name).read_bytes()
            assert image == panel_image(name[:3], sheet, cell.box, SHOWN[:6], 300)
            assert image == (tmp_path / "b" / place / name).read_bytes()


def test_an_image_changes_with_its_number_and_with_the_text_over_each_example() -> None:
    sheet, box, shown = page(PRINTED), CELLS[0].box, SHOWN[:6]
    drawn = panel_image("001", sheet, box, shown, 300)
    assert panel_image("002", sheet, box, shown, 300) != drawn
    for index, each in enumerate(shown):
        other = (*shown[:index], replace(each, text="1"), *shown[index + 1 :])
        assert panel_image("001", sheet, box, other, 300) != drawn


def scrambled(sheet: Image.Image, kept: Sequence[tuple[int, int, int, int]]) -> Image.Image:
    noise = Image.frombytes("L", sheet.size, Random(8).randbytes(sheet.width * sheet.height))
    for box in kept:
        noise.paste(sheet.crop(box), box[:2])
    return noise


def test_each_drawn_box_is_the_cell_s_or_an_example_s() -> None:
    sheet, cell, shown = page(PRINTED), CELLS[7], examples(SHOWN)
    pad = round(READING_PAD * SCALE) + 1
    left, top, right, bottom = panel_pixels(cell.box, 300)
    round_cell = (left - pad, top - pad, right + pad, bottom + pad)
    boxes = [round_cell, *(panel_pixels(each.box, 300) for each in shown)]
    drawn = panel_image("008", sheet, cell.box, shown, 300)
    assert panel_image("008", scrambled(sheet, boxes), cell.box, shown, 300) == drawn
    for index in range(len(boxes)):
        others = [box for at, box in enumerate(boxes) if at != index]
        assert panel_image("008", scrambled(sheet, others), cell.box, shown, 300) != drawn


def test_the_ink_round_a_cell_is_dimmed_and_the_cell_s_is_not() -> None:
    black = Image.new("L", (400, 400), 0)
    box = Box(30, 30, 60, 40)
    image = Image.open(BytesIO(panel_image("001", black, box, SHOWN[:1], 300)))
    levels = {level for _, level in image.getcolors() or ()}
    left, top, right, bottom = panel_pixels(box, 300)
    inside = (right - left) * (bottom - top) * PANEL_ZOOM**2
    assert {0, 192} <= levels
    assert image.histogram()[0] >= inside


def test_an_example_is_the_first_clear_word_not_yet_taken() -> None:
    assert tuple(each.text for each in examples(SHOWN)) == CLEAR[:6]
    with pytest.raises(ValueError, match="shows 5 clear words"):
        examples(SHOWN[:5])


def test_an_example_leaves_its_first_word_to_a_digit_that_has_no_other() -> None:
    texts = ("0.4", "23.2", "5.6", "68.0", "92.6", "92.4")
    clear = [word(index, text, 40, 20 + 30 * index) for index, text in enumerate(texts)]
    shown = tuple(each.text for each in examples(clear))
    assert shown == ("0.4", "23.2", "5.6", "92.6", "68.0", "92.4")


def test_a_digit_that_no_clear_word_holds_leaves_its_place_to_the_first_word_not_taken() -> None:
    texts = ("1.0", "11", "3.2", "5.7", "6.1", "9.4", "77")
    clear = [word(index, text, 40, 20 + 30 * index) for index, text in enumerate(texts)]
    shown = tuple(each.text for each in examples(clear))
    assert shown == ("1.0", "3.2", "5.7", "6.1", "9.4", "11")


def test_only_a_clear_word_of_the_report_is_a_known_digit() -> None:
    clear = tuple(word(index, "1,234,567,890", 40, 300 + 20 * index) for index in range(10))
    sheet = page({each.box: each.text for each in clear} | {CELLS[0].box: "4,630"})
    scans = replace(SCANS, clear={AT: clear})
    (found,) = ink_reads(store(), PagePdf(sheet), scans, CELLS[:1])
    assert found.glyphs is not None
    assert "".join(each.votes[0].digit for each in found.glyphs) == "4630"
    sevens = replace(SCANS, clear={AT: (word(0, "7,777", 40, 300),)})
    sheet = page({Box(40, 300, 68, 309): "7,777", CELLS[0].box: "4,630"})
    (alone,) = ink_reads(store(), PagePdf(sheet), sevens, CELLS[:1])
    assert alone.glyphs == (GlyphVotes((Vote("7", 4),)),) * 4


def test_a_cell_whose_ink_holds_another_count_of_digits_has_no_ink_read() -> None:
    printed = PRINTED | {CELLS[0].box: "46,80"[:2]}
    assert ink_reads(store(), PagePdf(page(printed)), SCANS, CELLS[:1]) == (
        InkRead(CELLS[0].name, None),
    )


def test_a_cell_with_no_digit_of_ocr_takes_no_ink_read() -> None:
    sheet = PagePdf(page(PRINTED))
    (whole,) = ink_reads(store(), sheet, SCANS, CELLS[:1])
    assert whole.glyphs is not None
    unread = [replace(CELLS[0], seen=seen) for seen in ("", "(", "-,")]
    assert ink_reads(store(), sheet, SCANS, unread) == (InkRead(CELLS[0].name, None),) * 3
    blank = PagePdf(page({box: text for box, text in PRINTED.items() if box != CELLS[0].box}))
    assert ink_reads(store(), blank, SCANS, unread) == (InkRead(CELLS[0].name, None),) * 3


SCORE_HEADER = (
    "stratum\thalf\tedition\tdoc_sha256\ttable\trow_key\tcolumn\tpage\tbox\tseen\tvalue\t"
    "other_reports\torder\n"
)
BATCH_HEADER = (
    "batch\tkind\tdoc_sha256\ttable\trow_key\tcolumn\tpage\tbox\tseen\tbefore\tother_reports\n"
)


def printed(cell: PanelCell) -> str:
    name, box = cell.name, cell.box
    sides = f"{box.x0},{box.top},{box.x1},{box.bottom}"
    return f"{name.doc_sha256}\t{name.table}\t{name.row_key}\t{name.column}\t{cell.page}\t{sides}"


def put_cells(
    root: Path, score: Sequence[PanelCell], batches: Sequence[Sequence[PanelCell]]
) -> None:
    halves = cycle(("set", "score"))
    scored = "".join(
        f"number_later\t{half}\tqcmr:2009-06-30:none\t{printed(cell)}\t4,660\t4680\t\t"
        f"{cell.name.order[:12]}\n"
        for half, cell in zip(halves, score, strict=False)
    )
    batched = "".join(
        f"{number}\trule\t{printed(cell)}\t{cell.seen}\t\t\n"
        for number, cells in enumerate(batches, 1)
        for cell in cells
    )
    (root / PANEL_PATH / "score_cells.tsv").write_text(SCORE_HEADER + scored, encoding="utf-8")
    (root / PANEL_PATH / "batch_cells.tsv").write_text(BATCH_HEADER + batched, encoding="utf-8")


def checkout(root: Path) -> Path:
    panel = root / PANEL_PATH
    panel.mkdir(parents=True)
    (panel / "prompt.md").write_bytes(PROMPT)
    put_cells(root, (), [CELLS])
    for path in (DESIGN_PATH, f"{PANEL_PATH}/clauses_before.md"):
        (root / path).write_text("### 16.6 The panel\n\n1. A clause.\n", encoding="utf-8")
    return root


def key_of(folder: Path) -> list[CellName]:
    batches = [batch for run in (1, 2) for batch in plan_batches(CELLS, run)]
    lines = [
        (batch.name, number, cell.name)
        for batch in batches
        for number, cell in zip(numbers(len(batch.cells)), batch.cells, strict=True)
    ]
    for batch in batches:
        place = folder / f"{batch.name}{ENDING}"
        place.mkdir(parents=True)
        (place / "prompt.md").write_bytes(PROMPT)
    text = "".join(
        f"{name}\t{number}\t{cell.doc_sha256}\t{cell.table}\t{cell.row_key}\t{cell.column}\n"
        for name, number, cell in lines
    )
    (folder / "key.tsv").write_text(text, encoding="utf-8")
    return [cell for name, _, cell in lines if name == "r1_b02"]


def codex_log(folder: Path, reader: str, answer: str, thread: str, batch: str = "r1_b02") -> Path:
    events = [
        {"type": "thread.started", "thread_id": thread},
        {"type": "item.completed", "item": {"type": "agent_message", "text": answer}},
        {"type": "turn.completed"},
    ]
    path = folder / f"{reader}_{batch}.jsonl"
    path.write_text("".join(f"{json.dumps(event)}\n" for event in events), encoding="utf-8")
    utime(path, (1_798_120_800, 1_798_120_800))
    return path


def session(folder: Path, thread: str, model: str, place: Path) -> None:
    folder.mkdir(exist_ok=True)
    payload = {"model": model, "cwd": str(place.resolve())}
    line = json.dumps({"type": "turn_context", "payload": payload})
    (folder / f"rollout-{thread}.jsonl").write_text(f"{line}\n", encoding="utf-8")


def opus_log(folder: Path, answer: str, place: Path, opened: Sequence[str]) -> Path:
    uses = [
        {
            "type": "tool_use",
            "id": name,
            "name": "Read",
            "input": {"file_path": f"{place.resolve()}/{name}"},
        }
        for name in opened
    ]
    model = MODELS[Reader.OPUS]
    results = [{"type": "tool_result", "tool_use_id": name} for name in opened]
    events = [
        {"type": "system", "subtype": "init", "cwd": str(place.resolve())},
        {"type": "assistant", "message": {"model": model, "content": uses}},
        {"type": "user", "message": {"content": results}},
        {"type": "result", "is_error": False, "result": answer},
    ]
    path = folder / f"opus_{place.name.removesuffix(ENDING)}.jsonl"
    path.write_text("".join(f"{json.dumps(event)}\n" for event in events), encoding="utf-8")
    return path


ANSWER = f"{ANSWER_HEADER}\n001\t4,[68]80\n002\tdon't know"


def test_collect_writes_each_read_once_and_names_what_it_refused(tmp_path: Path) -> None:
    root, folder, sessions = checkout(tmp_path / "repo"), tmp_path / "out", tmp_path / "sessions"
    named = key_of(folder)
    codex_log(folder, "astra", ANSWER, "t1")
    codex_log(folder, "sol", ANSWER, "t2")
    session(sessions, "t1", "gpt-6.3-astra", folder / PLACE)
    session(sessions, "t2", "gpt-6.3-astra", folder / PLACE)
    found = collect_command(root, folder, sessions)
    assert [(call.reader, call.run, call.batch) for call in found.taken] == [(Reader.ASTRA, 1, 2)]
    assert found.refused == (("sol_r1_b02.jsonl", "the session names the models gpt-6.3-astra"),)
    panel = root / PANEL_PATH
    (call,) = found.taken
    assert (call.model, call.read_on) == ("gpt-6.3-astra", DAY)
    assert call.prompt_sha256 == sha256(PROMPT).hexdigest()
    assert load_calls((panel / "runs.tsv").read_text(encoding="utf-8")) == (call,)
    reads = load_reads(
        Reader.ASTRA, (panel / "reads/astra.tsv").read_text(encoding="utf-8"), set(named)
    )
    assert isinstance(reads, tuple)
    assert {(each.cell, each.run, each.text) for each in reads} == {
        (named[0], 1, "4,[68]80"),
        (named[1], 1, "don't know"),
    }
    assert not (panel / "reads/sol.tsv").exists()
    session(sessions, "t2", "gpt-6.2-sol", folder / PLACE)
    codex_log(folder, "astra", ANSWER.replace("80", "81"), "t1")
    written = (panel / "reads/astra.tsv").read_bytes()
    again = collect_command(root, folder, sessions)
    assert [call.reader for call in again.taken] == [Reader.SOL]
    assert (panel / "reads/astra.tsv").read_bytes() == written


@pytest.mark.parametrize(
    ("changed", "why"),
    [
        pytest.param(
            f"repo/{PANEL_PATH}/prompt.md",
            "the draw has no folder of this prompt",
            id="in_the_checkout",
        ),
        pytest.param(
            f"out/{PLACE}/prompt.md", "the batch holds another prompt", id="in_the_batch_folder"
        ),
    ],
)
def test_collect_refuses_an_answer_to_another_prompt(
    changed: str, why: str, tmp_path: Path
) -> None:
    root, folder, sessions = checkout(tmp_path / "repo"), tmp_path / "out", tmp_path / "sessions"
    key_of(folder)
    for reader, thread in ((Reader.ASTRA, "t1"), (Reader.SOL, "t2")):
        codex_log(folder, reader, ANSWER, thread)
        session(sessions, thread, MODELS[reader], folder / PLACE)
    opus_log(folder, ANSWER, folder / PLACE, ["001.png", "002.png"])
    unchanged = collect_command(checkout(tmp_path / "unchanged"), folder, sessions)
    assert [call.reader for call in unchanged.taken] == list(Reader)
    (tmp_path / changed).write_text("Read them again.\n", encoding="utf-8")
    assert collect_command(root, folder, sessions) == Collected(
        (), tuple((f"{reader}_r1_b02.jsonl", why) for reader in Reader)
    )
    assert not (root / PANEL_PATH / "runs.tsv").exists()


def test_collect_goes_by_the_number_of_a_key_line_and_not_by_its_place(tmp_path: Path) -> None:
    root, folder, sessions = checkout(tmp_path / "repo"), tmp_path / "out", tmp_path / "sessions"
    named = key_of(folder)
    key = folder / "key.tsv"
    lines = key.read_text(encoding="utf-8").splitlines(keepends=True)
    key.write_text("".join(reversed(lines)), encoding="utf-8")
    codex_log(folder, "astra", ANSWER, "t1")
    session(sessions, "t1", "gpt-6.3-astra", folder / PLACE)
    assert collect_command(root, folder, sessions).refused == ()
    saved = (root / PANEL_PATH / "reads/astra.tsv").read_text(encoding="utf-8")
    reads = load_reads(Reader.ASTRA, saved, set(named))
    assert isinstance(reads, tuple), reads
    assert {each.cell: each.text for each in reads} == {
        named[0]: "4,[68]80",
        named[1]: "don't know",
    }


@pytest.mark.parametrize("second", ["001", "003"])
def test_collect_stops_at_a_key_whose_numbers_are_not_those_of_its_batch(
    second: str, tmp_path: Path
) -> None:
    root, folder, sessions = checkout(tmp_path / "repo"), tmp_path / "out", tmp_path / "sessions"
    key_of(folder)
    key = folder / "key.tsv"
    text = key.read_text(encoding="utf-8").replace("r1_b02\t002", f"r1_b02\t{second}")
    key.write_text(text, encoding="utf-8")
    codex_log(folder, "astra", ANSWER, "t1")
    session(sessions, "t1", "gpt-6.3-astra", folder / PLACE)
    with pytest.raises(PanelStopped, match="r1_b02"):
        collect_command(root, folder, sessions)
    assert not (root / PANEL_PATH / "runs.tsv").exists()
    assert not (root / PANEL_PATH / "reads/astra.tsv").exists()


def draw(
    root: Path, folder: Path, sheet: Image.Image, monkeypatch: pytest.MonkeyPatch
) -> tuple[str, ...]:
    monkeypatch.setattr(run_panel, "read_scans", lambda *_: SCANS)
    deps = Deps(None, store(), PagePdf(sheet), DictCache(), None, None)
    return batches_command(deps, cast(RepoSnapshot, None), root, folder)


def figure_in(image: Path, sheet: Image.Image) -> str:
    drawn = image.read_bytes()
    return next(
        FIGURES[cell.name]
        for cell in CELLS
        if panel_image(image.stem, sheet, cell.box, SHOWN[:6], 300) == drawn
    )


def test_each_read_is_saved_for_the_cell_that_its_image_shows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, folder, sessions = checkout(tmp_path / "repo"), tmp_path / "out", tmp_path / "sessions"
    sheet = page(OF_FIGURES)
    draw(root, folder, sheet, monkeypatch)
    for batch in ("r1_b01", "r1_b02", "r2_b01", "r2_b02"):
        place = folder / f"{batch}{ENDING}"
        images = sorted(place.glob("*.png"))
        said = "".join(f"\n{image.stem}\t{figure_in(image, sheet)}" for image in images)
        codex_log(folder, "astra", f"{ANSWER_HEADER}{said}", batch, batch)
        session(sessions, batch, "gpt-6.3-astra", place)
    assert collect_command(root, folder, sessions).refused == ()
    saved = (root / PANEL_PATH / "reads/astra.tsv").read_text(encoding="utf-8")
    reads = load_reads(Reader.ASTRA, saved, set(FIGURES))
    assert isinstance(reads, tuple), reads
    assert {(each.run, each.cell): each.text for each in reads} == {
        (run, name): figure for run in (1, 2) for name, figure in FIGURES.items()
    }


def test_batches_draws_each_call_that_the_files_lack(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, folder = checkout(tmp_path / "repo"), tmp_path / "out"
    panel, sheet = root / PANEL_PATH, page(PRINTED)
    lines = draw(root, folder, sheet, monkeypatch)
    batches = [batch for run in (1, 2) for batch in plan_batches(CELLS, run)]
    assert lines == tuple(
        call_line(reader, batch, PROMPT, folder) for reader in Reader for batch in batches
    )
    key = (folder / "key.tsv").read_text(encoding="utf-8")
    assert len(key.splitlines()) == 2 * len(CELLS)
    sha = Sha256(sha256(PROMPT).hexdigest())
    made = [
        Call(reader, batch.run, MODELS[reader], batch.number, DAY, sha)
        for reader in Reader
        for batch in batches
        if batch.name != "r2_b01"
    ]
    (panel / "runs.tsv").write_text(render_calls(made), encoding="utf-8")
    again = tmp_path / "again"
    assert draw(root, again, sheet, monkeypatch) == tuple(
        call_line(reader, batches[2], PROMPT, again) for reader in Reader
    )
    assert sorted(path.name for path in again.iterdir()) == ["key.tsv", f"r2_b01{ENDING}"]
    assert (again / "key.tsv").read_text(encoding="utf-8") == key
    with pytest.raises(PanelStopped, match="inside the checkout"):
        draw(root, root / "out", sheet, monkeypatch)


def test_a_second_batch_draws_no_call_of_the_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, folder = checkout(tmp_path / "repo"), tmp_path / "out"
    scored, first, second = CELLS[:1], CELLS[1:20], (CELLS[20], CELLS[0])
    put_cells(root, scored, [first])
    drawn = draw(root, tmp_path / "first", page(PRINTED), monkeypatch)
    assert len(drawn) == 2 * 2 * len(Reader)
    put_cells(root, scored, [first, second])
    lines = draw(root, folder, page(PRINTED), monkeypatch)
    places = [f"r1_b03{ENDING}", f"r2_b03{ENDING}"]
    assert [line.partition(" && ")[0].rpartition("/")[2] for line in lines] == places * len(Reader)
    assert sorted(path.name for path in folder.iterdir()) == ["key.tsv", *places]
    key = (folder / "key.tsv").read_text(encoding="utf-8")
    assert [line.split("\t")[4] for line in key.splitlines()] == [CELLS[20].name.row_key] * 2


def test_a_folder_that_holds_another_file_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, folder = checkout(tmp_path / "repo"), tmp_path / "out"
    reused = tmp_path / "reused"
    (reused / "r1_b01").mkdir(parents=True)
    (reused / "r1_b01/score_cells.tsv").write_text("a sum\n", encoding="utf-8")
    with pytest.raises(PanelStopped, match="is not empty"):
        draw(root, reused, page(PRINTED), monkeypatch)
    assert [path.name for path in reused.rglob("*") if path.is_file()] == ["score_cells.tsv"]
    draw(root, folder, page(PRINTED), monkeypatch)
    place, images = folder / PLACE, ["001.png", "002.png"]
    (place / "score_cells.tsv").write_text("a sum\n", encoding="utf-8")
    log = opus_log(folder, ANSWER, place, [*images, "score_cells.tsv"])
    assert collect_command(root, folder, tmp_path / "sessions") == Collected(
        (), ((log.name, "the log shows the opening of score_cells.tsv"),)
    )
    opus_log(folder, ANSWER, place, [*images, "prompt.md"])
    (call,) = collect_command(root, folder, tmp_path / "sessions").taken
    assert (call.reader, call.run, call.batch) == (Reader.OPUS, 1, 2)


def test_an_answer_to_another_prompt_or_run_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, folder, sessions = checkout(tmp_path / "repo"), tmp_path / "out", tmp_path / "sessions"
    draw(root, folder, page(PRINTED), monkeypatch)
    place, images = folder / PLACE, ["001.png", "002.png"]
    logs = [
        codex_log(folder, "astra", ANSWER, "t1"),
        opus_log(folder, ANSWER, place, images),
    ]
    session(sessions, "t1", "gpt-6.3-astra", place)
    for log in logs:
        log.with_name(log.name.replace("r1", "r2")).write_bytes(log.read_bytes())
    of_another_run = collect_command(checkout(tmp_path / "other"), folder, sessions)
    assert [(call.reader, call.run) for call in of_another_run.taken] == [
        (Reader.ASTRA, 1),
        (Reader.OPUS, 1),
    ]
    assert of_another_run.refused == (
        ("astra_r2_b02.jsonl", "the session is of a call in another folder"),
        ("opus_r2_b02.jsonl", "the log is of a call in another folder"),
    )
    (root / PANEL_PATH / "prompt.md").write_text("Read them again.\n", encoding="utf-8")
    with pytest.raises(PanelStopped, match="is not empty"):
        draw(root, folder, page(PRINTED), monkeypatch)
    aside = folder.rename(tmp_path / "aside")
    for drawn in (tmp_path / "again", folder):
        draw(root, drawn, page(PRINTED), monkeypatch)
        for log in logs:
            (drawn / log.name).write_bytes((aside / log.name).read_bytes())
        assert collect_command(root, drawn, sessions) == Collected(
            (),
            (
                ("astra_r1_b02.jsonl", "the session is of a call in another folder"),
                ("opus_r1_b02.jsonl", "the log is of a call in another folder"),
            ),
        )
    panel = root / PANEL_PATH
    assert not (panel / "runs.tsv").exists()
    assert not (panel / "reads").exists()


def held_files(root: Path) -> dict[str, bytes]:
    panel = root / PANEL_PATH
    return {
        str(path.relative_to(panel)): path.read_bytes()
        for path in panel.rglob("*")
        if path.is_file()
    }


def test_a_collect_that_stops_writes_no_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, folder, sessions = checkout(tmp_path / "repo"), tmp_path / "out", tmp_path / "sessions"
    key_of(folder)
    for reader, thread in ((Reader.ASTRA, "t1"), (Reader.SOL, "t2")):
        codex_log(folder, reader, ANSWER, thread)
        session(sessions, thread, MODELS[reader], folder / PLACE)
    sol = root / PANEL_PATH / "reads/sol.tsv"
    sol.parent.mkdir()
    sol.write_text("no header\n", encoding="utf-8")
    before = held_files(root)
    with pytest.raises(PanelStopped, match=r"reads/sol\.tsv"):
        collect_command(root, folder, sessions)
    assert held_files(root) == before
    sol.unlink()
    write = run_panel.write_file

    def stops_at_runs(target: Path, text: str) -> None:
        if target.name == "runs.tsv":
            raise OSError("the disk is full")
        write(target, text)

    with monkeypatch.context() as patched:
        patched.setattr(run_panel, "write_file", stops_at_runs)
        with pytest.raises(OSError, match="disk"):
            collect_command(root, folder, sessions)
    assert not (root / PANEL_PATH / "runs.tsv").exists()
    codex_log(folder, "astra", ANSWER.replace("80", "81"), "t1")
    assert len(collect_command(root, folder, sessions).taken) == 2
    for reader, first in ((Reader.ASTRA, "4,[68]81"), (Reader.SOL, "4,[68]80")):
        text = (root / PANEL_PATH / f"reads/{reader}.tsv").read_text(encoding="utf-8")
        reads = load_reads(reader, text, None)
        assert isinstance(reads, tuple), reads
        assert sorted(each.text for each in reads) == [first, "don't know"]


ASKED = {
    Reader.ASTRA: (
        "codex exec --sandbox read-only --skip-git-repo-check -m gpt-6.3-astra "
        "-c model_reasoning_effort=xhigh -i {images} --json -"
    ),
    Reader.SOL: (
        "codex exec --sandbox read-only --skip-git-repo-check -m gpt-6.2-sol "
        "-c model_reasoning_effort=xhigh -i {images} --json -"
    ),
    Reader.OPUS: (
        "claude -p --model claude-opus-5-6 --tools Read --allowedTools Read "
        "--disable-slash-commands --strict-mcp-config --no-session-persistence "
        "--output-format stream-json --verbose"
    ),
}


@pytest.mark.parametrize("run", [1, 2])
@pytest.mark.parametrize("reader", Reader)
def test_a_call_tells_its_reader_nothing_beyond_its_prompt_and_its_images(
    reader: Reader, run: int, tmp_path: Path
) -> None:
    expected = []
    for number, count in ((1, 19), (2, 2)):
        batch = f"r{run}_b0{number}"
        images = " ".join(f"{image:03d}.png" for image in range(1, count + 1))
        asked = ASKED[reader].format(images=images)
        log = f"{tmp_path}/{reader}_{batch}.jsonl"
        expected.append(f"(cd {tmp_path}/{batch}{ENDING} && {asked} < prompt.md > {log})")
    batches = plan_batches(CELLS, run)
    assert [call_line(reader, batch, PROMPT, tmp_path) for batch in batches] == expected


EMPTY = RepoSnapshot(
    SourceCatalog((), ()), ArchiveIndex(()), Registry((), (), ()), (), RepoRecords(())
)


class ToolPdf(FakePdf):
    def tool(self) -> str:
        return FIXTURE_TOOL


NO_BUCKET = Deps(None, DictStore({}), ToolPdf({}), DictCache(), None, None)


def read_files(root: Path, text: str, readers: Sequence[Reader] = tuple(Reader)) -> Path:
    panel = checkout(root) / PANEL_PATH
    put_cells(root, CELLS[:2], [])
    (panel / "reads").mkdir()
    for reader in readers:
        reads = [PanelRead(cell.name, run, text) for cell in CELLS[:2] for run in (1, 2)]
        (panel / f"reads/{reader}.tsv").write_text(render_reads(reads), encoding="utf-8")
    votes = parse_votes("4:9|6:9|8:9|0:9")
    ink = render_ink_reads(InkRead(cell.name, votes) for cell in CELLS[:2])
    (panel / "reads/ink.tsv").write_text(ink, encoding="utf-8")
    return root


def test_score_prints_no_page_while_a_reader_s_reads_are_missing(tmp_path: Path) -> None:
    root = read_files(tmp_path, "blank", [Reader.OPUS])
    with pytest.raises(PanelStopped) as stopped:
        score_command(NO_BUCKET, EMPTY, root)
    assert "gpt-6.3-astra" in str(stopped.value)
    assert "gpt-6.2-sol" in str(stopped.value)
    assert "claude-opus-5-6" not in str(stopped.value)


@pytest.mark.parametrize("name", ["sol", "ink"])
def test_no_read_of_a_cell_may_be_missing(name: str, tmp_path: Path) -> None:
    panel = read_files(tmp_path, "4,680") / PANEL_PATH
    found = panel_reads(panel, CELLS[:2])
    assert {len(each.models) for each in found.values()} == {6}
    assert {text for each in found.values() for text in each.models.values()} == {"4,680"}
    path = panel / f"reads/{name}.tsv"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    path.write_text("".join(lines[:-1]), encoding="utf-8")
    with pytest.raises(PanelStopped) as stopped:
        panel_reads(panel, CELLS[:2])
    assert ("gpt-6.2-sol" in str(stopped.value)) == (name == "sol")
    assert ("the digit classifier" in str(stopped.value)) == (name == "ink")


def test_score_prints_the_page_only_at_the_thresholds_that_the_rule_holds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ties = Thresholds(AgreedReads.MODELS_OCR, 2, InkUse.OPEN_2)
    agrees = Thresholds(AgreedReads.MODELS, 2, InkUse.OPEN_2)
    roots = {
        ties: read_files(tmp_path / "ties", "blank"),
        agrees: read_files(tmp_path / "agrees", "4,680"),
    }
    for held in roots:
        monkeypatch.setattr(run_panel, "THRESHOLDS", held)
        for picked, root in roots.items():
            if picked == held:
                page = score_command(NO_BUCKET, EMPTY, root)
                assert page.startswith("# ")
                assert page.endswith("?\n")
            else:
                with pytest.raises(PanelStopped, match="the setting half picks"):
                    score_command(NO_BUCKET, EMPTY, root)
