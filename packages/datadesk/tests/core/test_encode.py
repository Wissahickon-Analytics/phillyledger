import csv
import os
from collections.abc import Iterator, MutableMapping
from dataclasses import fields, replace
from datetime import date
from decimal import Context, Decimal, localcontext
from hashlib import sha256
from typing import Any

import pyarrow.parquet as pq
import pytest
from hypothesis import given
from hypothesis import strategies as st
from pyarrow import BufferReader

from checkedtables.cells import Reading
from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256
from checkedtables.table import RowKind
from datadesk.core.measures import Basis
from datadesk.core.release.encode import (
    decode_csv,
    decode_parquet,
    encode_checks,
    encode_csv,
    encode_parquet,
)
from datadesk.core.release.proof import Proof
from datadesk.core.release.rows import BoundBy, EntityStatus, ReleaseRow
from datadesk.core.vocab import How, Kind, Quantity, Version, Window

KEY = ("dataset", "edition_id", "table", "table_instance", "row_key", "column")
ROW = ReleaseRow(
    dataset="qcmr_positions",
    edition_id="qcmr:2024-06-30:none",
    doc_sha256=Sha256("7c4a2e5abb00a5084cdb24fb35325cd1f2cdee42cfd9b30cf7c62c46c2f22918"),
    table="qcmr_positions",
    table_instance="",
    row_key="dept=phl_dept_finance",
    row_kind=RowKind.ITEM,
    label_printed="Finance",
    marks="",
    entity_id="phl_dept_finance",
    entity_status=EntityStatus.LINKED,
    column="actual_total",
    caption_printed="Total",
    kind="actual",
    version=Version.NONE,
    window=Window.QUARTER,
    quantity=None,
    dims="fund=all",
    how=None,
    derived_from=None,
    value=Decimal(29261),
    printed="29,261",
    mark_meaning=None,
    unit="positions",
    scale=Decimal(1),
    value_year=2024,
    period_start=date(2024, 4, 1),
    period_end=date(2024, 6, 30),
    basis=Basis.POINT,
    reading=Reading.DIRECT,
    review_id=None,
    page=33,
    box="72.00,300.50,96.25,309.10",
    word_source=SourceKind.TEXT_LAYER,
    proof=Proof.ARITHMETIC,
    bound_by=BoundBy.CAPTION,
    check_ids="fund_split_actual,variance",
    ack_ids="",
    is_canonical=True,
)
DERIVED_ROW = replace(
    ROW,
    column="over_under",
    caption_printed='Over / "Under"',
    kind="derived",
    how=How.DIFFERENCE,
    derived_from="adopted_total,actual_total",
    value=Decimal("-0.5"),
    printed="(0.5)",
    is_canonical=False,
)
CHECK_ROWS = (
    ("doc_sha256", "check_id", "outcome", "residual"),
    (ROW.doc_sha256, "variance", "PASS", "0"),
    (ROW.doc_sha256, "all_funds_total", "FAIL", "-2"),
)
EDGE_TEXT = st.text(st.characters(exclude_categories=["Cs"]) | st.sampled_from(',"\r\n\x00 \u2028'))
OPTIONAL_TEXT = st.none() | EDGE_TEXT.filter(bool)
DECIMALS = st.sampled_from([Decimal(0), Decimal("-0.0")]) | st.integers(0, 6).flatmap(
    lambda places: st.integers(-(10 ** (32 + places)) + 1, 10 ** (32 + places) - 1).map(
        lambda digits: Decimal(f"{digits}E-{places}")
    )
)
INT32 = st.integers(-(2**31), 2**31 - 1)
rows = st.builds(
    ReleaseRow,
    dataset=EDGE_TEXT,
    edition_id=EDGE_TEXT,
    doc_sha256=st.text("0123456789abcdef", min_size=64, max_size=64).map(Sha256),
    table=EDGE_TEXT,
    table_instance=EDGE_TEXT,
    row_key=EDGE_TEXT,
    row_kind=st.sampled_from(RowKind),
    label_printed=EDGE_TEXT,
    marks=EDGE_TEXT,
    entity_id=OPTIONAL_TEXT,
    entity_status=st.sampled_from(EntityStatus),
    column=EDGE_TEXT,
    caption_printed=EDGE_TEXT,
    kind=st.sampled_from([*Kind, "derived"]),
    version=st.sampled_from(Version),
    window=st.sampled_from(Window),
    quantity=st.none() | st.sampled_from(Quantity),
    dims=EDGE_TEXT,
    how=st.none() | st.sampled_from(How),
    derived_from=OPTIONAL_TEXT,
    value=st.none() | DECIMALS,
    printed=OPTIONAL_TEXT,
    mark_meaning=OPTIONAL_TEXT,
    unit=EDGE_TEXT,
    scale=DECIMALS,
    value_year=INT32,
    period_start=st.dates(),
    period_end=st.dates(),
    basis=st.sampled_from(Basis),
    reading=st.sampled_from(Reading),
    review_id=OPTIONAL_TEXT,
    page=INT32,
    box=EDGE_TEXT,
    word_source=st.sampled_from(SourceKind),
    proof=st.sampled_from(Proof),
    bound_by=st.sampled_from(BoundBy),
    check_ids=EDGE_TEXT,
    ack_ids=EDGE_TEXT,
    is_canonical=st.booleans(),
)
row_sets = st.lists(rows, max_size=4, unique_by=lambda row: tuple(getattr(row, f) for f in KEY))
ENCODERS = (encode_parquet, encode_csv)


def by_key(rows: list[ReleaseRow]) -> tuple[ReleaseRow, ...]:
    return tuple(sorted(rows, key=lambda row: tuple(getattr(row, name) for name in KEY)))


def respelled(value: Decimal | None, zeros: int) -> Decimal | None:
    if value is None:
        return None
    sign, digits, exponent = value.as_tuple()
    assert isinstance(exponent, int)
    return Decimal((1 - sign if value == 0 else sign, (*digits, *(0,) * zeros), exponent - zeros))


@given(row_sets)
def test_any_rows_read_back_equal_from_both_files(rows: list[ReleaseRow]) -> None:
    assert decode_parquet(encode_parquet(rows)) == by_key(rows)
    assert decode_csv(encode_csv(rows)) == by_key(rows)


@given(row_sets, st.integers(0, 3), st.data())
def test_equal_rows_in_any_order_encode_to_equal_bytes(
    rows: list[ReleaseRow], zeros: int, data: st.DataObject
) -> None:
    shuffled = data.draw(st.permutations(rows))
    twins = [
        replace(row, value=respelled(row.value, zeros), scale=respelled(row.scale, zeros))
        for row in shuffled
    ]
    assert by_key(twins) == by_key(rows)
    for encode in ENCODERS:
        assert encode(twins) == encode(rows)


def test_a_value_has_one_text_form_in_the_csv() -> None:
    spellings = ("29261", "29261.000000", "2.9261E+4", "29261.0000000000")
    texts = {encode_csv([replace(ROW, value=Decimal(text))]) for text in spellings}
    assert len(texts) == 1
    (text,) = texts
    assert b",29261," in text
    for value, written in (("-0", b",0,"), ("-0.50", b",-0.5,"), ("1E-6", b",0.000001,")):
        assert written in encode_csv([replace(ROW, value=Decimal(value))])


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"value": Decimal("0.0000001")}, id="seven_places"),
        pytest.param({"value": Decimal("1E+32")}, id="33_integer_digits"),
        pytest.param({"scale": Decimal("1.0000005")}, id="a_scale_of_seven_places"),
        pytest.param({"value": Decimal("NaN")}, id="not_a_number"),
        pytest.param({"value": Decimal("-Infinity")}, id="infinity"),
        pytest.param({"value_year": 2**31}, id="a_year_past_int32"),
        pytest.param({"page": -(2**31) - 1}, id="a_page_below_int32"),
    ],
)
def test_a_value_that_does_not_fit_raises_in_both_encoders(changes: dict[str, Any]) -> None:
    for encode in ENCODERS:
        with pytest.raises(ValueError, match="does not fit"):
            encode([ROW, replace(DERIVED_ROW, **changes)])


@pytest.mark.parametrize(
    "value", ["0.000001", "-99999999999999999999999999999999.999999", "1.00000000000000000000"]
)
def test_a_value_at_the_edge_of_the_field_reads_back_unrounded(value: str) -> None:
    exact = replace(ROW, value=Decimal(value), value_year=2**31 - 1, page=-(2**31))
    assert decode_parquet(encode_parquet([exact])) == (exact,)
    assert decode_csv(encode_csv([exact])) == (exact,)


def test_a_value_field_of_seven_places_holds_a_seventh_digit_and_refuses_an_eighth() -> None:
    # SUPOP-Q120
    row = replace(ROW, value=Decimal("118.9588109"))
    assert decode_parquet(encode_parquet([row], places=7)) == (row,)
    assert decode_csv(encode_csv([row], places=7), places=7) == (row,)
    with pytest.raises(ValueError, match="'118.9588109'.*does not fit"):
        decode_csv(encode_csv([row], places=7))
    for encode in ENCODERS:
        for changes in ({"value": Decimal("1E-8")}, {"value": Decimal("1E+31")}):
            with pytest.raises(ValueError, match="does not fit"):
                encode([replace(ROW, **changes)], places=7)


def test_the_places_of_a_value_field_widen_no_other_field() -> None:
    six, seven = (
        pq.read_schema(BufferReader(encode_parquet([ROW], places=places))) for places in (6, 7)
    )
    differ = [
        (field.name, str(field.type), str(other.type))
        for field, other in zip(six, seven, strict=True)
        if field != other
    ]
    assert differ == [("value", "decimal128(38, 6)", "decimal128(38, 7)")]
    with pytest.raises(ValueError, match="does not fit"):
        encode_parquet([replace(ROW, scale=Decimal("1.0000005"))], places=7)


def test_text_that_utf_8_cannot_write_is_refused_by_both_encoders() -> None:
    for encode in ENCODERS:
        with pytest.raises(ValueError, match="surrogates not allowed"):
            encode([replace(ROW, label_printed="\ud800")])


def test_two_rows_with_one_key_are_refused_by_both_encoders() -> None:
    for encode in ENCODERS:
        with pytest.raises(ValueError, match="two rows have the key"):
            encode([ROW, replace(ROW, value=Decimal(1))])


def test_the_callers_decimal_context_changes_no_byte() -> None:
    expected = [encode([ROW, DERIVED_ROW]) for encode in ENCODERS]
    with localcontext(Context(prec=2, capitals=0, Emax=3)):
        assert [encode([ROW, DERIVED_ROW]) for encode in ENCODERS] == expected
        assert decode_csv(expected[1]) == (ROW, DERIVED_ROW)


def test_a_refused_amount_leaves_the_callers_decimal_flags_clear() -> None:
    oops = encode_csv([ROW]).replace(b",29261,", b",oops,", 1)
    with localcontext() as context:
        context.clear_flags()
        with pytest.raises(ValueError, match="line 2: value 'oops'"):
            decode_csv(oops)
        assert not any(context.flags.values())


def refusals() -> list[str]:
    data = encode_csv([ROW, DERIVED_ROW])
    messages = []
    for amount in (b",oops,", b",NaN,", b",29261.0,", b",0.0000001,", b",1E+2,"):
        with pytest.raises(ValueError) as refused:
            decode_csv(data.replace(b",29261,", amount, 1))
        messages.append(str(refused.value))
    for encode in ENCODERS:
        for value in ("0.0000001", "1E+32", "NaN"):
            with pytest.raises(ValueError) as refused:
                encode([replace(ROW, value=Decimal(value))])
            messages.append(str(refused.value))
    return messages


def test_an_untrapped_context_of_precision_1_gives_the_same_rows_and_refusals() -> None:
    files = [encode([ROW, DERIVED_ROW]) for encode in ENCODERS]
    expected = refusals()
    with localcontext(Context(prec=1, traps=[])):
        assert [encode([ROW, DERIVED_ROW]) for encode in ENCODERS] == files
        assert decode_parquet(files[0]) == (ROW, DERIVED_ROW)
        assert decode_csv(files[1]) == (ROW, DERIVED_ROW)
        assert refusals() == expected


class EnvironmentSpy(MutableMapping[str, str]):
    def __init__(self, real: MutableMapping[str, str]) -> None:
        self.real = real
        self.accesses: list[str] = []

    def __getitem__(self, key: str) -> str:
        self.accesses.append(f"get {key}")
        return self.real[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.accesses.append(f"set {key}")
        self.real[key] = value

    def __delitem__(self, key: str) -> None:
        self.accesses.append(f"delete {key}")
        del self.real[key]

    def __iter__(self) -> Iterator[str]:
        self.accesses.append("iterate")
        return iter(self.real)

    def __len__(self) -> int:
        self.accesses.append("count")
        return len(self.real)

    def __getattr__(self, name: str) -> object:
        self.accesses.append(f"attribute {name}")
        return getattr(self.real, name)


def test_the_encoders_and_decoders_read_no_environment_variable() -> None:
    parquet, text = encode_parquet([ROW, DERIVED_ROW]), encode_csv([ROW, DERIVED_ROW])
    real = os.environ
    spy = EnvironmentSpy(real)
    vars(os)["environ"] = spy
    try:
        encode_parquet([ROW, DERIVED_ROW])
        decode_parquet(parquet)
        encode_checks(CHECK_ROWS)
        encode_csv([ROW, DERIVED_ROW])
        decode_csv(text)
    finally:
        vars(os)["environ"] = real
    assert spy.accesses == []


def test_the_csv_reads_back_under_any_field_limit_of_the_csv_module() -> None:
    data = encode_csv([ROW, DERIVED_ROW])
    limit = csv.field_size_limit(10)
    try:
        assert decode_csv(data) == (ROW, DERIVED_ROW)
    finally:
        csv.field_size_limit(limit)


def test_a_label_past_the_csv_module_s_default_field_limit_reads_back_from_both_files() -> None:
    long = replace(ROW, label_printed="x" * 131_073)
    assert decode_parquet(encode_parquet([long])) == (long,)
    assert decode_csv(encode_csv([long])) == (long,)


def test_the_parquet_file_names_its_writer_and_no_time_and_holds_no_statistics() -> None:
    metadata = pq.read_metadata(BufferReader(encode_parquet([ROW, DERIVED_ROW])))
    assert metadata.created_by == "parquet-cpp-arrow version 26.0.1"
    assert metadata.metadata is not None
    assert set(metadata.metadata) == {b"ARROW:schema"}
    group = metadata.row_group(0)
    for n in range(metadata.num_columns):
        chunk = group.column(n)
        assert (chunk.compression, chunk.statistics) == ("ZSTD", None), chunk.path_in_schema
        assert not chunk.has_dictionary_page, chunk.path_in_schema


def test_the_parquet_bytes_of_fixed_rows_are_pinned() -> None:
    data = encode_parquet([ROW, DERIVED_ROW])
    assert sha256(data).hexdigest() == (
        "0f04b44848461b8f57a5c54a47293178c59e633333ab247431d5de3078262d0c"
    )
    assert sha256(encode_checks(CHECK_ROWS)).hexdigest() == (
        "7b87f1d68a7a12d081f76323807668372d6af9fed22d977022809053ab2b3e86"
    )


def test_the_files_hold_every_field_of_a_release_row_in_order() -> None:
    names = [field.name for field in fields(ReleaseRow)]
    table = pq.read_table(BufferReader(encode_parquet([ROW])))
    assert table.column_names == names
    assert encode_csv([ROW]).split(b"\n")[0] == ",".join(names).encode()


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        pytest.param(b",29261,", b",29261.0,", "not written '29261'", id="a_trailing_zero"),
        pytest.param(b",true\n", b",True\n", "not true or false", id="a_capital_bool"),
        pytest.param(b",2024,", b",02024,", "not written '2024'", id="a_leading_zero"),
        pytest.param(b",2024-04-01,", b",20240401,", "not written '2024-04-01'", id="a_basic_date"),
        pytest.param(b",point,", b",level,", "not a valid Basis", id="a_word_outside_its_list"),
        pytest.param(b",positions,", b",,", None, id="an_empty_required_text"),
        pytest.param(b",29261,", b",NaN,", "does not fit", id="not_a_number"),
        pytest.param(b"dataset,", b"data_set,", "the first line is not", id="a_header"),
        pytest.param(b",true\n", b",true,x\n", "holds 40 fields", id="an_extra_field"),
        pytest.param(b',"Over', b',"Ov"er', "not CSV", id="a_quote_inside_a_quoted_field"),
        pytest.param(b",Finance,", b',"Finance",', "not CSV", id="a_quote_no_field_needs"),
        pytest.param(b"canonical\n", b"canonical\r\n", "not CSV", id="a_carriage_return"),
    ],
)
def test_the_csv_reads_only_the_form_the_encoder_writes(
    old: bytes, new: bytes, message: str | None
) -> None:
    data = encode_csv([ROW, DERIVED_ROW])
    assert old in data
    changed = data.replace(old, new, 1)
    if message is None:
        assert decode_csv(changed)[0].unit == ""
        return
    with pytest.raises(ValueError, match=message):
        decode_csv(changed)


def test_decode_parquet_refuses_a_file_of_another_schema() -> None:
    with pytest.raises(ValueError, match="schema"):
        decode_parquet(encode_checks(CHECK_ROWS))


def test_decode_parquet_refuses_a_value_field_of_fewer_places_than_six() -> None:
    with pytest.raises(ValueError, match="schema"):
        decode_parquet(encode_parquet([ROW], places=5))


def test_the_checks_file_holds_the_rows_given_as_text() -> None:
    table = pq.read_table(BufferReader(encode_checks(CHECK_ROWS)))
    assert table.column_names == list(CHECK_ROWS[0])
    assert {(str(field.type), field.nullable) for field in table.schema} == {("string", False)}
    assert [tuple(record.values()) for record in table.to_pylist()] == list(CHECK_ROWS[1:])


@pytest.mark.parametrize(
    "checks",
    [
        pytest.param((), id="no_header"),
        pytest.param((("a", "a"), ("1", "2")), id="a_name_twice"),
        pytest.param((("a", "b"), ("1",)), id="a_short_row"),
    ],
)
def test_encode_checks_refuses_rows_with_no_header_a_name_twice_or_another_length(
    checks: tuple[tuple[str, ...], ...],
) -> None:
    with pytest.raises(ValueError, match="field"):
        encode_checks(checks)
