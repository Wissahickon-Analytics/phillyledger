import os
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from csv import DictReader
from hashlib import sha256
from json import loads
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest
from packages.datadesk.tests.core import residency
from packages.datadesk.tests.core.residency import DETAIL, SUMMARY
from pyarrow import BufferReader
from tests.collections_reports import archived
from tests.tax_reports import BIRT, REPORTS, SALES, checked
from tests.test_positions_names import ARCHIVE, MANIFEST_SHA256, OLD_RELEASE, unique
from tests.test_registry_data import REPO

from checkedtables.cells import Blank, Cell, Dash
from checkedtables.table import Table
from datadesk.core.checks.run import CheckedEdition

FIELDS = ("edition", "year", "entity_id", "label")
OLD_NAMES = {
    BIRT: "birt_sector",
    SALES: "sales_tax_sector",
    SUMMARY: "wage_tax_residency",
    DETAIL: "wage_tax_residency",
}
OLD_CELLS_AND_ROWS = {
    BIRT: (7_140, 945),
    SALES: (1_884, 408),
    SUMMARY: (3_233, 212),
    DETAIL: (2_755, 159),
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
IN_DETAIL_ALONE = ("accounts", "nonresident", "resident")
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
    SUMMARY: {
        old: name
        for old, name in OF_RESIDENCY.items()
        if name.removesuffix("_prior1").removesuffix("_prior2") not in IN_DETAIL_ALONE
    },
    DETAIL: {
        old: name for old, name in OF_RESIDENCY.items() if not name.endswith("_change_prior1")
    },
}


def series_of(table: str) -> str:
    return residency.SERIES if table in (SUMMARY, DETAIL) else table


def baseline_path(series: str) -> Path:
    return REPO / f"docs/evidence/baseline/{series}_2026.08.02.tsv"


def edition_and_year(series: str, name: str, first: dict[str, Any]) -> tuple[str, int]:
    if series == BIRT:
        return f"{BIRT}:{name[-4:]}-12-31:none", int(first["ctx_tax_year"])
    if series != SALES:
        return residency.edition(first["fiscal_year"]), first["fiscal_year"]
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
        if series in (SUMMARY, DETAIL):
            kind = series.replace("wage_residency", "wage_tax_residency")
            old = [cell for cell in old if cell["table_type"] == kind]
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


@pytest.mark.enable_socket
@pytest.mark.parametrize("series", OLD_NAMES)
def test_every_cell_of_the_archived_reports_matches_the_old_release(series: str) -> None:
    cells, _ = OLD_CELLS_AND_ROWS[series]
    assert compared(series, archived(series_of(series)).values())[True] == cells
