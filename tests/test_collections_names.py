import os
import re
from calendar import monthrange
from collections import Counter, defaultdict
from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256
from json import loads
from pathlib import Path
from typing import Any, NamedTuple

import pyarrow.parquet as pq
import pytest
from pyarrow import BufferReader
from tests.test_collections_city import HEADING_NOT_HELD, PAGES, parsed, table
from tests.test_positions_names import ARCHIVE, MANIFEST_SHA256, OLD_RELEASE, unique

from checkedtables.cells import Amount, Blank, Cell, Dash, NotApplicable, Unreadable
from checkedtables.kinds import DashMeaning
from checkedtables.table import RowKind, Table
from checkedtables.text import normalize_label
from datadesk.core.context import Parsed
from datadesk.core.domain import EditionKey
from datadesk.core.periods import month_ending

REPO = Path(__file__).parents[1]
BASELINE = REPO / "docs/evidence/baseline/collections_city_2026.08.02.tsv"
RESOLVED = REPO / "docs/evidence/resolved/collections_city.tsv"
OLD_CELLS, OLD_ROWS, OLD_EDITIONS = 95_380, 10_587, 143
UNKNOWN = ("column_1", "column_2")
COLUMNS = {
    "prior_year_final": ("prior_year_final",),
    "prior_year_budget": (),
    "budget_estimate": ("budget",),
    "budget_current_estimate": ("current_estimate", "revised_budget"),
    "month_actual": ("month",),
    "month_prior_year": ("month_prior",),
    "fytd_actual_pre_accrual": ("fytd_pre_accrual",),
    "fytd_prior_year_pre_accrual": ("fytd_prior_pre_accrual",),
    "net_accrual": ("net_accrual",),
    "net_accrual_prior_year": ("net_accrual_prior",),
    "fytd_actual": ("fytd",),
    "fytd_prior_year": ("fytd_prior",),
    "increase_decrease": ("increase",),
    "remaining_estimate": ("remaining",),
    "pct_collected": ("pct",),
}
HEADER = ("edition", "page", "entity_id", "entity_qualifier", "label", *UNKNOWN, *COLUMNS)
NUMBER = re.compile(r"(\()?(-?)([\d,]*\.?\d+)")
RESOLVED_HEADER = (
    "id",
    "rule",
    "editions",
    "rows",
    "columns",
    "old",
    "cells",
    "edition",
    "page",
    "prints",
    "note",
    "read_by",
)
MARKS = {"N/A", "NA", "#DIV/0!"}


class Difference(NamedTuple):
    edition: str
    row: str
    column: str
    prints: str
    old: str


def number_in(text: str) -> Decimal | None:
    match = NUMBER.search(text)
    if match is None:
        return None
    number = Decimal(match[3].replace(",", ""))
    return -number if match[1] or match[2] else number


def edition(end: date) -> str:
    return EditionKey("collections_city", month_ending(end)).id()


def baseline_lines(name: str, cells: list[dict[str, Any]]) -> Iterator[str]:
    rows: dict[tuple[int, int], list[dict[str, Any]]] = {}
    for cell in cells:
        rows.setdefault((cell["source_page"], cell["row_index"]), []).append(cell)
        value = None if cell["value"] is None else Decimal(cell["value"])
        assert value == number_in(cell["value_text"]), cell
    for (page, _), row in sorted(rows.items()):
        ((entity, qualifier, label),) = {
            (cell["entity_id"], cell["entity_qualifier"] or "", cell["label"]) for cell in row
        }
        texts = unique(
            (
                UNKNOWN[cell["column_index"] - 1]
                if cell["column_role"] == "unknown"
                else cell["column_role"],
                cell["value_text"],
            )
            for cell in row
        )
        printed = [texts.pop(column, "") for column in (*UNKNOWN, *COLUMNS)]
        assert texts == {}
        fields = (name, str(page), entity, qualifier, label, *printed)
        assert not any(re.search(r"[\t\r\n]", field) for field in fields), fields
        yield "\t".join(fields)


def baseline_bytes(folder: Path) -> bytes:
    data = folder / ARCHIVE / "data"
    manifest = (data / "manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == MANIFEST_SHA256
    held = re.compile(r"resolved/collections_monthly_city_(\d{4})_(\d\d)/geometric\.parquet")
    lines = ["\t".join(HEADER)]
    cells = editions = 0
    for artifact in sorted(loads(manifest)["artifacts"], key=lambda each: each["path"]):
        if (month := held.fullmatch(artifact["path"])) is None:
            continue
        content = (data / artifact["path"]).read_bytes()
        assert sha256(content).hexdigest() == artifact["sha256"], artifact["path"]
        table = pq.read_table(BufferReader(content)).to_pylist()
        year, number = int(month[1]), int(month[2])
        lines += baseline_lines(edition(date(year, number, monthrange(year, number)[1])), table)
        cells += len(table)
        editions += 1
    assert (cells, len(lines) - 1, editions) == (OLD_CELLS, OLD_ROWS, OLD_EDITIONS)
    return "".join(f"{line}\n" for line in lines).encode()


@cache
def old_rows() -> dict[str, list[dict[str, str]]]:
    header, *lines = (
        line.split("\t") for line in BASELINE.read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == HEADER
    rows: dict[str, list[dict[str, str]]] = defaultdict(list)
    for line in lines:
        rows[line[0]].append(dict(zip(HEADER, line, strict=True)))
    return rows


@cache
def resolved() -> tuple[dict[str, str], ...]:
    header, *lines = (
        line.split("\t") for line in RESOLVED.read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == RESOLVED_HEADER
    parsed = tuple(dict(zip(RESOLVED_HEADER, line, strict=True)) for line in lines)
    assert all(line["prints"] and line["note"] and line["read_by"] for line in parsed)
    return parsed


def of_edition(rule: str, name: str) -> list[dict[str, str]]:
    return [line for line in resolved() if line["rule"] == rule and holds(line["editions"], name)]


def holds(listed: str, name: str) -> bool:
    first, _, last = listed.partition(" to ")
    return listed == "*" or first <= name <= (last or first)


def shown(cell: Cell) -> tuple[str, Decimal | None]:
    match cell:
        case Amount():
            return cell.text, cell.printed
        case NotApplicable() | Unreadable(accepted_by=str()):
            return cell.text, None
        case Dash():
            return "-", Decimal(0) if cell.meaning is DashMeaning.ZERO else None
        case Blank():
            return "", None
        case _:
            raise AssertionError(cell)


def differences(name: str, built: Table, used: Counter[str]) -> Iterator[Difference]:
    printed = [column.name for column in built.columns if column.printed]
    moved = {line["old"]: line for line in of_edition("old_column", name)}
    headings = {line["prints"]: line for line in of_edition("old_heading_row", name)}
    pages = {row.page for row in built.rows}
    replaced = of_edition("file_replaced", name)
    old = [row for row in old_rows()[name] if replaced or int(row["page"]) in pages]
    for row in [row for row in old if row["label"] in headings]:
        used[headings[row["label"]]["id"]] += 1
        old.remove(row)
    new = [row for row in built.rows if row.kind is not RowKind.HEADING]
    assert replaced or [row.page for row in new] == [int(row["page"]) for row in old], name
    for mine, theirs in zip(new, old, strict=True):
        word = normalize_label(mine.label.text).split()[0]
        assert word in normalize_label(theirs["label"]).split(), (name, mine.key, theirs["label"])
        values: dict[str, str] = {}
        for role in (*UNKNOWN, *COLUMNS):
            if not (text := theirs[role]):
                continue
            if role in UNKNOWN:
                column = printed[UNKNOWN.index(role)]
            elif role in moved:
                column = moved[role]["columns"]
                used[moved[role]["id"]] += 1
            elif replaced and not set(COLUMNS[role]) & set(printed):
                yield Difference(name, str(mine.key), role, "", text)
                continue
            else:
                (column,) = [each for each in COLUMNS[role] if each in printed]
            assert column not in values, (name, mine.key, column)
            values[column] = text
        for column, cell in zip(built.columns, mine.cells, strict=True):
            text, number = shown(cell)
            other = values.pop(column.name, "")
            if number != number_in(other) or (number is None and text != other):
                yield Difference(name, str(mine.key), column.name, text, other)
        assert values == {}, (name, mine.key)


def resolve(difference: Difference, used: Counter[str]) -> None:
    lines = of_edition("file_replaced", difference.edition) or [
        line
        for line in resolved()
        if holds(line["editions"], difference.edition)
        and line["rows"] in ("*", difference.row)
        and difference.column in line["columns"].split(",")
        and settles(line, difference)
    ]
    assert len(lines) == 1, difference
    used[lines[0]["id"]] += 1


def settles(line: dict[str, str], difference: Difference) -> bool:
    match line["rule"]:
        case "old_lacks_mark":
            return difference.old == "" and difference.prints in MARKS
        case "old_lacks_number":
            return difference.old == "" and difference.prints[-1].isdigit()
        case "percent_for_dollars" | "dash_is_zero":
            return difference.old == difference.prints == line["prints"]
        case _:
            return False


def test_the_baseline_is_the_pinned_old_release() -> None:
    folder = os.environ.get(OLD_RELEASE)
    if not folder:
        pytest.skip(f"set {OLD_RELEASE} to the folder of the gov-budget-data release 2026.08.02")
    assert baseline_bytes(Path(folder)) == BASELINE.read_bytes()


def test_every_cell_of_the_table_matches_the_old_release() -> None:
    used: Counter[str] = Counter()
    built = [
        end
        for end in PAGES
        if end != HEADING_NOT_HELD
        and edition(end) in old_rows()
        and isinstance(parsed(end).result, Parsed)
    ]
    assert len(built) == 16
    for end in built:
        for difference in differences(edition(end), table(end), used):
            resolve(difference, used)
    assert used == {"marks": 74, "prior_year_birt_current": 1, "prior_year_birt_prior": 1}
