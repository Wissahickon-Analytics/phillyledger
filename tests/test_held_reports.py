import os
from hashlib import sha256
from pathlib import Path

import pytest
from packages.datadesk.tests.fixtures.p1 import TEXT_RUNS
from tests.test_qcmr_positions import BY_EDITION, checked_table, context
from tests.test_registry_data import REPO, versions

from checkedtables.checks.report import render_text
from checkedtables.refs import Sha256
from datadesk.core.checks.run import check_all
from datadesk.core.context import RepoSnapshot
from datadesk.core.domain import DocumentVersion
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.tables.qcmr_positions import TABLE, parse
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.gather import gather_repo

HELD_PDFS = "DATADESK_HELD_PDFS"
PARSED = ("2014-03-31", "2026-06-30")


def held_reports() -> list[tuple[str, DocumentVersion, Path]]:
    folder = os.environ.get(HELD_PDFS)
    if not folder:
        pytest.skip(f"set {HELD_PDFS} to a folder that holds the archived QCMR reports")
    first, last = PARSED
    indexed = {
        name: version
        for name, version in versions().items()
        if version.edition.series == "qcmr"
        and first <= version.edition.period.end.isoformat() <= last
    }
    assert sorted(indexed) == sorted(run.edition for run in TEXT_RUNS)
    held = {
        Sha256(sha256(path.read_bytes()).hexdigest()): path for path in Path(folder).glob("*.pdf")
    }
    missing = sorted(name for name, version in indexed.items() if version.sha256 not in held)
    assert missing == [], f"{HELD_PDFS} holds no file of these editions: {missing}"
    return [(name, version, held[version.sha256]) for name, version in sorted(indexed.items())]


def test_each_held_report_parses_whole() -> None:
    reader = PdfPlumberReader()
    for name, version, path in held_reports():
        run = BY_EDITION[name]
        doc = reader.words(path.read_bytes(), version.sha256, ())
        result = parse(doc, context(name))
        checked_table(result, run)
        commentary = [
            finding.page for finding in result.findings if finding.code == "commentary_page"
        ]
        assert commentary == ([] if run.commentary is None else [run.commentary]), name


def test_each_held_report_passes_its_gate() -> None:
    reports = held_reports()
    repo = gather_repo(REPO)
    assert isinstance(repo, RepoSnapshot), repo
    reader = PdfPlumberReader()
    parsed = []
    for _, version, path in reports:
        job = ParseJob(version.sha256, TABLE, ())
        doc = reader.words(path.read_bytes(), version.sha256, ())
        parsed.append(run_parse_job(job, doc, parse_context(job, repo)))
    checked = check_all(parsed, repo)
    assert [each.version.edition.id() for each in checked] == [name for name, _, _ in reports]
    blocked = [render_text(each.report, each.gate) for each in checked if not each.gate.passed]
    assert blocked == []
