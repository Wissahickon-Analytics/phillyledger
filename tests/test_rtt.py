from collections import Counter
from collections.abc import Mapping
from csv import DictReader
from dataclasses import replace
from datetime import date
from functools import cache

import pytest
from packages.datadesk.tests.core.editions import checked_of, repo
from tests.test_p1_pages import fixture_page
from tests.test_registry_data import REPO

from checkedtables.cells import Dash, NotApplicable
from checkedtables.checks.engine import Outcome, Result
from checkedtables.kinds import DashMeaning
from checkedtables.table import Finding, RowKey, RowKind, Severity, Table, TableId
from checkedtables.words import Document
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import Parsed, RepoSnapshot
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period, sort_versions
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.release.plan import edition_rows
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.tables import rtt

MARCH_2013 = date(2013, 3, 31)
DECEMBER_2013 = date(2013, 12, 31)
JUNE_2014 = date(2014, 6, 30)
AUGUST_2020 = date(2020, 8, 31)
OCTOBER_2020 = date(2020, 10, 31)
SEPTEMBER_2024 = date(2024, 9, 30)
FORMS = {
    (MARCH_2013, 1): "monthly_grid",
    (MARCH_2013, 2): "quarter",
    (DECEMBER_2013, 3): "calendar_year",
    (JUNE_2014, 3): "fiscal_year",
    (AUGUST_2020, 1): "monthly_comparison",
    (AUGUST_2020, 2): "fytd",
    (OCTOBER_2020, 1): "monthly_comparison",
    (SEPTEMBER_2024, 1): "quarter",
}
ENDS = tuple(dict.fromkeys(end for end, _ in FORMS))
ZONES = ("property", "location")
TOTAL, UNCLASSIFIED, VOIDED = (RowKey.of(line=line) for line in ("total", "unclassified", "voided"))


def document(end: date) -> Document:
    pages = tuple(
        fixture_page(f"rtt_{end:%Y_%m_%d}_p{number}") for each, number in FORMS if each == end
    )
    return Document(pages[0].doc_sha256, pages)


def checked_as(end: date, doc: Document, snapshot: RepoSnapshot | None = None) -> CheckedEdition:
    """Parse and check `doc` as the file of the report of the month that ends on `end`."""
    edition = EditionKey("rtt", Period(end.replace(day=1), end))
    url = f"https://city.test/{end}.pdf"
    version = DocumentVersion(doc.sha256, edition, "20250101000000", (url,), "", None, None)
    given = snapshot or repo()
    others = [each for each in given.index.versions if each.edition.series != "rtt"]
    snapshot = replace(given, index=ArchiveIndex(sort_versions((*others, version))))
    parsed = [
        run_parse_job(job, doc, parse_context(job, snapshot))
        for job in (ParseJob(doc.sha256, rtt.table_name(era.name), ()) for era in rtt.ERAS)
    ]
    (checked,) = checked_of(parsed, snapshot)
    return checked


@cache
def checked(end: date) -> CheckedEdition:
    return checked_as(end, document(end))


def table(end: date, form: str, zone: str) -> Table:
    wanted = TableId(f"rtt_{form}", (("zone", zone),))
    (only,) = [each for doc in checked(end).parsed for each in doc.tables if each.id == wanted]
    return only


def cells(of: Table, row: RowKey) -> dict[str, object]:
    (found,) = [each for each in of.rows if each.key == row]
    return dict(zip((column.name for column in of.columns), found.cells, strict=True))


def results(edition: CheckedEdition, check: str) -> list[Result]:
    return [each for each in edition.report.results if each.key.check_id == check]


def outcomes(edition: CheckedEdition, check: str) -> Counter[Outcome]:
    return Counter(each.outcome for each in results(edition, check))


def failing(edition: CheckedEdition) -> set[str]:
    return {each.key.check_id for each in edition.report.results if each.outcome is Outcome.FAIL}


def blocks(edition: CheckedEdition) -> set[str]:
    return {each.code for each in edition.gate.findings if each.severity is Severity.BLOCK}


def findings(edition: CheckedEdition) -> list[Finding]:
    read = [document.result for document in edition.parsed]
    return [found for each in read if isinstance(each, Parsed) for found in each.findings]


def printed_at(doc: Document, page: int, *texts: str) -> list[int]:
    """Return where a run of words stands on a page, in the order the page prints it."""
    words = doc.pages[page - 1].words
    runs = ((at, words[at : at + len(texts)]) for at in range(len(words)))
    return [at for at, run in runs if tuple(word.text for word in run) == texts]


def with_words(doc: Document, page: int, changes: Mapping[int, str]) -> Document:
    """Return the file with the words of a page at `changes` printed otherwise, or gone."""
    old = doc.pages[page - 1]
    words = tuple(
        replace(word, text=changes.get(at, word.text))
        for at, word in enumerate(old.words)
        if changes.get(at) != ""
    )
    pages = (*doc.pages[: page - 1], replace(old, words=words), *doc.pages[page:])
    return replace(doc, pages=pages)


def labeled(end: date, page: int, zone: str) -> list[dict[str, str]]:
    with (REPO / "docs/evidence/labeled/rtt.tsv").open(encoding="utf-8", newline="") as file:
        return [
            line
            for line in DictReader(file, delimiter="\t")
            if (line["edition"], line["page"], line["zone"]) == (f"rtt:{end}:none", str(page), zone)
        ]


def released(end: date) -> dict[tuple[str, str, str, str], ReleaseRow]:
    rows = edition_rows(checked(end), repo().catalog.dataset("rtt"), ())
    return {(row.table, row.table_instance, row.row_key, row.column): row for row in rows}


def shown(cell: object) -> str:
    return getattr(cell, "text", "").removeprefix("$").strip()


@pytest.mark.parametrize("zone", ZONES)
@pytest.mark.parametrize(("end", "page"), FORMS)
def test_each_fixture_page_cuts_the_cells_of_its_labeled_file(
    end: date, page: int, zone: str
) -> None:
    built = table(end, FORMS[end, page], zone)
    captions, periods, *lines = labeled(end, page, zone)
    places = [str(place) for place in range(1, len(built.columns) + 1)]
    assert [captions[place] for place in places] == [column.caption for column in built.columns]
    assert [line["row_label"] for line in lines] == [row.label.printed for row in built.rows]
    for line, row in zip(lines, built.rows, strict=True):
        assert row.page == page
        assert [line[place] for place in places] == [shown(cell) for cell in row.cells], row.key
    rows = released(end)
    for place, column in zip(places, built.columns, strict=True):
        row = rows.get((built.id.name, f"zone={zone}", "line=total", column.name))
        period = "not published" if row is None else f"{row.period_start} to {row.period_end}"
        assert periods[place] == period, column.name


@pytest.mark.parametrize("end", ENDS)
def test_each_fixture_report_passes_its_sums_with_no_finding(end: date) -> None:
    edition = checked(end)
    assert findings(edition) == []
    assert edition.gate.passed, edition.gate
    assert edition.gate.covered == ()


def test_the_two_pages_of_march_2013_pass_with_the_cross_checks() -> None:
    edition = checked(MARCH_2013)
    assert edition.gate.passed
    assert outcomes(edition, "zone_totals_agree") == {Outcome.PASS: 16}
    assert outcomes(edition, "grid_quarter_is_the_quarter") == {Outcome.PASS: 38}


def test_the_zip_heading_of_march_2013_is_a_heading() -> None:
    (parsed,) = [
        document.result
        for document in checked(MARCH_2013).parsed
        if document.table == "rtt_monthly_grid"
    ]
    assert isinstance(parsed, Parsed)
    for cut in parsed.cuts:
        lanes = [lane for _, lane in cut.pages[0].binding.columns]
        assert None not in lanes
        assert len(lanes) == 8
    heading = table(MARCH_2013, "monthly_grid", "location").rows[0]
    assert (
        heading.label.printed == "Center City (19102, 03, 06, 07, 08, 09, 10, 23, 30, 46, 47, 92)"
    )
    assert heading.kind is RowKind.HEADING


def test_the_unclassified_row_of_august_2020_keeps_its_cells() -> None:
    for zone in ZONES:
        row = cells(table(AUGUST_2020, "monthly_comparison", zone), UNCLASSIFIED)
        assert (shown(row["records_pct1"]), shown(row["records_pct2"])) == ("12.0%", "-8.2%")
        for column in ("tax_pct1", "tax_pct2"):
            assert isinstance(row[column], NotApplicable), column


def test_the_two_percents_of_august_2020_bind_two_columns() -> None:
    of = table(AUGUST_2020, "fytd", "property")
    row = cells(of, RowKey.of(**{"section": "non_residential", "class": "general_commercial"}))
    assert (shown(row["records_pct1"]), shown(row["tax_pct1"])) == ("-27.8%", "-14.4%")


def test_the_voided_line_of_august_2020_keeps_no_value() -> None:
    for zone in ZONES:
        dashes = [
            cell
            for cell in cells(table(AUGUST_2020, "monthly_comparison", zone), VOIDED).values()
            if isinstance(cell, Dash)
        ]
        assert {cell.meaning for cell in dashes} == {DashMeaning.NO_VALUE}
        assert len(dashes) == 10
    rows = [row for key, row in released(AUGUST_2020).items() if key[2] == str(VOIDED)]
    assert {row.value for row in rows} == {None}


def test_the_dash_in_the_totals_of_october_2020_is_zero() -> None:
    for zone in ZONES:
        dash = cells(table(OCTOBER_2020, "monthly_comparison", zone), TOTAL)["records_change1"]
        assert isinstance(dash, Dash)
        assert dash.meaning is DashMeaning.ZERO
    ties = results(checked(OCTOBER_2020), "zone_totals_agree")
    (tie,) = [each for each in ties if each.total.column == "records_change1"]
    assert (tie.outcome, tie.total.value) == (Outcome.PASS, 0)


@pytest.mark.parametrize(
    ("printed", "column"), [("2,904", "records"), ("24,349,366", "tax"), ("-24.3%", "records_pct1")]
)
def test_a_changed_location_total_fails_the_tie_of_the_two_zones(printed: str, column: str) -> None:
    doc = document(AUGUST_2020)
    at = printed_at(doc, 1, printed)[-1]
    wrong = printed[:-2] + {"0": "1", "6": "7", "3": "4"}[printed[-2]] + printed[-1]
    edition = checked_as(AUGUST_2020, with_words(doc, 1, {at: wrong}))
    failed = [
        each.total.column
        for each in results(edition, "zone_totals_agree")
        if each.outcome is Outcome.FAIL
    ]
    assert failed == [column]
    assert not edition.gate.passed


def test_a_page_with_one_zone_stops_the_gate() -> None:
    doc = document(AUGUST_2020)
    (start,) = printed_at(doc, 1, "Realty", "Transfer", "Tax", "by", "Location")
    top = doc.pages[0].words[start].box.top
    below = {at: "" for at, word in enumerate(doc.pages[0].words) if word.box.top >= top}
    edition = checked_as(AUGUST_2020, with_words(doc, 1, below))
    assert "check_not_evaluated" in blocks(edition)
    assert not edition.gate.passed


def test_a_zone_with_no_total_row_stops_the_gate() -> None:
    doc = document(AUGUST_2020)
    line = doc.pages[0].words[printed_at(doc, 1, "Total", "RTT", "records")[1]].box
    gone = {
        at: ""
        for at, word in enumerate(doc.pages[0].words)
        if line.top <= (word.box.top + word.box.bottom) / 2 <= line.bottom
    }
    edition = checked_as(AUGUST_2020, with_words(doc, 1, gone))
    assert "check_not_evaluated" in blocks(edition)
    assert not edition.gate.passed


@pytest.mark.parametrize(
    ("printed", "failed"),
    [("24,106,595", set()), ("24,106,596", {"tax_add_to_totals", "tax_change1"})],
)
def test_three_amounts_may_miss_their_total_by_1_dollar_and_not_by_2(
    printed: str, failed: set[str]
) -> None:
    doc = document(JUNE_2014)
    (at,) = printed_at(doc, 1, "24,106,594")
    assert failing(checked_as(JUNE_2014, with_words(doc, 1, {at: printed}))) == failed


def test_a_changed_quarter_total_fails_the_repeat() -> None:
    doc = document(MARCH_2013)
    at = printed_at(doc, 1, "3,035,468")[0]
    edition = checked_as(MARCH_2013, with_words(doc, 1, {at: "3,035,469"}))
    assert failing(edition) == {"grid_quarter_is_the_quarter"}
    assert not edition.gate.passed


def test_a_grid_with_no_quarterly_page_stops_the_gate() -> None:
    doc = document(MARCH_2013)
    edition = checked_as(MARCH_2013, replace(doc, pages=doc.pages[:1]))
    assert "check_not_evaluated" in blocks(edition)
    assert not edition.gate.passed


def test_a_page_whose_form_has_no_name_stops_the_gate() -> None:
    doc = document(MARCH_2013)
    at = printed_at(doc, 2, "Quarterly", "Comparison")[0]
    edition = checked_as(MARCH_2013, with_words(doc, 2, {at: "Weekly"}))
    assert "unnamed_form" in blocks(edition)


def headings(edition: CheckedEdition) -> list[tuple[int | None, str]]:
    return [
        (finding.page, finding.subject.split(":")[1])
        for finding in findings(edition)
        if finding.code == "heading_mismatch"
    ]


def test_a_caption_of_another_period_stops_the_gate() -> None:
    doc = document(MARCH_2013)
    at = printed_at(doc, 2, "Mar", "2013")[0]
    edition = checked_as(MARCH_2013, with_words(doc, 2, {at: "Apr"}))
    assert headings(edition) == [(2, "records"), (2, "tax")]
    assert not edition.gate.passed


def test_the_wrong_years_over_the_year_to_date_of_august_2020_need_their_notes() -> None:
    assert headings(checked(AUGUST_2020)) == []
    unnoted = replace(repo(), records=replace(repo().records, files=()))
    without = checked_as(AUGUST_2020, document(AUGUST_2020), unnoted)
    assert set(headings(without)) == {
        (2, column) for column in ("records", "tax", "records_prior1", "tax_prior1")
    }
