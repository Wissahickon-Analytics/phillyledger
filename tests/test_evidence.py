import importlib.util
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import astuple, dataclass, fields, replace
from decimal import Decimal
from hashlib import sha256
from itertools import product, takewhile
from pathlib import Path
from typing import assert_never

import pytest
from packages.checkedtables.tests.ink import cell_refs
from packages.datadesk.tests.fixtures.o3 import CANARY_RUN as O3_CANARY_RUN
from tests.test_fy2007_pages import FY2007, JUNE, MARCH
from tests.test_fy2007_pages import PAGES as PAGES_OF_2006
from tests.test_fy2008_cash_cells import OPEN, UNTESTED, recorded, signed_cells
from tests.test_p1_pages import fixture_page, stem
from tests.test_positions_checks import repo
from tests.test_positions_names import (
    FY2008_Q2,
    KINDS,
    OLDER,
    OldCell,
    old_value,
    parsed_cells,
    resolved,
    unique,
)
from tests.test_positions_release import measures_of
from tests.test_qcmr_names import (
    CASH,
    CELL_CROP_HEADER,
    CELL_CROPS,
    GLYPH,
    O3_COMPARED,
    OBLIGATIONS,
    PERSONAL_SERVICES,
    REMAP_RULES,
    RULE_CROP_HEADER,
    RULE_CROPS,
    CellLine,
    Key,
    RuleKind,
    RuleLine,
    Rules,
    assert_crop_shows_its_words,
    assert_qcmr_crop_holds_its_cell,
    cell_lines,
    cell_of,
    crop_lines,
    document_of,
    glyph_texts,
    notes,
    old_side,
    rule_lines,
    tables_of,
    target_of,
)
from tests.test_qcmr_names import repo as qcmr_repo
from tests.test_registry_data import versions

from checkedtables.cells import Amount, Cell
from checkedtables.checks.dsl import ChildrenSum, Keys, RowSum, declare
from checkedtables.checks.engine import CellKind, Outcome, Result, run_checks
from checkedtables.lines import page_lines
from checkedtables.records import (
    CellReading,
    CorrectedReading,
    PanelReading,
    ReviewedReading,
    UntestedReading,
)
from checkedtables.refs import Box
from checkedtables.table import RowKey, Table
from checkedtables.text import normalize_space
from checkedtables.words import Page
from datadesk.core.context import ParsedDocument
from datadesk.core.measures import (
    Derived,
    Meaning,
    MeasureSet,
    NotPublished,
    RowMeasure,
    Stated,
    description,
    measure_for,
    scope_for,
)
from datadesk.core.panel.reads import Reader
from datadesk.core.parse_plan import WordJob
from datadesk.core.records import WordSourcePlan
from datadesk.core.tables.catalog import entry
from datadesk.core.vocab import How, Kind, Quantity, Version, Window
from datadesk.shell.loaders.panel import READS, load_reads
from datadesk.shell.loaders.records import _WordSource
from datadesk.shell.run_panel import PANEL_PATH

REPO = Path(__file__).parents[1]
PROBE_TESTS = REPO / "packages" / "checkedtables" / "tests" / "test_val_probe.py"
QUIRKS = REPO / "docs" / "evidence" / "quirks.tsv"
COVERAGE = REPO / "docs" / "evidence" / "coverage.tsv"
DESIGN = REPO / "docs" / "design.md"
RETIRED_COMPARISON = (
    "compare_sources",
    "source_disagreement",
    "words_audit",
    "compare: SourceKind",
    "compare : SourceKind",
    "compare=",
    ".compare",
    "`compare`",
    "compared source",
    "compared to itself",
    "where a record asks",
    "source disagreement asks",
    "other source's token",
    "comparison word keys",
    "source comparison (20)",
)
VAL_DOSSIER = REPO / "docs" / "evidence" / "dossiers" / "VAL.md"
SECTION = "#### 3.2.1 Acceptance inputs for the new lexer"
HEADER = "| # | Input | Old `parse_amount` | Old `parse_decimal` | Column | New result |"
RESOLVED_CROPS = REPO / "docs" / "evidence" / "crops" / "qcmr_positions_resolved.tsv"
WORDS = REPO / "packages" / "datadesk" / "tests" / "fixtures" / "words"
CROP_HEADER = (
    "edition",
    "sha256",
    "page",
    "turn",
    "entity_id",
    "entity_qualifier",
    "columns",
    "cell_box",
    "band_box",
    "zoom_box",
    "band_dpi",
    "zoom_dpi",
)
NEEDED = ("edition", "entity_id", "column", "page", "old", "prints", "kind", "note", "read_by")
NUMBER_TEXT = re.compile(r"(?P<sign>\(|-)?(?P<digits>\d[\d,]*(?:\.\d+)?|\.\d+)\)?")


def probes() -> tuple[tuple[str, str, str, str, str], ...]:
    spec = importlib.util.spec_from_file_location("val_probe", PROBE_TESTS)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.PROBES


def code(text: str) -> str:
    return f"`` {text} ``" if "`" in text else f"`{text}`"


def table_row(number: int, probe: tuple[str, str, str, str, str]) -> str:
    text, key, old_amount, old_decimal, new = probe
    cells = (str(number), code(text), code(old_amount), code(old_decimal), key, code(new))
    return f"| {' | '.join(cells)} |"


def dossier_rows() -> list[str]:
    _, section = VAL_DOSSIER.read_text().split(f"\n{SECTION}\n", 1)
    lines = section.splitlines()
    start = lines.index(HEADER) + 2
    return list(takewhile(lambda line: line.startswith("|"), lines[start:]))


def test_val_probe_table_is_the_dossier_table() -> None:
    expected = [table_row(number, probe) for number, probe in enumerate(probes(), 1)]
    assert len(expected) == 55
    assert dossier_rows() == expected


def test_each_quirk_id_has_one_row() -> None:
    ids = [line.split("\t")[0] for line in QUIRKS.read_text(encoding="utf-8").splitlines()]
    assert [each for each, count in Counter(ids).items() if count > 1] == []


def test_no_code_design_section_or_coverage_row_names_a_compared_source() -> None:
    named = {each.name for kind in (WordSourcePlan, WordJob) for each in fields(kind)}
    assert "compare" not in named | _WordSource.model_fields.keys()
    source = REPO.glob("packages/*/src/**/*")
    texts = (*(each for each in source if each.suffix in {".py", ".toml"}), DESIGN, COVERAGE)
    found = [
        f"{path.relative_to(REPO)}: {name}"
        for path in texts
        for name in RETIRED_COMPARISON
        if name in path.read_text(encoding="utf-8")
    ]
    assert found == []


def test_each_resolved_line_has_a_known_kind_and_the_fields_its_kind_needs() -> None:
    read_on = {
        record.id: record.read_on.isoformat()
        for file in repo().records.files
        for record in file.readings
        if isinstance(record, CorrectedReading)
    }
    for cell, line in resolved().items():
        assert line["kind"] in KINDS, line
        assert all(line[field] for field in NEEDED), line
        assert line["entity_qualifier"] in {"", "civilian", "uniform"}, line
        assert int(line["page"]) > 0, line
        new = (line["new"], line["value"], line["review_id"])
        match line["kind"]:
            case "withheld":
                assert new == ("", "", ""), line
            case "null_reading":
                assert line["new"] and line["review_id"] and not line["value"], line
            case "same_value":
                assert Decimal(line["value"]) == old_value(cell, line["old"]), line
                assert line["new"] != line["old"], line
            case "old_misread":
                assert Decimal(line["value"]) != old_value(cell, line["old"]), line
            case "corrected":
                assert line["value"] and line["review_id"], line
                assert line["read_by"] == f"owner {read_on[line['review_id']]}", line
    corrected = {cell for cell, line in resolved().items() if line["kind"] == "corrected"}
    assert corrected == {
        (FY2008_Q2, "phl_dept_city_planning_commission", "", "adopted_total"),
        (FY2008_Q2, "phl_dept_district_attorney", "", "prior_total"),
        (FY2008_Q2, "phl_dept_human_services", "", "actual_general"),
        (FY2008_Q2, "phl_dept_l_and_i_zoning_board_of_adjustment", "", "adopted_total"),
        (FY2008_Q2, "phl_dept_mayors_office", "", "actual_total"),
        (FY2008_Q2, "phl_dept_public_property", "", "actual_general"),
        (FY2008_Q2, "phl_positions_all_funds_total", "", "prior_total"),
    }


def test_each_resolved_line_prints_what_its_kind_claims() -> None:
    for line in resolved().values():
        match line["kind"]:
            case "withheld":
                assert line["prints"] == line["old"], line
            case "same_value":
                assert line["prints"] in {line["old"], line["new"]}, line
            case "old_misread":
                assert line["prints"] == line["new"], line
            case "corrected":
                assert line["old"] == line["new"], line
                assert any(digits for digits, _ in GLYPH.findall(line["prints"])), line
                glyphs = (digits or char for digits, char in GLYPH.findall(line["prints"]))
                texts = {"".join(text) for text in product(*glyphs)}
                assert line["old"] in texts, line
                value = format(Decimal(line["value"]), "f")
                assert value in {text.replace(",", "") for text in texts}, line
            case _:
                glyphs = (digits or char for digits, char in GLYPH.findall(line["prints"]))
                texts = {"".join(text) for text in product(*glyphs)}
                assert len(texts) > 1 and {line["old"], line["new"]} <= texts, line


def crops() -> list[dict[str, str]]:
    header, *lines = (
        line.split("\t") for line in RESOLVED_CROPS.read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == CROP_HEADER
    return [dict(zip(CROP_HEADER, line, strict=True)) for line in lines]


def turns() -> dict[tuple[str, int], int]:
    return {
        (record.doc_sha256, page): int(record.turn_of(page))
        for file in repo().records.files
        for record in file.table_pages
        for page in range(record.first, record.last + 1)
    }


def box_of(text: str) -> Box:
    return Box(*(float(side) for side in text.split(",")))


def assert_crop_holds_its_cell(
    crop: dict[str, str], parsed: dict[OldCell, tuple[int, Cell]]
) -> None:
    assert crop["sha256"] == versions()[crop["edition"]].sha256, crop
    refs = [
        ref
        for column in crop["columns"].split(",")
        for ref in cell_refs(
            parsed[(crop["edition"], crop["entity_id"], crop["entity_qualifier"], column)][1]
        )
    ]
    boxes = {
        word.ref: word.box
        for number in {ref.page for ref in refs}
        for word in fixture_page(stem(crop["edition"], number)).words
    }
    box = Box.around(boxes[ref] for ref in refs)
    sides = (box.x0, box.top, box.x1, box.bottom)
    assert crop["cell_box"] == ",".join(f"{side:.2f}" for side in sides), crop
    cell = box_of(crop["cell_box"])
    assert box_of(crop["band_box"]).contains(cell, 0), f"the band box misses its cell: {crop}"
    assert box_of(crop["zoom_box"]).contains(cell, 0), f"the zoom box misses its cell: {crop}"
    turn = turns().get((crop["sha256"], int(crop["page"])), 0)
    assert int(crop["turn"]) == turn, f"the records turn the page {turn}: {crop}"


def test_each_resolved_line_names_one_crop_of_its_page_in_the_city_s_file() -> None:
    parsed = parsed_cells(OLDER)
    for crop in crops():
        assert_crop_holds_its_cell(crop, parsed)
    drawn = unique(
        ((crop["edition"], crop["entity_id"], crop["entity_qualifier"], column), crop["page"])
        for crop in crops()
        for column in crop["columns"].split(",")
    )
    assert drawn == {cell: line["page"] for cell, line in resolved().items()}


def test_a_crop_that_misses_its_cell_is_refused() -> None:
    parsed = parsed_cells(OLDER)
    (corrected,) = [
        crop
        for crop in crops()
        if (crop["entity_id"], crop["columns"])
        == ("phl_dept_city_planning_commission", "adopted_total")
    ]
    turned = next(crop for crop in crops() if crop["turn"] == "90")
    for crop, moved, refusal in (
        (corrected, {"band_box": "1,1,5,5", "zoom_box": "1,1,5,5"}, "the band box misses"),
        (corrected, {"zoom_box": "1,1,5,5"}, "the zoom box misses"),
        (turned, {"turn": "0"}, "the records turn the page 90"),
    ):
        assert_crop_holds_its_cell(crop, parsed)
        with pytest.raises(AssertionError, match=refusal):
            assert_crop_holds_its_cell({**crop, **moved}, parsed)


# P1's lines and rules of the three QCMR tables (shape 18 of docs/plans/step-08.md).
LINE_KINDS = {
    "null_reading": 2,
    "corrected": 49,
    "old_misread": 94,
    "same_value": 52,
    "withheld": 11,
}
LINE_READERS = {
    "agent haiku 2026-12-20": 117,
    "agent opus 2026-12-20": 16,
    "agent astra 2026-12-22": 1,
    "agent astra 2026-12-28": 4,
    "agent astra 2026-12-29": 68,
    "agent opus 2026-12-29": 2,
}
OPUS_EDITIONS = frozenset({"qcmr:2007-09-30:none", "qcmr:2007-12-31:none"})
# The sha256 of the key, old text, new text, read and reader of 23 of the 25 lines of the signed
# cells that shape 6 of docs/plans/fy2008-cash.md keeps, at 69ad904. A013 and A063 have none, since
# the panel gives them the old release's number.
BLIND_READS = "b1ae9ea8bc439d74753dd56bfbe2cfdab64ec37138f83a6f3a3e29c270767fde"
RULE_KINDS = {
    "old_lacks",
    "same_report",
    "subtotal_filed_below",
    "old_mark",
    "opening_dated_before",
    "prior_year_filed_current",
    "cutoff_moved",
    "projection_dated_actual",
    "decimal_mark",
    "zero_letter",
    "backtick",
    "old_glyph",
    "old_no_number",
}


def test_the_kinds_of_p1_are_closed() -> None:
    assert {"null_reading", "withheld", "old_misread", "same_value", "corrected"} == KINDS
    assert {str(kind) for kind in RuleKind} == RULE_KINDS


def number_of(text: str) -> Decimal | None:
    found = NUMBER_TEXT.fullmatch(text)
    if found is None:
        return None
    number = Decimal(found["digits"].replace(",", ""))
    return -number if found["sign"] else number


def null_readings() -> dict[str, ReviewedReading]:
    return {
        reading.id: reading
        for file in qcmr_repo().records.files
        for reading in file.readings
        if isinstance(reading, ReviewedReading) and reading.reading is None
    }


def named_values() -> dict[str, CellReading]:
    """The records that give a value in place of OCR's: a named reader's, or the panel's."""
    signed = {cell.record_id for cell in recorded().values()}
    return {
        reading.id: reading
        for file in qcmr_repo().records.files
        for reading in file.readings
        if isinstance(reading, CorrectedReading | UntestedReading | PanelReading)
        or reading.id in signed
    }


def old_numbers() -> dict[Key, Decimal | None]:
    index = Rules(rule_lines())
    found: dict[Key, Decimal | None] = {}
    for key, cell in old_side().items():
        movers = index.covering(key, REMAP_RULES)
        at = target_of(movers[0], key) if movers else key
        assert found.get(at, cell.number) == cell.number, f"two old numbers land on {at}"
        found[at] = cell.number
    return found


def assert_line_claims(
    line: CellLine, readings: Mapping[str, CellReading], old: Decimal | None
) -> None:
    assert line.page > 0 and line.note, line
    if line.kind == "withheld":
        assert (line.new, line.value, line.review) == ("", None, ""), line
    else:
        assert line.new or line.old, line
    assert line.prints and line.read_by, f"the line has no read: {line}"
    assert line.kind in KINDS, line
    texts = glyph_texts(line.prints)
    match line.kind:
        case "withheld":
            assert line.prints == line.old, line
        case "same_value":
            assert line.prints in {line.old, line.new}, line
            assert old is not None and old == line.value, f"the old number is not ours: {line}"
        case "null_reading":
            reading = readings.get(line.review)
            assert line.value is None and reading is not None, f"no null reading: {line}"
            assert reading.reading is None, f"the reading holds a value: {line}"
            table, edition, _, _ = line.key
            held = (reading.table, reading.page, reading.seen, reading.doc_sha256)
            assert held == (table, line.page, line.new, versions()[edition].sha256), line
        case "old_misread":
            assert line.new in texts, f"the read misses ours: {line}"
            misses = line.old not in texts and all(
                old is None or number_of(text) != old for text in texts
            )
            assert misses, f"the read holds the old number: {line}"
        case "corrected":
            record = readings.get(line.review)
            assert record is not None and record.reading, f"no record gives a value: {line}"
            table, edition, row, column = line.key
            held = (record.table, record.page, record.seen, record.doc_sha256)
            place = (table, line.page, line.new, versions()[edition].sha256)
            assert held == place, f"the record is of another cell: {line}"
            assert number_of(record.reading) == line.value, f"the record gives another: {line}"
            tables = tables_of([document_of(table, edition)])
            cell = cell_of(tables[(table, edition)], row, column)
            assert isinstance(cell, Amount), line
            assert cell.review_id == record.id, f"the record is of another cell: {line}"


def test_each_qcmr_line_prints_what_its_kind_claims() -> None:
    lines = cell_lines()
    readings = null_readings()
    numbers = old_numbers()
    for key, line in lines.items():
        assert_line_claims(line, {**readings, **named_values()}, numbers.get(key))
    assert Counter(line.kind for line in lines.values()) == LINE_KINDS
    assert Counter(line.read_by for line in lines.values()) == LINE_READERS
    assert {key for key, line in lines.items() if line.read_by == "agent opus 2026-12-20"} <= {
        key
        for key, line in lines.items()
        if line.review and key[0] in CASH and key[1] in OPUS_EDITIONS
    }
    named = {line.review: line.key[0] for line in lines.values() if line.kind == "null_reading"}
    assert {name for name, table in named.items() if table in CASH} == {
        reading.id for reading in readings.values() if reading.table in CASH
    }
    assert set(named.values()) <= {*CASH, OBLIGATIONS}


def test_a_qcmr_line_whose_read_does_not_bear_out_its_kind_is_refused() -> None:
    lines = cell_lines()
    readings = null_readings()
    numbers = old_numbers()
    null = next(line for line in lines.values() if line.kind == "null_reading")
    same = next(
        line
        for line in lines.values()
        if line.kind == "same_value" and line.key[1] == "qcmr:2011-03-31:none"
    )
    misread = next(
        line
        for line in lines.values()
        if line.kind == "old_misread"
        and "." in line.new
        and len(line.old) == len(line.new)
        and number_of(line.old) is not None
    )
    both = "".join(
        mine if mine == theirs else f"[{mine}{theirs}]"
        for mine, theirs in zip(misread.new, misread.old, strict=True)
    )
    ours = number_of(misread.new)
    for line, changed, old, refusal in (
        (null, {"prints": "", "read_by": ""}, None, "the line has no read"),
        (null, {"review": "qcmr_no_such_reading"}, None, "no null reading"),
        (null, {"value": Decimal(0)}, None, "no null reading"),
        (misread, {"prints": misread.old}, numbers[misread.key], "the read misses ours"),
        (misread, {"prints": both}, numbers[misread.key], "the read holds the old number"),
        (misread, {}, ours, "the read holds the old number"),
        (same, {}, Decimal(1), "the old number is not ours"),
        (same, {"kind": "old_misread"}, numbers[same.key], "the read holds the old number"),
    ):
        assert_line_claims(line, readings, numbers.get(line.key))
        with pytest.raises(AssertionError, match=refusal):
            assert_line_claims(replace(line, **changed), readings, old)


def test_a_corrected_line_stands_on_its_record() -> None:
    lines = {line.review: line for line in cell_lines().values() if line.kind == "corrected"}
    assert len(lines) == LINE_KINDS["corrected"]
    records = named_values()
    names = {
        sheet: cell.record_id for sheet, cell in recorded().items() if sheet in {"A020", "A109"}
    }
    a020, a109 = lines[names["A020"]], lines[names["A109"]]
    twin = replace(records[a020.review], id=a109.review)
    for line, changed, held, refusal in (
        (a020, {"value": Decimal("48.8")}, records, "the record gives another"),
        (a109, {"review": ""}, records, "no record gives a value"),
        (a109, {}, null_readings(), "no record gives a value"),
        (a020, {"review": a109.review}, records, "the record is of another cell"),
        (a020, {"review": a109.review}, {a109.review: twin}, "the record is of another cell"),
    ):
        assert_line_claims(line, records, None)
        with pytest.raises(AssertionError, match=refusal):
            assert_line_claims(replace(line, **changed), held, None)


def test_an_untested_cell_has_a_corrected_line_and_no_null_line() -> None:
    lines = [line for line in cell_lines().values() if line.review in UNTESTED]
    assert {line.review: (line.kind, line.new, line.value) for line in lines} == {
        record: ("corrected", seen, Decimal(reading))
        for record, (_, seen, reading) in UNTESTED.items()
    }
    assert len(lines) == len(UNTESTED)


def test_the_lines_of_the_signed_cells_keep_their_blind_reads() -> None:
    signed = {cell.record_id for cell in signed_cells().values()} | set(OPEN.values())
    reads = sorted(
        (*line.key, line.old, line.new, line.prints, line.read_by)
        for line in cell_lines().values()
        if line.review in signed
    )
    assert len(reads) == 23
    text = "".join("\t".join(each) + "\n" for each in reads)
    assert sha256(text.encode()).hexdigest() == BLIND_READS


# The lines of FY2007 whose cell the panel does not read, since OCR reads it as printed.
NO_PANEL_READ = frozenset(
    {
        (
            "qcmr_cash_revenue",
            MARCH,
            "grid=revenue|line=collection_of_prior_year_revenue",
            "total",
        ),
        (
            "qcmr_cash_revenue",
            JUNE,
            "grid=revenue|line=total_current_revenue",
            "m12",
        ),
    }
)


def test_the_lines_of_fy2007_hold_the_panel_s_first_read_of_astra() -> None:
    text = (REPO / PANEL_PATH / READS[Reader.ASTRA]).read_text(encoding="utf-8")
    reads = load_reads(Reader.ASTRA, text, None)
    assert isinstance(reads, tuple), reads
    first = {astuple(each.cell): each.text for each in reads if each.run == 1}
    lines = {key: line for key, line in cell_lines().items() if key[1] in FY2007}
    assert Counter(edition for _, edition, _, _ in lines) == {
        "qcmr:2006-12-31:none": 4,
        "qcmr:2007-03-31:none": 48,
        "qcmr:2007-06-30:none": 22,
    }
    unread = set()
    for (table, edition, row, column), line in lines.items():
        read = first.get((versions()[edition].sha256, table, row, column))
        if read is None:
            unread.add(line.key)
            assert line.read_by == "agent opus 2026-12-29", line
            continue
        assert line.prints == read, line
        day = 28 if edition in PAGES_OF_2006 else 29
        assert line.read_by == f"agent astra 2026-12-{day}", line
    assert unread == NO_PANEL_READ


def test_each_qcmr_line_names_one_crop_of_its_cell_in_the_city_s_file() -> None:
    crops = crop_lines(CELL_CROPS, CELL_CROP_HEADER)
    drawn = unique(
        ((crop["table"], crop["edition"], crop["row"], crop["columns"]), int(crop["page"]))
        for crop in crops
    )
    assert drawn == {key: line.page for key, line in cell_lines().items()}
    for crop in crops:
        table = tables_of([document_of(crop["table"], crop["edition"])])
        cell = cell_of(table[(crop["table"], crop["edition"])], crop["row"], crop["columns"])
        page = fixture_page(stem(crop["edition"], int(crop["page"])))
        assert_qcmr_crop_holds_its_cell(crop, cell, page)


def fixture_held(crop: dict[str, str]) -> bool:
    return (WORDS / f"{stem(crop['edition'], int(crop['page']))}.py").exists()


PRINTED_WORDS = {
    "qcmr_obligations-2007-09-30-table": {"0-2": "O-2"},
    "qcmr_obligations-2007-06-30-table": {"0-2": "O-2"},
    "qcmr_personal_services-2007-03-31-table": {"0-3": "O-3"},
    "qcmr_personal_services-2007-09-30-table": {"30.": "30,"},
    "qcmr_cash_revenue-fy2014q2-report": {"FY2014": "- FY2014"},
    "qcmr_cash_expense-fy2014q2-report": {"FY2014": "- FY2014"},
    "qcmr_cash_lifecycle-fy2014q2-report": {"FY2014": "- FY2014"},
    "qcmr_cash_balances-fy2014q2-report": {"ALL": "- ALL"},
    "qcmr_obligations-zero-letter": {"o": "0"},
    "qcmr_cash_expense-subtotal-filed-below": {"3,4": "3.4", "4,7": "4.7"},
    "qcmr_cash_balances-decimal-mark": {"9,0": "9.0"},
    "qcmr_cash_lifecycle-decimal-mark": {"204,3": "204.3"},
}
RULE_READER = "agent haiku 2026-12-20"
SECOND_READ_RULES = frozenset(
    {
        "qcmr_cash_expense-subtotal-filed-below",
        "qcmr_obligations-2014-06-30-columns",
        "qcmr_obligations-component-rows",
        "qcmr_cash_balances-decimal-mark",
        "qcmr_cash_lifecycle-decimal-mark",
    }
)
TITLES_OF_2006 = frozenset(
    f"{table}-{edition}-table"
    for table in (OBLIGATIONS, PERSONAL_SERVICES)
    for edition in ("2006-09-30", "2006-12-31")
)
RULES_OF_2007 = frozenset(
    {
        *(
            f"{table}-{edition}-table"
            for table in (OBLIGATIONS, PERSONAL_SERVICES)
            for edition in ("2007-03-31", "2007-06-30")
        ),
        *(f"{table}-fy2007q4-cutoff" for table in CASH),
    }
)
RULE_READERS = (
    dict.fromkeys(SECOND_READ_RULES, "agent opus 2026-12-20")
    | dict.fromkeys(TITLES_OF_2006, "agent opus 2026-12-28")
    | dict.fromkeys(RULES_OF_2007, "agent opus 2026-12-29")
)
TEXT_HYPHEN = "\u2010"


def printed_words(rule: RuleLine, words: str) -> tuple[str, ...]:
    printed = PRINTED_WORDS.get(rule.id, {})
    return tuple(
        sorted(
            part
            for word in words.split(" ")
            for part in printed.get(word, word).replace(TEXT_HYPHEN, "-").split(" ")
        )
    )


def assert_rule_prints_its_words(rule: RuleLine, crop: dict[str, str]) -> None:
    read = {tuple(sorted(text.split(" "))) for text in glyph_texts(rule.prints)}
    shown = printed_words(rule, crop["words"])
    assert shown in read, f"the read misses the crop's words: {rule.id} {shown}"


def test_each_qcmr_rule_names_one_crop_of_its_page_in_the_city_s_file() -> None:
    rules = rule_lines()
    crops = unique((crop["id"], crop) for crop in crop_lines(RULE_CROPS, RULE_CROP_HEADER))
    for rule in rules:
        assert rule.note, rule
        crop = crops[rule.id]
        assert (crop["edition"], int(crop["page"])) == (rule.edition, rule.page), rule
        assert rule.read_by == RULE_READERS.get(rule.id, RULE_READER)
        assert_rule_prints_its_words(rule, crop)
    assert set(crops) <= {rule.id for rule in rules}
    for name, printed in PRINTED_WORDS.items():
        assert set(printed) <= set(crops[name]["words"].split(" ")), name
    held = {name for name, crop in crops.items() if not fixture_held(crop)}
    with_words = O3_COMPARED | {O3_CANARY_RUN.edition}
    assert held == {
        rule.id
        for rule in rules
        if rule.table == PERSONAL_SERVICES and rule.edition and rule.edition not in with_words
    }
    for name, crop in crops.items():
        if name not in held:
            assert_crop_shows_its_words(
                crop, fixture_page(stem(crop["edition"], int(crop["page"])))
            )


def test_a_qcmr_rule_whose_read_misses_its_crop_s_words_is_refused() -> None:
    crops = unique((crop["id"], crop) for crop in crop_lines(RULE_CROPS, RULE_CROP_HEADER))
    rules = {rule.id: rule for rule in rule_lines()}
    heading = rules["qcmr_obligations-2007-09-30-table"]
    mark = rules["qcmr_cash_revenue-decimal-mark"]
    for rule, prints in (
        (heading, heading.prints.replace("O-2", "0-2")),
        (heading, heading.prints.replace("SEPTEMBER", "DECEMBER")),
        (heading, f"{heading.prints} 2008"),
        (mark, "1.2"),
    ):
        assert_rule_prints_its_words(rule, crops[rule.id])
        with pytest.raises(AssertionError, match="the read misses the crop's words"):
            assert_rule_prints_its_words(replace(rule, prints=prints), crops[rule.id])


def test_a_qcmr_crop_that_misses_its_words_is_refused() -> None:
    (cell_crop,) = [
        crop
        for crop in crop_lines(CELL_CROPS, CELL_CROP_HEADER)
        if (crop["edition"], crop["row"], crop["columns"])
        == ("qcmr:2010-12-31:none", "grid=lifecycle|line=closing_balance", "m03")
    ]
    table = tables_of([document_of(cell_crop["table"], cell_crop["edition"])])
    cell = cell_of(
        table[(cell_crop["table"], cell_crop["edition"])],
        "grid=lifecycle|line=closing_balance",
        "m03",
    )
    page = fixture_page(stem(cell_crop["edition"], int(cell_crop["page"])))
    for moved, refusal in (
        ({"band_box": "1,1,5,5"}, "the band box misses"),
        ({"zoom_box": "1,1,5,5"}, "the zoom box misses"),
        ({"turn": "0"}, "the records turn the page 90"),
    ):
        assert_qcmr_crop_holds_its_cell(cell_crop, cell, page)
        with pytest.raises(AssertionError, match=refusal):
            assert_qcmr_crop_holds_its_cell({**cell_crop, **moved}, cell, page)
    crops = unique((crop["id"], crop) for crop in crop_lines(RULE_CROPS, RULE_CROP_HEADER))
    rule_crop = crops["qcmr_cash_lifecycle-opening-dated-before"]
    rule_page = fixture_page(stem(rule_crop["edition"], int(rule_crop["page"])))
    assert_crop_shows_its_words(rule_crop, rule_page)
    with pytest.raises(AssertionError, match="the words box shows other words"):
        words = rule_crop["words"].replace("342.1", "342.2", 1)
        assert_crop_shows_its_words({**rule_crop, "words": words}, rule_page)


# L4: the page that settles each provisional description of the QCMR tables (shape 17 of
# docs/plans/step-08.md).
DESCRIPTIONS = REPO / "docs" / "evidence" / "descriptions" / "qcmr.tsv"
DESCRIPTION_HEADER = (
    "table",
    "form",
    "column",
    "edition",
    "sha256",
    "page",
    "caption",
    "caption_box",
    "meaning",
    "sum",
    "rows",
    "read_by",
    "note",
)
# The columns that the prototype marks provisional in the provisional sets of its DECLS
# (docs/prototype/vocab/tables.py), under the form names that our eras keep.
PROVISIONAL = frozenset(
    {
        ("qcmr_obligations", "year_end", "prior_actual"),
        ("qcmr_cash_revenue", "legacy", "accrued"),
        ("qcmr_cash_revenue", "legacy", "under_over"),
        ("qcmr_cash_revenue", "legacy", "budget"),
        ("qcmr_cash_revenue", "middle", "accrued"),
        ("qcmr_cash_revenue", "middle", "estimate"),
        ("qcmr_cash_revenue", "modern", "accrued"),
        ("qcmr_cash_revenue", "modern", "not_accrued"),
        ("qcmr_cash_revenue", "modern", "estimate"),
        ("qcmr_cash_expense", "with_mergers", "vouchers_payable"),
        ("qcmr_cash_expense", "with_mergers", "encumbrances"),
        ("qcmr_cash_expense", "with_mergers", "mergers"),
        ("qcmr_cash_expense", "with_mergers", "budget"),
        ("qcmr_cash_expense", "no_mergers", "vouchers_payable"),
        ("qcmr_cash_expense", "no_mergers", "encumbrances"),
        ("qcmr_cash_expense", "no_mergers", "estimate"),
    }
)
MEANING = re.compile(r"(?P<sort>stated|derived): (?P<fields>.+)")
COMPONENTS = re.compile(r"(?P<parent>\S+=\S+) = sum of its components")
ROW_SUM = re.compile(
    r"(?P<total>[a-z0-9_]+) = (?P<first>[a-z0-9_]+)(?P<rest>(?: [+-] [a-z0-9_]+)*)"
)
TERM = re.compile(r" ([+-]) ([a-z0-9_]+)")
READ_BY = re.compile(r"(?:agent|owner) \d{4}-\d{2}-\d{2}")
SETTLES = "settles_the_description"
EMPLOYEE_BENEFITS = "dept=phl_dept_finance_employee_benefits"


@dataclass(frozen=True, slots=True)
class RowEquation:
    total: str
    terms: tuple[tuple[int, str], ...]


@dataclass(frozen=True, slots=True)
class Components:
    parent: str


Equation = RowEquation | Components


def descriptions() -> list[dict[str, str]]:
    return crop_lines(DESCRIPTIONS, DESCRIPTION_HEADER)


def meaning_of(text: str) -> Meaning:
    found = MEANING.fullmatch(text)
    assert found, f"the meaning {text!r} is not 'stated: ...' or 'derived: ...'"
    fields = dict(field.split("=", 1) for field in found["fields"].split(" "))
    if found["sort"] == "derived":
        assert set(fields) == {"how", "of"}, f"the meaning {text!r} names other fields"
        return Derived(How(fields["how"]), of=tuple(fields["of"].split(",")))
    assert {"kind", "window"} <= set(fields) <= {"kind", "window", "year", "version", "quantity"}
    quantity = fields.get("quantity")
    return Stated(
        Kind(fields["kind"]),
        Window(fields["window"]),
        year=int(fields.get("year", "0")),
        version=Version(fields.get("version", "none")),
        quantity=None if quantity is None else Quantity(quantity),
    )


def equation_of(text: str) -> Equation:
    if components := COMPONENTS.fullmatch(text):
        return Components(components["parent"])
    found = ROW_SUM.fullmatch(text)
    assert found, f"the sum {text!r} is no equation in column names"
    rest = tuple((1 if sign == "+" else -1, name) for sign, name in TERM.findall(found["rest"]))
    return RowEquation(found["total"], ((1, found["first"]), *rest))


def check_of(equation: Equation, column: str, table: Table) -> RowSum | ChildrenSum:
    match equation:
        case Components(parent=parent):
            keys = [row.key for row in table.rows if str(row.key) == parent]
            assert len(keys) == 1, f"the table holds no row {parent}"
            return ChildrenSum(SETTLES, parents=Keys(tuple(keys)), columns=(column,))
        case RowEquation(total=total, terms=terms):
            names = tuple(name for _, name in terms)
            if all(sign > 0 for sign, _ in terms):
                return RowSum(SETTLES, total=total, parts=names)
            assert terms[0][0] > 0 and all(sign < 0 for sign, _ in terms[1:]), (
                f"{equation} is no sum of one total"
            )
            return RowSum(SETTLES, total=names[0], parts=(total, *names[1:]))
        case _:
            assert_never(equation)


def relation(equation: RowEquation) -> dict[str, int]:
    found = {equation.total: 1}
    for sign, name in equation.terms:
        found[name] = found.get(name, 0) - sign
    return found


def difference(column: str, derived: Derived) -> dict[str, int]:
    first, *rest = derived.of
    return {column: 1, first: -1, **dict.fromkeys(rest, 1)}


def prints(result: Result, column: str) -> bool:
    operands = (result.total, *result.parts)
    return any(each.column == column and each.cell is CellKind.AMOUNT for each in operands)


def relates(result: Result, column: str) -> bool:
    described = (result.total.row, column)
    return any(
        each.cell is CellKind.AMOUNT and (each.row, each.column) != described
        for each in (result.total, *result.parts)
    )


def assert_relates(line: dict[str, str], equation: Equation) -> None:
    if isinstance(equation, RowEquation):
        found = relation(equation)
        others = [name for name, sign in found.items() if sign and name != line["column"]]
        assert found.get(line["column"]) and others, (
            f"the sum relates {line['column']} to no other cell: {line}"
        )


def held_rows(
    line: dict[str, str], equation: Equation, table: Table, document: ParsedDocument
) -> list[Result]:
    number = int(line["page"])
    period = document.version.edition.period
    tolerance = entry(line["table"]).checks_for(line["form"], period).default_tolerance
    checks = declare(table.id.name, tolerance=tolerance).add(
        check_of(equation, line["column"], table)
    )
    results = [r for r in run_checks((table,), (checks,)).results if r.total.page == number]
    failed = [str(r.total.row) for r in results if r.outcome is Outcome.FAIL]
    assert not failed, f"the sum does not hold on page {number} in {failed}: {line}"
    elsewhere = [str(part.row) for r in results for part in r.parts if part.page != number]
    assert not elsewhere, f"the sum reads {elsewhere} off page {number}: {line}"
    column = line["column"]
    held = [
        r for r in results if r.outcome is Outcome.PASS and prints(r, column) and relates(r, column)
    ]
    assert len(held) == int(line["rows"]) > 0, (
        f"the sum holds on {len(held)} rows of page {number} that print {column}: {line}"
    )
    return held


def rows_read(held: Sequence[Result]) -> list[RowKey]:
    return sorted({each.row for r in held for each in (r.total, *r.parts)}, key=str)


def centered(inner: Box, outer: Box) -> bool:
    return (
        outer.x0 <= (inner.x0 + inner.x1) / 2 <= outer.x1
        and outer.top <= (inner.top + inner.bottom) / 2 <= outer.bottom
    )


def overlap(box: Box, span: Box) -> float:
    return min(box.x1, span.x1) - max(box.x0, span.x0)


def value_spans(table: Table, page: Page) -> dict[str, Box]:
    boxes = {word.ref: word.box for word in page.words}
    spans = {}
    for at, column in enumerate(table.columns):
        refs = [
            ref for row in table.rows if row.page == page.number for ref in cell_refs(row.cells[at])
        ]
        if refs:
            spans[column.name] = Box.around(boxes[ref] for ref in refs)
    return spans


def assert_caption_prints(line: dict[str, str], table: Table) -> None:
    page = fixture_page(stem(line["edition"], int(line["page"])))
    sha = versions()[line["edition"]].sha256
    assert page.doc_sha256 == line["sha256"] == sha, f"the page is not the City's file: {line}"
    (column,) = [column for column in table.columns if column.name == line["column"]]
    assert column.caption == line["caption"], f"the parse binds {column.caption!r}: {line}"
    box = box_of(line["caption_box"])
    words = (word for each in page_lines(page).lines for word in each.words)
    shown = normalize_space(" ".join(word.text for word in words if centered(word.box, box)))
    assert shown == line["caption"], f"the caption box shows {shown!r}: {line}"
    spans = value_spans(table, page)
    assert box.bottom <= spans[column.name].top, f"the caption box is under its values: {line}"
    over = max(spans, key=lambda name: overlap(box, spans[name]))
    assert over == column.name and overlap(box, spans[over]) > 0, (
        f"the caption box is over the values of {over}: {line}"
    )


def assert_sum_shows(
    line: dict[str, str], equation: Equation, measures: MeasureSet, row: RowKey
) -> None:
    column = line["column"]
    if isinstance(equation, Components):
        names = {column}
    else:
        names = {equation.total, *(name for _, name in equation.terms)}
    assert column in names, f"the sum does not name {column}: {line}"
    for name in sorted(names):
        match measure_for(measures, row, name).meaning:
            case Derived(how=How.DIFFERENCE) as derived:
                wanted = difference(name, derived)
                found = relation(equation) if isinstance(equation, RowEquation) else None
                assert found in (wanted, {each: -sign for each, sign in wanted.items()}), (
                    f"the sum is not the declared difference of {name}: {line}"
                )
            case Derived() | NotPublished():
                raise AssertionError(f"{name} is declared as no sum shows it: {line}")
            case Stated():
                pass
            case unhandled:
                assert_never(unhandled)
    if isinstance(equation, RowEquation) and isinstance(
        measure_for(measures, row, column).meaning, Stated
    ):
        assert column == equation.total or (1, column) in equation.terms, (
            f"the sum shows {column} as no addend and no result: {line}"
        )


def parsed_line(line: dict[str, str]) -> tuple[ParsedDocument, Table, MeasureSet]:
    document = document_of(line["table"], line["edition"])
    tables = tables_of([document])
    assert (line["table"], line["edition"]) in tables, f"the edition parses no table: {line}"
    table = tables[(line["table"], line["edition"])]
    printed = frozenset(column.name for column in table.columns if column.printed)
    scope, _ = scope_for(document.version, table.id, printed, notes())
    return document, table, measures_of(table, scope)


def assert_line_settles(line: dict[str, str]) -> None:
    assert_page_settles(line, *parsed_line(line))


def assert_page_settles(
    line: dict[str, str], document: ParsedDocument, table: Table, measures: MeasureSet
) -> None:
    assert READ_BY.fullmatch(line["read_by"]) and line["note"], line
    number = int(line["page"])
    assert (table.era, number in table.pages) == (line["form"], True), (
        f"page {number} parses as {table.era} on pages {table.pages}: {line}"
    )
    assert_caption_prints(line, table)
    equation = equation_of(line["sum"])
    assert_relates(line, equation)
    read = rows_read(held_rows(line, equation, table, document))
    expected = description(meaning_of(line["meaning"]))
    for row in read:
        declared = description(measure_for(measures, row, line["column"]).meaning)
        assert declared == expected, f"{line['column']} is declared as {declared} on {row}: {line}"
        assert_sum_shows(line, equation, measures, row)


def assert_lines_cover(lines: Sequence[dict[str, str]]) -> None:
    named = [(line["table"], line["form"], line["column"]) for line in lines]
    assert not PROVISIONAL - set(named), f"no line settles {sorted(PROVISIONAL - set(named))}"
    assert not set(named) - PROVISIONAL, f"{sorted(set(named) - PROVISIONAL)} is not provisional"
    assert len(named) == len(set(named)) == 16, f"two lines settle one column: {sorted(named)}"


def test_each_provisional_description_is_settled_by_a_named_page() -> None:
    lines = descriptions()
    assert_lines_cover(lines)
    for line in lines:
        assert_line_settles(line)


def described(table: str, form: str, column: str) -> dict[str, str]:
    (line,) = [
        line
        for line in descriptions()
        if (line["table"], line["form"], line["column"]) == (table, form, column)
    ]
    return line


def test_l4_fails_on_a_provisional_column_with_no_line() -> None:
    lines = descriptions()
    assert_lines_cover(lines)
    for changed, refusal in (
        (lines[1:], "no line settles"),
        ([*lines, {**lines[0], "column": "adopted"}], "is not provisional"),
        ([*lines, lines[0]], "two lines settle one column"),
    ):
        with pytest.raises(AssertionError, match=refusal):
            assert_lines_cover(changed)


def test_l4_fails_on_a_line_the_page_does_not_bear_out() -> None:
    legacy = ("qcmr_cash_revenue", "legacy")
    under_over = described(*legacy, "under_over")
    accrued = described(*legacy, "accrued")
    not_accrued = described("qcmr_cash_revenue", "modern", "not_accrued")
    estimate = described("qcmr_cash_revenue", "modern", "estimate")
    prior = described("qcmr_obligations", "year_end", "prior_actual")
    for line, moved, refusal in (
        (prior, {"sum": "prior_actual = prior_actual", "rows": "68"}, "prior_actual to no other"),
        (estimate, {"sum": "estimate = estimate"}, "relates estimate to no other cell"),
        (not_accrued, {"sum": "estimate = total + not_accrued"}, "the sum does not hold"),
        (under_over, {"sum": "under_over = total - budget - accrued"}, "the sum does not hold"),
        (accrued, {"sum": "total = budget - accrued - under_over"}, "as no addend and no result"),
        (not_accrued, {"rows": "3"}, "the sum holds on 2 rows"),
        (
            under_over,
            {"meaning": "derived: how=difference of=total,budget,accrued"},
            "under_over is declared as",
        ),
        (
            accrued,
            {"meaning": "stated: kind=actual window=fiscal_year quantity=accruals"},
            "accrued is declared as",
        ),
        (not_accrued, {"caption": "Accrued"}, "the parse binds 'Not Accrued'"),
        (not_accrued, {"caption_box": estimate["caption_box"]}, "the caption box shows"),
        (not_accrued, {"form": "middle"}, "parses as modern"),
        (not_accrued, {"sha256": accrued["sha256"]}, "the page is not the City's file"),
    ):
        assert_line_settles(line)
        with pytest.raises(AssertionError, match=refusal):
            assert_line_settles({**line, **moved})


def test_l4_fails_on_a_sum_that_is_not_the_declared_difference() -> None:
    line = described("qcmr_cash_revenue", "legacy", "under_over")
    _, table, measures = parsed_line(line)
    turned = Derived(How.DIFFERENCE, of=("total", "budget", "accrued"))
    columns = tuple(
        replace(spec, meaning=turned) if spec.column == "under_over" else spec
        for spec in measures.columns
    )
    row = table.rows[0].key
    assert_sum_shows(line, equation_of(line["sum"]), measures, row)
    with pytest.raises(AssertionError, match="is not the declared difference of under_over"):
        assert_sum_shows(line, equation_of(line["sum"]), replace(measures, columns=columns), row)


def test_l4_fails_on_a_component_of_its_sum_declared_otherwise() -> None:
    line = described("qcmr_obligations", "year_end", "prior_actual")
    document, table, measures = parsed_line(line)
    (fica,) = [row.key for row in table.rows if str(row.key) == f"{EMPLOYEE_BENEFITS}|line=fica"]
    spec = measure_for(measures, fica, "prior_actual")
    assert isinstance(spec.meaning, Stated) and spec.meaning.year == -1
    turned = RowMeasure(
        fica.parts, "prior_actual", replace(spec, meaning=replace(spec.meaning, year=0))
    )
    assert_page_settles(line, document, table, measures)
    with pytest.raises(AssertionError, match=f"declared as .* on {EMPLOYEE_BENEFITS}\\|line=fica"):
        assert_page_settles(line, document, table, replace(measures, rows=(*measures.rows, turned)))
