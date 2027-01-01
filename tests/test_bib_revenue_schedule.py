from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from packages.datadesk.tests.core.editions import repo
from tests.bib_statements import (
    SCHEDULE,
    SCHEDULE_FIXTURES,
    TEXT_BOOKS,
    VALUES,
    checked,
    codes_of,
    context,
    edition,
    every_book,
    evidence,
    lines_of,
    parsed,
    statement_page,
    tables_of,
)
from tests.test_bib_fund_summary import text, word_changed

from checkedtables.cells import Amount, Dash
from checkedtables.checks.dsl import CellsEqual
from checkedtables.checks.engine import Outcome, run_checks
from checkedtables.grammar import RowGrammar, read_grammar
from checkedtables.kinds import DashMeaning
from checkedtables.pipeline import CutPages
from checkedtables.rows import RawRow
from checkedtables.table import Row, RowKind, Severity, Table
from checkedtables.words import Page, Word
from datadesk.core.context import Failed, ParseContext, Parsed, ParsedDocument
from datadesk.core.measures import Basis
from datadesk.core.release.plan import edition_rows
from datadesk.core.tables.bib_revenue_schedule import (
    SCAN_GRAMMAR,
    TEXT_GRAMMAR,
    checks_for,
    grammar_for,
    recap_checks,
    schedule_lines,
)

# Fact 13 of docs/plans/step-11.md: every schedule page of the FY2021 book, and these of FY2022.
NOT_BOLD_OF_FY2022 = {25, 26, 27, 67}
NOT_BOLD_FIXTURES = {(2021, 23), (2022, 25)}


def schedule(year: int, page: int) -> ParsedDocument:
    return parsed(SCHEDULE, year, statement_page(year, page))


def table(year: int, page: int) -> Table:
    (only,) = tables_of(checked(schedule(year, page)), SCHEDULE)
    return only


def result_of(document: ParsedDocument) -> Parsed:
    assert isinstance(document.result, Parsed), document.result
    return document.result


def printed_rows(of: Table) -> dict[str, tuple[str, ...]]:
    return {str(row.key): (row.label.text, *map(text, row.cells)) for row in lines_of(of)}


def read_by(grammar: RowGrammar, lines: Sequence[RawRow]) -> list[tuple[object, ...]]:
    read = read_grammar(lines, grammar)
    rows = [(row.raw.page, row.label.printed, row.key, row.kind, row.parent) for row in read.rows]
    return [*rows, *((finding.code, finding.page) for finding in read.findings)]


def differing(year: int, pages: Sequence[Page], cuts: Iterable[CutPages]) -> tuple[int, list[str]]:
    """Read each bold page, and each schedule with no other page, by both grammars."""
    bold = {page.number for page in pages if any(word.bold for word in page.words)}
    held, differ = 0, []
    for cut in cuts:
        numbers = sorted({page.number for page in cut.pages})
        lines, _ = schedule_lines(cut.raws, context(SCHEDULE, year))
        runs = [[number] for number in numbers if number in bold]
        held += len(runs)
        for run in (*runs, *([numbers] if bold.issuperset(numbers) else [])):
            of_run = [line for line in lines if line.page in run]
            if read_by(TEXT_GRAMMAR, of_run) != read_by(SCAN_GRAMMAR, of_run):
                differ.append(f"{edition(year)} {run}")
    return held, differ


@pytest.mark.parametrize(
    ("year", "page"), [each for each in SCHEDULE_FIXTURES if each not in NOT_BOLD_FIXTURES]
)
def test_both_grammars_give_the_same_rows_of_a_fixture_with_bold(year: int, page: int) -> None:
    cuts = result_of(schedule(year, page)).cuts
    assert differing(year, [statement_page(year, page)], cuts) == (1, [])


def test_the_text_grammar_on_a_scan_page_is_style_unavailable() -> None:
    page = statement_page(2011, 26)
    assert grammar_for(page) is SCAN_GRAMMAR
    (cut,) = result_of(schedule(2011, 26)).cuts
    lines, _ = schedule_lines(cut.raws, context(SCHEDULE, 2011))
    found = read_grammar(lines, TEXT_GRAMMAR).findings
    owners = {"Division of Technology", "Mayor", "Managing Director", "Police", "Streets", "Fire"}
    blocked = {
        finding.subject.rpartition(":")[2]
        for finding in found
        if (finding.code, finding.severity) == ("style_unavailable", Severity.BLOCK)
    }
    assert blocked == owners | {"Public Health"}
    assert read_grammar(lines, SCAN_GRAMMAR).findings == ()


@pytest.mark.enable_socket
def test_both_grammars_give_the_same_rows_where_the_page_has_bold() -> None:
    held, differ = 0, []
    for year, document in schedules_of_the_text_books().items():
        pages, found = differing(year, document.doc.pages, result_of(document).cuts)
        held += pages
        differ += found
    assert (held, differ) == (546 - 37 - len(NOT_BOLD_OF_FY2022), [])


def schedules_of_the_text_books() -> dict[int, ParsedDocument]:
    return {
        year: next(each for each in every_book()[year].parsed if each.table == SCHEDULE)
        for year in TEXT_BOOKS
    }


def shown(of: Table, row: Row, page: str) -> tuple[str, ...]:
    """Return a row as docs/evidence/labeled gives it, its owner and refinement as printed."""
    parts = dict(row.key.parts)
    printed = [each for each in of.rows if each.kind is RowKind.HEADING]
    headings = {
        (each.entity, *(part for part in each.key.parts if part[0] != "agency")): each.label.text
        for each in printed
    }

    def heading(*slots: str) -> str:
        held = [(slot, parts[slot]) for slot in slots if slot in parts]
        named = (part for part in held if part[0] != "agency")
        return headings.get((row.entity, *named), "") if held else ""

    owner = " / ".join(
        dict.fromkeys(filter(None, (heading("agency"), heading("group"), heading("group", "tax"))))
    )
    refinement = heading("agency", "refine") if "refine" in parts else ""
    return (
        page,
        dict(of.id.instance)["fund"],
        dict(of.id.instance)["category"],
        row.label.line_no or "",
        owner,
        refinement,
        row.label.text,
        *map(text, row.cells),
        row.kind.value,
        str(row.key),
        "" if row.parent is None else str(row.parent),
    )


LABELED = (
    "page",
    "fund",
    "category",
    "line_no",
    "owner",
    "refinement",
    "label",
    *VALUES,
    "kind",
    "key",
    "parent",
)


def labeled(year: int) -> list[tuple[str, ...]]:
    return [
        tuple(line[field] for field in LABELED)
        for line in evidence(f"labeled/{SCHEDULE}.tsv")
        if line["edition"] == edition(year)
    ]


@pytest.mark.parametrize(("year", "page"), SCHEDULE_FIXTURES)
def test_a_fixture_with_no_bold_takes_the_scan_grammar(year: int, page: int) -> None:
    takes = SCAN_GRAMMAR if (year, page) in NOT_BOLD_FIXTURES else TEXT_GRAMMAR
    assert grammar_for(statement_page(year, page)) is takes


@pytest.mark.enable_socket
def test_a_page_with_no_bold_takes_the_scan_grammar() -> None:
    scan: set[tuple[int, int]] = set()
    of_fy2021: set[tuple[int, int]] = set()
    for year, document in schedules_of_the_text_books().items():
        numbers = {page.number for cut in result_of(document).cuts for page in cut.pages}
        of_fy2021 |= {(year, number) for number in numbers if year == 2021}
        scan |= {
            (year, page.number)
            for page in document.doc.pages
            if page.number in numbers and grammar_for(page) is SCAN_GRAMMAR
        }
    assert len(of_fy2021) == 37
    assert scan == of_fy2021 | {(2022, page) for page in NOT_BOLD_OF_FY2022}


@pytest.mark.enable_socket
@pytest.mark.parametrize("year", [2021, 2022])
def test_the_pages_with_no_bold_are_read_as_they_are_labeled(year: int) -> None:
    rows = [
        shown(of, row, str(row.page))
        for of in tables_of(every_book()[year], SCHEDULE)
        for row in lines_of(of)
        if year == 2021 or row.page in NOT_BOLD_OF_FY2022
    ]
    assert rows == labeled(year)


@pytest.mark.enable_socket
def test_every_owner_is_the_entity_that_the_list_names() -> None:
    owners: dict[tuple[str, str], dict[int, set[int]]] = defaultdict(lambda: defaultdict(set))
    for year, book in every_book().items():
        for of in tables_of(book, SCHEDULE):
            for row in of.rows:
                if [name for name, _ in row.key.parts] == ["agency"]:
                    assert row.entity is not None, row
                    owners[row.label.text, row.entity][year].add(row.page)
    listed = evidence(f"labeled/{SCHEDULE}_owners.tsv")
    assert {owner: ",".join(map(str, sorted(years))) for owner, years in owners.items()} == {
        (line["name"], line["entity"]): line["books"] for line in listed
    }
    for line in listed:
        year = int(line["edition"][4:8])
        assert int(line["page"]) in owners[line["name"], line["entity"]][year], line


@pytest.mark.parametrize(
    ("year", "page", "instance", "ends"),
    [
        (2021, 23, "fund=phl_fund_general|category=taxes", (2019, 2020, 2021)),
        (
            2022,
            25,
            "fund=phl_fund_general|category=revenue_from_other_governments",
            (2020, 2021, 2022),
        ),
    ],
)
def test_a_fixture_with_no_bold_is_read_as_it_is_labeled(
    year: int, page: int, instance: str, ends: tuple[int, int, int]
) -> None:
    of = table(year, page)
    assert str(of.id) == f"{SCHEDULE}|{instance}"
    printed = {str(row.key) for row in of.rows}
    # A row whose total stands on a later page has no parent on this one.
    held = [
        (*line, parent if parent in printed else "")
        for *line, parent in labeled(year)
        if line[0] == str(page)
    ]
    assert [shown(of, row, str(page)) for row in lines_of(of)] == held
    actual, estimate, budget = ends
    assert [column.caption for column in of.columns] == [
        f"FY {actual} ACTUAL",
        f"FISCAL {estimate} ORIGINAL BUDGET",
        f"FISCAL {estimate} CURRENT ESTIMATE",
        f"FY {budget} BUDGET",
        f"OVER / (UNDER) FY {estimate} AMOUNT",
        f"OVER / (UNDER) FY {estimate} %",
    ]


def test_a_line_with_no_label_adds_up_the_federal_sources_alone() -> None:
    of = table(2010, 55)
    federal = "agency=phl_dept_aviation|line=subtotal|refine=federal"
    parents = {str(row.key): str(row.parent) for row in lines_of(of)}
    source = "agency=phl_dept_aviation|label={}|refine={}"
    assert parents == {
        source.format("airport security projects", "federal"): federal,
        source.format("voluntary airport low emissions", "federal"): federal,
        federal: "line=total",
        source.format("alternative fuel initiative", "state"): "line=total",
        "line=total": "None",
    }
    assert printed_rows(of)[federal] == ("", "1,755", "2,500", "2,500", "6,500", "4,000", "160.0%")


def test_each_tax_of_the_transportation_fund_keeps_its_own_subtotal() -> None:
    rows = {str(row.key): (row.kind, str(row.parent)) for row in lines_of(table(2024, 69))}
    parking, valet = (
        f"agency=phl_dept_revenue|line=subtotal|tax={tax}"
        for tax in ("parking_tax", "valet_parking_tax")
    )
    assert {key: kind for key, kind in rows.items() if "|line=subtotal|" in key} == {
        parking: (RowKind.SUBTOTAL, "line=total"),
        valet: (RowKind.SUBTOTAL, "line=total"),
    }
    assert Counter(parent for _, parent in rows.values()) == {
        parking: 2,
        valet: 2,
        "line=total": 2,
        "None": 1,
    }


def test_the_line_of_a_department_is_keyed_by_the_department() -> None:
    of = table(2009, 48)
    assert {tuple(name for name, _ in row.key.parts) for row in lines_of(of)} == {
        ("agency",),
        ("line",),
    }
    assert printed_rows(of)["agency=phl_dept_law"][0] == "Law"
    assert {str(row.parent) for row in lines_of(of)[:-1]} == {"line=total"}


def test_the_lines_that_sanitation_took_over_are_its_own_in_a_book_that_prints_streets() -> None:
    of = table(2025, 19)
    streets = [row for row in of.rows if row.entity == "phl_group_streets_sanitation"]
    assert [row.label.text for row in streets if row.kind is RowKind.HEADING] == ["Streets"]
    subtotal = "agency=phl_dept_streets_sanitation|line=subtotal"
    assert {row.label.text: (str(row.key), str(row.parent)) for row in streets[1:-1]} == {
        printed: (f"agency={owner}|label={label}", subtotal)
        for printed, owner, label in (
            ("Survey Charges", "phl_group_streets_sanitation", "survey charges"),
            ("Street Permits", "phl_group_streets_sanitation", "street permits"),
            (
                "Prior Year Reimbursements",
                "phl_group_streets_sanitation",
                "prior year reimbursements",
            ),
            (
                "Collection Fees - Housing Authority",
                "phl_dept_streets_sanitation",
                "collection fees housing authority",
            ),
            ("Right of Way Fees", "phl_group_streets_sanitation", "right of way fees"),
            (
                "Disposal of Salvage (Recycling)",
                "phl_dept_streets_sanitation",
                "disposal of salvage recycling",
            ),
            (
                "Commercial Property Collection Fee",
                "phl_dept_streets_sanitation",
                "commercial property collection fee",
            ),
            ("Other", "phl_dept_streets_sanitation", "other"),
        )
    }
    assert (str(streets[-1].key), streets[-1].kind) == (subtotal, RowKind.SUBTOTAL)


def test_the_summary_of_fy2018_ends_in_the_total_it_follows() -> None:
    of = table(2018, 52)
    rows = printed_rows(of)
    first, last = rows["line=total"], rows["line=summary_total"]
    assert (
        first
        == last
        == (
            "Total Revenue from Other Governments",
            *("835,075", "1,448,917", "1,255,352", "1,481,067", "225,715", "18.0%"),
        )
    )
    recap = [row for row in lines_of(of) if ("line", "recap") in row.key.parts]
    assert [row.label.text for row in recap] == [
        "Federal",
        "State",
        "Other Governments",
        "Standby Appropriations",
    ]
    assert {(row.kind, row.parent) for row in recap} == {(RowKind.MEMO, None)}


def test_the_block_that_page_55_of_fy2016_prints_again_is_dropped_by_its_notes() -> None:
    page = statement_page(2016, 55)
    notes = {
        note.id
        for file in repo().records.files
        for note in file.notes
        if note.table == SCHEDULE and note.page == 55
    }
    assert len(notes) == 5
    read = result_of(parsed(SCHEDULE, 2016, page))
    assert read.used == notes
    owners = {part for row in lines_of(read.tables[0]) for part in row.key.parts}
    assert ("agency", "phl_dept_district_attorney") not in owners
    bare = parsed(SCHEDULE, 2016, page, change=lambda ctx: replace(ctx, notes=()))
    kept = {part for row in lines_of(result_of(bare).tables[0]) for part in row.key.parts}
    assert ("agency", "phl_dept_district_attorney") in kept


def test_a_word_beside_an_owner_s_name_is_no_value_of_it() -> None:
    read = result_of(schedule(2027, 19))
    assert [(each.severity, each.code, each.page) for each in read.findings] == [
        (Severity.WARN, "stray_word", 19)
    ]
    parks = "agency=phl_dept_parks_and_recreation"
    (of,) = read.tables
    assert [row.label.text for row in of.rows if str(row.key) == parks] == ["Parks & Recreation"]
    assert sum(str(row.key).startswith(f"{parks}|") for row in of.rows) == 5


def under(page: Page, word: Word, column: str) -> Word:
    """Move a word of a line into a column, under the number that heads it."""
    (number,) = [each.box for each in page.words if each.text == column]
    return replace(word, box=replace(word.box, x0=number.x0, x1=number.x1))


def test_a_word_beside_an_owner_s_name_stops_a_book_before_fy2027() -> None:
    page = statement_page(2025, 19)
    (streets,) = [word for word in page.words if word.text == "Streets**"]
    after = replace(streets.ref, index=max(word.ref.index for word in page.words) + 1)
    marked = (*page.words, replace(under(page, streets, "(8)"), text="n/a", ref=after))
    parted = (
        under(page, word, "(3)") if word.text == "Health" and word.bold else word
        for word in page.words
    )
    assert codes_of(parsed(SCHEDULE, 2025, page)) == []
    for words in (marked, tuple(parted)):
        stopped = parsed(SCHEDULE, 2025, replace(page, words=words))
        assert "stray_word" not in codes_of(stopped)
        assert ("unknown_department" in codes_of(stopped), stopped.tables) == (True, ())


def test_an_owner_whose_name_runs_into_the_first_column_is_read_whole() -> None:
    of = table(2027, 26)
    authority = "agency=phl_pennsylvania_intergovernmental_cooperation_authority"
    (heading,) = [row.label.text for row in of.rows if str(row.key) == authority]
    assert heading == "Pennsylvania Intergovernmental Cooperation Authority"
    rows = printed_rows(of)
    assert rows[f"{authority}|line=subtotal"][1:] == rows["label=pica city account|line=recap"][1:]


def test_a_label_that_wraps_is_one_row() -> None:
    rows = printed_rows(table(2027, 27))
    label = "services performed and costs borne by the general fund"
    assert rows[f"agency=phl_fund_grants_revenue|label={label}"][0] == (
        "Services performed & costs borne by the General Fund"
    )
    assert rows["agency=phl_fund_water|label=" + label + " and payment in lieu of taxes"]


def test_a_dash_is_no_value_to_fy2018_and_zero_from_fy2019() -> None:
    meanings = {
        year: {
            cell.meaning
            for row in table(year, page).rows
            for cell in row.cells
            if isinstance(cell, Dash)
        }
        for year, page in ((2016, 55), (2024, 69))
    }
    assert meanings == {2016: {DashMeaning.NO_VALUE}, 2024: {DashMeaning.ZERO}}


def test_the_change_caption_of_fy2023_page_70_is_read_by_its_note() -> None:
    page = statement_page(2023, 70)
    assert codes_of(parsed(SCHEDULE, 2023, page)) == []
    bare = parsed(SCHEDULE, 2023, page, change=lambda ctx: replace(ctx, notes=()))
    assert codes_of(bare) == ["heading_mismatch", "heading_mismatch"]


@pytest.mark.parametrize(
    ("change", "code"),
    [
        (lambda page: word_changed(page, "080", "020"), "fund_banner_conflict"),
        (lambda page: word_changed(page, "Grants", "Gifts"), "unknown_fund"),
        (lambda page: word_changed(page, "Locally", "Largely", nth=-1), "unknown_schedule"),
        (lambda page: word_changed(page, "Law", "Lore"), "unknown_department"),
    ],
)
def test_a_schedule_whose_names_are_in_no_registry_blocks(
    change: Callable[[Page], Page], code: str
) -> None:
    document = parsed(SCHEDULE, 2009, change(statement_page(2009, 48)))
    assert (codes_of(document), document.tables) == ([code], ())


def test_a_fund_that_two_entities_name_stops_the_schedule_with_both() -> None:
    def twice(ctx: ParseContext) -> ParseContext:
        entities = ctx.registry.entities
        (grants,) = [each for each in entities if each.id == "phl_fund_grants_revenue"]
        other = replace(grants, id="phl_fund_grants_other")
        return replace(ctx, registry=replace(ctx.registry, entities=(*entities, other)))

    result = parsed(SCHEDULE, 2009, statement_page(2009, 48), change=twice).result
    assert isinstance(result, Failed)
    (finding,) = result.findings
    assert (finding.severity, finding.code) == (Severity.BLOCK, "ambiguous_fund")
    assert "phl_fund_grants_other, phl_fund_grants_revenue" in finding.message


def test_two_runs_of_one_schedule_block() -> None:
    page = statement_page(2010, 55)
    later = replace(
        page,
        number=57,
        words=tuple(replace(word, ref=replace(word.ref, page=57)) for word in page.words),
    )
    assert codes_of(parsed(SCHEDULE, 2010, page, later)) == ["several_runs"]


def with_amount(of: Table, key: str, column: str, more: int) -> Table:
    at = [each.name for each in of.columns].index(column)
    rows = []
    for row in of.rows:
        cell = row.cells[at]
        if str(row.key) == key:
            assert isinstance(cell, Amount)
            cell = replace(cell, printed=cell.printed + more)
        rows.append(replace(row, cells=(*row.cells[:at], cell, *row.cells[at + 1 :])))
    return replace(of, rows=tuple(rows))


def failures(of: Table) -> set[tuple[str, str, str]]:
    period = context(SCHEDULE, 2027).period
    results = run_checks((of,), (checks_for("", period), recap_checks((of,)))).results
    return {
        (each.key.check_id, str(each.key.row), str(each.key.column))
        for each in results
        if each.outcome is not Outcome.PASS
    }


def test_the_recap_adds_up_to_the_total_with_the_authorized_adjustments() -> None:
    of = table(2018, 52)
    assert {each for each in failures(of) if each[0] == "recap_adds_up"} == set()
    changed = with_amount(of, "label=state|line=recap", "budget", 1)
    assert {each for each in failures(changed) if each[0] == "recap_adds_up"} == {
        ("recap_adds_up", "line=total", "budget"),
        ("recap_adds_up", "line=summary_total", "budget"),
    }
    general = table(2027, 26)
    assert {each for each in failures(general) if each[0] == "recap_adds_up"} == set()
    changed = with_amount(general, "label=other authorized adjustments", "budget", 1)
    assert ("recap_adds_up", "line=total", "budget") in failures(changed)


def test_the_recap_of_a_column_of_dashes_is_not_added() -> None:
    of = table(2016, 55)
    added = {
        str(check.left[0].column)
        for check in recap_checks((of,)).checks
        if isinstance(check, CellsEqual)
    }
    assert added == set(VALUES) - {"actual", "percent"}


def test_each_amount_of_the_taxes_is_held_by_a_sum() -> None:
    of = table(2021, 23)
    assert failures(of) == set()
    unheld = [
        (str(row.key), column)
        for row in lines_of(of)
        for column in VALUES[:-1]
        if isinstance(row.cells[VALUES.index(column)], Amount)
        and {check for check, _, _ in failures(with_amount(of, str(row.key), column, 1))}
        <= {"increase"}
    ]
    assert unheld == []


def test_a_schedule_prints_flows_in_thousands_of_dollars() -> None:
    book = checked(schedule(2021, 23))
    rows = edition_rows(book, repo().catalog.dataset("bib_fund_statements"), ())
    total = {row.column: row for row in rows if row.row_key == "line=total"}
    assert {(row.basis, row.period_end) for row in total.values()} == {
        (Basis.FLOW, date(year, 6, 30)) for year in (2019, 2020, 2021)
    }
    of = printed_rows(table(2021, 23))["line=total"]
    assert total["budget"].value == Decimal(of[4].replace(",", "")) * 1000


def test_the_percent_is_unchecked() -> None:
    changed = with_amount(table(2021, 23), "line=total", "percent", 1)
    assert failures(changed) == set()
