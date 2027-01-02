import shutil
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import pytest

from datadesk.core.context import Refused, RepoSnapshot
from datadesk.core.fetch import INDEX_PATH
from datadesk.core.index import parse_index
from datadesk.core.tables import rtt
from datadesk.shell.gather import (
    ACKS_PATH,
    CATALOG_PATH,
    RECORDS_PATH,
    REGISTRY_PATH,
    ROWS_PATH,
    gather_repo,
)
from datadesk.shell.loaders.acks import load_acks
from datadesk.shell.loaders.catalog import load_catalog
from datadesk.shell.loaders.records import load_records
from datadesk.shell.loaders.registry import load_registry
from datadesk.shell.loaders.rows import load_row_schema

REPO = Path(__file__).parents[4]
ROWS_FILE = f"{ROWS_PATH}/qcmr_positions.toml"
OBLIGATIONS_ROWS_FILE = f"{ROWS_PATH}/qcmr_obligations.toml"
PERSONAL_SERVICES_ROWS_FILE = f"{ROWS_PATH}/qcmr_personal_services.toml"
CASH_TABLES = ("balances", "expense", "lifecycle", "revenue")
REGISTRY_FILE = f"{REGISTRY_PATH}/departments.toml"
RECORDS_FILE = f"{RECORDS_PATH}/qcmr/qcmr_2007_12_31.toml"
ACKS_FILE = f"{ACKS_PATH}/qcmr_positions/qcmr_2010_12_31.toml"


def checkout(root: Path) -> Path:
    for path in (CATALOG_PATH, INDEX_PATH):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / path, root / path)
    for folder in (REGISTRY_PATH, ROWS_PATH, RECORDS_PATH, ACKS_PATH):
        shutil.copytree(REPO / folder, root / folder)
    return root


def text(path: str) -> str:
    return (REPO / path).read_text(encoding="utf-8")


def texts(folder: str) -> list[tuple[str, str]]:
    paths = sorted((REPO / folder).rglob("*.toml"))
    return [(str(path.relative_to(REPO)), path.read_text("utf-8")) for path in paths]


def test_gather_repo_loads_the_catalog_the_index_the_registry_the_rows_records_and_acks(
    tmp_path: Path,
) -> None:
    repo = gather_repo(checkout(tmp_path))
    assert isinstance(repo, RepoSnapshot), repo
    assert (REGISTRY_FILE, text(REGISTRY_FILE)) in texts(REGISTRY_PATH)
    assert (RECORDS_FILE, text(RECORDS_FILE)) in texts(RECORDS_PATH)
    assert repo.catalog == load_catalog(text(CATALOG_PATH))
    assert repo.index == parse_index(text(INDEX_PATH))
    assert repo.registry == load_registry(texts(REGISTRY_PATH))
    assert repo.rows == (
        load_row_schema("bib_fund_summary", text(f"{ROWS_PATH}/bib_fund_summary.toml")),
        load_row_schema("birt_sector", text(f"{ROWS_PATH}/birt_sector.toml")),
        load_row_schema("collections_city", text(f"{ROWS_PATH}/collections_city.toml")),
        load_row_schema("collections_school", text(f"{ROWS_PATH}/collections_school.toml")),
        *(
            load_row_schema(f"qcmr_cash_{grid}", text(f"{ROWS_PATH}/qcmr_cash_{grid}.toml"))
            for grid in CASH_TABLES
        ),
        load_row_schema("qcmr_obligations", text(OBLIGATIONS_ROWS_FILE)),
        load_row_schema("qcmr_personal_services", text(PERSONAL_SERVICES_ROWS_FILE)),
        load_row_schema("qcmr_positions", text(ROWS_FILE)),
        load_row_schema("rtt", text(f"{ROWS_PATH}/rtt.toml")),
        load_row_schema("sales_sector", text(f"{ROWS_PATH}/sales_sector.toml")),
        load_row_schema("wage_industry", text(f"{ROWS_PATH}/wage_industry.toml")),
        *(
            load_row_schema(
                f"wage_residency_{page}", text(f"{ROWS_PATH}/wage_residency_{page}.toml")
            )
            for page in ("detail", "summary")
        ),
    )
    tables = frozenset(
        {
            "qcmr_positions",
            "qcmr_obligations",
            "qcmr_personal_services",
            *(f"qcmr_cash_{grid}" for grid in CASH_TABLES),
            "bib_history",
            "bib_fund_summary",
            "bib_revenue_schedule",
            "collections_city",
            "collections_school",
            "birt_sector",
            "sales_sector",
            "wage_residency_summary",
            "wage_residency_detail",
            *(rtt.table_name(era.name) for era in rtt.ERAS),
            "wage_industry",
            "supplemental_revenues",
            "supplemental_revenues_by_source",
            "supplemental_summary_revenues",
            "supplemental_summary_activity",
            "supplemental_fund_by_class",
            "supplemental_agency_by_class",
        }
    )
    assert repo.records == load_records(texts(RECORDS_PATH), repo.index, tables)
    assert Counter(file.stem.split("_", 1)[0] for file in repo.records.files) == {
        "qcmr": 34,
        "bib": 10,
        "collections": 7,
        "wage": 6,
        "rtt": 42,
        "supplemental": 23,
    }
    assert (ACKS_FILE, text(ACKS_FILE)) in texts(ACKS_PATH)
    assert repo.acks == load_acks(texts(ACKS_PATH), repo.index)
    assert [(file.dataset, file.stem) for file in repo.acks] == [
        ("bib_fund_statements", "bib_2009_06_30_adopted"),
        ("bib_fund_statements", "bib_2012_06_30_adopted"),
        ("bib_fund_statements", "bib_2013_06_30_adopted"),
        ("bib_fund_statements", "bib_2014_06_30_adopted"),
        ("bib_fund_statements", "bib_2015_06_30_adopted"),
        ("bib_fund_statements", "bib_2018_06_30_adopted"),
        ("bib_fund_statements", "bib_2019_06_30_adopted"),
        ("bib_fund_statements", "bib_2022_06_30_adopted"),
        ("bib_fund_statements", "bib_2023_06_30_adopted"),
        ("bib_fund_statements", "bib_2025_06_30_adopted"),
        ("bib_fund_statements", "bib_2026_06_30_adopted"),
        ("bib_fund_statements", "bib_2027_06_30_adopted"),
        ("bib_obligation_history", "bib_2009_06_30_adopted"),
        ("bib_obligation_history", "bib_2010_06_30_adopted"),
        ("bib_obligation_history", "bib_2012_06_30_adopted"),
        ("birt_sector", "birt_sector_2017_12_31"),
        ("birt_sector", "birt_sector_2018_12_31"),
        ("birt_sector", "birt_sector_2019_12_31"),
        ("birt_sector", "birt_sector_2023_12_31"),
        ("collections_city", "collections_city_2016_02_29"),
        ("collections_city", "collections_city_2017_01_31"),
        ("collections_city", "collections_city_2017_02_28"),
        ("collections_city", "collections_city_2017_03_31"),
        ("collections_city", "collections_city_2017_04_30"),
        ("collections_city", "collections_city_2017_05_31"),
        ("collections_city", "collections_city_2017_07_31"),
        ("collections_city", "collections_city_2017_08_31"),
        ("collections_city", "collections_city_2017_09_30"),
        ("collections_city", "collections_city_2017_10_31"),
        ("collections_city", "collections_city_2017_11_30"),
        ("collections_city", "collections_city_2017_12_31"),
        ("collections_city", "collections_city_2018_03_31"),
        ("collections_city", "collections_city_2018_04_30"),
        ("collections_city", "collections_city_2018_05_31"),
        ("collections_city", "collections_city_2018_06_30"),
        ("collections_city", "collections_city_2018_07_31"),
        ("collections_city", "collections_city_2018_08_31"),
        ("collections_city", "collections_city_2018_09_30"),
        ("collections_city", "collections_city_2018_10_31"),
        ("collections_city", "collections_city_2018_11_30"),
        ("collections_city", "collections_city_2018_12_31"),
        ("collections_city", "collections_city_2019_01_31"),
        ("collections_city", "collections_city_2019_02_28"),
        ("collections_city", "collections_city_2019_08_31"),
        ("collections_city", "collections_city_2020_02_29"),
        ("collections_city", "collections_city_2020_03_31"),
        ("collections_city", "collections_city_2020_04_30"),
        ("collections_city", "collections_city_2020_05_31"),
        ("collections_city", "collections_city_2020_06_30"),
        ("collections_city", "collections_city_2020_07_31"),
        ("collections_city", "collections_city_2020_08_31"),
        ("collections_city", "collections_city_2020_09_30"),
        ("collections_city", "collections_city_2020_10_31"),
        ("collections_city", "collections_city_2020_11_30"),
        ("collections_city", "collections_city_2020_12_31"),
        ("collections_city", "collections_city_2021_01_31"),
        ("collections_city", "collections_city_2021_02_28"),
        ("collections_city", "collections_city_2021_03_31"),
        ("collections_city", "collections_city_2021_04_30"),
        ("collections_city", "collections_city_2021_05_31"),
        ("collections_city", "collections_city_2021_06_30"),
        ("collections_city", "collections_city_2021_07_31"),
        ("collections_city", "collections_city_2021_08_31"),
        ("collections_city", "collections_city_2021_09_30"),
        ("collections_city", "collections_city_2021_10_31"),
        ("collections_city", "collections_city_2021_11_30"),
        ("collections_city", "collections_city_2021_12_31"),
        ("collections_city", "collections_city_2022_01_31"),
        ("collections_city", "collections_city_2022_02_28"),
        ("collections_city", "collections_city_2022_03_31"),
        ("collections_city", "collections_city_2022_04_30"),
        ("collections_city", "collections_city_2022_05_31"),
        ("collections_city", "collections_city_2022_06_30"),
        ("collections_city", "collections_city_2023_06_30"),
        ("collections_city", "collections_city_2024_07_31"),
        ("collections_city", "collections_city_2025_03_31"),
        ("collections_city", "collections_city_2025_09_30"),
        ("collections_school", "collections_school_2018_05_31"),
        ("qcmr_cash", "qcmr_2007_12_31"),
        ("qcmr_cash", "qcmr_2008_03_31"),
        ("qcmr_cash", "qcmr_2008_12_31"),
        ("qcmr_cash", "qcmr_2009_09_30"),
        ("qcmr_cash", "qcmr_2009_12_31"),
        ("qcmr_cash", "qcmr_2010_03_31"),
        ("qcmr_cash", "qcmr_2010_06_30"),
        ("qcmr_cash", "qcmr_2011_06_30"),
        ("qcmr_cash", "qcmr_2012_06_30"),
        ("qcmr_cash", "qcmr_2013_03_31"),
        ("qcmr_cash", "qcmr_2014_09_30"),
        ("qcmr_cash", "qcmr_2014_12_31"),
        ("qcmr_cash", "qcmr_2015_03_31"),
        ("qcmr_cash", "qcmr_2015_06_30"),
        ("qcmr_cash", "qcmr_2015_12_31"),
        ("qcmr_cash", "qcmr_2016_03_31"),
        ("qcmr_cash", "qcmr_2016_06_30"),
        ("qcmr_cash", "qcmr_2017_12_31"),
        ("qcmr_cash", "qcmr_2018_03_31"),
        ("qcmr_cash", "qcmr_2024_12_31"),
        ("qcmr_obligations", "qcmr_2006_09_30"),
        ("qcmr_obligations", "qcmr_2007_03_31"),
        ("qcmr_obligations", "qcmr_2007_06_30"),
        ("qcmr_obligations", "qcmr_2007_09_30"),
        ("qcmr_obligations", "qcmr_2008_03_31"),
        ("qcmr_obligations", "qcmr_2008_09_30"),
        ("qcmr_obligations", "qcmr_2008_12_31"),
        ("qcmr_obligations", "qcmr_2009_03_31"),
        ("qcmr_obligations", "qcmr_2009_06_30"),
        ("qcmr_obligations", "qcmr_2009_12_31"),
        ("qcmr_obligations", "qcmr_2010_03_31"),
        ("qcmr_obligations", "qcmr_2010_09_30"),
        ("qcmr_obligations", "qcmr_2010_12_31"),
        ("qcmr_obligations", "qcmr_2011_03_31"),
        ("qcmr_obligations", "qcmr_2012_03_31"),
        ("qcmr_obligations", "qcmr_2012_06_30"),
        ("qcmr_obligations", "qcmr_2012_09_30"),
        ("qcmr_obligations", "qcmr_2012_12_31"),
        ("qcmr_obligations", "qcmr_2013_03_31"),
        ("qcmr_obligations", "qcmr_2013_06_30"),
        ("qcmr_obligations", "qcmr_2013_12_31"),
        ("qcmr_obligations", "qcmr_2014_03_31"),
        ("qcmr_obligations", "qcmr_2018_03_31"),
        ("qcmr_personal_services", "qcmr_2006_09_30"),
        ("qcmr_personal_services", "qcmr_2006_12_31"),
        ("qcmr_personal_services", "qcmr_2007_03_31"),
        ("qcmr_personal_services", "qcmr_2007_06_30"),
        ("qcmr_personal_services", "qcmr_2007_09_30"),
        ("qcmr_personal_services", "qcmr_2007_12_31"),
        ("qcmr_personal_services", "qcmr_2008_03_31"),
        ("qcmr_personal_services", "qcmr_2008_06_30"),
        ("qcmr_personal_services", "qcmr_2008_09_30"),
        ("qcmr_personal_services", "qcmr_2008_12_31"),
        ("qcmr_personal_services", "qcmr_2009_03_31"),
        ("qcmr_personal_services", "qcmr_2009_06_30"),
        ("qcmr_personal_services", "qcmr_2009_09_30"),
        ("qcmr_personal_services", "qcmr_2010_03_31"),
        ("qcmr_personal_services", "qcmr_2010_09_30"),
        ("qcmr_personal_services", "qcmr_2010_12_31"),
        ("qcmr_personal_services", "qcmr_2011_03_31"),
        ("qcmr_personal_services", "qcmr_2011_09_30"),
        ("qcmr_personal_services", "qcmr_2011_12_31"),
        ("qcmr_personal_services", "qcmr_2012_03_31"),
        ("qcmr_personal_services", "qcmr_2013_03_31"),
        ("qcmr_personal_services", "qcmr_2013_06_30"),
        ("qcmr_personal_services", "qcmr_2013_09_30"),
        ("qcmr_personal_services", "qcmr_2013_12_31"),
        ("qcmr_personal_services", "qcmr_2014_06_30"),
        ("qcmr_personal_services", "qcmr_2014_09_30"),
        ("qcmr_personal_services", "qcmr_2016_09_30"),
        ("qcmr_personal_services", "qcmr_2016_12_31"),
        ("qcmr_personal_services", "qcmr_2017_03_31"),
        ("qcmr_personal_services", "qcmr_2017_09_30"),
        ("qcmr_personal_services", "qcmr_2018_03_31"),
        ("qcmr_personal_services", "qcmr_2019_09_30"),
        ("qcmr_personal_services", "qcmr_2019_12_31"),
        ("qcmr_personal_services", "qcmr_2020_03_31"),
        ("qcmr_personal_services", "qcmr_2020_06_30"),
        ("qcmr_personal_services", "qcmr_2021_09_30"),
        ("qcmr_positions", "qcmr_2007_09_30"),
        ("qcmr_positions", "qcmr_2007_12_31"),
        ("qcmr_positions", "qcmr_2008_03_31"),
        ("qcmr_positions", "qcmr_2008_06_30"),
        ("qcmr_positions", "qcmr_2010_12_31"),
        ("qcmr_positions", "qcmr_2011_03_31"),
        ("rtt", "rtt_2016_06_30"),
        ("rtt", "rtt_2021_12_31"),
        ("rtt", "rtt_2022_03_31"),
        ("rtt", "rtt_2022_09_30"),
        ("rtt", "rtt_2022_12_31"),
        ("rtt", "rtt_2023_03_31"),
        ("rtt", "rtt_2025_03_31"),
        ("supplemental_operating", "supplemental_2006_06_30"),
        ("supplemental_operating", "supplemental_2009_06_30"),
        ("supplemental_operating", "supplemental_2010_06_30"),
        ("supplemental_operating", "supplemental_2011_06_30"),
        ("supplemental_operating", "supplemental_2012_06_30"),
        ("supplemental_operating", "supplemental_2013_06_30"),
        ("supplemental_operating", "supplemental_2015_06_30"),
        ("supplemental_operating", "supplemental_2016_06_30"),
        ("supplemental_operating", "supplemental_2017_06_30"),
        ("supplemental_operating", "supplemental_2018_06_30"),
        ("supplemental_operating", "supplemental_2019_06_30"),
        ("supplemental_operating", "supplemental_2020_06_30"),
        ("supplemental_operating", "supplemental_2021_06_30"),
        ("supplemental_operating", "supplemental_2022_06_30"),
        ("supplemental_operating", "supplemental_2023_06_30"),
        ("supplemental_operating", "supplemental_2024_06_30"),
        ("supplemental_operating", "supplemental_2025_06_30"),
        ("wage_industry", "wage_industry_2022_03_31"),
        ("wage_residency", "wage_residency_2020_12_31"),
        ("wage_residency", "wage_residency_2021_12_31"),
        ("wage_residency", "wage_residency_2022_12_31"),
    ]


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        pytest.param(
            lambda root: shutil.rmtree(root / REGISTRY_PATH),
            [("registry_unreadable", REGISTRY_PATH)],
            id="no_registry_folder",
        ),
        pytest.param(
            lambda root: shutil.rmtree(root / ROWS_PATH),
            [("rowschema_unreadable", ROWS_PATH)],
            id="no_rows_folder",
        ),
        pytest.param(
            lambda root: (root / REGISTRY_FILE).write_bytes(b"\xff\n"),
            [("registry_unreadable", REGISTRY_FILE)],
            id="a_registry_file_that_is_not_utf_8",
        ),
        pytest.param(
            lambda root: (root / ROWS_FILE).write_text('table = "qcmr_cash"\n'),
            [("rowschema_wrong_table", "qcmr_positions")],
            id="a_row_schema_the_loader_refuses",
        ),
        pytest.param(
            lambda root: (root / REGISTRY_FILE).write_text("[[department]\n"),
            [("registry_not_toml", REGISTRY_FILE)],
            id="a_registry_file_the_loader_refuses",
        ),
        pytest.param(
            lambda root: shutil.rmtree(root / RECORDS_PATH),
            [("records_unreadable", RECORDS_PATH)],
            id="no_records_folder",
        ),
        pytest.param(
            lambda root: (root / RECORDS_FILE).write_bytes(b"\xff\n"),
            [("records_unreadable", RECORDS_FILE)],
            id="a_records_file_that_is_not_utf_8",
        ),
        pytest.param(
            lambda root: (root / RECORDS_FILE).write_text("[[word_source]\n"),
            [("records_not_toml", RECORDS_FILE)],
            id="a_records_file_the_loader_refuses",
        ),
        pytest.param(
            lambda root: shutil.rmtree(root / ACKS_PATH),
            [("acks_unreadable", ACKS_PATH)],
            id="no_acks_folder",
        ),
        pytest.param(
            lambda root: (root / ACKS_FILE).write_bytes(b"\xff\n"),
            [("acks_unreadable", ACKS_FILE)],
            id="an_acks_file_that_is_not_utf_8",
        ),
        pytest.param(
            lambda root: (root / ACKS_FILE).write_text("[[acknowledgment]\n"),
            [("acks_not_toml", ACKS_FILE)],
            id="an_acks_file_the_loader_refuses",
        ),
    ],
)
def test_gather_repo_refuses_a_registry_row_schema_records_or_acks_file_it_cannot_load(
    change: Callable[[Path], object], expected: list[tuple[str, str]], tmp_path: Path
) -> None:
    root = checkout(tmp_path)
    change(root)
    refused = gather_repo(root)
    assert isinstance(refused, Refused), refused
    assert [(finding.code, finding.subject) for finding in refused.findings] == expected


def test_gather_repo_gives_every_finding_of_the_checkout_at_once(tmp_path: Path) -> None:
    root = checkout(tmp_path)
    (root / CATALOG_PATH).write_text("[[source]\n")
    shutil.rmtree(root / ROWS_PATH)
    refused = gather_repo(root)
    assert isinstance(refused, Refused), refused
    assert [finding.code for finding in refused.findings] == [
        "catalog_not_toml",
        "rowschema_unreadable",
    ]
