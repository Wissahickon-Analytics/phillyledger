from collections.abc import Iterable
from csv import DictReader
from dataclasses import replace
from functools import cache
from hashlib import sha256
from io import StringIO

import pyarrow.parquet as pq
from packages.datadesk.tests.core.test_release_plan import (
    DATASET,
    NEXT,
    blob,
    blocked,
    edition_id,
    inputs,
    parquet_rows,
    planned,
    previous_of,
    spec,
)
from packages.datadesk.tests.fixtures.p1 import RUNS
from pyarrow import BufferReader
from tests.test_positions_checks import (
    LAST,
    checked_with,
    finance_133,
    parsed_document,
    repo,
    table_in,
    with_records,
)
from tests.test_positions_release import WITHHELD, checked
from tests.test_release_plan import CHECKS_HEADER

from checkedtables.cells import Amount
from checkedtables.checks.engine import Outcome
from checkedtables.kinds import SourceKind
from checkedtables.records import ReviewedReading
from checkedtables.table import RowKey
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.records import EditionNote, NoteKind
from datadesk.core.release.encode import decode_csv, encode_csv, encode_parquet
from datadesk.core.release.plan import ReleaseInputs, ReleasePlanned, plan_release
from datadesk.core.release.proof import Proof
from datadesk.core.release.rows import ReleaseRow
from phillyledger.manifest import parse_manifest, vocabulary_problems

BLOCKED = "qcmr:2026-03-31:none"
RELEASE_2026_12_02 = {
    "qcmr_positions.parquet": "10eeb21f3efcc61d6d44ccf09e0edfd4c30d9094d7a27b17a68c163ac599d35c",
    "qcmr_positions.csv": "a2331b51606bb1641164ba9419802985fbc87c8bb10ed52b603e60cf255a8a72",
    "qcmr_positions.checks.parquet": (
        "b157155f22e15517fab51bad204911d5cd4ad812b8572cffa367086dd7ee3293"
    ),
}
PINNED_DATA_FILES = {
    "qcmr_positions.parquet": "5d72955b409441884c47dec51fa487dde0a20ccfa7f3a134a8dfb92614c86d48",
    "qcmr_positions.csv": "1a439c59ba0da5c71d2d7454ab98db08b6347431494d48deca226c504b5eb425",
    "qcmr_positions.checks.parquet": (
        "b157155f22e15517fab51bad204911d5cd4ad812b8572cffa367086dd7ee3293"
    ),
}


@cache
def twenty() -> ReleasePlanned:
    return planned(plan_release(inputs(checked())))


def cells_of(release: ReleasePlanned) -> set[tuple[str, str, str]]:
    rows = (*parquet_rows(release), *decode_csv(blob(release, f"{DATASET}.csv")))
    return {(row.edition_id, row.row_key, row.column) for row in rows}


def next_inputs(
    editions: Iterable[CheckedEdition], rows: Iterable[ReleaseRow] | None
) -> ReleaseInputs:
    kept = (blocked(each) if edition_id(each) == BLOCKED else each for each in editions)
    return inputs(kept, previous_of(twenty(), rows), NEXT)


def test_the_plan_of_the_20_tables_holds_11704_rows_in_each_rows_file() -> None:
    manifest = parse_manifest(blob(twenty(), "manifest.json").decode())
    text = blob(twenty(), f"{DATASET}.csv").decode()
    read = list(DictReader(StringIO(text, newline="")))
    assert len(read) == len(parquet_rows(twenty())) == 11_704
    (dataset,) = manifest.datasets
    assert (dataset.id, dataset.rows) == (DATASET, 11_704)
    assert dataset.editions == tuple(run.edition for run in RUNS)
    assert vocabulary_problems(manifest, read) == ()


def test_no_file_of_the_plan_of_the_20_tables_holds_a_withheld_cell() -> None:
    assert len(WITHHELD) == 36
    assert len(cells_of(twenty())) == 11_704
    assert cells_of(twenty()) & WITHHELD == set()
    checks = pq.read_table(BufferReader(blob(twenty(), f"{DATASET}.checks.parquet")))
    assert tuple(checks.column_names) == CHECKS_HEADER
    assert checks.num_rows == 5_476
    assert set(checks.column("outcome").to_pylist()) == {Outcome.PASS.value}


def test_two_plans_of_the_20_tables_give_identical_bytes() -> None:
    apart = check_all([parsed_document(run.edition) for run in reversed(RUNS)], repo())
    first = planned(plan_release(inputs(reversed(apart))))
    assert dict(first.blobs) == dict(twenty().blobs)
    assert first.plan == twenty().plan
    a = planned(plan_release(next_inputs(checked(), None)))
    built = next_inputs(apart, reversed(decode_csv(blob(twenty(), f"{DATASET}.csv"))))
    b = planned(plan_release(replace(built, checked=tuple(reversed(built.checked)))))
    assert dict(a.blobs) == dict(b.blobs)
    assert a.plan == b.plan
    assert parquet_rows(a) == parquet_rows(twenty())


def test_the_plan_of_the_20_tables_gives_the_pinned_data_files() -> None:
    files = {file.path: str(file.sha256) for file in twenty().plan.files}
    assert {path: files[path] for path in PINNED_DATA_FILES} == PINNED_DATA_FILES
    hashed = {path: sha256(blob(twenty(), path)).hexdigest() for path in PINNED_DATA_FILES}
    assert hashed == PINNED_DATA_FILES


def test_only_the_variance_s_window_and_period_differ_from_release_2026_12_02() -> None:
    rows = parquet_rows(twenty())
    adopted = {(row.edition_id, row.row_key): row for row in rows if row.column == "adopted_total"}

    def set_back(row: ReleaseRow) -> ReleaseRow:
        if row.column != "over_under":
            return row
        budget = adopted[(row.edition_id, row.row_key)]
        return replace(
            row,
            window=budget.window,
            period_start=budget.period_start,
            period_end=budget.period_end,
        )

    published = [set_back(row) for row in rows]
    checks = f"{DATASET}.checks.parquet"
    assert {
        f"{DATASET}.parquet": sha256(encode_parquet(published)).hexdigest(),
        f"{DATASET}.csv": sha256(encode_csv(published)).hexdigest(),
        checks: sha256(blob(twenty(), checks)).hexdigest(),
    } == RELEASE_2026_12_02


def test_a_blank_row_and_a_null_reading_row_pass_the_planner_and_read_back_from_both_formats() -> (
    None
):
    amount, blank = finance_133()
    (ref,) = amount.words
    table = table_in(parsed_document(LAST))
    finance = table.row(RowKey.of(dept="phl_dept_finance"))
    assert finance is not None
    adopted = finance.cells[[column.name for column in table.columns].index("adopted_total")]
    assert isinstance(adopted, Amount)
    (adopted_ref,) = adopted.words
    box = parsed_document(LAST).doc.page(ref.page).words[adopted_ref.index].box
    note = EditionNote(
        "blank", NoteKind.BLANK_CELL, ref.doc_sha256, ref.page, "Finance", "actual_total", "test"
    )
    null = ReviewedReading(
        "null", ref.doc_sha256, ref.page, box, SourceKind.TEXT_LAYER, adopted.text, None, "test"
    )
    edition = checked_with(blank, with_records((note,), (null,)))
    assert edition.gate.passed
    release = planned(plan_release(inputs([edition])))
    read = {
        name: {(row.row_key, row.column): row for row in rows if row.value is None}
        for name, rows in (
            ("parquet", parquet_rows(release)),
            ("csv", decode_csv(blob(release, f"{DATASET}.csv"))),
        )
    }
    assert read["parquet"] == read["csv"]
    key = str(finance.key)
    nulls = read["csv"]
    assert sorted(nulls) == [(key, "actual_total"), (key, "adopted_total")]
    blank_row, null_row = nulls[(key, "actual_total")], nulls[(key, "adopted_total")]
    assert (blank_row.printed, blank_row.review_id, blank_row.proof) == (
        None,
        None,
        Proof.UNCHECKED,
    )
    assert (null_row.printed, null_row.review_id, null_row.proof) == (
        adopted.text,
        "null",
        Proof.UNCHECKED,
    )
    manifest = parse_manifest(blob(release, "manifest.json").decode())
    (dataset,) = manifest.datasets
    assert dataset.notes[-2:] == (
        "Rows with no value and no printed text, since the page prints the cell blank: 1.",
        "Rows with no value, since a reviewed reading saw other digits on the page than the words "
        "read, so printed holds those words and review_id names the reading: 1.",
    )
    assert dataset.notes[:-2] == spec().notes
