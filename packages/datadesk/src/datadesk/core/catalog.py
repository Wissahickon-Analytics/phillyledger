"""The catalog: each publisher listing that the archive reads, and each dataset a release writes."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from checkedtables.table import RowKey
from datadesk.core.domain import EditionKey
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


def _repeated(ids: Iterable[str]) -> list[str]:
    return [id for id, count in Counter(ids).items() if count > 1]
