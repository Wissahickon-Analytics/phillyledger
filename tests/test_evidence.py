import importlib.util
import re
from decimal import Decimal
from itertools import product, takewhile
from pathlib import Path

import pytest
from packages.checkedtables.tests.ink import cell_refs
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
from tests.test_qcmr_names import (
    CELL_CROP_HEADER,
    CELL_CROPS,
    O3_FIXTURES,
    PERSONAL_SERVICES,
    RULE_CROP_HEADER,
    RULE_CROPS,
    RuleKind,
    assert_crop_shows_its_words,
    assert_qcmr_crop_holds_its_cell,
    cell_lines,
    cell_of,
    crop_lines,
    document_of,
    rule_lines,
    tables_of,
)
from tests.test_registry_data import versions

from checkedtables.cells import Cell
from checkedtables.records import CorrectedReading
from checkedtables.refs import Box

REPO = Path(__file__).parents[1]
PROBE_TESTS = REPO / "packages" / "checkedtables" / "tests" / "test_val_probe.py"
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
GLYPH = re.compile(r"\[(\d+)\]|(.)")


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
        (record.doc_sha256, page): int(record.turn)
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
AWAITING = 279
RULE_KINDS = {
    "old_lacks",
    "ours_lacks",
    "same_report",
    "subtotal_filed_below",
    "old_mark",
    "opening_dated_before",
    "prior_year_filed_current",
    "cutoff_moved",
    "decimal_mark",
    "zero_letter",
    "backtick",
    "old_glyph",
    "old_no_number",
}


def test_the_kinds_of_p1_are_closed() -> None:
    assert {"null_reading", "withheld", "old_misread", "same_value", "corrected"} == KINDS
    assert {str(kind) for kind in RuleKind} == RULE_KINDS


def glyph_texts(prints: str) -> set[str]:
    glyphs = (digits or char for digits, char in GLYPH.findall(prints))
    return {"".join(text) for text in product(*glyphs)}


def test_each_qcmr_line_awaits_its_read_or_prints_what_its_kind_claims() -> None:
    lines = cell_lines()
    awaiting = {key for key, line in lines.items() if not line.prints}
    assert len(lines) == AWAITING
    assert awaiting == set(lines)
    for key, line in lines.items():
        assert line.page > 0 and line.note, line
        if line.kind == "withheld":
            assert (line.new, line.value, line.review) == ("", None, ""), line
        else:
            assert line.new or line.old, line
        if key in awaiting:
            assert line.kind in {"", "withheld"} and not line.read_by, line
            continue
        assert line.kind in KINDS and line.read_by, line
        match line.kind:
            case "withheld":
                assert line.prints == line.old, line
            case "same_value":
                assert line.prints in {line.old, line.new}, line
            case "old_misread" | "null_reading":
                assert line.new in glyph_texts(line.prints), line
            case _:
                texts = glyph_texts(line.prints)
                assert len(texts) > 1 and {line.old, line.new} <= texts, line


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


def test_each_qcmr_rule_names_one_crop_of_its_page_in_the_city_s_file() -> None:
    rules = rule_lines()
    crops = unique((crop["id"], crop) for crop in crop_lines(RULE_CROPS, RULE_CROP_HEADER))
    for rule in rules:
        assert not rule.prints and not rule.read_by and rule.note, rule
        if rule.rule is RuleKind.OURS_LACKS:
            assert (rule.id in crops, rule.edition, rule.page) == (False, "", 0), rule
            continue
        crop = crops[rule.id]
        assert (crop["edition"], int(crop["page"])) == (rule.edition, rule.page), rule
    assert set(crops) <= {rule.id for rule in rules}
    held = {name for name, crop in crops.items() if not fixture_held(crop)}
    assert held == {
        rule.id
        for rule in rules
        if rule.table == PERSONAL_SERVICES and rule.edition and rule.edition not in O3_FIXTURES
    }
    for name, crop in crops.items():
        if name not in held:
            assert_crop_shows_its_words(
                crop, fixture_page(stem(crop["edition"], int(crop["page"])))
            )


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
