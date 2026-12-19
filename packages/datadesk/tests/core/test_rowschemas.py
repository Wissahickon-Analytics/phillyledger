from dataclasses import replace
from datetime import date

import pytest

from checkedtables.refs import Sha256
from checkedtables.rows import RowDef, RowSchema
from checkedtables.table import RowKey, RowKind
from datadesk.core.domain import DocumentVersion, EditionKey, Period
from datadesk.core.registry.model import Alias, Dated, Entity, EntityKind, Registry
from datadesk.core.rowschemas import (
    EditionLabel,
    RegistryLabels,
    RowSchemaSource,
    RowSource,
    SchemaLabels,
    schema_for,
)

TABLE = "qcmr_positions"
FY2025_Q4 = Sha256("2" * 64)
FY2026_Q1 = Sha256("3" * 64)
REGISTRY = Registry(
    entities=(
        Entity("phl_dept_police", EntityKind.DEPARTMENT, (Dated("Police", None, None),)),
        Entity("phl_dept_streets", EntityKind.DEPARTMENT, (Dated("Streets", None, None),)),
        Entity(
            "phl_group_streets_sanitation",
            EntityKind.GROUP,
            (),
            members=("phl_dept_streets", "phl_dept_streets_sanitation"),
        ),
    ),
    relations=(),
    aliases=(Alias("phl_group_streets_sanitation", "Streets", (TABLE,), 2022, 2025),),
)
POLICE = RowKey.of(dept="phl_dept_police")
CIVILIAN = RowKey.of(breakdown="civilian", dept="phl_dept_police")
GROUP = RowKey.of(group="streets_with_sanitation")
STREETS = RowKey.of(dept="phl_dept_streets")
TOTAL = RowKey.of(line="total_all_funds")
SOURCE = RowSchemaSource(
    table=TABLE,
    root=TOTAL,
    drop=("^NOTE:",),
    rows=(
        RowSource(POLICE, RowKind.SUBTOTAL, RegistryLabels("phl_dept_police", ("{name} - Total",))),
        RowSource(
            CIVILIAN,
            RowKind.BREAKDOWN,
            SchemaLabels(("Civilian",)),
            parent=POLICE,
            within=POLICE,
        ),
        RowSource(
            GROUP,
            RowKind.ITEM,
            RegistryLabels("phl_group_streets_sanitation", ("{name}",)),
            periods=(Period(date(2021, 7, 1), date(2025, 6, 30)),),
        ),
        RowSource(
            STREETS,
            RowKind.ITEM,
            RegistryLabels("phl_dept_streets", ("{name}",)),
            periods=(Period(date(2025, 7, 1), date.max),),
        ),
        RowSource(TOTAL, RowKind.TOTAL, SchemaLabels(("TOTAL ALL FUNDS",))),
    ),
)


def version(end: date, sha: Sha256) -> DocumentVersion:
    start = date(end.year, end.month - 2, 1)
    return DocumentVersion(
        sha256=sha,
        edition=EditionKey("qcmr", Period(start, end)),
        listed_at="20251101000000",
        urls=(),
        title="Quarterly City Managers Report",
        printed_period=Period(start, end),
        supersedes=None,
    )


def test_forms_build_the_parent_label_from_the_registry_name() -> None:
    schema = schema_for(SOURCE, version(date(2025, 6, 30), FY2025_Q4), REGISTRY)
    (police,) = [found for found in schema.rows if found.key == POLICE]
    assert police == RowDef(POLICE, RowKind.SUBTOTAL, ("Police - Total",), entity="phl_dept_police")


def test_schema_for_narrows_the_rows_to_one_edition() -> None:
    assert schema_for(SOURCE, version(date(2025, 6, 30), FY2025_Q4), REGISTRY) == RowSchema(
        table=TABLE,
        rows=(
            RowDef(POLICE, RowKind.SUBTOTAL, ("Police - Total",), entity="phl_dept_police"),
            RowDef(CIVILIAN, RowKind.BREAKDOWN, ("Civilian",), parent=POLICE, within=POLICE),
            RowDef(GROUP, RowKind.ITEM, ("Streets",), entity="phl_group_streets_sanitation"),
            RowDef(TOTAL, RowKind.TOTAL, ("TOTAL ALL FUNDS",)),
        ),
        root=TOTAL,
        drop=("^NOTE:",),
    )


def test_a_row_outside_its_periods_leaves_the_schema() -> None:
    def keys(end: date, sha: Sha256) -> list[RowKey]:
        return [found.key for found in schema_for(SOURCE, version(end, sha), REGISTRY).rows]

    assert keys(date(2025, 6, 30), FY2025_Q4) == [POLICE, CIVILIAN, GROUP, TOTAL]
    assert keys(date(2025, 9, 30), FY2026_Q1) == [POLICE, CIVILIAN, STREETS, TOTAL]
    assert keys(date(2021, 6, 30), FY2025_Q4) == [POLICE, CIVILIAN, TOTAL]
    assert keys(date(2099, 6, 30), FY2025_Q4) == [POLICE, CIVILIAN, STREETS, TOTAL]


def test_a_row_leaves_the_schema_of_an_edition_it_names_absent() -> None:
    rows = tuple(
        replace(row, absent_editions=(FY2026_Q1,)) if row.key == CIVILIAN else row
        for row in SOURCE.rows
    )
    source = replace(SOURCE, rows=rows)
    absent = schema_for(source, version(date(2025, 9, 30), FY2026_Q1), REGISTRY)
    present = schema_for(source, version(date(2025, 9, 30), FY2025_Q4), REGISTRY)
    assert CIVILIAN not in [found.key for found in absent.rows]
    assert CIVILIAN in [found.key for found in present.rows]


def test_an_entity_with_no_label_in_the_edition_gives_a_row_with_no_label() -> None:
    schema = schema_for(SOURCE, version(date(2026, 6, 30), FY2026_Q1), Registry((), (), ()))
    assert [found.labels for found in schema.rows] == [(), ("Civilian",), (), ("TOTAL ALL FUNDS",)]


def test_an_edition_label_joins_the_labels_of_the_files_it_names_alone() -> None:
    misread = SchemaLabels(("Civilian",), (EditionLabel("Civllian", (FY2026_Q1,)),))
    rows = tuple(
        replace(row, labels=misread) if row.key == CIVILIAN else row for row in SOURCE.rows
    )
    source = replace(SOURCE, rows=rows)

    def labels(sha: Sha256) -> tuple[str, ...]:
        schema = schema_for(source, version(date(2025, 9, 30), sha), REGISTRY)
        (civilian,) = [found for found in schema.rows if found.key == CIVILIAN]
        return civilian.labels

    assert labels(FY2026_Q1) == ("Civilian", "Civllian")
    assert labels(FY2025_Q4) == ("Civilian",)


def test_an_edition_label_names_at_least_one_file() -> None:
    with pytest.raises(ValueError, match="names no file"):
        EditionLabel("Civllian", ())
