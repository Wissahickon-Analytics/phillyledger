import pytest
from packages.datadesk.tests.core.test_registry import FY2022_Q1, REGISTRY

from checkedtables.table import Severity
from datadesk.core.context import Refused
from datadesk.core.registry.model import Dated, Registry
from datadesk.shell.loaders.registry import load_registry

DEPARTMENTS = """
[[department]]
id = "phl_dept_fleet_management"
names = [{ value = "Fleet Services", first_fy = 2022 }]

[[department]]
id = "phl_dept_office_of_arts_and_culture"
names = [
  { value = "Office of Arts and Culture", last_fy = 2025 },
  { value = "Creative Philadelphia", first_fy = 2026 },
]

[[department]]
id = "phl_dept_streets"
names = [{ value = "Streets" }]
codes = [{ value = "13", first_fy = 2008, last_fy = 2013 }]
"""
GROUPS = """
[[group]]
id = "phl_group_streets_sanitation"
members = ["phl_dept_streets", "phl_dept_streets_sanitation"]
"""
FUNDS = """
[[fund]]
id = "phl_fund_other"
names = [{ value = "Other" }]
residual = "yes"
"""
ALIASES = f"""
[[alias]]
entity = "phl_dept_fleet_management"
label = "Fleet Management"
tables = ["qcmr_positions"]
editions = ["{FY2022_Q1}"]

[[alias]]
entity = "phl_group_streets_sanitation"
label = "Streets"
tables = ["qcmr_positions"]
first_fy = 2022
last_fy = 2025
"""
RELATIONS = """
[[relation]]
kind = "reported_under"
source = "phl_dept_aviation"
target = "phl_dept_commerce"
first_fy = 2022
last_fy = 2023
evidence = "FY2024 P-1 footnote"
"""
TEXTS = (
    ("registry/departments.toml", DEPARTMENTS),
    ("registry/groups.toml", GROUPS),
    ("registry/funds.toml", FUNDS),
    ("registry/aliases/qcmr_positions.toml", ALIASES),
    ("registry/relations.toml", RELATIONS),
)


def codes(loaded: Registry | Refused) -> list[tuple[str, str]]:
    assert isinstance(loaded, Refused), loaded
    assert {finding.severity for finding in loaded.findings} == {Severity.BLOCK}
    return [(finding.code, finding.subject) for finding in loaded.findings]


def test_load_registry_reads_each_kind_of_entity_its_aliases_and_relations() -> None:
    assert load_registry(TEXTS) == REGISTRY


def test_no_text_is_the_empty_registry() -> None:
    assert load_registry(()) == Registry((), (), ())


@pytest.mark.parametrize(
    ("texts", "expected"),
    [
        pytest.param(
            (("departments.toml", "[[department]\n"),),
            [("registry_not_toml", "departments.toml")],
            id="not_toml",
        ),
        pytest.param(
            (("departments.toml", '[[departmnet]]\nid = "phl_dept_law"\n'),),
            [("registry_unknown_field", "departments.toml")],
            id="unknown_array",
        ),
        pytest.param(
            (("departments.toml", 'department = "phl_dept_law"\n'),),
            [("registry_wrong_type", "departments.toml:department")],
            id="not_an_array_of_tables",
        ),
        pytest.param(
            (("departments.toml", '[[department]]\nnames = [{ value = "Law" }]\n'),),
            [("registry_missing_field", "departments.toml:department 1")],
            id="no_id",
        ),
        pytest.param(
            (("departments.toml", '[[department]]\nid = "phl_dept_law"\nname = "Law"\n'),),
            [("registry_unknown_field", "departments.toml:department 1")],
            id="unknown_field",
        ),
        pytest.param(
            (("departments.toml", DEPARTMENTS.replace("first_fy = 2022", "first_fyy = 2022")),),
            [("registry_unknown_field", "departments.toml:department 1")],
            id="unknown_field_of_a_name",
        ),
        pytest.param(
            (("aliases.toml", ALIASES.replace("last_fy = 2025", "last_fyy = 2025")),),
            [("registry_unknown_field", "aliases.toml:alias 2")],
            id="unknown_field_of_an_alias",
        ),
        pytest.param(
            (("relations.toml", RELATIONS.replace("last_fy = 2023", "last_fyy = 2023")),),
            [("registry_unknown_field", "relations.toml:relation 1")],
            id="unknown_field_of_a_relation",
        ),
        pytest.param(
            (("departments.toml", '[[department]]\nid = "phl_dept_law"\nnames = ["Law"]\n'),),
            [("registry_wrong_type", "departments.toml:department 1")],
            id="name_not_a_table",
        ),
        pytest.param(
            (("groups.toml", '[[group]]\nid = "phl_group_x"\nmembers = ["phl_dept_law", 7]\n'),),
            [("registry_wrong_type", "groups.toml:group 1")],
            id="member_not_a_string",
        ),
        pytest.param(
            (("departments.toml", "[[department]]\nid = 7\n"),),
            [("registry_wrong_type", "departments.toml:department 1")],
            id="id_not_a_string",
        ),
        pytest.param(
            (
                (
                    "departments.toml",
                    '[[department]]\nid = "phl_dept_law"\nnames = [{ value = "Law", '
                    "first_fy = true }]\n",
                ),
            ),
            [("registry_wrong_type", "departments.toml:department 1")],
            id="year_not_an_integer",
        ),
        pytest.param(
            (("funds.toml", '[[fund]]\nid = "phl_fund_other"\nresidual = "maybe"\n'),),
            [("registry_bad_value", "funds.toml:fund 1")],
            id="residual_not_a_member",
        ),
        pytest.param(
            (("aliases.toml", ALIASES.replace(FY2022_Q1, "FY2022 Q1")),),
            [("registry_bad_value", "aliases.toml:alias 1")],
            id="edition_not_a_sha",
        ),
        pytest.param(
            (("aliases.toml", ALIASES.replace(FY2022_Q1, FY2022_Q1.upper())),),
            [("registry_bad_value", "aliases.toml:alias 1")],
            id="edition_in_capitals",
        ),
        pytest.param(
            (("aliases.toml", ALIASES.replace('tables = ["qcmr_positions"]', "tables = []", 1)),),
            [("registry_bad_value", "aliases.toml:alias 1")],
            id="alias_with_no_table",
        ),
        pytest.param(
            (("relations.toml", RELATIONS.replace("reported_under", "renamed")),),
            [("registry_bad_value", "relations.toml:relation 1")],
            id="relation_kind_not_a_member",
        ),
        pytest.param(
            (("a.toml", DEPARTMENTS), ("b.toml", DEPARTMENTS.split("\n\n")[0])),
            [("registry_duplicate_id", "phl_dept_fleet_management")],
            id="one_id_twice",
        ),
        pytest.param(
            (("departments.toml", "[[department]\n"), ("aliases.toml", "[[alias]]\n")),
            [
                ("registry_not_toml", "departments.toml"),
                ("registry_missing_field", "aliases.toml:alias 1"),
            ],
            id="every_file_is_read",
        ),
        pytest.param(
            (
                (
                    "departments.toml",
                    '[[department]]\nid = "phl_dept_law"\nnames = [{ value = 7 }]\n',
                ),
            ),
            [("registry_wrong_type", "departments.toml:department 1")],
            id="name_value_not_a_string",
        ),
        pytest.param(
            (("funds.toml", FUNDS.replace('residual = "yes"', "residual = 7")),),
            [("registry_wrong_type", "funds.toml:fund 1")],
            id="residual_not_a_string",
        ),
        pytest.param(
            (("aliases.toml", ALIASES.replace('"phl_dept_fleet_management"', "7")),),
            [("registry_wrong_type", "aliases.toml:alias 1")],
            id="alias_entity_not_a_string",
        ),
        pytest.param(
            (("aliases.toml", ALIASES.replace('"Fleet Management"', "7")),),
            [("registry_wrong_type", "aliases.toml:alias 1")],
            id="alias_label_not_a_string",
        ),
        pytest.param(
            (("aliases.toml", ALIASES.replace('["qcmr_positions"]', "[7]", 1)),),
            [("registry_wrong_type", "aliases.toml:alias 1")],
            id="table_not_a_string",
        ),
        pytest.param(
            (("aliases.toml", ALIASES.replace(f'["{FY2022_Q1}"]', "[7]")),),
            [("registry_wrong_type", "aliases.toml:alias 1")],
            id="edition_not_a_string",
        ),
        pytest.param(
            (("relations.toml", RELATIONS.replace('"reported_under"', "7")),),
            [("registry_wrong_type", "relations.toml:relation 1")],
            id="relation_kind_not_a_string",
        ),
        pytest.param(
            (("relations.toml", RELATIONS.replace('"phl_dept_aviation"', "7")),),
            [("registry_wrong_type", "relations.toml:relation 1")],
            id="relation_source_not_a_string",
        ),
        pytest.param(
            (("relations.toml", RELATIONS.replace('"phl_dept_commerce"', "7")),),
            [("registry_wrong_type", "relations.toml:relation 1")],
            id="relation_target_not_a_string",
        ),
        pytest.param(
            (("relations.toml", RELATIONS.replace('"FY2024 P-1 footnote"', "7")),),
            [("registry_wrong_type", "relations.toml:relation 1")],
            id="relation_evidence_not_a_string",
        ),
        pytest.param(
            (("relations.toml", f"{RELATIONS}fund = 7\n"),),
            [("registry_wrong_type", "relations.toml:relation 1")],
            id="relation_fund_not_a_string",
        ),
    ],
)
def test_load_registry_refuses_text_that_breaks_a_rule(
    texts: tuple[tuple[str, str], ...], expected: list[tuple[str, str]]
) -> None:
    assert codes(load_registry(texts)) == expected


def test_a_name_reads_its_tables_and_a_code_or_a_parent_names_none() -> None:
    named = DEPARTMENTS.replace(
        '{ value = "Fleet Services", first_fy = 2022 }',
        '{ value = "Fleet Services", first_fy = 2022, tables = ["qcmr_obligations"] }',
    )
    loaded = load_registry((("registry/departments.toml", named),))
    assert isinstance(loaded, Registry), loaded
    fleet = next(e for e in loaded.entities if e.id == "phl_dept_fleet_management")
    assert fleet.names == (Dated("Fleet Services", 2022, None, ("qcmr_obligations",)),)
    for field in ("codes", "parents"):
        text = (
            f'[[department]]\nid = "phl_dept_law"\n{field} = [{{ value = "x", tables = ["t"] }}]\n'
        )
        assert codes(load_registry((("departments.toml", text),))) == [
            ("registry_unknown_field", "departments.toml:department 1")
        ], field


def test_an_integer_too_long_to_read_is_refused() -> None:
    texts = (("departments.toml", f"x = {'1' * 4500}\n"),)
    assert codes(load_registry(texts)) == [("registry_bad_value", "departments.toml")]


def test_an_array_nested_past_the_recursion_limit_is_refused() -> None:
    texts = (("departments.toml", f"x = {'[' * 2000}{']' * 2000}\n"),)
    assert codes(load_registry(texts)) == [("registry_bad_value", "departments.toml")]
