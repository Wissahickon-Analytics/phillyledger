import re
from dataclasses import replace
from functools import cache

from packages.datadesk.tests.fixtures.p1 import RUNS, SCAN_RUNS, ScanRun
from tests.test_p1_pages import fixture_page, grid_of, stem
from tests.test_qcmr_positions import context
from tests.test_registry_data import versions

from checkedtables.assemble import assemble
from checkedtables.columns import Lane
from checkedtables.pipeline import CutPages
from checkedtables.records import CellRecords
from checkedtables.refs import Box
from checkedtables.table import TableId
from checkedtables.words import Document, Page, Word
from datadesk.core.context import Failed, Parsed, ParseResult
from datadesk.core.tables.qcmr_positions import COLUMNS, TABLE, parse

GROUPS = ("YEAR END ACTUAL", "ADOPTED BUDGET", "MONTH END ACTUAL")
FUNDS = ("General", "Other", "Total")
PRINTED = (
    *((group, fund) for group in GROUPS for fund in FUNDS),
    ("", "MONTH END ACTUAL (OVER) UNDER BUDGET"),
)


def test_each_p1_caption_is_printed_over_its_column_and_holds_no_title_or_fiscal_year() -> None:
    for run in RUNS:
        _, cut = grid_of(run)
        table = assemble(TableId(TABLE), cut, (), CellRecords((), (), 95.0)).table
        assert table is not None, run.edition
        header = cut.pages[0].header
        assert header[0].text == "TABLE P-1", run.edition
        assert header[4].text.startswith("FOR THE PERIOD ENDING"), run.edition
        assert re.fullmatch(r"FISCAL YEAR \d{4} FISCAL YEAR \d{4}", header[5].text), run.edition
        title = {word.text for line in header[:5] for word in line.words}
        fiscal = {"FISCAL", *re.findall(r"\d{4}", header[5].text)}
        bound = zip(cut.binding.columns, PRINTED, table.columns, strict=True)
        for (spec, lane), (group, own), column in bound:
            where = f"{run.edition} {spec.name}: {column.caption!r}"
            assert lane is not None, where
            assert column.caption == f"{group} {own}".strip(), where
            assert lane.caption.endswith(own), where
            assert not (title | fiscal).intersection(column.caption.split()), where
            assert re.search(spec.caption, column.caption), where


@cache
def scan_parse(run: ScanRun) -> ParseResult:
    pages = tuple(fixture_page(stem(run.edition, number)) for number in run.grid)
    return parse(Document(versions()[run.edition].sha256, pages), context(run.edition))


def scan_cut(run: ScanRun) -> CutPages:
    result = scan_parse(run)
    assert isinstance(result, Parsed), f"{run.edition}: {result}"
    (cut,) = result.cuts
    return cut


def middle(word: Word) -> float:
    return (word.box.x0 + word.box.x1) / 2


def overlap(word: Word, lane: Lane | None) -> float:
    return 0.0 if lane is None else min(word.box.x1, lane.x1) - max(word.box.x0, lane.x0)


def header_words(page: Page) -> tuple[list[Word], dict[str, Word]]:
    fund_words = sorted(
        (word for word in page.words if word.text in FUNDS), key=lambda w: w.box.top
    )
    funds = sorted(fund_words[:9], key=lambda word: word.box.x0)
    above = [word for word in page.words if word.box.bottom <= funds[0].box.top]
    by_text = {
        text: sorted((word for word in above if word.text == text), key=lambda w: w.box.x0)
        for text in ("ACTUAL", "ADOPTED", "MONTH")
    }
    anchors = {
        "prior": by_text["ACTUAL"][0],
        "adopted": by_text["ADOPTED"][0],
        "actual": by_text["MONTH"][0],
    }
    return funds, anchors


def test_each_scanned_p1_page_binds_ten_columns_under_the_captions_its_words_print() -> None:
    assert len(SCAN_RUNS) == 26
    pages = 0
    for run in SCAN_RUNS:
        for cut_page in scan_cut(run).pages:
            pages += 1
            where = f"{run.edition} page {cut_page.number}"
            page = fixture_page(stem(run.edition, cut_page.number))
            assert page.rules == (), where
            funds, anchors = header_words(page)
            assert [word.text for word in funds] == [*FUNDS] * 3, where
            lanes = {spec.name: lane for spec, lane in cut_page.binding.columns}
            assert [name for name, lane in lanes.items() if lane is not None] == [
                column.name for column in COLUMNS
            ], where
            for column, word in zip(COLUMNS, funds, strict=False):
                under = max(lanes, key=lambda name: overlap(word, lanes[name]))
                assert under == column.name, f"{where} {word.text} {middle(word)}"
            for group, anchor in anchors.items():
                first, last = lanes[f"{group}_general"], lanes[f"{group}_total"]
                assert first is not None and last is not None
                assert first.x0 < middle(anchor) <= last.x1, f"{where} {group}"
            (over,) = [word for word in page.words if word.text == "(OVER)"]
            variance = lanes["over_under"]
            assert variance is not None and variance.x0 < middle(over) <= variance.x1, where
    assert pages == 52


def test_each_scanned_p1_table_takes_the_captions_its_first_page_prints() -> None:
    for run in SCAN_RUNS:
        result = scan_parse(run)
        assert isinstance(result, Parsed), run.edition
        (table,) = result.tables
        captions = [column.caption for column in table.columns]
        assert captions == [f"{group} {own}".strip() for group, own in PRINTED], run.edition


def test_a_scanned_page_whose_two_groups_trade_places_gives_columns_out_of_order() -> None:
    run = SCAN_RUNS[0]
    first, second = (fixture_page(stem(run.edition, number)) for number in run.grid)
    _, anchors = header_words(first)
    line = [w for w in first.words if abs(w.box.bottom - anchors["prior"].box.bottom) < 2.0]
    prior = [w for w in line if w.text in {"YEAR", "END", "ACTUAL"} and w.box.x1 < 400.0]
    adopted = [w for w in line if w.text in {"ADOPTED", "BUDGET"}]
    assert [w.text for w in sorted(prior, key=lambda w: w.box.x0)] == ["YEAR", "END", "ACTUAL"]
    assert [w.text for w in sorted(adopted, key=lambda w: w.box.x0)] == ["ADOPTED", "BUDGET"]
    shift = middle(adopted[0]) - middle(prior[0])
    moved = {
        **{w.ref: shifted(w, shift) for w in prior},
        **{w.ref: shifted(w, -shift) for w in adopted},
    }
    swapped = replace(first, words=tuple(moved.get(w.ref, w) for w in first.words))
    result = parse(
        Document(versions()[run.edition].sha256, (swapped, second)), context(run.edition)
    )
    assert isinstance(result, Failed), result
    assert [finding.code for finding in result.findings] == ["columns_out_of_order"]


def shifted(word: Word, by: float) -> Word:
    box = word.box
    return replace(word, box=Box(box.x0 + by, box.top, box.x1 + by, box.bottom))


DASHED = re.compile(r"-(?: ?\d){1,2} ?-")


def test_a_scan_s_margin_page_number_in_dashes_joins_no_label_and_no_cell() -> None:
    dashed = 0
    for run in SCAN_RUNS:
        cut = scan_cut(run)
        for cut_page in cut.pages:
            page = fixture_page(stem(run.edition, cut_page.number))
            margin = {word.ref for word in page.words if DASHED.fullmatch(word.text)}
            dashed += len(margin)
            raws = cut_page.raws
            assert len(margin) <= 1, f"{run.edition} page {cut_page.number}"
            taken = {
                *(word.ref for raw in raws for word in raw.prefix),
                *(word.ref for line in cut_page.furniture for word in line.words),
            }
            assert margin <= taken, f"{run.edition} page {cut_page.number}"
            for raw in raws:
                labels = [word for word in raw.label_words if re.search("[A-Za-z]", word.text)]
                assert all(word.box.x1 <= labels[0].box.x0 for word in raw.prefix), raw
    assert dashed == 24
