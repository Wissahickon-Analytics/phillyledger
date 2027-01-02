import re
from collections.abc import Callable, Iterator, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache
from itertools import combinations
from typing import assert_never

import pytest
from tests.test_registry_data import DATA, registry, versions

from checkedtables.checks.dsl import (
    EXACT,
    AdditiveRows,
    AllRows,
    CellsEqual,
    Check,
    CheckSet,
    ChildrenSum,
    ColumnRef,
    ColumnSum,
    Except,
    FirstPresent,
    Has,
    Keys,
    Kinds,
    PerOperand,
    Ratio,
    RowDifference,
    RowSel,
    RowSum,
)
from checkedtables.columns import Era
from checkedtables.kinds import Presence, ValueKind
from checkedtables.table import RowKey, RowKind, Severity, TableId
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
    measure_for,
    scope_for,
    subject_of,
)
from datadesk.core.records import EditionNote, NoteKind
from datadesk.core.registry.model import EntityKind
from datadesk.core.rowschemas import RowSchemaSource, schema_for
from datadesk.core.tables import qcmr_personal_services
from datadesk.core.tables.catalog import TABLES, TableEntry, entry
from datadesk.core.vocab import ALL, DIM_VALUES, Dim, How, Kind, Version, Window
from datadesk.shell.loaders.rows import load_row_schema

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
DESCRIBED = frozenset({ValueKind.MONEY, ValueKind.COUNT, ValueKind.PERCENT, ValueKind.TEXT})
PERCENT_HOWS = frozenset({How.PERCENT_CHANGE, How.RATIO, How.SHARE, How.ANNUAL_GROWTH})
GENERAL = ((Dim.FUND, "phl_fund_general"),)
OTHER = ((Dim.FUND, "phl_fund_other"),)
EVERY_FUND = ((Dim.FUND, ALL),)
ANY_ROW = RowKey.of(row="any")
UNDATED = "over_under reads columns of more than one period and names none to date it"
Declared = tuple[RowKey, RowKind]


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


def table_of(table: TableEntry, version: DocumentVersion) -> TableId:
    """Return the id of the table on the first page of an edition."""
    year = str(version.edition.period.end.year)
    instances = {
        "bib_fund_summary": (("fund", "phl_fund_general"),),
        "bib_revenue_schedule": (("fund", "phl_fund_general"), ("category", "taxes")),
        "birt_sector": (("tax_year", year),),
        "sales_sector": (("fiscal_year", year),),
        "wage_industry": (("window", "month"),),
        "supplemental_revenues": (("fund", "phl_fund_general"),),
        "supplemental_revenues_by_source": (("fund", "phl_fund_general"),),
        "supplemental_fund_by_class": (("fund", "phl_fund_general"),),
        "supplemental_agency_by_class": (("fund", "phl_fund_general"),),
    }
    return TableId(table.name, instances.get(table.name, ()))


def scopes(table: TableEntry, era: Era) -> Iterator[Scope]:
    every = frozenset(column.name for column in era.columns)
    optional = [column.name for column in era.columns if column.presence is Presence.OPTIONAL]
    printed_sets = (every, *(every - {name} for name in optional))
    for version in edition_versions(table, era):
        for notes in ((), (cutoff(version, table.name, -1),), (cutoff(version, table.name, 1),)):
            for printed in printed_sets:
                yield scope_for(version, table_of(table, version), printed, notes)[0]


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
    matches = sorted({override.match for override in measures.rows})
    for size in range(1, len(matches) + 1):
        for overrides in combinations(matches, size):
            parts = {part for match in overrides for part in match}
            if len({name for name, _ in parts}) == len(parts):
                yield RowKey(tuple(sorted(parts)))


def dating_problems(era: Era, measures: MeasureSet, column: str) -> Iterator[str]:
    for row in met_rows(measures):
        try:
            dated_as(measures, row, column)
        except (KeyError, ValueError) as error:
            yield f"{era.name}: {column} is not dated on the row {row}: {error}"


def measure_problems(era: Era, measures: MeasureSet, funds: frozenset[str]) -> Iterator[str]:
    names = [column.name for column in era.columns if column.kind in DESCRIBED]
    described = [spec.column for spec in measures.columns]
    if described != names:
        yield f"{era.name}: the measures describe {described}, not the columns {names}"
    texts = {column.name for column in era.columns if column.kind is ValueKind.TEXT}
    for spec in measures.columns:
        if spec.column in texts and not isinstance(spec.meaning, NotPublished):
            yield f"{era.name}: {spec.column} is text, and no release row has its shape"
    derived = {
        spec.column
        for spec in (*measures.columns, *(row.spec for row in measures.rows))
        if isinstance(spec.meaning, Derived) and published_operands(spec, measures.columns)
    }
    for column in sorted(derived):
        yield from dating_problems(era, measures, column)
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


def published_operands(spec: MeasureSpec, specs: Sequence[MeasureSpec]) -> bool:
    assert isinstance(spec.meaning, Derived)
    published = {s.column for s in specs if not isinstance(s.meaning, NotPublished)}
    return all(operand in published for operand in spec.meaning.of)


def column_of(ref: ColumnRef, printed: frozenset[str]) -> str:
    match ref:
        case str():
            return ref
        case FirstPresent(columns=columns):
            return next((name for name in columns if name in printed), columns[-1])
        case _:
            assert_never(ref)


def selects(rows: RowSel, row: Declared | None) -> bool:
    if row is None:
        return isinstance(rows, AllRows)
    key, kind = row
    match rows:
        case AllRows() | AdditiveRows() | Has():
            return True
        case Keys(keys=keys):
            return key in keys
        case Kinds(kinds=kinds):
            return kind in kinds
        case Except(base=base, keys=keys):
            return key not in keys and selects(base, row)
        case _:
            assert_never(rows)


def holds_equal(checks: CheckSet, pair: set[str], scope: Scope, row: Declared | None) -> bool:
    def exact(check: RowSum | CellsEqual) -> bool:
        tolerance = check.tolerance or checks.default_tolerance
        return tolerance == EXACT and check.severity is Severity.BLOCK

    for check in checks.checks:
        match check:
            case RowSum(total=total, parts=(part,)) if exact(check):
                named = {column_of(total, scope.printed), column_of(part, scope.printed)}
                if named == pair and selects(check.rows, row):
                    return True
            case CellsEqual(left=(left,), right=(right,)) if exact(check):
                same = row is not None and left.row == right.row == row[0]
                if same and left.table == right.table and {left.column, right.column} == pair:
                    return True
            case RowSum() | RowDifference() | ColumnSum() | ChildrenSum() | Ratio() | CellsEqual():
                pass
            case _:
                assert_never(check)
    return False


def spec_problems(
    era: Era, specs: Sequence[MeasureSpec], checks: CheckSet, scope: Scope, row: Declared | None
) -> Iterator[str]:
    published = {s.column: s for s in specs if not isinstance(s.meaning, NotPublished)}
    first_of: dict[tuple[object, ...], str] = {}
    for spec in published.values():
        key = description(spec.meaning)
        first = first_of.setdefault(key, spec.column)
        if (
            first != spec.column
            and spec.repeats != first
            and published[first].repeats != spec.column
        ):
            yield f"{era.name}: {first} and {spec.column} have one description"
    for spec in published.values():
        if spec.repeats is not None:
            target = published.get(spec.repeats)
            repeats = f"{era.name}: {spec.column} repeats {spec.repeats}"
            if target is None:
                yield f"{repeats}, which is no published column"
            elif description(target.meaning) != description(spec.meaning):
                yield f"{repeats}, and their descriptions differ"
            elif not holds_equal(checks, {spec.column, spec.repeats}, scope, row):
                yield f"{repeats}, and no exact check holds the two equal"
        if isinstance(spec.meaning, Derived):
            for operand in spec.meaning.of:
                if operand not in published:
                    yield f"{era.name}: {spec.column} reads {operand}, which is no published column"
            if spec.meaning.how in PERCENT_HOWS and spec.unit != "percent":
                yield f"{era.name}: {spec.column} is a {spec.meaning.how} in {spec.unit}"


def operand_problems(
    era: Era, checks: CheckSet, specs: Sequence[MeasureSpec], scope: Scope, row: Declared | None
) -> Iterator[str]:
    derived = {s.column: s.meaning for s in specs if isinstance(s.meaning, Derived)}
    for check in checks.checks:
        match check:
            case RowDifference():
                operands, relation, fits = (
                    (check.minuend, check.subtrahend),
                    "row difference",
                    How.DIFFERENCE,
                )
            case Ratio():
                operands, relation, fits = (check.numerator, check.denominator), "ratio", How.RATIO
            case RowSum() | ColumnSum() | ChildrenSum() | CellsEqual():
                continue
            case _:
                assert_never(check)
        if row is not None and not selects(check.rows, row):
            continue
        result = column_of(check.result, scope.printed)
        named = tuple(column_of(operand, scope.printed) for operand in operands)
        if result not in derived:
            continue
        if named != derived[result].of:
            yield (
                f"{era.name}: {check.id} reads {' and '.join(named)} for {result}, which derives "
                f"from {' and '.join(derived[result].of)}"
            )
        if derived[result].how is not fits:
            yield f"{era.name}: {check.id} is a {relation}, and {result} is a {derived[result].how}"


def row_problems(
    era: Era, measures: MeasureSet, checks: CheckSet, scope: Scope, rows: Sequence[Declared] | None
) -> Iterator[str]:
    def met(override: RowMeasure, key: RowKey) -> bool:
        return set(override.match) <= set(key.parts)

    for override in measures.rows:
        if rows is None or not any(met(override, key) for key, _ in rows):
            match = "|".join(f"{name}={value}" for name, value in override.match)
            yield f"{era.name}: an override of {override.column} on {match} names no declared row"
    base = {
        *spec_problems(era, measures.columns, checks, scope, None),
        *operand_problems(era, checks, measures.columns, scope, None),
    }
    for row in rows or ():
        key = row[0]
        if not any(met(override, key) for override in measures.rows):
            continue
        try:
            specs = tuple(measure_for(measures, key, spec.column) for spec in measures.columns)
        except ValueError:
            continue
        found = {
            *spec_problems(era, specs, checks, scope, row),
            *operand_problems(era, checks, specs, scope, row),
        }
        yield from (f"{problem} on the row {key}" for problem in found - base)


@cache
def declared_rows(table: str, edition: str) -> tuple[Declared, ...] | None:
    path = DATA / "rows" / f"{table}.toml"
    if not path.exists():
        return None
    loaded = load_row_schema(table, path.read_text(encoding="utf-8"))
    assert isinstance(loaded, RowSchemaSource), loaded
    schema = schema_for(loaded, versions()[edition], registry())
    if table == qcmr_personal_services.TABLE:
        schema = qcmr_personal_services.block_schema(schema)
    return tuple((row.key, row.kind) for row in schema.rows)


def catalog_problems(table: TableEntry, funds: frozenset[str]) -> list[str]:
    problems = set()
    for era in table.eras:
        problems.update(regex_problems(era))
        for scope in scopes(table, era):
            measures = table.measures(era, scope)
            checks = table.checks_for(era.name, scope.edition.period)
            rows = declared_rows(table.name, scope.edition.id())
            problems.update(measure_problems(era, measures, funds))
            problems.update(spec_problems(era, measures.columns, checks, scope, None))
            problems.update(operand_problems(era, checks, measures.columns, scope, None))
            problems.update(row_problems(era, measures, checks, scope, rows))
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
    assert seen == 3 * 79


def test_two_equal_descriptions_fail_the_catalog_rules() -> None:
    general = by_name(entry("qcmr_positions"), "2026-06-30")["adopted_general"]
    copy = positions_with("adopted_other", lambda spec: replace(spec, meaning=general.meaning))
    assert catalog_problems(copy, fund_ids()) == [
        "p1_ten_columns: adopted_general and adopted_other have one description"
    ]


def test_every_table_of_the_catalog_keeps_the_catalog_rules() -> None:
    assert [table.name for table in TABLES] == [
        "qcmr_positions",
        "qcmr_obligations",
        "qcmr_personal_services",
        "qcmr_cash_revenue",
        "qcmr_cash_expense",
        "qcmr_cash_lifecycle",
        "qcmr_cash_balances",
        "bib_history",
        "bib_fund_summary",
        "bib_revenue_schedule",
        "collections_city",
        "collections_school",
        "birt_sector",
        "sales_sector",
        "wage_residency_summary",
        "wage_residency_detail",
        "rtt_monthly_grid",
        "rtt_monthly_comparison",
        "rtt_quarter",
        "rtt_fytd",
        "rtt_fiscal_year",
        "rtt_calendar_year",
        "wage_industry",
        "supplemental_revenues",
        "supplemental_revenues_by_source",
        "supplemental_summary_revenues",
        "supplemental_summary_activity",
        "supplemental_fund_by_class",
        "supplemental_agency_by_class",
    ]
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
        ("qcmr_obligations", "nine"),
        ("qcmr_obligations", "year_end"),
        ("qcmr_personal_services", "in_year"),
        ("qcmr_personal_services", "year_end"),
        ("qcmr_personal_services", "in_year_qualified"),
        ("qcmr_personal_services", "year_end_qualified"),
        ("qcmr_cash_revenue", "legacy"),
        ("qcmr_cash_revenue", "middle"),
        ("qcmr_cash_revenue", "modern"),
        ("qcmr_cash_expense", "with_mergers"),
        ("qcmr_cash_expense", "no_mergers"),
        ("qcmr_cash_lifecycle", "monthly"),
        ("qcmr_cash_lifecycle", "with_year"),
        ("qcmr_cash_balances", "fund_balances"),
        ("bib_history", "five"),
        ("bib_history", "six"),
        ("bib_history", "seven"),
        ("bib_fund_summary", "ruled"),
        ("bib_fund_summary", "ruled_scan"),
        ("bib_fund_summary", "ruled_scan_with_no_change_year"),
        ("bib_fund_summary", "ruled_with_blanks"),
        ("bib_revenue_schedule", "ruled"),
        ("bib_revenue_schedule", "ruled_scan"),
        ("bib_revenue_schedule", "ruled_with_blanks"),
        ("bib_revenue_schedule", "ruled_with_blanks_and_zeros"),
        ("collections_city", "ordinary"),
        ("collections_city", "june_close"),
        ("collections_school", "ordinary"),
        ("collections_school", "june_close"),
        ("birt_sector", "two_halves"),
        ("sales_sector", "three"),
        ("sales_sector", "eleven"),
        ("wage_residency_summary", "first"),
        ("wage_residency_summary", "rolling"),
        ("wage_residency_detail", "first"),
        ("wage_residency_detail", "rolling"),
        ("rtt_monthly_grid", "monthly_grid"),
        ("rtt_monthly_comparison", "monthly_comparison"),
        ("rtt_quarter", "quarter"),
        ("rtt_fytd", "fytd"),
        ("rtt_fiscal_year", "fiscal_year"),
        ("rtt_calendar_year", "calendar_year"),
        ("wage_industry", "nine"),
        ("supplemental_revenues", "net_revenue"),
        ("supplemental_revenues", "net_revenue_unnamed_budgets"),
        ("supplemental_revenues_by_source", "by_source"),
        ("supplemental_summary_revenues", "summary_revenues"),
        *(
            (table, era)
            for table in (
                "supplemental_summary_activity",
                "supplemental_fund_by_class",
                "supplemental_agency_by_class",
            )
            for era in ("five", "six", "seven", "nine")
        ),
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
        "p1_ten_columns: share is a ratio, and over_under is a difference",
        "p1_ten_columns: share reads actual_total and adopted_total for over_under, which "
        "derives from adopted_total and actual_total",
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
    assert fund_ids() == {
        "phl_fund_acute_care_hospital",
        "phl_fund_aviation",
        "phl_fund_bond",
        "phl_fund_budget_stabilization",
        "phl_fund_capital_projects",
        "phl_fund_car_rental_tax",
        "phl_fund_community_development",
        "phl_fund_county_liquid_fuels",
        "phl_fund_demolition",
        "phl_fund_employee_benefits",
        "phl_fund_general",
        "phl_fund_grants_revenue",
        "phl_fund_healthchoices_behavioral_health",
        "phl_fund_hotel_tax",
        "phl_fund_housing_trust",
        "phl_fund_other",
        "phl_fund_parks_recreation_programs",
        "phl_fund_residual",
        "phl_fund_special_gasoline_tax",
        "phl_fund_transportation",
        "phl_fund_wage_tax_reduction",
        "phl_fund_water",
        "phl_fund_water_rate_stabilization",
    }
    assert catalog_problems(entry("qcmr_positions"), fund_ids() - {"phl_fund_other"}) == [
        f"p1_ten_columns: {group}_other names the fund phl_fund_other, which the registry lacks"
        for group in ("actual", "adopted", "prior")
    ]


def test_a_published_text_column_fails_the_catalog_rules() -> None:
    table = entry("bib_fund_summary")

    def published(era: Era, scope: Scope) -> MeasureSet:
        measures = table.measures(era, scope)
        schedule, actual, *others = measures.columns
        return replace(
            measures, columns=(replace(schedule, meaning=actual.meaning), actual, *others)
        )

    problems = catalog_problems(replace(table, measures=published), fund_ids())
    for era in table.eras:
        assert f"{era.name}: schedule is text, and no release row has its shape" in problems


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
        "p1_ten_columns: variance is a row difference, and over_under is a ratio",
        "p1_ten_columns: variance reads adopted_total and actual_total for over_under, which "
        "derives from actual_total and adopted_total",
    ]


def test_an_override_of_no_column_and_two_overrides_of_one_row_fail_the_catalog_rules() -> None:
    table = entry("qcmr_positions")
    spec = by_name(table, "2026-06-30")["actual_total"]
    rows = (
        RowMeasure((("dept", "phl_dept_police"),), "actual_total", spec),
        RowMeasure((("breakdown", "civilian"),), "actual_total", spec),
        RowMeasure(
            (("dept", "phl_dept_fire"),), "actual_totl", replace(spec, column="actual_totl")
        ),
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

        def checks_for(era: str, period: Period) -> CheckSet:
            got = table.checks_for(era, period)
            return replace(got, checks=tuple(c for c in got.checks if c.id != "variance"))

        return replace(table, measures=measures, checks_for=checks_for)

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


FINANCE = (("dept", "phl_dept_finance"),)
ON_FINANCE = "on the row dept=phl_dept_finance"


def positions_overridden(*rows: RowMeasure) -> TableEntry:
    table = entry("qcmr_positions")

    def measures(era: Era, scope: Scope) -> MeasureSet:
        return replace(table.measures(era, scope), rows=rows)

    return replace(table, measures=measures)


def test_an_override_that_gives_a_row_two_equal_descriptions_fails_the_catalog_rules() -> None:
    specs = by_name(entry("qcmr_positions"), "2026-06-30")
    copy = replace(specs["actual_total"], meaning=specs["adopted_general"].meaning)
    assert catalog_problems(
        positions_overridden(RowMeasure(FINANCE, "actual_total", copy)), fund_ids()
    ) == [f"p1_ten_columns: adopted_general and actual_total have one description {ON_FINANCE}"]


def test_an_override_whose_ratio_reads_a_misspelt_operand_fails_the_catalog_rules() -> None:
    over = by_name(entry("qcmr_positions"), "2026-06-30")["over_under"]
    ratio = Derived(How.RATIO, of=("actual_total", "adopted_totl"))
    typo = RowMeasure(FINANCE, "over_under", replace(over, meaning=ratio, unit="percent"))
    assert catalog_problems(positions_overridden(typo), fund_ids()) == [
        f"p1_ten_columns: over_under is not dated {ON_FINANCE}: 'adopted_totl'",
        f"p1_ten_columns: over_under reads adopted_totl, which is no published column {ON_FINANCE}",
        f"p1_ten_columns: variance is a row difference, and over_under is a ratio {ON_FINANCE}",
        "p1_ten_columns: variance reads adopted_total and actual_total for over_under, which "
        f"derives from actual_total and adopted_totl {ON_FINANCE}",
    ]


def test_a_check_that_reads_other_columns_than_an_override_derives_from_fails() -> None:
    over = by_name(entry("qcmr_positions"), "2026-06-30")["over_under"]
    other = Derived(How.DIFFERENCE, of=("adopted_total", "adopted_general"))
    override = RowMeasure(FINANCE, "over_under", replace(over, meaning=other))
    assert catalog_problems(positions_overridden(override), fund_ids()) == [
        "p1_ten_columns: variance reads adopted_total and actual_total for over_under, which "
        f"derives from adopted_total and adopted_general {ON_FINANCE}"
    ]


def test_an_override_that_gives_the_spec_of_another_column_is_refused() -> None:
    general = by_name(entry("qcmr_positions"), "2026-06-30")["adopted_general"]
    with pytest.raises(ValueError, match="the override of adopted_other gives the spec of adopted"):
        RowMeasure((("dept", "phl_dept_fire"),), "adopted_other", general)


def test_an_override_that_derives_a_stated_column_must_name_its_dating_operand() -> None:
    table = entry("qcmr_positions")
    (era,) = table.eras
    measures = table.measures(era, scope_of(table, "2026-06-30"))
    general = by_name(table, "2026-06-30")["adopted_general"]
    undated = Derived(How.DIFFERENCE, of=("prior_total", "actual_other"))
    derived = RowMeasure(FINANCE, "adopted_general", replace(general, meaning=undated))
    with pytest.raises(ValueError, match="names none to date it"):
        dated_as(replace(measures, rows=(derived,)), RowKey.of(**dict(FINANCE)), "adopted_general")
    assert catalog_problems(positions_overridden(derived), fund_ids()) == [
        f"p1_ten_columns: adopted_general is not dated {ON_FINANCE}: "
        "adopted_general reads columns of more than one period and names none to date it"
    ]


def test_an_override_on_a_row_the_schema_does_not_declare_fails_the_catalog_rules() -> None:
    spec = by_name(entry("qcmr_positions"), "2026-06-30")["actual_total"]
    nowhere = RowMeasure((("dept", "phl_dept_nowhere"),), "actual_total", spec)
    assert catalog_problems(positions_overridden(nowhere), fund_ids()) == [
        "p1_ten_columns: an override of actual_total on dept=phl_dept_nowhere names no declared row"
    ]
    assert catalog_problems(positions_overridden(replace(nowhere, match=FINANCE)), fund_ids()) == []


def test_an_override_of_a_table_that_declares_no_row_fails_the_catalog_rules() -> None:
    table = entry("bib_history")

    def measures(era: Era, scope: Scope) -> MeasureSet:
        got = table.measures(era, scope)
        first = got.columns[0]
        return replace(got, rows=(RowMeasure(FINANCE, first.column, first),))

    problems = catalog_problems(replace(table, measures=measures), fund_ids())
    assert problems
    assert all(p.endswith("on dept=phl_dept_finance names no declared row") for p in problems)


def test_a_row_difference_whose_column_derives_as_a_ratio_fails_the_catalog_rules() -> None:
    ratio = Derived(How.RATIO, of=("adopted_total", "actual_total"), dated_by="actual_total")
    copy = positions_with("over_under", lambda spec: replace(spec, meaning=ratio, unit="percent"))
    assert catalog_problems(copy, fund_ids()) == [
        "p1_ten_columns: variance is a row difference, and over_under is a ratio"
    ]


def repeating(*checks: Check) -> TableEntry:
    general = by_name(entry("qcmr_positions"), "2026-06-30")["adopted_general"]
    copy = positions_with(
        "adopted_other",
        lambda spec: replace(spec, meaning=general.meaning, repeats="adopted_general"),
    )

    def checks_for(era: str, period: Period) -> CheckSet:
        got = copy.checks_for(era, period)
        return replace(got, checks=(*got.checks, *checks))

    return replace(copy, checks_for=checks_for)


def test_a_column_that_repeats_another_shares_its_description_under_an_exact_check() -> None:
    same = RowSum("same", total="adopted_other", parts=("adopted_general",), tolerance=EXACT)
    assert catalog_problems(repeating(same), fund_ids()) == []
    unchecked = "p1_ten_columns: adopted_other repeats adopted_general, and no exact check holds"
    for loose in (
        replace(same, tolerance=PerOperand(Decimal("0.5"))),
        replace(same, severity=Severity.WARN),
        replace(same, rows=Keys((RowKey.of(dept="phl_dept_finance"),))),
        replace(same, parts=("adopted_total",)),
    ):
        assert catalog_problems(repeating(loose), fund_ids()) == [f"{unchecked} the two equal"]
    assert catalog_problems(repeating(), fund_ids()) == [f"{unchecked} the two equal"]


def test_a_repeat_of_no_column_or_of_another_description_fails_the_catalog_rules() -> None:
    nowhere = positions_with("adopted_other", lambda spec: replace(spec, repeats="adopted_genral"))
    assert catalog_problems(nowhere, fund_ids()) == [
        "p1_ten_columns: adopted_other repeats adopted_genral, which is no published column"
    ]
    other = positions_with("adopted_other", lambda spec: replace(spec, repeats="adopted_general"))
    assert catalog_problems(other, fund_ids()) == [
        "p1_ten_columns: adopted_other repeats adopted_general, and their descriptions differ"
    ]


def test_an_override_that_repeats_a_column_needs_an_exact_check_on_its_row() -> None:
    specs = by_name(entry("qcmr_positions"), "2026-06-30")
    general = specs["adopted_general"]
    repeat = replace(specs["adopted_other"], meaning=general.meaning, repeats="adopted_general")
    table = positions_overridden(RowMeasure(FINANCE, "adopted_other", repeat))
    finance = RowKey.of(dept="phl_dept_finance")
    same = RowSum("same", total="adopted_other", parts=("adopted_general",), rows=Keys((finance,)))

    def checks_for(era: str, period: Period) -> CheckSet:
        return table.checks_for(era, period).add(same)

    assert catalog_problems(replace(table, checks_for=checks_for), fund_ids()) == []
    assert catalog_problems(table, fund_ids()) == [
        "p1_ten_columns: adopted_other repeats adopted_general, and no exact check holds the two "
        f"equal {ON_FINANCE}"
    ]
