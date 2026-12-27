from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from tomllib import loads

import pytest
from tests.test_panel_batch import votes_for
from tests.test_panel_reads import readings_of
from tests.test_panel_release import (
    CASH_FILE,
    MADE_UP,
    NO_STORE,
    cash_scan,
    checked_cash,
    checkout,
    parsed_cash,
    snapshot_of,
    write_reads,
)

from checkedtables.refs import Box
from checkedtables.words import Document, Word
from datadesk.core.panel import cells
from datadesk.core.panel.cells import BatchCell, BatchKind, PanelScans, scanned_cells
from datadesk.core.panel.ink import InkRead
from datadesk.core.panel.reads import RUNS, PanelCell, PanelRead, Reader
from datadesk.shell import run_panel
from datadesk.shell.loaders.panel import (
    BATCH_CELLS,
    INK_READS,
    READS,
    load_ink_reads,
    load_reads,
    render_batch_cells,
    render_ink_reads,
    render_reads,
)
from datadesk.shell.run_panel import PANEL_PATH, decide_command, panel_cells, read_scans

TAX, WAGES = "grid=revenue|line=real_estate_tax", "grid=revenue|line=wage_earnings_net_profits"
KEPT, OPEN = "m04", "m05"
RECORD = "qcmr_2007_09_30_cash_revenue_real_estate_tax_m10"

type Place = tuple[str, str]


def shown_in(root: Path, doc: Document) -> dict[Place, PanelCell]:
    return {
        (str(row), column): shown
        for (table, row, column), (_, shown) in scanned_cells(
            checked_cash(snapshot_of(root), doc)
        ).items()
        if str(table) == "qcmr_cash_revenue"
    }


def misprinted(doc: Document, texts: Mapping[Box, str], number: int) -> Document:
    def of(word: Word) -> Word:
        text = next((texts[box] for box in texts if box.contains(word.box, 0.01)), None)
        return word if text is None else replace(word, text=text)

    pages = tuple(
        replace(page, words=tuple(map(of, page.words))) if page.number == number else page
        for page in doc.pages
    )
    return replace(doc, pages=pages)


def add_reads(root: Path, texts: Mapping[PanelCell, tuple[str, str]]) -> None:
    panel = root / PANEL_PATH
    for reader in Reader:
        path = panel / READS[reader]
        held = load_reads(reader, path.read_text(encoding="utf-8"), None)
        assert isinstance(held, tuple)
        new = [
            PanelRead(cell.name, run, then if reader is Reader.OPUS else first)
            for cell, (first, then) in texts.items()
            for run in RUNS
        ]
        path.write_text(render_reads([*held, *new]), encoding="utf-8")
    votes = load_ink_reads((panel / INK_READS).read_text(encoding="utf-8"), None)
    assert isinstance(votes, tuple)
    new_votes = [
        InkRead(cell.name, votes_for(cell, first) if first == then else None)
        for cell, (first, then) in texts.items()
    ]
    (panel / INK_READS).write_text(render_ink_reads([*votes, *new_votes]), encoding="utf-8")


def add_cells(root: Path, *new: BatchCell) -> None:
    path = root / PANEL_PATH / BATCH_CELLS
    path.write_text(
        render_batch_cells([*panel_cells(root / PANEL_PATH)[1], *new]), encoding="utf-8"
    )


def put_in(root: Path, printed: str) -> None:
    path = root / CASH_FILE
    new = {loads(block)["panel"][0]["id"]: block for block in printed.strip().split("\n\n")}
    held = [
        next((new.pop(name) for name in tuple(new) if f'\nid = "{name}"\n' in block), block)
        for block in path.read_text(encoding="utf-8").strip().split("\n\n")
    ]
    path.write_text("\n\n".join((*held, *new.values())) + "\n", encoding="utf-8")


def told(printed: str) -> dict[Place, tuple[str, str, str]]:
    names = {
        f"{line}_{column}": (row, column)
        for row, line in ((TAX, "real_estate_tax"), (WAGES, "wage_earnings_net_profits"))
        for column in (KEPT, OPEN, "m06", "m10")
    }
    return {
        names[record["id"].removeprefix("qcmr_2007_09_30_cash_revenue_")]: (
            record["grade"],
            record["reading"],
            record["seen"],
        )
        for record in loads(printed)["panel"]
        if record["id"].removeprefix("qcmr_2007_09_30_cash_revenue_") in names
    }


@pytest.mark.parametrize(
    ("sure", "printed", "scan", "wages", "before"),
    [
        pytest.param("m06", "13.7", "16.7", "106.4", None, id="a_number_with_no_record"),
        pytest.param("m10", "18.4", "21.4", "100.1", RECORD, id="the_one_cell_read_again"),
    ],
)
def test_a_third_batch_is_decided_as_one_with_the_second(
    sure: str,
    printed: str,
    scan: str,
    wages: str,
    before: str | None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert_decided_as_one(2, sure, printed, scan, wages, before, tmp_path, monkeypatch)


def test_the_fifth_batch_is_decided_as_one_with_the_fourth(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert_decided_as_one(4, "m06", "13.7", "16.7", "106.4", None, tmp_path, monkeypatch)


def assert_decided_as_one(
    first: int,
    sure: str,
    printed: str,
    scan: str,
    wages: str,
    before: str | None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = checkout(tmp_path)
    shown = shown_in(root, cash_scan())
    misread = wages.replace("0", "o")
    texts = {(TAX, OPEN): "x", (WAGES, sure): misread, (TAX, sure): scan}
    doc = misprinted(
        cash_scan(), {shown[at].box: text for at, text in texts.items()}, shown[TAX, OPEN].page
    )
    monkeypatch.setattr(run_panel, "run_parse", lambda _, snapshot: parsed_cash(snapshot, doc))
    if before is not None:
        monkeypatch.setattr(cells, "_READ_AGAIN", shown[TAX, sure].name)
        path = root / CASH_FILE
        text = path.read_text(encoding="utf-8")
        own = f'seen = "{printed}"\nreading = "{printed}"\nreason = "The crop shows {printed}, '
        assert text.count(own) == 1
        path.write_text(text.replace(own, own.replace(printed, scan)), encoding="utf-8")
        (build,) = (each for each in readings_of(snapshot_of(root)) if each.id == before)
        monkeypatch.setattr(cells, "_BUILDS_ID", build.id)
        monkeypatch.setattr(cells, "_BUILDS_REASON", build.reason)
    shown = shown_in(root, doc)
    assert {at: shown[at].seen for at in texts} == texts
    write_reads(root, MADE_UP)
    opening = [
        BatchCell(first, BatchKind.RULE, shown[TAX, OPEN], None, ()),
        BatchCell(first, BatchKind.RULE, shown[WAGES, sure], None, ()),
        BatchCell(first, BatchKind.DOUBTED, shown[TAX, KEPT], None, ()),
    ]
    add_cells(root, *opening)
    add_reads(
        root,
        {
            shown[TAX, OPEN]: ("2.9", "5.9"),
            shown[WAGES, sure]: (wages, wages),
            shown[TAX, KEPT]: ("6.4", "6.4"),
        },
    )
    alone = decide_command(NO_STORE, snapshot_of(root), root)
    assert told(alone) == {
        (TAX, OPEN): ("uncertain", "2.9", "x"),
        (WAGES, sure): ("uncertain", wages, misread),
    }
    put_in(root, alone)

    add_cells(root, BatchCell(first + 1, BatchKind.DOUBTED, shown[TAX, sure], before, ()))
    add_reads(root, {shown[TAX, sure]: (scan, printed)})
    score = [each.cell for each in panel_cells(root / PANEL_PATH)[0]]

    def drawn() -> PanelScans:
        cells = panel_cells(root / PANEL_PATH)[1]
        return read_scans(NO_STORE, snapshot_of(root), score, cells, first + 1)

    draw = drawn()
    asked = [shown[at].box for at in (*texts, (TAX, KEPT))]
    assert not [w.text for words in draw.clear.values() for w in words if w.box in asked]
    together = decide_command(NO_STORE, snapshot_of(root), root)
    assert told(together) == {
        (TAX, sure): ("uncertain", printed, scan),
        (TAX, OPEN): ("uncertain", "5.9", "x"),
        (WAGES, sure): ("agreed", wages, misread),
    }
    assert f"The scan's {scan} is in doubt: the open cells of its row leave" in together
    put_in(root, together)
    assert decide_command(NO_STORE, snapshot_of(root), root) == together
    assert drawn() == draw
