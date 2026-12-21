from collections.abc import Iterable, Sequence
from functools import cache
from importlib import import_module
from pathlib import Path

from packages.datadesk.tests.fixtures.p1 import ALL_RUNS

from checkedtables.words import Document
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.tables.catalog import entry
from datadesk.core.tables.qcmr_positions import TABLE
from datadesk.shell.gather import gather_repo

ROOT = Path(__file__).parents[4]
WORDS = "packages.datadesk.tests.fixtures.words"
BY_EDITION = {run.edition: run for run in ALL_RUNS}


@cache
def repo() -> RepoSnapshot:
    snapshot = gather_repo(ROOT)
    assert isinstance(snapshot, RepoSnapshot), snapshot
    return snapshot


@cache
def parsed_document(edition: str) -> ParsedDocument:
    run = BY_EDITION[edition]
    (version,) = [each for each in repo().index.versions if each.edition.id() == edition]
    numbers = (*(() if run.commentary is None else (run.commentary,)), *run.grid)
    stems = (f"qcmr_{edition.split(':')[1].replace('-', '_')}_p{n}" for n in numbers)
    pages = tuple(import_module(f"{WORDS}.{stem}").PAGE for stem in stems)
    job = ParseJob(version.sha256, TABLE, ())
    return run_parse_job(job, Document(version.sha256, pages), parse_context(job, repo()))


def checked_of(
    parsed: Sequence[ParsedDocument], snapshot: RepoSnapshot
) -> tuple[CheckedEdition, ...]:
    checked = check_all(parsed, snapshot)
    given = {(entry(document.table).dataset, document.version.edition) for document in parsed}
    for each in checked:
        if (each.dataset, each.version.edition) not in given:
            assert each.parsed == (), each.version.edition
            assert "not_parsed" in {f.code for f in each.gate.findings}, each.version.edition
    return tuple(each for each in checked if (each.dataset, each.version.edition) in given)


def checked_editions(editions: Iterable[str]) -> tuple[CheckedEdition, ...]:
    return checked_of([parsed_document(edition) for edition in editions], repo())
