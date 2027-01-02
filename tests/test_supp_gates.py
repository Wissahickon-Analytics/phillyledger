from collections import defaultdict
from dataclasses import replace

import pytest
from packages.datadesk.tests.core.editions import repo
from tests.bib_statements import evidence, lines_of
from tests.supp_tables import (
    ACTIVITY_SUMMARY,
    AGENCY_CLASSES,
    FUND_CLASSES,
    FY2010,
    REPORTS,
    REVENUE_SUMMARY,
    REVENUES,
    SOURCES,
    fiscal,
    fy2010,
    page,
    parsed,
    report,
    snapshot,
    snapshot_of,
    statements,
)
from tests.supp_tables import TABLES as OPERATING
from tests.test_bib_fund_summary import text, word_changed

from checkedtables.cells import Dash
from checkedtables.checks.acks import Gate
from checkedtables.checks.report import render_text
from checkedtables.lines import page_lines
from checkedtables.table import Severity
from checkedtables.words import Page
from datadesk.core.checks import run
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import Parsed
from datadesk.core.domain import EditionKey
from datadesk.core.records import ExpectedTables, RecordsFile, RepoRecords
from datadesk.core.tables.catalog import TABLES, TableEntry, entry
from datadesk.core.tables.supp_common import listed_as

WATER, RESIDUAL = "I-O-1 phl_fund_water", "I-P-1 phl_fund_residual"
GRANTS = "I-I-1 phl_fund_grants_revenue"
WAGE_TAX_REDUCTION = "I-M-1 phl_fund_wage_tax_reduction"
PARKS_PROGRAMS = "I-N-1 phl_fund_parks_recreation_programs"
ID = "statements"


@pytest.mark.enable_socket
def test_fy2010_revenues_pass_their_gate() -> None:
    edition = report()
    assert edition.gate.passed
    assert len(statements(edition)) == 14


@pytest.mark.enable_socket
@pytest.mark.parametrize("of", REPORTS, ids=EditionKey.id)
def test_each_table_passes_alone_in_every_report(of: EditionKey) -> None:
    edition = report(of)
    assert [document.table for document in edition.parsed] == sorted(OPERATING)
    assert edition.gate.passed, render_text(edition.report, edition.gate)


def test_a_report_with_no_parse_of_a_table_blocks() -> None:
    (edition,) = run.check_all([parsed(page(77))], snapshot())
    lacked = {each.subject for each in edition.gate.findings if each.code == "not_parsed"}
    assert lacked == {f"b1fa884e:{name}" for name in OPERATING if name != REVENUES}


def undivided(
    edition: CheckedEdition,
) -> list[tuple[str, str, tuple[int, ...], dict[str, tuple[str, ...]]]]:
    """Return each table that warns for its percents, and its two budgets and actual by row."""
    percent = "percent_collected"
    tables = {
        f"{table.doc_sha256[:8]}:{table.id}:{percent}": table
        for document in edition.parsed
        for table in document.tables
    }
    found = []
    for finding in edition.report.findings:
        if (finding.severity, finding.code) != (Severity.WARN, "check_all_missing"):
            continue
        of = tables[finding.subject]
        assert [column.name for column in of.columns][:3] == ["original", "final", "actual"]
        keys = [
            result.key.row
            for result in edition.report.results
            if (result.key.table, result.key.check_id) == (of.id, percent)
        ]
        cells = {
            str(row.key): tuple(
                str(cell.meaning) if isinstance(cell, Dash) else text(cell)
                for cell in row.cells[:3]
            )
            for row in of.rows
            if row.key in keys
        }
        found.append((edition.version.edition.id(), str(of.id), of.pages, cells))
    return found


@pytest.mark.enable_socket
def test_the_statements_whose_dashes_for_percents_warn_are_the_ones_listed() -> None:
    recorded = {each.doc_sha256 for file in repo().records.files for each in file.expected_tables}
    reports = [each.edition for each in repo().index.versions if each.sha256 in recorded]
    state = "category=revenue_from_other_governments|department=phl_dept_finance|label=state"
    current = "category=taxes|label=current|tax_group=acute care hospital assessment"
    no_budget, none_collected = ("zero",) * 3, ("136,000.00", "136,000.00", "zero")
    assert [each for of in reports for each in undivided(report(of))] == [
        (
            FY2010.id(),
            f"{REVENUES}|fund=phl_fund_wage_tax_reduction",
            (73,),
            {state: no_budget, "line=total_net_revenue": no_budget},
        ),
        (
            fiscal(2012).id(),
            f"{REVENUES}|fund=phl_fund_parks_recreation_programs",
            (76,),
            {current: none_collected, "line=total_net_revenue": none_collected},
        ),
    ]


def listing(
    *instances: str, absent: str | None = None, no_total: str | None = None
) -> ExpectedTables:
    sha = page(77).doc_sha256
    reasons = () if absent is None else ((absent, "No page prints it."),)
    untotaled = () if no_total is None else ((no_total, "Its page stops first."),)
    return ExpectedTables(ID, sha, REVENUES, instances, reasons, untotaled)


def edition_of(record: ExpectedTables | None, *pages: Page) -> CheckedEdition:
    """Return the edition of pages whose file has one record of its statements, or none.

    Of the acknowledgments it keeps those whose failures are all on the pages.
    """
    records = () if record is None else (record,)
    numbers = {each.number for each in pages}
    of = snapshot_of(pages)
    (version,) = of.index.versions
    file = RecordsFile(version.edition.stem(), (), expected_tables=records)
    acks = tuple(
        replace(each, acknowledgments=own)
        for each in of.acks
        if (own := tuple(a for a in each.acknowledgments if {e.page for e in a.expects} <= numbers))
    )
    held = replace(of, records=RepoRecords((file,)), acks=acks)
    return fy2010([parsed(*pages)], held)


def gate_of(record: ExpectedTables | None, *pages: Page) -> Gate:
    return edition_of(record, *pages).gate


def held_to(record: ExpectedTables | None, *pages: Page) -> list[tuple[str, str, int | None]]:
    findings = gate_of(record, *pages).findings
    return [(each.code, each.subject, each.page) for each in findings]


def test_an_original_budget_on_page_73_blocks_though_every_sum_holds() -> None:
    of, listed = page(73), listing(WAGE_TAX_REDUCTION)
    assert gate_of(listed, of).passed
    collected = of
    for _ in range(2):
        collected = word_changed(collected, "(86,544,851.15)", "(86,544,850.15)")
    collected = word_changed(word_changed(collected, "-", "1.00", 2), "-", "1.00", 5)
    assert gate_of(listed, collected).passed
    budgeted = word_changed(word_changed(collected, "-", "1.00"), "-", "1.00", 2)
    (table,) = parsed(budgeted).tables
    assert [tuple(map(text, row.cells[:4])) for row in lines_of(table)] == [
        ("1.00", "-", "1.00", "-"),
        ("1.00", "-", "1.00", "-"),
    ]
    gate = gate_of(listed, budgeted)
    assert (gate.passed, gate.blocking, gate.unused) == (False, (), ())
    assert [(each.code, each.subject) for each in gate.findings] == [
        ("check_all_missing", f"b1fa884e:{table.id}:percent_collected")
    ]


def test_page_76_of_fy2012_warns_while_nothing_is_collected() -> None:  # SUPOP-Q94
    of = page(76, 2012)
    listed = replace(listing(PARKS_PROGRAMS), doc_sha256=of.doc_sha256)
    edition = edition_of(listed, of)
    (document,) = edition.parsed
    (table,) = document.tables
    budget = "136,000.00"
    assert [(row.label.printed, *map(text, row.cells)) for row in lines_of(table)] == [
        ("Current", budget, budget, "-", "-", "-", "-"),
        ("Total Net Revenue", budget, budget, "-", "-", "-", "-"),
    ]
    subject = f"70b06258:{table.id}:percent_collected"
    assert [(each.severity, each.code, each.subject) for each in edition.report.findings] == [
        (Severity.WARN, "check_all_missing", subject)
    ]
    assert edition.gate.passed

    collected = of
    for nth in (0, 2, 2, 4):
        collected = word_changed(collected, "-", "1.00", nth)
    (table,) = parsed(collected).tables
    assert [tuple(map(text, row.cells[2:])) for row in lines_of(table)] == [
        ("1.00", "-", "-", "1.00"),
        ("1.00", "-", "-", "1.00"),
    ]
    gate = gate_of(listed, collected)
    assert (gate.passed, gate.blocking, gate.unused) == (False, (), ())
    assert [(each.code, each.subject) for each in gate.findings] == [("check_all_missing", subject)]


def unlisted(statement: str, number: int) -> tuple[str, str, int]:
    return "statement_unlisted", f"b1fa884e:{REVENUES}:{statement}", number


def missing(statement: str) -> tuple[str, str, None]:
    return "statement_missing", f"b1fa884e:{REVENUES}:{statement}", None


def no_total(statement: str, number: int) -> tuple[str, str, int]:
    return "no_grand_total", f"b1fa884e:{REVENUES}:{statement}", number


def total_printed(statement: str, number: int) -> tuple[str, str, int]:
    return "grand_total_printed", f"b1fa884e:{REVENUES}:{statement}", number


@pytest.mark.parametrize(
    ("record", "schedule", "expected"),
    [
        pytest.param(listing(WATER, RESIDUAL), "I-O-1", [], id="each_is_listed"),
        pytest.param(None, "I-O-1", [unlisted(WATER, 77), unlisted(RESIDUAL, 82)], id="none"),
        pytest.param(listing(WATER), "I-O-1", [unlisted(RESIDUAL, 82)], id="one_more_is_read"),
        pytest.param(
            listing(WATER, RESIDUAL, "I-Q-1 phl_fund_aviation"),
            "I-O-1",
            [missing("I-Q-1 phl_fund_aviation")],
            id="one_is_not_read",
        ),
        pytest.param(
            listing(WATER, RESIDUAL),
            "I-E-1",
            [missing(WATER), unlisted("I-E-1 phl_fund_water", 77)],
            id="under_another_schedule",
        ),
        pytest.param(
            listing("I-O-1 phl_fund_aviation", RESIDUAL),
            "I-O-1",
            [missing("I-O-1 phl_fund_aviation"), unlisted(WATER, 77)],
            id="of_another_fund",
        ),
        pytest.param(
            listing(WATER, RESIDUAL, "I-Q-1 phl_fund_aviation", absent="I-Q-1 phl_fund_aviation"),
            "I-O-1",
            [],
            id="one_is_absent_for_a_reason",
        ),
        pytest.param(
            listing(WATER, RESIDUAL, absent=RESIDUAL),
            "I-O-1",
            [unlisted(RESIDUAL, 82)],
            id="one_said_to_be_absent_is_read",
        ),
    ],
)
def test_a_missing_statement_and_an_unlisted_one_block(
    record: ExpectedTables | None,
    schedule: str,
    expected: list[tuple[str, str, int | None]],
) -> None:
    assert held_to(record, word_changed(page(77), "I-O-1", schedule), page(82)) == expected


def test_a_statement_read_twice_is_listed_once() -> None:
    general = "I-D-2 phl_fund_general"
    assert held_to(listing(general), page(16), page(22)) == [
        no_total(general, 16),
        no_total(general, 22),
        unlisted(general, 22),
    ]


def without_line(of: Page, start: str) -> Page:
    (line,) = (line for line in page_lines(of).lines if line.text.startswith(start))
    return replace(of, words=tuple(word for word in of.words if word not in line.words))


def test_a_statement_that_prints_no_grand_total_blocks() -> None:
    assert held_to(listing(WATER), page(77)) == []
    unended = without_line(page(77), "Total Net Revenues")
    assert held_to(listing(WATER), unended) == [no_total(WATER, 77)]


def test_a_statement_whose_record_says_it_prints_no_grand_total_passes() -> None:
    unended = without_line(page(77), "Total Net Revenues")
    assert held_to(listing(WATER, no_total=WATER), unended) == []
    both = listing(WATER, RESIDUAL, no_total=RESIDUAL)
    assert held_to(both, unended, page(82)) == [
        total_printed(RESIDUAL, 82),
        no_total(WATER, 77),
    ]


def test_a_record_of_no_grand_total_blocks_where_the_page_prints_one() -> None:
    assert held_to(listing(WATER, no_total=WATER), page(77)) == [total_printed(WATER, 77)]


def test_a_page_whose_schedule_is_not_read_splits_its_statement_and_blocks() -> None:
    pages = [page(51), word_changed(page(52), "Schedule", "Schedu1e"), page(53)]
    assert held_to(listing(GRANTS), *pages) == [
        no_total(GRANTS, 51),
        no_total(GRANTS, 53),
        unlisted(GRANTS, 53),
    ]


@pytest.mark.enable_socket
def test_every_statement_is_on_its_pages() -> None:
    listed: dict[tuple[str, str], dict[str, tuple[int, ...]]]
    listed = defaultdict(lambda: defaultdict(tuple))
    for line in evidence("step-12/pages.tsv"):
        if line["table"] in OPERATING:
            statement = f"{line['schedule']} {line['fund']}".rstrip()
            listed[line["edition"], line["table"]][statement] += (int(line["page"]),)
    # SUPOP-Q49: FY2015 page 82 prints page 81 again, and is read once.
    assert listed[fiscal(2015).id(), REVENUES]["I-O-1 phl_fund_aviation"] == (81, 82)
    listed[fiscal(2015).id(), REVENUES]["I-O-1 phl_fund_aviation"] = (81,)
    records = {
        (each.doc_sha256, each.table): each.instances
        for file in repo().records.files
        for each in file.expected_tables
    }
    for of in REPORTS:
        for document in report(of).parsed:
            assert isinstance(document.result, Parsed)
            at = of.id(), document.table
            read = zip(document.result.tables, document.result.cuts, strict=True)
            pages = {listed_as(table, cut): table.pages for table, cut in read}
            assert pages == listed[at], at
            assert len(pages) == len(document.result.tables)
            assert sorted(records.pop((document.version.sha256, document.table))) == sorted(pages)
    assert records == {}
    counts = {
        table: sum(len(own) for (_, of), own in listed.items() if of == table)
        for table in OPERATING
    }
    assert counts == {
        REVENUES: 298,
        SOURCES: 27,
        REVENUE_SUMMARY: 23,
        ACTIVITY_SUMMARY: 23,
        FUND_CLASSES: 297,
        AGENCY_CLASSES: 297,
    }


def test_no_released_table_is_listed(monkeypatch: pytest.MonkeyPatch) -> None:
    assert {each.name for each in TABLES if each.listed_as is not None} == {*OPERATING}
    assert {each.dataset for each in TABLES if each.listed_as is not None} == {
        "supplemental_operating"
    }
    recorded = {each.table for file in repo().records.files for each in file.expected_tables}
    assert recorded == {*OPERATING}

    def unlisted_entry(name: str) -> TableEntry:
        return replace(entry(name), listed_as=None)

    monkeypatch.setattr(run, "entry", unlisted_entry)
    assert held_to(None, page(77)) == []
    assert held_to(listing(WATER), page(77)) == [("unused_record", f"b1fa884e:{ID}", None)]
