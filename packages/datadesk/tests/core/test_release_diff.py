from dataclasses import replace
from decimal import Clamped, Context, Decimal, Inexact, InvalidOperation, Rounded, localcontext
from hashlib import sha256

import pytest
from packages.datadesk.tests.core.test_encode import DERIVED_ROW, ROW

from datadesk.core.release.diff import RowChange, RowDiff, RowState, diff_rows
from datadesk.core.release.encode import decode_csv, decode_parquet, encode_csv, encode_parquet
from datadesk.core.release.rows import ReleaseRow

MARCH, JUNE, SEPTEMBER = (
    "qcmr:2024-03-31:none",
    "qcmr:2024-06-30:none",
    "qcmr:2024-09-30:none",
)


def at(edition: str, key: str, **changes: object) -> ReleaseRow:
    return replace(ROW, edition_id=edition, row_key=key, **changes)


def keys(changes: tuple[RowChange, ...]) -> list[tuple[str, str, str]]:
    return [(c.key.dataset, c.key.edition_id, c.key.row_key) for c in changes]


def test_diff_rows_puts_each_changed_key_in_its_list() -> None:
    previous = [
        at(JUNE, "dept=same"),
        at(JUNE, "dept=value", value=Decimal(5)),
        at(JUNE, "dept=entity", entity_id="phl_dept_old"),
        at(JUNE, "dept=both", value=Decimal(1), entity_id="phl_dept_old"),
        at(JUNE, "dept=gone"),
        at(MARCH, "dept=same"),
    ]
    current = [
        at(JUNE, "dept=same"),
        at(JUNE, "dept=value", value=Decimal(6)),
        at(JUNE, "dept=entity", entity_id="phl_dept_new"),
        at(JUNE, "dept=both", value=Decimal(2), entity_id="phl_dept_new"),
        at(JUNE, "dept=new"),
        at(SEPTEMBER, "dept=same"),
        at(JUNE, "dept=same", dataset="other"),
    ]
    diff = diff_rows(previous, current)
    positions = "qcmr_positions"
    assert keys(diff.added) == [("other", JUNE, "dept=same"), (positions, SEPTEMBER, "dept=same")]
    assert keys(diff.removed) == [(positions, MARCH, "dept=same")]
    assert keys(diff.key_changed) == [(positions, JUNE, "dept=gone"), (positions, JUNE, "dept=new")]
    assert keys(diff.value_changed) == [
        (positions, JUNE, "dept=both"),
        (positions, JUNE, "dept=value"),
    ]
    assert keys(diff.entity_changed) == [
        (positions, JUNE, "dept=both"),
        (positions, JUNE, "dept=entity"),
    ]
    gone, new = diff.key_changed
    assert (gone.before, gone.after) == (RowState(ROW.value, ROW.entity_id), None)
    assert (new.before, new.after) == (None, RowState(ROW.value, ROW.entity_id))
    both = diff.value_changed[0]
    assert (both.before, both.after) == (
        RowState(Decimal(1), "phl_dept_old"),
        RowState(Decimal(2), "phl_dept_new"),
    )


def test_diff_rows_refuses_two_rows_of_one_key() -> None:
    with pytest.raises(ValueError, match="dept=phl_dept_finance"):
        diff_rows([ROW, replace(ROW, value=Decimal(1))], [ROW])


def test_rows_read_back_from_the_csv_and_the_parquet_file_have_an_empty_diff_and_one_sha() -> None:
    rows = [ROW, DERIVED_ROW, replace(ROW, row_key="dept=phl_dept_police", value=Decimal("1E+3"))]
    from_csv, from_parquet = decode_csv(encode_csv(rows)), decode_parquet(encode_parquet(rows))
    assert {row.value.as_tuple().exponent for row in from_csv if row.value is not None} == {-1, 0}
    assert {row.value.as_tuple().exponent for row in from_parquet if row.value is not None} == {-6}
    assert diff_rows(from_csv, from_parquet) == RowDiff((), (), (), (), ())
    current = [replace(rows[0], value=Decimal(29_262)), rows[1], replace(rows[2], row_key="dept=x")]
    by_csv, by_parquet = diff_rows(from_csv, current), diff_rows(from_parquet, current)
    assert len(by_csv.value_changed) == len(by_csv.key_changed) - 1 == 1
    assert by_csv.sha == by_parquet.sha


def test_the_sha_is_the_sha256_of_the_diff_s_one_text() -> None:
    diff = diff_rows([ROW], [replace(ROW, value=Decimal("29261.50"), entity_id=None)])
    key = '"qcmr_positions","qcmr:2024-06-30:none","qcmr_positions","","dept=phl_dept_finance"'
    change = f'[{key},"actual_total",["29261","phl_dept_finance"],["29261.5",null]]'
    text = (
        '{"added":[],"entity_changed":[' + change + '],"key_changed":[],"removed":[],'
        '"value_changed":[' + change + "]}"
    )
    assert diff.sha == sha256(text.encode()).hexdigest()


def test_the_sha_writes_a_value_in_one_form_whatever_its_exponent() -> None:
    def sha(before: str, after: str) -> str:
        changed = replace(ROW, value=Decimal(after))
        return diff_rows([replace(ROW, value=Decimal(before))], [changed]).sha

    assert sha("29261", "1E+1") == sha("29261.000000", "10.00") == sha("2.9261E+4", "10")
    assert sha("29261", "1E+1") != sha("29261", "1E+2")
    assert sha("0", "-0.000") == sha("0.0", "0")


def test_the_sha_does_not_read_the_caller_s_decimal_context() -> None:
    before = [replace(ROW, value=Decimal("123456.125000"))]
    after = [replace(ROW, value=Decimal("29261.000000"))]
    expected = diff_rows(before, after).sha
    traps = [Clamped, Inexact, InvalidOperation, Rounded]
    with localcontext(Context(prec=2, Emax=3, capitals=0, clamp=1, traps=traps)):
        assert diff_rows(before, after).sha == expected


def test_the_sha_does_not_depend_on_the_order_of_the_rows() -> None:
    previous = [at(JUNE, f"dept={n}", value=Decimal(n)) for n in range(5)]
    current = [at(JUNE, f"dept={n}", value=Decimal(n + 1)) for n in range(1, 6)]
    expected = diff_rows(previous, current)
    assert diff_rows(previous[::-1], current[::-1]) == expected
    assert diff_rows(previous[::-1], current[::-1]).sha == expected.sha
