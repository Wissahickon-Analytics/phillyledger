"""Decide what a fetch stores and indexes, from the bytes it downloaded and the index."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import date
from enum import StrEnum
from re import compile, escape
from types import MappingProxyType
from typing import assert_never

from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256
from checkedtables.table import Finding, Severity
from datadesk.core.catalog import HELD, held_address
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period
from datadesk.core.index import add_versions, render_index
from datadesk.core.periods import MONTHS, QUARTER_ENDS, fiscal_period
from datadesk.core.records import EditionNote, NoteKind, RepoRecords
from datadesk.core.vocab import Window
from datadesk.core.watch import FetchRequest, PullRequestPlan

INDEX_PATH = "packages/datadesk/src/datadesk/data/index.jsonl"
BRANCH = "fetch/index"
TITLE = "feat(datadesk): index fetched reports"

# QCASH-Q05, QOBL-Q04: the cover prints "FOR THE PERIOD ENDING <Month> <D>, <YYYY>".
# QOBL-Q02: a line break or U+00A0 may stand between any two of its words.
PERIOD_ENDING = compile(r"(?i)\bPERIOD\s+ENDING\b(?:\s+(\w+)\s+(\d{1,2}),?\s+(\d{4})(?!\d))?")
FISCAL_YEAR = compile(r"(?i)\bFISCAL\s+(?:YEAR\s+)?([1-9]\d{3})(?!\d)")
# MCITY-Q05: page 1 prints "MONTH OF <MONTH>", and "October 31,2018" on one report of the City.
# MCITY-Q07, MSCH-Q05: a sentence may name another month. Only the caption has FISCAL YEAR TO DATE
# after it, past capitals, figures and marks, and only the City's date is a line of its own.
COLLECTIONS_MONTH = compile(
    r"\b(?i:MONTH\s+OF)\s+([A-Za-z]+)\b[^a-z\n]*\s+FISCAL\s+YEAR\s+TO\s+DATE\b"
)
COLLECTIONS_DAY = compile(r"(?m)^\s*([A-Za-z]+)\s+\d{1,2},\s*\d{4}\s*$")
COLLECTIONS_YEAR = compile(r"\bFY\s*([1-9]\d{3})(?!\d)")
# MCITY-Q06: the City's September 2016 and the School District's September 2017.
COLLECTIONS_MONTHS = MappingProxyType({**MONTHS, "septmeber": 9, "sept": 9})
# WAGE-Q14: a column of a tax page is headed "Jan 2014", "Mar-21", "Jul - Sep 2021" or "June 2022".
TAX_MONTH = compile(r"\b([A-Za-z]+)(?:\s+([1-9]\d{3})|-(\d{2}))(?!\d)")
TAX_MONTHS = MappingProxyType({**MONTHS, **{name[:3]: month for name, month in MONTHS.items()}})
# WAGE-Q34: a year to date is titled "Wage Tax by Industry - July - December" over "FYTD 2023".
TAX_YEAR_TO_DATE = compile(r"-\s*July\s*-\s*([A-Za-z]+)\b")
TAX_FYTD = compile(r"\bFYTD\s+([1-9]\d{3})(?!\d)")
# BSALES-Q17: page 1 of a BIRT report prints "Period: 12/31/2017 Period: 12/31/2016".
BIRT_YEAR = compile(r"\bPeriod:\s*12/31/([1-9]\d{3})(?!\d)")
RESIDENCY_YEARS = compile(
    r"(?i)\bCalendar\s+Years\s+([1-9]\d{3})\s+(?:and|through)\s+([1-9]\d{3})(?!\d)"
)
# SUPCAP-Q03: the cover prints "Fiscal Year Ended June 30, 2003".
SUPPLEMENTAL_YEAR = compile(r"(?i)\bFISCAL\s+YEAR\s+ENDED\s+JUNE\s+30,\s*([1-9]\d{3})(?!\d)")
_STORE_KEY = compile(r"pdf/([0-9a-f]{2})/\1[0-9a-f]{62}\.pdf")


@dataclass(frozen=True, slots=True)
class Fetched:
    """What the shell got for one fetch request, before any decision.

    `sha256` is the `Sha256` of the body and `size` its length. `page1_text` is the text the PDF
    reader read from page 1. For a status other than 200, `sha256` and `page1_text` are None and
    `size` is 0.
    """

    request: FetchRequest
    status: int
    sha256: Sha256 | None
    size: int
    page1_text: str | None


class PeriodRefusal(StrEnum):
    """Why a period reader cannot read a period from page 1. Each value is a finding code.

    Attributes
    ----------
    UNREADABLE
        The page has no caption, or has one with no date a program can read.
    AMBIGUOUS
        Two captions give different periods.
    NOT_A_QUARTER_END
        The printed date ends no quarter.
    """

    UNREADABLE = "period_unreadable"
    AMBIGUOUS = "period_ambiguous"
    NOT_A_QUARTER_END = "period_not_a_quarter_end"


class StoreKey(str):
    """The archive bucket's key for one PDF, ``pdf/<the sha's first two characters>/<sha>.pdf``.

    It equals its text, so the store takes it as a key. The constructor is the one builder, and
    it checks the form, the two characters of the folder included.

    Raises
    ------
    ValueError
        When the value is not a `str` of that form, with a sha of 64 lowercase hex characters.
        Code builds a key from a sha, so a bad one is a broken invariant, not a finding.
    """

    __slots__ = ()

    def __new__(cls, text: str) -> "StoreKey":  # noqa: PYI034
        """Build the key from the text the check matched, never from `str(text)`."""
        checked = _STORE_KEY.fullmatch(text) if isinstance(text, str) else None
        if checked is None:
            raise ValueError(f"store key {text!r} is not pdf/<sha[:2]>/<sha>.pdf")
        return super().__new__(cls, checked.group())

    def __repr__(self) -> str:
        """Return the expression that rebuilds this key, such as ``StoreKey('pdf/7c/...')``."""
        return f"StoreKey({super().__repr__()})"


@dataclass(frozen=True, slots=True)
class StoreObject:
    """A file to put in the archive bucket: its `Sha256`, and the key `pdf_key` gives it."""

    sha256: Sha256
    dest_key: StoreKey


@dataclass(frozen=True, slots=True)
class HttpFailure:
    """A fetch that got no bytes, and the status its GET answered. Its code is "http_<status>"."""

    status: int


class Refusal(StrEnum):
    """Why `plan_fetch` refuses bytes it got, other than a period reader's refusal.

    Each value is the code that the fetch pull request's body prints.

    Attributes
    ----------
    CONTENT_ALIAS
        The sha is indexed under another edition (MSCH-Q01).
    SUPERSEDED_SHA_RELISTED
        The sha is a version of the edition that a newer version supersedes.
    LISTED_BEFORE_CURRENT
        New bytes listed before the edition's current version.
    PERIOD_MISMATCH
        Page 1 prints another period, and no PRINTED_PERIOD note clears it (QOBL-Q06).
    PERIOD_UNSUPPORTED
        The series has no period reader.
    HELD_SHA_DIFFERS
        The bytes are not the held copy that the catalog names by its sha256.
    VERSIONS_OUT_OF_ORDER, SUPERSEDES_OUTSIDE_EDITION, TWO_CURRENT_VERSIONS, BROKEN_CHAIN
        The index with the new line breaks that rule of `index_problem`, as `add_versions`
        reports it.
    """

    CONTENT_ALIAS = "content_alias"
    SUPERSEDED_SHA_RELISTED = "superseded_sha_relisted"
    LISTED_BEFORE_CURRENT = "listed_before_current"
    PERIOD_MISMATCH = "period_mismatch"
    PERIOD_UNSUPPORTED = "period_unsupported"
    HELD_SHA_DIFFERS = "held_sha_differs"
    VERSIONS_OUT_OF_ORDER = "versions_out_of_order"
    SUPERSEDES_OUTSIDE_EDITION = "supersedes_outside_edition"
    TWO_CURRENT_VERSIONS = "two_current_versions"
    BROKEN_CHAIN = "broken_chain"


@dataclass(frozen=True, slots=True)
class Rejection:
    """A fetch request whose bytes are not indexed, and why."""

    request: FetchRequest
    reason: HttpFailure | PeriodRefusal | Refusal


@dataclass(frozen=True, slots=True)
class FetchPlan:
    """Everything a fetch decided: what to store, what to index, what it refused, and the PR.

    `pull_request.files` is empty when no line is added. Otherwise it holds one file,
    `INDEX_PATH` with the whole index after every added line. The body lists each added line
    (edition id, sha, URLs) and each rejection (edition id, URL, reason).
    """

    store: tuple[StoreObject, ...]
    index_add: tuple[DocumentVersion, ...]
    rejections: tuple[Rejection, ...]
    pull_request: PullRequestPlan


def qcmr_period(page1_text: str) -> Period | PeriodRefusal:
    """Read the quarter that a QCMR cover prints.

    The cover prints "FOR THE PERIOD ENDING <Month> <D>, <YYYY>" (QCASH-Q05, QOBL-Q04). Every
    such caption on page 1 is read, and all of them must give one date.

    Returns
    -------
    Period | PeriodRefusal
        The three months that end on the printed date, or the reason no period is read.
    """
    read = [_printed_date(*phrase) for phrase in PERIOD_ENDING.findall(page1_text)]
    ends = {end for end in read if end is not None}
    if not read or None in read:
        return PeriodRefusal.UNREADABLE
    if len(ends) > 1:
        return PeriodRefusal.AMBIGUOUS
    (end,) = ends
    if (end.month, end.day) not in QUARTER_ENDS:
        return PeriodRefusal.NOT_A_QUARTER_END
    return Period(date(end.year, end.month - 2, 1), end)


def bib_period(page1_text: str) -> Period | PeriodRefusal:
    """Read the fiscal year that page 1 of a Budget in Brief book or a sales tax report prints.

    The cover prints "FOR FISCAL YEAR <YYYY>". Page 1 of the FY2010 book is a contents page
    that prints "Fiscal 2010 Operating Budget". Every "FISCAL YEAR <YYYY>" and "Fiscal <YYYY>"
    phrase of page 1 is read, in any case, and all of them must give one year. A scan's page 1
    has no word (BIB-Q36). A sales tax page prints "Fiscal Year <YYYY> Collections", and the
    first page of a file of several years is the newest (BSALES-Q11).

    Returns
    -------
    Period | PeriodRefusal
        The fiscal year from July 1 to June 30, or `PeriodRefusal.UNREADABLE` for a page with
        no such phrase, or `PeriodRefusal.AMBIGUOUS` for phrases of two years.
    """
    return _one_fiscal_year(FISCAL_YEAR.findall(page1_text))


def supplemental_period(page1_text: str) -> Period | PeriodRefusal:
    """Read the fiscal year that the cover of a supplemental report prints.

    The cover prints "Fiscal Year Ended June 30, <YYYY>" (SUPCAP-Q03). Every such phrase of page 1
    is read, in any case, and all of them must give one year. A scan's page 1 has no word.

    Returns
    -------
    Period | PeriodRefusal
        The fiscal year from July 1 to June 30, or `PeriodRefusal.UNREADABLE` for a page with
        no such phrase, or `PeriodRefusal.AMBIGUOUS` for phrases of two years.
    """
    return _one_fiscal_year(SUPPLEMENTAL_YEAR.findall(page1_text))


def _one_fiscal_year(printed: Sequence[str]) -> Period | PeriodRefusal:
    years = {int(year) for year in printed}
    if not years:
        return PeriodRefusal.UNREADABLE
    if len(years) > 1:
        return PeriodRefusal.AMBIGUOUS
    (year,) = years
    return Period(date(year - 1, 7, 1), date(year, 6, 30))


def collections_period(page1_text: str) -> Period | PeriodRefusal:
    """Read the calendar month that a monthly collections report prints, the City's or the School's.

    The caption prints "MONTH OF <MONTH>" before FISCAL YEAR TO DATE, and the column of the budget
    prints the fiscal year as "FY<YYYY>" (MCITY-Q04). A sentence above or below the caption may
    name another month, and is not read (MCITY-Q07, MSCH-Q05). On a page with no caption a date on
    a line of its own names the month. The City's March 2016 prints no fiscal year, and its
    estimates are headed "March 2016", so a page with no FY label takes the calendar year printed
    after its month's name.

    Returns
    -------
    Period | PeriodRefusal
        The month, from its first day to its last. `PeriodRefusal.UNREADABLE` for a page with no
        caption or date, a word that names no month, or no year. `PeriodRefusal.AMBIGUOUS` for
        two years.
    """
    caption = COLLECTIONS_MONTH.search(page1_text) or COLLECTIONS_DAY.search(page1_text)
    month = COLLECTIONS_MONTHS.get(caption[1].casefold()) if caption else None
    if caption is None or month is None:
        return PeriodRefusal.UNREADABLE
    basis, years = Window.FISCAL_YEAR, set(COLLECTIONS_YEAR.findall(page1_text))
    if not years:
        dated = compile(rf"(?i)\b{caption[1]}\s+([1-9]\d{{3}})(?!\d)")
        basis, years = Window.MONTH, set(dated.findall(page1_text))
    if not years:
        return PeriodRefusal.UNREADABLE
    if len(years) > 1:
        return PeriodRefusal.AMBIGUOUS
    (year,) = years
    return fiscal_period(basis, int(year), (month, month))


def tax_month_period(page1_text: str) -> Period | PeriodRefusal:
    """Read the month that a wage or a realty transfer tax report runs through.

    Page 1 heads a column for the report's own period and one for the same period of each earlier
    year, so the latest month it prints is the report's. A year to date prints fiscal years and no
    month in those headings, and its title names its last month.

    Returns
    -------
    Period | PeriodRefusal
        The month, from its first day to its last, or `PeriodRefusal.UNREADABLE` for a page that
        prints none.
    """
    years = [int(year) for year in TAX_FYTD.findall(page1_text)]
    if years:
        title = TAX_YEAR_TO_DATE.search(page1_text)
        month = TAX_MONTHS.get(title[1].casefold()) if title else None
        if month is None:
            return PeriodRefusal.UNREADABLE
        return fiscal_period(Window.FISCAL_YTD, max(years), (month, month))
    ends = [
        (int(year or f"20{short}"), TAX_MONTHS[name.casefold()])
        for name, year, short in TAX_MONTH.findall(page1_text)
        if name.casefold() in TAX_MONTHS
    ]
    if not ends:
        return PeriodRefusal.UNREADABLE
    year, month = max(ends)
    return fiscal_period(Window.MONTH, year, (month, month))


def birt_period(page1_text: str) -> Period | PeriodRefusal:
    """Read the newest tax year that page 1 of a BIRT report prints, from its "Period:" line.

    The Tax Year caption under that line is wrong on two pages, and is not read (BSALES-Q18).

    Returns
    -------
    Period | PeriodRefusal
        January 1 to December 31, or `PeriodRefusal.UNREADABLE` for a page with no such line.
    """
    return _newest_year(BIRT_YEAR.findall(page1_text))


def residency_period(page1_text: str) -> Period | PeriodRefusal:
    """Read the newest calendar year in the title of page 1 of a wage tax report by residency.

    The title prints "Calendar Years 2020 and 2019" or "Calendar Years 2019 through 2021".

    Returns
    -------
    Period | PeriodRefusal
        January 1 to December 31, or `PeriodRefusal.UNREADABLE` for a page with no such title.
    """
    return _newest_year([year for pair in RESIDENCY_YEARS.findall(page1_text) for year in pair])


def _newest_year(years: Sequence[str]) -> Period | PeriodRefusal:
    if not years:
        return PeriodRefusal.UNREADABLE
    return fiscal_period(Window.CALENDAR_YEAR, int(max(years)), (1, 12))


PERIOD_READERS: MappingProxyType[str, Callable[[str], Period | PeriodRefusal]] = MappingProxyType(
    {
        "qcmr": qcmr_period,
        "bib": bib_period,
        "collections_city": collections_period,
        "collections_school": collections_period,
        "wage_industry": tax_month_period,
        "rtt": tax_month_period,
        "wage_residency": residency_period,
        "birt_sector": birt_period,
        "sales_sector": bib_period,
        "supplemental": supplemental_period,
    }
)


def confirm_period(
    series: str, page1_text: str, expected: EditionKey, notes: Sequence[EditionNote]
) -> Period | Finding:
    """Confirm the period that page 1 prints against the period the listing gave.

    The listing date and the printed period can disagree (QOBL-Q06). A printed period equal to
    `expected.period` is confirmed. Another one is confirmed only by a PRINTED_PERIOD note, on
    page 1 or on no page, that quotes words page 1 prints, with each run of whitespace read as
    one space and no word character right before or after the quote. The series' reader must
    read the quote alone as that same period, and the note's value must be its end in ISO form.
    No note clears a refusal. The caller passes only the notes on the file.

    Returns
    -------
    Period | Finding
        The confirmed period, or a BLOCK finding whose subject is `expected.id()`:
        period_unsupported for a series with no reader, the value of the reader's
        `PeriodRefusal` as plain text, or period_mismatch.
    """
    reader = PERIOD_READERS.get(series)
    if reader is None:
        return _block("period_unsupported", expected, f"no period reader for {series!r}")
    match reader(page1_text):
        case PeriodRefusal() as refusal:
            return _block(refusal.value, expected, f"the {series} period reader refuses page 1")
        case Period() as printed:
            if printed == expected.period:
                return expected.period
            if any(_clears(note, page1_text, printed, reader) for note in notes):
                return printed
            message = f"page 1 prints the period ending {printed.end}"
            return _block("period_mismatch", expected, message)
        case unhandled:
            assert_never(unhandled)


def plan_fetch(
    fetched: Sequence[Fetched],
    index: ArchiveIndex,
    notes: Sequence[EditionNote],
    records: RepoRecords,
) -> FetchPlan:
    """Decide, for each fetched file in order, whether to store it, index it or refuse it.

    A working index starts as `index` and grows after each added line, so two requests in one
    batch see each other. The first rule that fits a fetch decides it.

    1. A status other than 200 is refused as "http_<status>", and bytes for a held copy whose
       sha is not the copy's as held_sha_differs.
    2. A sha indexed under another edition is refused as content_alias (MSCH-Q01).
    3. A sha indexed under the request's edition that is not its current version is refused as
       superseded_sha_relisted. With bytes A, then B, then A again, B stays current.
    4. The current sha at a URL its line holds adds nothing.
    5. The current sha at a new URL stores nothing and adds the URL to its line, which keeps the
       later listed_at. A held copy has no URL to add.
    6. A new sha must pass `confirm_period`, with the notes on that sha, unless the records
       file of the request's edition holds a word source that gives the sha to OCR on every
       page. Such a scan has no cover a reader can read, so its line holds no printed period
       (docs/plans/step-07.md, fact 4). New bytes listed before the current version are refused
       as listed_before_current. Otherwise the sha gets one object to store and a line that
       supersedes the current version, with the request's `via`.

    A finding from `add_versions` refuses the fetch with its code.
    """
    working = index
    store: list[StoreObject] = []
    index_add: list[DocumentVersion] = []
    rejections: list[Rejection] = []
    for fetch in fetched:
        match _decide(fetch, working, notes, records):
            case Rejection() as rejection:
                rejections.append(rejection)
            case DocumentVersion() as version:
                match add_versions(working, (version,)):
                    case Finding() as finding:
                        rejections.append(Rejection(fetch.request, _reason(finding.code)))
                    case ArchiveIndex() as grown:
                        if working.by_sha(version.sha256) is None:
                            store.append(StoreObject(version.sha256, pdf_key(version.sha256)))
                        index_add.append(version)
                        working = grown
            case None:
                pass
    files = ((INDEX_PATH, render_index(working)),) if index_add else ()
    pull_request = PullRequestPlan(files, BRANCH, TITLE, _body(index_add, rejections))
    return FetchPlan(tuple(store), tuple(index_add), tuple(rejections), pull_request)


def _decide(
    fetch: Fetched, index: ArchiveIndex, notes: Sequence[EditionNote], records: RepoRecords
) -> Rejection | DocumentVersion | None:
    request = fetch.request
    edition = request.edition
    if fetch.status != 200 or fetch.sha256 is None:
        return Rejection(request, HttpFailure(fetch.status))
    copy = request.url.startswith(HELD)
    if copy and request.url != held_address(fetch.sha256):
        return Rejection(request, Refusal.HELD_SHA_DIFFERS)
    urls = () if copy else (request.url,)
    held = index.by_sha(fetch.sha256)
    current = index.current(edition)
    if held is not None:
        if held.edition != edition:
            return Rejection(request, Refusal.CONTENT_ALIAS)
        if held != current:
            return Rejection(request, Refusal.SUPERSEDED_SHA_RELISTED)
        if set(urls) <= set(held.urls):
            return None
        return replace(held, urls=urls, listed_at=request.listed_at)
    own_notes = [note for note in notes if note.doc_sha256 == fetch.sha256]
    period = (
        None
        if _scanned(fetch.sha256, edition, records)
        else confirm_period(edition.series, fetch.page1_text or "", edition, own_notes)
    )
    if isinstance(period, Finding):
        return Rejection(request, _reason(period.code))
    if current is not None and request.listed_at < current.listed_at:
        return Rejection(request, Refusal.LISTED_BEFORE_CURRENT)
    return DocumentVersion(
        sha256=fetch.sha256,
        edition=edition,
        listed_at=request.listed_at,
        urls=urls,
        title=request.title,
        printed_period=period,
        supersedes=None if current is None else current.sha256,
        via=request.via,
    )


def _scanned(sha: Sha256, edition: EditionKey, records: RepoRecords) -> bool:
    """Whether the records file of the edition gives the file to OCR on every page.

    Such a file is a scan (``docs/plans/step-07.md``, shape 7), and any other needs its cover.
    """
    return any(
        plan.doc_sha256 == sha and plan.source is SourceKind.OCR and not plan.pages
        for file in records.files
        if file.stem == edition.stem()
        for plan in file.word_sources
    )


def pdf_key(sha: Sha256) -> StoreKey:
    """Return the key under which the archive bucket keeps the PDF whose sha256 is `sha`.

    The key is ``pdf/<the sha's first two characters>/<sha>.pdf``. It is built from the sha
    alone, so one file's bytes have one key.
    """
    return StoreKey(f"pdf/{sha[:2]}/{sha}.pdf")


def _reason(code: str) -> PeriodRefusal | Refusal:
    """Give the code of a finding of `confirm_period` or `add_versions` its member.

    Both return a `Finding`, whose code is plain text. A code that is a member of neither list
    raises ValueError, since it is a bug.
    """
    return PeriodRefusal(code) if code in PeriodRefusal else Refusal(code)


def _code(reason: HttpFailure | PeriodRefusal | Refusal) -> str:
    match reason:
        case HttpFailure():
            return f"http_{reason.status}"
        case PeriodRefusal() | Refusal():
            return reason.value
        case unhandled:
            assert_never(unhandled)


def _body(added: Sequence[DocumentVersion], rejections: Sequence[Rejection]) -> str:
    lines = [" ".join((v.edition.id(), v.sha256, *v.urls)) for v in added]
    refused = [f"{r.request.edition.id()} {r.request.url} {_code(r.reason)}" for r in rejections]
    return f"{_section('Index lines added', lines)}\n{_section('Rejected', refused)}"


def _section(heading: str, items: Sequence[str]) -> str:
    return f"{heading}:\n" + "".join(f"- {item}\n" for item in items or ["none"])


def _printed_date(month: str, day: str, year: str) -> date | None:
    number = MONTHS.get(month.casefold())
    if number is None:
        return None
    try:
        return date(int(year), number, int(day))
    except ValueError:
        return None


def _clears(
    note: EditionNote,
    page1_text: str,
    printed: Period,
    reader: Callable[[str], Period | PeriodRefusal],
) -> bool:
    return (
        note.kind == NoteKind.PRINTED_PERIOD
        and note.page in (None, 1)
        and _quotes(page1_text, note.printed)
        and reader(note.printed) == printed
        and note.value == printed.end.isoformat()
    )


def _quotes(page1_text: str, quote: str) -> bool:
    pattern = compile(rf"(?<!\w){escape(_collapsed(quote))}(?!\w)")
    return pattern.search(_collapsed(page1_text)) is not None


def _collapsed(text: str) -> str:
    return " ".join(text.split())


def _block(code: str, expected: EditionKey, message: str) -> Finding:
    return Finding(Severity.BLOCK, code, expected.id(), message)
