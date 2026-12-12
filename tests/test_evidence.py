import importlib.util
import re
from decimal import Decimal
from itertools import product, takewhile
from pathlib import Path

from packages.checkedtables.tests.ink import cell_refs
from tests.test_p1_pages import fixture_page, stem
from tests.test_positions_names import (
    FY2008_Q2,
    KINDS,
    OLDER,
    old_value,
    parsed_cells,
    resolved,
    unique,
)
from tests.test_registry_data import versions

from checkedtables.refs import Box

REPO = Path(__file__).parents[1]
PROBE_TESTS = REPO / "packages" / "checkedtables" / "tests" / "test_val_probe.py"
VAL_DOSSIER = REPO / "docs" / "evidence" / "dossiers" / "VAL.md"
SECTION = "#### 3.2.1 Acceptance inputs for the new lexer"
HEADER = "| # | Input | Old `parse_amount` | Old `parse_decimal` | Column | New result |"
RESOLVED_CROPS = REPO / "docs" / "evidence" / "crops" / "qcmr_positions_resolved.tsv"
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
                assert line["read_by"] == "owner 2026-12-11", line
    corrected = {cell for cell, line in resolved().items() if line["kind"] == "corrected"}
    assert corrected == {
        (FY2008_Q2, "phl_dept_city_planning_commission", "", "adopted_total"),
        (FY2008_Q2, "phl_dept_human_services", "", "actual_general"),
        (FY2008_Q2, "phl_dept_mayors_office", "", "actual_total"),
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


def test_each_resolved_line_names_one_crop_of_its_page_in_the_city_s_file() -> None:
    header, *lines = (
        line.split("\t") for line in RESOLVED_CROPS.read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == CROP_HEADER
    crops = [dict(zip(CROP_HEADER, line, strict=True)) for line in lines]
    parsed = parsed_cells(OLDER)
    for crop in crops:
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
    drawn = unique(
        ((crop["edition"], crop["entity_id"], crop["entity_qualifier"], column), crop["page"])
        for crop in crops
        for column in crop["columns"].split(",")
    )
    assert drawn == {cell: line["page"] for cell, line in resolved().items()}
