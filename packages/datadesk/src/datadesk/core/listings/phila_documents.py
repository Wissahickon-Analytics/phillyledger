"""Read the document table of a phila.gov/documents page into its links."""

from html.parser import HTMLParser

from checkedtables.table import Finding
from datadesk.core.catalog import SourceEntry
from datadesk.core.listings.document_finder import UPLOAD_STAMP, PageLink, unreadable


class _DocumentRows(HTMLParser):
    """The URL and the title of each document row of a page, in page order.

    A row is a `tr` of the class `clickable-row`. Its `data-href` is the file's URL, and the first
    text of a `span` of the class `title` is its title. The icon link that repeats the file and
    the links outside a row, such as the images of the page's `meta` tags, are not read.
    """

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[tuple[str, str]] = []
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        fields = dict(attrs)
        classes = (fields.get("class") or "").split()
        if tag == "tr" and "clickable-row" in classes:
            self.rows.append((fields.get("data-href") or "", ""))
        self._in_title = tag == "span" and "title" in classes

    def handle_endtag(self, tag: str) -> None:
        self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title and self.rows and not self.rows[-1][1]:
            url, _ = self.rows[-1]
            self.rows[-1] = (url, " ".join(data.split()))


def parse(source: SourceEntry, html: str) -> tuple[PageLink, ...] | Finding:
    """Read the document rows of a page, in page order, each title with single spaces.

    Each of these is a BLOCK listing_unreadable finding: a page with no document row, a row with
    no URL or no title, and a URL with no upload stamp in its path.
    """
    page = _DocumentRows()
    page.feed(html)
    page.close()
    if not page.rows:
        return unreadable(source, "the page has no document row")
    links: list[PageLink] = []
    for position, (url, title) in enumerate(page.rows):
        if not url or not title:
            return unreadable(source, f"row {position} has no title or no URL")
        stamp = UPLOAD_STAMP.match(url)
        if stamp is None:
            return unreadable(source, f"{url} has no upload stamp in its path")
        links.append(PageLink(title, url, stamp[1]))
    return tuple(links)
