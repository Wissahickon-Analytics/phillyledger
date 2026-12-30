from dataclasses import replace
from datetime import date

from packages.checkedtables.tests.grid import (
    BODY,
    COLUMNS,
    ERA,
    FIRST,
    NAMES,
    ON,
    OPTIONAL_OVER,
    SECOND,
    at,
    grid_page,
    header,
    values,
)

from checkedtables.columns import ColumnSpec, Era, lanes_from_extents
from checkedtables.kinds import Uncaptioned, ValueKind
from checkedtables.lines import Line, PageLines, has_values
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.table import Finding, Severity

BODY_RULE = BodyRule(
    start=has_values, stop=lambda line: line.text.startswith("TOTAL"), drop=(r"^NOTE:",)
)
LAYOUT = Layout("staff", (ERA,), BODY_RULE)
TOTAL = values("TOTAL", "132", "33", "154", "44", "22")
COMMENTARY = "TABLE X-1\nABOUT THIS TABLE:\nStaff rose in the first year and fell in the second."


def page(number: int, text: str) -> PageLines:
    return grid_page(number, text)


def texts(lines: tuple[Line, ...]) -> list[str]:
    return [line.text for line in lines]


def cut_of(result: CutPages | Finding) -> CutPages:
    assert isinstance(result, CutPages), result
    return result


def stop_of(result: CutPages | Finding) -> Finding:
    assert isinstance(result, Finding), result
    assert result.severity is Severity.BLOCK
    return result


def test_two_pages_cut_into_rows_under_one_binding() -> None:
    first = page(3, f"{header()}\n{BODY}\nNOTE: preliminary")
    second = page(4, f"{header()}\n{TOTAL}\nNOTE: preliminary\n12")
    cut = cut_of(cut_pages(LAYOUT, (first, second), ON))
    assert cut.era == ERA
    assert cut.findings == ()
    assert [spec.name for spec, _ in cut.binding.columns] == list(NAMES)
    assert [each.number for each in cut.pages] == [3, 4]
    assert [len(each.header) for each in cut.pages] == [4, 4]
    assert [texts(each.furniture) for each in cut.pages] == [
        ["NOTE: preliminary"],
        ["NOTE: preliminary", "12"],
    ]
    assert [(raw.page, [word.text for word in raw.label_words]) for raw in cut.raws] == [
        (3, ["Parks"]),
        (3, ["Roads"]),
        (4, ["TOTAL"]),
    ]
    assert [[len(words) for _, words in raw.cells] for raw in cut.raws] == [[1] * 5] * 3


def test_a_first_row_lost_to_the_header_is_a_finding() -> None:
    known = BodyRule(
        start=lambda line: line.text.startswith(("Parks", "Roads", "TOTAL")),
        stop=BODY_RULE.stop,
        drop=BODY_RULE.drop,
    )
    lost = values("Zoo", "12", "3", "14", "4")
    cut = cut_of(
        cut_pages(replace(LAYOUT, body=known), (page(3, f"{header()}\n{lost}\n{BODY}"),), ON)
    )
    assert [(f.severity, f.code, f.page) for f in cut.findings] == [
        (Severity.BLOCK, "row_in_header", 3)
    ]
    assert "Zoo 12 3 14 4" in cut.findings[0].message
    assert [raw.label_words[0].text for raw in cut.raws] == ["Parks", "Roads"]
    assert (
        cut_of(
            cut_pages(replace(LAYOUT, body=known), (page(3, f"{header()}\n{BODY}"),), ON)
        ).findings
        == ()
    )


DATED = Era(
    "dated",
    (r"Jan\s+31",),
    (
        ColumnSpec("january", r"Jan\s+31", ValueKind.COUNT),
        ColumnSpec("february", r"Feb\s+28", ValueKind.COUNT),
    ),
    (date(2020, 7, 1), None),
)
NAMED_ROWS = BodyRule(
    start=lambda line: line.text.startswith(("Parks", "Zoo")),
    stop=lambda line: line.text.startswith("TOTAL"),
)


def dated(*lines: str) -> PageLines:
    captions = at((16, "Jan 31"), (26, "Feb 28"))
    return page(3, "\n".join(("TABLE X-2", captions, *lines, values("TOTAL", "13000", "33000"))))


def test_a_last_header_line_that_prints_every_caption_is_no_row_though_it_ends_in_a_value() -> None:
    layout = Layout("dated", (DATED,), NAMED_ROWS)
    cut = cut_of(cut_pages(layout, (dated(values("Parks", "12000", "30000")),), ON))
    assert cut.findings == ()
    assert cut.pages[0].header[-1].text == "Jan 31 Feb 28"
    lost = cut_of(
        cut_pages(
            layout, (dated(values("Lost", "1000", "3000"), values("Parks", "12000", "30000")),), ON
        )
    )
    assert [(f.code, f.page) for f in lost.findings] == [("row_in_header", 3)]


def test_a_missing_required_caption_is_a_binding_finding() -> None:
    lost = page(1, f"{header(other='')}\n{BODY}")
    found = stop_of(cut_pages(LAYOUT, (lost,), ON))
    assert (found.code, found.subject, found.page) == ("column_unbound", "aaaaaaaa:staff", 1)


def test_a_commentary_page_first_gives_one_warning_and_is_not_cut() -> None:
    commentary = page(2, COMMENTARY)
    cut = cut_of(cut_pages(LAYOUT, (commentary, page(3, f"{header()}\n{BODY}")), ON))
    assert [(f.severity, f.code, f.page) for f in cut.findings] == [
        (Severity.WARN, "commentary_page", 2)
    ]
    assert [each.number for each in cut.pages] == [3]


def test_a_first_grid_page_that_lost_a_signature_caption_stops_the_table() -> None:
    damaged = page(3, f"{header(groups=('FIRST YEAR', 'SECOND'))}\n{BODY}")
    intact = page(4, f"{header()}\n{TOTAL}")
    found = stop_of(cut_pages(LAYOUT, (damaged, intact), ON))
    assert (found.code, found.page) == ("era_not_found", 3)


def test_a_commentary_page_after_a_grid_page_stops_the_table() -> None:
    pages = (page(3, f"{header()}\n{BODY}"), page(4, COMMENTARY))
    found = stop_of(cut_pages(LAYOUT, pages, ON))
    assert (found.code, found.page) == ("commentary_after_grid", 4)


def test_a_run_of_commentary_alone_has_no_grid_page() -> None:
    found = stop_of(cut_pages(LAYOUT, (page(2, COMMENTARY),), ON))
    assert found.code == "no_grid_page"


def test_a_page_that_binds_other_columns_than_the_first_stops_the_table() -> None:
    era = replace(OPTIONAL_OVER, signature=(FIRST, SECOND))
    narrow = header().replace("(OVER)", "      ").replace("UNDER", "     ")
    pages = (
        page(3, f"{header()}\n{BODY}"),
        page(4, f"{narrow}\n{values('TOTAL', '132', '33', '154', '44')}"),
    )
    found = stop_of(cut_pages(replace(LAYOUT, eras=(era,)), pages, ON))
    assert (found.code, found.page) == ("columns_differ_by_page", 4)


def test_a_page_that_names_another_era_stops_the_table() -> None:
    third = Era("x1_third", (r"THIRD\s+YEAR",), COLUMNS, ERA.expected)
    pages = (
        page(3, f"{header()}\n{BODY}"),
        page(4, f"{header(groups=('FIRST YEAR', 'THIRD YEAR'))}\n{TOTAL}"),
    )
    found = stop_of(cut_pages(replace(LAYOUT, eras=(ERA, third)), pages, ON))
    assert (found.code, found.page) == ("eras_differ_by_page", 4)


def test_bind_by_position_binds_only_a_page_that_the_caller_names() -> None:
    blurred = header().replace("General", "#######").replace("Other", "#####")
    pages = (page(3, f"{header()}\n{BODY}"), page(4, f"{blurred}\n{TOTAL}"))
    found = stop_of(cut_pages(LAYOUT, pages, ON))
    assert (found.code, found.page) == ("column_unbound", 4)
    cut = cut_of(cut_pages(LAYOUT, pages, ON, frozenset({4})))
    by_caption, by_position = (each.binding for each in cut.pages)
    assert [spec.name for spec, _ in by_position.columns] == list(NAMES)
    assert all(lane and lane.caption for _, lane in by_caption.columns)
    assert all(lane and not lane.caption for _, lane in by_position.columns)


def test_a_layout_names_how_its_lanes_are_found() -> None:
    ragged = f"{BODY}\n{at((0, 'Zoo'), (21, '1234'))}"
    pages = (page(3, f"{header()}\n{ragged}"),)
    assert stop_of(cut_pages(LAYOUT, pages, ON)).code == "lane_unclaimed"
    cut = cut_of(cut_pages(replace(LAYOUT, lanes=lanes_from_extents), pages, ON))
    assert [spec.name for spec, _ in cut.binding.columns] == list(NAMES)


ONWARD = replace(LAYOUT, uncaptioned=Uncaptioned.CONTINUE)
CAPTIONED = page(3, f"{header()}\n{BODY}")


def test_a_page_with_rows_and_no_caption_takes_the_columns_of_the_page_before() -> None:
    last = page(5, values("Zoo", "13", "3", "15", "4", "(2)"))
    cut = cut_of(cut_pages(ONWARD, (CAPTIONED, page(4, BODY), last), ON))
    assert cut.findings == ()
    assert [each.number for each in cut.pages] == [3, 4, 5]
    assert [name for name, _ in cut.raws[-1].cells] == list(NAMES)
    assert [[word.text for word in words] for _, words in cut.raws[-1].cells] == [
        ["13"],
        ["3"],
        ["15"],
        ["4"],
        ["(2)"],
    ]
    assert cut.pages[1].binding.captions == ()


def test_an_uncaptioned_page_whose_lanes_are_others_stops_the_table() -> None:
    fewer = values("TOTAL", "132", "33", "154", "44")
    moved = values("TOTAL", "132", "33", "154", "44", "22").replace("154", "   154")
    near = values("TOTAL", "132", "33", "154", "44", "22").replace("154 ", " 154")
    for body in (fewer, moved):
        found = stop_of(cut_pages(ONWARD, (CAPTIONED, page(4, body)), ON))
        assert (found.code, found.page) == ("continuation_lanes_differ", 4)
    assert cut_of(cut_pages(ONWARD, (CAPTIONED, page(4, near)), ON)).findings == ()


def test_a_page_of_a_table_that_continues_with_no_row_is_a_warning() -> None:
    pages = (CAPTIONED, page(4, header()), page(5, COMMENTARY), page(6, TOTAL))
    cut = cut_of(cut_pages(ONWARD, (page(2, COMMENTARY), *pages), ON))
    assert [each.number for each in cut.pages] == [3, 6]
    assert [(f.severity, f.code, f.page) for f in cut.findings] == [
        (Severity.WARN, "commentary_page", 2),
        (Severity.WARN, "page_without_rows", 4),
        (Severity.WARN, "page_without_rows", 5),
    ]
    assert stop_of(cut_pages(ONWARD, (page(4, header()),), ON)).code == "no_grid_page"
    assert stop_of(cut_pages(LAYOUT, pages[:2], ON)).code == "column_unbound"


def test_a_row_that_the_body_rule_does_not_know_on_a_page_with_no_other_is_a_finding() -> None:
    known = BodyRule(start=lambda line: line.text.startswith("Parks"), stop=None)
    pages = (CAPTIONED, page(4, f"{TOTAL}\nA note under it"))
    cut = cut_of(cut_pages(replace(ONWARD, body=known), pages, ON))
    assert [(f.severity, f.code, f.page) for f in cut.findings] == [
        (Severity.BLOCK, "row_in_header", 4)
    ]
