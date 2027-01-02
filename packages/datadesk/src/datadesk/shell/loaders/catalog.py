"""Read catalog.toml with strict pydantic models.

The file holds one ``[[source]]`` table for each listing, with the fields of `SourceEntry` and its
captures as ``[[source.capture]]`` tables, its mistitled files as ``[[source.mistitled]]`` tables
and its held copies as ``[[source.held]]`` tables, and one ``[[dataset]]`` table for each dataset,
with the fields of `DatasetSpec`, its withheld records as ``[[dataset.withheld]]`` tables and their
rows as `RowKey` text. Each record is read on its own, and its reader builds the core's value, so a
withheld record that names nothing is a finding of its dataset, and a capture that names no quarter
one of its source.
"""

from collections import Counter
from datetime import date
from tomllib import TOMLDecodeError, loads
from types import MappingProxyType
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError
from pydantic_core import PydanticCustomError

from checkedtables.refs import Sha256
from checkedtables.table import Finding, RowKey, Severity
from datadesk.core.catalog import (
    VALUE_PLACES,
    Capture,
    DatasetSpec,
    Held,
    ListingShape,
    Mistitled,
    SourceCatalog,
    SourceEntry,
    Withheld,
)
from datadesk.core.context import Refused
from datadesk.core.vintage import VintagePolicy
from datadesk.shell.loaders.findings import built_by, finding, findings

_SOURCE_ORDER = MappingProxyType(
    {"catalog_missing_field": 0, "catalog_unknown_field": 1, "catalog_wrong_type": 2}
)


def _shape(name: str) -> ListingShape:
    """Read a listing's shape, and refuse a name that is no shape as catalog_unknown_shape."""
    if name not in ListingShape:
        raise PydanticCustomError("unknown_shape", "{shape} is not a shape", {"shape": name})
    return ListingShape(name)


class _Capture(BaseModel):
    """One ``[[source.capture]]``."""

    model_config = ConfigDict(strict=True, extra="forbid")

    period_end: date
    url: str
    title: str
    found_on: str

    def capture(self) -> Capture:
        """Return the capture as the core holds it, which refuses a day that ends no quarter."""
        return Capture(self.period_end, self.url, self.title, self.found_on)


class _Mistitled(BaseModel):
    """One ``[[source.mistitled]]``."""

    model_config = ConfigDict(strict=True, extra="forbid")

    url: str
    period_end: date
    reason: str

    def mistitled(self) -> Mistitled:
        """Return the record as the core holds it, which refuses a day that ends no month."""
        return Mistitled(self.url, self.period_end, self.reason)


class _Held(BaseModel):
    """One ``[[source.held]]``."""

    model_config = ConfigDict(strict=True, extra="forbid")

    period_end: date
    sha256: Annotated[Sha256, built_by(Sha256)]
    title: str
    listed_at: str
    reason: str

    def held(self) -> Held:
        """Return the copy as the core holds it, which refuses a day that ends no month."""
        return Held(self.period_end, self.sha256, self.title, self.listed_at, self.reason)


class _Source(BaseModel):
    """One ``[[source]]``. A date and time is not a date."""

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    series: str
    shape: Annotated[ListingShape, built_by(_shape)]
    listing_url: str
    category: str
    first_period_end: date
    capture: list[Annotated[Capture, built_by(_Capture.capture, _Capture)]] = []
    mistitled: list[Annotated[Mistitled, built_by(_Mistitled.mistitled, _Mistitled)]] = []
    held: list[Annotated[Held, built_by(_Held.held, _Held)]] = []
    other_listing_urls: list[str] = []

    def entry(self) -> SourceEntry:
        """Return the source as the core holds it."""
        return SourceEntry(
            self.id,
            self.series,
            self.shape,
            self.listing_url,
            self.category,
            self.first_period_end,
            tuple(self.capture),
            tuple(self.mistitled),
            tuple(self.held),
            tuple(self.other_listing_urls),
        )


class _Withheld(BaseModel):
    """One ``[[dataset.withheld]]``."""

    model_config = ConfigDict(strict=True, extra="forbid")

    rows: list[Annotated[RowKey, built_by(RowKey.parse)]] = []
    columns: list[str] = []
    editions: list[str] = []
    reason: str

    def withheld(self) -> Withheld:
        """Return the record as the core holds it, which refuses one that names nothing."""
        return Withheld(tuple(self.rows), tuple(self.columns), tuple(self.editions), self.reason)


class _Dataset(BaseModel):
    """One ``[[dataset]]``."""

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    tables: list[str] = []
    vintage: Annotated[VintagePolicy, built_by(VintagePolicy)]
    notes: list[str] = []
    withheld: list[Annotated[Withheld, built_by(_Withheld.withheld, _Withheld)]] = []
    value_places: int = VALUE_PLACES

    def spec(self) -> DatasetSpec:
        """Return the dataset as the core holds it."""
        return DatasetSpec(
            self.id,
            tuple(self.tables),
            self.vintage,
            tuple(self.notes),
            tuple(self.withheld),
            self.value_places,
        )


_SOURCE = TypeAdapter(Annotated[SourceEntry, built_by(_Source.entry, _Source)])
_DATASET = TypeAdapter(Annotated[DatasetSpec, built_by(_Dataset.spec, _Dataset)])


def load_catalog(text: str) -> SourceCatalog | Refused:
    """Read the text of catalog.toml, or refuse it with every problem in it as a BLOCK finding.

    Each value must have its type exactly: an integer is not a string, and a date and time is
    not a date.

    Returns
    -------
    SourceCatalog or Refused
        The sources and the datasets in file order. Or every problem as a BLOCK finding, and no
        exception: with the subject ``catalog``, catalog_not_toml, catalog_bad_value for TOML
        that `tomllib` cannot read for another reason, such as an integer too long to convert
        or an array nested too deep, and catalog_unknown_field for a key other than ``source``
        and ``dataset``; catalog_wrong_type, with ``source`` or ``dataset`` as subject, for one
        that is not an array of tables, which ends the reading; for a record, with its ``id``
        as subject when the id is a string and ``"source <n>"`` or ``"dataset <n>"`` when it is
        not, catalog_missing_field, catalog_unknown_field, catalog_wrong_type, catalog_bad_value
        and catalog_unknown_shape; and catalog_duplicate_id, with the id as subject. A source
        gives a finding for each of its problems, in this order: its missing fields, its unknown
        fields, its wrong types, then an unknown shape. A dataset gives its first problem as
        pydantic reports it.
    """
    try:
        tables = loads(text)
    except TOMLDecodeError as error:
        return Refused((Finding(Severity.BLOCK, "catalog_not_toml", "catalog", str(error)),))
    except (ValueError, RecursionError) as error:
        return Refused((Finding(Severity.BLOCK, "catalog_bad_value", "catalog", str(error)),))
    problems = [
        Finding(Severity.BLOCK, "catalog_unknown_field", "catalog", f"unknown key {key}")
        for key in tables
        if key not in ("source", "dataset")
    ]
    sources = tables.get("source", [])
    records = tables.get("dataset", [])
    if shapes := [
        Finding(Severity.BLOCK, "catalog_wrong_type", name, "not an array of tables")
        for name, array in (("source", sources), ("dataset", records))
        if not isinstance(array, list) or not all(isinstance(fields, dict) for fields in array)
    ]:
        return Refused((*problems, *shapes))
    entries: list[SourceEntry] = []
    for number, fields in enumerate(sources, 1):
        try:
            entries.append(_SOURCE.validate_python(fields))
        except ValidationError as error:
            found = findings("catalog", _subject(fields, f"source {number}"), error)
            problems += sorted(found, key=_rank)
    datasets: list[DatasetSpec] = []
    for number, fields in enumerate(records, 1):
        try:
            datasets.append(_DATASET.validate_python(fields))
        except ValidationError as error:
            problems.append(finding("catalog", _subject(fields, f"dataset {number}"), error))
    problems += [
        Finding(Severity.BLOCK, "catalog_duplicate_id", id, f"{id} names more than one {kind}")
        for kind, array in (("source", sources), ("dataset", records))
        for id, count in Counter(fields["id"] for fields in array if _named(fields)).items()
        if count > 1
    ]
    if problems:
        return Refused(tuple(problems))
    return SourceCatalog(tuple(entries), tuple(datasets))


def _rank(problem: Finding) -> int:
    """Order a source's findings: missing fields, unknown fields, wrong types, then the rest."""
    return _SOURCE_ORDER.get(problem.code, len(_SOURCE_ORDER))


def _named(fields: dict[str, Any]) -> bool:
    """Whether a raw record's ``id`` is a string, which a finding can name it by."""
    return type(fields.get("id")) is str


def _subject(fields: dict[str, Any], number: str) -> str:
    """Return the subject of a raw record's findings: its ``id``, or its place when it has none."""
    return fields["id"] if _named(fields) else number
