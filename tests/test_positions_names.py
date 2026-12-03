import os
import re
from collections import Counter
from collections.abc import Iterable
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256
from json import loads
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest
from packages.datadesk.tests.fixtures.p1 import RUNS
from pyarrow import BufferReader
from tests.test_positions_release import release_rows
from tests.test_qcmr_positions import table_of
from tests.test_registry_data import FIRST, between

from checkedtables.cells import Amount
from datadesk.core.release.rows import ReleaseRow

REPO = Path(__file__).parents[1]
BASELINE = REPO / "docs" / "evidence" / "baseline" / "qcmr_positions_2026.08.02.tsv"
OLD_RELEASE = "DATADESK_OLD_RELEASE"
ARCHIVE = "75ce4ac7aa996275e63a3c1e62a8063d4786729cd217422d67309a5b7d2a25e5"
MANIFEST_SHA256 = "1b9c558e6761e3384d63f9e564a0ff0699dfa17f4e06fea9d611ddaab942f638"
COLUMNS = {
    ("prior_year_final", "General Fund"): "prior_general",
    ("prior_year_final", "Other Funds"): "prior_other",
    ("prior_year_final", "All Funds"): "prior_total",
    ("budget_estimate", "General Fund"): "adopted_general",
    ("budget_estimate", "Other Funds"): "adopted_other",
    ("budget_estimate", "All Funds"): "adopted_total",
    ("month_actual", "General Fund"): "actual_general",
    ("month_actual", "Other Funds"): "actual_other",
    ("month_actual", "All Funds"): "actual_total",
    ("remaining_estimate", ""): "over_under",
}
HEADER = ("edition", "entity_id", "entity_qualifier", "label", *COLUMNS.values())
TOTAL_ALL_FUNDS = "phl_positions_all_funds_total"
RENAMED = {
    (edition, key): old
    for key, old, editions in (
        (
            "group=streets_with_sanitation",
            "phl_rollup_streets_and_sanitation",
            between(FIRST, "2025-06-30"),
        ),
        ("group=commerce_with_aviation", "phl_dept_commerce", between(FIRST, "2023-06-30")),
    )
    for edition in editions
}
DEPARTMENT = re.compile(r"(?:breakdown=(?P<qualifier>civilian|uniform)\|)?dept=(?P<id>[a-z0-9_]+)")
WITHHELD = {
    (edition, entity, "", column)
    for editions, entities in (
        (between("2023-09-30", "2024-06-30"), ("phl_dept_commerce", "phl_dept_aviation")),
        (between("2024-09-30", "2025-06-30"), ("phl_dept_office_of_education",)),
    )
    for edition in editions
    for entity in entities
    for column in ("prior_general", "prior_other", "prior_total")
}
LABELED = REPO / "docs" / "evidence" / "labeled" / "qcmr_positions.tsv"
LABELED_HEADER = (
    "edition",
    "sha256",
    "page",
    "under",
    "row_label",
    "group_caption",
    "fund_caption",
    "value",
    "read_by",
)
FIRST_SHA = "7c4a2e5abb00a5084cdb24fb35325cd1f2cdee42cfd9b30cf7c62c46c2f22918"
LAST_SHA = "48fd9aa936df05a28bb7f37083720afac85d1ee2a2c9a70be832382f0dc55020"
LABELED_PAGES = {
    ("qcmr:2021-09-30:none", FIRST_SHA, 35),
    ("qcmr:2021-09-30:none", FIRST_SHA, 36),
    ("qcmr:2026-06-30:none", LAST_SHA, 33),
    ("qcmr:2026-06-30:none", LAST_SHA, 34),
}
FISCAL_YEAR = re.compile(r"FISCAL YEAR (?P<year>\d{4}) (?P<caption>.+)")
FUND_CAPTIONS = {
    **{
        f"{group}_{fund}": fund.capitalize()
        for group in ("prior", "adopted", "actual")
        for fund in ("general", "other", "total")
    },
    "over_under": "",
}
NUMBER = re.compile(r"(\()?(\d{1,3}(?:,\d{3})*)(?(1)\))")
OldCell = tuple[str, str, str, str]


def as_number(text: str) -> Decimal:
    match = NUMBER.fullmatch(text)
    assert match, f"{text!r} is not a count as printed"
    count = Decimal(match[2].replace(",", ""))
    return count.copy_negate() if match[1] else count


def unique[K, V](pairs: Iterable[tuple[K, V]]) -> dict[K, V]:
    found: dict[K, V] = {}
    for key, value in pairs:
        assert key not in found, f"two rows share the key {key}"
        found[key] = value
    return found


def old_document(edition: str) -> str:
    end = date.fromisoformat(edition.split(":")[1])
    fiscal_year = end.year + 1 if end.month >= 7 else end.year
    return f"qcmr_positions_fy{fiscal_year % 100:02d}_q{(end.month - 7) % 12 // 3 + 1}"


def baseline_lines(edition: str, cells: list[dict[str, Any]]) -> list[str]:
    rows: dict[int, list[dict[str, Any]]] = {}
    for cell in cells:
        assert Decimal(cell["value"]) == as_number(cell["value_text"]), cell
        rows.setdefault(cell["row_index"], []).append(cell)
    lines = []
    for _, row in sorted(rows.items()):
        (head,) = {
            (cell["entity_id"], cell["entity_qualifier"] or "", cell["label"]) for cell in row
        }
        texts = unique(
            (COLUMNS[(cell["column_role"], cell["column_tag"])], cell["value_text"]) for cell in row
        )
        assert len(texts) == len(COLUMNS), row
        fields = (edition, *head, *(texts[column] for column in COLUMNS.values()))
        assert not any(re.search(r"[\t\r\n]", field) for field in fields), fields
        lines.append("\t".join(fields))
    return lines


def baseline_bytes(folder: Path) -> bytes:
    data = folder / ARCHIVE / "data"
    manifest = (data / "manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == MANIFEST_SHA256
    shas = unique(
        (artifact["path"], artifact["sha256"]) for artifact in loads(manifest)["artifacts"]
    )
    lines = ["\t".join(HEADER)]
    for run in RUNS:
        path = f"resolved/{old_document(run.edition)}/geometric.parquet"
        content = (data / path).read_bytes()
        assert sha256(content).hexdigest() == shas[path], path
        lines += baseline_lines(run.edition, pq.read_table(BufferReader(content)).to_pylist())
    return "".join(f"{line}\n" for line in lines).encode()


@cache
def baseline() -> dict[OldCell, str]:
    header, *lines = (
        line.split("\t") for line in BASELINE.read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == HEADER
    rows = unique(
        ((edition, entity, qualifier), values) for edition, entity, qualifier, _, *values in lines
    )
    assert len(rows) == 1_174
    return {
        (*row, column): text
        for row, values in rows.items()
        for column, text in zip(COLUMNS.values(), values, strict=True)
    }


def old_key(edition: str, key: str) -> tuple[str, str]:
    if key == "line=total_all_funds":
        return TOTAL_ALL_FUNDS, ""
    if (edition, key) in RENAMED:
        return RENAMED[(edition, key)], ""
    department = DEPARTMENT.fullmatch(key)
    assert department, f"no rule of fact 4 names the key {key} in {edition}"
    return department["id"], department["qualifier"] or ""


def test_the_baseline_is_the_pinned_old_release() -> None:
    folder = os.environ.get(OLD_RELEASE)
    if not folder:
        pytest.skip(f"set {OLD_RELEASE} to the folder of the gov-budget-data release 2026.08.02")
    assert baseline_bytes(Path(folder)) == BASELINE.read_bytes()


def test_every_released_cell_matches_the_pinned_old_release() -> None:
    released = unique(
        ((row.edition_id, *old_key(row.edition_id, row.row_key), row.column), row)
        for row in release_rows()
    )
    old = baseline()
    assert len(WITHHELD) == 36
    assert len(released) == 11_704
    assert set(released) - set(old) == set()
    assert set(old) - set(released) == WITHHELD
    unequal = [
        (key, row.page, row.value, row.printed, old[key])
        for key, row in released.items()
        if (row.value, row.printed) != (as_number(old[key]), old[key])
    ]
    assert unequal == []


def test_every_parsed_cell_matches_the_pinned_old_release() -> None:
    parsed = unique(
        ((run.edition, *old_key(run.edition, str(row.key)), column.name), (row.page, cell))
        for run in RUNS
        for table in (table_of(run.edition),)
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
    )
    old = baseline()
    assert len(parsed) == 11_740
    assert set(parsed) == set(old)
    unequal = [
        (key, page, cell, old[key])
        for key, (page, cell) in parsed.items()
        if not isinstance(cell, Amount)
        or (cell.printed, cell.text) != (as_number(old[key]), old[key])
    ]
    assert unequal == []


def spaced(text: str) -> str:
    return " ".join(text.split())


def labeled() -> list[dict[str, str]]:
    header, *lines = (line.split("\t") for line in LABELED.read_text(encoding="utf-8").splitlines())
    assert tuple(header) == LABELED_HEADER
    return [dict(zip(LABELED_HEADER, line, strict=True)) for line in lines]


def unders() -> dict[tuple[str, str], str]:
    labels = {(row.edition_id, row.row_key): row.label_printed for row in release_rows()}
    found: dict[tuple[str, str], str] = {}
    for run in RUNS:
        rows = table_of(run.edition).rows
        roots = {row.key for row in rows if row.parent is None}
        for row in rows:
            parent = row.parent
            under = "" if parent is None or parent in roots else labels[(run.edition, str(parent))]
            found[(run.edition, str(row.key))] = spaced(under)
    return found


def labeled_cells() -> list[tuple[dict[str, str], re.Match[str], ReleaseRow]]:
    under = unders()
    on_page: dict[tuple[str, str, int], list[ReleaseRow]] = {}
    for row in release_rows():
        on_page.setdefault((row.edition_id, row.doc_sha256, row.page), []).append(row)
    found = []
    for record in labeled():
        where = (record["edition"], record["sha256"], int(record["page"]))
        page = on_page.get(where, [])
        named = (spaced(record["under"]), spaced(record["row_label"]))
        cells = [
            row
            for row in page
            if (under[(row.edition_id, row.row_key)], spaced(row.label_printed)) == named
        ]
        keys = sorted({row.row_key for row in cells})
        assert len(keys) == 1, f"{record}: rows {keys}"
        heading = FISCAL_YEAR.fullmatch(spaced(record["group_caption"]))
        assert heading, f"{record}: no fiscal year line"
        captions = spaced(f"{heading['caption']} {record['fund_caption']}")
        columns = [row for row in cells if spaced(row.caption_printed) == captions]
        assert len(columns) == 1, f"{record}: columns {[row.column for row in columns]}"
        found.append((record, heading, columns[0]))
    return found


def test_each_labeled_cell_is_released_under_its_label_and_captions() -> None:
    records = labeled()
    found = []
    shape: dict[tuple[str, str, int], dict[str, set[str]]] = {}
    for record, heading, cell in labeled_cells():
        where = (record["edition"], record["sha256"], int(record["page"]))
        assert cell.value == as_number(record["value"]), (record, cell.value)
        assert cell.value_year == int(heading["year"]), (record, cell.value_year)
        found.append((cell.edition_id, cell.row_key, cell.column))
        shape.setdefault(where, {}).setdefault(cell.row_key, set()).add(cell.column)
    assert len(records) == len(set(found)) == 120
    ten = set(COLUMNS.values())
    assert {where: list(rows.values()) for where, rows in shape.items()} == {
        where: [ten] * 3 for where in LABELED_PAGES
    }
    assert {"Civilian", "TOTAL ALL FUNDS"} <= {spaced(record["row_label"]) for record in records}


def test_each_labeled_record_names_its_fund_in_fund_caption() -> None:
    funds: Counter[str] = Counter()
    for record, _, cell in labeled_cells():
        assert record["fund_caption"] == FUND_CAPTIONS[cell.column], (record, cell.column)
        funds[record["fund_caption"]] += 1
    assert funds == {"General": 36, "Other": 36, "Total": 36, "": 12}
