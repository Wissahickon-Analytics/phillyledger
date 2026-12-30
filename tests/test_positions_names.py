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
from packages.datadesk.tests.core.editions import checked_of
from packages.datadesk.tests.fixtures.p1 import (
    ALL_RUNS_TO_FY2026,
    OLDER_RUNS,
    RUNS_TO_FY2026,
    SCAN_RUNS,
    P1Run,
)
from pyarrow import BufferReader
from tests.test_positions_checks import parsed_document, repo
from tests.test_positions_release import DATASET, release_rows, rows_of, vintage
from tests.test_qcmr_positions import table_of, within

from checkedtables.cells import Amount, Blank, Cell, Unreadable
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.vintage import select_canonical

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
            "group=city_representative_with_commerce",
            "phl_rollup_city_representative_and_commerce",
            within("2007-09-30", "2008-06-30"),
        ),
        ("group=commerce_with_aviation", "phl_dept_commerce", within("2008-09-30", "2023-06-30")),
        (
            "dept=phl_dept_streets",
            "phl_dept_streets_transportation",
            within("2013-09-30", "2017-06-30"),
        ),
        (
            "group=streets_with_sanitation",
            "phl_rollup_streets_and_sanitation",
            within("2017-09-30", "2025-06-30"),
        ),
    )
    for edition in editions
}
DEPARTMENT = re.compile(r"(?:breakdown=(?P<qualifier>civilian|uniform)\|)?dept=(?P<id>[a-z0-9_]+)")
WITHHELD = {
    (edition, entity, "", column)
    for editions, entities in (
        (within("2023-09-30", "2024-06-30"), ("phl_dept_commerce", "phl_dept_aviation")),
        (within("2024-09-30", "2025-06-30"), ("phl_dept_office_of_education",)),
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
SCAN_SHA = "dd05f1236aeb94dd0abd5eec080efee193daf95b175103213da8c1b73ca51d7b"
SIDEWAYS_SHA = "0edf29b301d57421afa3f2fbb9b559f44079db62c88f384fcd7b0b193609ad5d"
LABELED_PAGES = {
    ("qcmr:2021-09-30:none", FIRST_SHA, 35),
    ("qcmr:2021-09-30:none", FIRST_SHA, 36),
    ("qcmr:2026-06-30:none", LAST_SHA, 33),
    ("qcmr:2026-06-30:none", LAST_SHA, 34),
    ("qcmr:2009-06-30:none", SCAN_SHA, 34),
    ("qcmr:2009-06-30:none", SCAN_SHA, 35),
    ("qcmr:2014-03-31:none", SIDEWAYS_SHA, 43),
    ("qcmr:2014-03-31:none", SIDEWAYS_SHA, 44),
}
TEXTRACT_LABELS = {
    ("qcmr:2009-06-30:none", "Off.of Supportive Housing"): "Off. of Supportive Housing",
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
OLDER = (*SCAN_RUNS, *OLDER_RUNS)
FY2008_Q2 = "qcmr:2007-12-31:none"
BLANK = {
    (edition, entity, "", "over_under")
    for edition in within("2009-09-30", "2010-06-30")
    for entity in (
        "phl_dept_office_of_arts_and_culture",
        "phl_dept_office_of_human_resources",
        "phl_dept_office_of_the_inspector_general",
    )
}
LETTERS: dict[OldCell, tuple[str, Decimal]] = {
    ("qcmr:2007-09-30:none", "phl_dept_register_of_wills", "", "adopted_other"): ("O", Decimal(0)),
    (FY2008_Q2, "phl_dept_office_of_innovation_and_technology", "", "prior_total"): (
        "12B",
        Decimal(128),
    ),
    ("qcmr:2009-09-30:none", "phl_dept_capital_program_office", "", "actual_total"): (
        "Q",
        Decimal(0),
    ),
}
WITHHELD_WITH_A_READING: OldCell = (
    "qcmr:2013-03-31:none",
    "phl_dept_district_attorney",
    "",
    "prior_total",
)
RESOLVED = REPO / "docs" / "evidence" / "resolved" / "qcmr_positions.tsv"
RESOLVED_HEADER = (
    "edition",
    "entity_id",
    "entity_qualifier",
    "column",
    "page",
    "old",
    "new",
    "value",
    "review_id",
    "prints",
    "kind",
    "note",
    "read_by",
)
KINDS = {"null_reading", "withheld", "old_misread", "same_value", "corrected"}
Shown = tuple[str, int, Decimal | None, str | None, str]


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


def old_value(cell: OldCell, text: str) -> Decimal:
    if cell in LETTERS:
        letters, value = LETTERS[cell]
        assert text == letters, (cell, text)
        return value
    return as_number(text)


def baseline_lines(edition: str, cells: list[dict[str, Any]]) -> list[str]:
    rows: dict[int, list[dict[str, Any]]] = {}
    for cell in cells:
        rows.setdefault(cell["row_index"], []).append(cell)
    lines = []
    for _, row in sorted(rows.items()):
        (head,) = {
            (cell["entity_id"], cell["entity_qualifier"] or "", cell["label"]) for cell in row
        }
        texts = unique(
            (COLUMNS[(cell["column_role"], cell["column_tag"])], cell["value_text"]) for cell in row
        )
        for cell in row:
            column = COLUMNS[(cell["column_role"], cell["column_tag"])]
            value = old_value((edition, *head[:2], column), cell["value_text"])
            assert Decimal(cell["value"]) == value, cell
        fields = (edition, *head, *(texts.get(column, "") for column in COLUMNS.values()))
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
    for run in ALL_RUNS_TO_FY2026:
        parser = "textract_geometric" if run in SCAN_RUNS else "geometric"
        path = f"resolved/{old_document(run.edition)}/{parser}.parquet"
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
    newer = {run.edition for run in RUNS_TO_FY2026}
    assert Counter(edition in newer for edition, _, _ in rows) == {True: 1_174, False: 3_474}
    cells = {
        (*row, column): text
        for row, values in rows.items()
        for column, text in zip(COLUMNS.values(), values, strict=True)
    }
    assert {cell for cell, text in cells.items() if not text} == BLANK
    return {cell: text for cell, text in cells.items() if text}


def baseline_of(runs: Iterable[P1Run]) -> dict[OldCell, str]:
    editions = {run.edition for run in runs}
    return {cell: text for cell, text in baseline().items() if cell[0] in editions}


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
    editions = {run.edition for run in RUNS_TO_FY2026}
    released = unique(
        ((row.edition_id, *old_key(row.edition_id, row.row_key), row.column), row)
        for row in release_rows()
        if row.edition_id in editions
    )
    old = baseline_of(RUNS_TO_FY2026)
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


def parsed_cells(runs: Iterable[P1Run]) -> dict[OldCell, tuple[int, Cell]]:
    return unique(
        ((run.edition, *old_key(run.edition, str(row.key)), column.name), (row.page, cell))
        for run in runs
        for table in (table_of(run.edition),)
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
    )


def test_every_parsed_cell_matches_the_pinned_old_release() -> None:
    parsed = parsed_cells(RUNS_TO_FY2026)
    old = baseline_of(RUNS_TO_FY2026)
    assert len(parsed) == 11_740
    assert set(parsed) == set(old)
    unequal = [
        (key, page, cell, old[key])
        for key, (page, cell) in parsed.items()
        if not isinstance(cell, Amount)
        or (cell.printed, cell.text) != (as_number(old[key]), old[key])
    ]
    assert unequal == []


def resolved() -> dict[OldCell, dict[str, str]]:
    header, *lines = (
        line.split("\t") for line in RESOLVED.read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == RESOLVED_HEADER
    return unique(
        ((edition, entity, qualifier, column), dict(zip(RESOLVED_HEADER, line, strict=True)))
        for line in lines
        for edition, entity, qualifier, column in (line[:4],)
    )


def resolved_as_shown(line: dict[str, str]) -> Shown:
    value = Decimal(line["value"]) if line["value"] else None
    return line["old"], int(line["page"]), value, line["new"], line["review_id"]


def shown(cell: Cell) -> tuple[Decimal | None, str, str]:
    match cell:
        case Amount(printed=printed, text=text, review_id=review):
            return printed, text, review or ""
        case Unreadable(text=text, accepted_by=str(review)):
            return None, text, review
        case _:
            pytest.fail(f"a {type(cell).__name__} cell shows no count")


def test_every_parsed_cell_of_the_older_editions_matches_the_old_release() -> None:
    parsed = parsed_cells(OLDER)
    old = baseline_of(OLDER)
    assert len(parsed) == 34_740
    assert sum(cell[0] == FY2008_Q2 for cell in parsed) == 600
    assert set(parsed) - set(old) == BLANK
    assert set(old) <= set(parsed)
    assert {type(parsed[cell][1]) for cell in BLANK} == {Blank}
    unequal = {
        cell: (old[cell], page, *shown(parsed_cell))
        for cell, (page, parsed_cell) in parsed.items()
        if cell in old and shown(parsed_cell)[:2] != (old_value(cell, old[cell]), old[cell])
    }
    lines = {cell: line for cell, line in resolved().items() if line["kind"] != "withheld"}
    assert unequal == {cell: resolved_as_shown(line) for cell, line in lines.items()}


@cache
def older_checked() -> tuple[CheckedEdition, ...]:
    return tuple(checked_of([parsed_document(run.edition) for run in OLDER], repo()))


@cache
def older_release_rows() -> tuple[ReleaseRow, ...]:
    return select_canonical(
        vintage(),
        [row for each in older_checked() if each.gate.passed for row in rows_of(each)],
        {},
    )


def withheld_reasons() -> dict[OldCell, str]:
    return unique(
        ((edition, *old_key(edition, str(row)), column), record.reason)
        for record in repo().catalog.dataset(DATASET).withheld
        for edition in record.editions
        for row in record.rows
        for column in record.columns
    )


def test_every_released_cell_of_the_older_editions_matches_the_old_release() -> None:
    checked = older_checked()
    assert [each.version.edition.id() for each in checked if not each.gate.passed] == []
    released = unique(
        ((row.edition_id, *old_key(row.edition_id, row.row_key), row.column), row)
        for row in older_release_rows()
    )
    releasing = list(OLDER)
    old = baseline_of(releasing)
    lines = resolved()
    assert len(lines) == 304
    reasons = withheld_reasons()
    withheld = {cell for cell in reasons if cell[0] in {run.edition for run in releasing}}
    assert len(released) == 34_452
    assert set(released) - set(old) == BLANK
    assert {(released[cell].value, released[cell].printed) for cell in BLANK} == {(None, None)}
    assert set(old) - set(released) == withheld
    assert len(withheld) == 288
    named = {cell for cell, line in lines.items() if line["kind"] == "withheld"}
    assert named == withheld - {WITHHELD_WITH_A_READING}
    of_the_reading = lines[WITHHELD_WITH_A_READING]
    assert of_the_reading["kind"] == "same_value"
    assert of_the_reading["note"].endswith("The release holds no row of the cell (decision 64).")
    parsed = parsed_cells(releasing)
    assert {
        cell: (lines[cell]["old"], lines[cell]["note"], int(lines[cell]["page"])) for cell in named
    } == {cell: (old[cell], reasons[cell], parsed[cell][0]) for cell in named}
    unequal = {
        cell: (old[cell], row.page, row.value, row.printed, row.review_id or "")
        for cell, row in released.items()
        if cell in old and (row.value, row.printed) != (old_value(cell, old[cell]), old[cell])
    }
    assert unequal == {
        cell: resolved_as_shown(line) for cell, line in lines.items() if cell not in withheld
    }


def spaced(text: str) -> str:
    return " ".join(text.split())


def labeled() -> list[dict[str, str]]:
    header, *lines = (line.split("\t") for line in LABELED.read_text(encoding="utf-8").splitlines())
    assert tuple(header) == LABELED_HEADER
    return [dict(zip(LABELED_HEADER, line, strict=True)) for line in lines]


def labeled_rows() -> tuple[ReleaseRow, ...]:
    return (*older_release_rows(), *release_rows())


def unders() -> dict[tuple[str, str], str]:
    labels = {(row.edition_id, row.row_key): row.label_printed for row in labeled_rows()}
    found: dict[tuple[str, str], str] = {}
    for edition in {edition for edition, _ in labels}:
        rows = table_of(edition).rows
        roots = {row.key for row in rows if row.parent is None}
        for row in rows:
            parent = row.parent
            under = "" if parent is None or parent in roots else labels[(edition, str(parent))]
            found[(edition, str(row.key))] = spaced(under)
    return found


def labeled_cells() -> list[tuple[dict[str, str], re.Match[str], ReleaseRow]]:
    under = unders()
    on_page: dict[tuple[str, str, int], list[ReleaseRow]] = {}
    for row in labeled_rows():
        on_page.setdefault((row.edition_id, row.doc_sha256, row.page), []).append(row)
    found = []
    for record in labeled():
        where = (record["edition"], record["sha256"], int(record["page"]))
        page = on_page.get(where, [])
        label = spaced(record["row_label"])
        named = (spaced(record["under"]), TEXTRACT_LABELS.get((record["edition"], label), label))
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
    assert len(records) == len(set(found)) == 240
    ten = set(COLUMNS.values())
    assert {where: list(rows.values()) for where, rows in shape.items()} == {
        where: [ten] * 3 for where in LABELED_PAGES
    }
    for shas in ({FIRST_SHA, LAST_SHA}, {SCAN_SHA, SIDEWAYS_SHA}):
        labels = {spaced(record["row_label"]) for record in records if record["sha256"] in shas}
        assert {"Civilian", "TOTAL ALL FUNDS"} <= labels
    assert {
        (record["edition"], spaced(record["row_label"]))
        for record in records
        if (record["edition"], spaced(record["row_label"])) in TEXTRACT_LABELS
    } == set(TEXTRACT_LABELS)


def test_each_labeled_record_names_its_fund_in_fund_caption() -> None:
    funds: Counter[str] = Counter()
    for record, _, cell in labeled_cells():
        assert record["fund_caption"] == FUND_CAPTIONS[cell.column], (record, cell.column)
        funds[record["fund_caption"]] += 1
    assert funds == {"General": 72, "Other": 72, "Total": 72, "": 24}
