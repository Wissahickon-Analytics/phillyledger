"""Plan which listed reports to fetch, from the listings and the archive index."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import date
from types import MappingProxyType

from checkedtables.table import Finding, Severity
from datadesk.core.catalog import SourceCatalog, SourceEntry
from datadesk.core.domain import ArchiveIndex, EditionKey, Via
from datadesk.core.listings import ListedLink, Listing
from datadesk.core.listings.titles import SkipReason

WARNED_SKIPS = MappingProxyType(
    {
        SkipReason.NOT_A_QUARTER_END: "reads as a report whose date is not a quarter end",
        SkipReason.NOT_A_MONTH_OF_ITS_PAGE: "names no month of the fiscal year of its page",
        SkipReason.NAMES_NO_PERIOD: "does not name one month, quarter or year of a report",
    }
)


@dataclass(frozen=True, slots=True)
class FetchRequest:
    """One report to download, with the listing facts that its index line will carry.

    `reason` is "new" when the index holds no version of the edition, and "revision" when it
    holds one. `via` says how the archive gets the file: from the publisher's listing, from a
    Wayback capture that the catalog names, or from a copy that the catalog names by its sha256.
    For such a copy `url` is the `held_address` of that sha256.
    """

    edition: EditionKey
    url: str
    title: str
    listed_at: str
    reason: str
    via: Via = Via.PUBLISHER


@dataclass(frozen=True, slots=True)
class WaybackLookup:
    """A URL to look up in the Wayback Machine for an edition's file.

    `plan_watch` makes none yet.
    """

    url: str
    edition: EditionKey


@dataclass(frozen=True, slots=True)
class Gap:
    """An edition that the catalog expects and the index lacks.

    `plan_watch` makes none yet.
    """

    series: str
    edition: EditionKey
    note: str


@dataclass(frozen=True, slots=True)
class WatchPlan:
    """What a watch decided: the reports to fetch and the findings about the listings.

    `plan_watch` leaves `wayback` and `gaps` empty.
    """

    fetch: tuple[FetchRequest, ...]
    wayback: tuple[WaybackLookup, ...]
    gaps: tuple[Gap, ...]
    findings: tuple[Finding, ...]


@dataclass(frozen=True, slots=True)
class PullRequestPlan:
    """The pull request a run proposes: the files it writes, its branch, title and body.

    `files` pairs each path in the checkout with the whole text of that file.
    """

    files: tuple[tuple[str, str], ...]
    branch: str
    title: str
    body: str


def plan_watch(
    catalog: SourceCatalog, listings: Sequence[Listing], index: ArchiveIndex, today: date
) -> WatchPlan:
    """Choose the listed reports to fetch, and the captures and copies of those the listings lack.

    The last link for each edition wins: the greatest listed_at, and on equal stamps the latest
    position, since the City appends a revised attachment after the original (QPOS-Q32). An
    edition that ends before its source's `first_period_end` is dropped. A kept link is requested
    unless an indexed version of its own edition holds its URL. A URL that another edition holds
    is still requested, and `plan_fetch` judges the bytes by their sha. A capture of a listed
    source is requested, with its stamp as listed_at and `Via.WAYBACK`, when its edition is not
    dropped, has no indexed version and has no kept link. So is a held copy, with `Via.MANUAL`.
    The requests are in edition order.
    Each link skipped for a reason of `WARNED_SKIPS` is a WARN finding with that reason as its
    code. `today` is not read yet.
    """
    kept = [
        (link.edition, link)
        for listing in listings
        for link in listing.links
        if link.edition is not None
        and link.edition.period.end >= catalog.entry(listing.source).first_period_end
    ]
    last = dict(sorted(kept, key=_recency))
    listed = (
        request
        for edition, link in last.items()
        if (request := _request(edition, link, index)) is not None
    )
    indexed = {version.edition for version in index.versions}
    unlisted = (
        request
        for source in map(catalog.entry, dict.fromkeys(listing.source for listing in listings))
        for request in _unlisted(source)
        if request.edition.period.end >= source.first_period_end
        and request.edition not in indexed
        and request.edition not in last
    )
    fetch = tuple(sorted((*listed, *unlisted), key=lambda request: request.edition))
    findings = tuple(
        Finding(
            Severity.WARN,
            link.skip_reason.value,
            link.url,
            f"{link.title!r} {WARNED_SKIPS[link.skip_reason]}, so it is not fetched",
        )
        for listing in listings
        for link in listing.links
        if link.skip_reason is not None and link.skip_reason in WARNED_SKIPS
    )
    return WatchPlan(fetch, (), (), findings)


def _recency(kept: tuple[EditionKey, ListedLink]) -> tuple[str, int]:
    _, link = kept
    # QPOS-Q32: the City appends a revised attachment after the original.
    return link.listed_at, link.position


def _unlisted(source: SourceEntry) -> Iterator[FetchRequest]:
    for capture in source.captures:
        edition = capture.edition(source.series)
        yield FetchRequest(edition, capture.url, capture.title, capture.stamp, "new", Via.WAYBACK)
    for held in source.held:
        edition = held.edition(source.series)
        yield FetchRequest(edition, held.address, held.title, held.listed_at, "new", Via.MANUAL)


def _request(edition: EditionKey, link: ListedLink, index: ArchiveIndex) -> FetchRequest | None:
    versions = [version for version in index.versions if version.edition == edition]
    if any(link.url in version.urls for version in versions):
        return None
    reason = "revision" if versions else "new"
    return FetchRequest(edition, link.url, link.title, link.listed_at, reason)
