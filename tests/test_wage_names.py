import os
import re
from calendar import monthrange
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from datetime import date
from decimal import Decimal
from hashlib import sha256
from json import loads
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest
from pyarrow import BufferReader
from tests.collections_reports import archived
from tests.test_positions_names import ARCHIVE, MANIFEST_SHA256, OLD_RELEASE
from tests.test_registry_data import REPO
from tests.wage_reports import REPORTS, SCAN, WAGE, checked

from checkedtables.cells import Blank, Unreadable
from checkedtables.checks.engine import Outcome
from checkedtables.table import Severity
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.checks.series import compare_editions

BASELINE = REPO / f"docs/evidence/baseline/{WAGE}_2026.08.02.tsv"
FIELDS = ("edition", "page", "entity_id", "label", *map(str, range(1, 10)))
MARCH_2022, SCAN_2023 = f"{WAGE}:2022-03-31:none", f"{WAGE}:2023-12-31:none"
# Page 3 of January 2016 prints these two labels over themselves (WAGE-Q43).
DOUBLED = {
    "Nursing&Personal Nursing & Personal CareFacilities Care Facilities": (
        "Nursing & Personal Care Facilities"
    ),
    "Total from Taxpayer p y Database ( (TIPS) )": "Total from Taxpayer Database (TIPS)",
}
HELD = re.compile(r"resolved/collections_wage_tax_industry_(\d{4})_(\d\d)/\w+\.parquet")


def baseline_lines(edition: str, cells: Iterable[dict[str, Any]]) -> Iterator[str]:
    rows: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    for cell in cells:
        rows[cell["source_page"], cell["row_index"]].append(cell)
    for (page, _), row in sorted(rows.items()):
        texts = [cell["value_text"] for cell in sorted(row, key=lambda each: each["column_index"])]
        ((entity, label),) = {(cell["entity_id"], cell["label"]) for cell in row}
        yield "\t".join((edition, str(page), entity, label, *texts))


def baseline_bytes(folder: Path) -> bytes:
    data = folder / ARCHIVE / "data"
    manifest = (data / "manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == MANIFEST_SHA256
    lines = ["\t".join(FIELDS)]
    for artifact in sorted(loads(manifest)["artifacts"], key=lambda each: each["path"]):
        if (month := HELD.fullmatch(artifact["path"])) is None:
            continue
        content = (data / artifact["path"]).read_bytes()
        assert sha256(content).hexdigest() == artifact["sha256"], artifact["path"]
        year, last = int(month[1]), int(month[2])
        end = date(year, last, monthrange(year, last)[1])
        old = pq.read_table(BufferReader(content)).to_pylist()
        lines += baseline_lines(f"{WAGE}:{end}:none", old)
    return "".join(f"{line}\n" for line in lines).encode()


def baseline() -> dict[tuple[str, str], list[dict[str, str]]]:
    header, *lines = (line.split("\t") for line in BASELINE.read_text(encoding="utf-8").split("\n"))
    assert (tuple(header), lines.pop()) == (FIELDS, [""])
    tables: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for line in lines:
        row = dict(zip(header, line, strict=True))
        tables[row["edition"], row["page"]].append(row)
    return tables


def plain(text: str) -> str:
    """Return a value without its spaces and its `$`, which the old release drops in 24 rows."""
    return re.sub(r"[\s$]", "", text)


def compared(editions: Iterable[CheckedEdition]) -> Counter[str]:
    """Hold each cell to the old release's text, and each old entity to one row key."""
    old = baseline()
    counts: Counter[str] = Counter()
    keys: dict[str, set[str]] = defaultdict(set)
    for edition in editions:
        for document in edition.parsed:
            for table in document.tables:
                counts["tables"] += 1
                theirs = old[edition.version.edition.id(), str(table.rows[0].page)]
                for row, line in zip(table.rows, theirs, strict=True):
                    label = DOUBLED.get(line["label"], line["label"])
                    assert row.label.printed == label
                    keys[line["entity_id"]].add(str(row.key))
                    for place, cell in enumerate(row.cells, 1):
                        printed = "" if isinstance(cell, Blank) else cell.text
                        if isinstance(cell, Unreadable) and "," in cell.text:
                            printed = cell.text.replace(",", ".")
                            counts["commas"] += 1
                        assert plain(printed) == plain(line[str(place)]), (line, place)
                        counts["cells"] += 1
    assert {len(each) for each in keys.values()} == {1}
    assert len({key for each in keys.values() for key in each}) == len(keys) == 54
    return counts


def test_the_baseline_is_the_pinned_old_release() -> None:
    folder = os.environ.get(OLD_RELEASE)
    if not folder:
        pytest.skip(f"set {OLD_RELEASE} to the folder of the gov-budget-data release 2026.08.02")
    assert baseline_bytes(Path(folder)) == BASELINE.read_bytes()


def test_every_cell_of_the_table_matches_the_old_release() -> None:
    assert compared(map(checked, REPORTS)) == {"tables": 4, "cells": 4 * 54 * 9}
    assert compared(map(checked, SCAN)) == {"tables": 2, "cells": 2 * 54 * 9, "commas": 14}


@pytest.mark.enable_socket
def test_every_cell_of_the_archived_reports_matches_the_old_release() -> None:
    counts = compared(archived(WAGE).values())
    assert counts == {"tables": 300, "cells": 300 * 54 * 9, "commas": 14}


@pytest.mark.enable_socket
def test_last_years_cells_meet_this_years_prior_columns() -> None:
    (report,) = compare_editions(list(archived(WAGE).values()), ())
    outcomes = Counter(each.result.outcome for each in report.comparisons)
    assert outcomes == {Outcome.PASS: 4_271, Outcome.FAIL: 37_957}
    assert {each.result.severity for each in report.comparisons} == {Severity.WARN}
    pairs = Counter(each.result.key.row for each in report.comparisons)
    assert len(pairs) == 54
    assert len(set(pairs.values())) == 1, "a line that split over two keys meets fewer cells"


@pytest.mark.enable_socket
def test_every_archived_report_passes_its_gate_but_for_the_unread_cells_of_the_scan() -> None:
    gates = {name: edition.gate for name, edition in archived(WAGE).items()}
    assert len(gates) == 108
    unread = Counter(found.code for found in gates.pop(SCAN_2023).findings)
    assert unread == {"unreadable_cell": 109}
    assert [name for name, gate in gates.items() if not gate.passed] == []


@pytest.mark.enable_socket
def test_the_acknowledgments_cover_the_four_sums_that_fail_and_no_other() -> None:
    # WAGE-Q46: an amount printed in a line under Health is counted in the total of Education.
    covered = {
        (edition.version.edition.id(), str(result.key.table), str(result.key.row), result.residual)
        for edition in archived(WAGE).values()
        for result, _ in edition.gate.covered
    }
    assert covered == {
        (MARCH_2022, f"{WAGE}|window={window}", f"industry={industry}", Decimal(residual))
        for window, industry, residual in (
            ("fiscal_ytd", "education", 15_976_557),
            ("fiscal_ytd", "health_and_social_services", -15_976_557),
            ("quarter", "education", 10_242_534),
            ("quarter", "health_and_social_services", -10_242_533),
        )
    }
