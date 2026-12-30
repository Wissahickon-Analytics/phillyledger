"""The City's monthly collections: one statement of the General Fund and the dedicated funds.

Each report prints one row for each tax and total over four to six pages, for the month and the
fiscal year to date against the year before and the year's budget (MCITY.md, section 2).
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import (
    AllRows,
    CheckSet,
    ChildrenSum,
    ColumnSum,
    Except,
    FirstPresent,
    Keys,
    Kinds,
    Minus,
    PerOperand,
    Plus,
    PlusLines,
    Ratio,
    RowDifference,
    RowSum,
    declare,
)
from checkedtables.columns import ColumnSpec, Era, NumberFormat, lanes_from_extents
from checkedtables.kinds import Density, PercentSign, Presence, Uncaptioned, ValueKind
from checkedtables.lines import PageLines, group_lines
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import KeyedRow, match_rows, stray_findings
from checkedtables.table import Finding, RowKey, RowKind, Severity, TableId
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.records import blank_cells, drop_noted_lines
from datadesk.core.tables.collections_common import (
    attach_stacked_labels,
    budget_columns,
    caption_year_findings,
    dedupe_overprint,
    join_displaced_cells,
    lift_label_words,
    money_measures,
    opens_known_row,
    orphan_findings,
    split_welds,
)

TABLE = "collections_city"
# To November 2015 every row prints its label on the line above its amounts (MCITY-Q20).
STACKED_LABELS = Period(date(2014, 7, 1), date(2015, 11, 30))
# The General Fund's two parking lines print N/A from July 2023, when the taxes moved to a fund of
# their own (MCITY-Q27). For a year they still print the amounts of the year before, and N/A for
# the increase from them.
PARKING_MOVED = date(2023, 7, 31)
_PARKING_YEAR_BEFORE = Period(date(2023, 7, 1), date(2024, 6, 30))
_YEAR = r"20\d\d|2,0\d\d"


def _money(name: str, caption: str, presence: Presence = Presence.REQUIRED) -> ColumnSpec:
    """Return a dollar column.

    VEHICLE RENTAL TAX prints cents to August 2021, so no count of decimals is declared. Some lines
    print a budget alone and others no budget, so a blank cell is no lost number by itself
    (`Density.SPARSE`), and a sum over the column finds one that is.
    """
    return ColumnSpec(
        name,
        caption,
        ValueKind.MONEY,
        NumberFormat(decimals=None),
        presence=presence,
        density=Density.SPARSE,
    )


# Each pattern is matched on the first line of its caption (F042).
_LEAD = (
    _money(
        "prior_year_final",
        r"20\d\d (TO )?(JUNE, ?)?20\d\d|TO (JUNE, ?)?20\d\d",
        Presence.OPTIONAL,
    ),
    _money(
        "budget",
        r"FY ?20\d\d (Original |Adopted )?([\d/]+ )?Budget"
        r"|FY ?20\d\d ([\d/]+ )?(ORIGINAL |ADOPTED )?([\d/]+ )?(2015|2016)?BUDGET",
        Presence.OPTIONAL,
    ),
    _money("current_estimate", r"CURRENT\s+ESTIMATES", Presence.OPTIONAL),
    _money("revised_budget", r"Revised Budget|REVISED BUDGET", Presence.OPTIONAL),
    _money("month", _YEAR),
    _money("month_prior", _YEAR),
)
_CLOSE = (
    _money("fytd_pre_accrual", _YEAR),
    _money("fytd_prior_pre_accrual", _YEAR),
    _money("net_accrual", r"NET ACCRUALS"),
    _money("net_accrual_prior", r"ACCRUALS"),
)
_TAIL = (
    _money("fytd", _YEAR),
    _money("fytd_prior", _YEAR),
    _money("increase", r"INCREASE( \(DECREASE\))?(?!.*20\d\d)"),
    _money("remaining", r"TO MEET( \(DECREASE\))? (BUDGET|CURRENT) ESTIMATES?"),
    ColumnSpec(
        "pct",
        r"ESTIM COLL\.?",
        ValueKind.PERCENT,
        NumberFormat(decimals=None, percent=PercentSign.OPTIONAL),
        density=Density.SPARSE,
    ),
)
ERAS = (
    Era(
        "ordinary",
        ("NECESSARY",),
        (*_LEAD, *_TAIL),
        (date(2014, 7, 31), None),
        excludes=("NET ACCRUALS",),
    ),
    Era(
        "june_close",
        ("NECESSARY", "NET ACCRUALS"),
        (*_LEAD, *_CLOSE, *_TAIL),
        (date(2020, 6, 30), None),
    ),
)
measures = money_measures


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the statement from every page of one report.

    The words of each page are cleaned first: an overprint is dropped, and a label welded to its
    number is cut (MCITY-Q18, MCITY-Q62). A line that a DROP_LINE note names is left out. A page
    with no caption goes on with the page before it (MCITY-Q61). To November 2015 each label is
    joined to the amounts under it (MCITY-Q20), and in every report a cell printed off its row's
    line is joined to its row (MCITY-Q63).

    Returns
    -------
    ParseResult
        `Parsed` with the table, the cut it was assembled from, every finding, sorted, and the
        ids of the records used. The pages of the cut hold the rows as joined, whose lines
        `lane_box` reads for a blank cell. `Failed` when the cut stops or the assembly builds no
        table.
    """
    schema = ctx.schema(TABLE)
    pages: list[PageLines] = []
    used: set[str] = set()
    for page in doc.pages:
        cleaned = split_welds(dedupe_overprint(page))
        lines, dropped = drop_noted_lines(group_lines(cleaned), ctx.notes, page.number)
        pages.append(PageLines(page.number, page.source.kind, lines))
        used |= dropped
    layout = Layout(
        TABLE,
        ERAS,
        BodyRule(opens_known_row(schema), None, schema.drop),
        lanes=lanes_from_extents,
        uncaptioned=Uncaptioned.CONTINUE,
    )
    cut = cut_pages(layout, pages, ctx.period.end)
    if isinstance(cut, Finding):
        return Failed((cut,))
    findings = list(cut.findings)
    for page in cut.pages:
        years, excused = caption_year_findings(page.binding, page.header, ctx.period, ctx.notes)
        findings += years
        used |= excused
    raws = lift_label_words(cut.raws)
    if STACKED_LABELS.holds(ctx.period.end):
        raws = attach_stacked_labels(raws)
    raws = join_displaced_cells(raws)
    matched = match_rows(raws, schema)
    joined = _with_rows(cut, matched.rows)
    built = assemble(TableId(TABLE), joined, matched.rows, ctx.cell_records)
    findings += (*orphan_findings(raws), *stray_findings(raws), *matched.findings, *built.findings)
    if built.table is None:
        return Failed(tuple(sorted(findings)))
    blanks, noted = blank_cells(built.table, ctx.notes)
    return Parsed(
        (built.table,), (joined,), tuple(sorted((*findings, *blanks))), built.used | used | noted
    )


def _with_rows(cut: CutPages, rows: Sequence[KeyedRow]) -> CutPages:
    """Return a cut whose pages hold the matched rows, two lines joined in one among them."""
    return replace(
        cut,
        pages=tuple(
            replace(page, raws=tuple(row.raw for row in rows if row.raw.page == page.number))
            for page in cut.pages
        ),
    )


_TAXES = ("wage", "earnings", "net_profits")
_ALL_THREE = "wage_earnings_net_profits"


def _totals(scope: str) -> tuple[RowKey, ...]:
    """Return the totals of the wage, earnings and net profits taxes that one of the two takes."""
    return tuple(RowKey.of(line="total", scope=scope, tax=tax) for tax in _TAXES)


_GROSS = RowKey.of(line="total", scope="city_and_pica", tax=_ALL_THREE)
_LESS_PICA_OF_GROSS = RowKey.of(line="less_pica", tax=_ALL_THREE)
_NET = RowKey.of(line="total", scope="city", tax=_ALL_THREE)
_GFP = RowKey.of(line="total_general_fund_and_pica")
_LESS_PICA = RowKey.of(line="less_pica")
_TGF = RowKey.of(line="total_general_fund")
_GENERAL_FUND_PARKING = (
    RowKey.of(block="other_taxes", tax="parking_lot"),
    RowKey.of(block="other_taxes", tax="valet_parking"),
)
_DEDICATED_PARKING = (RowKey.of(block="dedicated_funds", tax="parking_lot"),)
# MCITY-Q32: some years print these amounts at a tax's total and none on its lines.
_AT_TOTALS_ALONE = ("prior_year_final", "budget", "current_estimate", "revised_budget")
# The lowest subtotal of each block between the GENERAL FUND heading and the total, and each line
# in no block. `PlusLines` takes the lines under a subtotal where they print a value.
_GFP_BLOCKS = (
    RowKey.of(line="total", tax="real_estate"),
    *_totals("city"),
    *_totals("pica"),
    RowKey.of(line="total", tax="business_income_receipts"),
    RowKey.of(block="other_taxes", tax="sales"),
    RowKey.of(block="other_taxes", tax="amusement"),
    RowKey.of(block="other_taxes", tax="tobacco"),
    *_GENERAL_FUND_PARKING,
    RowKey.of(block="other_taxes", tax="realty_transfer"),
    RowKey.of(block="other_taxes", tax="outdoor_advertising"),
    RowKey.of(block="other_taxes", tax="beverage"),
    RowKey.of(block="other_taxes", line="total", tax="beverage"),
    RowKey.of(block="other_taxes", tax="construction_impact"),
    RowKey.of(block="other_taxes", line="all_other"),
    RowKey.of(block="other_taxes", line="data_warehouse"),
    RowKey.of(block="local_non_tax", line="total"),
    RowKey.of(line="other_funds"),
    RowKey.of(block="governmental", line="total"),
)


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the statement's sums, which every dollar column but `remaining` holds.

    A total is the sum of its parts to the dollar and rounding. The statement prints TOTAL GENERAL
    FUND AND PICA over no list of its parts, so that total is held to every line above it that adds
    into it (MCITY A8, call 5 of ``docs/plans/step-09.md``). The lines take PICA's share from its
    own lines and never from a LESS row. The City's total of the three taxes is the gross line less
    PICA's part, as the page prints them one under the other (A4). From July 2023 to June 2024 the
    two parking lines print no increase over a printed year before, so no list of parts makes the
    increase of a total that holds them, and `fytd_increase` alone holds that column.

    In a row the increase is the year to date less last year's. What is left of the budget, and the
    percent collected, read one column of `budget_columns`. They warn, but on the dedicated PARKING
    LOT TAX, which prints from July 2023 (MCITY-Q26). In July the month is the year to date (A14).
    In a June close the year to date is its cash and its accruals (A16).
    """
    (columns,) = (each.columns for each in ERAS if each.name == era)
    summed = tuple(
        column.name
        for column in columns
        if column.kind is ValueKind.MONEY and column.name != "remaining"
    )
    added = tuple(
        column
        for column in summed
        if column != "increase" or not _PARKING_YEAR_BEFORE.holds(period.end)
    )
    na_excluded = _GENERAL_FUND_PARKING if period.end >= PARKING_MOVED else ()
    budget = FirstPresent(budget_columns(period.end))
    checks = (
        declare(TABLE, tolerance=PerOperand(Decimal(1)))
        .add(
            ChildrenSum(
                "parts_add_to_totals",
                Kinds((RowKind.SUBTOTAL, RowKind.TOTAL)),
                added,
                na_excluded,
                total_alone=_AT_TOTALS_ALONE,
            )
        )
        .add(ColumnSum("less_pica_restates_pica", _LESS_PICA_OF_GROSS, _pica(), summed))
        .add(ColumnSum("general_fund_less_pica_restates_pica", _LESS_PICA, _pica(), summed))
        .add(
            ColumnSum(
                "city_net_is_gross_less_pica",
                _NET,
                (Plus(Keys((_GROSS,))), Minus(Keys((_LESS_PICA_OF_GROSS,)))),
                summed,
            )
        )
        .add(
            ColumnSum(
                "lines_add_to_general_fund_and_pica",
                _GFP,
                (PlusLines(Keys(_GFP_BLOCKS)),),
                added,
                na_excluded,
            )
        )
        .add(
            ColumnSum(
                "general_fund_is_gfp_less_pica",
                _TGF,
                (Plus(Keys((_GFP,))), Minus(Keys((_LESS_PICA,)))),
                summed,
            )
        )
        .add(RowDifference("fytd_increase", "fytd", "fytd_prior", "increase"))
        .add(
            RowDifference(
                "remaining_budget",
                budget,
                "fytd",
                "remaining",
                Except(AllRows(), _DEDICATED_PARKING),
                severity=Severity.WARN,
            )
        )
        .add(Ratio("percent_collected", "fytd", budget, "pct", severity=Severity.WARN))
    )
    if period.end >= PARKING_MOVED:
        checks = checks.add(
            RowDifference(
                "remaining_parking", budget, "fytd", "remaining", Keys(_DEDICATED_PARKING)
            )
        )
    if period.end.month == 7:
        checks = checks.add(RowSum("july_month_is_fytd", "fytd", ("month",)))
    if era == "june_close":
        checks = checks.add(RowSum("accruals", "fytd", ("fytd_pre_accrual", "net_accrual"))).add(
            RowSum("accruals_prior", "fytd_prior", ("fytd_prior_pre_accrual", "net_accrual_prior"))
        )
    return checks


def _pica() -> tuple[Plus, ...]:
    return (Plus(Keys(_totals("pica"))),)
