from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from packages.checkedtables.tests.grid import (
    BODY,
    COLUMNS,
    ERA,
    NAMES,
    SHA,
    at,
    grid_page,
    header,
    values,
)

from checkedtables.cells import Amount, Dash
from checkedtables.columns import (
    Binding,
    ColumnSpec,
    Era,
    Lane,
    NumberFormat,
    bind_by_position,
    bind_columns,
    choose_era,
    cut_line,
    lanes_from_extents,
    lanes_from_rules,
    lanes_from_values,
)
from checkedtables.kinds import Presence, SourceKind, ValueKind
from checkedtables.lex import lex_cell
from checkedtables.lines import Line, PageLines, page_lines
from checkedtables.refs import Box
from checkedtables.table import Finding
from checkedtables.testing import page_from_text
from checkedtables.text import split_line_prefix
from checkedtables.words import Rule

BUDGET = ColumnSpec("budget", "Budget", ValueKind.MONEY)
ACTUAL = ColumnSpec("actual", "Actual", ValueKind.MONEY)
TWO = Era("two", ("Budget",), (BUDGET, ACTUAL), (date(2020, 7, 1), None))
MONEY = ColumnSpec("money", "Money", ValueKind.MONEY, NumberFormat(decimals=None))
CASH = Era("cash", ("Money",), (MONEY,), (date(2020, 7, 1), None))


def text_lines(text: str) -> tuple[Line, ...]:
    return page_lines(page_from_text(text, SHA, 1)).lines


def bind(page: PageLines, era: Era = ERA) -> Binding | Finding:
    head, body = page.lines[:4], page.lines[4:]
    bands = lanes_from_rules(page.rules, head[-1].box)
    return bind_columns(era, head, lanes_from_values(body), bands)


def finding_code(result: object) -> str:
    assert isinstance(result, Finding), result
    return result.code


def test_column_spec_needs_a_name_a_caption_and_no_empty_group() -> None:
    for name, caption, message in (("", "Budget", "empty name"), ("budget", "", "empty caption")):
        with pytest.raises(ValueError, match=message):
            ColumnSpec(name, caption, ValueKind.MONEY)
    with pytest.raises(ValueError, match="empty group"):
        ColumnSpec("budget", "Budget", ValueKind.MONEY, group="")
    assert ColumnSpec("b", "B", ValueKind.MONEY).caption == "B"


def test_a_column_lists_no_number_and_only_whole_words_as_dashes() -> None:
    assert ColumnSpec("b", "B", ValueKind.MONEY).ocr_dashes == ()
    for word in ("", "0", "1:", "$ --", ": "):
        with pytest.raises(ValueError, match="column b lists"):
            ColumnSpec("b", "B", ValueKind.MONEY, ocr_dashes=("--", word))


def test_an_era_needs_a_signature_distinct_names_and_a_required_column() -> None:
    start = (date(2020, 7, 1), None)
    with pytest.raises(ValueError, match="no signature"):
        Era("none", (), (BUDGET,), start)
    with pytest.raises(ValueError, match="duplicate column names"):
        Era("twice", ("Budget",), (BUDGET, BUDGET), start)
    with pytest.raises(ValueError, match="no required column"):
        Era("loose", ("Budget",), (replace(BUDGET, presence=Presence.OPTIONAL),), start)


def test_choose_era_takes_the_one_era_whose_signature_the_header_prints() -> None:
    old = Era("old", ("Budget",), (BUDGET,), (date(2007, 7, 1), date(2019, 6, 30)), ("Actual",))
    assert choose_era((old, TWO), "Office Budget Actual", date(2024, 6, 30)) == TWO
    assert finding_code(choose_era((old, TWO), "Office Spent", date(2024, 6, 30))) == (
        "era_not_found"
    )
    assert finding_code(
        choose_era((TWO, replace(TWO, name="copy")), "Budget", date(2024, 6, 30))
    ) == ("several_eras")
    assert finding_code(choose_era((old,), "Office Budget", date(2024, 6, 30))) == (
        "era_out_of_range"
    )
    assert choose_era((old,), "Office Budget", date(2019, 6, 30)) == old


def test_right_edges_cluster_into_lanes_that_meet() -> None:
    lanes = lanes_from_values(grid_page(1, BODY).lines)
    assert lanes == (
        Lane(114.0, 132.0, ""),
        Lane(132.0, 192.0, ""),
        Lane(192.0, 264.0, ""),
        Lane(264.0, 324.0, ""),
        Lane(324.0, 384.0, ""),
    )


def test_a_column_that_drifts_down_a_skewed_page_is_one_lane_no_wider_than_twice_the_height() -> (
    None
):
    drifting = "\n".join(at((0, "Row"), (start, "12")) for start in (18, 19, 20, 21))
    assert [lane.x1 for lane in lanes_from_values(text_lines(drifting))] == [138.0]
    chained = "\n".join(at((0, "Row"), (start, "12")) for start in (18, 19, 20, 21, 22, 23))
    assert [lane.x1 for lane in lanes_from_values(text_lines(chained))] == [144.0, 150.0]


def test_numbers_that_overlap_across_a_column_are_one_lane_whatever_their_right_edges() -> None:
    rows = (
        at((0, "Parks"), (20, "1,234,567"), (40, "12.5%")),
        at((0, "Roads"), (22, "890"), (40, "7%")),
    )
    lines = text_lines("\n".join(rows))
    assert [lane.x1 for lane in lanes_from_values(lines)] == [150.0, 174.0, 252.0, 270.0]
    assert lanes_from_extents(lines) == (Lane(120.0, 174.0, ""), Lane(174.0, 270.0, ""))
    assert lanes_from_extents(()) == ()


def test_two_columns_whose_widest_numbers_touch_are_two_lanes() -> None:
    # MSCH-Q49
    lines = text_lines(
        "\n".join(
            (
                at((0, "Parks"), (20, "1,234,567"), (30, "34,567,890")),
                at((0, "Total"), (20, "9,234,567"), (30, "34,567,890")),
            )
        )
    )
    for x0, lanes in ((171.0, [174.0, 240.0]), (150.0, [240.0])):
        total, wide = lines[1].words[:2], lines[1].words[2]
        touching = replace(wide, box=replace(wide.box, x0=x0))
        body = (lines[0], replace(lines[1], words=(*total, touching)))
        assert [lane.x1 for lane in lanes_from_extents(body)] == lanes, x0


def test_the_pieces_of_a_number_are_one_cell_of_its_lane() -> None:
    # MSCH-Q49
    rows = (
        at((0, "Parks"), (20, "35,5"), (25, "00,000"), (40, "1,050,471")),
        at((0, "Total"), (19, "132,0"), (25, "00,000"), (40, "(1, 130, 698)")),
    )
    lanes = lanes_from_extents(text_lines("\n".join(rows)))
    assert lanes == (Lane(114.0, 186.0, ""), Lane(186.0, 318.0, ""))


def test_a_placeholder_widens_the_column_it_touches_and_makes_no_lane_alone() -> None:
    numbers = at((0, "Parks"), (20, "1,234"), (30, "5,678"))
    for x, right in ((25, 156.0), (26, 162.0), (27, 150.0)):
        dashed = at((0, "Roads"), (x, "-"), (40, "N/A"))
        lanes = lanes_from_extents(text_lines(f"{numbers}\n{dashed}"))
        assert lanes == (Lane(120.0, right, ""), Lane(right, 210.0, "")), x


def test_a_mark_beside_a_label_seeds_no_lane() -> None:
    lines = text_lines("Human Services (1)    12     34\nParks                 10     20")
    lanes = lanes_from_values(lines)
    assert [lane.x1 for lane in lanes] == [144.0, 186.0]
    binding = bind_columns(TWO, text_lines("Office                Budget Actual"), lanes, ())
    assert isinstance(binding, Binding)
    row = cut_line(lines[0], binding, ())
    assert [word.text for word in row.label_words] == ["Human", "Services", "(1)"]
    assert [(name, [word.text for word in words]) for name, words in row.cells] == [
        ("budget", ["12"]),
        ("actual", ["34"]),
    ]
    spaced = lanes_from_values(text_lines("Ward  7    12     34"))
    assert [lane.x1 for lane in spaced] == [42.0, 78.0, 120.0]
    assert lanes_from_values(text_lines("Class 100 Total")) == ()


def test_a_smaller_mark_two_spaces_after_a_label_seeds_no_lane_and_a_value_of_one_size_does() -> (
    None
):
    # QOBL-Q48
    page = page_from_text("Planning  (1)    12     34\nParks            10     20", SHA, 1)
    mark = page.words[1]
    assert mark.text == "(1)"
    small = replace(page, words=tuple(replace(w, size=6.0) if w is mark else w for w in page.words))
    lines = page_lines(small).lines
    assert [lane.x1 for lane in lanes_from_values(lines)] == [114.0, 156.0]
    binding = bind_columns(
        TWO, text_lines("Office           Budget Actual"), lanes_from_values(lines), ()
    )
    assert isinstance(binding, Binding)
    row = cut_line(lines[0], binding, ())
    assert [word.text for word in row.label_words] == ["Planning", "(1)"]
    same = page_lines(page).lines
    assert [lane.x1 for lane in lanes_from_values(same)] == [78.0, 114.0, 156.0]


def test_a_mark_under_twice_the_height_after_a_label_on_an_ocr_page_seeds_no_lane() -> None:
    # QOBL-Q24
    near = "Positions   (1)    12     34\nParks              10     20"
    lines = page_lines(page_from_text(f"#ocr\n{near}", SHA, 1)).lines
    assert [lane.x1 for lane in lanes_from_values(lines)] == [126.0, 168.0]
    binding = bind_columns(
        TWO, text_lines("Office              Budget Actual"), lanes_from_values(lines), ()
    )
    assert isinstance(binding, Binding)
    row = cut_line(lines[0], binding, ())
    assert [word.text for word in row.label_words] == ["Positions", "(1)"]
    far = "#ocr\nPositions     (1)  12     34\nParks              10     20"
    assert [
        lane.x1 for lane in lanes_from_values(page_lines(page_from_text(far, SHA, 1)).lines)
    ] == [
        102.0,
        126.0,
        168.0,
    ]
    text = page_lines(page_from_text(near, SHA, 1)).lines
    assert [lane.x1 for lane in lanes_from_values(text)] == [90.0, 126.0, 168.0]


def test_a_dollar_sign_and_a_raised_mark_cut_into_the_cell_of_their_number() -> None:
    # VAL-Q28
    page = page_from_text("         Money\nTax      $ 2.8 1", SHA, 1)
    mark = page.words[-1]
    box = replace(mark.box, top=mark.box.top + 1.0, bottom=mark.box.bottom - 5.0)
    lines = page_lines(replace(page, words=(*page.words[:-1], replace(mark, box=box, size=6.0))))
    lanes = lanes_from_values(lines.lines[1:])
    assert lanes == (Lane(54.0, 96.0, ""),)
    binding = bind_columns(CASH, lines.lines[:1], lanes, ())
    assert isinstance(binding, Binding)
    assert binding.label_right == 54.0
    row = cut_line(lines.lines[1], binding, ())
    assert [word.text for word in row.label_words] == ["Tax"]
    assert [(name, [word.text for word in words]) for name, words in row.cells] == [
        ("money", ["$", "2.8", "1"])
    ]
    cell = lex_cell(row.cells[0][1], MONEY, SourceKind.TEXT_LAYER)
    assert isinstance(cell, Amount)
    assert (cell.printed, cell.marks) == (Decimal("2.8"), ("1",))


def test_two_amounts_that_stand_close_seed_two_lanes_and_cut_into_two_cells() -> None:
    lines = text_lines("Office    Budget Actual\nParks       120 130")
    first, second = lines[1].words[1:]
    assert second.box.x0 - first.box.x1 < 12.0
    lanes = lanes_from_values(lines[1:])
    assert lanes == (Lane(72.0, 90.0, ""), Lane(90.0, 114.0, ""))
    binding = bind_columns(TWO, lines[:1], lanes, ())
    assert isinstance(binding, Binding)
    row = cut_line(lines[1], binding, ())
    assert [word.text for word in row.label_words] == ["Parks"]
    assert [(name, [word.text for word in words]) for name, words in row.cells] == [
        ("budget", ["120"]),
        ("actual", ["130"]),
    ]


def with_hyphen(of: Line) -> Line:
    """Return a line whose last word opens with a U+2010 that is a word of its own."""
    *before, printed = of.words
    x = printed.box.x0 + 6.0
    hyphen = replace(printed, text=printed.text[:1], box=replace(printed.box, x1=x))
    ref = replace(printed.ref, index=99)
    number = replace(printed, ref=ref, text=printed.text[1:], box=replace(printed.box, x0=x))
    return replace(of, words=(*before, hyphen, number))


def test_a_hyphen_that_touches_a_number_close_to_another_seeds_two_lanes() -> None:
    (row,) = text_lines("Parks       120 \u2010130")
    lanes = lanes_from_values((with_hyphen(row),))
    assert lanes == (Lane(72.0, 90.0, ""), Lane(90.0, 120.0, ""))


def test_a_hyphen_that_touches_a_number_cuts_into_its_cell_and_seeds_no_lane() -> None:
    # SUPOP-Q77
    lines = text_lines("         Money\nTax     \u20102.75\nFee         \u2010")
    row = with_hyphen(lines[1])
    lanes = lanes_from_values((row, lines[2]))
    assert lanes == (Lane(48.0, 78.0, ""),)
    binding = bind_columns(CASH, lines[:1], lanes, ())
    assert isinstance(binding, Binding)
    cut = cut_line(row, binding, ())
    assert [word.text for word in cut.label_words] == ["Tax"]
    assert [[word.text for word in words] for _, words in cut.cells] == [["\u2010", "2.75"]]
    dash = cut_line(lines[2], binding, ())
    assert isinstance(lex_cell(dash.cells[0][1], MONEY, SourceKind.TEXT_LAYER), Dash)


def test_a_dash_after_a_dollar_sign_cuts_into_one_cell() -> None:
    # RTT-Q39
    lines = text_lines("         Money\nTax      $ -")
    lanes = lanes_from_values(lines[1:])
    assert lanes == (Lane(54.0, 72.0, ""),)
    binding = bind_columns(CASH, lines[:1], lanes, ())
    assert isinstance(binding, Binding)
    row = cut_line(lines[1], binding, ())
    assert [word.text for word in row.label_words] == ["Tax"]
    assert [(name, [word.text for word in words]) for name, words in row.cells] == [
        ("money", ["$", "-"])
    ]
    assert isinstance(lex_cell(row.cells[0][1], MONEY, SourceKind.TEXT_LAYER), Dash)


def test_touching_pieces_of_a_rule_count_as_one_rule() -> None:
    rules = (
        Rule(Box(10.0, 0.0, 10.0, 50.0)),
        Rule(Box(10.0, 50.0, 10.0, 100.0)),
        Rule(Box(60.0, 0.0, 60.0, 100.0)),
        Rule(Box(110.0, 0.0, 110.0, 45.0)),
        Rule(Box(110.0, 47.0, 110.0, 100.0)),
        Rule(Box(0.0, 30.0, 200.0, 30.0)),
    )
    assert lanes_from_rules(rules, Box(0.0, 40.0, 200.0, 60.0)) == (Lane(10.0, 60.0, ""),)
    assert lanes_from_rules(rules, Box(0.0, 60.0, 200.0, 90.0)) == (
        Lane(10.0, 60.0, ""),
        Lane(60.0, 110.0, ""),
    )


def test_columns_bind_by_caption_inside_the_band_of_their_group() -> None:
    binding = bind(grid_page(1, f"{header()}\n{BODY}"))
    assert isinstance(binding, Binding)
    assert [spec.name for spec, _ in binding.columns] == list(NAMES)
    assert [(lane.x0, lane.x1, lane.caption) for _, lane in binding.columns if lane] == [
        (114.0, 132.0, "FIRST General"),
        (132.0, 192.0, "FIRST YEAR Other"),
        (192.0, 264.0, "SECOND General"),
        (264.0, 324.0, "SECOND YEAR Other"),
        (324.0, 384.0, "(OVER) UNDER"),
    ]
    assert binding.label_right == 114.0


def test_two_groups_that_trade_places_bind_to_no_wrong_name() -> None:
    swapped = grid_page(1, f"{header(groups=('SECOND YEAR', 'FIRST YEAR'))}\n{BODY}")
    assert finding_code(bind(swapped)) == "columns_out_of_order"
    as_printed = replace(ERA, columns=(*COLUMNS[2:4], *COLUMNS[:2], COLUMNS[4]))
    binding = bind(swapped, as_printed)
    assert isinstance(binding, Binding)
    assert [spec.name for spec, lane in binding.columns if lane] == [
        "second_general",
        "second_other",
        "first_general",
        "first_other",
        "over_under",
    ]


def unruled(text: str) -> PageLines:
    return page_lines(page_from_text(text, SHA, 1))


def test_without_a_band_a_shared_caption_binds_in_the_order_its_groups_print() -> None:
    binding = bind(unruled(f"{header()}\n{BODY}"))
    assert isinstance(binding, Binding)
    assert [(spec.name, lane.x1) for spec, lane in binding.columns if lane] == [
        ("first_general", 132.0),
        ("first_other", 192.0),
        ("second_general", 264.0),
        ("second_other", 324.0),
        ("over_under", 384.0),
    ]
    assert binding.captions == (
        ("first_general", "FIRST YEAR General"),
        ("first_other", "FIRST YEAR Other"),
        ("second_general", "SECOND YEAR General"),
        ("second_other", "SECOND YEAR Other"),
        ("over_under", "(OVER) UNDER"),
    )


def test_without_a_band_two_groups_that_trade_places_bind_to_no_wrong_name() -> None:
    swapped = unruled(f"{header(groups=('SECOND YEAR', 'FIRST YEAR'))}\n{BODY}")
    assert finding_code(bind(swapped)) == "columns_out_of_order"
    as_printed = replace(ERA, columns=(*COLUMNS[2:4], *COLUMNS[:2], COLUMNS[4]))
    binding = bind(swapped, as_printed)
    assert isinstance(binding, Binding)
    assert [(spec.name, lane.x1) for spec, lane in binding.columns if lane] == [
        ("second_general", 132.0),
        ("second_other", 192.0),
        ("first_general", 264.0),
        ("first_other", 324.0),
        ("over_under", 384.0),
    ]


def test_without_a_band_a_group_printed_twice_or_not_at_all_binds_no_column() -> None:
    for groups in (("FIRST YEAR", "FIRST YEAR"), ("FIRST YEAR", "THIRD YEAR")):
        page = unruled(f"{header(groups=groups)}\n{BODY}")
        assert finding_code(bind(page)) == "column_unbound", groups


def test_without_a_band_a_lane_past_the_groups_of_its_caption_is_unclaimed() -> None:
    lines = text_lines(
        "\n".join(
            (
                at((18, "FIRST YEAR"), (39, "SECOND YEAR")),
                at((0, "Office"), (15, "General"), (27, "General"), (37, "General")),
                values("Parks", "12", "3", "14"),
            )
        )
    )
    era = replace(ERA, columns=(COLUMNS[0], COLUMNS[2]))
    found = bind_columns(era, lines[:2], lanes_from_values(lines[2:]), ())
    assert finding_code(found) == "lane_unclaimed"
    assert isinstance(found, Finding)
    assert "General" in found.message


def test_the_longest_caption_match_takes_the_lane() -> None:
    lines = text_lines(
        "Office    Prior\n          Year\n          Actual    Actual\nParks        120       130"
    )
    prior = ColumnSpec("prior", r"Prior\s+Year\s+Actual", ValueKind.MONEY)
    era = Era("prior", ("Actual",), (prior, ACTUAL), (date(2020, 7, 1), None))
    binding = bind_columns(era, lines[:3], lanes_from_values(lines[3:]), ())
    assert isinstance(binding, Binding)
    assert [(spec.name, lane.caption) for spec, lane in binding.columns if lane] == [
        ("prior", "Prior Year Actual"),
        ("actual", "Actual"),
    ]


def test_an_unclaimed_lane_and_a_tie_are_findings() -> None:
    extra = text_lines("Office   Budget   Actual   Notes\nParks        12       13       9")
    assert finding_code(bind_columns(TWO, extra[:1], lanes_from_values(extra[1:]), ())) == (
        "lane_unclaimed"
    )
    stacked = text_lines("Office   Budget\n         Actual\nParks        12")
    loose = replace(TWO, columns=(BUDGET, replace(ACTUAL, presence=Presence.OPTIONAL)))
    assert finding_code(bind_columns(loose, stacked[:2], lanes_from_values(stacked[2:]), ())) == (
        "columns_tie"
    )


def test_bind_by_position_needs_one_lane_for_each_column() -> None:
    lanes = lanes_from_values(grid_page(1, BODY).lines)
    binding = bind_by_position(ERA, lanes)
    assert isinstance(binding, Binding)
    assert [(spec.name, lane) for spec, lane in binding.columns] == list(
        zip(NAMES, lanes, strict=True)
    )
    assert binding.label_right == 114.0
    assert finding_code(bind_by_position(ERA, lanes[:4])) == "lane_count_differs"


def test_a_lane_that_holds_only_marks_holds_no_cell_and_its_marks_are_stray() -> None:
    lanes = (Lane(90.0, 108.0, ""), Lane(108.0, 150.0, ""))
    binding = Binding("two", ((BUDGET, lanes[0]), (ACTUAL, lanes[1])), 90.0)
    alone = cut_line(text_lines("Parks          ` *    34")[0], binding, ())
    assert [(name, [word.text for word in words]) for name, words in alone.cells] == [
        ("budget", []),
        ("actual", ["34"]),
    ]
    assert [word.text for word in alone.stray] == ["`", "*"]
    beside = cut_line(text_lines("Parks         12 `    34")[0], binding, ())
    assert [(name, [word.text for word in words]) for name, words in beside.cells] == [
        ("budget", ["12", "`"]),
        ("actual", ["34"]),
    ]
    assert beside.stray == ()


def test_a_word_that_ends_past_its_lane_by_up_to_one_of_its_glyphs_is_in_that_lane() -> None:
    lanes = (Lane(90.0, 108.0, ""), Lane(108.0, 150.0, ""))
    binding = Binding("two", ((BUDGET, lanes[0]), (ACTUAL, lanes[1])), 90.0)
    page = page_from_text("Parks         (12)   (34)", SHA, 1)

    def cut(by: float) -> tuple[list[tuple[str, list[str]]], list[str]]:
        words = tuple(
            replace(word, box=replace(word.box, x0=word.box.x0 + by, x1=word.box.x1 + by))
            if word.text != "Parks"
            else word
            for word in page.words
        )
        row = cut_line(page_lines(replace(page, words=words)).lines[0], binding, ())
        cells = [(name, [word.text for word in words]) for name, words in row.cells]
        return cells, [word.text for word in row.stray]

    assert cut(0.0) == ([("budget", ["(12)"]), ("actual", ["(34)"])], [])
    assert cut(0.4) == ([("budget", ["(12)"]), ("actual", ["(34)"])], [])
    assert cut(5.9) == ([("budget", ["(12)"]), ("actual", ["(34)"])], [])
    assert cut(6.1) == ([("budget", []), ("actual", ["(12)"])], ["(34)"])


def test_cut_line_puts_each_word_in_one_place() -> None:
    lanes = (Lane(90.0, 108.0, ""), Lane(108.0, 150.0, ""))
    binding = Binding("two", ((BUDGET, lanes[0]), (ACTUAL, lanes[1])), 90.0)
    line = text_lines("7 **Parks** **Dept**    12     34   x")[0]
    prefix, rest = split_line_prefix(line, r"\d{1,2}")
    row = cut_line(rest, binding, prefix)
    assert [word.text for word in row.prefix] == ["7"]
    assert [word.text for word in row.label_words] == ["Parks", "Dept"]
    assert [(name, [word.text for word in words]) for name, words in row.cells] == [
        ("budget", ["12"]),
        ("actual", ["34"]),
    ]
    assert [word.text for word in row.stray] == ["x"]
    assert (row.page, row.bold, row.x0) == (1, True, 12.0)
    plain = cut_line(text_lines("Parks           12     34")[0], binding, ())
    assert (plain.bold, plain.stray) == (False, ())
    ocr = page_lines(page_from_text("#ocr\nParks           12     34", SHA, 1)).lines[0]
    assert cut_line(ocr, binding, ()).bold is None
    missing = Binding("two", ((BUDGET, lanes[0]), (ACTUAL, None)), 90.0)
    row = cut_line(text_lines("Parks           12     34")[0], missing, ())
    assert [(name, len(words)) for name, words in row.cells] == [("budget", 1), ("actual", 0)]
    assert [word.text for word in row.stray] == ["34"]
