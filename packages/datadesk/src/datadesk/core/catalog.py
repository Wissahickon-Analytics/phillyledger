"""The catalog: each publisher listing that the archive reads, and each dataset a release writes."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from tomllib import TOMLDecodeError, loads
from types import MappingProxyType
from typing import Any

from checkedtables.table import Finding, RowKey, Severity
from datadesk.core.domain import EditionKey
from datadesk.core.registry.load import (
    Refused,
    fields_of,
    items_of,
    refusal,
    required,
    texts_of,
)
from datadesk.core.vintage import VintagePolicy


class ListingShape(StrEnum):
    """The layout of a publisher's listing page, which picks the parser that reads it."""

    DOCUMENT_FINDER = "document_finder"
    PHILA_DOCUMENTS = "phila_documents"
    MANUAL = "manual"


@dataclass(frozen=True, slots=True)
class SourceEntry:
    """One publisher listing that the archive reads, from one `[[source]]` table.

    Attributes
    ----------
    series
        The series of its editions, and the key of its title rule.
    category
        For a document-finder listing, the category whose documents are read.
    first_period_end
        An edition that ends before this date is never fetched.
    """

    id: str
    series: str
    shape: ListingShape
    listing_url: str
    category: str
    first_period_end: date


@dataclass(frozen=True, slots=True)
class Withheld:
    """Cells that a dataset parses and checks and never writes, with the reason (decision 23).

    A record names every cell of its rows and columns in each of its editions. The manifest
    publishes it, and `check_all` stops the gate of an edition that lacks one of its cells.

    Attributes
    ----------
    editions : tuple[str, ...]
        The editions, each as `EditionKey.id` writes it: "qcmr:2023-09-30:none".
    reason : str
        Why the cells are not written, as the manifest publishes it.

    Raises
    ------
    ValueError
        When it names no row, no column or no edition, or gives no reason.
    """

    rows: tuple[RowKey, ...]
    columns: tuple[str, ...]
    editions: tuple[str, ...]
    reason: str

    def __post_init__(self) -> None:
        """Refuse a record that withholds nothing or gives no reason."""
        if not (self.rows and self.columns and self.editions and self.reason):
            raise ValueError("a withheld record names rows, columns and editions, with a reason")


@dataclass(frozen=True, slots=True)
class DatasetSpec:
    """One dataset that a release writes, from one `[[dataset]]` table.

    Attributes
    ----------
    id : str
        The dataset, as `TableEntry.dataset` names it.
    tables : tuple[str, ...]
        The tables that feed it.
    vintage : VintagePolicy
        How `select_canonical` marks its canonical rows.
    notes : tuple[str, ...]
        Lines for the manifest.
    withheld : tuple[Withheld, ...]
        The cells it parses and checks and never writes.
    """

    id: str
    tables: tuple[str, ...]
    vintage: VintagePolicy
    notes: tuple[str, ...]
    withheld: tuple[Withheld, ...]

    def withheld_in(self, edition: EditionKey) -> frozenset[tuple[RowKey, str]]:
        """Return the row key and column of each cell that a record withholds in one edition."""
        return frozenset(
            (row, column)
            for record in self.withheld
            if edition.id() in record.editions
            for row in record.rows
            for column in record.columns
        )


@dataclass(frozen=True, slots=True)
class SourceCatalog:
    """Every source and every dataset that catalog.toml lists, each id once in its kind."""

    entries: tuple[SourceEntry, ...]
    datasets: tuple[DatasetSpec, ...] = ()

    def __post_init__(self) -> None:
        """Raise ValueError when a source id or a dataset id is listed more than once."""
        repeated = (
            *_repeated(entry.id for entry in self.entries),
            *_repeated(dataset.id for dataset in self.datasets),
        )
        if repeated:
            raise ValueError(f"the catalog lists {', '.join(repeated)} more than once")

    def entry(self, id: str) -> SourceEntry:
        """Return the source with this id.

        Raises
        ------
        KeyError
            When the catalog has no source with this id.
        """
        for entry in self.entries:
            if entry.id == id:
                return entry
        raise KeyError(id)

    def dataset(self, id: str) -> DatasetSpec:
        """Return the dataset with this id.

        Raises
        ------
        KeyError
            When the catalog has no dataset with this id.
        """
        for dataset in self.datasets:
            if dataset.id == id:
                return dataset
        raise KeyError(id)


FIELDS: MappingProxyType[str, type] = MappingProxyType(
    {
        "id": str,
        "series": str,
        "shape": str,
        "listing_url": str,
        "category": str,
        "first_period_end": date,
    }
)


def load_catalog(text: str) -> SourceCatalog | Refused:
    """Read the text of catalog.toml, or refuse it with every problem in it as a BLOCK finding.

    The file holds one `[[source]]` table for each listing, with the six fields of `SourceEntry`,
    and one `[[dataset]]` table for each dataset, with the fields of `DatasetSpec`, its
    `withheld` records as `[[dataset.withheld]]` tables and their rows as `RowKey` text. The
    codes are catalog_not_toml, catalog_unknown_field for a key other than `source` and
    `dataset` or a field that a record lacks, catalog_missing_field, catalog_wrong_type (a date
    and time is not a date), catalog_unknown_shape, catalog_bad_value and catalog_duplicate_id.
    A source gives a finding for each of its problems, and a dataset one for its first.
    """
    try:
        tables = loads(text)
    except TOMLDecodeError as error:
        return Refused((_block("catalog_not_toml", "catalog", str(error)),))
    findings = [
        _block("catalog_unknown_field", "catalog", f"unknown key {key}")
        for key in tables
        if key not in ("source", "dataset")
    ]
    sources = tables.get("source", [])
    records = tables.get("dataset", [])
    if shapes := [
        _block("catalog_wrong_type", name, "not an array of tables")
        for name, array in (("source", sources), ("dataset", records))
        if not isinstance(array, list) or not all(isinstance(fields, dict) for fields in array)
    ]:
        return Refused((*findings, *shapes))
    entries: list[SourceEntry] = []
    for number, fields in enumerate(sources, 1):
        read = _entry(number, fields)
        if isinstance(read, SourceEntry):
            entries.append(read)
        else:
            findings.extend(read)
    datasets: list[DatasetSpec] = []
    for number, fields in enumerate(records, 1):
        try:
            datasets.append(_dataset(fields))
        except ValueError as error:
            subject = fields["id"] if type(fields.get("id")) is str else f"dataset {number}"
            findings.append(refusal("catalog", subject, error))
    findings += [
        _block("catalog_duplicate_id", id, f"{id} names more than one {kind}")
        for kind, array in (("source", sources), ("dataset", records))
        for id in _repeated(fields["id"] for fields in array if type(fields.get("id")) is str)
    ]
    if findings:
        return Refused(tuple(findings))
    return SourceCatalog(tuple(entries), tuple(datasets))


def _entry(number: int, fields: dict[str, Any]) -> SourceEntry | list[Finding]:
    subject = fields["id"] if type(fields.get("id")) is str else f"source {number}"
    findings = [
        *(
            _block("catalog_missing_field", subject, f"no {name}")
            for name in FIELDS
            if name not in fields
        ),
        *(
            _block("catalog_unknown_field", subject, f"unknown field {name}")
            for name in fields
            if name not in FIELDS
        ),
        *(
            _block("catalog_wrong_type", subject, f"{name} is not a {kind.__name__}")
            for name, kind in FIELDS.items()
            if name in fields and type(fields[name]) is not kind
        ),
    ]
    shape = fields.get("shape")
    if type(shape) is str and shape not in ListingShape:
        findings.append(_block("catalog_unknown_shape", subject, f"{shape} is not a shape"))
    if findings:
        return findings
    return SourceEntry(
        id=fields["id"],
        series=fields["series"],
        shape=ListingShape(fields["shape"]),
        listing_url=fields["listing_url"],
        category=fields["category"],
        first_period_end=fields["first_period_end"],
    )


def _dataset(record: object) -> DatasetSpec:
    """Read one `[[dataset]]` table.

    Raises
    ------
    ValueError
        A `RecordError` for a field that is missing, of the wrong type or unknown, and the error
        of a value's builder, such as a vintage that is not a member or a row key with no ``=``.
    """
    fields = fields_of(record, ("id", "tables", "vintage", "notes", "withheld"))
    return DatasetSpec(
        id=required(fields, "id", str),
        tables=texts_of(fields, "tables"),
        vintage=VintagePolicy(required(fields, "vintage", str)),
        notes=texts_of(fields, "notes"),
        withheld=tuple(_withheld(record) for record in items_of(fields, "withheld")),
    )


def _withheld(record: object) -> Withheld:
    """Read one `[[dataset.withheld]]` table, raising as `_dataset` does."""
    fields = fields_of(record, ("rows", "columns", "editions", "reason"))
    return Withheld(
        rows=tuple(RowKey.parse(text) for text in texts_of(fields, "rows")),
        columns=texts_of(fields, "columns"),
        editions=texts_of(fields, "editions"),
        reason=required(fields, "reason", str),
    )


def _repeated(ids: Iterable[str]) -> list[str]:
    return [id for id, count in Counter(ids).items() if count > 1]


def _block(code: str, subject: str, message: str) -> Finding:
    return Finding(Severity.BLOCK, code, subject, message)
