"""Read a table's rows file, ``datadesk/data/rows/<table>.toml``, with strict pydantic models.

A row may say four things the short way, and each gives the value of the long way: no ``key``
on a row that names an entity, which then takes the key of its entity under the file's
``key_part``; no ``kind``, which is ``item``; no ``within``, which is the row's ``parent``; and
``since`` and ``until`` for one span in place of ``periods`` (design section 7.2).
"""

from datetime import date
from itertools import combinations
from re import compile
from tomllib import TOMLDecodeError, loads
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

from checkedtables.kinds import Presence
from checkedtables.refs import Sha256
from checkedtables.rows import Truncation
from checkedtables.table import Finding, RowKey, RowKind, Severity
from datadesk.core.context import Refused
from datadesk.core.domain import Period
from datadesk.core.rowschemas import (
    EditionLabel,
    RegistryLabels,
    RowSchemaSource,
    RowSource,
    SchemaLabels,
)
from datadesk.shell.loaders.findings import built_by, finding

_NAME = "{name}"
_FORM = compile(r"[^{}]*\{name\}[^{}]*")


def _span(ends: list[str]) -> Period:
    """Read ``[start, end]`` as a `Period`. An open end, ``""``, is `date.min` or `date.max`."""
    start, end = ends
    return Period(
        date.fromisoformat(start) if start else date.min,
        date.fromisoformat(end) if end else date.max,
    )


def _form(form: str) -> str:
    """Refuse a form without ``{name}`` once, or with another field (QPOS-Q37)."""
    if not _FORM.fullmatch(form):
        raise ValueError(f"the form {form!r} needs {_NAME} once and no other field")
    return form


def _part(name: str) -> str:
    """Refuse a ``key_part`` that `RowKey` refuses as a part's name: empty, or with | or =."""
    RowKey.of(**{name: ""})
    return name


class _EditionLabel(BaseModel):
    """One ``[[row.edition_labels]]``: a spelling and the files it holds in."""

    model_config = ConfigDict(strict=True, extra="forbid")

    label: str
    editions: list[Annotated[Sha256, built_by(Sha256)]]

    def edition_label(self) -> EditionLabel:
        """Return the spelling as the core holds it, which refuses one that names no file."""
        return EditionLabel(self.label, tuple(self.editions))


_Key = Annotated[RowKey, built_by(RowKey.parse)]
_Date = Annotated[date, built_by(date.fromisoformat)]
_Span = Annotated[Period, built_by(_span, Annotated[list[str], Field(min_length=2, max_length=2)])]


class _Row(BaseModel):
    """One ``[[row]]`` as the file writes it."""

    model_config = ConfigDict(strict=True, extra="forbid")

    key: _Key
    kind: Annotated[RowKind, built_by(RowKind)] = RowKind.ITEM
    entity: str | None = None
    forms: list[Annotated[str, built_by(_form)]] | None = None
    labels: list[str] | None = None
    edition_labels: list[
        Annotated[EditionLabel, built_by(_EditionLabel.edition_label, _EditionLabel)]
    ] = []
    parent: _Key | None = None
    within: _Key | None = None
    follows: _Key | None = None
    presence: Annotated[Presence, built_by(Presence)] = Presence.REQUIRED
    unit: str | None = None
    periods: list[_Span] = []
    since: _Date | None = None
    until: _Date | None = None
    absent_editions: list[Annotated[Sha256, built_by(Sha256)]] = []

    @model_validator(mode="before")
    @classmethod
    def _write_out(cls, data: object, info: ValidationInfo) -> object:
        """Give a row with no key its entity's key, and a breakdown with no within its parent.

        A breakdown prints under its parent, as Civilian under Police - Total, so it matches only
        in its parent's block. Any other row with a parent matches where it prints, since a line
        of the cash grids prints above the subtotal it adds into. The validation context is the
        file's ``key_part``. `RowKey.of` builds a key of that one
        part and refuses an entity id that holds ``|`` or ``=``, so the key's text reads back as
        the same key. A row with no key and no ``entity`` that is a string, or in a file with
        no ``key_part``, is left with no key, which pydantic reports as missing.
        """
        if not isinstance(data, dict):
            return data
        row = dict(data)
        entity = row.get("entity")
        if "key" not in row and isinstance(entity, str) and info.context is not None:
            row["key"] = str(RowKey.of(**{info.context: entity}))
        if "within" not in row and "parent" in row and row.get("kind") == RowKind.BREAKDOWN:
            row["within"] = row["parent"]
        return row

    @model_validator(mode="after")
    def _rules(self) -> Self:
        """Refuse labels with two homes or none, and `follows` beside a label (change 11).

        Edition labels are labels too, so a row that names an entity has none.

        ``since`` and ``until`` become the row's one period. Beside ``periods`` they are
        refused, and ``""`` is no open end for them, since `date.fromisoformat` refuses it.
        """
        if self.entity is None:
            if self.forms is not None:
                raise ValueError("forms belong to a row that names an entity")
            if self.labels is None:
                raise PydanticCustomError("missing_field", "no entity and no labels")
        elif self.labels is not None or self.edition_labels:
            message = "the row names {entity}, whose labels come from the registry alone"
            raise PydanticCustomError("entity_with_labels", message, {"entity": self.entity})
        if self.follows is not None and self.labels != [""]:
            raise ValueError("only a row that prints no label may use follows")
        if self.since is not None or self.until is not None:
            if "periods" in self.model_fields_set:
                raise ValueError("since and until give the one span of a row with no periods")
            start = date.min if self.since is None else self.since
            end = date.max if self.until is None else self.until
            self.periods = [Period(start, end)]
        return self

    def source(self) -> RowSource:
        """Return the row as the core holds it."""
        labels = (
            SchemaLabels(tuple(self.labels or ()), tuple(self.edition_labels))
            if self.entity is None
            else RegistryLabels(self.entity, tuple(self.forms or (_NAME,)))
        )
        return RowSource(
            key=self.key,
            kind=self.kind,
            labels=labels,
            parent=self.parent,
            within=self.within,
            follows=self.follows,
            presence=self.presence,
            unit=self.unit,
            periods=tuple(self.periods),
            absent_editions=tuple(self.absent_editions),
        )


class _File(BaseModel):
    """A rows file's own keys. Its rows stay raw, so that each is read on its own."""

    model_config = ConfigDict(strict=True, extra="forbid")

    table: str
    key_part: Annotated[str, built_by(_part)] | None = None
    root: _Key | None = None
    drop: list[str] = []
    truncation: Annotated[Truncation, built_by(Truncation)] = Truncation.NONE
    row: list[object] = []

    @field_validator("table")
    @classmethod
    def _named(cls, table: str, info: ValidationInfo) -> str:
        """Refuse the file of another table than the one the validation context names."""
        if table != info.context:
            message = "the file is the row schema of {named}"
            raise PydanticCustomError("wrong_table", message, {"named": table})
        return table


def _share_a_day(one: RowSource, other: RowSource) -> bool:
    """Return whether two rows have one key and a day that both of their spans hold."""
    always = (Period(date.min, date.max),)
    return one.key == other.key and any(
        mine.start <= theirs.end and theirs.start <= mine.end
        for mine in one.periods or always
        for theirs in other.periods or always
    )


def load_row_schema(table: str, toml_text: str) -> RowSchemaSource | Refused:
    """Read a table's rows file.

    The file holds ``table``, which must be `table`, then ``key_part``, ``root``, ``drop`` and
    ``truncation``, and one ``[[row]]`` for each row. A row holds ``key``, ``kind``, either
    ``entity`` with optional ``forms`` or ``labels`` with optional ``[[row.edition_labels]]``,
    each a ``label`` and the file shas of its ``editions``, and may hold ``parent``,
    ``within`` and ``follows`` as row keys, ``presence``, ``unit``, ``periods`` as an array of
    ``[start, end]`` ISO dates with ``""`` for an open end, or ``since`` and ``until`` as ISO
    dates for one span, and ``absent_editions`` as file shas. Each value must have its type
    exactly: a bool is not a string, and an integer is not a string. A line whose block changes
    has a row for each span, with one key, as the School's CURRENT YEAR does (MSCH-Q17).

    Parameters
    ----------
    table : str
        The table whose file this is, which the findings name.
    toml_text : str
        The file's text.

    Returns
    -------
    RowSchemaSource or Refused
        The rows in file order. Or every problem as a BLOCK finding, and no exception: for the
        file, with `table` as subject, rowschema_not_toml, rowschema_bad_value for TOML that
        `tomllib` cannot read for another reason, such as an integer too long to convert or an
        array nested too deep, or the first problem of the file's own keys, among them
        rowschema_wrong_table; for each row, with the subject ``"<table>:row <n>"``, the
        row's first problem, among them rowschema_entity_with_labels for a row that names an
        entity and has labels (change 11) and rowschema_missing_field for a row with no key
        that cannot take one; and rowschema_duplicate_key, with ``"<table>:<key>"``, among the
        rows that were read, for a key that two rows give in one edition. A problem is
        rowschema_unknown_field, rowschema_missing_field, rowschema_wrong_type or
        rowschema_bad_value as `finding` maps pydantic's error type, and its message is
        pydantic's after the field's place.
    """
    try:
        top = loads(toml_text)
    except TOMLDecodeError as error:
        return Refused((Finding(Severity.BLOCK, "rowschema_not_toml", table, str(error)),))
    except (ValueError, RecursionError) as error:
        return Refused((Finding(Severity.BLOCK, "rowschema_bad_value", table, str(error)),))
    try:
        file = _File.model_validate(top, context=table)
    except ValidationError as error:
        return Refused((finding("rowschema", table, error),))
    rows: list[RowSource] = []
    findings: list[Finding] = []
    for number, record in enumerate(file.row, 1):
        try:
            rows.append(_Row.model_validate(record, context=file.key_part).source())
        except ValidationError as error:
            findings.append(finding("rowschema", f"{table}:row {number}", error))
    pairs = combinations(rows, 2)
    repeated = dict.fromkeys(one.key for one, other in pairs if _share_a_day(one, other))
    findings += [
        Finding(
            Severity.BLOCK,
            "rowschema_duplicate_key",
            f"{table}:{key}",
            "two rows with this key hold in one edition",
        )
        for key in repeated
    ]
    if findings:
        return Refused(tuple(findings))
    return RowSchemaSource(table, tuple(rows), file.root, tuple(file.drop), file.truncation)
