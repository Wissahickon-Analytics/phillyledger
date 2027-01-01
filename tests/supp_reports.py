"""The statements that the supplemental reports print, beside the list of their contents pages.

`statements` reads each page's own title, schedule, fund and captions, and `contents` the lines of
the contents pages, so `against_contents` compares two readings of a report that share no line.
Neither uses a parser of the tables, which the list is there to check.

`python -m tests.supp_reports <folder> <out>` reads every PDF of a folder and writes `files.tsv`
and `pages.tsv` to `<out>`. `files.tsv` has the sha of each file and, with a third folder of held
copies, the sha of the copy whose cover prints the same year. Each finding is printed, and the run
exits 1 when it has one.
"""

import csv
import re
import sys
from collections import Counter
from collections.abc import Sequence
from hashlib import sha256
from pathlib import Path
from typing import NamedTuple

from checkedtables.lines import page_lines
from checkedtables.refs import Sha256
from checkedtables.words import Document
from datadesk.core.domain import EditionKey, Period
from datadesk.core.fetch import supplemental_period
from datadesk.core.parse_plan import text_layer_job
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.ports import LocalCache, ObjectStore
from datadesk.shell.run_parse import extract_words, merged_document

type Lines = Sequence[str]

SUMMARIES = frozenset(
    f"supplemental_{name}"
    for name in ("summary_revenues", "summary_activity", "summary_encumbrances", "capital_summary")
)
UNPUBLISHED = frozenset({"supplemental_summary_encumbrances", "supplemental_encumbrances"})
# SUPOP-Q50: the contents page of FY2025 splits words of the titles, so these have no space.
TITLES = {
    "supplemental_summary_revenues": "SUMMARYSTATEMENTOFNETREVENUES?BYFUND",
    "supplemental_summary_activity": "SUMMARYSTATEMENTOF(CURRENTYEAR)?APPROPRIATIONACTIVITYBYFUND",
    "supplemental_summary_encumbrances": "SUMMARYSTATEMENTOFPRIORYEARS'ENCUMBRANCESBYFUND",
    "supplemental_revenues_by_source": "STATEMENTOFNETREVENUES?BYMAJORSOURCE",
    "supplemental_revenues": "STATEMENTOFNETREVENUES?",
    "supplemental_fund_by_class": "STATEMENTOFAPPROPRIATIONACTIVITYBYMAJORCLASS",
    "supplemental_agency_by_class": "STATEMENTOFBUDGETAGENCYAPPROPRIATIONACTIVITYBYMAJORCLASS",
    "supplemental_encumbrances": "STATEMENTOFPRIORYEARS'ENCUMBRANCESBYBUDGETAGENCY",
    "supplemental_capital_summary": "SUMMARYSTATEMENTOFCAPITALBUDGETACTIVITY",
    "supplemental_capital_activity": r"STATEMENTOF(\d{4})?CAPITALBUDGETACTIVITY",
    "supplemental_capital_prior": "STATEMENTOFPRIORYEAR('S|S')(CAPITALBUDGET)?ACTIVITY",
}
REVENUE, CLASSES = ("COLLECTED",), ("APPROPRIATIONS", "OBLIGATIONS")
CAPTIONS = {
    "supplemental_summary_revenues": REVENUE,
    "supplemental_summary_activity": CLASSES,
    "supplemental_summary_encumbrances": ("CREDITED",),
    "supplemental_revenues_by_source": REVENUE,
    "supplemental_revenues": REVENUE,
    "supplemental_fund_by_class": CLASSES,
    "supplemental_agency_by_class": CLASSES,
    "supplemental_encumbrances": ("CREDITED",),
    "supplemental_capital_summary": ("MERGED", "OBLIGATIONS"),
    "supplemental_capital_activity": ("ADJUSTMENTS", "OBLIGATIONS"),
    "supplemental_capital_prior": ("MERGED", "ENCUMBERED"),
}
SCHEDULES = (
    ("I-A", "supplemental_summary_revenues"),
    ("I-B", "supplemental_summary_activity"),
    ("I-C", "supplemental_summary_encumbrances"),
    ("I-D-[16]", "supplemental_revenues_by_source"),
    ("I-(D-2|[E-Z]-1)", "supplemental_revenues"),
    ("I-(D-3|[E-Z]-2)", "supplemental_fund_by_class"),
    ("I-(D-4|[E-Z]-3)", "supplemental_agency_by_class"),
    ("I-(D-5|[E-Z]-4)", "supplemental_encumbrances"),
    ("II-A", "supplemental_capital_summary"),
    ("II-A-[13]", "supplemental_capital_activity"),
    ("II-A-[24]", "supplemental_capital_prior"),
)
FUNDS = {
    "GENERAL FUND": "phl_fund_general",
    "GENERAL FUND-BUDGET STABILIZATION RESERVE FUND": "phl_fund_budget_stabilization",
    "COUNTY LIQUID FUELS TAX FUND": "phl_fund_county_liquid_fuels",
    "SPECIAL GASOLINE TAX FUND": "phl_fund_special_gasoline_tax",
    "HEALTHCHOICES BEHAVIORAL HEALTH FUND": "phl_fund_healthchoices_behavioral_health",
    "HOTEL ROOM RENTAL TAX FUND": "phl_fund_hotel_tax",
    "GRANTS REVENUE FUND": "phl_fund_grants_revenue",
    "COMMUNITY DEVELOPMENT FUND": "phl_fund_community_development",
    "COMMUNTIY DEVELOPMENT FUND": "phl_fund_community_development",
    "CAR RENTAL TAX FUND": "phl_fund_car_rental_tax",
    "HOUSING TRUST FUND": "phl_fund_housing_trust",
    "WAGE TAX REDUCTION FUND": "phl_fund_wage_tax_reduction",
    "ACUTE CARE HOSPITAL ASSESSMENT FUND": "phl_fund_acute_care_hospital",
    "DEMOLITION FUND": "phl_fund_demolition",
    "PARKS & RECREATION PROGRAM FACILITIES FUND": "phl_fund_parks_recreation_programs",
    "TRANSPORTATION FUND": "phl_fund_transportation",
    "WATER FUND": "phl_fund_water",
    "WATER OPERATING FUND": "phl_fund_water",
    "WATER RESIDUAL FUND": "phl_fund_residual",
    "AVIATION FUND": "phl_fund_aviation",
    "CAPITAL PROJECTS FUNDS": "phl_fund_capital_projects",
    "CAPITAL IMPROVEMENT FUND": "phl_fund_capital_projects",
    "CAPITAL IMPROVEMENT FUNDS": "phl_fund_capital_projects",
    "INDUSTRIAL AND COMMERCIAL DEVELOPMENT FUND": "phl_fund_industrial_commercial_development",
}
# SUPOP-Q51: the contents page lists the reserve's Schedule I-D-6 under "General Fund".
LISTED_UNDER = {"phl_fund_budget_stabilization": "phl_fund_general"}
GROUPS = re.compile(r"(PART II?-.*|SPECIAL REVENUE FUNDS|ENTERPRISE FUNDS)( \(CONTINUED\))?")
SCHEDULE = re.compile(r"(?<!OF )\b(?:SCHEDULE|EXHIBIT) ([IVX]+(?:-[A-Z0-9]+)+)$")
CONTENTS = re.compile(
    r"(?:SCHEDULE|EXHIBIT) ([IVX]+(?:-[A-Z0-9])+) ?((?:SUMMARY )?STATEMENT.*?)[ .…]*(\d[\d ]*)$"
)
AMOUNT = re.compile(r"\d,\d{3}\b")
FOLIO = re.compile(r"\d{1,3}")


class Placed(NamedTuple):
    """One statement on one page, its place among the statements of that page counted from 1.

    `printed` is the title that the page prints, where that title names another table.
    """

    page: int
    place: int
    schedule: str
    fund: str
    table: str
    printed: str


class Listed(NamedTuple):
    """One line of a contents page, its folio the printed number of the statement's first page."""

    schedule: str
    fund: str
    table: str
    folio: int


class File(NamedTuple):
    """One PDF, with the edition that its cover prints, or "" when the cover prints none."""

    edition: str
    file: str
    sha256: str
    held_sha256: str
    pages: int
    words: int
    pages_with_no_word: int
    cid_words: int
    turned_pages: int


def _plain(text: str) -> str:
    """Return a line in capitals, with plain hyphens and apostrophes and no space at a hyphen.

    FY2021 prints "Schedule I ‐ D ‐ 2" (SUPOP-Q32), FY2024 "Schedule I- Q -4", and the contents
    pages "I -A".
    """
    text = text.upper().replace("\u2010", "-").replace("\u2013", "-").replace("\u2019", "'")
    return re.sub(" ?- ?", "-", " ".join(text.split()))


def _table_titled(title: str) -> str | None:
    bare = title.replace(" ", "")
    return next((table for table, form in TITLES.items() if re.fullmatch(form, bare)), None)


def _table_scheduled(schedule: str) -> str | None:
    return next((table for form, table in SCHEDULES if re.fullmatch(form, schedule)), None)


def statements(pages: Sequence[Lines]) -> tuple[tuple[Placed, ...], tuple[str, ...]]:
    """Return every statement of a report by page, and what no rule here could file.

    A statement's table is the one of its schedule, and its captions must be that table's. Its
    title decides nothing: page 52 of FY2003 prints the agency statement's title over the
    encumbrances of Schedule I-J-4 (SUPOP-Q47). Each continued page prints the whole heading
    again. Page 82 of FY2019 alone leaves out the captions (SUPOP-Q72), so its title must agree.
    """
    placed: list[Placed] = []
    findings: list[str] = []
    seen: dict[Lines, int] = {}
    for page, printed in enumerate(pages, 1):
        lines = [_plain(line) for line in printed]
        if any(CONTENTS.match(line) for line in lines):
            continue
        body = tuple(line for line in lines if not FOLIO.fullmatch(line))
        starts = [i for i, line in enumerate(lines) if "STATEMENT OF" in line]
        if starts and (first := seen.setdefault(body, page)) != page:
            findings.append(f"page {page} prints page {first} again")
        if placed and not starts and any(AMOUNT.search(line) for line in lines):
            findings.append(f"page {page} prints amounts and no statement's title")
        for place, start in enumerate(starts, 1):
            end = starts[place] if place < len(starts) else len(lines)
            title = SCHEDULE.sub("", lines[start]).strip()
            shown = " ".join(printed[start].split())[: len(title)]
            titled = _table_titled(title)
            if titled is None:
                findings.append(f"page {page}: no known statement is titled {shown!r}")
                continue
            heading = (
                *lines[start : min(start + 4, end)],
                *reversed(lines[max(0, start - 3) : start]),
            )
            schedule = next(
                (found[1] for line in heading if (found := SCHEDULE.search(line))), None
            )
            if schedule is None:
                findings.append(f"page {page}: {shown!r} prints no schedule")
                continue
            table = _table_scheduled(schedule)
            captions = " ".join(lines[start + 1 : min(start + 10, end)])
            if (
                placed
                and schedule == placed[-1].schedule
                and titled == table
                and not any(word in captions for words in CAPTIONS.values() for word in words)
            ):
                findings.append(f"page {page} goes on with {schedule} and prints no captions")
            elif table is None or not all(word in captions for word in CAPTIONS[table]):
                findings.append(
                    f"page {page}: the columns are not those of {table}, which {schedule} is"
                )
                continue
            above = [SCHEDULE.sub("", line).strip() for line in lines[:start]]
            banner = next(filter(None, reversed(above)), "")
            fund = "" if table in SUMMARIES else FUNDS.get(banner)
            if fund is None:
                findings.append(f"page {page}: no known fund is named {banner!r}")
                continue
            placed.append(
                Placed(page, place, schedule, fund, table, "" if titled == table else shown)
            )
    return tuple(placed), tuple(findings)


def contents(pages: Sequence[Lines]) -> tuple[tuple[Listed, ...], tuple[str, ...]]:
    """Return every line of the contents pages that lists a statement, and each it cannot read."""
    listed: list[Listed] = []
    findings: list[str] = []
    fund = ""
    for page, printed in enumerate(pages, 1):
        lines = [_plain(line) for line in printed]
        if not any(CONTENTS.match(line) for line in lines):
            continue
        for line in lines:
            if (found := CONTENTS.match(line)) is not None:
                table = _table_titled(found[2])
                if table is None:
                    findings.append(f"page {page}: no known statement is listed as {line!r}")
                    continue
                folio = int(found[3].replace(" ", ""))
                listed.append(Listed(found[1], "" if table in SUMMARIES else fund, table, folio))
            elif line in FUNDS:
                fund = FUNDS[line]
            elif re.match("SCHEDULE|EXHIBIT", line) or (
                re.search(r"FUNDS?( \(CONTINUED\))?$", line) and not GROUPS.fullmatch(line)
            ):
                findings.append(f"page {page}: the contents line {line!r} is not read")
    if not listed:
        findings.append("no contents page lists a statement")
    return tuple(listed), tuple(findings)


def against_contents(placed: Sequence[Placed], listed: Sequence[Listed]) -> tuple[str, ...]:
    """Return each way in which the pages and the contents page name different statements.

    A page's number less its folio never falls along a report: it is 8 from FY2010 on, and in
    FY2003 to FY2005 it grows by one at each page between two parts, which has no folio. Where it
    falls, one of the two folios is wrong, and the finding names both statements.
    """
    first = {each.schedule: each for each in reversed(placed)}
    lines = {each.schedule: each for each in listed}
    findings = [
        f"page {each.page} prints {schedule} and the contents page does not list it"
        for schedule, each in reversed(first.items())
        if schedule not in lines
    ]
    findings += [
        f"the contents page lists {schedule} and no page prints it"
        for schedule in lines
        if schedule not in first
    ]
    findings += [
        f"the contents page lists {schedule} {count} times"
        for schedule, count in Counter(each.schedule for each in listed).items()
        if count > 1
    ]
    before: tuple[Placed, Listed] | None = None
    for schedule, line in lines.items():
        if (each := first.get(schedule)) is None:
            continue
        if each.table != line.table:
            findings.append(
                f"{schedule} is {each.table} on page {each.page} and {line.table} in the contents"
            )
        if LISTED_UNDER.get(each.fund, each.fund) != line.fund:
            findings.append(
                f"{schedule} is of {each.fund} on page {each.page} and {line.fund} in the contents"
            )
        if before is not None:
            at, listing = before
            if each.page - line.folio < at.page - listing.folio:
                findings.append(
                    f"{schedule} stands at page {each.page} and folio {line.folio}, out of step "
                    f"with {at.schedule} at page {at.page} and folio {listing.folio}"
                )
        before = each, line
    return tuple(findings)


def texts_of(document: Document) -> tuple[Lines, ...]:
    return tuple(tuple(line.text for line in page_lines(page).lines) for page in document.pages)


def page_texts(
    store: ObjectStore, cache: LocalCache, reader: PdfPlumberReader, sha: Sha256
) -> tuple[Lines, ...]:
    """Return the lines of each page of an archived report."""
    job = text_layer_job(sha, (), (), reader.tool())
    extract_words(store, reader, cache, [job])
    return texts_of(merged_document(cache, [job.cache_key]))


def edition_of(page1_text: str) -> str:
    period = supplemental_period(page1_text)
    return EditionKey("supplemental", period).id() if isinstance(period, Period) else ""


def main(folder: Path, out: Path, held: Path | None = None) -> int:
    """Write the two files of a folder of reports, and return 1 when a page is not accounted for."""
    reader = PdfPlumberReader()
    copies = {
        edition_of(reader.page1_text(data)): sha256(data).hexdigest()
        for path in (() if held is None else sorted(held.glob("*.pdf")))
        for data in [path.read_bytes()]
    }
    files: list[File] = []
    rows: list[tuple[object, ...]] = []
    failed = False
    for path in sorted(folder.glob("*.pdf")):
        data = path.read_bytes()
        sha = Sha256(sha256(data).hexdigest())
        edition = edition_of(reader.page1_text(data))
        document = reader.words(data, sha, ())
        words = [word.text for page in document.pages for word in page.words]
        files.append(
            File(
                edition,
                path.name,
                sha,
                copies.get(edition, ""),
                len(document.pages),
                len(words),
                sum(not page.words for page in document.pages),
                sum("(cid:" in word for word in words),
                sum(page.rotation != 0 for page in document.pages),
            )
        )
        pages = texts_of(document)
        placed, findings = statements(pages)
        listed, unread = contents(pages)
        differ = against_contents(placed, listed)
        rows += [(edition, *each) for each in placed]
        bare = sorted(set(range(1, len(pages) + 1)) - {each.page for each in placed})
        published = {each.schedule for each in placed if each.table not in UNPUBLISHED}
        print(f"{path.name} {edition or 'no edition on the cover'}")
        print(f"  {len(published)} published statements; pages of no statement: {bare}")
        for finding in (*findings, *unread, *differ):
            print(f"  {finding}")
        failed = failed or not edition or bool(findings or unread or differ)
    out.mkdir(parents=True, exist_ok=True)
    tables = (("files.tsv", File._fields, files), ("pages.tsv", ("edition", *Placed._fields), rows))
    for name, header, lines in tables:
        with (out / name).open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, delimiter="\t", lineterminator="\n")
            writer.writerows([header, *lines])
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(*map(Path, sys.argv[1:])))
