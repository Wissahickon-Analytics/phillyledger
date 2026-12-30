import os
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from hashlib import sha256
from json import loads
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest
from pyarrow import BufferReader
from tests.collections_reports import archived
from tests.tax_reports import BIRT, REPORTS, SALES, checked
from tests.test_positions_names import ARCHIVE, MANIFEST_SHA256, OLD_RELEASE, unique
from tests.test_registry_data import REPO

from checkedtables.cells import Blank, Cell, Dash
from checkedtables.table import Table
from datadesk.core.checks.run import CheckedEdition

FIELDS = ("edition", "year", "entity_id", "label")
OLD_NAMES = {BIRT: "birt_sector", SALES: "sales_tax_sector"}
OLD_CELLS_AND_ROWS = {BIRT: (7_140, 945), SALES: (1_884, 408)}
# The old release cut the City's two sales bundles into one file for each year.
SALES_EDITIONS = (2009, 2014, 2015, 2016, 2017, 2018, 2020)
HALF = ("accounts", "net_income", "gross_receipts", "total")
# Our column of each old one: its tag, its role and how many years it is before the table's own.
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
}


def baseline_path(series: str) -> Path:
    return REPO / f"docs/evidence/baseline/{series}_2026.08.02.tsv"


def edition_and_year(series: str, name: str, first: dict[str, Any]) -> tuple[str, int]:
    if series == BIRT:
        return f"{BIRT}:{name[-4:]}-12-31:none", int(first["ctx_tax_year"])
    year = first["fiscal_year"]
    end = next(each for each in SALES_EDITIONS if each >= year)
    return f"{SALES}:{end}-06-30:none", year


def baseline_lines(series: str, name: str, cells: list[dict[str, Any]]) -> Iterator[str]:
    rows: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    for cell in cells:
        rows[cell["source_page"], cell["row_index"]].append(cell)
    for _, row in sorted(rows.items()):
        edition, year = edition_and_year(series, name, row[0])
        texts = unique(
            (
                COLUMNS[series][cell["column_tag"], cell["column_role"], year - cell["value_year"]],
                cell["value_text"],
            )
            for cell in row
        )
        ((entity, label),) = {(cell["entity_id"], cell["label"]) for cell in row}
        printed = (texts.get(column, "") for column in COLUMNS[series].values())
        yield "\t".join((edition, str(year), entity, label, *printed))


def baseline_bytes(folder: Path, series: str) -> bytes:
    data = folder / ARCHIVE / "data"
    manifest = (data / "manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == MANIFEST_SHA256
    held = re.compile(rf"resolved/collections_{OLD_NAMES[series]}_(\w+)/geometric\.parquet")
    lines = ["\t".join((*FIELDS, *COLUMNS[series].values()))]
    cells = 0
    for artifact in sorted(loads(manifest)["artifacts"], key=lambda each: each["path"]):
        if (name := held.fullmatch(artifact["path"])) is None:
            continue
        content = (data / artifact["path"]).read_bytes()
        assert sha256(content).hexdigest() == artifact["sha256"], artifact["path"]
        old = pq.read_table(BufferReader(content)).to_pylist()
        lines += baseline_lines(series, name[1], old)
        cells += len(old)
    assert (cells, len(lines) - 1) == OLD_CELLS_AND_ROWS[series]
    return "".join(f"{line}\n" for line in lines).encode()


def old_rows(series: str) -> dict[tuple[str, str], list[dict[str, str]]]:
    header, *lines = (
        line.split("\t") for line in baseline_path(series).read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == (*FIELDS, *COLUMNS[series].values())
    rows: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for line in lines:
        row = dict(zip(header, line, strict=True))
        rows[row["edition"], row["year"]].append(row)
    return rows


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
    cells: Counter[bool] = Counter()
    keys: dict[str, set[str]] = defaultdict(set)
    tables: list[tuple[str, Table]] = [
        (edition.version.edition.id(), table)
        for edition in editions
        for document in edition.parsed
        for table in document.tables
    ]
    for edition, table in tables:
        ((_, year),) = table.id.instance
        for row, theirs in zip(table.rows, old[edition, year], strict=True):
            assert row.label.printed == theirs["label"]
            keys[theirs["entity_id"]].add(str(row.key))
            for column, cell in zip(table.columns, row.cells, strict=True):
                assert shown(cell) == theirs[column.name].removeprefix("$").strip(), (
                    edition,
                    year,
                    row.key,
                    column.name,
                )
                cells[shown(cell) != ""] += 1
    assert {len(each) for each in keys.values()} == {1}
    assert len({key for each in keys.values() for key in each}) == len(keys)
    return cells


@pytest.mark.parametrize("series", [BIRT, SALES])
def test_the_baseline_is_the_pinned_old_release(series: str) -> None:
    folder = os.environ.get(OLD_RELEASE)
    if not folder:
        pytest.skip(f"set {OLD_RELEASE} to the folder of the gov-budget-data release 2026.08.02")
    assert baseline_bytes(Path(folder), series) == baseline_path(series).read_bytes()


@pytest.mark.parametrize(("series", "cells"), [(BIRT, 420), (SALES, 736)])
def test_every_cell_of_the_table_matches_the_old_release(series: str, cells: int) -> None:
    reports = [checked(report) for report in REPORTS if report.series == series]
    assert compared(series, reports)[True] == cells


@pytest.mark.enable_socket
@pytest.mark.parametrize("series", [BIRT, SALES])
def test_every_cell_of_the_archived_reports_matches_the_old_release(series: str) -> None:
    cells, _ = OLD_CELLS_AND_ROWS[series]
    assert compared(series, archived(series).values())[True] == cells
