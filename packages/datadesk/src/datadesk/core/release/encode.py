"""The two files of a dataset's release rows, the file of its check results, and its vocabulary.

`encode_parquet` and `encode_csv` write release rows, and `decode_parquet` and `decode_csv` read
them back. Each file holds one line for each row, in the order of the release key that
`diff_rows` reads, so its bytes depend only on the set of rows (design section 10). All work is
on bytes in memory.
"""

from collections.abc import Callable, Iterable, Iterator, Sequence
from csv import writer
from dataclasses import dataclass
from datetime import date
from decimal import (
    MAX_EMAX,
    MIN_EMIN,
    ROUND_HALF_EVEN,
    Context,
    Decimal,
    Inexact,
    InvalidOperation,
)
from enum import StrEnum
from functools import partial
from io import StringIO
from itertools import accumulate, pairwise
from re import compile
from types import MappingProxyType
from typing import Any

from pyarrow import (
    Array,
    BufferOutputStream,
    BufferReader,
    DataType,
    Decimal128Type,
    Field,
    Schema,
    Table,
    bool_,
    date32,
    decimal128,
    field,
    int32,
    py_buffer,
    schema,
    string,
)
from pyarrow.parquet import ParquetFile, write_table

from checkedtables.cells import Reading
from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256
from checkedtables.table import RowKind
from datadesk.core.catalog import VALUE_PLACES
from datadesk.core.measures import Basis
from datadesk.core.release.proof import Proof
from datadesk.core.release.rows import (
    DERIVED,
    DERIVED_DEFINITION,
    BoundBy,
    EntityStatus,
    ReleaseRow,
)
from datadesk.core.vocab import DEFINITIONS, Dim, How, Kind, Quantity, Version, Window
from phillyledger.manifest import Vocabulary


@dataclass(frozen=True, slots=True)
class _Codec:
    """How the values of one type are written to each file and read back.

    `fit` gives the value both files write, or raises `ValueError` for one that does not fit,
    so the two encoders refuse alike. `pack` gives the Arrow buffers of a column of fitted
    values, None among them, after its validity bitmap. A column is built from those bytes
    because pyarrow's conversion of Python values reads the environment variable
    `PYARROW_IGNORE_TIMEZONE` for each column. `write` gives a fitted value's one text form in
    the CSV, and `read` reads that text. `parse` turns the value pyarrow reads into the field's
    value.
    """

    type: DataType
    fit: Callable[[Any], Any]
    pack: Callable[[list[Any]], list[bytes]]
    write: Callable[[Any], str]
    read: Callable[[str], Any]
    parse: Callable[[Any], Any]


@dataclass(frozen=True, slots=True)
class _Column:
    """One field of `ReleaseRow`, as its Parquet field names it, and the codec of its type."""

    field: Field
    codec: _Codec


def _same(value: Any) -> Any:
    return value


def _context() -> Context:
    """Return a new decimal context for this module's decimal work, which traps what rounds.

    It sets every field, and a signal sets a flag of this context alone.
    """
    return Context(
        prec=38,
        rounding=ROUND_HALF_EVEN,
        Emin=MIN_EMIN,
        Emax=MAX_EMAX,
        capitals=1,
        clamp=0,
        flags=[],
        traps=[InvalidOperation, Inexact],
    )


def _fitted(value: Decimal, places: int) -> Decimal:
    """Return the value at `places`, the scale of `decimal128(38, places)`, without rounding.

    Raises
    ------
    ValueError
        For a value that is not finite, or needs more than `places` digits after the point or
        more than the rest of the 38 before it.
    """
    if not value.is_finite():
        raise ValueError(f"{value!r} does not fit decimal128(38, {places})")
    context = _context()
    try:
        return value.quantize(Decimal(f"1E-{places}", context), context=context)
    except (InvalidOperation, Inexact) as error:
        raise ValueError(f"{value!r} does not fit decimal128(38, {places}) exactly") from error


def _decimal_of(text: str) -> Decimal:
    """Read decimal text exactly, raising `InvalidOperation` for text that is not a decimal."""
    return Decimal(text, _context())


def _decimal_text(value: Decimal) -> str:
    """Write a fitted value in plain digits, with no trailing zero after the point, "0" for zero."""
    text = format(value, "f").rstrip("0").removesuffix(".")
    return "0" if text == "-0" else text


def _unscaled(value: Decimal) -> int:
    """Return a fitted value's digits with its sign, the whole number that decimal128 stores."""
    sign, digits, _ = value.as_tuple()
    return (-1) ** sign * int("".join(map(str, digits)))


def _days(value: date) -> int:
    """Return the days from 1970-01-01 to the date, the number that `date32` stores."""
    return (value - date(1970, 1, 1)).days


def _int32(value: int) -> int:
    """Return a whole number that fits a 32-bit signed integer, or raise `ValueError`."""
    if not -(2**31) <= value < 2**31:
        raise ValueError(f"{value} does not fit int32")
    return value


def _bool_text(value: bool) -> str:
    return "true" if value else "false"


def _bool_of(text: str) -> bool:
    if text not in ("true", "false"):
        raise ValueError(f"{text!r} is not true or false")
    return text == "true"


def _bits(flags: list[bool]) -> bytes:
    """Pack flags eight to a byte, the first in the lowest bit, as an Arrow bitmap holds them."""
    return bytes(
        sum(1 << n for n, flag in enumerate(flags[start : start + 8]) if flag)
        for start in range(0, len(flags), 8)
    )


def _texts(values: list[str | None]) -> list[bytes]:
    """Return a string column's int32 offsets and its UTF-8 bytes, with None as no bytes.

    Raises
    ------
    ValueError
        When the column's text passes 2**31 - 1 bytes, the most an int32 offset reaches.
    """
    data = [b"" if value is None else value.encode() for value in values]
    ends = accumulate((len(text) for text in data), initial=0)
    return [
        b"".join(_int32(end).to_bytes(4, "little", signed=True) for end in ends),
        b"".join(data),
    ]


def _numbers(width: int, number: Callable[[Any], int]) -> Callable[[list[Any]], list[bytes]]:
    """Return the packer of a column whose values `number` stores in `width` bytes, 0 for None."""

    def pack(values: list[Any]) -> list[bytes]:
        return [
            b"".join(
                (0 if value is None else number(value)).to_bytes(width, "little", signed=True)
                for value in values
            )
        ]

    return pack


def _booleans(values: list[bool | None]) -> list[bytes]:
    return [_bits([value is True for value in values])]


def _named(kind: Callable[[str], object]) -> _Codec:
    """Return the codec of text that `kind` checks, such as a `Sha256` or a member of a list."""
    return _Codec(string(), str, _texts, str, kind, kind)


def _decimal(places: int) -> _Codec:
    """Return the codec of a decimal whose field holds `places` digits after the point."""
    return _Codec(
        decimal128(38, places),
        partial(_fitted, places=places),
        _numbers(16, _unscaled),
        _decimal_text,
        _decimal_of,
        _same,
    )


_TEXT = _named(str)
_DECIMAL = _decimal(VALUE_PLACES)
_INT32 = _Codec(int32(), _int32, _numbers(4, int), str, int, _same)
_DATE = _Codec(date32(), _same, _numbers(4, _days), date.isoformat, date.fromisoformat, _same)
_BOOL = _Codec(bool_(), _same, _booleans, _bool_text, _bool_of, _same)


def _required(name: str, codec: _Codec) -> _Column:
    return _Column(field(name, codec.type, nullable=False), codec)


def _optional(name: str, codec: _Codec) -> _Column:
    return _Column(field(name, codec.type), codec)


_COLUMNS = (
    _required("dataset", _TEXT),
    _required("edition_id", _TEXT),
    _required("doc_sha256", _named(Sha256)),
    _required("table", _TEXT),
    _required("table_instance", _TEXT),
    _required("row_key", _TEXT),
    _required("row_kind", _named(RowKind)),
    _required("label_printed", _TEXT),
    _required("marks", _TEXT),
    _optional("entity_id", _TEXT),
    _required("entity_status", _named(EntityStatus)),
    _required("column", _TEXT),
    _required("caption_printed", _TEXT),
    _required("kind", _TEXT),
    _required("version", _named(Version)),
    _required("window", _named(Window)),
    _optional("quantity", _named(Quantity)),
    _required("dims", _TEXT),
    _optional("how", _named(How)),
    _optional("derived_from", _TEXT),
    _optional("value", _DECIMAL),
    _optional("printed", _TEXT),
    _optional("mark_meaning", _TEXT),
    _required("unit", _TEXT),
    _required("scale", _DECIMAL),
    _required("value_year", _INT32),
    _required("period_start", _DATE),
    _required("period_end", _DATE),
    _required("basis", _named(Basis)),
    _required("reading", _named(Reading)),
    _optional("review_id", _TEXT),
    _required("page", _INT32),
    _required("box", _TEXT),
    _required("word_source", _named(SourceKind)),
    _required("proof", _named(Proof)),
    _required("bound_by", _named(BoundBy)),
    _required("check_ids", _TEXT),
    _required("ack_ids", _TEXT),
    _required("is_canonical", _BOOL),
)
_NAMES = tuple(column.field.name for column in _COLUMNS)
_FIELD = compile(r'(?:"((?:[^"]|"")*)"|([^,"\r\n]*))([,\n])')
_QUOTED = compile(r'[,"\r\n]')


def encode_parquet(rows: Iterable[ReleaseRow], places: int = VALUE_PLACES) -> bytes:
    """Write release rows as one Parquet file, one line for each row in the order of its key.

    The file has one Arrow field for each field of `ReleaseRow`, in order and under its name:
    text as string, `value` as decimal128(38, `places`), `scale` as decimal128(38, 6), dates as
    date32, `value_year` and `page` as int32 and `is_canonical` as bool. Only the optional
    fields are nullable. It is written with zstd, no dictionary encoding and no statistics, so
    its bytes name pyarrow's version and no time. `places` is the dataset's
    `DatasetSpec.value_places`.

    Raises
    ------
    ValueError
        For two rows with one key, or a value that does not fit its field: a decimal that needs
        more digits after the point than its field holds, or more than the rest of its 38
        before it, or a whole number outside int32. Nothing rounds. Also for a text field whose
        values pass 2**31 - 1 bytes in all.
    """
    ordered, columns = _in_key_order(rows), _columns(places)
    arrays = [
        _array(column.codec, [_fit(column, getattr(row, column.field.name)) for row in ordered])
        for column in columns
    ]
    return _written(Table.from_arrays(arrays, schema=_schema(columns)))


def decode_parquet(data: bytes) -> tuple[ReleaseRow, ...]:
    """Read the rows of a file `encode_parquet` wrote, in the file's order.

    The file's own schema gives the places of its `value` field.

    Raises
    ------
    ValueError
        When the file's schema is not the release rows' schema at six places or more, or a
        value breaks its field's rule.
    """
    table = ParquetFile(BufferReader(data)).read()
    columns = _columns(_places_of(table.schema))
    if not table.schema.equals(_schema(columns)):
        raise ValueError("the file's schema is not the schema of release rows")
    return tuple(
        ReleaseRow(**{column.field.name: _parsed(column, record) for column in columns})
        for record in table.to_pylist()
    )


def encode_csv(rows: Iterable[ReleaseRow], places: int = VALUE_PLACES) -> bytes:
    """Write release rows as UTF-8 CSV, the field names first, one line for each row by key.

    Lines end in a line feed, and a field is quoted only when it holds a comma, a quote or a
    line break. An empty field is None in an optional field and "" in another (`ReleaseRow`
    refuses "" in its optional text fields). A decimal is written in plain digits with no
    trailing zero after the point, as "29261" or "0.5", a date as "2024-06-30" and a bool as
    "true" or "false", so equal rows give equal bytes.

    Raises
    ------
    ValueError
        For two rows with one key, or a value that does not fit its field, as `encode_parquet`
        does at the same `places`.
    """
    ordered, columns = _in_key_order(rows), _columns(places)
    text = StringIO()
    lines = writer(text, lineterminator="\n")
    lines.writerow(_NAMES)
    lines.writerows(
        [_text_of(column, getattr(row, column.field.name)) for column in columns] for row in ordered
    )
    return text.getvalue().encode()


def decode_csv(data: bytes, places: int = VALUE_PLACES) -> tuple[ReleaseRow, ...]:
    """Read the rows of a file `encode_csv` wrote at the same `places`, in the file's order.

    A field reads only in the one form `encode_csv` writes, so "1.0" or "True" is refused.

    Raises
    ------
    ValueError
        When the bytes are not UTF-8 CSV, the first line is not the field names, a line holds
        another count of fields, or a field is not in the form `encode_csv` writes.
    """
    lines = _lines(data.decode())
    if next(lines, None) != list(_NAMES):
        raise ValueError("the first line is not the field names of a release row")
    columns = _columns(places)
    return tuple(_row_of(number, columns, texts) for number, texts in enumerate(lines, 2))


def encode_checks(rows: Sequence[Sequence[str]]) -> bytes:
    """Write the rows that `report_rows` gives as one Parquet file, in the order given.

    The first row names the fields and each later row is one result. Every field is a string
    that is not nullable, and the file is written as `encode_parquet` writes. `report_rows`
    gives no cell's value, so the file names a withheld cell and never shows it (decision 23).

    Raises
    ------
    ValueError
        When there is no first row, it names a field twice, or a row holds another count of
        fields.
    """
    if not rows or len(set(rows[0])) < len(rows[0]):
        raise ValueError("the first row must name each field once")
    header, *results = rows
    if any(len(result) != len(header) for result in results):
        raise ValueError("a row holds another count of fields than the first")
    shape = schema(field(name, string(), nullable=False) for name in header)
    arrays = [_array(_TEXT, [result[n] for result in results]) for n in range(len(header))]
    return _written(Table.from_arrays(arrays, schema=shape))


def release_vocabulary() -> Vocabulary:
    """Return the manifest's vocabulary: each member of the six lists with its definition.

    The definitions are those of `DEFINITIONS`, and `kind` also holds `DERIVED`, the kind of a
    derived column's rows, with `DERIVED_DEFINITION`. That is 38 members.
    """

    def terms(name: str, members: Iterable[StrEnum]) -> MappingProxyType[str, str]:
        return MappingProxyType(
            {member.value: DEFINITIONS[f"{name}.{member}"] for member in members}
        )

    return Vocabulary(
        kind=MappingProxyType({**terms("kind", Kind), DERIVED: DERIVED_DEFINITION}),
        version=terms("version", Version),
        window=terms("window", Window),
        quantity=terms("quantity", Quantity),
        how=terms("how", How),
        dim=terms("dim", Dim),
    )


def _key(row: ReleaseRow) -> tuple[str, str, str, str, str, str]:
    """Return the release key, which `diff_rows` reads and two rows of one release never share."""
    return (row.dataset, row.edition_id, row.table, row.table_instance, row.row_key, row.column)


def _in_key_order(rows: Iterable[ReleaseRow]) -> list[ReleaseRow]:
    """Return the rows sorted by their key, or raise `ValueError` for two rows of one key."""
    ordered = sorted(rows, key=_key)
    for before, after in pairwise(ordered):
        if _key(before) == _key(after):
            raise ValueError(f"two rows have the key {'|'.join(_key(before))}")
    return ordered


def _columns(places: int) -> tuple[_Column, ...]:
    """Return the fields of a release row, `value` with `places` digits after the point."""
    value = _optional("value", _decimal(places))
    return tuple(value if column.field.name == "value" else column for column in _COLUMNS)


def _schema(columns: Iterable[_Column]) -> Schema:
    return schema(column.field for column in columns)


def _places_of(held: Schema) -> int:
    """Return the places of a file's `value` field, six for a field of fewer or of no decimal.

    Such a file then differs from the schema it is compared with, so `decode_parquet` refuses it.
    """
    at = held.get_field_index("value")
    kind = held.field(at).type if at >= 0 else None
    return max(VALUE_PLACES, kind.scale) if isinstance(kind, Decimal128Type) else VALUE_PLACES


def _fit(column: _Column, value: object) -> Any:
    return None if value is None else column.codec.fit(value)


def _parsed(column: _Column, record: dict[str, Any]) -> Any:
    value = record[column.field.name]
    return None if value is None else column.codec.parse(value)


def _text_of(column: _Column, value: object) -> str:
    return "" if value is None else column.codec.write(column.codec.fit(value))


def _lines(text: str) -> Iterator[list[str]]:
    """Split CSV text into lines of fields, reading only the form that `encode_csv` writes.

    A field is quoted, with each quote doubled, when it holds a comma, a quote or a line break,
    and plain otherwise, and every line ends in a line feed. Unlike the `csv` module's reader,
    this reads no global setting such as `csv.field_size_limit`.

    Raises
    ------
    ValueError
        At the first line that is not in that form.
    """
    fields: list[str] = []
    end = number = 0
    for match in _FIELD.finditer(text):
        quoted, plain, after = match.groups()
        if match.start() != end or (quoted is not None and not _QUOTED.search(quoted)):
            break
        fields.append(plain if quoted is None else quoted.replace('""', '"'))
        end = match.end()
        if after == "\n":
            yield fields
            fields = []
            number += 1
    if end != len(text):
        raise ValueError(f"not CSV: line {number + 1} is not fields as encode_csv writes them")


def _row_of(number: int, columns: tuple[_Column, ...], texts: list[str]) -> ReleaseRow:
    """Read one line of the CSV, the `number`th of the file, into its row."""
    if len(texts) != len(columns):
        raise ValueError(f"line {number} holds {len(texts)} fields, not {len(columns)}")
    return ReleaseRow(
        **{c.field.name: _value_of(number, c, t) for c, t in zip(columns, texts, strict=True)}
    )


def _value_of(number: int, column: _Column, text: str) -> Any:
    """Read one field of a CSV line, refusing any text but the one form `encode_csv` writes."""
    if text == "" and column.field.nullable:
        return None
    try:
        value = column.codec.read(text)
        written = _text_of(column, value)
    except (ValueError, ArithmeticError) as error:
        raise ValueError(f"line {number}: {column.field.name} {text!r}: {error}") from error
    if written != text:
        raise ValueError(f"line {number}: {column.field.name} {text!r} is not written {written!r}")
    return value


def _array(codec: _Codec, values: list[Any]) -> Array:
    """Build a column from the bytes of its fitted values, with a bitmap when one is None."""
    present = [value is not None for value in values]
    validity = None if all(present) else py_buffer(_bits(present))
    data = [py_buffer(part) for part in codec.pack(values)]
    return Array.from_buffers(codec.type, len(values), [validity, *data])


def _written(table: Table) -> bytes:
    """Write a table as Parquet bytes: zstd, no dictionary encoding and no statistics."""
    sink = BufferOutputStream()
    write_table(table, sink, compression="zstd", use_dictionary=False, write_statistics=False)
    return sink.getvalue().to_pybytes()
