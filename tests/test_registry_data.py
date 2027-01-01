import re
import tomllib
from collections.abc import Iterator
from functools import cache
from pathlib import Path
from typing import Any

from packages.datadesk.tests.fixtures.p1 import ALL_RUNS, FY2007_RUNS, RUNS, SCAN_RUNS, TEXT_RUNS
from tests.test_p1_pages import fixture_page, grid_of, stem

from checkedtables.records import CellRecords
from checkedtables.rows import RowSchema, match_rows
from checkedtables.table import RowKey, RowKind
from checkedtables.text import normalize_label, parse_label, squash
from checkedtables.words import Document
from datadesk.core.context import ParseContext, Parsed
from datadesk.core.domain import DocumentVersion
from datadesk.core.fetch import INDEX_PATH
from datadesk.core.index import parse_index
from datadesk.core.registry.model import EntityKind, MatchedBy, Registry, Resolved
from datadesk.core.registry.resolve import resolve_fund
from datadesk.core.rowschemas import RegistryLabels, RowSchemaSource, SchemaLabels, schema_for
from datadesk.core.tables.qcmr_positions import TABLE, parse
from datadesk.shell.loaders.registry import load_registry
from datadesk.shell.loaders.rows import load_row_schema

REPO = Path(__file__).parents[1]
DATA = REPO / "packages/datadesk/src/datadesk/data"
SCHEMA_FILE = DATA / "rows" / f"{TABLE}.toml"
SCHEMA_LABELS = {"Civilian", "Uniform", "TOTAL ALL FUNDS"}
FORMS = {"{name}", "{name} - Total"}
DROP = [r"^\(\d+\)\s", r"^NOTE:"]
ESCAPE = re.compile(r"\\.")
ID_SHAPE = re.compile(r"phl_[a-z0-9]+(_[a-z0-9]+)*")
GROUP_KEYS = {
    "phl_group_streets_sanitation": "group=streets_with_sanitation",
    "phl_group_commerce_aviation": "group=commerce_with_aviation",
    "phl_group_city_representative_commerce": "group=city_representative_with_commerce",
}
PARENTS = {
    "phl_dept_district_attorney": "District Attorney - Total",
    "phl_dept_fire": "Fire - Total",
    "phl_dept_police": "Police - Total",
}
EDITIONS = [run.edition for run in RUNS]
FIRST, LAST = "2021-09-30", "2026-09-30"


def between(first: str, last: str) -> set[str]:
    return {edition for edition in EDITIONS if first <= edition.split(":")[1] <= last}


def edition(end: str) -> str:
    return f"qcmr:{end}:none"


FACT_12 = {
    "Fleet Management": between(FIRST, FIRST),
    "Fleet Services": between("2021-12-31", LAST),
    "City Representative": between(FIRST, LAST)
    - between("2022-03-31", "2022-06-30")
    - between("2023-09-30", "2024-03-31")
    - between("2024-09-30", "2025-06-30"),
    "Office of Arts and Culture": between(FIRST, "2024-12-31")
    - between("2022-03-31", "2022-06-30")
    - between("2023-09-30", "2024-03-31"),
    "Creative Philadelphia": between("2025-03-31", LAST),
    "Office of Children and Families": between(FIRST, "2024-06-30"),
    "Office of Education": between("2024-09-30", LAST),
    "Aviation": between("2023-09-30", LAST),
    "Citizens Police Oversight Commission": between("2025-09-30", LAST),
    "Mayor's Office-Neighborhood Comm. Act. Ctrs.": between("2025-09-30", LAST),
    "Office of Public Safety": between("2025-09-30", LAST),
    "Sanitation": between("2025-09-30", LAST),
}
WHOLE_YEAR_NAMES = {
    ("Fleet Services", edition(FIRST)),
    ("Office of Arts and Culture", edition("2025-03-31")),
    ("Office of Arts and Culture", edition("2025-06-30")),
}
SEAMS = (
    (
        "Streets",
        (
            edition("2025-06-30"),
            RowKey.of(group="streets_with_sanitation"),
            "phl_group_streets_sanitation",
        ),
        (edition("2025-09-30"), RowKey.of(dept="phl_dept_streets"), "phl_dept_streets"),
    ),
    (
        "Commerce",
        (
            edition("2023-06-30"),
            RowKey.of(group="commerce_with_aviation"),
            "phl_group_commerce_aviation",
        ),
        (edition("2023-09-30"), RowKey.of(dept="phl_dept_commerce"), "phl_dept_commerce"),
    ),
)


@cache
def registry() -> Registry:
    files = sorted((DATA / "registry").rglob("*.toml"))
    loaded = load_registry(
        [(str(path.relative_to(DATA)), path.read_text(encoding="utf-8")) for path in files]
    )
    assert isinstance(loaded, Registry), loaded
    return loaded


@cache
def source() -> RowSchemaSource:
    loaded = load_row_schema(TABLE, SCHEMA_FILE.read_text(encoding="utf-8"))
    assert isinstance(loaded, RowSchemaSource), loaded
    return loaded


@cache
def versions() -> dict[str, DocumentVersion]:
    index = parse_index((REPO / INDEX_PATH).read_text(encoding="utf-8"))
    return {version.edition.id(): version for version in index.versions}


@cache
def schemas() -> dict[str, RowSchema]:
    names = [run.edition for run in (*FY2007_RUNS, *ALL_RUNS)]
    return {name: schema_for(source(), versions()[name], registry()) for name in names}


def scan_labels(edition: str, grid: tuple[int, int]) -> set[str]:
    version = versions()[edition]
    pages = tuple(fixture_page(stem(edition, number)) for number in grid)
    records = CellRecords((), (), 95.0)
    ctx = ParseContext(version, (schemas()[edition],), registry(), records, (), ())
    result = parse(Document(version.sha256, pages), ctx)
    assert isinstance(result, Parsed), result
    (cut,) = result.cuts
    return {parse_label(raw.prefix, raw.label_words).text for raw in cut.raws}


@cache
def printed_labels() -> dict[str, set[str]]:
    found = {
        run.edition: {parse_label(raw.prefix, raw.label_words).text for raw in grid_of(run)[1].raws}
        for run in TEXT_RUNS
    }
    scanned = (*FY2007_RUNS, *SCAN_RUNS)
    return found | {run.edition: scan_labels(run.edition, run.grid) for run in scanned}


def parsed() -> dict[str, Any]:
    return tomllib.loads(SCHEMA_FILE.read_text(encoding="utf-8"))


def key_of(file: dict[str, Any], row: dict[str, Any]) -> str:
    if "key" in row or "entity" not in row or "key_part" not in file:
        return row.get("key", "")
    return str(RowKey.of(**{file["key_part"]: row["entity"]}))


def row_index(file: dict[str, Any], key: str) -> int:
    (index,) = [index for index, row in enumerate(file["row"]) if key_of(file, row) == key]
    return index


def strings(value: object, path: str) -> Iterator[tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for name, item in value.items():
            yield path, name
            yield from strings(item, f"{path}.{name}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from strings(item, f"{path}[{index}]")


@cache
def spellings() -> dict[str, str]:
    reg = registry()
    printed = [name.value for entity in reg.entities for name in entity.names]
    printed += [alias.label for alias in reg.aliases]
    return {squash(normalize_label(text)): text for text in printed}


@cache
def entity_ids() -> re.Pattern[str]:
    return re.compile("|".join(rf"\b{re.escape(entity.id)}\b" for entity in registry().entities))


# A string holds a spelling when a run of its words, normalized as match_rows normalizes a label,
# squashes to the spelling squashed. Each regex escape and each registry id is cut first, so
# r"^Fleet\s+Management" holds a spelling and "dept=phl_dept_finance" holds none.
def held(text: str) -> list[str]:
    words = normalize_label(entity_ids().sub(" ", ESCAPE.sub(" ", text))).split()
    runs = {"".join(words[i:j]) for i in range(len(words)) for j in range(i + 1, len(words) + 1)}
    return sorted(spelling for run, spelling in spellings().items() if run in runs)


def schema_problems(file: dict[str, Any]) -> list[str]:
    rows = file.get("row", [])
    designed = {
        f"{TABLE}.row[{index}].key"
        for index, row in enumerate(rows)
        if "entity" in row and row.get("key") == GROUP_KEYS.get(row["entity"])
    }
    problems = [
        f"{path} holds {spelling!r}"
        for path, text in strings(file, TABLE)
        if path not in designed
        for spelling in held(text)
    ]
    if file.get("drop") != DROP:
        problems.append(f"drop is {file.get('drop')!r}, not the two patterns of shape 10")
    for row in rows:
        key = key_of(file, row)
        if "entity" in row:
            entity = row["entity"]
            if "labels" in row:
                problems.append(f"{key} names an entity and has labels")
            if key != GROUP_KEYS.get(entity, f"dept={entity}"):
                problems.append(f"{key} is not the key of {entity}")
        if row.get("kind") == "breakdown" and not (
            set(RowKey.parse(row["parent"]).parts) <= set(RowKey.parse(key).parts)
        ):
            problems.append(f"{key} does not hold its parent {row['parent']}")
        problems += [
            f"{key} prints {label!r}"
            for label in row.get("labels", ())
            if label not in SCHEMA_LABELS
        ]
        problems += [
            f"{key} has the form {form!r}" for form in row.get("forms", ()) if form not in FORMS
        ]
    return problems


def test_the_positions_schema_spells_no_department() -> None:
    assert isinstance(
        load_row_schema(TABLE, SCHEMA_FILE.read_text(encoding="utf-8")), RowSchemaSource
    )
    assert [
        entity.id
        for entity in registry().entities
        if not ID_SHAPE.fullmatch(entity.id) or squash(normalize_label(entity.id)) in spellings()
    ] == []
    assert schema_problems(parsed()) == []


def test_a_department_spelled_in_a_form_fails_the_schema_test() -> None:
    file = parsed()
    police = row_index(file, "dept=phl_dept_police")
    file["row"][police]["forms"].append("{name} Police")
    assert schema_problems(file) == [
        f"{TABLE}.row[{police}].forms[1] holds 'Police'",
        "dept=phl_dept_police has the form '{name} Police'",
    ]


def test_a_department_spelled_in_a_drop_pattern_fails_the_schema_test() -> None:
    file = parsed()
    file["drop"].insert(0, r"^Finance\b")
    assert schema_problems(file) == [
        f"{TABLE}.drop[0] holds 'Finance'",
        f"drop is {file['drop']!r}, not the two patterns of shape 10",
    ]


def test_a_drop_pattern_outside_shape_10_fails_the_schema_test() -> None:
    file = parsed()
    file["drop"].append(r"^Fin\w+")
    assert schema_problems(file) == [f"drop is {file['drop']!r}, not the two patterns of shape 10"]


def test_a_department_spelled_in_a_row_key_fails_the_schema_test() -> None:
    file = parsed()
    fleet = row_index(file, "dept=phl_dept_fleet_management")
    file["row"][fleet]["key"] = "dept=Fleet Management"
    assert schema_problems(file) == [
        f"{TABLE}.row[{fleet}].key holds 'Fleet Management'",
        "dept=Fleet Management is not the key of phl_dept_fleet_management",
    ]


def test_a_department_spelled_in_a_field_the_loader_does_not_know_fails_the_schema_test() -> None:
    file = parsed()
    police = row_index(file, "dept=phl_dept_police")
    file["row"][police]["label_editions"] = ["Law"]
    file["keep"] = {"Sheriff": [r"^Fleet\s+Services"]}
    assert schema_problems(file) == [
        f"{TABLE}.row[{police}].label_editions[0] holds 'Law'",
        f"{TABLE}.keep holds 'Sheriff'",
        f"{TABLE}.keep.Sheriff[0] holds 'Fleet Services'",
    ]


def test_a_row_unit_passes_the_schema_test() -> None:
    file = parsed()
    file["row"][row_index(file, "dept=phl_dept_finance")]["unit"] = "positions"
    assert schema_problems(file) == []


def test_a_row_key_of_another_entity_or_parent_fails_the_schema_test() -> None:
    file = parsed()
    civilian = row_index(file, "breakdown=civilian|dept=phl_dept_fire")
    law = row_index(file, "dept=phl_dept_law")
    file["row"][civilian]["parent"] = "dept=phl_dept_police"
    file["row"][law]["key"] = "dept=phl_dept_law"
    file["row"][law]["entity"] = "phl_dept_labor_mayors_office_of"
    assert schema_problems(file) == [
        "breakdown=civilian|dept=phl_dept_fire does not hold its parent dept=phl_dept_police",
        "dept=phl_dept_law is not the key of phl_dept_labor_mayors_office_of",
    ]


def test_every_entity_that_a_row_or_an_alias_names_is_in_the_registry() -> None:
    reg = registry()
    ids = [entity.id for entity in reg.entities]
    rows = {row.labels.entity for row in source().rows if isinstance(row.labels, RegistryLabels)}
    members = {member for entity in reg.entities for member in entity.members}
    named = rows | members | {alias.entity for alias in reg.aliases}
    assert named | {"phl_fund_general", "phl_fund_other"} <= set(ids)


def test_each_edition_has_a_schema_row_for_each_row_its_grid_pages_print() -> None:
    for run in TEXT_RUNS:
        rows = schemas()[run.edition].rows
        assert len(rows) == run.rows, run.edition
        parents = {(row.key, row.labels) for row in rows if row.kind is RowKind.SUBTOTAL}
        assert parents == {(RowKey.of(dept=dept), (label,)) for dept, label in PARENTS.items()}
        breakdowns = {(row.labels, row.parent) for row in rows if row.kind is RowKind.BREAKDOWN}
        assert breakdowns == {
            ((label,), RowKey.of(dept=dept))
            for label in ("Civilian", "Uniform")
            for dept in PARENTS
        }, run.edition


def test_each_label_that_changes_is_a_label_of_the_editions_that_print_it() -> None:
    assert len(FACT_12["City Representative"]) == 12
    assert len(FACT_12["Office of Arts and Culture"]) == 9
    for label, printed in FACT_12.items():
        holding = {
            name
            for name, schema in schemas().items()
            if name in EDITIONS and any(label in row.labels for row in schema.rows)
        }
        whole_year = {name for spelled, name in WHOLE_YEAR_NAMES if spelled == label}
        assert holding == printed | whole_year, label
    for label, name in WHOLE_YEAR_NAMES:
        (row,) = [row for row in schemas()[name].rows if label in row.labels]
        assert [text for text in row.labels if name in FACT_12.get(text, ())] != [], (label, name)


def scans(first: str, last: str) -> set[str]:
    runs = (*FY2007_RUNS, *SCAN_RUNS)
    return {run.edition for run in runs if first <= run.edition.split(":")[1] <= last}


def test_each_edition_alias_holds_in_the_editions_that_print_it_alone() -> None:
    by_sha = {version.sha256: name for name, version in versions().items()}
    held = {
        alias.label: {by_sha[sha] for sha in alias.editions}
        for alias in registry().aliases
        if alias.editions and TABLE in alias.tables
    }
    assert held == {
        "Fleet Management": {edition(FIRST)},
        "Creative Philadelphia": {edition("2025-03-31"), edition("2025-06-30")},
        "Bd. of Pensions": {edition("2010-09-30")},
        "Bd. of Revision of Taxes": {edition("2010-09-30")},
        "Sherlff": {edition("2007-09-30")},
        "Atwater Kent Musoum": {edition("2007-12-31")},
        "City Rep. 1 Commerce": {edition("2007-03-31")},
        "Board of L & 1 Review": {edition("2007-03-31")},
        "Off. of Behavioral Hith/Mental Retard. Svcs.": scans("2007-03-31", "2013-06-30")
        - {edition("2010-03-31")},
        "Office of Behavioral Hith/Intel. disAbility": scans("2013-09-30", "2013-12-31"),
    }
    for label, names in held.items():
        for name in names:
            printed = {normalize_label(text) for text in printed_labels()[name]}
            assert normalize_label(label) in printed, (label, name)


def test_streets_and_commerce_are_two_entities_across_their_seams() -> None:
    for label, before, after in SEAMS:
        for (name, key, entity), (_, other, _) in ((before, after), (after, before)):
            rows = schemas()[name].rows
            assert [(row.key, row.entity) for row in rows if label in row.labels] == [(key, entity)]
            assert other not in [row.key for row in rows], (label, name)


def test_every_cut_row_of_the_102_grid_pages_matches_one_schema_row() -> None:
    for run in TEXT_RUNS:
        _, cut = grid_of(run)
        matched = match_rows(cut.raws, schemas()[run.edition])
        assert matched.findings == (), run.edition
        assert len(matched.rows) == len(cut.raws) == run.rows, run.edition


def test_every_spelling_the_positions_rows_take_from_the_files_is_printed_on_a_grid_page() -> None:
    printed = {text for labels in printed_labels().values() for text in labels}
    forms = {
        row.labels.entity: row.labels.forms
        for row in source().rows
        if isinstance(row.labels, RegistryLabels)
    }
    spelled = {
        form.replace("{name}", name.value)
        for entity in registry().entities
        if entity.id in forms
        for name in entity.names
        if not name.tables or TABLE in name.tables
        for form in forms[entity.id]
    }
    aliases = {alias.label for alias in registry().aliases if TABLE in alias.tables}
    labels = {
        text
        for row in source().rows
        if isinstance(row.labels, SchemaLabels)
        for text in row.labels.labels
    }
    assert (len(printed), len({normalize_label(text) for text in printed})) == (119, 112)
    assert {normalize_label(text) for text in spelled | aliases | labels} == {
        normalize_label(text) for text in printed
    }


def test_each_text_edition_s_schema_holds_the_labels_its_grid_pages_print_and_no_other() -> None:
    whole_year = 0
    for run in TEXT_RUNS:
        _, cut = grid_of(run)
        printed = {parse_label(raw.prefix, raw.label_words).text for raw in cut.raws}
        held = {label for row in schemas()[run.edition].rows for label in row.labels}
        names = {label for label, name in WHOLE_YEAR_NAMES if name == run.edition}
        assert held - printed == names, run.edition
        assert printed <= held, run.edition
        whole_year += len(names)
    assert whole_year == len(WHOLE_YEAR_NAMES) == 3


# The fund, the banner and the number that a fund statement of the Budget in Brief prints, and a
# book that prints them (fact 6 of docs/plans/step-11.md).
FUND_BANNERS = (
    ("phl_fund_general", "General", "010", 2009),
    ("phl_fund_budget_stabilization", "Budget Stabilization", "011", 2020),
    ("phl_fund_budget_stabilization", "Budget Stabilization", "01-011", 2027),
    ("phl_fund_water", "Water", "020", 2009),
    ("phl_fund_county_liquid_fuels", "County Liquid Fuels Tax", "040", 2009),
    ("phl_fund_special_gasoline_tax", "Special Gasoline Tax", "050", 2009),
    (
        "phl_fund_healthchoices_behavioral_health",
        "HealthChoices Behavioral Health Revenue",
        "060",
        2009,
    ),
    ("phl_fund_hotel_tax", "Hotel Room Rental Tax", "070", 2009),
    ("phl_fund_grants_revenue", "Grants Revenue", "080", 2009),
    ("phl_fund_aviation", "Aviation", "090", 2009),
    ("phl_fund_community_development", "Community Development", "100", 2009),
    ("phl_fund_car_rental_tax", "Car Rental Tax", "110", 2009),
    ("phl_fund_housing_trust", "Housing Trust", "120", 2009),
    ("phl_fund_wage_tax_reduction", "Wage Tax Reduction", "130", 2009),
    ("phl_fund_acute_care_hospital", "Acute Care Hospital Assessment", "140", 2009),
    ("phl_fund_demolition", "Philadelphia County Demolition", "150", 2023),
    ("phl_fund_demolition", "Philadelphia County Demolition", "02-150", 2027),
    (
        "phl_fund_parks_recreation_programs",
        "Parks and Recreation Programs and Facilities",
        "160",
        2013,
    ),
    ("phl_fund_transportation", "Transportation", "170", 2024),
    ("phl_fund_residual", "Water Residual", "690", 2009),
)
# The funds that own a source of a revenue schedule and have no statement of their own.
FUNDS_OF_SOURCES = {
    "phl_fund_bond",
    "phl_fund_capital_projects",
    "phl_fund_employee_benefits",
    "phl_fund_water_rate_stabilization",
}


def test_each_fund_banner_of_the_budget_in_brief_names_one_fund_by_name_and_code() -> None:
    for fund, banner, code, year in FUND_BANNERS:
        found = resolve_fund(registry(), banner, code, year)
        assert found == Resolved(fund, MatchedBy.NAME), (banner, code)
        by_code = resolve_fund(registry(), "no fund prints this", code, year)
        assert by_code == Resolved(fund, MatchedBy.CODE), (banner, code)
    ids = {entity.id for entity in registry().entities if entity.kind is EntityKind.FUND}
    assert ids == {fund for fund, _, _, _ in FUND_BANNERS} | {"phl_fund_other"} | FUNDS_OF_SOURCES
    old = Resolved("phl_fund_budget_stabilization", MatchedBy.CODE)
    assert resolve_fund(registry(), "no fund prints this", "150", 2019) == old
