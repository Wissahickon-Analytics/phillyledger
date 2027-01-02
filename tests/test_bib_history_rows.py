import tomllib
from collections import Counter
from collections.abc import Callable, Iterable
from csv import DictReader
from dataclasses import replace
from datetime import date
from functools import cache
from importlib import import_module
from re import compile

from tests.bib_statements import SCAN_PAGES, STATEMENT_PAGES
from tests.test_registry_data import DATA, REPO, registry, versions

from checkedtables.cells import Amount, Blank
from checkedtables.columns import Lane, choose_era
from checkedtables.lines import Line, lines_text
from checkedtables.refs import Box, WordRef
from checkedtables.table import Finding, Row, RowKey, RowKind, Severity, Table
from checkedtables.text import normalize_label
from checkedtables.words import Document, Page, Word
from datadesk.core.context import Failed, ParseContext, Parsed, RepoSnapshot
from datadesk.core.parse_plan import ParseJob, parse_context
from datadesk.core.records import blank_cells, label_printed
from datadesk.core.registry.model import Alias, Dated, Entity, EntityKind, LookupScope, Registry
from datadesk.core.registry.resolve import labels_for
from datadesk.core.tables.bib_history import ERAS, TABLE, parse
from datadesk.shell.gather import gather_repo

BOOKS = (2009, 2010, *range(2016, 2028))
WORDS = REPO / "packages/datadesk/tests/fixtures/words"
LABELED = REPO / "docs/evidence/labeled"
GRAND_TOTAL = RowKey.of(line="total_general_fund")
SINKING_FUND = "phl_dept_sinking_fund_commission"
YEAR = compile(r"\d{4}")
# The classes that the supplemental reports split and the book joins (registry/classes.toml).
SUPPLEMENTAL_CLASSES = {
    "phl_class_materials_supplies",
    "phl_class_equipment",
    "phl_class_pension_contributions",
    "phl_class_other_employee_benefits",
    "phl_class_debt_service_principal",
    "phl_class_debt_service_interest",
    "phl_class_short_term_interest",
}

# Each seam of shape 9, with the page on either side: the last text book before the name or the
# scope changes and the first after it, each with the heading it prints and the entity it takes.
SEAMS = (
    (
        "streets_to_sanitation",
        (2025, 84, "Streets", "phl_group_streets_sanitation"),
        (2026, 85, "Sanitation", "phl_dept_streets_sanitation"),
    ),
    (
        "disposal",
        (2025, 84, "Streets-Disposal", "phl_dept_streets_disposal"),
        (2026, 84, "Sanitation-Disposal", "phl_dept_streets_disposal"),
    ),
    (
        "education_to_children_and_families",
        (2020, 79, "Office of Education", "phl_dept_office_of_education"),
        (2021, 79, "Office of Children and Families", "phl_dept_office_of_children_and_families"),
    ),
    (
        "children_and_families_to_education",
        (2025, 81, "Office of Children and Families", "phl_dept_office_of_children_and_families"),
        (2026, 82, "Office of Education", "phl_dept_office_of_education"),
    ),
    (
        "housing_trust_fund",
        (2025, 79, "Finance", "phl_dept_finance"),
        (2026, 79, "Finance-Payment to Housing Trust Fund", "phl_finance_housing_trust_payment"),
    ),
    (
        "streets_to_streets_transportation",
        (2014, 79, "Streets", "phl_dept_streets"),
        (2015, 79, "Streets-Transportation", "phl_dept_streets"),
    ),
    (
        "recreation_to_parks_and_recreation",
        (2010, 80, "Recreation", "phl_dept_recreation"),
        (2011, 92, "Parks and Recreation", "phl_dept_parks_and_recreation"),
    ),
    (
        "property_assessment_beside_revision_of_taxes",
        (2011, 87, "Board of Revision of Taxes", "phl_dept_board_of_revision_of_taxes"),
        (2012, 80, "Office of Property Assessment", "phl_dept_office_of_property_assessment"),
    ),
    (
        "streets_transportation_to_streets",
        (2017, 84, "Streets-Transportation", "phl_dept_streets"),
        (2018, 80, "Streets", "phl_group_streets_sanitation"),
    ),
    (
        "city_representative_commerce",
        (2009, 74, "City Representative/Commerce", "phl_group_city_representative_commerce"),
        (2010, 75, "Commerce", "phl_dept_commerce"),
    ),
    (
        "md_citizens_police_oversight",
        (
            2025,
            81,
            "Managing Director-Citizens Police Oversight Commission",
            "phl_managing_director_citizens_police_oversight_commission",
        ),
        (
            2026,
            78,
            "Citizens Police Oversight Commission",
            "phl_dept_citizens_police_oversight_commission",
        ),
    ),
    (
        "md_public_safety",
        (2025, 81, "Managing Director-Public Safety", "phl_managing_director_public_safety"),
        (2026, 83, "Office of Public Safety", "phl_dept_office_of_public_safety"),
    ),
    (
        "legal_services_to_defenders",
        (
            2023,
            77,
            "Managing Director-Legal Services",
            "phl_dept_managing_director_legal_services",
        ),
        (2024, 82, "Managing Director-Defenders Association", "phl_defender_association"),
    ),
    (
        "community_schools_to_education",
        (
            2018,
            77,
            "Office of Community Schools & Pre-K",
            "phl_dept_office_of_community_schools_and_pre_k",
        ),
        (2019, 80, "Office of Education", "phl_dept_office_of_education"),
    ),
    (
        "planning_and_development",
        (
            2017,
            81,
            "Mayor - Planning and Development",
            "phl_dept_office_of_planning_and_development",
        ),
        (2018, 78, "Planning and Development", "phl_dept_planning_and_development"),
    ),
)

# The eight cells of fact 8 that print no word: book, page, line and column.
BLANKS = {
    (2009, 73, "Contrib., Indemnities & Taxes", "prior_actual"),
    (2009, 74, "Advances & Miscellaneous Payments", "prior_actual"),
    (2009, 74, "Advances & Miscellaneous Payments", "estimate"),
    (2009, 75, "Payments to Other Funds", "budget"),
    (2009, 77, "Personal Services", "prior_actual"),
    (2009, 77, "Personal Services", "estimate"),
    (2016, 81, "Payments to Other Funds", "budget"),
    (2021, 79, "Contrib., Indemnities & Taxes", "estimate"),
}

# The words each column prints below its year, read from the pages and not from the parser.
CAPTIONS = {
    "prior_actual": "Actual Obligations",
    "prior_increase": "Increase/ (Decrease)",
    "prior_adopted": "Adopted Obligations",
    "estimate_increase": "Increase/ (Decrease)",
    "estimate": "Estimated Obligations",
    "budget_increase": "Increase/ (Decrease)",
    "budget": "Adopted Budget",
}


def edition(year: int) -> str:
    return f"bib:{year}-06-30:adopted"


def pages(year: int) -> tuple[int, ...]:
    paths = WORDS.glob(f"bib_{year}_06_30_adopted_p*.py")
    numbers = sorted(int(path.stem.rsplit("_p", 1)[1]) for path in paths)
    statements = STATEMENT_PAGES | SCAN_PAGES
    return tuple(number for number in numbers if (year, number) not in statements)


def fixture_page(year: int, number: int) -> Page:
    stem = f"bib_{year}_06_30_adopted_p{number}"
    return import_module(f"packages.datadesk.tests.fixtures.words.{stem}").PAGE


@cache
def document(year: int) -> Document:
    sha = versions()[edition(year)].sha256
    numbers = pages(year)
    assert numbers, f"{edition(year)} has no word fixture"
    return Document(sha, tuple(fixture_page(year, number) for number in numbers))


@cache
def repo() -> RepoSnapshot:
    snapshot = gather_repo(REPO)
    assert isinstance(snapshot, RepoSnapshot), snapshot
    return snapshot


def context(year: int) -> ParseContext:
    return parse_context(ParseJob(versions()[edition(year)].sha256, TABLE, ()), repo())


@cache
def parsed(year: int) -> Parsed:
    result = parse(document(year), context(year))
    assert isinstance(result, Parsed), result
    return result


def table(year: int) -> Table:
    (only,) = parsed(year).tables
    return only


def of_kind(year: int, kind: RowKind) -> list[Row]:
    return [row for row in table(year).rows if row.kind is kind]


def part(key: RowKey, name: str) -> str:
    return dict(key.parts)[name]


def labeled(name: str) -> list[dict[str, str]]:
    with (LABELED / name).open(encoding="utf-8") as file:
        return list(DictReader(file, delimiter="\t"))


def filed_headings() -> dict[tuple[str, int], str]:
    return {
        (normalize_label(row["heading"]), int(year)): row["entity"]
        for row in labeled("bib_history_headings.tsv")
        for year in row["fiscal_years"].split(",")
    }


def filed_in(years: Iterable[int]) -> dict[tuple[str, int], str]:
    chosen = set(years)
    return {place: entity for place, entity in filed_headings().items() if place[1] in chosen}


def headings_found(years: Iterable[int]) -> dict[tuple[str, int], str | None]:
    return {
        (row.label.norm, year): row.entity
        for year in years
        for row in of_kind(year, RowKind.HEADING)
    }


def listed() -> list[dict[str, str]]:
    return labeled("bib_history_departments.tsv")


def table_p1_entities() -> set[str]:
    rows = tomllib.loads((DATA / "rows" / "qcmr_positions.toml").read_text(encoding="utf-8"))
    return {row["entity"] for row in rows["row"] if "entity" in row}


def holds(dated: Dated, year: int) -> bool:
    first, last = dated.first_fy, dated.last_fy
    return (first is None or first <= year) and (last is None or year <= last)


def unlisted_departments(reg: Registry, p1: set[str], listed_ids: set[str]) -> list[str]:
    return sorted(
        entity.id
        for entity in reg.entities
        if entity.kind is EntityKind.DEPARTMENT
        and not entity.parents
        and entity.id not in p1 | listed_ids
    )


def misfiled(
    reg: Registry,
    p1: set[str],
    filed: dict[tuple[str, int], str],
    listed_books: set[tuple[str, int]],
) -> list[str]:
    parents = {entity.id: entity.parents for entity in reg.entities}
    by_book: dict[int, set[str]] = {}
    for (_, year), entity in filed.items():
        by_book.setdefault(year, set()).add(entity)
    return sorted(
        f"{entity} in {year}"
        for year, entities in by_book.items()
        for entity in entities
        if entity not in p1
        and (entity, year) not in listed_books
        and not any(
            holds(parent, year) and parent.value in p1 & entities
            for parent in parents.get(entity, ())
        )
    )


def assert_every_block_has_a_department_and_no_two_share_one(year: int) -> None:
    kinds = {entity.id: entity.kind for entity in registry().entities}
    entities = [row.entity for row in of_kind(year, RowKind.HEADING)]
    assert entities, year
    assert {kinds.get(entity) for entity in entities} <= {
        EntityKind.DEPARTMENT,
        EntityKind.GROUP,
    }, year
    assert len(set(entities)) == len(entities), year
    codes = {finding.code for finding in parsed(year).findings}
    assert codes & {"unknown_department", "ambiguous_department", "duplicate_row"} == set()
    for row in table(year).rows:
        if row.key != GRAND_TOTAL:
            assert row.entity == part(row.key, "dept"), (year, row.key)


def assert_every_class_line_has_one_of_the_eight_classes(year: int) -> None:
    every = {entity.id for entity in registry().entities if entity.kind is EntityKind.CLASS}
    classes = every - SUPPLEMENTAL_CLASSES
    assert (len(every), len(classes)) == (15, 8)
    scope = LookupScope(TABLE, year, versions()[edition(year)].sha256)
    for row in of_kind(year, RowKind.ITEM):
        spelled = part(row.key, "class")
        assert spelled in classes, (year, row.key)
        assert row.label.text in labels_for(registry(), spelled, scope), (year, row.label)


def test_every_block_of_every_text_book_has_a_department_and_no_two_share_one() -> None:
    for year in BOOKS:
        assert_every_block_has_a_department_and_no_two_share_one(year)


def test_every_class_line_has_one_of_the_eight_classes() -> None:
    for year in BOOKS:
        assert_every_class_line_has_one_of_the_eight_classes(year)


def test_each_heading_is_filed_as_the_labeled_file_says() -> None:
    assert headings_found(BOOKS) == filed_in(BOOKS)


def test_each_seam_has_a_page_on_either_side() -> None:
    for name, *sides in SEAMS:
        for year, page, heading, entity in sides:
            assert page in pages(year), name
            assert [
                row.entity
                for row in of_kind(year, RowKind.HEADING)
                if row.page == page and row.label.norm == normalize_label(heading)
            ] == [entity], (name, year)


def test_a_heading_the_registry_lacks_stops_its_book() -> None:
    ctx = context(2027)
    entities = tuple(e for e in ctx.registry.entities if e.id != "phl_dept_board_of_ethics")
    result = parse(document(2027), replace(ctx, registry=replace(ctx.registry, entities=entities)))
    assert isinstance(result, Failed)
    assert [
        (finding.severity, finding.subject.rsplit(":", 1)[1], finding.page)
        for finding in result.findings
        if finding.code == "unknown_department"
    ] == [(Severity.BLOCK, "Board of Ethics", 81)]


def test_a_heading_two_entities_answer_to_is_ambiguous() -> None:
    ctx = context(2027)
    council = Alias("phl_dept_city_council", "Board of Ethics", (TABLE,), None, None)
    plant = replace(ctx.registry, aliases=(*ctx.registry.aliases, council))
    result = parse(document(2027), replace(ctx, registry=plant))
    assert isinstance(result, Parsed)
    assert [
        (finding.severity, finding.subject.rsplit(":", 1)[1])
        for finding in result.findings
        if finding.code == "ambiguous_department"
    ] == [(Severity.BLOCK, "Board of Ethics")]


def test_two_headings_that_resolve_to_one_id_are_a_duplicate_row() -> None:
    ctx = context(2027)
    entities = tuple(
        replace(entity, id="phl_dept_board_of_ethics")
        if entity.id == "phl_dept_city_treasurer"
        else entity
        for entity in ctx.registry.entities
    )
    result = parse(document(2027), replace(ctx, registry=replace(ctx.registry, entities=entities)))
    assert isinstance(result, Parsed)
    (duplicate,) = [finding for finding in result.findings if finding.code == "duplicate_row"]
    assert duplicate.severity is Severity.BLOCK
    assert "dept=phl_dept_board_of_ethics" in duplicate.subject
    (built,) = result.tables
    keys = [row.key for row in built.rows]
    assert len(keys) == len(set(keys))
    assert "City Treasurer" not in {row.label.text for row in built.rows}


# The owner of two sources on page 26 of the FY2027 book, which no obligation history names
# (docs/evidence/labeled/bib_revenue_schedule_owners.tsv).
STATE_AUTHORITY = "phl_pennsylvania_intergovernmental_cooperation_authority"
# The heading over one source of no department on page 20 of the supplemental report of FY2010.
OTHER_DEPARTMENTS = "phl_dept_other_departments"
IN_NO_HISTORY = {STATE_AUTHORITY, OTHER_DEPARTMENTS}


def test_a_department_with_no_parent_is_one_of_table_p_1_or_is_listed() -> None:
    listed_ids = {row["entity"] for row in listed()} | IN_NO_HISTORY
    assert unlisted_departments(registry(), table_p1_entities(), listed_ids) == []
    headings = {
        (year, row.page, row.label.norm): row.entity
        for year in sorted({int(row["book"]) for row in listed()})
        for row in of_kind(year, RowKind.HEADING)
    }
    for row in listed():
        place = (int(row["book"]), int(row["page"]), normalize_label(row["heading"]))
        assert headings.get(place) == row["entity"], row


def test_a_block_shares_its_book_with_its_department_or_is_listed() -> None:
    books = {(row["entity"], int(row["book"])) for row in listed()}
    assert misfiled(registry(), table_p1_entities(), filed_headings(), books) == []


def test_a_listed_department_prints_personal_services_only_where_its_row_says() -> None:
    for row in listed():
        year = int(row["book"])
        classes = {
            part(line.key, "class")
            for line in of_kind(year, RowKind.ITEM)
            if line.entity == row["entity"]
        }
        assert ("phl_class_personal_services" in classes) == (row["personal_services"] == "yes")


def test_a_department_under_a_second_id_is_named() -> None:
    second = "phl_dept_board_of_ethics_office"
    alone = Entity(second, EntityKind.DEPARTMENT, (Dated("Board of Ethics", None, None),))
    plant = replace(registry(), entities=(*registry().entities, alone))
    listed_ids = {row["entity"] for row in listed()} | IN_NO_HISTORY
    assert unlisted_departments(plant, table_p1_entities(), listed_ids) == [second]
    block = replace(alone, parents=(Dated("phl_dept_aviation", None, None),))
    plant = replace(registry(), entities=(*registry().entities, block))
    filed = {
        place: second if entity == "phl_dept_board_of_ethics" else entity
        for place, entity in filed_headings().items()
    }
    books = {(row["entity"], int(row["book"])) for row in listed()}
    assert unlisted_departments(plant, table_p1_entities(), listed_ids) == []
    ethics = sorted(year for (_, year), entity in filed.items() if entity == second)
    assert ethics
    assert misfiled(plant, table_p1_entities(), filed, books) == [
        f"{second} in {year}" for year in ethics
    ]


def is_years(line: Line) -> bool:
    return all(YEAR.fullmatch(word.text) for word in line.words)


def printed_over(lane: Lane, lines: Iterable[Line]) -> list[str]:
    return [
        word.text
        for line in lines
        for word in line.words
        if lane.x0 < (word.box.x0 + word.box.x1) / 2 <= lane.x1
    ]


def assert_each_column_binds_under_its_captions(year: int) -> None:
    (cut,) = parsed(year).cuts
    for page in cut.pages:
        (at,) = [i for i, line in enumerate(page.header) if is_years(line)]
        under: list[tuple[str, str]] = []
        for column, lane in page.binding.columns:
            assert lane is not None, (year, page.number, column.name)
            under.append((column.name, " ".join(printed_over(lane, page.header[at + 1 :]))))
        bound = [name for name, _ in page.binding.captions]
        assert bound == [name for name, _ in under], (year, page.number)
        assert under == [(name, CAPTIONS[name]) for name, _ in under], (year, page.number)


def assert_each_value_column_prints_its_fiscal_year(year: int) -> None:
    offsets = {"prior_actual": -2, "prior_adopted": -1, "estimate": -1, "budget": 0}
    (cut,) = parsed(year).cuts
    for page in cut.pages:
        (years,) = [line for line in page.header if is_years(line)]
        for column, lane in page.binding.columns:
            assert lane is not None, (year, page.number, column.name)
            over = [int(text) for text in printed_over(lane, [years])]
            printed = [year + offsets[column.name]] if column.name in offsets else []
            assert over == printed, (year, page.number, column.name)


def test_each_text_book_has_the_layout_its_caption_line_prints() -> None:
    layouts = {year: table(year).era for year in BOOKS}
    assert layouts == {**dict.fromkeys(BOOKS, "five"), 2026: "six", 2027: "seven"}
    assert Counter(layouts.values()) == {"five": 12, "six": 1, "seven": 1}
    for year in BOOKS:
        assert_each_column_binds_under_its_captions(year)


def test_a_five_column_header_dated_fy2027_is_out_of_range() -> None:
    (cut,) = parsed(2025).cuts
    header = lines_text(cut.pages[0].header)
    five = choose_era(ERAS, header, date(2025, 6, 30))
    assert not isinstance(five, Finding)
    assert five.name == "five"
    found = choose_era(ERAS, header, date(2027, 6, 30))
    assert isinstance(found, Finding)
    assert (found.severity, found.code) == (Severity.BLOCK, "era_out_of_range")


def test_each_value_column_prints_its_fiscal_year() -> None:
    for year in BOOKS:
        assert_each_value_column_prints_its_fiscal_year(year)


def test_a_wrapped_heading_is_one_department() -> None:
    (row,) = [
        row
        for row in of_kind(2009, RowKind.HEADING)
        if row.page == 75 and row.label.text.startswith("Finance-Contribution")
    ]
    assert row.label.text == "Finance-Contribution to School District"
    assert row.entity == "phl_dept_finance_school_district_contribution"
    assert [row for row in table(2009).rows if row.label.text.startswith("to School")] == []
    assert [
        (finding.severity, finding.subject.rsplit(":", 1)[1])
        for finding in parsed(2009).findings
        if finding.code == "joined_label" and finding.page == 75
    ] == [(Severity.WARN, "Finance-Contribution")]


def test_a_footnote_mark_is_kept_off_the_name() -> None:
    (row,) = [
        row
        for row in of_kind(2026, RowKind.HEADING)
        if row.page == 78 and row.label.text.startswith("Citizens")
    ]
    assert (row.label.text, row.label.marks, row.entity) == (
        "Citizens Police Oversight Commission",
        ("(1)",),
        "phl_dept_citizens_police_oversight_commission",
    )
    (wrapped,) = [
        row
        for row in of_kind(2022, RowKind.HEADING)
        if row.page == 73 and "Creative" in row.label.text
    ]
    assert (wrapped.label.text, wrapped.label.marks, wrapped.entity) == (
        "Office of Arts & Culture & the Creative Economy",
        ("(5)",),
        "phl_dept_office_of_arts_and_culture",
    )


def test_the_notes_and_the_page_number_make_no_row() -> None:
    (cut,) = parsed(2026).cuts
    (page,) = [page for page in cut.pages if page.number == 78]
    assert [line.text.split()[0] for line in page.furniture] == ["(1)", "(2)", "75"]
    assert [column.name for column, lane in page.binding.columns if lane is not None] == [
        "prior_actual",
        "prior_adopted",
        "estimate_increase",
        "estimate",
        "budget_increase",
        "budget",
    ]
    cells = [word.text for raw in page.raws for _, words in raw.cells for word in words]
    assert "75" not in cells
    labels = [row.label.printed for row in table(2026).rows if row.page == 78]
    assert [label for label in labels if label.startswith("(")] == []


def test_the_sinking_fund_heading_is_no_debt_service_line() -> None:
    for year, page, heading, classes in (
        (2009, 75, "Debt Service (Sinking Fund)", ["Purchase of Services", "Debt Service"]),
        (
            2027,
            88,
            "Sinking Fund Commission (Debt Service)",
            ["Purchase of Services", "Debt Service"],
        ),
    ):
        (row,) = [row for row in of_kind(year, RowKind.HEADING) if row.label.text == heading]
        assert (row.page, row.entity) == (page, SINKING_FUND)
        lines = [line for line in of_kind(year, RowKind.ITEM) if line.entity == SINKING_FUND]
        assert [line.label.text for line in lines] == classes
        assert part(lines[-1].key, "class") == "phl_class_debt_service"


def assert_each_row_s_key_and_its_parent_s_hold_the_department_s_id(year: int) -> None:
    ids = {entity.id for entity in registry().entities}
    for row in table(year).rows:
        dept = row.entity
        if row.kind is RowKind.TOTAL:
            assert (row.key, row.parent, dept) == (GRAND_TOTAL, None, None), year
            continue
        assert dept is not None and dept in ids, (year, row.key)
        match row.kind:
            case RowKind.HEADING:
                expected = (RowKey.of(dept=dept), None)
            case RowKind.ITEM:
                key = RowKey.of(**{"class": part(row.key, "class"), "dept": dept})
                expected = (key, RowKey.of(dept=dept, line="total"))
            case _:
                assert row.kind is RowKind.SUBTOTAL, (year, row.key)
                expected = (RowKey.of(dept=dept, line="total"), GRAND_TOTAL)
        assert (row.key, row.parent) == expected, (year, row.key)


def test_a_row_s_key_and_its_parent_s_hold_the_department_s_id() -> None:
    for year in BOOKS:
        assert_each_row_s_key_and_its_parent_s_hold_the_department_s_id(year)


def test_each_text_book_has_as_many_blocks_and_rows_as_its_pages_print() -> None:
    counted = {
        (row["edition"], int(row["page"])): tuple(
            int(row[name]) for name in ("blocks", "class_lines", "totals", "grand_totals")
        )
        for row in labeled("bib_history_counts.tsv")
    }
    kinds = (RowKind.HEADING, RowKind.ITEM, RowKind.SUBTOTAL, RowKind.TOTAL)
    parsed_counts = {
        (edition(year), number): tuple(
            sum(row.kind is kind and row.page == number for row in table(year).rows)
            for kind in kinds
        )
        for year in BOOKS
        for number in pages(year)
    }
    assert parsed_counts == counted


def blank(year: int) -> set[tuple[int, int, str, str]]:
    built = table(year)
    return {
        (year, row.page, label_printed(row.label), column.name)
        for row in built.rows
        if row.kind is not RowKind.HEADING
        for column, cell in zip(built.columns, row.cells, strict=True)
        if column.printed and isinstance(cell, Blank)
    }


def unnoted(year: int) -> Parsed:
    result = parse(document(year), replace(context(year), notes=()))
    assert isinstance(result, Parsed), result
    return result


def test_the_text_books_have_the_eight_blank_cells_of_fact_8() -> None:
    assert {cell for year in BOOKS for cell in blank(year)} == BLANKS
    found = Counter(
        (year, finding.page)
        for year in BOOKS
        for finding in unnoted(year).findings
        if finding.code == "blank_cell"
    )
    assert found == Counter((year, page) for year, page, _, _ in BLANKS)


def test_a_heading_row_gives_no_blank_cell() -> None:
    for year in BOOKS:
        built = table(year)
        headings = len(of_kind(year, RowKind.HEADING))
        as_lines = replace(
            built,
            rows=tuple(
                replace(row, kind=RowKind.ITEM) if row.kind is RowKind.HEADING else row
                for row in built.rows
            ),
        )
        skipped, _ = blank_cells(built, ())
        counted, _ = blank_cells(as_lines, ())
        assert len(skipped) == len(blank(year)), year
        assert len(counted) - len(skipped) == headings * len(built.columns), year


def test_no_class_line_of_a_text_book_prints_no_value() -> None:
    for year in BOOKS:
        assert [
            (row.page, row.label.printed)
            for row in of_kind(year, RowKind.ITEM)
            if all(isinstance(cell, Blank) for cell in row.cells)
        ] == [], year


def words_of(row: Row) -> set[WordRef]:
    return {ref for cell in row.cells if isinstance(cell, Amount) for ref in cell.words}


def planted(year: int, change: Callable[[Page], Iterable[Word]]) -> Document:
    pages_ = tuple(replace(page, words=tuple(change(page))) for page in document(year).pages)
    return Document(document(year).sha256, pages_)


def test_a_value_less_debt_service_line_under_a_heading_is_a_class_line() -> None:
    purchase, debt = [line for line in of_kind(2027, RowKind.ITEM) if line.entity == SINKING_FUND]
    gone = {*purchase.label_words, *words_of(purchase), *words_of(debt)}
    doc = planted(2027, lambda page: (word for word in page.words if word.ref not in gone))
    result = parse(doc, context(2027))
    assert isinstance(result, Parsed)
    (built,) = result.tables
    block = [row for row in built.rows if row.entity == SINKING_FUND]
    assert [(row.kind, row.label.text) for row in block] == [
        (RowKind.HEADING, "Sinking Fund Commission (Debt Service)"),
        (RowKind.ITEM, "Debt Service"),
        (RowKind.SUBTOTAL, "Total"),
    ]
    assert block[1].key == RowKey.of(**{"class": "phl_class_debt_service", "dept": SINKING_FUND})
    assert all(isinstance(cell, Blank) for cell in block[1].cells)
    assert [f for f in result.findings if f.code == "joined_label" and f.page == 88] == []
    blanks = [f for f in result.findings if f.code == "blank_cell" and f.page == 88]
    assert len(blanks) == len(built.columns)


def test_a_respaced_class_spelling_with_values_is_an_unknown_row() -> None:
    (line,) = [
        row
        for row in of_kind(2027, RowKind.ITEM)
        if row.entity == "phl_dept_finance_employee_benefits"
    ]
    assert line.label.text == "Pers. Svcs.-Emp.Benefits"

    def respaced(page: Page) -> Iterable[Word]:
        for word in page.words:
            if word.ref not in line.label_words or word.text != "Svcs.-Emp.Benefits":
                yield word
                continue
            box, middle = word.box, (word.box.x0 + word.box.x1) / 2
            yield replace(word, text="Svcs.-", box=Box(box.x0, box.top, middle - 1, box.bottom))
            ref = WordRef(word.ref.doc_sha256, page.number, len(page.words))
            yield replace(word, ref=ref, text="Emp.Benefits", box=replace(box, x0=middle + 1))

    result = parse(planted(2027, respaced), context(2027))
    assert isinstance(result, Parsed)
    assert [
        (finding.severity, finding.subject.rsplit(":", 1)[1])
        for finding in result.findings
        if finding.code == "unknown_row"
    ] == [(Severity.BLOCK, "Pers. Svcs.- Emp.Benefits")]
