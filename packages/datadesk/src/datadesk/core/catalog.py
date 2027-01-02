"""The catalog: each publisher listing that the archive reads, and each dataset a release writes."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from re import compile, escape

from checkedtables.refs import Sha256
from checkedtables.table import RowKey
from datadesk.core.domain import EditionKey
from datadesk.core.periods import fiscal_year_of, month_ending, quarter_ending
from datadesk.core.vintage import VintagePolicy

WAYBACK = "https://web.archive.org/web/"
YEAR_MARK = "{fiscal_year}"
HELD = "sha256:"
VALUE_PLACES = 6
_CAPTURE = compile(rf"{escape(WAYBACK)}\d{{14}}id_/https?://\S+")
_STAMP = compile(r"\d{14}")


class ListingShape(StrEnum):
    """The layout of a publisher's listing page, which picks the parser that reads it."""

    DOCUMENT_FINDER = "document_finder"
    PHILA_DOCUMENTS = "phila_documents"
    MANUAL = "manual"


@dataclass(frozen=True, slots=True)
class Capture:
    """A report that the listing lacks, as the Wayback Machine captured the publisher's file.

    The City's feed lists no report for June 30, 2009, and the Wayback Machine holds the file
    that the City's page of quarterly reports linked (docs/plans/step-07.md, fact 2).

    Attributes
    ----------
    period_end : date
        The last day of the period the report covers, which must end a quarter.
    url : str
        The capture's address, ``https://web.archive.org/web/<stamp>id_/<the file's address>``,
        where the stamp is the capture's 14 digits and ``id_`` asks for the bytes as captured.
    title : str
        The title the index line carries, since no listing gives one.
    found_on : str
        The address of the page that links the file: the publisher's, or a capture of it.

    Raises
    ------
    ValueError
        When `period_end` ends no quarter, `url` is not such an address, or `title` or
        `found_on` is empty.
    """

    period_end: date
    url: str
    title: str
    found_on: str

    def __post_init__(self) -> None:
        """Refuse a day that ends no quarter, an address that is no capture, and empty text."""
        quarter_ending(self.period_end)
        if _CAPTURE.fullmatch(self.url) is None:
            raise ValueError(f"{self.url!r} is not the address of a capture's bytes")
        if not self.title:
            raise ValueError("a capture needs a title")
        if not self.found_on:
            raise ValueError("a capture needs found_on, the page that links it")

    @property
    def stamp(self) -> str:
        """The capture's 14-digit stamp, such as "20101001204248", read from its address."""
        return self.url.removeprefix(WAYBACK)[:14]

    def edition(self, series: str) -> EditionKey:
        """Return the edition of the series that ends on `period_end`."""
        return _edition(series, self.period_end)


@dataclass(frozen=True, slots=True)
class Mistitled:
    """A listed file whose title names another month than its page 1 prints (MSCH-Q01).

    `parse_listing` gives a link to the file the edition that this record names, on every page
    that lists it, and keeps the title as the publisher prints it.

    Attributes
    ----------
    url : str
        The file's address on www.phila.gov.
    period_end : date
        The last day of the month that page 1 prints.
    reason : str
        What the title says, what page 1 prints, and what the listing then lacks.

    Raises
    ------
    ValueError
        When `period_end` ends no month, or `url` or `reason` is empty.
    """

    url: str
    period_end: date
    reason: str

    def __post_init__(self) -> None:
        """Refuse a day that ends no month, and empty text."""
        month_ending(self.period_end)
        if not self.url:
            raise ValueError("a mistitled file needs its url")
        if not self.reason:
            raise ValueError("a mistitled file needs a reason")

    def edition(self, series: str) -> EditionKey:
        """Return the edition of the series that ends on `period_end`."""
        return _edition(series, self.period_end)


@dataclass(frozen=True, slots=True)
class Held:
    """A report that no known address serves, as a copy that the saved folder holds by its sha256.

    The City put the wage report of June 2026 at the address of its report of June 2024, and the
    archive has no other address of the older file (WAGE-Q10). A `Capture` needs an address of the
    bytes, so here their sha256 names them.

    Attributes
    ----------
    period_end : date
        The last day of the month the report runs through.
    sha256 : Sha256
        The copy's sha256. `plan_fetch` refuses any other bytes.
    title : str
        The publisher's title for the report, which the index line carries.
    listed_at : str
        The 14-digit upload stamp under which the publisher listed the report.
    reason : str
        What is known of the copy, and of the address that no longer serves it.

    Raises
    ------
    ValueError
        When `period_end` ends no month, `listed_at` is no stamp, or `title` or `reason` is empty.
    """

    period_end: date
    sha256: Sha256
    title: str
    listed_at: str
    reason: str

    def __post_init__(self) -> None:
        """Refuse a day that ends no month, a stamp of another form, and empty text."""
        month_ending(self.period_end)
        if _STAMP.fullmatch(self.listed_at) is None:
            raise ValueError(f"{self.listed_at!r} is not a stamp of 14 digits")
        if not self.title:
            raise ValueError("a held copy needs a title")
        if not self.reason:
            raise ValueError("a held copy needs a reason")

    @property
    def address(self) -> str:
        """What a fetch asks for in place of a URL, as `held_address` writes it."""
        return held_address(self.sha256)

    def edition(self, series: str) -> EditionKey:
        """Return the edition of the series that ends on `period_end`."""
        return _edition(series, self.period_end)


def held_address(sha: Sha256) -> str:
    """Return the name under which a fetch asks for the held copy with this sha256."""
    return f"{HELD}{sha}"


def _edition(series: str, end: date) -> EditionKey:
    """Return the edition that ends on a day: a quarter of the QCMR, or a month of any other."""
    return EditionKey(series, quarter_ending(end) if series == "qcmr" else month_ending(end))


@dataclass(frozen=True, slots=True)
class SourceEntry:
    """One publisher listing that the archive reads, from one `[[source]]` table.

    Attributes
    ----------
    series
        The series of its editions, and the key of its title rule.
    listing_url
        The address of the listing page. An address that holds `YEAR_MARK` is a page for each
        fiscal year, and `listing_urls` gives them.
    other_listing_urls
        The addresses of the later pages of a source that has several and names each, oldest
        first. The slugs of the tax pages follow no one form (RTT-Q01).
    category
        For a document-finder listing, the category whose documents are read, and empty for any
        other shape.
    first_period_end
        An edition that ends before this date is never fetched.
    captures
        The reports of its series that the listing lacks, each a Wayback capture.
    mistitled
        The listed files whose title names the wrong month.
    held
        The reports of its series that no known address serves, each a copy named by its sha256.
    """

    id: str
    series: str
    shape: ListingShape
    listing_url: str
    category: str
    first_period_end: date
    captures: tuple[Capture, ...] = ()
    mistitled: tuple[Mistitled, ...] = ()
    held: tuple[Held, ...] = ()
    other_listing_urls: tuple[str, ...] = ()

    def listing_urls(self, today: date) -> tuple[str, ...]:
        """Return the address of each listing page, oldest first.

        A source with `YEAR_MARK` in its address has one page for each fiscal year, from the year
        of `first_period_end` to the year of `today`. Any other source has the pages it names.
        """
        if YEAR_MARK not in self.listing_url:
            return (self.listing_url, *self.other_listing_urls)
        years = range(fiscal_year_of(self.first_period_end), fiscal_year_of(today) + 1)
        return tuple(self.listing_url.replace(YEAR_MARK, str(year)) for year in years)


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
    value_places : int
        The digits after the point that the `value` field of its files holds, of 38 in all. A
        value that needs more stops the release, and none is rounded. It is six unless a page
        of the dataset prints more (SUPOP-Q120).

    Raises
    ------
    ValueError
        When `value_places` is under six or leaves no digit before the point.
    """

    id: str
    tables: tuple[str, ...]
    vintage: VintagePolicy
    notes: tuple[str, ...]
    withheld: tuple[Withheld, ...]
    value_places: int = VALUE_PLACES

    def __post_init__(self) -> None:
        """Refuse a value field of fewer than six places, or with no digit before the point."""
        if not VALUE_PLACES <= self.value_places < 38:
            raise ValueError(f"a value field holds 6 to 37 places, not {self.value_places}")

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
