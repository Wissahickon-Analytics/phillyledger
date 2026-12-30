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
from tests.collections_reports import pages_of, parsed, table
from tests.test_collections_city import HEADING_NOT_HELD
from tests.test_collections_common import CITY, SCHOOL
from tests.test_positions_names import ARCHIVE, MANIFEST_SHA256, OLD_RELEASE, unique

from checkedtables.cells import Amount, Blank, Cell, Dash, NotApplicable, Unreadable
from checkedtables.kinds import DashMeaning
from checkedtables.table import RowKind, Table
from checkedtables.text import normalize_label
from datadesk.core.context import Parsed
from datadesk.core.domain import EditionKey
from datadesk.core.periods import month_ending

REPO = Path(__file__).parents[1]
OLD_CELLS_ROWS_EDITIONS = {CITY: (95_380, 10_587, 143), SCHOOL: (21_272, 2_094, 142)}
UNKNOWN = ("column_1", "column_2")
ROLES = {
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
# The old release gives the School's two increases one role. The month's prints left of the year to
# date.
BY_MONTH = "month_increase_decrease"
COLUMNS = {CITY: ROLES, SCHOOL: ROLES | {BY_MONTH: ("month_increase",)}}
FIELDS = ("edition", "page", "entity_id", "entity_qualifier", "label")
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
# MSCH-Q49: page 1 of February 2017 cuts the U and the last letter of the label.
CUT_LABELS = {"SE AND OCCUPANCY TAX: CURREN": "USE AND OCCUPANCY TAX: CURRENT"}


class Difference(NamedTuple):
    edition: str
    row: str
    column: str
    prints: str
    old: str


def number_in(text: str) -> Decimal | None:
    match NUMBER.findall(text.replace(" ", "")):
        case [(opened, minus, digits)]:
            number = Decimal(digits.replace(",", ""))
            return -number if opened or minus else number
        case _:
            return None


def edition(series: str, end: date) -> str:
    return EditionKey(series, month_ending(end)).id()


def header(series: str) -> tuple[str, ...]:
    return (*FIELDS, *UNKNOWN, *COLUMNS[series])


def texts_by_role(row: list[dict[str, Any]]) -> Iterator[tuple[str, str]]:
    to_date = {cell["column_role"]: cell["column_index"] for cell in row}.get("fytd_actual", 0)
    for cell in row:
        match cell["column_role"]:
            case "unknown":
                yield UNKNOWN[cell["column_index"] - 1], cell["value_text"]
            case "increase_decrease" if cell["column_index"] < to_date:
                yield BY_MONTH, cell["value_text"]
            case role:
                yield role, cell["value_text"]


def baseline_lines(series: str, name: str, cells: list[dict[str, Any]]) -> Iterator[str]:
    rows: dict[tuple[int, int], list[dict[str, Any]]] = {}
    for cell in cells:
        rows.setdefault((cell["source_page"], cell["row_index"]), []).append(cell)
        value = None if cell["value"] is None else Decimal(str(cell["value"]))
        fused = value is None and cell["caveat_code"] == "source_nonnumeric_unresolved"
        assert fused or value == number_in(cell["value_text"]), cell
    for (page, _), row in sorted(rows.items()):
        ((entity, qualifier, label),) = {
            (cell["entity_id"], cell["entity_qualifier"] or "", cell["label"]) for cell in row
        }
        texts = unique(texts_by_role(row))
        printed = [texts.pop(column, "") for column in (*UNKNOWN, *COLUMNS[series])]
        assert texts == {}
        fields = (name, str(page), entity, qualifier, label, *printed)
        assert not any(re.search(r"[\t\r\n]", field) for field in fields), fields
        yield "\t".join(fields)


def baseline_path(series: str) -> Path:
    return REPO / f"docs/evidence/baseline/{series}_2026.08.02.tsv"


def baseline_bytes(folder: Path, series: str) -> bytes:
    data = folder / ARCHIVE / "data"
    manifest = (data / "manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == MANIFEST_SHA256
    table = series.replace("collections_", "collections_monthly_")
    held = re.compile(rf"resolved/{table}_(\d{{4}})_(\d\d)/geometric\.parquet")
    lines = ["\t".join(header(series))]
    cells = editions = 0
    for artifact in sorted(loads(manifest)["artifacts"], key=lambda each: each["path"]):
        if (month := held.fullmatch(artifact["path"])) is None:
            continue
        content = (data / artifact["path"]).read_bytes()
        assert sha256(content).hexdigest() == artifact["sha256"], artifact["path"]
        old = pq.read_table(BufferReader(content)).to_pylist()
        year, number = int(month[1]), int(month[2])
        name = edition(series, date(year, number, monthrange(year, number)[1]))
        lines += baseline_lines(series, name, old)
        cells += len(old)
        editions += 1
    assert (cells, len(lines) - 1, editions) == OLD_CELLS_ROWS_EDITIONS[series]
    return "".join(f"{line}\n" for line in lines).encode()


@cache
def old_rows(series: str) -> dict[str, list[dict[str, str]]]:
    names, *lines = (
        line.split("\t") for line in baseline_path(series).read_text(encoding="utf-8").splitlines()
    )
    assert tuple(names) == header(series)
    rows: dict[str, list[dict[str, str]]] = defaultdict(list)
    for line in lines:
        rows[line[0]].append(dict(zip(names, line, strict=True)))
    return rows


@cache
def resolved(series: str) -> tuple[dict[str, str], ...]:
    path = REPO / f"docs/evidence/resolved/{series}.tsv"
    names, *lines = (line.split("\t") for line in path.read_text(encoding="utf-8").splitlines())
    assert tuple(names) == RESOLVED_HEADER
    parsed = tuple(dict(zip(RESOLVED_HEADER, line, strict=True)) for line in lines)
    assert all(line["prints"] and line["note"] and line["read_by"] for line in parsed)
    return parsed


def series_of(name: str) -> str:
    return name.partition(":")[0]


def of_edition(rule: str, name: str) -> list[dict[str, str]]:
    return [
        line
        for line in resolved(series_of(name))
        if line["rule"] == rule and holds(line["editions"], name)
    ]


def whole_file_replaced(name: str) -> list[dict[str, str]]:
    return [line for line in of_edition("file_replaced", name) if line["columns"] == "*"]


def holds(listed: str, name: str) -> bool:
    ranges = [each.partition(" to ") for each in listed.split(", ")]
    return listed == "*" or any(first <= name <= (last or first) for first, _, last in ranges)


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
    gone = {line["old"]: line for line in of_edition("column_gone", name)}
    headings = {line["prints"]: line for line in of_edition("old_heading_row", name)}
    pages = {row.page for row in built.rows}
    columns = COLUMNS[series_of(name)]
    replaced = whole_file_replaced(name)
    old = [row for row in old_rows(series_of(name))[name] if replaced or int(row["page"]) in pages]
    for row in [row for row in old if row["label"] in headings]:
        used[headings[row["label"]]["id"]] += 1
        old.remove(row)
    new = [row for row in built.rows if row.kind is not RowKind.HEADING]
    assert replaced or [row.page for row in new] == [int(row["page"]) for row in old], name
    for mine, theirs in zip(new, old, strict=True):
        ours, other = (
            normalize_label(label).split()
            for label in (CUT_LABELS.get(mine.label.text, mine.label.text), theirs["label"])
        )
        assert ours[0] in other or other[0] in ours, (name, mine.key, theirs["label"])
        values: dict[str, str] = {}
        for role in (*UNKNOWN, *columns):
            if not (text := theirs[role]):
                continue
            if role in gone:
                assert not {*columns[role], *gone[role]["columns"].split(",")} & {*printed}
                used[gone[role]["id"]] += 1
                continue
            if role in moved:
                column = moved[role]["columns"]
                used[moved[role]["id"]] += 1
            elif role in UNKNOWN:
                column = printed[UNKNOWN.index(role)]
            elif replaced and not set(columns[role]) & set(printed):
                yield Difference(name, str(mine.key), role, "", text)
                continue
            else:
                (column,) = [each for each in columns[role] if each in printed]
            assert column not in values, (name, mine.key, column)
            values[column] = text
        for column, cell in zip(built.columns, mine.cells, strict=True):
            text, number = shown(cell)
            old_text = values.pop(column.name, "")
            if number != number_in(old_text) or (number is None and text != old_text):
                yield Difference(name, str(mine.key), column.name, text, old_text)
        assert values == {}, (name, mine.key)


def resolve(difference: Difference, used: Counter[str]) -> None:
    lines = whole_file_replaced(difference.edition) or [
        line
        for line in resolved(series_of(difference.edition))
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
        case "old_lacks_dash":
            return difference.old == "" and difference.prints == "-"
        case "old_lacks_number":
            return difference.old == "" and number_in(difference.prints) is not None
        case "old_runs_together":
            letters = iter(difference.old)
            longer = len(difference.old) > len(difference.prints)
            return longer and all(letter in letters for letter in difference.prints)
        case "file_replaced":
            return "" not in (difference.prints, difference.old)
        case "percent_for_dollars" | "dash_is_zero":
            return difference.old == difference.prints == line["prints"]
        case _:
            return False


@pytest.mark.parametrize("series", [CITY, SCHOOL])
def test_the_baseline_is_the_pinned_old_release(series: str) -> None:
    folder = os.environ.get(OLD_RELEASE)
    if not folder:
        pytest.skip(f"set {OLD_RELEASE} to the folder of the gov-budget-data release 2026.08.02")
    assert baseline_bytes(Path(folder), series) == baseline_path(series).read_bytes()


@pytest.mark.parametrize(
    ("series", "editions", "settled"),
    [
        (CITY, 16, {"marks": 74, "prior_year_birt_current": 1, "prior_year_birt_prior": 1}),
        (
            SCHOOL,
            12,
            {
                "december_2022_replaced": 16,
                "july_2014_prior_year": 10,
                "may_2026_revised_budget": 14,
                "marks": 9,
                "prior_year_dashes": 2,
                "prior_year_numbers": 4,
            },
        ),
    ],
)
def test_every_cell_of_the_table_matches_the_old_release(
    series: str, editions: int, settled: dict[str, int]
) -> None:
    used: Counter[str] = Counter()
    built = [
        end
        for end in pages_of(series)
        if (series, end) != (CITY, HEADING_NOT_HELD)
        and edition(series, end) in old_rows(series)
        and isinstance(parsed(series, end).result, Parsed)
    ]
    assert len(built) == editions
    for end in built:
        for difference in differences(edition(series, end), table(series, end), used):
            resolve(difference, used)
    assert used == settled
