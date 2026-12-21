import shutil
import tomllib
from collections.abc import Sequence
from datetime import UTC, date, datetime
from importlib import import_module
from pathlib import Path

from packages.datadesk.tests.core.fixtures.qcmr_feed import FEED
from packages.datadesk.tests.fixtures.p1 import RUNS
from packages.datadesk.tests.shell.fakes import DictCache, DictStore, FixtureReader
from packages.datadesk.tests.shell.test_fetch_command import (
    CATALOG_FILE,
    INDEX_FILE,
    Report,
    fake_http,
    only,
    reports,
    with_fy2026_q4,
)
from pytest import MonkeyPatch

from checkedtables.words import Page
from datadesk.core import parse_plan
from datadesk.core.tables.catalog import TABLES
from datadesk.shell.cli import fetch_command
from datadesk.shell.gather import ACKS_PATH, RECORDS_PATH, REGISTRY_PATH, ROWS_PATH
from datadesk.shell.ports import Deps, PdfReader
from phillyledger.manifest import ReleaseId

REPO = Path(__file__).parents[4]
EDITIONS = ("qcmr:2026-03-31:none", "qcmr:2026-06-30:none")
RELEASE_ID = ReleaseId("2026.12.01")
CREATED = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
TODAY = date(2026, 11, 24)
WORDS = "packages.datadesk.tests.fixtures.words"
TABLE_HEADER = "\n[["
DATASET = "dataset]]\n"
WITHHELD = "dataset.withheld]]\n"
UNSERVED_TABLES = frozenset(
    {
        "qcmr_obligations",
        "qcmr_personal_services",
        "qcmr_cash_revenue",
        "qcmr_cash_expense",
        "qcmr_cash_lifecycle",
        "qcmr_cash_balances",
    }
)


def listed() -> list[Report]:
    return [report for report in reports(with_fy2026_q4(FEED)) if report.edition.id() in EDITIONS]


def fixture_pages(edition: str) -> tuple[Page, ...]:
    (run,) = (run for run in RUNS if run.edition == edition)
    numbers = (*(() if run.commentary is None else (run.commentary,)), *run.grid)
    stem = f"qcmr_{edition.split(':')[1].replace('-', '_')}"
    return tuple(import_module(f"{WORDS}.{stem}_p{number}").PAGE for number in numbers)


def fixture_reader(served: Sequence[Report]) -> FixtureReader:
    covers = {report.body: report.cover for report in served}
    pages = {report.body: fixture_pages(report.edition.id()) for report in served}
    return FixtureReader(covers, pages)


def of_a_served_table(block: str) -> bool:
    if not block.startswith(DATASET):
        return True
    return not set(tomllib.loads(block.removeprefix(DATASET))["tables"]) & UNSERVED_TABLES


def full_catalog() -> str:
    kept: list[str] = []
    serving = True
    for block in (REPO / CATALOG_FILE).read_text(encoding="utf-8").split(TABLE_HEADER):
        if block.startswith(DATASET):
            serving = of_a_served_table(block)
        if serving or not block.startswith((DATASET, WITHHELD)):
            kept.append(block)
    return TABLE_HEADER.join(kept)


def parse_the_served_tables_alone(monkeypatch: MonkeyPatch) -> None:
    served = tuple(table for table in TABLES if table.name not in UNSERVED_TABLES)
    monkeypatch.setattr(parse_plan, "TABLES", served)


def kept_in_canary(block: str) -> bool:
    if not block.startswith(WITHHELD):
        return True
    return bool(set(tomllib.loads(block.removeprefix(WITHHELD))["editions"]) & {*EDITIONS})


def canary_catalog() -> str:
    blocks = full_catalog().split(TABLE_HEADER)
    return TABLE_HEADER.join(block for block in blocks if kept_in_canary(block))


def fetched(root: Path, served: Sequence[Report], reader: PdfReader, catalog: str) -> Deps:
    (root / INDEX_FILE).parent.mkdir(parents=True)
    (root / CATALOG_FILE).write_text(catalog, encoding="utf-8")
    (root / INDEX_FILE).write_text("", encoding="utf-8")
    for folder in (REGISTRY_PATH, ROWS_PATH, RECORDS_PATH, ACKS_PATH):
        shutil.copytree(REPO / folder, root / folder)
    feed = only(with_fy2026_q4(FEED), *(report.title for report in served))
    deps = Deps(fake_http(feed, list(served)), DictStore(), reader, DictCache(), DictStore(), None)
    fetch_command(deps, root, "qcmr", TODAY)
    return deps
