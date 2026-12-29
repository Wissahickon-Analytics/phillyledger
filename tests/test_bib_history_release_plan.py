from collections import Counter
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256

import pyarrow.parquet as pq
from packages.datadesk.tests.core.test_release_plan import (
    NEXT,
    blob,
    inputs,
    parquet_rows,
    planned,
    previous_of,
)
from pyarrow import BufferReader
from tests.test_bib_history_checks import CHANGES, DATASET, WITHHELD_COLUMNS, checked
from tests.test_bib_history_names import old_cells, resolved
from tests.test_bib_history_rows import BOOKS, edition, repo, table
from tests.test_bib_history_scans import (
    COMMERCE_PERSONAL_SERVICES,
    SCAN_WITHHELD_COLUMNS,
    SCANS,
    checked_scans,
)
from tests.test_fy2007_pages import FY2007_BLOCKED
from tests.test_fy2013_counts import before_decision_64
from tests.test_positions_checks import checked_80
from tests.test_positions_names import as_number, unique
from tests.test_positions_release_plan import (
    BLANK_NOTE,
    CORRECTED_NOTE,
    PINNED_76_DATA_FILES,
    manifest_of,
    seventy_six,
)
from tests.test_registry_data import versions
from tests.test_release_plan import CHECKS_HEADER

from checkedtables.cells import Reading
from checkedtables.records import CorrectedReading
from checkedtables.table import RowKind
from datadesk.core.release.diff import key_of
from datadesk.core.release.encode import decode_csv
from datadesk.core.release.plan import ReleasePlanned, plan_release
from datadesk.core.release.rows import DERIVED, ReleaseRow
from phillyledger.manifest import FileFormat, FileRole, WithheldCells

P1 = "qcmr_positions"
YEARS = tuple(sorted((*BOOKS, *SCANS)))
Cell = tuple[str, str, str]
Shown = tuple[Decimal | None, str | None]
ROWS = 26_852
BLANK_ROWS = 17
PINNED_DATA_FILES = {
    "bib_obligation_history.parquet": (
        "ac0d3c35cb918227c3dc0ae78502a44246a7089a19acae320823d3c1ba16d4d8"
    ),
    "bib_obligation_history.csv": (
        "96250dbcabb6d74d1a2c610a1c03164b2c2c7a0727e8e8ac48ab5293f5cfcbb8"
    ),
    "bib_obligation_history.checks.parquet": (
        "bbb083557ae4ae893f6952073f65eb5913df99f05b57b6e2696a2f068ef911ea"
    ),
}
# Fact 11: the rows that a later book prints as the earlier book's adopted budget, by the later
# book.
RESTATED = {2026: 263, 2027: 290}


@cache
def release() -> ReleasePlanned:
    books = (*checked().values(), *checked_scans().values())
    editions = (*checked_80().values(), *books)
    datasets = before_decision_64(repo().catalog.datasets)
    return planned(plan_release(inputs(editions, previous_of(seventy_six()), NEXT, datasets)))


def rows_files(release: ReleasePlanned) -> tuple[tuple[ReleaseRow, ...], ...]:
    return parquet_rows(release, DATASET), decode_csv(blob(release, f"{DATASET}.csv"))


def withheld() -> set[Cell]:
    return {
        (edition(year), str(row.key), column)
        for (year, entity), columns in {**WITHHELD_COLUMNS, **SCAN_WITHHELD_COLUMNS}.items()
        for row in table(year).rows
        if row.entity == entity and row.kind is not RowKind.HEADING
        for column in columns
    }


def approved() -> dict[Cell, Shown]:
    cells: dict[Cell, Shown] = {
        cell: (shown.value, shown.text) for cell, shown in old_cells(YEARS).items()
    }
    lines = {**resolved("H13"), **resolved("H14")}
    assert Counter(line["kind"] for line in lines.values()) == {
        "blank": 17,
        "missed": 5,
        "unread": 1,
        "corrected": 1,
    }
    for cell, line in lines.items():
        match line["kind"]:
            case "blank":
                assert cell not in cells, cell
                cells[cell] = (None, None)
            case "missed":
                assert cell not in cells, cell
                cells[cell] = (as_number(line["printed"]), line["printed"])
            case "unread":
                assert cells[cell] == (None, line["other_printed"]), cell
                cells[cell] = (as_number(line["printed"]), line["printed"])
            case "corrected":
                value, text = cells[cell]
                assert text == line["other_printed"], cell
                cells[cell] = (value, line["printed"])
            case kind:
                raise AssertionError((cell, kind))
    return cells


def test_the_plan_releases_the_19_books() -> None:
    books = {**checked(), **checked_scans()}
    assert sorted(books) == list(YEARS)
    assert [year for year, each in books.items() if not each.gate.passed] == []
    manifest = manifest_of(release())
    assert [dataset.id for dataset in manifest.datasets] == [DATASET, P1]
    bib, p1 = manifest.datasets
    assert bib.editions == tuple(edition(year) for year in YEARS)
    for rows in rows_files(release()):
        assert len(rows) == bib.rows == ROWS
        assert sorted({row.edition_id for row in rows}) == list(bib.editions)
    assert manifest.withheld.editions == FY2007_BLOCKED
    assert manifest.previous == manifest_of(seventy_six()).release_id
    diff = release().plan.diff
    assert (diff.removed, diff.value_changed, diff.entity_changed, diff.key_changed) == ((),) * 4
    added = {change.key: change.before for change in diff.added}
    assert added == {key_of(row): None for row in parquet_rows(release(), DATASET)}
    assert (p1,) == manifest_of(seventy_six()).datasets
    assert parquet_rows(release(), P1) == parquet_rows(seventy_six())


def test_the_released_cells_are_the_approved_cells() -> None:
    cells, held = approved(), withheld()
    assert held <= set(cells)
    expected = {cell: shown for cell, shown in cells.items() if cell not in held}
    assert len(expected) == ROWS
    assert sum(shown == (None, None) for shown in expected.values()) == BLANK_ROWS
    for rows in rows_files(release()):
        found = unique(
            ((row.edition_id, row.row_key, row.column), (row.value, row.printed)) for row in rows
        )
        assert found == expected


def test_no_rows_file_holds_a_withheld_cell_and_the_manifest_lists_each_record() -> None:
    held = withheld()
    assert len(held) == 148 + 30
    for rows in rows_files(release()):
        assert {(row.edition_id, row.row_key, row.column) for row in rows} & held == set()
    checks = pq.read_table(BufferReader(blob(release(), f"{DATASET}.checks.parquet")))
    assert tuple(checks.column_names) == CHECKS_HEADER
    books = {versions()[edition(year)].sha256: edition(year) for year in YEARS}
    named = {
        (books[result["doc_sha256"]], result["row"], result["column"])
        for result in checks.to_pylist()
    }
    # Design section 8.3: the checks file names a withheld cell and never prints its value.
    assert len(named & held) == 106
    records = {
        WithheldCells(
            spec.id,
            tuple(str(row) for row in record.rows),
            record.columns,
            record.editions,
            record.reason,
        )
        for spec in before_decision_64(repo().catalog.datasets)
        for record in spec.withheld
    }
    cells = manifest_of(release()).withheld.cells
    assert set(cells) == records
    assert Counter(record.dataset for record in cells) == {P1: 7, "qcmr_cash": 1, DATASET: 12}


def test_the_newest_book_that_prints_a_budget_is_canonical() -> None:
    for rows in rows_files(release()):
        cells = {(row.edition_id, row.row_key, row.column): row for row in rows}
        superseded = set()
        for later, earlier in ((2026, 2025), (2027, 2026)):
            restated = {
                key: row
                for (book, key, column), row in cells.items()
                if (book, column) == (edition(later), "prior_adopted")
            }
            printed = {
                key: row
                for (book, key, column), row in cells.items()
                if (book, column) == (edition(earlier), "budget")
            }
            both = restated.keys() & printed.keys()
            assert len(both) == RESTATED[later]
            for key in both:
                newer, older = restated[key], printed[key]
                assert (newer.version, newer.period_start, newer.period_end) == (
                    older.version,
                    older.period_start,
                    older.period_end,
                ), key
                assert (newer.is_canonical, older.is_canonical) == (True, False), key
                superseded.add(key_of(older))
        assert {key_of(row) for row in rows if not row.is_canonical} == superseded
        derived = [row for row in rows if row.kind == DERIVED]
        assert {row.column for row in derived} == set(CHANGES)
        assert all(row.is_canonical for row in derived)


def test_the_plan_gives_the_pinned_data_files() -> None:
    pinned = {**PINNED_76_DATA_FILES, **PINNED_DATA_FILES}
    files = {file.path: str(file.sha256) for file in release().plan.files}
    assert set(files) == {*pinned, "manifest.json", "SHA256SUMS"}
    assert {path: files[path] for path in pinned} == pinned
    hashed = {path: sha256(blob(release(), path)).hexdigest() for path in pinned}
    assert hashed == pinned
    kinds = {
        f"{DATASET}.checks.parquet": (FileRole.CHECKS, FileFormat.PARQUET),
        f"{DATASET}.csv": (FileRole.ROWS, FileFormat.CSV),
        f"{DATASET}.parquet": (FileRole.ROWS, FileFormat.PARQUET),
    }
    (bib,) = [each for each in manifest_of(release()).datasets if each.id == DATASET]
    listed = sorted((f.path, f.sha256, f.size, f.role, f.format) for f in bib.files)
    assert listed == sorted(
        (path, sha, len(blob(release(), path)), *kinds[path])
        for path, sha in PINNED_DATA_FILES.items()
    )


def test_the_corrected_cell_is_the_owner_s_reading() -> None:
    corrections = {
        record.id: record
        for file in repo().records.files
        for record in file.readings
        if isinstance(record, CorrectedReading)
    }
    sha = versions()[edition(2014)].sha256
    for rows in rows_files(release()):
        (row,) = [row for row in rows if row.reading is Reading.CORRECTED]
        assert (row.edition_id, row.row_key, row.column, row.page) == (
            edition(2014),
            COMMERCE_PERSONAL_SERVICES,
            "estimate",
            73,
        )
        assert (row.value, row.printed) == (Decimal(1_816_142), ".1,816,142")
        assert row.review_id is not None
        record = corrections[row.review_id]
        assert (record.doc_sha256, record.page) == (sha, 73)
        assert (record.read_by, record.read_on) == ("owner", date(2026, 12, 14))


def test_the_note_on_the_corrected_row_of_the_budget_in_brief() -> None:
    (bib,) = [each for each in manifest_of(release()).datasets if each.id == DATASET]
    counted = [note for note in bib.notes if note.startswith("Rows ")]
    assert counted == [f"{BLANK_NOTE}: {BLANK_ROWS}.", f"{CORRECTED_NOTE}: 1."]
    assert not [note for note in bib.notes if "read on the page" in note]
