from collections import Counter
from functools import cache

from packages.datadesk.tests.core.editions import parsed_document
from tests.test_fy2007_pages import O2, O3, P1, TABLES
from tests.test_qcmr_names import CASH, document_of, repo
from tests.test_registry_data import versions

from checkedtables.cells import Amount, Reading
from checkedtables.checks.engine import Outcome
from checkedtables.table import Severity
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import Parsed, ParsedDocument
from datadesk.core.records import records_for

EDITION = "qcmr:2026-09-30:none"
REVENUE, EXPENSE, LIFECYCLE, BALANCES = CASH
# Of the 180 results of cash, 12 hold page 1's closing balance to the General line of page 2.
RESULTS = {
    "qcmr_cash": {(Severity.BLOCK, Outcome.PASS): 168, (Severity.WARN, Outcome.PASS): 12},
    O2: {(Severity.BLOCK, Outcome.PASS): 282},
    O3: {(Severity.BLOCK, Outcome.PASS): 582, (Severity.WARN, Outcome.PASS): 99},
    P1: {(Severity.BLOCK, Outcome.PASS): 291},
}
ROWS = {O2: 88, O3: 244, P1: 63, REVENUE: 14, EXPENSE: 14, LIFECYCLE: 4, BALANCES: 14}


@cache
def documents() -> dict[str, ParsedDocument]:
    return {
        table: parsed_document(EDITION) if table == P1 else document_of(table, EDITION)
        for table in TABLES
    }


@cache
def checked() -> dict[str, CheckedEdition]:
    every = check_all(list(documents().values()), repo())
    return {each.dataset: each for each in every if each.version.edition.id() == EDITION}


def test_the_four_gates_of_september_2026_pass() -> None:
    assert checked().keys() == RESULTS.keys()
    for dataset, edition in checked().items():
        gate = edition.gate
        assert gate.passed, dataset
        assert (gate.findings, gate.blocking, gate.covered) == ((), (), ()), dataset
        results = Counter((each.severity, each.outcome) for each in edition.report.results)
        assert results == RESULTS[dataset], dataset
    assert {name: sum(results.values()) for name, results in RESULTS.items()} == {
        "qcmr_cash": 180,
        O2: 282,
        O3: 681,
        P1: 291,
    }


def test_the_tables_of_september_2026_have_their_rows_and_one_warning() -> None:
    findings, tables = [], {}
    for name, document in documents().items():
        assert isinstance(document.result, Parsed), name
        findings += [(name, f.severity, f.code, f.page) for f in document.result.findings]
        (tables[name],) = document.result.tables
    assert findings == [(P1, Severity.WARN, "commentary_page", 34)]
    assert {name: len(table.rows) for name, table in tables.items()} == ROWS
    version = versions()[EDITION]
    records = records_for(repo().records, version.sha256, version.edition.period)
    assert (records.readings, records.notes, records.word_sources) == ((), (), ())
    readings = {
        cell.reading
        for table in tables.values()
        for row in table.rows
        for cell in row.cells
        if isinstance(cell, Amount)
    }
    assert readings == {Reading.DIRECT}
