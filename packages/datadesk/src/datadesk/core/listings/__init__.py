"""Read a publisher's listing page into links, each with the edition its title names."""

from dataclasses import dataclass
from hashlib import sha256
from re import compile
from typing import assert_never

from checkedtables.refs import Sha256
from checkedtables.table import Finding, Severity
from datadesk.core.catalog import ListingShape, SourceEntry
from datadesk.core.domain import EditionKey
from datadesk.core.listings import document_finder, phila_documents
from datadesk.core.listings.titles import TITLE_RULES, SkipReason
from datadesk.core.periods import fiscal_year_of

ADMIN_HOST = compile(r"^(https?://)admin\.phila\.gov/")
PAGE_YEAR = compile(r"/documents/fy-(\d{4})-")


@dataclass(frozen=True, slots=True)
class ListedLink:
    """One link on a listing page, read as an edition or skipped with a reason.

    Attributes
    ----------
    url
        The link's URL on the canonical host, since admin.phila.gov and www.phila.gov serve
        the same file (QCASH-Q04).
    position
        Its place on the page, counted from 0.
    skip_reason
        The `SkipReason` the title rule returned when the link names no edition. A link has an
        edition or a skip reason, never both or neither.
    listed_at
        The 14-digit upload stamp in the URL's path, from the shape's parser.
    """

    url: str
    title: str
    position: int
    edition: EditionKey | None
    skip_reason: SkipReason | None
    listed_at: str

    def __post_init__(self) -> None:
        """Raise ValueError unless the link has an edition or a skip reason, and not both."""
        if (self.edition is None) == (self.skip_reason is None):
            raise ValueError(
                f"a link has an edition or a skip reason, never both or neither: {self}"
            )


@dataclass(frozen=True, slots=True)
class Listing:
    """The links of one listing page, in page order.

    Attributes
    ----------
    source
        The catalog id of the listing's source.
    html_sha256
        The `Sha256` of the page's text encoded as UTF-8.
    """

    source: str
    url: str
    html_sha256: Sha256
    links: tuple[ListedLink, ...]


def parse_listing(source: SourceEntry, url: str, html: str) -> Listing | Finding:
    """Read a listing page into its links, or return a BLOCK finding.

    The source's shape picks the parser, and the title rule of its series reads each link's title
    as an `EditionKey` or a `SkipReason`. Each URL moves to the canonical host. A link to a file
    that the source names `Mistitled` takes the edition of that record. Any other link whose
    edition ends outside the fiscal year that the page's URL names, as in
    ``/documents/fy-2016-``, is skipped as `SkipReason.NOT_A_MONTH_OF_ITS_PAGE`. The findings are
    listing_unsupported, for a series with no title rule or a shape with no parser yet, and
    listing_unreadable from the shape's parser.
    """
    read_title = TITLE_RULES.get(source.series)
    if read_title is None:
        return _unsupported(source, f"no title rule reads the series {source.series}")
    match source.shape:
        case ListingShape.DOCUMENT_FINDER:
            page = document_finder.parse(source, html)
        case ListingShape.PHILA_DOCUMENTS:
            page = phila_documents.parse(source, html)
        case ListingShape.MANUAL:
            return _unsupported(source, f"no parser reads the shape {source.shape} yet")
    if isinstance(page, Finding):
        return page
    printed = {each.url: each.edition(source.series) for each in source.mistitled}
    links = []
    for position, link in enumerate(page):
        # QCASH-Q04: admin.phila.gov and www.phila.gov serve the same file.
        canonical = ADMIN_HOST.sub(r"\1www.phila.gov/", link.url)
        named = printed.get(canonical) or _on_its_page(read_title(link.title), url)
        match named:
            case EditionKey() as edition:
                skip_reason = None
            case SkipReason() as skip_reason:
                edition = None
            case unhandled:
                assert_never(unhandled)
        links.append(
            ListedLink(canonical, link.title, position, edition, skip_reason, link.listed_at)
        )
    return Listing(source.id, url, Sha256(sha256(html.encode()).hexdigest()), tuple(links))


def _on_its_page(read: EditionKey | SkipReason, url: str) -> EditionKey | SkipReason:
    year = PAGE_YEAR.search(url)
    match read:
        case EditionKey(period=period) if year and fiscal_year_of(period.end) != int(year[1]):
            return SkipReason.NOT_A_MONTH_OF_ITS_PAGE
    return read


def _unsupported(source: SourceEntry, message: str) -> Finding:
    return Finding(Severity.BLOCK, "listing_unsupported", source.id, message)
