"""The Budget in Brief's Supporting Schedules for Revenues, one for each fund and category.

A schedule lists the sources of one line of a fund's summary: its taxes, its own non-tax revenue,
or what other governments or other funds give it. An owner's name, a department or a fund,
stands alone on its line, the sources stand under it, and a Subtotal adds them up (BIB-Q21,
BIB-Q22). "Federal:", "State:" and "Other Governments:" refine the sources under them. The
General Fund's taxes print an outline in place of owners, "A. Real Property" to "F. Sweetened
Beverage Tax".

The words choose the rules of a page (`grammar_for`): a page with bold tells an owner by it, and
any other by the closed list of refining names. Both give the same rows.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import date
from re import compile, escape

from checkedtables.assemble import assemble
from checkedtables.cells import Blank, Cell, Dash
from checkedtables.checks.dsl import (
    EXACT,
    CellSel,
    CellsEqual,
    CheckSet,
    ChildrenSum,
    Kinds,
    RowDifference,
    declare,
)
from checkedtables.columns import Era
from checkedtables.grammar import AllSlots, RowGrammar, RowRule, Style, Values, read_grammar
from checkedtables.kinds import DashMeaning, Density
from checkedtables.labels import Label
from checkedtables.lines import PageLines, lines_text
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import KeyedRow, RawRow, join_rows, stray_findings
from checkedtables.table import Finding, RowKey, RowKind, Severity, Table, TableId
from checkedtables.words import Document, Page
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import Basis, MeasureSet, Scope
from datadesk.core.records import blank_cells, drop_noted_lines
from datadesk.core.registry.model import EntityKind, LookupScope, Resolution, Unknown
from datadesk.core.registry.resolve import resolve
from datadesk.core.tables.bib_common import (
    FUND,
    SCAN_DASHES,
    StatementPage,
    caption_findings,
    number_lanes,
    statement_body,
    statement_columns,
    statement_fund,
    statement_measures,
    statement_pages,
    statement_signature,
)
from datadesk.core.tables.common import link_sections

TABLE = "bib_revenue_schedule"
TITLE = "SUPPORTING SCHEDULES FOR REVENUES"
CATEGORY = "category"
# The category that a schedule's banner prints, and the key of the summary line it supports.
CATEGORIES = (
    ("Taxes", "taxes"),
    ("Locally Generated Non-Tax", "locally_generated_non_tax"),
    ("Revenue from Other Governments", "revenue_from_other_governments"),
    ("Revenue from Other Funds", "revenue_from_other_funds"),
)
_BANNER = compile(
    r"(?m)^FUND NO\.?\n(?P<fund>.+?) (?P<code>(?:\d\d-)?\d{3})\nREVENUE SCHEDULE NO\.\n"
    rf"(?P<category>{'|'.join(escape(printed) for printed, _ in CATEGORIES)}) I[A-Z]-\d$"
)

# BIB-Q50: a dash is no value to FY2018 and zero from FY2019. The Grants schedule of FY2009 prints
# "--" for each source of an actual that it prints in the subtotal (page 49), and every sum of the
# books from FY2019 reads one (fact 10 of docs/plans/step-11.md). The books from FY2016 leave some
# cells blank.
ERAS = (
    Era(
        "ruled",
        statement_signature(r"2009|2010"),
        statement_columns(Density.DENSE, DashMeaning.NO_VALUE),
        (date(2008, 7, 1), date(2010, 6, 30)),
    ),
    Era(
        "ruled_scan",
        # BIB-Q79: page 53 of the FY2014 book prints FY 20143 over its budget.
        statement_signature(r"201[1-5]|20143"),
        statement_columns(Density.DENSE, DashMeaning.NO_VALUE, SCAN_DASHES),
        (date(2010, 7, 1), date(2015, 6, 30)),
    ),
    Era(
        "ruled_with_blanks",
        statement_signature(r"201[6-8]"),
        statement_columns(Density.SPARSE, DashMeaning.NO_VALUE),
        (date(2015, 7, 1), date(2018, 6, 30)),
    ),
    Era(
        "ruled_with_blanks_and_zeros",
        statement_signature(r"2019|20[2-9]\d"),
        statement_columns(Density.SPARSE, DashMeaning.ZERO),
        (date(2018, 7, 1), None),
    ),
)
_MONEY = ("actual", "original_budget", "current_estimate", "budget", "increase")
TOTAL = RowKey.of(line="total")

SCAN_SUB_BANNERS = (r"Federal:", r"State:", r"Other Governments:")

_ABSENT, _PRESENT = Values.ABSENT, Values.PRESENT
_HEADING, _ITEM, _MEMO = RowKind.HEADING, RowKind.ITEM, RowKind.MEMO
_SUBTOTAL = RowKind.SUBTOTAL
_LINE_TOTAL = (("line", "total"),)
_LINE_SUBTOTAL = (("line", "subtotal"),)
_AGENCY_LINE = ("line", "agency")

# BIB-Q43: the taxes that one owner prints beside another, each with a Subtotal that names none, the
# Hotel Room Rental Tax fund's from FY2010 and the Transportation Fund's from FY2024.
_LEVIES = (
    ("hotel_room_rental_tax", "Hotel Room Rental Tax"),
    ("hospitality_promotion_tax", "Hospitality Promotion Tax"),
    ("tourism_and_marketing_tax", "Tourism & Marketing Tax"),
    ("parking_tax", "Parking Tax"),
    ("valet_parking_tax", "Valet Parking Tax"),
)
# BIB-Q43: the taxes that group D of the General Fund's outline prints on several lines, with a
# Subtotal that names the tax in some books: "Subtotal Sales Tax" from FY2019, and "Subtotal Real
# Property Transfer Tax" in FY2021.
_SPLIT_TAXES = (
    ("sales", "Sales", "Sales Tax"),
    ("transfer", "Real Property Transfer", "Real Property Transfer Tax"),
)
_GROUPS = (
    "Real Property|Wage and Earnings|Business Taxes|Other Taxes|Data Warehouse Project"
    "|Sweetened Beverage Tax"
)
_GROUP_TAXES = "Business Privilege|Business Income & Receipts|Net Profits|Additional Tax Collection"
_SLOTS = (
    "recap",
    "summary",
    "agency",
    "group",
    "tax",
    "refine",
    *(slot for slot, _, _ in _SPLIT_TAXES),
    *(slot for slot, _ in _LEVIES),
)


def _outline_rules(heading: Style) -> tuple[RowRule, ...]:
    """Return the rules of the General Fund's taxes, whose letters and numbers `_PREFIX` takes."""
    return (
        RowRule("group", _HEADING, rf"(?:{_GROUPS})$", _ABSENT, heading, opens="group"),
        RowRule(
            "group_tax",
            _HEADING,
            rf"(?:{_GROUP_TAXES})$",
            _ABSENT,
            heading,
            within="group",
            opens="tax",
        ),
        RowRule(
            "business_taxes",
            _SUBTOTAL,
            r"Total,? Business Taxes$",
            closes=("group",),
            key=("group",),
            fixed=_LINE_SUBTOTAL,
        ),
        *(
            rule
            for slot, first, subtotal in _SPLIT_TAXES
            for rule in (
                RowRule(
                    slot,
                    _ITEM,
                    f"{first}$",
                    within="group",
                    opens=slot,
                    key=("group", "label"),
                ),
                RowRule(
                    f"{slot}_subtotal",
                    _SUBTOTAL,
                    f"Subtotal {subtotal}$",
                    closes=(slot,),
                    key=("group",),
                    fixed=(("line", f"subtotal_{slot}"),),
                ),
            )
        ),
        RowRule(
            "group_tax_subtotal",
            _SUBTOTAL,
            r"Subtotal$",
            within="tax",
            closes=("tax",),
            key=("group", "tax"),
            fixed=_LINE_SUBTOTAL,
        ),
        RowRule(
            "group_subtotal",
            _SUBTOTAL,
            r"Subtotal$",
            within="group",
            closes=("group",),
            key=("group",),
            fixed=_LINE_SUBTOTAL,
        ),
    )


def _levy_rules() -> tuple[RowRule, ...]:
    return tuple(
        rule
        for slot, name in _LEVIES
        for rule in (
            RowRule(
                slot,
                _ITEM,
                f"{name} - Current$",
                within="agency",
                opens=slot,
                key=("agency", "label"),
            ),
            RowRule(
                f"{slot}_subtotal",
                _SUBTOTAL,
                r"Subtotal$",
                within=slot,
                closes=(slot,),
                key=("agency",),
                fixed=(*_LINE_SUBTOTAL, ("tax", slot)),
            ),
        )
    )


def _rules(refinement: Style, banner: Style) -> tuple[RowRule, ...]:
    """Return the rules of a schedule, with the styles that tell a refining name and an owner."""
    revenue = (
        "(?:Taxes|Locally Generated Non-Tax Revenues?|Revenue from Other (?:Governments|Funds))"
    )
    source = r"(?!(?:Sub)?total\b).+"
    return (
        # BIB-Q71: page 52 of the FY2018 book prints the Grants schedule's total, then a "Summary"
        # of it by source that ends in the same total, where every other book prints a subtotal and
        # the sources under it.
        RowRule(
            "summary_total",
            _MEMO,
            f"Total,? {revenue}$",
            within="summary",
            fixed=(("line", "summary_total"),),
        ),
        RowRule(
            "total", RowKind.TOTAL, f"Total,? {revenue}$", closes=AllSlots(), fixed=_LINE_TOTAL
        ),
        RowRule(
            "all_owners",
            _SUBTOTAL,
            f"Subtotal,? {revenue}$",
            closes=AllSlots(),
            fixed=_LINE_SUBTOTAL,
        ),
        RowRule("recap", _HEADING, r"Totals$", _ABSENT, banner, opens="recap"),
        RowRule("summary", _HEADING, r"Summary$", _ABSENT, banner, opens="summary"),
        *_outline_rules(banner),
        *_levy_rules(),
        RowRule(
            "subtotal",
            _SUBTOTAL,
            r"Subtotal$",
            within="agency",
            closes=("agency",),
            key=("agency",),
            fixed=_LINE_SUBTOTAL,
        ),
        RowRule(
            "refinement",
            _HEADING,
            f"(?:{'|'.join(SCAN_SUB_BANNERS)})$",
            _ABSENT,
            refinement,
            within="agency",
            opens="refine",
        ),
        # BIB-Q70: page 55 of the FY2010 book and page 59 of the FY2016 book add up the federal
        # sources of Aviation on a line with no label.
        RowRule(
            "refined_subtotal",
            _SUBTOTAL,
            r"$",
            within="refine",
            closes=("refine",),
            key=("agency", "refine"),
            fixed=_LINE_SUBTOTAL,
        ),
        RowRule("owner", _HEADING, r".+", _ABSENT, banner, opens="agency"),
        *(
            RowRule("source", _ITEM, source, within=slots[-1], key=(*slots, "label"))
            for slots in (("agency", "refine"), ("group", "tax"), ("group",), ("agency",))
        ),
        RowRule(
            "recap_of_pica",
            _MEMO,
            r"PICA City Account$",
            within="recap",
            key=("label",),
            fixed=(("line", "recap"),),
        ),
        RowRule(
            "recap_line",
            _MEMO,
            r"(?:Federal|State|Other Governments|Standby Appropriations)$",
            key=("label",),
            fixed=(("line", "recap"),),
        ),
        RowRule(
            "no_owner",
            _ITEM,
            r"(?:Other Adjustments|Other Authorized Adjustments|PICA City Account"
            r"|PICA ?- ?(?:Excess Interest Earnings|J\.P\. Morgan Settlement)"
            r"|Fund Balance Adjustment)$",
            key=("label",),
        ),
        # BIB-Q21: the Grants schedule of a fund's own revenue prints one line for each department.
        RowRule("agency_line", _ITEM, source, key=("label",), fixed=(_AGENCY_LINE,)),
    )


# BIB-Q26: a line's number, and the letter or number of its place in the outline of the General
# Fund's taxes, which changes from book to book: "6. Real Property Transfer (Homestead)" is 5. in
# FY2021. "911 Surcharge" is a source of the Grants Revenue Fund.
_PREFIX = r"(?!911$)\d{1,3}|\d{1,2}\.|[A-Za-z]\."
# BIB-Q21, BIB-Q24: the notes at a page's foot, and "Licenses & Permits:", which heads some of a
# department's sources and prints no word where they end (FY2009 page 24 to FY2025).
_DROP = (r"^\*{0,2}N(?:OTE|ote)\*{0,2}:", r"^Licenses & Permits:$")
TEXT_GRAMMAR = RowGrammar(TABLE, _SLOTS, _rules(Style.NOT_BOLD, Style.BOLD), _DROP)
SCAN_GRAMMAR = RowGrammar(TABLE, _SLOTS, _rules(Style.ANY, Style.ANY), _DROP)


def grammar_for(page: Page) -> RowGrammar:
    """Return the rules that read a schedule page: `TEXT_GRAMMAR` where a word of it is bold.

    The pages of the FY2021 book, four pages of the FY2022 book and every page of a scan print no
    bold word, so `SCAN_GRAMMAR` reads them, which tells an owner's name from a refining name by
    `SCAN_SUB_BANNERS`.
    """
    return TEXT_GRAMMAR if any(word.bold for word in page.words) else SCAN_GRAMMAR


def measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the six columns of a schedule, each a flow of its fiscal year."""
    return MeasureSet(statement_measures(scope, Basis.FLOW))


def checks_for(era: str, period: Period) -> CheckSet:
    """Declare the sums of a schedule, each exact.

    Each subtotal and total adds up the rows under it, and in each row the change is the budget
    less the estimate. No sum reads a percent. `recap_checks` holds the sums of the two recaps.
    """
    return (
        declare(TABLE, tolerance=EXACT)
        .add(ChildrenSum("rows_add_up", parents=Kinds((_SUBTOTAL, RowKind.TOTAL)), columns=_MONEY))
        .add(RowDifference("increase", "budget", "current_estimate", "increase"))
    )


_RECAP = (("line", "recap"),)
_SUMMARY_TOTAL = RowKey.of(line="summary_total")
_AUTHORIZED = RowKey.of(label="other authorized adjustments")


def recap_checks(tables: Sequence[Table]) -> CheckSet:
    """Declare that the recap of a schedule by source adds up to the schedule's total.

    The General Fund and the Grants Revenue Fund end their schedules of revenue from other
    governments with one line for each source over all owners. A recap adds into no row, since the
    owners' rows hold the same money, so no `ChildrenSum` reads it. A column whose recap prints
    a dash of no value is left out, as the actual of the Grants schedules to FY2016 is, and so is
    a blank cell of one.
    """
    checks = declare("bib_revenue_schedule_recap", tolerance=EXACT)
    for table in tables:
        if table.id.name != TABLE:
            continue
        recap = [row for row in table.rows if set(_RECAP) <= set(row.key.parts)]
        for at, column in enumerate(each.name for each in table.columns):
            if column not in _MONEY or not recap:
                continue
            added = [row for row in (*recap, table.row(_AUTHORIZED)) if row is not None]
            printed = [row for row in added if not isinstance(row.cells[at], Blank)]
            if any(_prints_no_value(row.cells[at]) for row in printed):
                continue
            for total in (TOTAL, _SUMMARY_TOTAL):
                if table.row(total) is not None:
                    checks = checks.add(
                        CellsEqual(
                            "recap_adds_up",
                            (CellSel(table.id, total, column),),
                            tuple(CellSel(table.id, row.key, column) for row in printed),
                        )
                    )
    return checks


def _prints_no_value(cell: Cell) -> bool:
    return isinstance(cell, Dash) and cell.meaning is DashMeaning.NO_VALUE


def _banner(page: PageLines, place: StatementPage) -> tuple[TableId | Finding, frozenset[str]]:
    """Return the schedule that a page's banner names (BIB-Q18), and the ids of the notes used.

    The letter and number beside the category are not read, since seven text pages print those of
    another fund or category (BIB-Q68).
    """
    banner = _BANNER.search(lines_text(page.lines))
    if banner is None:
        message = "it prints no fund and category over its captions"
        return place.block("unknown_schedule", message), frozenset()
    fund, used = statement_fund(place, banner["fund"], banner["code"])
    if isinstance(fund, Finding):
        return fund, used
    return TableId(TABLE, ((FUND, fund), (CATEGORY, dict(CATEGORIES)[banner["category"]]))), used


_UPPER_LINES = compile(
    r"Services performed (?:&|and) costs? borne by the|Water & sewer charges for City facilities"
    r"|Various Watershed Assessment and"
)


# BIB-Q74: two owners' lines of the FY2027 book print a word beside the name.
WORDS_BESIDE_OWNERS = Period(date(2026, 7, 1), date(2027, 6, 30))


def _owner_line(raw: RawRow, place: StatementPage) -> tuple[RawRow, tuple[Finding, ...]]:
    """Read a line that prints an owner's name alone and a word that is no value of it.

    It runs in the book of `WORDS_BESIDE_OWNERS` alone. "Pennsylvania Intergovernmental Cooperation
    Authority" runs into the first column on page 26, so its last word joins the label. "Parks &
    Recreation" on page 19 prints an "n/a" under the percent with no amount for it to be the change
    of, so the word leaves the row, a WARN ``stray_word``.
    """
    empty = tuple((column, ()) for column, _ in raw.cells)
    match [(column, words) for column, words in raw.cells if words]:
        case [("actual", words)] if all(word.text.isalpha() for word in words):
            return replace(raw, cells=empty, label_words=(*raw.label_words, *words)), ()
        case [("percent", (word,))] if word.text == "n/a":
            message = f"{word.text!r} stands under the percent on a line with no amount"
            finding = replace(place.block("stray_word", message), severity=Severity.WARN)
            return replace(raw, cells=empty), (finding,)
        case _:
            return raw, ()


def schedule_lines(
    raws: Sequence[RawRow], ctx: ParseContext
) -> tuple[tuple[RawRow, ...], tuple[Finding, ...]]:
    """Return a schedule's lines as either grammar reads them, one for each source.

    A label that wraps joins its upper line to the line under it, which prints the values. The
    upper line prints no value and is not bold, as "State:" is, so its words tell it
    (`_UPPER_LINES`). In the FY2027 book `_owner_line` reads an owner's line that prints a word
    beside the name. In any other book such a line stays as it prints and stops the parse.

    Returns
    -------
    tuple[tuple[RawRow, ...], tuple[Finding, ...]]
        The lines in print order, and the findings of `_owner_line`.
    """
    repaired = WORDS_BESIDE_OWNERS.holds(ctx.period.end)
    read = [
        _owner_line(raw, StatementPage(TABLE, ctx, raw.page)) if repaired else (raw, ())
        for raw in raws
    ]
    joined: list[RawRow] = []
    for raw, _ in read:
        upper = joined[-1] if joined else None
        if (
            upper is not None
            and not upper.has_values()
            and _UPPER_LINES.fullmatch(" ".join(word.text for word in upper.label_words))
        ):
            joined[-1] = join_rows(upper, raw)
        else:
            joined.append(raw)
    return tuple(joined), tuple(finding for _, found in read for finding in found)


@dataclass(frozen=True, slots=True)
class _OwnerChange:
    """An owner's lines that the books go on to print under another owner, with their money.

    Attributes
    ----------
    last_fy : int
        The last book that prints the lines under `older`. A later book that prints `older` again,
        as FY2026 does the Office of Education, prints lines of its own.
    older : str
        The id of the owner that the books to `last_fy` print.
    newer : str
        The id of the owner that the next book prints, which the key of each line takes.
    schedules : tuple[tuple[str, str], ...]
        The fund and the category of each schedule where the money shows the change.
    lines : tuple[tuple[str, str], ...]
        The key part of each line that moved beside its owner, or none where every line did.
    """

    last_fy: int
    older: str
    newer: str
    schedules: tuple[tuple[str, str], ...]
    lines: tuple[tuple[str, str], ...] = ()


_OWN_REVENUE = "locally_generated_non_tax"
_GOVERNMENTS = "revenue_from_other_governments"
# BIB-Q77: the owners that change between two books while the money carries across, as the budget of
# the one and the original budget of the other. A schedule where no money does keeps two owners.
_OWNER_CHANGES = (
    # 250 (page 25 of both books), 80 (page 46), 15,000 (page 51) and 17,903 (page 59).
    _OwnerChange(
        2009,
        "phl_group_city_representative_commerce",
        "phl_dept_commerce",
        (
            ("phl_fund_general", _OWN_REVENUE),
            ("phl_fund_hotel_tax", _OWN_REVENUE),
            ("phl_fund_grants_revenue", _GOVERNMENTS),
            ("phl_fund_community_development", _GOVERNMENTS),
        ),
    ),
    # 339,644 (page 54) and 2,500 (page 55).
    _OwnerChange(
        2009,
        "phl_group_city_representative_commerce",
        "phl_dept_aviation",
        (("phl_fund_aviation", _OWN_REVENUE), ("phl_fund_aviation", _GOVERNMENTS)),
    ),
    # BIB-Q49: 185 and 200 (page 23 of FY2010 and page 27 of FY2011), and 49 (pages 48 and 57).
    _OwnerChange(
        2010,
        "phl_dept_fairmount_park",
        "phl_dept_parks_and_recreation",
        (("phl_fund_general", _OWN_REVENUE), ("phl_fund_grants_revenue", _OWN_REVENUE)),
    ),
    # BIB-Q49: 6,599 and 1,078 (page 50 of FY2010 and page 59 of FY2011). The two schedules above
    # print lines of Recreation beside those of Fairmount Park to FY2010, so Recreation keeps its
    # own id there.
    _OwnerChange(
        2010,
        "phl_dept_recreation",
        "phl_dept_parks_and_recreation",
        (("phl_fund_grants_revenue", _GOVERNMENTS),),
    ),
    # 397 (page 50 of FY2020 and page 52 of FY2021).
    _OwnerChange(
        2020,
        "phl_dept_office_of_education",
        "phl_dept_office_of_children_and_families",
        (("phl_fund_grants_revenue", _GOVERNMENTS),),
    ),
    # 125 (page 33), 10,524 (page 34), 600 (page 36), 34,000 (page 37), 3,680 (page 45), 122,237
    # (page 46), 8,640 (page 68) and 3,325 (page 69). The General Fund has no budget to carry, and
    # the estimates of 14 and 27 of the FY2025 book are the actuals of FY2026 (page 24 of both).
    _OwnerChange(
        2025,
        "phl_group_streets_sanitation",
        "phl_dept_streets",
        (
            ("phl_fund_general", _GOVERNMENTS),
            ("phl_fund_county_liquid_fuels", _OWN_REVENUE),
            ("phl_fund_county_liquid_fuels", _GOVERNMENTS),
            ("phl_fund_special_gasoline_tax", _OWN_REVENUE),
            ("phl_fund_special_gasoline_tax", _GOVERNMENTS),
            ("phl_fund_grants_revenue", _OWN_REVENUE),
            ("phl_fund_grants_revenue", _GOVERNMENTS),
            ("phl_fund_transportation", _OWN_REVENUE),
            ("phl_fund_transportation", _GOVERNMENTS),
        ),
    ),
    # 23,060 (page 19). The other lines of Streets, its permits and fees, moved to the
    # Transportation Fund in FY2024.
    _OwnerChange(
        2025,
        "phl_group_streets_sanitation",
        "phl_dept_streets_sanitation",
        (("phl_fund_general", _OWN_REVENUE),),
        (
            ("label", "collection fees housing authority"),
            ("label", "commercial property collection fee"),
            ("label", "disposal of salvage recyclables"),
            ("label", "disposal of salvage recycling"),
            ("label", "other"),
            ("line", "subtotal"),
        ),
    ),
)


# BIB-Q77: the sources that books print under two labels, by the owner that their keys take, each
# with the label its key takes. Each carries its money across: the budget of the last book with the
# first label is the original budget of the first book with the second. Three have no budget to
# carry: the S.S.I. payments and the aid to needy families, which budget nothing in both books, and
# the FEMA reimbursements, plural in FY2023 and singular in FY2026. Two labels with nothing to show
# that they are one source stay two, as "Reimbursement - SCAAP Program" of FY2010 page 28 and "State
# Criminal Alien Assist. Program" of FY2016 page 32 do.
_WATER_CHARGES = "water and sewer charges for city facilities"
_FOR_THE_GENERAL_FUND = "services performed and costs borne by the general fund"
_RELABELED = (
    # FY2009 to FY2010: 28,000.
    ("phl_fund_general", f"{_WATER_CHARGES} and fire protection servcie", _WATER_CHARGES),
    # FY2010 to FY2011: 300. FY2011 to FY2012: 200, 2,780 and 4,000.
    ("phl_dept_prisons", "work release board receipts", "work release board fees"),
    (
        "phl_dept_finance",
        "reimbursement of prior year expenditures",
        "reimbursement prior year expenditures",
    ),
    ("phl_dept_revenue", "gaminig fees", "gaming fees moved to rev from other govts"),
    # FY2012 to FY2013: 3,000, 1,100, none, none, 200, 308, 1,300, 3,000, 2,422, 5,420 with 4,436
    # of the State's, 32,000, 250 and 3,000. The FY2014 book prints Airport Security Projects again.
    (
        "phl_dept_streets_sanitation",
        "disposal of salvage recyclables",
        "disposal of salvage recycling",
    ),
    (
        "phl_dept_public_property",
        "prior year reimbursements",
        "prior year refunds reimbursements",
    ),
    (
        "phl_dept_human_services",
        "payments for children s care s s i",
        "payments for children s care",
    ),
    (
        "phl_dept_human_services",
        "temporary assistance to needy families tanf",
        "temporary assistance to needy families",
    ),
    ("phl_dept_prisons", "work release board increase", "work release board fees"),
    ("phl_dept_prisons", "inmate account fee", "inmate account fees"),
    (
        "phl_dept_office_of_homeless_services",
        "payments for patient s care riverview",
        "payments for patient s care",
    ),
    ("phl_dept_sheriff", "sheriff fees writs etc", "sheriff fees"),
    ("phl_dept_public_health", "medicare outpatient", "medicare outpatient health centers"),
    (
        "phl_dept_public_health",
        "medical assistance outpatient",
        "medical assistance outpatient health centers",
    ),
    (
        "phl_dept_revenue",
        "parking authority violation fines net",
        "ppa parking violation fines on st",
    ),
    (
        "phl_dept_human_relations_commission",
        "reimbursement deferred cases eeoc",
        "reimbursement deferred eeoc cases",
    ),
    ("phl_dept_aviation", "airport security", "airport security projects"),
    # FY2014 to FY2015: 500.
    ("phl_dept_managing_directors_office", "dog licenses", "licenses animal control"),
    # FY2017 to FY2018: 6,929. FY2018 to FY2019: 9,046, and 32,392 of the water charges. FY2023 to
    # FY2024: 7,614.
    (
        "phl_fund_water",
        _FOR_THE_GENERAL_FUND,
        f"{_FOR_THE_GENERAL_FUND} and payment in lieu of taxes",
    ),
    ("phl_fund_general", f"{_WATER_CHARGES} and fire protection service", _WATER_CHARGES),
    # FY2021 to FY2022: 61,277.
    (
        "phl_dept_public_health",
        "payments for patient care health ctrs",
        "payments for patient care health ctrs pnh",
    ),
    # FY2025 to FY2026: 25 of the Transportation Fund, and 2,115.
    ("phl_dept_streets", "prior year reimbursements", "other"),
    (
        "phl_dept_managing_directors_office",
        "emergency management performance",
        "emergency management",
    ),
    ("phl_dept_managing_directors_office", "fema reimbursements", "fema reimbursement"),
)
_ONE_LINE = (
    *(
        (RowKey.of(agency=owner, label=printed), RowKey.of(agency=owner, label=label))
        for owner, printed, label in _RELABELED
    ),
    # FY2016 to FY2017: 5,700.
    (
        RowKey.of(group="data warehouse project", tax="additional tax collection", label="prior"),
        RowKey.of(group="data warehouse project", label="prior"),
    ),
    # FY2017 to FY2018: 46,183.
    (
        RowKey.of(group="sweetened beverage tax", label="current"),
        RowKey.of(group="other taxes", label="philadelphia beverage"),
    ),
    # BIB-Q77, FY2012 to FY2013: 9,750. FY2018 to FY2019: 6,800. The books between print it under
    # First Judicial District, over the Clerk of Courts.
    (
        RowKey.of(agency="phl_dept_first_judicial_district", label="traffic court fines"),
        RowKey.of(
            agency="phl_dept_first_judicial_district_traffic_court", label="traffic court fines"
        ),
    ),
    # FY2019 to FY2020: 16,898.
    (
        RowKey.of(group="other taxes", label="real property transfer sdp homestead"),
        RowKey.of(group="other taxes", label="real property transfer homestead"),
    ),
)


def _key_of_line(key: RowKey, table: TableId, fiscal_year: int) -> RowKey:
    """Return the one key of a source that books print under two owners or two labels.

    The key takes the newer owner's id first and then the one label, and keeps its refinement.
    """
    schedule = table.part(FUND), table.part(CATEGORY)
    for change in _OWNER_CHANGES:
        if (
            schedule in change.schedules
            and fiscal_year <= change.last_fy
            and ("agency", change.older) in key.parts
            and (not change.lines or set(change.lines) & set(key.parts))
        ):
            key = RowKey.of(**{**dict(key.parts), "agency": change.newer})
    refine = tuple(part for part in key.parts if part[0] == "refine")
    source = tuple(part for part in key.parts if part[0] != "refine")
    return next(
        (RowKey((*one.parts, *refine)) for old, one in _ONE_LINE if old.parts == source), key
    )


def _owner_of(
    category: str, scope: LookupScope, ctx: ParseContext
) -> Callable[[Label], Resolution]:
    """Return how the owners of a category's schedules resolve.

    What other funds pay is under the fund that pays it, but for the Streets Department and the
    Office of Housing, which three schedules name in place of a fund (FY2016 page 56). Every other
    category names a department, and Water is both.
    """
    funds = category == "revenue_from_other_funds"
    kinds = (EntityKind.FUND, EntityKind.DEPARTMENT) if funds else (EntityKind.DEPARTMENT,)

    def find(label: Label) -> Resolution:
        found = (resolve(ctx.registry, kind, label, scope) for kind in kinds)
        return next((each for each in found if not isinstance(each, Unknown)), Unknown(label.text))

    return find


def _named_agencies(rows: Sequence[KeyedRow]) -> tuple[KeyedRow, ...]:
    """Key each line that is a department of its own by its label, as an owner's rows are."""
    return tuple(
        replace(row, key=RowKey.of(agency=row.label.norm)) if _AGENCY_LINE in row.key.parts else row
        for row in rows
    )


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read one table for each fund and category, whose pages follow one another (BIB-Q19).

    Returns
    -------
    ParseResult
        `Parsed` with the tables and their cuts in page order, every finding, sorted, and the ids
        of the records used. `Failed` when a page names no fund or no category, when the pages of
        one schedule do not follow one another, a BLOCK ``several_runs``, when a cut stops, when an
        owner names no entity of the registry, a BLOCK ``unknown_department``, since its rows'
        keys need the id, or when an assembly builds no table.
    """
    schedules: dict[TableId, list[PageLines]] = {}
    listed, declared = statement_pages(doc, ctx, TABLE, TITLE)
    used = set(declared)
    for page in listed:
        place = StatementPage(TABLE, ctx, page.number)
        table, corrected = _banner(page, place)
        if isinstance(table, Finding):
            return Failed((table,))
        run = schedules.setdefault(table, [])
        if run and run[-1].number != page.number - 1:
            message = f"an earlier page prints the schedule {table}"
            return Failed((place.block("several_runs", message),))
        lines, dropped = drop_noted_lines(page.lines, ctx.notes, page.number)
        run.append(replace(page, lines=lines))
        used |= dropped | corrected
    grammars = {page.number: grammar_for(page) for page in doc.pages}
    layout_body = statement_body(_DROP, _PREFIX)
    tables: list[Table] = []
    cuts: list[CutPages] = []
    findings: list[Finding] = []
    for table, pages in schedules.items():
        layout = Layout(TABLE, ERAS, layout_body, number_lanes(pages))
        cut = cut_pages(layout, pages, ctx.period.end)
        if isinstance(cut, Finding):
            return Failed((cut,))
        for page in cut.pages:
            place = StatementPage(TABLE, ctx, page.number)
            misprinted, noted = caption_findings(place, page.binding)
            findings += misprinted
            used |= noted
        raws, dropped_words = schedule_lines(cut.raws, ctx)
        bold = all(grammars[page.number] is TEXT_GRAMMAR for page in pages)
        matched = read_grammar(raws, TEXT_GRAMMAR if bold else SCAN_GRAMMAR)
        scope = LookupScope(TABLE, ctx.fiscal_year, doc.sha256)
        find = _owner_of(table.part(CATEGORY), scope, ctx)
        rows, linked = link_sections(_named_agencies(matched.rows), "agency", scope, find)
        unknown = [each for each in linked if each.code == "unknown_department"]
        lines = [
            replace(
                row,
                key=_key_of_line(row.key, table, ctx.fiscal_year),
                parent=row.parent and _key_of_line(row.parent, table, ctx.fiscal_year),
            )
            for row in rows
        ]
        built = assemble(table, cut, lines, ctx.cell_records)
        findings += (
            *cut.findings,
            *dropped_words,
            *matched.findings,
            *(each for each in linked if each not in unknown),
            *(replace(each, severity=Severity.BLOCK) for each in unknown),
            *built.findings,
            *stray_findings(raws),
        )
        if unknown or built.table is None:
            return Failed(tuple(sorted(findings)))
        blanks, excused = blank_cells(built.table, ctx.notes)
        findings += blanks
        used |= built.used | excused
        tables.append(built.table)
        cuts.append(cut)
    return Parsed(tuple(tables), tuple(cuts), tuple(sorted(findings)), frozenset(used))
