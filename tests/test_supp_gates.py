from collections import defaultdict
from dataclasses import replace

import pytest
from packages.datadesk.tests.core.editions import repo
from tests.bib_statements import evidence
from tests.supp_tables import FY2010, REVENUES, fy2010, page, parsed, report, snapshot, statements
from tests.test_bib_fund_summary import text, word_changed

from checkedtables.cells import Dash
from checkedtables.table import Severity
from checkedtables.words import Page
from datadesk.core.checks import run
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import Parsed
from datadesk.core.records import ExpectedTables, RecordsFile, RepoRecords
from datadesk.core.tables.catalog import TABLES, TableEntry, entry
from datadesk.core.tables.supp_common import listed_as

WATER, RESIDUAL = "I-O-1 phl_fund_water", "I-P-1 phl_fund_residual"
ID = "statements"


@pytest.mark.enable_socket
def test_fy2010_revenues_pass_their_gate() -> None:
    edition = report()
    assert edition.gate.passed
    assert len(statements(edition)) == 14


@pytest.mark.enable_socket
def test_each_table_passes_alone_in_every_report() -> None:
    edition = report()
    assert [document.table for document in edition.parsed] == [REVENUES]
    assert edition.gate.passed


def undivided(edition: CheckedEdition) -> list[tuple[str, str, tuple[int, ...], dict[str, str]]]:
    """Return each table whose percents have no budget to divide by, and its original budgets.

    The gate sees the final budget alone, and decision 73 speaks of every budget.
    """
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
        original = [column.name for column in of.columns].index("original")
        keys = [
            result.key.row
            for result in edition.report.results
            if (result.key.table, result.key.check_id) == (of.id, percent)
        ]
        cells = {str(row.key): row.cells[original] for row in of.rows if row.key in keys}
        budgets = {
            key: str(cell.meaning) if isinstance(cell, Dash) else text(cell)
            for key, cell in cells.items()
        }
        found.append((edition.version.edition.id(), str(of.id), of.pages, budgets))
    return found


@pytest.mark.enable_socket
def test_the_percents_with_no_budget_to_divide_by_are_the_ones_listed() -> None:
    recorded = {each.doc_sha256 for file in repo().records.files for each in file.expected_tables}
    reports = [each.edition for each in repo().index.versions if each.sha256 in recorded]
    state = "category=revenue_from_other_governments|department=phl_dept_finance|label=state"
    assert [each for of in reports for each in undivided(report(of))] == [
        (
            FY2010.id(),
            f"{REVENUES}|fund=phl_fund_wage_tax_reduction",
            (73,),
            {state: "zero", "line=total_net_revenue": "zero"},
        )
    ]


def listing(*instances: str, absent: str | None = None) -> ExpectedTables:
    sha = page(77).doc_sha256
    reasons = () if absent is None else ((absent, "No page prints it."),)
    return ExpectedTables(ID, sha, REVENUES, instances, reasons)


def held_to(record: ExpectedTables | None, *pages: Page) -> list[tuple[str, str, int | None]]:
    """Return the findings of a gate whose file has one record of its statements, or none."""
    records = () if record is None else (record,)
    file = RecordsFile(FY2010.stem(), (), expected_tables=records)
    edition = fy2010([parsed(*pages)], replace(snapshot(), records=RepoRecords((file,))))
    return [(each.code, each.subject, each.page) for each in edition.gate.findings]


def unlisted(statement: str, number: int) -> tuple[str, str, int]:
    return "statement_unlisted", f"b1fa884e:{REVENUES}:{statement}", number


def missing(statement: str) -> tuple[str, str, None]:
    return "statement_missing", f"b1fa884e:{REVENUES}:{statement}", None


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
    assert held_to(listing(general), page(16), page(22)) == [unlisted(general, 22)]


@pytest.mark.enable_socket
def test_every_statement_is_on_its_pages() -> None:
    (document,) = report().parsed
    assert isinstance(document.result, Parsed)
    listed: dict[str, tuple[int, ...]] = defaultdict(tuple)
    for line in evidence("step-12/pages.tsv"):
        if (line["edition"], line["table"]) == (FY2010.id(), REVENUES):
            listed[f"{line['schedule']} {line['fund']}"] += (int(line["page"]),)
    read = zip(document.result.tables, document.result.cuts, strict=True)
    assert {listed_as(table, cut): table.pages for table, cut in read} == listed
    records = [each for file in repo().records.files for each in file.expected_tables]
    assert [(each.doc_sha256, set(each.instances)) for each in records] == [
        (document.version.sha256, set(listed))
    ]


def test_no_released_table_is_listed(monkeypatch: pytest.MonkeyPatch) -> None:
    assert {each.name for each in TABLES if each.listed_as is not None} == {REVENUES}
    assert {each.dataset for each in TABLES if each.listed_as is not None} == {
        "supplemental_operating"
    }
    recorded = {each.table for file in repo().records.files for each in file.expected_tables}
    assert recorded == {REVENUES}

    def unlisted_entry(name: str) -> TableEntry:
        return replace(entry(name), listed_as=None)

    monkeypatch.setattr(run, "entry", unlisted_entry)
    assert held_to(None, page(77)) == []
    assert held_to(listing(WATER), page(77)) == [("unused_record", f"b1fa884e:{ID}", None)]
