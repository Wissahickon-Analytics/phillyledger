import pytest

from checkedtables.labels import Label
from checkedtables.refs import Sha256
from checkedtables.text import normalize_label, squash
from datadesk.core.registry.model import (
    Alias,
    Ambiguous,
    Dated,
    Entity,
    EntityKind,
    LookupScope,
    MatchedBy,
    Registry,
    Resolved,
    Unknown,
)
from datadesk.core.registry.resolve import normalize_printed_code, resolve, resolve_fund

BOOK = Sha256("a" * 64)
OTHER = Sha256("b" * 64)
DEPARTMENT = EntityKind.DEPARTMENT
REGISTRY = Registry(
    entities=(
        Entity("phl_dept_board_of_ethics", DEPARTMENT, (Dated("Board of Ethics", None, None),)),
        Entity(
            "phl_dept_l_and_i_board_of_l_and_i_review",
            DEPARTMENT,
            (Dated("Board of L & I Review", None, None),),
        ),
        Entity("phl_dept_art_museum", DEPARTMENT, (Dated("Art Museum", None, None),)),
        Entity("phl_dept_artmuseum", DEPARTMENT, (Dated("Artmuseum", None, None),)),
        Entity(
            "phl_dept_streets",
            DEPARTMENT,
            (Dated("Streets", None, 2013), Dated("Streets", 2026, None)),
        ),
        Entity(
            "phl_group_streets_sanitation",
            EntityKind.GROUP,
            (),
            members=("phl_dept_streets", "phl_dept_streets_sanitation"),
        ),
        Entity("phl_class_debt_service", EntityKind.CLASS, (Dated("Debt Service", None, None),)),
        Entity("phl_dept_commerce", DEPARTMENT, (Dated("Commerce", 2024, None),)),
        Entity("phl_dept_city_council", DEPARTMENT, (Dated("City Council", None, None),)),
    ),
    relations=(),
    aliases=(
        Alias("phl_group_streets_sanitation", "Streets", ("bib_history",), 2018, 2025),
        Alias("phl_dept_commerce", "Commerce", ("bib_history",), 2010, 2023),
        Alias("phl_dept_city_council", "Commerce", ("bib_history",), 2020, 2020),
        Alias("phl_dept_board_of_ethics", "Bd. of Ethics", ("bib_history",), None, None, (BOOK,)),
        Alias("phl_dept_board_of_ethics", "Board of Ethics", ("bib_history",), None, None),
    ),
)


def label(text: str) -> Label:
    norm = normalize_label(text)
    return Label(text, text, norm, squash(norm), (), None)


def found(
    text: str,
    year: int = 2027,
    kind: EntityKind = DEPARTMENT,
    table: str = "bib_history",
    edition: Sha256 = OTHER,
):
    return resolve(REGISTRY, kind, label(text), LookupScope(table, year, edition))


def test_resolve_gives_each_result_of_its_rule() -> None:
    review = "phl_dept_l_and_i_board_of_l_and_i_review"
    assert found("Board of Ethics") == Resolved("phl_dept_board_of_ethics", MatchedBy.NAME)
    assert found("Board of L.&I. Review") == Resolved(review, MatchedBy.NAME)
    assert found("Board of Eth ics") == Resolved("phl_dept_board_of_ethics", MatchedBy.NAME)
    assert found("Art Museum") == Resolved("phl_dept_art_museum", MatchedBy.NAME)
    assert found("Art Mu seum") == Ambiguous(
        "Art Mu seum", ("phl_dept_art_museum", "phl_dept_artmuseum")
    )
    assert found("Board of Ethics Office") == Unknown("Board of Ethics Office")
    assert found("Board of") == Unknown("Board of")
    assert found("Streets", 2010) == Resolved("phl_dept_streets", MatchedBy.NAME)
    assert found("Streets", 2020) == Resolved("phl_group_streets_sanitation", MatchedBy.ALIAS)
    assert found("Streets", 2020, table="qcmr_obligations") == Unknown("Streets")
    assert found("Streets", 2014) == Unknown("Streets")
    assert found("Debt Service") == Unknown("Debt Service")
    assert found("Debt Service", kind=EntityKind.CLASS) == Resolved(
        "phl_class_debt_service", MatchedBy.NAME
    )
    assert found("Commerce", 2016) == Resolved("phl_dept_commerce", MatchedBy.ALIAS)
    assert found("Commerce", 2024) == Resolved("phl_dept_commerce", MatchedBy.NAME)
    assert found("Commerce", 2020) == Ambiguous(
        "Commerce", ("phl_dept_city_council", "phl_dept_commerce")
    )
    assert found("Bd. of Ethics", edition=BOOK) == Resolved(
        "phl_dept_board_of_ethics", MatchedBy.ALIAS
    )
    assert found("Bd. of Ethics") == Unknown("Bd. of Ethics")


FUND = EntityKind.FUND
FUNDS = Registry(
    entities=(
        Entity(
            "phl_fund_general", FUND, (Dated("General", None, None),), (Dated("01", None, None),)
        ),
        Entity("phl_fund_water", FUND, (Dated("Water", None, None),), (Dated("02", None, None),)),
        Entity(
            "phl_fund_budget_stabilization",
            FUND,
            (Dated("Budget Stabilization", None, None),),
            (Dated("15", None, 2020), Dated("011", 2020, None)),
        ),
        Entity(
            "phl_fund_demolition",
            FUND,
            (Dated("Philadelphia County Demolition", None, None),),
            (Dated("15", 2023, None),),
        ),
        Entity(
            "phl_dept_water", DEPARTMENT, (Dated("Water", None, None),), (Dated("28", None, None),)
        ),
    ),
    relations=(),
    aliases=(),
)


@pytest.mark.parametrize(
    ("printed", "code"),
    [("010", "01"), ("150", "15"), ("02-150", "15"), ("011", "011"), ("01-011", "011")],
)
def test_the_printed_spellings_of_a_code_are_one_code(printed: str, code: str) -> None:
    assert normalize_printed_code(printed) == code


def test_a_fund_banner_is_the_fund_of_its_name() -> None:
    demolition = Resolved("phl_fund_demolition", MatchedBy.NAME)
    assert resolve_fund(FUNDS, "Water", "020", 2009) == Resolved("phl_fund_water", MatchedBy.NAME)
    assert resolve_fund(FUNDS, "WATER", None, 2009) == Resolved("phl_fund_water", MatchedBy.NAME)
    assert resolve_fund(FUNDS, "Philadelphia County Demolition", "02-150", 2024) == demolition
    assert resolve_fund(FUNDS, "Parks", "160", 2013) == Unknown("Parks")
    assert resolve_fund(FUNDS, "Parks", None, 2013) == Unknown("Parks")


def test_a_banner_whose_code_is_of_another_fund_keeps_its_name_and_says_so() -> None:
    water = resolve_fund(FUNDS, "Water", "010", 2009)
    assert water == Resolved(
        "phl_fund_water",
        MatchedBy.NAME,
        "'Water' prints the code '010', which is of phl_fund_general",
    )
    none = resolve_fund(FUNDS, "Water", "160", 2009)
    assert none == Resolved(
        "phl_fund_water", MatchedBy.NAME, "'Water' prints the code '160', which is of no fund"
    )


def test_a_code_names_its_fund_only_in_its_years() -> None:
    old = Resolved("phl_fund_budget_stabilization", MatchedBy.CODE)
    new = Resolved("phl_fund_demolition", MatchedBy.CODE)
    assert resolve_fund(FUNDS, "Bud. Stab.", "150", 2020) == old
    assert resolve_fund(FUNDS, "Bud. Stab.", "01-011", 2021) == old
    assert resolve_fund(FUNDS, "Demolition", "150", 2023) == new
    assert resolve_fund(FUNDS, "Demolition", "150", 2021) == Unknown("Demolition")
