from collections.abc import Sequence
from csv import DictReader
from dataclasses import replace
from datetime import date
from functools import cache
from pathlib import Path
from re import compile

import pytest
from tests.test_p1_pages import fixture_page

from checkedtables.cells import Text, Unreadable
from checkedtables.columns import ColumnSpec, Era, NumberFormat, lanes_from_extents
from checkedtables.kinds import PercentSign, Presence, SourceKind, Uncaptioned, ValueKind
from checkedtables.lex import lex_cell
from checkedtables.lines import Line, PageLines, group_lines
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.rows import RawRow, stray_findings
from checkedtables.table import Severity, TableId
from checkedtables.text import parse_label
from checkedtables.words import Page, Word, WordSource
from datadesk.core.domain import EditionKey, Period
from datadesk.core.measures import Basis, Derived, Scope, Stated
from datadesk.core.records import EditionNote, NoteKind
from datadesk.core.tables.collections_common import (
    attach_stacked_labels,
    caption_year_findings,
    dedupe_overprint,
    join_displaced_cells,
    lift_label_words,
    money_measures,
    orphan_findings,
    split_welds,
)
from datadesk.core.vocab import Quantity, Window

REPO = Path(__file__).parents[1]
LABELED = REPO / "docs/evidence/labeled/collections_cells.tsv"
CITY, SCHOOL = "collections_city", "collections_school"
STACKED_LABELS = Period(date(2014, 7, 1), date(2015, 11, 30))
NOVEMBER_2015, JUNE_2014 = date(2015, 11, 30), date(2014, 6, 30)
YEAR = r"20\d\d|2,0\d\d"
INCREASE = r"INCREASE( \(DECREASE\))?(?!.*20\d\d)"
STARTS = compile(
    r"GENERAL FUND|PICA |CITY |BUSINESS INCOME|TAXES, GROSS|TOTAL |LOCAL NON-TAX|VALET|STREETS"
    r"|REVENUE FROM|GRANTS|COMMONWEALTH|LESS PICA|REAL ESTATE|LIQUOR"
)


def money(name: str, caption: str, presence: Presence = Presence.REQUIRED) -> ColumnSpec:
    return ColumnSpec(
        name, caption, ValueKind.MONEY, NumberFormat(decimals=None), presence=presence
    )


LEAD = (
    money(
        "prior_year_final",
        r"20\d\d (TO )?(JUNE, ?)?20\d\d|TO (JUNE, ?)?20\d\d",
        Presence.OPTIONAL,
    ),
    money(
        "budget",
        r"FY ?20\d\d (Original |Adopted )?([\d/]+ )?Budget"
        r"|FY ?20\d\d ([\d/]+ )?(ORIGINAL |ADOPTED )?([\d/]+ )?(2015|2016)?BUDGET",
        Presence.OPTIONAL,
    ),
    money("current_estimate", r"CURRENT\s+ESTIMATES", Presence.OPTIONAL),
    money("revised_budget", r"Revised Budget|REVISED BUDGET", Presence.OPTIONAL),
    money("month", YEAR),
    money("month_prior", YEAR),
)
CLOSE = (
    money("fytd_pre_accrual", YEAR),
    money("fytd_prior_pre_accrual", YEAR),
    money("net_accrual", r"NET ACCRUALS"),
    money("net_accrual_prior", r"ACCRUALS"),
)
TAIL = (
    money("fytd", YEAR),
    money("fytd_prior", YEAR),
    money("increase", INCREASE),
    money("remaining", r"TO MEET( \(DECREASE\))? (BUDGET|CURRENT) ESTIMATES?"),
    ColumnSpec(
        "pct",
        r"ESTIM COLL\.?",
        ValueKind.PERCENT,
        NumberFormat(decimals=None, percent=PercentSign.OPTIONAL),
    ),
)
ORDINARY = {
    CITY: (*LEAD, *TAIL),
    SCHOOL: (*LEAD, money("month_increase", INCREASE), *TAIL),
}


def starts(line: Line) -> bool:
    return STARTS.match(line.text) is not None


def eras(series: str) -> tuple[Era, Era]:
    ordinary = Era(
        "ordinary",
        ("NECESSARY",),
        ORDINARY[series],
        (date(2014, 7, 31), None),
        ("NET ACCRUALS",),
    )
    close = Era(
        "close", ("NECESSARY", "NET ACCRUALS"), (*LEAD, *CLOSE, *TAIL), (date(2020, 6, 30), None)
    )
    return ordinary, close


def layout(series: str) -> Layout:
    drop = (r"^-( -)*$", r"^\*", r"^the current and prior allocations")
    return Layout(
        series,
        eras(series),
        BodyRule(starts, None, drop),
        lanes=lanes_from_extents,
        uncaptioned=Uncaptioned.CONTINUE,
    )


@cache
def labeled() -> tuple[dict[str, str], ...]:
    with LABELED.open(encoding="utf-8", newline="") as file:
        return tuple(DictReader(file, delimiter="\t"))


def fixture_pages() -> dict[tuple[str, date], tuple[int, ...]]:
    held: dict[tuple[str, date], tuple[int, ...]] = {}
    for path in (REPO / "packages/datadesk/tests/fixtures/words").glob("collections_*.py"):
        series, year, month, day, page = path.stem.rsplit("_", 4)
        edition = series, date(int(year), int(month), int(day))
        held[edition] = tuple(sorted((*held.get(edition, ()), int(page[1:]))))
    return dict(sorted(held.items()))


def cleaned(series: str, end: date, number: int) -> Page:
    page = fixture_page(f"{series}_{end:%Y_%m_%d}_p{number}")
    return split_welds(dedupe_overprint(page))


@cache
def cut(series: str, end: date, on: date | None = None) -> CutPages:
    pages = [
        PageLines(page.number, page.source.kind, group_lines(page))
        for page in (cleaned(series, end, number) for number in fixture_pages()[series, end])
    ]
    done = cut_pages(layout(series), pages, on or end)
    assert isinstance(done, CutPages), done
    return done


def joined(raws: Sequence[RawRow], end: date) -> tuple[RawRow, ...]:
    lifted = lift_label_words(raws)
    if STACKED_LABELS.start <= end <= STACKED_LABELS.end:
        lifted = attach_stacked_labels(lifted)
    return join_displaced_cells(lifted)


def label(raw: RawRow) -> str:
    return " ".join(word.text for word in raw.label_words)


def texts(raw: RawRow) -> dict[str, str]:
    return {name: " ".join(word.text for word in words) for name, words in raw.cells if words}


def stacked_amounts(series: str) -> list[str]:
    columns = [spec.name for spec, _ in cut(series, NOVEMBER_2015).binding.columns]
    return [
        " ".join(row[column] for column in columns if row[column])
        for row in labeled_page(series, NOVEMBER_2015, 1)
        if row["row_label"] != "SETTLEMENTS"
    ]


def labeled_page(series: str, end: date, page: int) -> list[dict[str, str]]:
    edition = f"{series}:{end}:none"
    return [row for row in labeled() if (row["edition"], row["page"]) == (edition, str(page))]


@pytest.mark.parametrize(("series", "end"), fixture_pages())
def test_each_fixture_page_cuts_the_cells_of_its_labeled_file(series: str, end: date) -> None:
    done = cut(series, end)
    columns = [spec.name for spec, _ in done.binding.columns]
    rows = [raw for raw in joined(done.raws, end) if raw.has_values()]
    printed = [
        (
            raw.page,
            label(raw),
            {**dict.fromkeys(columns, ""), **texts(raw)},
        )
        for raw in rows
    ]
    expected = [
        (
            page,
            row["row_label"],
            {column: row[column] for column in columns},
        )
        for page in fixture_pages()[series, end]
        for row in labeled_page(series, end, page)
    ]
    assert printed == expected
    assert stray_findings(rows) == ()
    specs = {spec.name: spec for spec, _ in done.binding.columns}
    unread = [
        (label(raw), name, cell)
        for raw in rows
        for name, words in raw.cells
        if isinstance(
            cell := lex_cell(words, specs[name], SourceKind.TEXT_LAYER), Text | Unreadable
        )
    ]
    assert unread == []


def test_the_labeled_file_holds_the_rows_of_the_48_fixture_pages_alone() -> None:
    held = {
        (f"{series}:{end}:none", str(page))
        for (series, end), pages in fixture_pages().items()
        for page in pages
    }
    assert len(held) == 48
    assert held - {(row["edition"], row["page"]) for row in labeled()} == {
        ("collections_city:2022-09-30:none", "3")
    }
    assert {(row["edition"], row["page"]) for row in labeled()} <= held


@pytest.mark.parametrize("series", [CITY, SCHOOL])
def test_stacked_labels_join_on_the_page_of_november_2015(series: str) -> None:
    raws = lift_label_words(cut(series, NOVEMBER_2015).raws)
    rows = joined(raws, NOVEMBER_2015)
    assert len(raws) - len(rows) == len(stacked_amounts(series))
    assert [label(raw) for raw in rows if raw.has_values()] == [
        row["row_label"] for row in labeled_page(series, NOVEMBER_2015, 1)
    ]
    assert orphan_findings(rows) == ()


def test_a_line_of_amounts_joins_no_row_with_amounts_and_no_label_of_the_page_above() -> None:
    line = raw("", "4", "5", "6", index=10)
    for above in (raw("HOTEL TAX", "1", "", ""), raw("HOTEL TAX", "", "", "", page=2)):
        assert attach_stacked_labels((above, line)) == (above, line)


def test_no_label_joins_on_the_page_of_december_2015() -> None:
    december = date(2015, 12, 31)
    raws = lift_label_words(cut(CITY, december).raws)
    assert joined(raws, december) == attach_stacked_labels(raws) == raws
    assert [label(raw) for raw in raws if not raw.has_values()] == [
        "GENERAL FUND",
        "WAGE, EARNINGS AND NET PROFITS TAX",
        "CITY WAGE",
        "PICA WAGE TAX",
        "CITY EARNINGS TAX",
        "PICA EARNINGS TAX",
    ]


@pytest.mark.parametrize("series", [CITY, SCHOOL])
def test_no_label_joins_on_a_stacked_page_dated_june_2014(series: str) -> None:
    raws = lift_label_words(cut(series, date(2014, 7, 31)).raws)
    assert joined(raws, JUNE_2014) == raws
    assert len(orphan_findings(raws)) == len([raw for raw in raws if not raw.label_words]) > 0


@pytest.mark.parametrize("series", [CITY, SCHOOL])
def test_the_stacked_page_dated_2016_gives_an_orphan_finding_for_each_amount_line(
    series: str,
) -> None:
    dated = date(2016, 11, 30)
    found = orphan_findings(joined(cut(series, NOVEMBER_2015, dated).raws, dated))
    assert [finding.message for finding in found] == [
        f"no label is on the line of {amounts}" for amounts in stacked_amounts(series)
    ]
    assert {(finding.severity, finding.code, finding.page) for finding in found} == {
        (Severity.BLOCK, "orphan_amounts", 1)
    }


def test_page_3_of_september_2022_prints_no_row_and_is_a_warning() -> None:
    done = cut(CITY, date(2022, 9, 30))
    assert {raw.page for raw in done.raws} == {2}
    assert [(found.severity, found.code, found.page) for found in done.findings] == [
        (Severity.WARN, "page_without_rows", 3)
    ]


def test_the_line_under_the_last_row_of_july_2023_is_the_one_orphan_of_the_fixture_pages() -> None:
    found = [
        (series, end, finding.page, finding.message)
        for series, end in fixture_pages()
        for finding in orphan_findings(joined(cut(series, end).raws, end))
    ]
    message = "no label is on the line of (359,304,205)"
    assert found == [(CITY, date(2023, 7, 31), 4, message)]


def years(
    done: CutPages, end: date, notes: Sequence[EditionNote] = ()
) -> tuple[list[tuple[str, str]], frozenset[str]]:
    findings: list[tuple[str, str]] = []
    used: frozenset[str] = frozenset()
    for page in done.pages:
        if page.binding.captions:
            period = Period(end.replace(day=1), end)
            found, excused = caption_year_findings(page.binding, page.header, period, notes)
            findings += [(each.code, each.subject.split(":")[1]) for each in found]
            used |= excused
    return findings, used


def test_the_columns_of_each_fixture_page_print_the_years_of_its_edition() -> None:
    assert {edition: years(cut(*edition), edition[1]) for edition in fixture_pages()} == {
        edition: ([], frozenset()) for edition in fixture_pages()
    }


@pytest.mark.parametrize(
    ("end", "month"), [(date(2021, 6, 30), "2021"), (date(2021, 7, 31), "2022")]
)
def test_a_month_prints_its_fiscal_year_from_july_2021(end: date, month: str) -> None:
    page = cut(CITY, date(2020, 4, 30)).pages[0]
    captions = (("month", month), ("month_prior", str(int(month) - 1)))
    binding = replace(page.binding, captions=captions)
    period = Period(end.replace(day=1), end)
    assert caption_year_findings(binding, page.header, period, ()) == ((), frozenset())


def misprint(
    id: str,
    printed: str,
    value: str,
    page: int | None,
    kind: NoteKind = NoteKind.HEADER_MISPRINT,
) -> EditionNote:
    sha = Sha256("a" * 64)
    return EditionNote(id, kind, sha, CITY, page, printed, value, "the title names the month")


def test_each_year_that_is_not_the_editions_is_a_finding_unless_a_note_names_it() -> None:
    done, dated = cut(CITY, NOVEMBER_2015), date(2016, 11, 30)
    wrong = ["month", "month_prior", "fytd", "fytd_prior"]
    assert years(done, dated) == ([("heading_mismatch", column) for column in wrong], frozenset())
    notes = (
        misprint("month", "2015", "2016", None),
        misprint("prior", "2014", "2015", 1),
        misprint("another-page", "2016", "2017", 2),
        misprint("another-kind", "2016", "2017", 1, NoteKind.PRINTED_PERIOD),
    )
    excused = frozenset({"month", "prior"})
    assert years(done, dated, notes) == ([("heading_mismatch", "fytd")], excused)
    fiscal = misprint("year-to-date", "2016", "2017", 1)
    assert years(done, dated, (*notes, fiscal)) == ([], excused | {"year-to-date"})


def word(text: str, x0: float, index: int, top: float = 100.0) -> Word:
    ref = WordRef(Sha256("a" * 64), 1, index)
    box = Box(x0, top, x0 + 5 * len(text), top + 8)
    return Word(ref, text, box, bold=False, size=8.0, confidence=None)


def kept(*words: Word) -> list[str]:
    source = WordSource(SourceKind.TEXT_LAYER, "pdfplumber")
    page = Page(Sha256("a" * 64), 1, 792, 612, 0, source, words, ())
    return [each.text for each in dedupe_overprint(page).words]


def test_a_number_printed_whole_over_its_pieces_stays_whole() -> None:
    whole = word("6,613,630", 100, 0)
    pieces = word("6,613", 100, 1), word(",630", 125, 2), word(",", 105, 3)
    assert kept(whole, *pieces) == kept(*pieces, whole) == ["6,613,630"]


def test_a_number_beside_an_equal_one_and_a_number_on_the_next_line_both_stay() -> None:
    month, to_date = word("842,465", 100, 0), word("842,465", 200, 1)
    below = word("842,465", 100, 2, top=112.0)
    assert kept(month, to_date, below) == ["842,465"] * 3


def raw(label_text: str, *amounts: str, page: int = 1, index: int = 0) -> RawRow:
    columns = ("budget", "month", "fytd")
    words = tuple(word(label_text, 0, index) for _ in range(bool(label_text)))
    cells = tuple(
        (name, tuple(word(amount, 300 + 100 * at, index + at + 1) for _ in range(bool(amount))))
        for at, (name, amount) in enumerate(zip(columns, amounts, strict=True))
    )
    return RawRow(page, (), words, cells, (), None, 0.0)


def test_a_footnote_mark_alone_in_a_number_lane_goes_to_the_label() -> None:
    mark, amount = word("*", 122, 8), word("1,234", 900, 9)
    line = replace(raw("TOTAL TAX REVENUE", "", "", ""), stray=(mark, amount))
    (lifted,) = lift_label_words([line])
    printed = parse_label((), lifted.label_words)
    assert (printed.printed, printed.marks) == ("TOTAL TAX REVENUE *", ("*",))
    assert lifted.stray == (amount,)


def rows_of(*raws: RawRow) -> list[tuple[str, str]]:
    return [(label(each), " ".join(texts(each).values())) for each in join_displaced_cells(raws)]


def test_a_displaced_line_joins_the_one_neighbor_that_is_blank_where_it_fills() -> None:
    hotel, line = raw("HOTEL", "1", "2", "3"), raw("", "4", "5", "", index=10)
    hospitality = raw("HOSPITALITY", "", "", "6", index=20)
    joined_below = [("HOTEL", "1 2 3"), ("HOSPITALITY", "4 5 6")]
    assert rows_of(hotel, line, hospitality) == joined_below
    assert rows_of(hospitality, line, hotel) == [*reversed(joined_below)]


def test_a_dash_printed_in_the_column_of_a_displaced_number_yields_to_it() -> None:
    hotel, hospitality = raw("HOTEL", "1", "2", "3"), raw("HOSPITALITY", "4", "", "6", index=20)
    joined = [("HOTEL", "1 2 3"), ("HOSPITALITY", "4 5 6")]
    assert rows_of(hotel, raw("", "-", "5", "", index=10), hospitality) == joined
    current, prior = raw("CURRENT YEAR", "1", "2", "3"), raw("PRIOR YEARS", "-", "5", "6", index=20)
    joined = [("CURRENT YEAR", "1 2 3"), ("PRIOR YEARS", "4 5 6")]
    assert rows_of(current, raw("", "4", "", "", index=10), prior) == joined


@pytest.mark.parametrize(
    ("above", "below"),
    [
        (raw("HOTEL", "", "", "3"), raw("HOSPITALITY", "", "", "6", index=20)),
        (raw("HOTEL", "1", "", "3"), raw("HOSPITALITY", "", "5", "", index=20)),
        (raw("HOTEL", "1", "", "3"), raw("HOSPITALITY", "N/A", "", "6", index=20)),
        (raw("HOTEL TAXES", "", "", ""), raw("", "", "", "6", index=20)),
        (raw("HOTEL", "1", "2", "3"), raw("HOSPITALITY", "", "", "6", page=2, index=20)),
    ],
    ids=[
        "both_are_blank",
        "neither_is_blank",
        "an_n_a_is_no_dash",
        "a_heading_or_no_label",
        "on_the_next_page",
    ],
)
def test_a_displaced_line_stays_alone_when_no_one_neighbor_takes_it(
    above: RawRow, below: RawRow
) -> None:
    line = raw("", "4", "5", "", index=10)
    assert join_displaced_cells((above, line, below)) == (above, line, below)


def scope(end: date, *printed: str) -> Scope:
    period = Period(end.replace(day=1), end)
    return Scope(EditionKey(SCHOOL, period), TableId(SCHOOL), frozenset(printed), end)


@pytest.mark.parametrize("series", [CITY, SCHOOL])
def test_each_column_of_each_era_has_one_measure_in_dollars_or_percent(series: str) -> None:
    for era in eras(series):
        measures = money_measures(era, scope(date(2024, 6, 30), "budget")).columns
        assert [spec.column for spec in measures] == [column.name for column in era.columns]
        assert {spec.column for spec in measures if spec.unit != "USD"} == {"pct"}
        assert {spec.basis for spec in measures} == {Basis.FLOW}


@pytest.mark.parametrize(
    ("end", "printed", "base"),
    [
        (date(2020, 2, 29), ("budget",), "budget"),
        (date(2020, 3, 31), ("budget", "revised_budget"), "revised_budget"),
        (date(2017, 3, 31), ("budget", "current_estimate"), "current_estimate"),
        (date(2016, 3, 31), ("current_estimate",), "current_estimate"),
        (date(2016, 8, 31), ("budget", "current_estimate"), "budget"),
    ],
)
def test_the_remaining_and_the_percent_read_the_newest_budget_of_the_year(
    end: date, printed: tuple[str, ...], base: str
) -> None:
    measures = {
        spec.column: spec.meaning
        for spec in money_measures(eras(CITY)[0], scope(end, "fytd", *printed)).columns
    }
    remaining, pct = measures["remaining"], measures["pct"]
    assert isinstance(remaining, Derived) and isinstance(pct, Derived)
    assert (remaining.of, pct.of) == ((base, "fytd"), ("fytd", base))


def test_an_estimate_printed_before_january_is_that_of_the_year_before() -> None:
    def year(end: date) -> int:
        measures = money_measures(eras(CITY)[0], scope(end, "budget", "current_estimate"))
        (estimate,) = [s.meaning for s in measures.columns if s.column == "current_estimate"]
        assert isinstance(estimate, Stated)
        return estimate.year

    assert (year(date(2016, 6, 30)), year(date(2016, 8, 31))) == (0, -1)


def test_a_june_close_prints_the_year_to_date_in_cash_then_the_accruals_then_both() -> None:
    _, close = eras(CITY)
    measures = money_measures(close, scope(date(2024, 6, 30), "budget", "revised_budget"))
    stated = {
        spec.column: (spec.meaning.quantity, spec.meaning.year)
        for spec in measures.columns
        if isinstance(spec.meaning, Stated) and spec.meaning.window is Window.FISCAL_YTD
    }
    assert stated == {
        "fytd_pre_accrual": (Quantity.CASH, 0),
        "fytd_prior_pre_accrual": (Quantity.CASH, -1),
        "net_accrual": (Quantity.ACCRUALS, 0),
        "net_accrual_prior": (Quantity.ACCRUALS, -1),
        "fytd": (None, 0),
        "fytd_prior": (None, -1),
    }


def test_a_column_that_neither_table_prints_has_no_measure() -> None:
    ordinary, _ = eras(CITY)
    unknown = replace(ordinary, columns=(*ordinary.columns, money("prior_year_budget", "BUDGET")))
    with pytest.raises(KeyError, match="prior_year_budget"):
        money_measures(unknown, scope(date(2024, 5, 31), "budget"))
