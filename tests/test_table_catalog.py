import re
from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache
from itertools import combinations
from typing import assert_never

import pytest
from tests.test_registry_data import registry, versions

from checkedtables.checks.dsl import (
    EXACT,
    CellsEqual,
    Check,
    CheckSet,
    ChildrenSum,
    ColumnRef,
    ColumnSum,
    FirstPresent,
    Kinds,
    Ratio,
    RowDifference,
    RowSum,
)
from checkedtables.columns import Era
from checkedtables.kinds import Presence, ValueKind
from checkedtables.table import RowKey, RowKind, TableId
from datadesk.core.domain import DocumentVersion, Period
from datadesk.core.measures import (
    Basis,
    Derived,
    Meaning,
    MeasureSet,
    MeasureSpec,
    NotPublished,
    RowMeasure,
    Scope,
    Stated,
    dated_as,
    description,
    scope_for,
    subject_of,
)
from datadesk.core.records import EditionNote, NoteKind
from datadesk.core.registry.model import EntityKind
from datadesk.core.tables.catalog import TABLES, TableEntry, entry
from datadesk.core.vocab import ALL, DIM_VALUES, Dim, How, Kind, Version, Window

# Design section 5.1, in the order the page prints them.
POSITIONS = (
    "prior_general",
    "prior_other",
    "prior_total",
    "adopted_general",
    "adopted_other",
    "adopted_total",
    "actual_general",
    "actual_other",
    "actual_total",
    "over_under",
)
MEASURED = frozenset({ValueKind.MONEY, ValueKind.COUNT, ValueKind.PERCENT})
PERCENT_HOWS = frozenset({How.PERCENT_CHANGE, How.RATIO, How.SHARE, How.ANNUAL_GROWTH})
GENERAL = ((Dim.FUND, "phl_fund_general"),)
OTHER = ((Dim.FUND, "phl_fund_other"),)
EVERY_FUND = ((Dim.FUND, ALL),)
ANY_ROW = RowKey.of(row="any")
UNDATED = "over_under reads columns of more than one period and names none to date it"


@cache
def fund_ids() -> frozenset[str]:
    return frozenset(item.id for item in registry().entities if item.kind is EntityKind.FUND)


def edition_versions(table: TableEntry, era: Era) -> tuple[DocumentVersion, ...]:
    first, last = era.expected
    return tuple(
        version
        for version in versions().values()
        if version.edition.series == table.series
        and first <= version.edition.period.end <= (last or date.max)
    )


def cutoff(version: DocumentVersion, table: str, months: int) -> EditionNote:
    end = version.edition.period.end
    year, month = divmod(end.year * 12 + end.month - 1 + months, 12)
    value = f"{year:04d}-{month + 1:02d}"
    return EditionNote(
        "cutoff", NoteKind.CUTOFF, version.sha256, table, 1, "", value, "a run's scope"
    )


def scopes(table: TableEntry, era: Era) -> Iterator[Scope]:
    every = frozenset(column.name for column in era.columns)
    optional = [column.name for column in era.columns if column.presence is Presence.OPTIONAL]
    printed_sets = (every, *(every - {name} for name in optional))
    for version in edition_versions(table, era):
        for notes in ((), (cutoff(version, table.name, -1),), (cutoff(version, table.name, 1),)):
            for printed in printed_sets:
                yield scope_for(version, TableId(table.name), printed, notes)[0]


def scope_of(table: TableEntry, end: str) -> Scope:
    version = versions()[f"{table.series}:{end}:none"]
    (era,) = table.eras
    return scope_for(version, TableId(table.name), frozenset(c.name for c in era.columns), ())[0]


def regex_problems(era: Era) -> Iterator[str]:
    columns = [(f"{era.name}.{c.name}", c.caption, c.group) for c in era.columns]
    patterns = [
        *((f"{era.name} signature", p) for p in era.signature),
        *((f"{era.name} excludes", p) for p in era.excludes),
        *((f"{name} caption", caption) for name, caption, _ in columns),
        *((f"{name} group", group) for name, _, group in columns if group is not None),
    ]
    for where, pattern in patterns:
        try:
            re.compile(pattern)
        except re.error as error:
            yield f"{where} {pattern!r} does not compile: {error}"
    for column in era.columns:
        if column.fmt.decimals is not None and column.fmt.decimals < 0:
            yield f"{era.name}.{column.name} prints {column.fmt.decimals} decimals"


def dims_of(meaning: Meaning) -> tuple[tuple[Dim, str], ...]:
    match meaning:
        case Stated() | Derived():
            return meaning.dims
        case NotPublished():
            return ()


def met_rows(measures: MeasureSet) -> Iterator[RowKey]:
    yield ANY_ROW
    for size in range(1, len(measures.rows) + 1):
        for overrides in combinations(measures.rows, size):
            parts = {part for override in overrides for part in override.match}
            if len({name for name, _ in parts}) == len(parts):
                yield RowKey(tuple(sorted(parts)))


def dating_problems(era: Era, measures: MeasureSet, column: str) -> Iterator[str]:
    for row in met_rows(measures):
        try:
            dated_as(measures, row, column)
        except (KeyError, ValueError) as error:
            yield f"{era.name}: {column} is not dated on the row {row}: {error}"


def measure_problems(era: Era, measures: MeasureSet, funds: frozenset[str]) -> Iterator[str]:
    names = [column.name for column in era.columns if column.kind in MEASURED]
    described = [spec.column for spec in measures.columns]
    if described != names:
        yield f"{era.name}: the measures describe {described}, not the columns {names}"
    published = {s.column: s for s in measures.columns if not isinstance(s.meaning, NotPublished)}
    first_of: dict[tuple[object, ...], str] = {}
    for spec in published.values():
        key = description(spec.meaning)
        if key in first_of:
            yield f"{era.name}: {first_of[key]} and {spec.column} have one description"
        first_of.setdefault(key, spec.column)
    for spec in published.values():
        if isinstance(spec.meaning, Derived):
            missing = [operand for operand in spec.meaning.of if operand not in published]
            for operand in missing:
                yield f"{era.name}: {spec.column} reads {operand}, which is no published column"
            if not missing:
                yield from dating_problems(era, measures, spec.column)
            if spec.meaning.how in PERCENT_HOWS and spec.unit != "percent":
                yield f"{era.name}: {spec.column} is a {spec.meaning.how} in {spec.unit}"
    for spec in (*measures.columns, *(row.spec for row in measures.rows)):
        for dim, value in dims_of(spec.meaning):
            if dim is Dim.FUND and value != ALL and value not in funds:
                yield f"{era.name}: {spec.column} names the fund {value}, which the registry lacks"
            if dim is not Dim.FUND and value not in DIM_VALUES[dim]:
                yield f"{era.name}: {spec.column} names the {dim} {value}, which is no value of it"
    for index, row in enumerate(measures.rows):
        if row.column not in names:
            yield f"{era.name}: an override names {row.column}, which is no column"
        for other in measures.rows[index + 1 :]:
            parts = dict(other.match)
            agree = all(parts.get(name, value) == value for name, value in row.match)
            if other.column == row.column and agree:
                yield f"{era.name}: two overrides of {row.column} match one row"


def column_of(ref: ColumnRef, printed: frozenset[str]) -> str:
    match ref:
        case str():
            return ref
        case FirstPresent(columns=columns):
            return next((name for name in columns if name in printed), columns[-1])
        case _:
            assert_never(ref)


def operand_problems(
    era: Era, checks: CheckSet, measures: MeasureSet, scope: Scope
) -> Iterator[str]:
    derived = {s.column: s.meaning.of for s in measures.columns if isinstance(s.meaning, Derived)}
    for check in checks.checks:
        match check:
            case RowDifference():
                operands = (check.minuend, check.subtrahend)
            case Ratio():
                operands = (check.numerator, check.denominator)
            case RowSum() | ColumnSum() | ChildrenSum() | CellsEqual():
                continue
            case _:
                assert_never(check)
        result = column_of(check.result, scope.printed)
        named = tuple(column_of(operand, scope.printed) for operand in operands)
        if result in derived and named != derived[result]:
            yield (
                f"{era.name}: {check.id} reads {' and '.join(named)} for {result}, which derives "
                f"from {' and '.join(derived[result])}"
            )


def catalog_problems(table: TableEntry, funds: frozenset[str]) -> list[str]:
    problems = set()
    for era in table.eras:
        problems.update(regex_problems(era))
        for scope in scopes(table, era):
            measures = table.measures(era, scope)
            checks = table.checks_for(era.name, scope.edition.period)
            problems.update(measure_problems(era, measures, funds))
            problems.update(operand_problems(era, checks, measures, scope))
    return sorted(problems)


def positions_with(column: str, change: Callable[[MeasureSpec], MeasureSpec]) -> TableEntry:
    table = entry("qcmr_positions")

    def measures(era: Era, scope: Scope) -> MeasureSet:
        got = table.measures(era, scope)
        specs = tuple(change(spec) if spec.column == column else spec for spec in got.columns)
        return replace(got, columns=specs)

    return replace(table, measures=measures)


def positions_adding(check: Check) -> TableEntry:
    table = entry("qcmr_positions")

    def checks_for(era: str, period: Period) -> CheckSet:
        return table.checks_for(era, period).add(check)

    return replace(table, checks_for=checks_for)


def by_name(table: TableEntry, end: str) -> dict[str, MeasureSpec]:
    (era,) = table.eras
    return {spec.column: spec for spec in table.measures(era, scope_of(table, end)).columns}


def test_the_ten_positions_columns_have_ten_descriptions() -> None:
    table = entry("qcmr_positions")
    (era,) = table.eras
    seen = 0
    for scope in scopes(table, era):
        specs = table.measures(era, scope).columns
        assert [spec.column for spec in specs] == list(POSITIONS)
        assert [s.column for s in specs if isinstance(s.meaning, NotPublished)] == []
        assert len({description(spec.meaning) for spec in specs}) == len(POSITIONS)
        seen += 1
    assert seen == 3 * 76


def test_two_equal_descriptions_fail_the_catalog_rules() -> None:
    general = by_name(entry("qcmr_positions"), "2026-06-30")["adopted_general"]
    copy = positions_with("adopted_other", lambda spec: replace(spec, meaning=general.meaning))
    assert catalog_problems(copy, fund_ids()) == [
        "p1_ten_columns: adopted_general and adopted_other have one description"
    ]


def test_every_table_of_the_catalog_keeps_the_catalog_rules() -> None:
    assert [table.name for table in TABLES] == ["qcmr_positions", "bib_history"]
    for table in TABLES:
        assert catalog_problems(table, fund_ids()) == [], table.name


def test_two_columns_of_one_table_never_share_a_description() -> None:
    seen = set()
    for table in TABLES:
        for era in table.eras:
            for scope in scopes(table, era):
                specs = table.measures(era, scope).columns
                published = [s for s in specs if not isinstance(s.meaning, NotPublished)]
                described = {description(spec.meaning) for spec in published}
                assert len(described) == len(published), (table.name, era.name, scope.edition)
                seen.add((table.name, era.name))
    assert seen == {
        ("qcmr_positions", "p1_ten_columns"),
        ("bib_history", "five"),
        ("bib_history", "six"),
        ("bib_history", "seven"),
    }


def test_each_positions_column_means_what_the_page_prints_over_it() -> None:
    prior = Stated(Kind.ACTUAL, Window.FISCAL_YEAR, year=-1)
    adopted = Stated(Kind.BUDGET, Window.FISCAL_YEAR, version=Version.ADOPTED)
    actual = Stated(Kind.ACTUAL, Window.QUARTER)
    meanings: dict[str, Meaning] = {
        f"{group}_{fund}": replace(meaning, dims=dims)
        for group, meaning in (("prior", prior), ("adopted", adopted), ("actual", actual))
        for fund, dims in (("general", GENERAL), ("other", OTHER), ("total", EVERY_FUND))
    }
    meanings["over_under"] = Derived(
        How.DIFFERENCE, of=("adopted_total", "actual_total"), dated_by="actual_total"
    )
    expected = {
        name: MeasureSpec(name, meaning, "positions", Decimal(1), Basis.POINT)
        for name, meaning in meanings.items()
    }
    assert by_name(entry("qcmr_positions"), "2026-06-30") == expected


def test_a_positions_budget_with_no_version_and_an_actual_with_one_are_refused() -> None:
    specs = by_name(entry("qcmr_positions"), "2026-06-30")
    budget, actual = specs["adopted_general"].meaning, specs["actual_total"].meaning
    assert isinstance(budget, Stated) and isinstance(actual, Stated)
    with pytest.raises(ValueError, match="a budget column has a version"):
        replace(budget, version=Version.NONE)
    with pytest.raises(ValueError, match="only a budget column has one"):
        replace(actual, version=Version.ADOPTED)


def test_the_q4_fy2024_quarter_end_count_is_the_fy2025_q1_prior_year_count() -> None:
    table = entry("qcmr_positions")
    q4_fy2024, q1_fy2025 = by_name(table, "2024-06-30"), by_name(table, "2024-09-30")
    q2_fy2024 = by_name(table, "2023-12-31")
    for fund in ("general", "other", "total"):
        quarter_end = subject_of(q4_fy2024[f"actual_{fund}"], scope_of(table, "2024-06-30"))
        prior_year = subject_of(q1_fy2025[f"prior_{fund}"], scope_of(table, "2024-09-30"))
        mid_year = subject_of(q2_fy2024[f"actual_{fund}"], scope_of(table, "2023-12-31"))
        assert quarter_end is not None and quarter_end.end == date(2024, 6, 30)
        assert quarter_end == prior_year
        assert mid_year != prior_year


def test_the_fy2025_q1_budget_ends_june_30_2025_and_the_prior_year_june_30_2024() -> None:
    table = entry("qcmr_positions")
    scope = scope_of(table, "2024-09-30")
    ends: dict[str, date | None] = {}
    for name, spec in by_name(table, "2024-09-30").items():
        subject = subject_of(spec, scope)
        ends[name] = None if subject is None else subject.end
    assert ends == {
        **dict.fromkeys(("prior_general", "prior_other", "prior_total"), date(2024, 6, 30)),
        **dict.fromkeys(("adopted_general", "adopted_other", "adopted_total"), date(2025, 6, 30)),
        **dict.fromkeys(("actual_general", "actual_other", "actual_total"), date(2024, 9, 30)),
        "over_under": None,
    }


def test_an_operand_that_is_not_a_column_fails_the_catalog_rules() -> None:
    misread = Derived(How.DIFFERENCE, of=("adopted_total", "actual_totl"))
    copy = positions_with("over_under", lambda spec: replace(spec, meaning=misread))
    assert catalog_problems(copy, fund_ids()) == [
        "p1_ten_columns: over_under reads actual_totl, which is no published column",
        "p1_ten_columns: variance reads adopted_total and actual_total for over_under, which "
        "derives from adopted_total and actual_totl",
    ]


def test_a_check_whose_operands_are_not_its_columns_fails_the_catalog_rules() -> None:
    table = entry("qcmr_positions")
    misread = RowDifference(
        "variance", minuend="prior_total", subtrahend="actual_total", result="over_under"
    )

    def checks_for(era: str, period: Period) -> CheckSet:
        got = table.checks_for(era, period)
        return replace(got, checks=tuple(misread if c.id == "variance" else c for c in got.checks))

    assert catalog_problems(replace(table, checks_for=checks_for), fund_ids()) == [
        "p1_ten_columns: variance reads prior_total and actual_total for over_under, which "
        "derives from adopted_total and actual_total"
    ]


def test_a_ratio_whose_operands_are_not_its_columns_fails_the_catalog_rules() -> None:
    share = Ratio(
        "share", numerator="actual_total", denominator="adopted_total", result="over_under"
    )
    assert catalog_problems(positions_adding(share), fund_ids()) == [
        "p1_ten_columns: share reads actual_total and adopted_total for over_under, which "
        "derives from adopted_total and actual_total"
    ]


def test_a_first_present_operand_reads_the_first_column_the_scope_prints() -> None:
    minuend = FirstPresent(("prior_total", "adopted_total"))
    misread = RowDifference(
        "misread", minuend=minuend, subtrahend="actual_total", result="over_under"
    )
    assert catalog_problems(positions_adding(misread), fund_ids()) == [
        "p1_ten_columns: misread reads prior_total and actual_total for over_under, which "
        "derives from adopted_total and actual_total"
    ]


def test_the_catalog_rules_read_the_checks_of_each_era_and_period() -> None:
    table = entry("qcmr_positions")
    misread = RowDifference(
        "misread", minuend="prior_total", subtrahend="actual_total", result="over_under"
    )

    def checks_for(era: str, period: Period) -> CheckSet:
        got = table.checks_for(era, period)
        if (era, period.end) == ("p1_ten_columns", date(2024, 9, 30)):
            return got.add(misread)
        return got

    assert catalog_problems(replace(table, checks_for=checks_for), fund_ids()) == [
        "p1_ten_columns: misread reads prior_total and actual_total for over_under, which "
        "derives from adopted_total and actual_total"
    ]


def test_the_positions_checks_are_the_six_of_p1_in_every_era_and_edition() -> None:
    expected = CheckSet(
        "qcmr_positions",
        (
            RowSum(
                "fund_split_prior",
                total="prior_total",
                parts=("prior_general", "prior_other"),
                tolerance=EXACT,
            ),
            RowSum(
                "fund_split_adopted",
                total="adopted_total",
                parts=("adopted_general", "adopted_other"),
                tolerance=EXACT,
            ),
            RowSum(
                "fund_split_actual",
                total="actual_total",
                parts=("actual_general", "actual_other"),
                tolerance=EXACT,
            ),
            RowDifference(
                "variance",
                minuend="adopted_total",
                subtrahend="actual_total",
                result="over_under",
                tolerance=EXACT,
            ),
            ChildrenSum(
                "civilian_plus_uniform",
                parents=Kinds((RowKind.SUBTOTAL,)),
                columns=POSITIONS,
                tolerance=EXACT,
            ),
            ChildrenSum(
                "all_funds_total",
                parents=Kinds((RowKind.TOTAL,)),
                columns=POSITIONS[:-1],
                tolerance=EXACT,
            ),
        ),
        EXACT,
    )
    table = entry("qcmr_positions")
    declared = {
        table.checks_for(era.name, scope.edition.period)
        for era in table.eras
        for scope in scopes(table, era)
    }
    assert declared == {expected}


def test_an_operand_that_is_not_published_fails_the_catalog_rules() -> None:
    copy = positions_with("actual_total", lambda spec: replace(spec, meaning=NotPublished("x")))
    assert catalog_problems(copy, fund_ids()) == [
        "p1_ten_columns: over_under reads actual_total, which is no published column"
    ]


def test_a_fund_id_that_the_registry_lacks_fails_the_catalog_rules() -> None:
    assert fund_ids() == {"phl_fund_general", "phl_fund_other"}
    assert catalog_problems(entry("qcmr_positions"), fund_ids() - {"phl_fund_other"}) == [
        f"p1_ten_columns: {group}_other names the fund phl_fund_other, which the registry lacks"
        for group in ("actual", "adopted", "prior")
    ]


def test_a_dimension_value_outside_its_list_fails_the_catalog_rules() -> None:
    prior = by_name(entry("qcmr_positions"), "2026-06-30")["prior_total"].meaning
    assert isinstance(prior, Stated)
    sliced = replace(prior, dims=((Dim.FUND, ALL), (Dim.RESIDENCY, "commuter")))
    copy = positions_with("prior_total", lambda spec: replace(spec, meaning=sliced))
    assert catalog_problems(copy, fund_ids()) == [
        "p1_ten_columns: prior_total names the residency commuter, which is no value of it"
    ]


def test_a_column_with_no_measure_fails_the_catalog_rules() -> None:
    table = entry("qcmr_positions")

    def measures(era: Era, scope: Scope) -> MeasureSet:
        got = table.measures(era, scope)
        return replace(got, columns=got.columns[:-1])

    assert catalog_problems(replace(table, measures=measures), fund_ids()) == [
        f"p1_ten_columns: the measures describe {list(POSITIONS[:-1])}, not the columns "
        f"{list(POSITIONS)}"
    ]


def test_a_percent_derived_in_positions_fails_the_catalog_rules() -> None:
    ratio = Derived(How.RATIO, of=("actual_total", "adopted_total"))
    copy = positions_with("over_under", lambda spec: replace(spec, meaning=ratio))
    assert catalog_problems(copy, fund_ids()) == [
        "p1_ten_columns: over_under is a ratio in positions",
        f"p1_ten_columns: over_under is not dated on the row row=any: {UNDATED}",
        "p1_ten_columns: variance reads adopted_total and actual_total for over_under, which "
        "derives from actual_total and adopted_total",
    ]


def test_an_override_of_no_column_and_two_overrides_of_one_row_fail_the_catalog_rules() -> None:
    table = entry("qcmr_positions")
    spec = by_name(table, "2026-06-30")["actual_total"]
    rows = (
        RowMeasure((("dept", "phl_dept_police"),), "actual_total", spec),
        RowMeasure((("breakdown", "civilian"),), "actual_total", spec),
        RowMeasure((("dept", "phl_dept_fire"),), "actual_totl", spec),
    )

    def measures(era: Era, scope: Scope) -> MeasureSet:
        return replace(table.measures(era, scope), rows=rows)

    met = "breakdown=civilian|dept=phl_dept_police"
    assert catalog_problems(replace(table, measures=measures), fund_ids()) == [
        "p1_ten_columns: an override names actual_totl, which is no column",
        f"p1_ten_columns: over_under is not dated on the row {met}: two overrides of "
        f"actual_total match the row {met}",
        "p1_ten_columns: two overrides of actual_total match one row",
    ]


def test_a_variance_that_names_no_dating_operand_fails_the_catalog_rules() -> None:
    undated = Derived(How.DIFFERENCE, of=("adopted_total", "actual_total"))
    copy = positions_with("over_under", lambda spec: replace(spec, meaning=undated))
    assert catalog_problems(copy, fund_ids()) == [
        f"p1_ten_columns: over_under is not dated on the row row=any: {UNDATED}"
    ]


def test_two_overrides_that_meet_on_one_row_fail_the_catalog_rules() -> None:
    table = entry("qcmr_positions")
    specs = by_name(table, "2026-06-30")
    general = specs["adopted_general"]
    assert isinstance(general.meaning, Stated)
    operands = RowMeasure(
        (("dept", "phl_dept_fire"),),
        "over_under",
        replace(
            specs["over_under"],
            meaning=Derived(How.DIFFERENCE, of=("adopted_total", "adopted_general")),
        ),
    )
    window = RowMeasure(
        (("breakdown", "civilian"),),
        "adopted_general",
        replace(general, meaning=replace(general.meaning, window=Window.FISCAL_YTD)),
    )

    def overridden(*rows: RowMeasure) -> TableEntry:
        def measures(era: Era, scope: Scope) -> MeasureSet:
            return replace(table.measures(era, scope), rows=rows)

        return replace(table, measures=measures)

    assert catalog_problems(overridden(operands), fund_ids()) == []
    assert catalog_problems(overridden(window), fund_ids()) == []
    assert catalog_problems(overridden(operands, window), fund_ids()) == [
        "p1_ten_columns: over_under is not dated on the row "
        f"breakdown=civilian|dept=phl_dept_fire: {UNDATED}"
    ]


def test_a_caption_that_does_not_compile_and_negative_decimals_fail_the_catalog_rules() -> None:
    table = entry("qcmr_positions")
    (era,) = table.eras
    first, second, *rest = era.columns
    broken = (
        replace(first, caption="General ("),
        replace(second, fmt=replace(second.fmt, decimals=-1)),
        *rest,
    )
    problems = catalog_problems(replace(table, eras=(replace(era, columns=broken),)), fund_ids())
    assert [problem.split(" ")[0] for problem in problems] == [
        "p1_ten_columns.prior_general",
        "p1_ten_columns.prior_other",
    ]
    assert "does not compile" in problems[0]
    assert problems[1] == "p1_ten_columns.prior_other prints -1 decimals"


def test_a_signature_that_does_not_compile_fails_the_catalog_rules() -> None:
    table = entry("qcmr_positions")
    (era,) = table.eras
    damaged = replace(era, signature=(*era.signature, r"(OVER"))
    (problem,) = catalog_problems(replace(table, eras=(damaged,)), fund_ids())
    assert problem.startswith("p1_ten_columns signature '(OVER' does not compile")


def test_entry_names_the_table_it_has_no_entry_for() -> None:
    with pytest.raises(KeyError, match="qcmr_cash"):
        entry("qcmr_cash")
