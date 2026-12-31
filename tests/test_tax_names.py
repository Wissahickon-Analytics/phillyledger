import os
import re
from calendar import monthrange
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from csv import DictReader
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256
from json import loads
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest
from packages.datadesk.tests.core import residency
from packages.datadesk.tests.core.editions import repo
from packages.datadesk.tests.core.residency import DETAIL, SUMMARY
from pyarrow import BufferReader
from tests.collections_reports import archived
from tests.tax_reports import BIRT, REPORTS, SALES, checked
from tests.test_collections_names import holds
from tests.test_positions_names import ARCHIVE, MANIFEST_SHA256, OLD_RELEASE, unique
from tests.test_registry_data import REPO
from tests.test_rtt import ENDS
from tests.test_rtt import checked as checked_transfers

from checkedtables.cells import Blank, Cell, Dash
from checkedtables.table import RowKind, Table
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.release.plan import edition_rows
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.tables.rtt import DATASET as RTT

OLD_NAMES = {
    BIRT: "birt_sector",
    SALES: "sales_tax_sector",
    SUMMARY: "wage_tax_residency",
    DETAIL: "wage_tax_residency",
    RTT: "realty_transfer_tax",
}
OLD_CELLS_AND_LINES = {
    BIRT: (7_140, 945),
    SALES: (1_884, 408),
    SUMMARY: (3_233, 212),
    DETAIL: (2_755, 159),
    RTT: (24_476, 2_918 + 252),
}
# RTT-Q32: a property table prints Mixed Use twice from September 2024, under Non-residential and
# under Residential, with other numbers on each line. The old release names both lines alike.
MIXED_USE = "phl_rtt_property_mixed_use"
MIXED_USE_LINES = {
    "class=mixed_use|section=non_residential",
    "class=mixed_use|section=residential",
}
# The old release cut the City's two sales bundles into one file for each year.
SALES_EDITIONS = (2009, 2014, 2015, 2016, 2017, 2018, 2020)
HALF = ("accounts", "net_income", "gross_receipts", "total")
YEARS = ("", "_prior1", "_prior2")
OF_YEAR = {
    ("distinct_accounts", "year_actual"): "accounts",
    ("nonresident_total", "year_actual"): "nonresident",
    ("nonresident_pct", "year_actual"): "nonresident_share",
    ("resident_total", "year_actual"): "resident",
    ("resident_pct", "year_actual"): "resident_share",
    ("resident_nonresident_total", "year_actual"): "combined",
}
OF_CHANGE = {
    ("nonresident_total", "increase_decrease"): "nonresident_change",
    ("nonresident_pct", "pct_change"): "nonresident_share_change",
    ("resident_total", "increase_decrease"): "resident_change",
    ("resident_pct", "pct_change"): "resident_share_change",
}
OF_RESIDENCY = {
    (*old, back): f"{name}{at}"
    for names, years in ((OF_YEAR, YEARS), (OF_CHANGE, YEARS[:2]))
    for back, at in enumerate(years)
    for old, name in names.items()
}
YEARS_OF_COLUMNS = "value_year"
APART = {-1: "a year earlier", 1: "a year later", 2: "two years later"}
IN_DETAIL_ALONE = ("accounts", "nonresident", "resident")
OF_TRANSFER = {
    "period_actual": "",
    "fytd_actual": "",
    "year_actual": "",
    "period_prior_year": "_prior1",
    "fytd_prior_year": "_prior1",
    "prior_year_actual": "_prior1",
    "period_prior2_year": "_prior2",
}
OF_TRANSFER_CHANGE = {"increase_decrease": "change", "pct_change": "pct"}
OF_PAIR = {"records": "records", "local_tax": "tax"}
# Our column of each old one: its tag, its role and how many years it is before the table's own. For
# realty transfer the role alone says the year, and the last part is 1 in the grid of three months.
COLUMNS = {
    BIRT: {(tag, "year_actual", 0): tag for tag in HALF}
    | {(tag, "year_actual", 1): f"{tag}_prior" for tag in HALF},
    SALES: {
        ("entities", "year_actual", 0): "entities",
        ("local_tax", "year_actual", 0): "local_tax",
        ("share_of_total", "pct_of_total", 0): "share",
        ("local_tax", "prior_year_actual", 1): "local_tax_prior1",
        ("local_tax", "prior2_year_actual", 2): "local_tax_prior2",
        ("local_tax", "prior3_year_actual", 3): "local_tax_prior3",
        ("Current vs prior", "pct_change", 0): "pct_current",
        ("Prior vs prior 2", "pct_change", 0): "pct_prior1",
        ("Prior 2 vs prior 3", "pct_change", 0): "pct_prior2",
        ("3-year annualized", "pct_change", 0): "annualized",
        ("local_tax", "increase_decrease", 0): "change",
    },
    SUMMARY: {
        old: name
        for old, name in OF_RESIDENCY.items()
        if name.removesuffix("_prior1").removesuffix("_prior2") not in IN_DETAIL_ALONE
    },
    DETAIL: {
        old: name for old, name in OF_RESIDENCY.items() if not name.endswith("_change_prior1")
    },
    RTT: {
        (f"month_{nth}_{old}", "period_actual", 1): f"{of}_month{nth}"
        for nth in (1, 2, 3)
        for old, of in OF_PAIR.items()
    }
    | {(old, "period_actual", 1): f"{of}_quarter" for old, of in OF_PAIR.items()}
    | {
        (old, role, 0): f"{of}{suffix}"
        for role, suffix in OF_TRANSFER.items()
        for old, of in OF_PAIR.items()
    }
    | {
        (f"{old}{against}", role, 0): f"{of}_{name}{back}"
        for against, back in (("", 1), ("_vs_prior", 1), ("_vs_prior2", 2))
        for role, name in OF_TRANSFER_CHANGE.items()
        for old, of in OF_PAIR.items()
    },
}


def series_of(table: str) -> str:
    return residency.SERIES if table in (SUMMARY, DETAIL) else table


def baseline_path(series: str) -> Path:
    return REPO / f"docs/evidence/baseline/{series}_2026.08.02.tsv"


def header(series: str) -> tuple[str, ...]:
    """Name the columns of a baseline, whose second says which table of its edition a row is in."""
    table = "table" if series == RTT else "year"
    return "edition", table, "entity_id", "label", *dict.fromkeys(COLUMNS[series].values())


def edition_and_table(series: str, name: str, first: dict[str, Any]) -> tuple[str, str]:
    if series == RTT:
        year, month = map(int, name.split("_"))
        zone, form = first["table_type"].removeprefix("realty_transfer_tax_").split("_", 1)
        end = date(year, month, monthrange(year, month)[1])
        return f"{RTT}:{end}:none", f"rtt_{form}|zone={zone}"
    if series == BIRT:
        return f"{BIRT}:{name[-4:]}-12-31:none", first["ctx_tax_year"]
    year = first["fiscal_year"]
    if series != SALES:
        return residency.edition(year), str(year)
    end = next(each for each in SALES_EDITIONS if each >= year)
    return f"{SALES}:{end}-06-30:none", str(year)


def column_of(series: str, table: str, cell: dict[str, Any]) -> str:
    grid = cell["table_type"].endswith("monthly_grid")
    place = int(grid) if series == RTT else int(table) - cell["value_year"]
    return COLUMNS[series][cell["column_tag"], cell["column_role"], place]


def number_in(text: str) -> Decimal | None:
    digits = re.sub(r"[^\d.]", "", text)
    if not digits:
        return None
    return -Decimal(digits) if text.startswith(("-", "(")) else Decimal(digits)


def old_text(cell: dict[str, Any]) -> str:
    """Return an old cell's text, which gives the number that the old release publishes."""
    value = None if cell["value"] is None else Decimal(str(cell["value"]))
    assert number_in(cell["value_text"]) == value, cell
    return cell["value_text"]


def old_unit(column: str) -> str:
    """Return the unit that the old release gives every cell of a transfer or a wage column."""
    if "pct" in column or column == "annualized":
        return "percent"
    return "count" if column.startswith("records") else "USD"


def year_line(at: tuple[str, str], columns: Iterable[str], cells: Iterable[tuple[str, int]]) -> str:
    """Return the line of a baseline with the year that the old release gives each column."""
    years = unique(sorted(set(cells)))
    held = (str(years.get(column, "")) for column in columns)
    return "\t".join((*at, "", YEARS_OF_COLUMNS, *held))


def transfer_years(name: str, cells: Iterable[dict[str, Any]]) -> Iterator[str]:
    tables: dict[tuple[str, str], list[tuple[str, int]]] = defaultdict(list)
    for cell in cells:
        at = edition_and_table(RTT, name, cell)
        column = column_of(RTT, at[1], cell)
        assert cell["value_unit"] == old_unit(column), cell
        tables[at].append((column, cell["value_year"]))
    for at, years in tables.items():
        yield year_line(at, header(RTT)[4:], years)


def baseline_lines(series: str, name: str, cells: list[dict[str, Any]]) -> Iterator[str]:
    rows: dict[tuple[int, int, int], list[dict[str, Any]]] = defaultdict(list)
    for cell in cells:
        rows[cell["source_page"], cell["table_index"], cell["row_index"]].append(cell)
    for _, row in sorted(rows.items()):
        edition, table = edition_and_table(series, name, row[0])
        texts = unique((column_of(series, table, cell), old_text(cell)) for cell in row)
        ((entity, label),) = {(cell["entity_id"], cell["label"]) for cell in row}
        printed = (texts.get(column, "") for column in header(series)[4:])
        yield "\t".join((edition, table, entity, label, *printed))


def baseline_bytes(folder: Path, series: str) -> bytes:
    data = folder / ARCHIVE / "data"
    manifest = (data / "manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == MANIFEST_SHA256
    held = re.compile(rf"resolved/collections_{OLD_NAMES[series]}_(\w+)/geometric\.parquet")
    lines = ["\t".join(header(series))]
    cells = 0
    for artifact in sorted(loads(manifest)["artifacts"], key=lambda each: each["path"]):
        if (name := held.fullmatch(artifact["path"])) is None:
            continue
        content = (data / artifact["path"]).read_bytes()
        assert sha256(content).hexdigest() == artifact["sha256"], artifact["path"]
        old = pq.read_table(BufferReader(content)).to_pylist()
        if series in (SUMMARY, DETAIL):
            kind = series.replace("wage_residency", "wage_tax_residency")
            old = [cell for cell in old if cell["table_type"] == kind]
        lines += baseline_lines(series, name[1], old)
        if series == RTT:
            lines += transfer_years(name[1], old)
        cells += len(old)
    assert (cells, len(lines) - 1) == OLD_CELLS_AND_LINES[series]
    return "".join(f"{line}\n" for line in lines).encode()


def old_rows(series: str) -> dict[tuple[str, str], list[dict[str, str]]]:
    names, *lines = (
        line.split("\t") for line in baseline_path(series).read_text(encoding="utf-8").splitlines()
    )
    assert tuple(names) == header(series)
    rows: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for line in lines:
        rows[line[0], line[1]].append(dict(zip(names, line, strict=True)))
    return rows


def resolved_labels(table: str) -> dict[tuple[str, str], tuple[str, str]]:
    """Return each label that the old release does not hold as the page prints it, with both."""
    with (REPO / "docs/evidence/resolved/wage_residency.tsv").open(encoding="utf-8") as file:
        return {
            (line["edition"], line["row"]): (line["old_label"], line["prints"])
            for line in DictReader(file, delimiter="\t")
            if line["table"] == table
        }


def shown(cell: Cell) -> str:
    match cell:
        case Blank():
            return ""
        case Dash():
            return "-"
        case _:
            return cell.text.removeprefix("$").strip()


def compared(series: str, editions: Iterable[CheckedEdition]) -> Counter[bool]:
    """Hold each cell to the old release's text, and each old entity to one row key."""
    old = old_rows(series)
    resolved = resolved_labels(series)
    met: set[tuple[str, str]] = set()
    cells: Counter[bool] = Counter()
    keys: dict[str, set[str]] = defaultdict(set)
    tables: list[tuple[str, str, Table]] = [
        (edition.version.edition.id(), str(edition.version.edition.period.end.year), table)
        for edition in editions
        for document in edition.parsed
        for table in document.tables
        if table.id.name == series
    ]
    for edition, newest, table in tables:
        year = next((value for _, value in table.id.instance), newest)
        for row, theirs in zip(table.rows, old[edition, year], strict=True):
            label = theirs["label"], theirs["label"]
            if (at := (edition, str(row.key))) in resolved:
                met.add(at)
                label = resolved[at]
            assert (theirs["label"], row.label.printed) == label
            keys[theirs["entity_id"]].add(str(row.key))
            for column, cell in zip(table.columns, row.cells, strict=True):
                assert shown(cell) == theirs[column.name].removeprefix("$").strip(), (
                    edition,
                    year,
                    row.key,
                    column.name,
                )
                cells[shown(cell) != ""] += 1
    assert met == set(resolved)
    assert {len(each) for each in keys.values()} == {1}
    assert len({key for each in keys.values() for key in each}) == len(keys)
    return cells


@cache
def listed_differences(series: str) -> tuple[dict[str, str], ...]:
    path = REPO / f"docs/evidence/resolved/{series}.tsv"
    with path.open(encoding="utf-8", newline="") as file:
        return tuple(DictReader(file, delimiter="\t"))


def mark_of(text: str) -> str:
    return "number" if re.search(r"\d", text) else text


type At = tuple[str, str, str, str]


def settled(series: str, at: At, field: str, prints: str, old: str) -> str:
    """Return the id of the one listed difference that a field of a cell or of a label is of."""
    edition, table, row, column = at
    ids = [
        line["id"]
        for line in listed_differences(series)
        if line["field"] == field
        and holds(line["editions"], edition)
        and (line["tables"] == "*" or table in line["tables"].split(","))
        and (line["rows"] == "*" or row in line["rows"].split(","))
        and column in line["columns"].split(",")
        and mark_of(old) == mark_of(line["old"])
        and (field in ("row", "unit", "value_year") or mark_of(prints) == mark_of(line["prints"]))
    ]
    assert len(ids) == 1, (at, field, prints, old)
    return ids[0]


def released_otherwise(own: ReleaseRow | None, text: str, year: str) -> Iterator[tuple[str, str]]:
    """Yield each field in which a cell's release row is not as the old release has it.

    With each comes what the old release has. A number in both is held to be the same one, and a
    number where the old release has none to be the zero of a dash.
    """
    if own is None:
        yield "row", "a row"
        return
    value = number_in(text)
    if own.value is None and value is not None:
        yield "value", text
    elif value is None and own.value is not None:
        assert ((own.printed or "").removeprefix("$").strip(), own.value) == ("-", 0), own
        yield "value", "no value"
    else:
        assert own.value == value, own
    if own.unit != old_unit(own.column):
        assert (own.unit, old_unit(own.column)) == ("transactions", "count"), own
        yield "unit", "count"
    if apart := int(year) - own.value_year:
        yield "value_year", APART[apart]


def pages_cited(series: str) -> dict[str, tuple[str, str]]:
    return {line["id"]: (line["edition"], line["page"]) for line in listed_differences(series)}


def compared_transfers(
    editions: Iterable[CheckedEdition],
) -> tuple[int, Counter[str], dict[str, set[tuple[str, str]]]]:
    """Hold each label, cell and release row to the old release, and count each difference.

    With the count comes each edition and page that shows a difference. A cell that the old release
    leaves out is held to its own print. Each old entity but Mixed Use is held to one row key, and
    each row key to one entity.
    """
    old = old_rows(RTT)
    cells = 0
    differences: Counter[str] = Counter()
    shown_on: dict[str, set[tuple[str, str]]] = defaultdict(set)
    keys: dict[str, set[str]] = defaultdict(set)

    def differ(at: At, page: int, field: str, prints: str, held: str) -> None:
        found = settled(RTT, at, field, prints, held)
        differences[found] += 1
        shown_on[found].add((at[0], str(page)))

    for edition in editions:
        name = edition.version.edition.id()
        released = {
            (name, f"{row.table}|{row.table_instance}", row.row_key, row.column): row
            for row in edition_rows(edition, repo().catalog.dataset(RTT), ())
        }
        for table in (table for document in edition.parsed for table in document.tables):
            *lines, years = old[name, str(table.id)]
            assert years["label"] == YEARS_OF_COLUMNS
            rows = [row for row in table.rows if row.kind is not RowKind.HEADING]
            (page,) = {row.page for at, row in released.items() if at[1] == str(table.id)}
            for row, theirs in zip(rows, lines, strict=True):
                keys[theirs["entity_id"]].add(str(row.key))
                columns = ["label", *(column.name for column in table.columns)]
                texts = [row.label.printed, *map(shown, row.cells)]
                for column, prints in zip(columns, texts, strict=True):
                    at = name, str(table.id), str(row.key), column
                    text = theirs[column].removeprefix("$").strip()
                    if prints != text:
                        differ(at, page, "printed", prints, text)
                    if column == "label":
                        continue
                    own = released.get(at)
                    if not text:
                        assert own is not None, at
                        assert own.value in ((0, None) if prints == "-" else (number_in(prints),))
                        continue
                    cells += 1
                    for field, held in released_otherwise(own, text, years[column]):
                        differ(at, page, field, prints, held)
    assert keys.pop(MIXED_USE) == MIXED_USE_LINES
    assert {len(each) for each in keys.values()} == {1}
    assert len({key for each in keys.values() for key in each} - MIXED_USE_LINES) == len(keys)
    return cells, differences, shown_on


@pytest.mark.parametrize("series", OLD_NAMES)
def test_the_baseline_is_the_pinned_old_release(series: str) -> None:
    folder = os.environ.get(OLD_RELEASE)
    if not folder:
        pytest.skip(f"set {OLD_RELEASE} to the folder of the gov-budget-data release 2026.08.02")
    assert baseline_bytes(Path(folder), series) == baseline_path(series).read_bytes()


@pytest.mark.parametrize(("series", "cells"), [(BIRT, 420), (SALES, 736)])
def test_every_cell_of_the_table_matches_the_old_release(series: str, cells: int) -> None:
    reports = [checked(report) for report in REPORTS if report.series == series]
    assert compared(series, reports)[True] == cells


def test_every_cell_of_the_residency_pages_matches_the_old_release() -> None:
    pages = ((2020, (1, 2)), (2021, (1,)), (2022, (2,)), (2023, (1,)))
    reports = [residency.checked(residency.document(year, *held)) for year, held in pages]
    cells = {table: compared(table, reports) for table in (SUMMARY, DETAIL)}
    assert cells == {
        SUMMARY: Counter({True: 530 + 901 + 901}),
        DETAIL: Counter({True: 848 + 953, False: 1}),
    }


def test_every_cell_of_the_transfer_pages_matches_the_old_release() -> None:
    cells, differences, _ = compared_transfers(map(checked_transfers, ENDS))
    assert (cells, differences) == (
        1_800,
        {
            "location_percents_of_2020": 24,
            "not_applicable": 24,
            "voided_run_together": 8,
            "quarter_after_june": 292,
            "dash_is_zero": 21,
            "quarter_of_the_grid": 42,
            "counts_named": 688,
        },
    )


@pytest.mark.enable_socket
def test_every_cell_of_the_archived_transfer_reports_matches_the_old_release() -> None:
    cells, differences, shown_on = compared_transfers(archived(RTT).values())
    assert cells == OLD_CELLS_AND_LINES[RTT][0]
    assert differences == {line["id"]: int(line["cells"]) for line in listed_differences(RTT)}
    assert [each for each, page in pages_cited(RTT).items() if page not in shown_on[each]] == []


@pytest.mark.enable_socket
@pytest.mark.parametrize("series", (BIRT, SALES, SUMMARY, DETAIL))
def test_every_cell_of_the_archived_reports_matches_the_old_release(series: str) -> None:
    cells, _ = OLD_CELLS_AND_LINES[series]
    assert compared(series, archived(series_of(series)).values())[True] == cells
