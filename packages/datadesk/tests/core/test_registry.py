import pytest

from checkedtables.refs import Sha256
from datadesk.core.registry.model import (
    Alias,
    Dated,
    Entity,
    EntityKind,
    LookupScope,
    Registry,
    Relation,
    RelationKind,
    Residual,
)
from datadesk.core.registry.resolve import labels_for

FY2022_Q1 = Sha256("7c4a2e5abb00a5084cdb24fb35325cd1f2cdee42cfd9b30cf7c62c46c2f22918")
FY2022_Q2 = Sha256("1" * 64)
REGISTRY = Registry(
    entities=(
        Entity(
            "phl_dept_fleet_management",
            EntityKind.DEPARTMENT,
            (Dated("Fleet Services", 2022, None),),
        ),
        Entity(
            "phl_dept_office_of_arts_and_culture",
            EntityKind.DEPARTMENT,
            (
                Dated("Office of Arts and Culture", None, 2025),
                Dated("Creative Philadelphia", 2026, None),
            ),
        ),
        Entity(
            "phl_dept_streets",
            EntityKind.DEPARTMENT,
            (Dated("Streets", None, None),),
            codes=(Dated("13", 2008, 2013),),
        ),
        Entity(
            "phl_group_streets_sanitation",
            EntityKind.GROUP,
            (),
            members=("phl_dept_streets", "phl_dept_streets_sanitation"),
        ),
        Entity(
            "phl_fund_other",
            EntityKind.FUND,
            (Dated("Other", None, None),),
            residual=Residual.YES,
        ),
    ),
    relations=(
        Relation(
            RelationKind.REPORTED_UNDER,
            "phl_dept_aviation",
            "phl_dept_commerce",
            2022,
            2023,
            None,
            "FY2024 P-1 footnote",
        ),
    ),
    aliases=(
        Alias(
            "phl_dept_fleet_management",
            "Fleet Management",
            ("qcmr_positions",),
            None,
            None,
            (FY2022_Q1,),
        ),
        Alias("phl_group_streets_sanitation", "Streets", ("qcmr_positions",), 2022, 2025),
    ),
)


def scope(fiscal_year: int, edition: Sha256 = FY2022_Q2, table: str = "qcmr_positions"):
    return LookupScope(table, fiscal_year, edition)


def test_a_name_outside_its_fiscal_years_gives_no_label() -> None:
    arts = "phl_dept_office_of_arts_and_culture"
    assert labels_for(REGISTRY, arts, scope(2025)) == ("Office of Arts and Culture",)
    assert labels_for(REGISTRY, arts, scope(2026)) == ("Creative Philadelphia",)
    assert labels_for(REGISTRY, "phl_dept_fleet_management", scope(2021)) == ()
    assert labels_for(REGISTRY, "phl_dept_streets", scope(1990)) == ("Streets",)


def test_an_alias_holds_only_in_its_editions() -> None:
    fleet = "phl_dept_fleet_management"
    assert labels_for(REGISTRY, fleet, scope(2022, FY2022_Q1)) == (
        "Fleet Services",
        "Fleet Management",
    )
    assert labels_for(REGISTRY, fleet, scope(2022, FY2022_Q2)) == ("Fleet Services",)


def test_an_alias_holds_only_in_its_tables_and_its_years() -> None:
    group = "phl_group_streets_sanitation"
    assert labels_for(REGISTRY, group, scope(2022)) == ("Streets",)
    assert labels_for(REGISTRY, group, scope(2025)) == ("Streets",)
    assert labels_for(REGISTRY, group, scope(2021)) == ()
    assert labels_for(REGISTRY, group, scope(2026)) == ()
    assert labels_for(REGISTRY, group, scope(2025, table="qcmr_obligations")) == ()
    fleet = scope(2022, FY2022_Q1, table="qcmr_obligations")
    assert labels_for(REGISTRY, "phl_dept_fleet_management", fleet) == ("Fleet Services",)


def test_an_entity_the_registry_lacks_has_no_label() -> None:
    assert labels_for(REGISTRY, "phl_dept_aviation", scope(2024)) == ()


def test_an_alias_needs_a_table() -> None:
    with pytest.raises(ValueError, match="Streets"):
        Alias("phl_group_streets_sanitation", "Streets", (), None, None)


def test_a_name_that_names_its_tables_holds_in_those_tables_alone() -> None:
    centers = "phl_dept_neighborhood_community_action_centers"
    printed = "Mayor's Office-Neighborhood Community Action Centers"
    registry = Registry(
        entities=(
            Entity(
                centers,
                EntityKind.DEPARTMENT,
                (Dated(printed, None, None, ("qcmr_obligations",)),),
            ),
        ),
        relations=(),
        aliases=(
            Alias(
                centers,
                "Mayor's Office-Neighborhood Comm. Act. Ctrs.",
                ("qcmr_positions",),
                None,
                None,
            ),
        ),
    )
    assert labels_for(registry, centers, scope(2026, table="qcmr_obligations")) == (printed,)
    assert labels_for(registry, centers, scope(2026)) == (
        "Mayor's Office-Neighborhood Comm. Act. Ctrs.",
    )
    assert labels_for(registry, centers, scope(2026, table="bib_history")) == ()
    assert labels_for(REGISTRY, "phl_dept_streets", scope(2026, table="bib_history")) == (
        "Streets",
    )
