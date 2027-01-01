from collections.abc import Callable
from dataclasses import replace

import pytest
from hypothesis import given
from hypothesis import strategies as st
from packages.checkedtables.tests.grid import ERA, ON, grid_page, header, values

from checkedtables.grammar import (
    AllSlots,
    Occurrences,
    RowGrammar,
    RowRule,
    Style,
    Values,
    read_grammar,
)
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.rows import RawRow, RowMatch
from checkedtables.table import RowKey, RowKind, Severity
from checkedtables.words import Word

SHA = Sha256("a" * 64)
BOX = Box(0.0, 0.0, 6.0, 12.0)
HEADING, ITEM, SUBTOTAL, TOTAL = RowKind.HEADING, RowKind.ITEM, RowKind.SUBTOTAL, RowKind.TOTAL
PRESENT, ABSENT = Values.PRESENT, Values.ABSENT

CATEGORY = (
    r"(Taxes|Locally\s+Generated\s+Non\s?-?\s?Tax\s+Revenues?"
    r"|Revenues?\s+from\s+Other\s+(Governments|Funds)(\s+of\s+the\s+City)?)$"
)
SUPP_RULES = (
    RowRule(
        "grand_total",
        TOTAL,
        r"Total\s+Net\s+Revenues?$",
        values=PRESENT,
        closes=AllSlots(),
        fixed=(("line", "total_net_revenue"),),
    ),
    RowRule(
        "category_total",
        TOTAL,
        r"Total\s+(?!Net\b)",
        values=PRESENT,
        closes=("category",),
        key=("category",),
        fixed=(("line", "total"),),
    ),
    RowRule(
        "subtotal",
        SUBTOTAL,
        r"Sub\s*-?\s*Total$",
        values=PRESENT,
        closes=("department",),
        key=("category", "department"),
        fixed=(("line", "subtotal"),),
    ),
    RowRule("category", HEADING, CATEGORY, values=ABSENT, opens="category"),
    RowRule("department", HEADING, r".+", values=ABSENT, opens="department"),
    RowRule("source", ITEM, r".+", values=PRESENT, key=("category", "department", "label")),
)
BOLD_PARENT = RowRule(
    "bold_department",
    SUBTOTAL,
    r".+",
    values=PRESENT,
    style=Style.BOLD,
    opens="department",
    key=("category", "label"),
    fixed=(("line", "department_total"),),
)
SUPP = RowGrammar("supplemental_revenues", slots=("category", "department"), rules=SUPP_RULES)
SUPP_WATER = replace(SUPP, rules=(*SUPP_RULES[:4], BOLD_PARENT, *SUPP_RULES[4:]))
GRAND_NET = RowKey.of(line="total_net_revenue")

VENDORS = RowGrammar(
    "qsmr_vendor_payments",
    slots=(),
    repeats=Occurrences(block="root"),
    rules=(
        RowRule(
            "grand_total",
            TOTAL,
            r"(Grand\s+)?Total\b",
            values=PRESENT,
            closes=AllSlots(),
            fixed=(("line", "total"),),
        ),
        RowRule(
            "subtotal",
            SUBTOTAL,
            r"Sub\s*-?\s*Total\b",
            values=PRESENT,
            closes=AllSlots(),
            fixed=(("line", "subtotal"),),
        ),
        RowRule(
            "other",
            ITEM,
            r"(All\s+)?Other\s+Payments\b",
            values=PRESENT,
            fixed=(("line", "other_payments"),),
        ),
        RowRule("void", RowKind.MEMO, r".*\bVOID\b", key=("label",), fixed=(("status", "void"),)),
        RowRule("vendor", ITEM, r".+", values=PRESENT, key=("label",)),
    ),
)

BIB = RowGrammar(
    "bib_history",
    slots=("dept",),
    rules=(
        RowRule(
            "grand_total",
            TOTAL,
            r"Total,?\s+General\s+Fund$",
            values=PRESENT,
            closes=AllSlots(),
            fixed=(("line", "total_general_fund"),),
        ),
        RowRule(
            "total",
            TOTAL,
            r"Total$",
            values=PRESENT,
            closes=("dept",),
            key=("dept",),
            fixed=(("line", "total"),),
        ),
        RowRule(
            "personal_services",
            ITEM,
            r"Personal\s+Services$",
            values=PRESENT,
            key=("dept",),
            fixed=(("class", "personal_services"),),
        ),
        RowRule(
            "purchase_of_services",
            ITEM,
            r"Purchase\s+of\s+Services$",
            values=PRESENT,
            key=("dept",),
            fixed=(("class", "purchase_of_services"),),
        ),
        RowRule("heading", HEADING, r".+", values=ABSENT, opens="dept"),
    ),
)

DEPT = RowGrammar(
    "t",
    slots=("dept",),
    rules=(
        RowRule(
            "grand",
            TOTAL,
            r"grand total$",
            values=PRESENT,
            closes=AllSlots(),
            fixed=(("line", "grand"),),
        ),
        RowRule(
            "subtotal",
            SUBTOTAL,
            r"sub-total$",
            values=PRESENT,
            closes=("dept",),
            key=("dept",),
            fixed=(("line", "subtotal"),),
        ),
        RowRule("note", HEADING, r"note\b", key=("label",)),
        RowRule("memo", RowKind.MEMO, r"memo\b", key=("label",)),
        RowRule("civilian", RowKind.BREAKDOWN, r"civilian$", values=PRESENT, key=("dept", "label")),
        RowRule(
            "owner",
            SUBTOTAL,
            r".+",
            values=PRESENT,
            style=Style.BOLD,
            opens="dept",
            key=("dept",),
            fixed=(("line", "dept_total"),),
        ),
        RowRule("dept", HEADING, r".+", values=ABSENT, opens="dept"),
        RowRule("item", ITEM, r".+", values=PRESENT, key=("label",)),
    ),
)
GRAND = RowKey.of(line="grand")

TWO = RowGrammar(
    "t",
    slots=("fund", "dept"),
    rules=(
        DEPT.rules[0],
        RowRule(
            "fund_total",
            TOTAL,
            r"fund total$",
            values=PRESENT,
            closes=("fund",),
            key=("fund",),
            fixed=(("line", "total"),),
        ),
        RowRule(
            "all_funds",
            TOTAL,
            r"all funds$",
            values=PRESENT,
            closes=("fund",),
            fixed=(("line", "all_funds"),),
        ),
        DEPT.rules[1],
        RowRule("fund", HEADING, r"fund\b", values=ABSENT, opens="fund"),
        RowRule("dept", HEADING, r".+", values=ABSENT, opens="dept"),
        RowRule("item", ITEM, r".+", values=PRESENT, key=("label",)),
    ),
)

SUPP_LAYOUT = Layout(
    "supplemental_revenues",
    (ERA,),
    BodyRule(start=lambda line: line.text == "Taxes", stop=None),
)


def row(label: str, *amounts: str, page: int = 1, bold: bool | None = False) -> RawRow:
    texts = (*label.split(), *amounts)
    words = tuple(
        Word(WordRef(SHA, page, index), text, BOX, bold, 12.0, None)
        for index, text in enumerate(texts)
    )
    split = len(label.split())
    return RawRow(page, (), words[:split], (("amount", words[split:]),), (), bold, 0.0)


def cut(*pages: tuple[str, ...], scan: bool = False) -> tuple[RawRow, ...]:
    marker = "#ocr\n" if scan else ""
    laid_out = tuple(
        grid_page(number, marker + "\n".join((header(), *lines)))
        for number, lines in enumerate(pages, 1)
    )
    result = cut_pages(SUPP_LAYOUT, laid_out, ON)
    assert isinstance(result, CutPages), result
    return result.raws


def money(label: str) -> str:
    return values(label, "1", "2", "3", "4", "5")


def placed(matched: RowMatch) -> list[tuple[str, RowKey, RowKey | None]]:
    return [(r.label.text, r.key, r.parent) for r in matched.rows]


def found(matched: RowMatch) -> list[tuple[Severity, str, str, int | None]]:
    return [(f.severity, f.code, f.subject, f.page) for f in matched.findings]


def sub(dept: str) -> RowKey:
    return RowKey.of(dept=dept, line="subtotal")


def label(text: str) -> RowKey:
    return RowKey.of(label=text)


def test_a_row_takes_the_first_rule_whose_pattern_values_and_style_match() -> None:
    grammar = RowGrammar(
        "t",
        slots=(),
        rules=(
            RowRule("total", TOTAL, r"total\b", values=PRESENT, fixed=(("line", "total"),)),
            RowRule(
                "services",
                ITEM,
                r"personal\s+services$",
                values=PRESENT,
                fixed=(("line", "personal_services"),),
            ),
            RowRule(
                "banner",
                SUBTOTAL,
                r".+",
                values=PRESENT,
                style=Style.BOLD,
                key=("label",),
                fixed=(("weight", "bold"),),
            ),
            RowRule("item", ITEM, r".+", values=PRESENT, key=("label",)),
            RowRule("refine", HEADING, r".+", values=ABSENT, style=Style.NOT_BOLD, key=("label",)),
            RowRule("note", RowKind.MEMO, r".+", values=ABSENT, key=("label",)),
        ),
    )
    lines = (
        row("TOTAL", "9"),
        row("Grand Total", "9"),
        row("Personal Services (1)", "3"),
        row("Parks", "4", bold=True),
        row("Roads", "5"),
        row("Federal:"),
        row("Health", bold=True),
    )
    matched = read_grammar(lines, grammar)
    assert matched.findings == ()
    assert [(r.kind, r.key) for r in matched.rows] == [
        (TOTAL, RowKey.of(line="total")),
        (ITEM, label("grand total")),
        (ITEM, RowKey.of(line="personal_services")),
        (SUBTOTAL, RowKey.of(label="parks", weight="bold")),
        (ITEM, label("roads")),
        (HEADING, label("federal")),
        (RowKind.MEMO, label("health")),
    ]


def test_a_bold_rule_on_a_page_with_no_style_blocks() -> None:
    page = (
        "Taxes",
        "Water Department",
        money("Water Sales"),
        money("Sub-Total"),
        money("Total Taxes"),
    )
    scanned = read_grammar(cut(page, scan=True), SUPP_WATER)
    assert found(scanned) == [
        (Severity.BLOCK, "style_unavailable", "aaaaaaaa:supplemental_revenues:Water Sales", 1)
    ]
    assert [r.label.text for r in scanned.rows] == [
        "Taxes",
        "Water Department",
        "Sub-Total",
        "Total Taxes",
    ]
    assert read_grammar(cut(page, scan=True), SUPP).findings == ()
    printed = read_grammar(cut(page), SUPP_WATER)
    assert printed.findings == ()
    assert printed.rows[2].key == RowKey.of(
        category="taxes", department="water department", label="water sales"
    )


def test_opening_a_slot_closes_it_and_every_deeper_slot_and_their_rows_move_up() -> None:
    lines = (
        row("Parks"),
        row("Trees", "1"),
        row("Fund A"),
        row("Roads"),
        row("Paving", "2"),
        row("Fund B"),
        row("Lights", "3"),
        row("Fund Total", "3"),
        row("Grand Total", "9"),
    )
    fund_b_total = RowKey.of(fund="fund b", line="total")
    matched = read_grammar(lines, TWO)
    assert matched.findings == ()
    assert placed(matched) == [
        ("Parks", RowKey.of(dept="parks"), None),
        ("Trees", label("trees"), GRAND),
        ("Fund A", RowKey.of(fund="fund a"), None),
        ("Roads", RowKey.of(dept="roads", fund="fund a"), None),
        ("Paving", label("paving"), GRAND),
        ("Fund B", RowKey.of(fund="fund b"), None),
        ("Lights", label("lights"), fund_b_total),
        ("Fund Total", fund_b_total, GRAND),
        ("Grand Total", GRAND, None),
    ]


def test_a_valued_opener_owns_its_slot_and_no_closer_overrides_it() -> None:
    lines = (
        row("Water", "10", bold=True),
        row("Sales", "6"),
        row("Fees", "4"),
        row("Aviation", "5", bold=True),
        row("Landing", "5"),
        row("Sub-Total", "5"),
        row("Parks", "1", bold=True),
        row("Trees", "1"),
        row("Grand Total", "16"),
    )
    water, aviation, parks = (
        RowKey.of(dept=d, line="dept_total") for d in ("water", "aviation", "parks")
    )
    matched = read_grammar(lines, DEPT)
    assert matched.findings == ()
    assert placed(matched) == [
        ("Water", water, GRAND),
        ("Sales", label("sales"), water),
        ("Fees", label("fees"), water),
        ("Aviation", aviation, GRAND),
        ("Landing", label("landing"), aviation),
        ("Sub-Total", sub("aviation"), GRAND),
        ("Parks", parks, GRAND),
        ("Trees", label("trees"), parks),
        ("Grand Total", GRAND, None),
    ]


def test_a_heading_that_reprints_its_open_slot_continues_it() -> None:
    lines = (
        row("Parks"),
        row("Trees", "1"),
        row("PARKS", page=2),
        row("Mowing", "2", page=2),
        row("Sub-Total", "3", page=2),
    )
    matched = read_grammar(lines, DEPT)
    assert found(matched) == [(Severity.WARN, "continued_heading", "aaaaaaaa:t:PARKS", 2)]
    assert placed(matched) == [
        ("Parks", RowKey.of(dept="parks"), None),
        ("Trees", label("trees"), sub("parks")),
        ("Mowing", label("mowing"), sub("parks")),
        ("Sub-Total", sub("parks"), None),
    ]


def test_a_valued_row_that_continues_its_slot_keeps_the_first_owner() -> None:
    lines = (
        row("Water", "10", bold=True),
        row("Sales", "6"),
        row("Water", "10", page=2, bold=True),
        row("Fees", "4", page=2),
        row("Grand Total", "10", page=2),
    )
    first, second = (RowKey.of(dept="water", line="dept_total", occurrence=n) for n in ("1", "2"))
    numbered = read_grammar(lines, replace(DEPT, repeats=Occurrences("root")))
    assert numbered.findings == ()
    assert placed(numbered) == [
        ("Water", first, GRAND),
        ("Sales", label("sales"), first),
        ("Water", second, GRAND),
        ("Fees", label("fees"), first),
        ("Grand Total", GRAND, None),
    ]
    assert found(read_grammar(lines, DEPT)) == [
        (Severity.BLOCK, "duplicate_row", "aaaaaaaa:t:dept=water|line=dept_total", 2)
    ]


def test_a_continuing_opener_reads_every_slot_still_open() -> None:
    grammar = RowGrammar(
        "t",
        slots=("fund", "dept"),
        rules=(
            RowRule("fund", SUBTOTAL, "Fund", opens="fund", key=("fund",)),
            RowRule("line", ITEM, "Fees", key=("dept", "label")),
        ),
        repeats=Occurrences("dept"),
    )
    lines = (row("Fund A", "3", page=2), row("Fund A", "3", page=3), row("Fees", "3", page=3))
    matched = read_grammar(lines, grammar, (("fund", "Fund A"), ("dept", "Parks")))
    assert matched.findings == ()
    assert [r.key for r in matched.rows] == [
        RowKey.of(fund="fund a", occurrence="1"),
        RowKey.of(fund="fund a", occurrence="2"),
        RowKey.of(dept="parks", label="fees"),
    ]


def test_a_closing_row_is_the_parent_of_its_slot_s_pending_rows() -> None:
    lines = (
        row("Taxes"),
        row("Revenue Department"),
        row("Real Property Tax", "1"),
        row("Wage Tax", "2"),
        row("Sub-Total", "3"),
        row("Total Taxes", "3"),
    )
    subtotal = RowKey.of(category="taxes", department="revenue department", line="subtotal")
    taxes = RowKey.of(category="taxes", line="total")
    matched = read_grammar(lines, SUPP)
    assert matched.findings == ()
    assert [(text, parent) for text, _, parent in placed(matched)] == [
        ("Taxes", None),
        ("Revenue Department", None),
        ("Real Property Tax", subtotal),
        ("Wage Tax", subtotal),
        ("Sub-Total", taxes),
        ("Total Taxes", None),
    ]
    unopened = (row("Parks"), row("Trees", "1"), row("All Funds", "1"), row("Grand Total", "1"))
    all_funds = RowKey.of(line="all_funds")
    assert [(text, parent) for text, _, parent in placed(read_grammar(unopened, TWO))] == [
        ("Parks", None),
        ("Trees", all_funds),
        ("All Funds", GRAND),
        ("Grand Total", None),
    ]


def test_all_slots_gives_the_grand_total_the_category_totals() -> None:
    lines = (
        row("Taxes"),
        row("Revenue Department"),
        row("Real Property Tax", "1"),
        row("Sub-Total", "1"),
        row("Total Taxes", "1"),
        row("Revenues from Other Governments"),
        row("State Department"),
        row("Grants", "2"),
        row("Sub-Total", "2"),
        row("Total Revenues from Other Governments", "2"),
        row("Total Net Revenues", "3"),
    )
    taxes = RowKey.of(category="taxes", line="total")
    other = RowKey.of(category="revenues from other governments", line="total")
    matched = read_grammar(lines, SUPP)
    assert matched.findings == ()
    assert {r.key for r in matched.rows if r.parent == GRAND_NET} == {taxes, other}
    assert {r.parent for r in matched.rows if r.kind is SUBTOTAL} == {taxes, other}
    assert matched.rows[-1].key == GRAND_NET
    assert matched.rows[-1].parent is None


def test_an_item_breakdown_or_memo_row_joins_the_innermost_open_level() -> None:
    lines = (
        row("Memo Rate", "1"),
        row("Parks"),
        row("Trees", "1"),
        row("Civilian", "1"),
        row("Memo Acres", "2"),
        row("Sub-Total", "3"),
        row("Grand Total", "3"),
    )
    matched = read_grammar(lines, DEPT)
    assert matched.findings == ()
    assert [(r.kind, r.parent) for r in matched.rows] == [
        (RowKind.MEMO, GRAND),
        (HEADING, None),
        (ITEM, sub("parks")),
        (RowKind.BREAKDOWN, sub("parks")),
        (RowKind.MEMO, sub("parks")),
        (SUBTOTAL, GRAND),
        (TOTAL, None),
    ]


def test_a_total_that_neither_opens_nor_closes_joins_the_innermost_open_level() -> None:
    collections = RowRule(
        "collections", TOTAL, r"total collections$", values=PRESENT, key=("dept", "label")
    )
    lines = (row("Parks"), row("Total collections", "1"), row("Sub-Total", "1"))
    matched = read_grammar(lines, replace(DEPT, rules=(collections, *DEPT.rules)))
    assert matched.findings == ()
    assert placed(matched) == [
        ("Parks", RowKey.of(dept="parks"), None),
        ("Total collections", RowKey.of(dept="parks", label="total collections"), sub("parks")),
        ("Sub-Total", sub("parks"), None),
    ]


def test_a_heading_has_no_parent_and_joins_no_level() -> None:
    lines = (
        row("Note on funds"),
        row("Parks"),
        row("Note on parks"),
        row("Trees", "1"),
        row("Sub-Total", "1"),
        row("Grand Total", "1"),
    )
    matched = read_grammar(lines, DEPT)
    assert matched.findings == ()
    assert placed(matched) == [
        ("Note on funds", label("note on funds"), None),
        ("Parks", RowKey.of(dept="parks"), None),
        ("Note on parks", label("note on parks"), None),
        ("Trees", label("trees"), sub("parks")),
        ("Sub-Total", sub("parks"), GRAND),
        ("Grand Total", GRAND, None),
    ]


def test_a_row_no_rule_matches_is_an_unknown_row() -> None:
    grammar = RowGrammar(
        "t",
        slots=("dept",),
        rules=(
            RowRule("dept", HEADING, r"dept\b", values=ABSENT, opens="dept"),
            RowRule("item", ITEM, r".+", values=PRESENT, key=("dept", "label")),
        ),
    )
    lines = (row("Dept Parks"), row("Trees", "1"), row("Stray heading"), row("Mowing", "2"))
    matched = read_grammar(lines, grammar)
    assert found(matched) == [(Severity.BLOCK, "unknown_row", "aaaaaaaa:t:Stray heading", 1)]
    assert [r.key for r in matched.rows] == [
        RowKey.of(dept="dept parks"),
        RowKey.of(dept="dept parks", label="trees"),
        RowKey.of(dept="dept parks", label="mowing"),
    ]


def test_a_key_holds_the_named_slots_the_label_and_the_fixed_parts() -> None:
    lines = (
        row("Taxes"),
        row("Revenue Department"),
        row("Real Property Tax (1)", "1"),
        row("Sub-Total", "1"),
        row("Total Taxes", "1"),
        row("Total Net Revenues", "1"),
    )
    assert [r.key for r in read_grammar(lines, SUPP).rows] == [
        RowKey.of(category="taxes"),
        RowKey.of(category="taxes", department="revenue department"),
        RowKey.of(category="taxes", department="revenue department", label="real property tax"),
        RowKey.of(category="taxes", department="revenue department", line="subtotal"),
        RowKey.of(category="taxes", line="total"),
        GRAND_NET,
    ]
    [owner] = read_grammar((row("Water Department", "9", bold=True),), DEPT).rows
    assert owner.key == RowKey.of(dept="water department", line="dept_total")


def test_a_rule_with_no_key_part_keys_by_every_slot_open_after_it() -> None:
    lines = (row("Fund A"), row("Parks"), row("Roads"), row("Fund B"), row("Lights", "1"))
    assert [r.key for r in read_grammar(lines, TWO).rows] == [
        RowKey.of(fund="fund a"),
        RowKey.of(dept="parks", fund="fund a"),
        RowKey.of(dept="roads", fund="fund a"),
        RowKey.of(fund="fund b"),
        label("lights"),
    ]


def test_a_row_whose_key_needs_a_slot_that_is_not_open_is_unkeyed() -> None:
    lines = (row("Parks"), row("Trees", "1"), row("Fund Total", "1"), row("Sub-Total", "1"))
    matched = read_grammar(lines, TWO)
    assert found(matched) == [(Severity.BLOCK, "unkeyed_row", "aaaaaaaa:t:Fund Total", 1)]
    assert placed(matched) == [
        ("Parks", RowKey.of(dept="parks"), None),
        ("Trees", label("trees"), sub("parks")),
        ("Sub-Total", sub("parks"), None),
    ]


def test_a_heading_that_comes_back_opens_its_slot_and_makes_no_second_row() -> None:
    lines = (row("Parks"), row("Trees", "1"), row("Roads"), row("Parks"), row("Mowing", "2"))
    matched = read_grammar((*lines, row("Sub-Total", "2")), DEPT)
    assert found(matched) == [(Severity.WARN, "continued_heading", "aaaaaaaa:t:Parks", 1)]
    assert placed(matched) == [
        ("Parks", RowKey.of(dept="parks"), None),
        ("Trees", label("trees"), None),
        ("Roads", RowKey.of(dept="roads"), None),
        ("Mowing", label("mowing"), sub("parks")),
        ("Sub-Total", sub("parks"), None),
    ]


TAXES = RowGrammar(
    "t",
    slots=("dept", "source", "hotel", "parking"),
    rules=(
        DEPT.rules[0],
        *(
            rule
            for tax in ("hotel", "parking")
            for rule in (
                RowRule(f"{tax}_first", ITEM, f"{tax}.+current$", opens=tax, key=("dept", "label")),
                RowRule(
                    f"{tax}_subtotal",
                    SUBTOTAL,
                    r"sub-total$",
                    within=tax,
                    closes=(tax,),
                    key=("dept",),
                    fixed=(("line", "subtotal"), ("tax", tax)),
                ),
            )
        ),
        DEPT.rules[1],
        RowRule("source", HEADING, r".+:$", values=ABSENT, opens="source"),
        RowRule("dept", HEADING, r".+", values=ABSENT, opens="dept"),
        RowRule("sourced", ITEM, r".+", within="source", key=("dept", "source", "label")),
        RowRule("item", ITEM, r".+", within="dept", key=("dept", "label")),
        RowRule("alone", ITEM, r".+", key=("label",)),
    ),
)


def test_a_rule_within_a_slot_matches_only_while_the_slot_is_open() -> None:
    lines = (
        row("Parks"),
        row("Trees", "1"),
        row("Federal:"),
        row("Trees", "2"),
        row("Sub-Total", "3"),
        row("Trees", "4"),
        row("Grand Total", "7"),
    )
    matched = read_grammar(lines, TAXES)
    assert matched.findings == ()
    assert placed(matched) == [
        ("Parks", RowKey.of(dept="parks"), None),
        ("Trees", RowKey.of(dept="parks", label="trees"), sub("parks")),
        ("Federal:", RowKey.of(dept="parks", source="federal"), None),
        ("Trees", RowKey.of(dept="parks", source="federal", label="trees"), sub("parks")),
        ("Sub-Total", sub("parks"), GRAND),
        ("Trees", label("trees"), GRAND),
        ("Grand Total", GRAND, None),
    ]


def test_an_item_that_opens_a_slot_adds_into_the_row_that_closes_it() -> None:
    lines = (
        row("Parks"),
        row("Hotel Tax - Current", "1"),
        row("Hotel Tax - Prior", "2"),
        row("Sub-Total", "3"),
        row("Parking Tax - Current", "4"),
        row("Sub-Total", "4"),
        row("Grand Total", "7"),
    )
    matched = read_grammar(lines, TAXES)
    hotel, parking = (
        RowKey.of(dept="parks", line="subtotal", tax=tax) for tax in ("hotel", "parking")
    )
    assert matched.findings == ()
    assert placed(matched) == [
        ("Parks", RowKey.of(dept="parks"), None),
        ("Hotel Tax - Current", RowKey.of(dept="parks", label="hotel tax current"), hotel),
        ("Hotel Tax - Prior", RowKey.of(dept="parks", label="hotel tax prior"), hotel),
        ("Sub-Total", hotel, GRAND),
        ("Parking Tax - Current", RowKey.of(dept="parks", label="parking tax current"), parking),
        ("Sub-Total", parking, GRAND),
        ("Grand Total", GRAND, None),
    ]


def test_a_repeated_key_is_a_duplicate_row_under_unique() -> None:
    lines = (row("Parks"), row("Trees", "1"), row("Trees", "2"), row("Sub-Total", "3"))
    matched = read_grammar(lines, DEPT)
    assert found(matched) == [(Severity.BLOCK, "duplicate_row", "aaaaaaaa:t:label=trees", 1)]
    assert placed(matched) == [
        ("Parks", RowKey.of(dept="parks"), None),
        ("Trees", label("trees"), sub("parks")),
        ("Sub-Total", sub("parks"), None),
    ]
    assert matched.rows[1].raw == lines[1]


def test_occurrences_number_a_key_that_repeats_inside_one_value_of_the_block() -> None:
    lines = (
        row("Parks"),
        row("Trees", "1"),
        row("Trees", "2"),
        row("Mowing", "3"),
        row("Sub-Total", "6"),
        row("Roads"),
        row("Trees", "4"),
        row("Sub-Total", "4"),
        row("Trees", "5"),
        row("Trees", "6"),
        row("Grand Total", "21"),
    )
    once, twice = (RowKey.of(label="trees", occurrence=n) for n in ("1", "2"))
    matched = read_grammar(lines, replace(DEPT, repeats=Occurrences("dept")))
    assert placed(matched) == [
        ("Parks", RowKey.of(dept="parks"), None),
        ("Trees", once, sub("parks")),
        ("Trees", twice, sub("parks")),
        ("Mowing", label("mowing"), sub("parks")),
        ("Sub-Total", sub("parks"), GRAND),
        ("Roads", RowKey.of(dept="roads"), None),
        ("Trees", label("trees"), sub("roads")),
        ("Sub-Total", sub("roads"), GRAND),
        ("Grand Total", GRAND, None),
    ]
    assert found(matched) == [(Severity.BLOCK, "duplicate_row", "aaaaaaaa:t:label=trees", 1)]


def test_the_list_grammar_numbers_repeated_vendors_across_the_whole_table() -> None:
    lines = (
        row("ACME CORP", "100"),
        row("BETA LLC", "200"),
        row("ACME CORP VOID"),
        row("ACME CORP", "300", page=2),
        row("Sub-Total", "600", page=2),
        row("ACME CORP", "10", page=2),
        row("All Other Payments", "50", page=2),
        row("Total", "660", page=2),
    )
    subtotal, total = RowKey.of(line="subtotal"), RowKey.of(line="total")
    acme = [RowKey.of(label="acme corp", occurrence=n) for n in ("1", "2", "3")]
    matched = read_grammar(lines, VENDORS)
    assert matched.findings == ()
    assert placed(matched) == [
        ("ACME CORP", acme[0], subtotal),
        ("BETA LLC", label("beta llc"), subtotal),
        ("ACME CORP VOID", RowKey.of(label="acme corp void", status="void"), subtotal),
        ("ACME CORP", acme[1], subtotal),
        ("Sub-Total", subtotal, total),
        ("ACME CORP", acme[2], total),
        ("All Other Payments", RowKey.of(line="other_payments"), total),
        ("Total", total, None),
    ]


def test_initial_opens_slots_before_the_first_row() -> None:
    seeds = (("department", "Revenue  Department"), ("category", "TAXES"))
    lines = (row("Real Property Tax", "1"), row("Sub-Total", "1"), row("Total Taxes", "1"))
    subtotal = RowKey.of(category="taxes", department="revenue department", line="subtotal")
    matched = read_grammar(lines, SUPP, seeds)
    assert matched.findings == ()
    assert placed(matched) == [
        (
            "Real Property Tax",
            RowKey.of(category="taxes", department="revenue department", label="real property tax"),
            subtotal,
        ),
        ("Sub-Total", subtotal, RowKey.of(category="taxes", line="total")),
        ("Total Taxes", RowKey.of(category="taxes", line="total"), None),
    ]
    with pytest.raises(ValueError, match="initial"):
        read_grammar(lines, SUPP, (("fund", "Water"),))
    with pytest.raises(ValueError, match="initial"):
        read_grammar(lines, BIB, (("dept", "Parks"), ("dept", "Roads")))


def test_the_supplemental_revenues_grammar_hangs_each_row_under_its_total() -> None:
    raws = (
        row("Taxes"),
        row("Revenue Department"),
        row("Real Property Tax", "1"),
        row("Wage Tax", "2"),
        row("Taxes", page=2),
        row("Revenue Department", page=2),
        row("Net Profits Tax", "3", page=2),
        row("Sub-Total", "6", page=2),
        row("Total Taxes", "6", page=2),
        row("Locally Generated Non-Tax Revenue", page=2),
        row("Licenses and Inspections", page=2),
        row("Permit Fees", "4", page=2),
        row("Sub-Total", "4", page=2),
        row("Total Locally Generated Non-Tax Revenue", "4", page=2),
        row("Total Net Revenues", "10", page=2),
    )
    fees = "locally generated non tax revenue"
    taxes_sub = RowKey.of(category="taxes", department="revenue department", line="subtotal")
    taxes_total = RowKey.of(category="taxes", line="total")
    fees_sub = RowKey.of(category=fees, department="licenses and inspections", line="subtotal")
    fees_total = RowKey.of(category=fees, line="total")
    matched = read_grammar(raws, SUPP)
    subject = "aaaaaaaa:supplemental_revenues"
    assert found(matched) == [
        (Severity.WARN, "continued_heading", f"{subject}:Taxes", 2),
        (Severity.WARN, "continued_heading", f"{subject}:Revenue Department", 2),
    ]
    assert [(text, parent) for text, _, parent in placed(matched)] == [
        ("Taxes", None),
        ("Revenue Department", None),
        ("Real Property Tax", taxes_sub),
        ("Wage Tax", taxes_sub),
        ("Net Profits Tax", taxes_sub),
        ("Sub-Total", taxes_total),
        ("Total Taxes", GRAND_NET),
        ("Locally Generated Non-Tax Revenue", None),
        ("Licenses and Inspections", None),
        ("Permit Fees", fees_sub),
        ("Sub-Total", fees_total),
        ("Total Locally Generated Non-Tax Revenue", GRAND_NET),
        ("Total Net Revenues", None),
    ]
    assert [r.key for r in matched.rows if r.kind is not ITEM and r.kind is not HEADING] == [
        taxes_sub,
        taxes_total,
        fees_sub,
        fees_total,
        GRAND_NET,
    ]


@pytest.mark.parametrize(
    "build",
    [
        pytest.param(lambda: RowGrammar("t", ("dept", "dept"), ()), id="a repeated slot"),
        pytest.param(lambda: RowGrammar("t", ("root",), ()), id="a slot named root"),
        pytest.param(lambda: RowGrammar("t", ("label",), ()), id="a slot named label"),
        pytest.param(lambda: RowGrammar("t", ("occurrence",), ()), id="a slot named occurrence"),
        pytest.param(
            lambda: RowGrammar("t", ("dept",), (), repeats=Occurrences("fund")),
            id="occurrences in no slot",
        ),
        pytest.param(
            lambda: RowGrammar("t", ("dept",), (RowRule("r", ITEM, ".+", key=("fund",)),)),
            id="a key part of no slot",
        ),
        pytest.param(
            lambda: RowGrammar("t", ("dept",), (RowRule("r", HEADING, ".+", opens="fund"),)),
            id="an opener of no slot",
        ),
        pytest.param(
            lambda: RowGrammar("t", ("dept",), (RowRule("r", TOTAL, ".+", closes=("fund",)),)),
            id="a closer of no slot",
        ),
        pytest.param(
            lambda: RowGrammar("t", ("dept",), (RowRule("r", ITEM, ".+", within="fund"),)),
            id="a rule within no slot",
        ),
        pytest.param(
            lambda: RowGrammar(
                "t", ("dept",), (RowRule("r", TOTAL, ".+", opens="dept", closes=AllSlots()),)
            ),
            id="a rule that opens and closes",
        ),
        pytest.param(
            lambda: RowGrammar("t", ("dept",), (RowRule("r", ITEM, ".+", key=("dept", "dept")),)),
            id="a key part twice",
        ),
        pytest.param(
            lambda: RowGrammar(
                "t", ("dept",), (RowRule("r", ITEM, ".+", fixed=(("line", "a"), ("line", "b"))),)
            ),
            id="a fixed part twice",
        ),
        pytest.param(
            lambda: RowGrammar(
                "t", ("dept",), (RowRule("r", ITEM, ".+", key=("dept",), fixed=(("dept", "x"),)),)
            ),
            id="a fixed part named as a key part",
        ),
        pytest.param(
            lambda: RowGrammar(
                "t", ("dept",), (RowRule("r", ITEM, ".+", fixed=(("occurrence", "1"),)),)
            ),
            id="a fixed part named occurrence",
        ),
    ],
)
def test_a_grammar_refuses_a_declaration_that_could_not_key_its_rows(
    build: Callable[[], RowGrammar],
) -> None:
    with pytest.raises(ValueError):
        build()


LABELS = (
    "Taxes",
    "Locally Generated Non-Tax Revenue",
    "Revenue Department",
    "Water Department",
    "Real Property Tax",
    "Sub-Total",
    "Total Taxes",
    "Total Net Revenues",
    "Personal Services",
    "Purchase of Services",
    "Total",
    "Total, General Fund",
    "Parks",
    "",
)
NO_ROW = {"unknown_row", "style_unavailable", "unkeyed_row", "continued_heading"}
LINES = st.lists(
    st.tuples(
        st.sampled_from(LABELS),
        st.booleans(),
        st.sampled_from((True, False, None)),
        st.integers(1, 3),
    ),
    max_size=40,
)


@pytest.mark.parametrize(
    ("grammar", "initial"),
    [(SUPP, ()), (SUPP_WATER, (("category", "Taxes"),)), (BIB, ())],
    ids=["supplemental revenues", "supplemental revenues of water", "obligation history"],
)
@given(lines=LINES)
def test_keys_are_unique_and_every_parent_exists_under_unique(
    grammar: RowGrammar,
    initial: tuple[tuple[str, str], ...],
    lines: list[tuple[str, bool, bool | None, int]],
) -> None:
    raws = tuple(
        row(text, *(("1",) if valued else ()), page=page, bold=bold)
        for text, valued, bold, page in sorted(lines, key=lambda line: line[3])
    )
    matched = read_grammar(raws, grammar, initial)
    keys = [r.key for r in matched.rows]
    assert len(set(keys)) == len(keys)
    assert {r.parent for r in matched.rows} - {None} <= set(keys)
    assert not any(key.has_occurrence for key in keys)
    keyed = len(raws) - sum(f.code in NO_ROW for f in matched.findings)
    duplicates = {f.subject for f in matched.findings if f.code == "duplicate_row"}
    assert duplicates <= {f"aaaaaaaa:{grammar.table}:{key}" for key in keys}
    assert bool(duplicates) == (len(keys) < keyed)
