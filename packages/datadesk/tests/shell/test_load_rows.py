from datetime import date

import pytest
from packages.datadesk.tests.core.test_rowschemas import (
    FY2026_Q1,
    REGISTRY,
    SOURCE,
    TABLE,
    version,
)
from pydantic import ValidationError
from pydantic_core import InitErrorDetails

from checkedtables.kinds import Presence
from checkedtables.refs import Sha256
from checkedtables.rows import RowDef, Truncation
from checkedtables.table import RowKey, RowKind, Severity
from datadesk.core.context import Refused
from datadesk.core.domain import Period
from datadesk.core.rowschemas import (
    EditionLabel,
    RegistryLabels,
    RowSchemaSource,
    RowSource,
    SchemaLabels,
    schema_for,
)
from datadesk.shell.loaders.findings import finding
from datadesk.shell.loaders.rows import load_row_schema

SCHEMA = """
table = "qcmr_positions"
root = "line=total_all_funds"
drop = ['^NOTE:']

[[row]]
key = "dept=phl_dept_police"
kind = "subtotal"
entity = "phl_dept_police"
forms = ["{name} - Total"]

[[row]]
key = "breakdown=civilian|dept=phl_dept_police"
kind = "breakdown"
parent = "dept=phl_dept_police"
within = "dept=phl_dept_police"
labels = ["Civilian"]

[[row]]
key = "group=streets_with_sanitation"
kind = "item"
entity = "phl_group_streets_sanitation"
periods = [["2021-07-01", "2025-06-30"]]

[[row]]
key = "dept=phl_dept_streets"
kind = "item"
entity = "phl_dept_streets"
periods = [["2025-07-01", ""]]

[[row]]
key = "line=total_all_funds"
kind = "total"
labels = ["TOTAL ALL FUNDS"]
"""
POLICE_ROW = 'key = "dept=phl_dept_police"\nkind = "item"\nentity = "phl_dept_police"'
X_ROW = 'key = "line=x"\nkind = "item"\nlabels = ["X"]'
X_SHORT = 'key = "line=x"\nlabels = ["X"]'
POLICE = RowKey.of(dept="phl_dept_police")
X = RowKey.of(line="x")


def source(text: str = SCHEMA) -> RowSchemaSource:
    loaded = load_row_schema(TABLE, text)
    assert isinstance(loaded, RowSchemaSource), loaded
    return loaded


def codes(loaded: RowSchemaSource | Refused) -> list[tuple[str, str]]:
    assert isinstance(loaded, Refused), loaded
    assert {finding.severity for finding in loaded.findings} == {Severity.BLOCK}
    return [(finding.code, finding.subject) for finding in loaded.findings]


def row(text: str) -> str:
    return f'table = "qcmr_positions"\n\n[[row]]\n{text}\n'


def short(text: str, key_part: str = "dept") -> str:
    return f'table = "qcmr_positions"\nkey_part = "{key_part}"\n\n[[row]]\n{text}\n'


def test_load_row_schema_reads_each_row_with_the_home_of_its_labels() -> None:
    assert source() == SOURCE


def test_load_row_schema_reads_the_other_fields_of_a_row() -> None:
    text = (
        'table = "qcmr_positions"\ntruncation = "unique_prefix"\n\n'
        '[[row]]\nkey = "line=memo"\nkind = "memo"\nlabels = [""]\nfollows = "line=total"\n'
        'presence = "optional"\nunit = "positions"\n'
    )
    assert source(text).truncation is Truncation.UNIQUE_PREFIX
    (memo,) = schema_for(source(text), version(date(2025, 9, 30), FY2026_Q1), REGISTRY).rows
    assert memo == RowDef(
        RowKey.of(line="memo"),
        RowKind.MEMO,
        ("",),
        follows=RowKey.of(line="total"),
        presence=Presence.OPTIONAL,
        unit="positions",
    )


@pytest.mark.parametrize(
    ("key_part", "entity", "key"),
    [
        ("dept", "phl_dept_police", RowKey.of(dept="phl_dept_police")),
        ("fund", "phl_fund_general", RowKey.of(fund="phl_fund_general")),
    ],
)
def test_an_entity_row_with_no_key_takes_its_file_s_key_part(
    key_part: str, entity: str, key: RowKey
) -> None:
    (loaded,) = source(short(f'entity = "{entity}"', key_part)).rows
    assert loaded == RowSource(key, RowKind.ITEM, RegistryLabels(entity, ("{name}",)))


def test_a_key_the_row_writes_wins() -> None:
    text = short('key = "group=streets_with_sanitation"\nentity = "phl_group_streets_sanitation"')
    (loaded,) = source(text).rows
    assert loaded.key == RowKey.of(group="streets_with_sanitation")


def test_a_row_with_no_kind_is_an_item() -> None:
    (loaded,) = source(row(X_SHORT)).rows
    assert loaded == RowSource(X, RowKind.ITEM, SchemaLabels(("X",)))


def test_a_breakdown_row_with_no_within_sits_within_its_parent() -> None:
    text = row(
        'key = "breakdown=civilian|dept=phl_dept_police"\nkind = "breakdown"\n'
        'parent = "dept=phl_dept_police"\nlabels = ["Civilian"]'
    )
    (loaded,) = source(text).rows
    assert (loaded.parent, loaded.within) == (POLICE, POLICE)


@pytest.mark.parametrize("kind", ["item", "subtotal", "memo"])
def test_any_other_row_with_a_parent_and_no_within_matches_where_it_prints(kind: str) -> None:
    text = row(
        f'key = "grid=revenue|line=sales_tax"\nkind = "{kind}"\n'
        'parent = "grid=revenue|line=total_current_revenue"\nlabels = ["Sales Tax"]'
    )
    (loaded,) = source(text).rows
    assert (loaded.parent, loaded.within) == (
        RowKey.of(grid="revenue", line="total_current_revenue"),
        None,
    )


def test_a_within_the_row_writes_wins() -> None:
    text = row(
        'key = "breakdown=civilian|dept=phl_dept_police"\nkind = "breakdown"\n'
        'parent = "dept=phl_dept_police"\nwithin = "line=total_all_funds"\nlabels = ["Civilian"]'
    )
    (loaded,) = source(text).rows
    assert (loaded.parent, loaded.within) == (POLICE, RowKey.of(line="total_all_funds"))


TWO_FORMS = (
    'table = "qcmr_positions"\n'
    f'[[row]]\n{X_SHORT}\nwithin = "line=heading"\nuntil = "2025-06-30"\n'
    f"[[row]]\n{X_SHORT}\nsince = "
)


def test_one_key_may_have_a_definition_in_each_of_two_spans() -> None:
    loaded = source(f'{TWO_FORMS}"2025-07-01"\n')
    heading = RowKey.of(line="heading")
    assert [(row.key, row.within) for row in loaded.rows] == [(X, heading), (X, None)]
    assert [
        row.within
        for row in schema_for(loaded, version(date(2025, 9, 30), FY2026_Q1), REGISTRY).rows
    ] == [None]


def test_one_key_with_two_definitions_on_one_day_is_refused() -> None:
    refused = load_row_schema(TABLE, f'{TWO_FORMS}"2025-06-30"\n')
    assert codes(refused) == [("rowschema_duplicate_key", f"{TABLE}:line=x")]


@pytest.mark.parametrize(
    ("ends", "period"),
    [
        pytest.param('since = "2025-07-01"', Period(date(2025, 7, 1), date.max), id="since"),
        pytest.param('until = "2025-06-30"', Period(date.min, date(2025, 6, 30)), id="until"),
        pytest.param(
            'since = "2021-07-01"\nuntil = "2025-06-30"',
            Period(date(2021, 7, 1), date(2025, 6, 30)),
            id="since_and_until",
        ),
    ],
)
def test_since_and_until_give_one_span(ends: str, period: Period) -> None:
    (loaded,) = source(row(f"{X_SHORT}\n{ends}")).rows
    assert loaded.periods == (period,)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(
            short('labels = ["X"]'),
            [("rowschema_missing_field", f"{TABLE}:row 1")],
            id="no_key_and_no_entity",
        ),
        pytest.param(
            row('entity = "phl_dept_police"'),
            [("rowschema_missing_field", f"{TABLE}:row 1")],
            id="no_key_in_a_file_with_no_key_part",
        ),
        pytest.param(
            short('entity = "phl_dept_police"', key_part=""),
            [("rowschema_bad_value", TABLE)],
            id="empty_key_part",
        ),
        pytest.param(
            short('entity = "phl_dept_police"', key_part="dept|fund"),
            [("rowschema_bad_value", TABLE)],
            id="key_part_with_a_separator",
        ),
        pytest.param(
            short('entity = "phl_dept_police"', key_part="dept=fund"),
            [("rowschema_bad_value", TABLE)],
            id="key_part_with_an_equals_sign",
        ),
        pytest.param(
            short('entity = "phl_dept_police|fund=phl_fund_general"'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="entity_id_with_a_separator",
        ),
        pytest.param(
            row(f'{X_SHORT}\nsince = "2025-07-01"\nperiods = [["2021-07-01", ""]]'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="since_beside_periods",
        ),
        pytest.param(
            row(f'{X_SHORT}\nuntil = "2025-06-30"\nperiods = [["2021-07-01", ""]]'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="until_beside_periods",
        ),
        pytest.param(
            row(f"{X_SHORT}\nsince = 5"),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="since_not_a_string",
        ),
        pytest.param(
            row(f'{X_SHORT}\nuntil = "FY2026"'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="date_that_is_none",
        ),
        pytest.param(
            row(f'{X_SHORT}\nsince = ""'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="since_empty",
        ),
        pytest.param(
            row(f'{X_SHORT}\nuntil = ""'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="until_empty",
        ),
        pytest.param(
            row(f'{X_SHORT}\nsince = "2025-07-01"\nuntil = "2025-06-30"'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="span_that_ends_before_it_starts",
        ),
    ],
)
def test_load_row_schema_refuses_a_short_form_that_breaks_a_rule(
    text: str, expected: list[tuple[str, str]]
) -> None:
    assert codes(load_row_schema(TABLE, text)) == expected


def test_an_entity_row_with_labels_is_refused() -> None:
    text = row(f'{POLICE_ROW}\nlabels = ["Police"]')
    assert codes(load_row_schema(TABLE, text)) == [
        ("rowschema_entity_with_labels", f"{TABLE}:row 1")
    ]


def edition_label(label: str, editions: str) -> str:
    return f'\n[[row.edition_labels]]\nlabel = "{label}"\neditions = {editions}'


def test_load_row_schema_reads_the_edition_labels_of_a_table_line() -> None:
    both = f'["{FY2026_Q1}", "{"4" * 64}"]'
    text = row(X_SHORT + edition_label("Y", f'["{FY2026_Q1}"]') + edition_label("Z", both))
    (x,) = source(text).rows
    assert x == RowSource(
        X,
        RowKind.ITEM,
        SchemaLabels(
            ("X",),
            (
                EditionLabel("Y", (FY2026_Q1,)),
                EditionLabel("Z", (FY2026_Q1, Sha256("4" * 64))),
            ),
        ),
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(
            row(POLICE_ROW + edition_label("Pollce", f'["{FY2026_Q1}"]')),
            [("rowschema_entity_with_labels", f"{TABLE}:row 1")],
            id="on_an_entity_row",
        ),
        pytest.param(
            row(X_SHORT + edition_label("Y", "[]")),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="naming_no_file",
        ),
        pytest.param(
            row(X_SHORT + edition_label("Y", '["FY2026 Q1"]')),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="edition_not_a_sha",
        ),
        pytest.param(
            row(X_SHORT + edition_label("Y", f'["{FY2026_Q1}"]') + "\nyears = [2026]"),
            [("rowschema_unknown_field", f"{TABLE}:row 1")],
            id="unknown_field",
        ),
        pytest.param(
            row(X_SHORT + '\n[[row.edition_labels]]\nlabel = "Y"'),
            [("rowschema_missing_field", f"{TABLE}:row 1")],
            id="no_editions",
        ),
    ],
)
def test_load_row_schema_refuses_an_edition_label_that_breaks_a_rule(
    text: str, expected: list[tuple[str, str]]
) -> None:
    assert codes(load_row_schema(TABLE, text)) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("[[row]\n", [("rowschema_not_toml", TABLE)], id="not_toml"),
        pytest.param(
            'table = "qcmr_obligations"\n', [("rowschema_wrong_table", TABLE)], id="other_table"
        ),
        pytest.param("", [("rowschema_missing_field", TABLE)], id="no_table"),
        pytest.param(
            'table = "qcmr_positions"\nrows = []\n',
            [("rowschema_unknown_field", TABLE)],
            id="unknown_key",
        ),
        pytest.param(
            'table = "qcmr_positions"\nroot = "total_all_funds"\n',
            [("rowschema_bad_value", TABLE)],
            id="root_not_a_key",
        ),
        pytest.param(
            'table = "qcmr_positions"\nrow = "line=total"\n',
            [("rowschema_wrong_type", TABLE)],
            id="rows_not_an_array",
        ),
        pytest.param(
            row('key = "dept=phl_dept_police"\nkind = "item"'),
            [("rowschema_missing_field", f"{TABLE}:row 1")],
            id="no_entity_and_no_labels",
        ),
        pytest.param(
            row('key = "line=total"\nkind = "total"\nlabels = ["TOTAL"]\nforms = ["{name}"]'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="forms_without_an_entity",
        ),
        pytest.param(
            row(f'{POLICE_ROW}\nforms = ["Total"]'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="form_without_the_name",
        ),
        pytest.param(
            row(POLICE_ROW + '\nforms = ["{name} {year}"]'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="form_with_another_field",
        ),
        pytest.param(
            row('key = "dept=police"\nkind = "department"\nlabels = ["Police"]'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="kind_not_a_member",
        ),
        pytest.param(
            row('key = "dept"\nkind = "item"\nlabels = ["Police"]'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="key_with_no_part",
        ),
        pytest.param(
            row(f'{X_ROW}\nperiods = [["2025-07-01"]]'),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="period_with_one_end",
        ),
        pytest.param(
            row(f'{X_ROW}\nperiods = [["2025-07-01", "FY26"]]'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="period_end_not_a_date",
        ),
        pytest.param(
            row(f'{X_ROW}\nperiods = [["2025-07-01", "2025-06-30"]]'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="period_that_ends_before_it_starts",
        ),
        pytest.param(
            row(f'{X_ROW}\nabsent_editions = ["FY2026 Q1"]'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="absent_edition_not_a_sha",
        ),
        pytest.param(
            row(f'{X_ROW}\nfollows = "line=total"'),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="follows_on_a_row_with_a_label",
        ),
        pytest.param(
            row(
                'key = "dept=phl_dept_law"\nkind = "item"\nentity = "phl_dept_law"\n'
                'follows = "line=total"'
            ),
            [("rowschema_bad_value", f"{TABLE}:row 1")],
            id="follows_on_an_entity_row",
        ),
        pytest.param(
            row('key = "line=x"\nkind = "item"\nlabel = "X"'),
            [("rowschema_unknown_field", f"{TABLE}:row 1")],
            id="unknown_field",
        ),
        pytest.param(
            row(X_ROW) + '\n[[row]]\nkey = "line=x"\nkind = "item"\nlabels = ["Y"]\n',
            [("rowschema_duplicate_key", f"{TABLE}:line=x")],
            id="one_key_twice",
        ),
        pytest.param("table = 5\n", [("rowschema_wrong_type", TABLE)], id="table_not_a_string"),
        pytest.param(
            row('key = 5\nkind = "item"\nlabels = ["X"]'),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="key_not_a_string",
        ),
        pytest.param(
            row('key = "dept=x"\nkind = "item"\nentity = 5'),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="entity_not_a_string",
        ),
        pytest.param(
            row('key = "line=x"\nkind = 5\nlabels = ["X"]'),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="kind_not_a_string",
        ),
        pytest.param(
            row(f"{X_ROW}\nabsent_editions = [5]"),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="sha_not_a_string",
        ),
        pytest.param(
            row('key = "line=x"\nkind = "item"\nlabels = [1]'),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="labels_items_not_strings",
        ),
        pytest.param(
            row(f"{POLICE_ROW}\nforms = [1]"),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="forms_items_not_strings",
        ),
        pytest.param(
            f'table = "{TABLE}"\ndrop = [1]\n',
            [("rowschema_wrong_type", TABLE)],
            id="drop_items_not_strings",
        ),
        pytest.param("table = true\n", [("rowschema_wrong_type", TABLE)], id="table_is_a_bool"),
        pytest.param(
            row('key = "line=x"\nkind = true\nlabels = ["X"]'),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="kind_is_a_bool",
        ),
        pytest.param(
            row(f"{X_ROW}\nunit = true"),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="unit_is_a_bool",
        ),
        pytest.param(
            row(f"{X_ROW}\nunit = 5"),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="unit_is_an_int",
        ),
        pytest.param(
            row(f"{X_ROW}\nperiods = [[2025-07-01, 2026-06-30]]"),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="period_of_toml_dates",
        ),
        pytest.param(
            row(f'{X_ROW}\nperiods = [["2025-07-01", "", ""]]'),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="period_with_three_ends",
        ),
        pytest.param(
            f'table = "{TABLE}"\nrow = [5]\n',
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="row_not_a_table",
        ),
        pytest.param(
            row('key = "line=x"\nkind = 5\nlabels = ["X"]\nlabel = "X"'),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="two_problems_in_one_row",
        ),
        pytest.param(
            'table = "qcmr_obligations"\nrows = []\n',
            [("rowschema_wrong_table", TABLE)],
            id="wrong_table_and_unknown_key",
        ),
        pytest.param(
            row('key = 5\nkind = "item"\nlabels = ["X"]').replace(TABLE, "qcmr_obligations"),
            [("rowschema_wrong_table", TABLE)],
            id="wrong_table_and_bad_row",
        ),
        pytest.param(
            row(X_ROW) + f'\n[[row]]\n{X_ROW}\n\n[[row]]\nkey = 5\nkind = "item"\nlabels = ["Z"]\n',
            [
                ("rowschema_wrong_type", f"{TABLE}:row 3"),
                ("rowschema_duplicate_key", f"{TABLE}:line=x"),
            ],
            id="bad_row_beside_a_duplicate_key",
        ),
        pytest.param(
            row("key = 5"),
            [("rowschema_wrong_type", f"{TABLE}:row 1")],
            id="row_with_a_key_alone",
        ),
        pytest.param(
            row('key = 5\nkind = "item"\nlabels = ["X"]')
            + '\n[[row]]\nkey = "line=y"\nkind = "nope"\nlabels = []\n',
            [
                ("rowschema_wrong_type", f"{TABLE}:row 1"),
                ("rowschema_bad_value", f"{TABLE}:row 2"),
            ],
            id="two_bad_rows",
        ),
    ],
)
def test_load_row_schema_refuses_text_that_breaks_a_rule(
    text: str, expected: list[tuple[str, str]]
) -> None:
    assert codes(load_row_schema(TABLE, text)) == expected


def test_an_integer_too_long_to_read_is_refused() -> None:
    text = f'table = "{TABLE}"\nroot = {"1" * 4500}\n'
    assert codes(load_row_schema(TABLE, text)) == [("rowschema_bad_value", TABLE)]


def test_an_array_nested_too_deep_to_read_is_refused() -> None:
    text = f'table = "{TABLE}"\nx = {"[" * 2000}{"]" * 2000}\n'
    assert codes(load_row_schema(TABLE, text)) == [("rowschema_bad_value", TABLE)]


def test_a_pydantic_error_the_map_does_not_name_is_a_wrong_type() -> None:
    details = InitErrorDetails(type="bool_type", loc=("unit",), input=5)
    error = ValidationError.from_exception_data("row", [details])
    found = finding("rowschema", f"{TABLE}:row 1", error)
    assert (found.code, found.subject) == ("rowschema_wrong_type", f"{TABLE}:row 1")
