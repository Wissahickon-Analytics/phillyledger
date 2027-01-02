from dataclasses import replace
from datetime import date
from importlib import import_module
from pathlib import Path

import pytest
from packages.datadesk.tests.core.editions import repo

from checkedtables.kinds import DashMeaning, Grade, SourceKind
from checkedtables.records import (
    CorrectedReading,
    DashRule,
    EveryRow,
    PanelReading,
    ReviewedReading,
    UntestedReading,
)
from checkedtables.refs import Box, Sha256
from checkedtables.table import RowKey, Severity, Table
from checkedtables.words import Document
from datadesk.core.context import Parsed, Refused
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period
from datadesk.core.parse_plan import ParseJob, parse_context
from datadesk.core.records import (
    DashRuleRecord,
    EditionNote,
    ExpectedTables,
    GlyphNames,
    NoteKind,
    RecordsFile,
    Renderer,
    RepoRecords,
    TablePages,
    Turn,
    WordSourcePlan,
    blank_cells,
)
from datadesk.core.tables.bib_history import TABLE as HISTORY
from datadesk.core.tables.bib_history import parse
from datadesk.core.tables.qcmr_positions import TABLE as POSITIONS
from datadesk.shell.loaders.records import load_records

SHA = Sha256("27abb15278d16ba05605d62eb6b14f8e38646d6039382f6b9b9b8382938f1182")
OTHER = Sha256("7b7bae79629090785261508bdbb8fc931e6b78da077d63595a18606b1b6ba6a2")
TABLES = frozenset({POSITIONS, HISTORY})
PATH = "packages/datadesk/src/datadesk/data/records/qcmr/qcmr_2007_12_31.toml"
OTHER_PATH = "packages/datadesk/src/datadesk/data/records/qcmr/qcmr_2007_09_30.toml"
DECEMBER = EditionKey("qcmr", Period(date(2007, 10, 1), date(2007, 12, 31)))
SEPTEMBER = EditionKey("qcmr", Period(date(2007, 7, 1), date(2007, 9, 30)))
EMPTY = ArchiveIndex(())
REASON = "Scanned report: no Table P-1 page has a text layer."
SCAN = f"""
[[word_source]]
id = "qcmr_2007_12_31_ocr"
doc_sha256 = "{SHA}"
pages = []
source = "ocr"
reason = "{REASON}"
"""
PLAN = WordSourcePlan("qcmr_2007_12_31_ocr", SHA, (), SourceKind.OCR, REASON)
P1 = f"""
[[table_pages]]
id = "qcmr_2007_12_31_p1"
doc_sha256 = "{SHA}"
table = "qcmr_positions"
first = 39
last = 40
turn = 0
reason = "{REASON}"
"""
PAGES = TablePages("qcmr_2007_12_31_p1", SHA, "qcmr_positions", 39, 40, Turn.NONE, REASON)
TABLE_PAGES = f"{PATH}:table_pages 1"
ROOT = Path(__file__).parents[4]
FY2009 = "packages/datadesk/src/datadesk/data/records/bib/bib_2009_06_30_adopted.toml"
FY2009_SHA = Sha256("3b04566991ce074ab9c477f9ee30a4ec13916347f68b9336351da60bbe28285b")
WORDS = "packages.datadesk.tests.fixtures.words"


def version(sha: Sha256, edition: EditionKey) -> DocumentVersion:
    return DocumentVersion(sha, edition, "20251117160106", (), "title", None, None)


def codes(loaded: RepoRecords | Refused) -> list[tuple[str, str]]:
    assert isinstance(loaded, Refused), loaded
    assert {finding.severity for finding in loaded.findings} == {Severity.BLOCK}
    return [(finding.code, finding.subject) for finding in loaded.findings]


def test_load_records_reads_each_word_source_under_the_stem_of_its_file() -> None:
    named = f"""
[[word_source]]
id = "qcmr_2007_09_30_ocr"
doc_sha256 = "{OTHER}"
pages = [40, 41]
source = "ocr"
reason = "{REASON}"
"""
    loaded = load_records([(PATH, SCAN), (OTHER_PATH, named)], EMPTY, TABLES)
    other = WordSourcePlan("qcmr_2007_09_30_ocr", OTHER, (40, 41), SourceKind.OCR, REASON)
    assert loaded == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (PLAN,)), RecordsFile("qcmr_2007_09_30", (other,)))
    )


def test_no_records_file_is_no_record() -> None:
    assert load_records([], EMPTY, TABLES) == RepoRecords(())
    assert load_records([(PATH, "")], EMPTY, TABLES) == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", ()),)
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("[[word_source]\n", [("records_not_toml", PATH)], id="not_toml"),
        pytest.param(
            "a = 1" + "0" * 5000 + "\n", [("records_bad_value", PATH)], id="an_integer_too_long"
        ),
        pytest.param(
            SCAN.replace("word_source", "alias"),
            [("records_unknown_field", PATH)],
            id="a_kind_whose_reader_has_not_landed",
        ),
        pytest.param(
            'word_source = "ocr"\n', [("records_wrong_type", f"{PATH}:word_source")], id="no_array"
        ),
        pytest.param(
            "word_source = [1]\n",
            [("records_wrong_type", f"{PATH}:word_source 1")],
            id="an_item_that_is_no_table",
        ),
        pytest.param(
            SCAN.replace('reason = "', 'turn = 90\nreason = "'),
            [("records_unknown_field", f"{PATH}:word_source 1")],
            id="an_unknown_field",
        ),
        pytest.param(
            SCAN.replace("pages = []\n", ""),
            [("records_missing_field", f"{PATH}:word_source 1")],
            id="no_pages",
        ),
        pytest.param(
            SCAN.replace(f'reason = "{REASON}"', ""),
            [("records_missing_field", f"{PATH}:word_source 1")],
            id="no_reason",
        ),
        pytest.param(
            SCAN.replace("pages = []", 'pages = ["34"]'),
            [("records_wrong_type", f"{PATH}:word_source 1")],
            id="a_page_that_is_text",
        ),
        pytest.param(
            SCAN.replace(f'"{SHA}"', f'"{SHA.upper()}"'),
            [("records_bad_value", f"{PATH}:word_source 1")],
            id="a_sha_that_is_not_one",
        ),
        pytest.param(
            SCAN.replace('source = "ocr"', 'source = "textract"'),
            [("records_bad_value", f"{PATH}:word_source 1")],
            id="a_source_that_is_no_kind",
        ),
        pytest.param(
            SCAN.replace("pages = []", "pages = [0]"),
            [("records_bad_value", f"{PATH}:word_source 1")],
            id="a_page_below_1",
        ),
        pytest.param(
            SCAN.replace("pages = []", "pages = [35, 34]"),
            [("records_bad_value", f"{PATH}:word_source 1")],
            id="pages_out_of_order",
        ),
        pytest.param(
            SCAN.replace('id = "qcmr_2007_12_31_ocr"', 'id = ""'),
            [("records_bad_value", f"{PATH}:word_source 1")],
            id="a_blank_id",
        ),
        pytest.param(
            SCAN + SCAN.replace(SHA, OTHER),
            [("records_duplicate_id", "qcmr_2007_12_31_ocr")],
            id="one_id_twice",
        ),
        pytest.param(
            SCAN + SCAN.replace("_ocr", "_second"),
            [("records_two_word_sources", SHA)],
            id="two_word_sources_of_one_file",
        ),
    ],
)
def test_load_records_refuses_a_word_source_it_cannot_use(
    text: str, expected: list[tuple[str, str]]
) -> None:
    assert codes(load_records([(PATH, text)], EMPTY, TABLES)) == expected


def test_a_word_source_with_a_compared_source_is_refused() -> None:
    compared = SCAN.replace("pages = []", 'pages = []\ncompare = "text_layer"')
    loaded = load_records([(PATH, compared)], EMPTY, TABLES)
    assert codes(loaded) == [("records_unknown_field", f"{PATH}:word_source 1")]
    assert isinstance(loaded, Refused)
    assert loaded.findings[0].message.startswith("compare: ")


def test_load_records_gives_every_problem_of_every_file_at_once() -> None:
    broken = SCAN.replace("pages = []", "pages = [0]")
    loaded = load_records([(PATH, "[[word_source]\n"), (OTHER_PATH, broken)], EMPTY, TABLES)
    assert codes(loaded) == [
        ("records_not_toml", PATH),
        ("records_bad_value", f"{OTHER_PATH}:word_source 1"),
    ]


def test_a_word_source_waits_while_the_index_lacks_its_edition_and_its_file() -> None:
    index = ArchiveIndex((version(OTHER, SEPTEMBER),))
    assert load_records([(PATH, SCAN)], index, TABLES) == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (PLAN,)),)
    )


def test_a_word_source_of_a_version_of_its_edition_loads() -> None:
    index = ArchiveIndex((version(SHA, DECEMBER),))
    assert load_records([(PATH, SCAN)], index, TABLES) == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (PLAN,)),)
    )


@pytest.mark.parametrize(
    "indexed",
    [
        pytest.param((version(OTHER, DECEMBER),), id="its_edition_is_indexed_under_another_sha"),
        pytest.param((version(SHA, SEPTEMBER),), id="its_sha_is_indexed_under_another_edition"),
    ],
)
def test_a_word_source_whose_sha_is_no_version_of_its_file_s_edition_is_refused(
    indexed: tuple[DocumentVersion, ...],
) -> None:
    assert codes(load_records([(PATH, SCAN)], ArchiveIndex(indexed), TABLES)) == [
        ("records_wrong_edition", "qcmr_2007_12_31_ocr")
    ]


def test_load_records_reads_each_table_pages_record_beside_the_word_source_of_its_file() -> None:
    turned = P1.replace("turn = 0", "turn = 90")
    assert load_records([(PATH, SCAN + turned)], EMPTY, TABLES) == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (PLAN,), (replace(PAGES, turn=Turn.QUARTER),)),)
    )
    assert load_records([(PATH, P1)], EMPTY, TABLES) == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (), (PAGES,)),)
    )


def test_load_records_reads_the_turn_of_each_page_that_differs_from_its_run() -> None:
    of_40 = P1.replace("turn = 0", "turn = 0\nother_turns = { 40 = 90 }")
    of_both = P1.replace("turn = 0", "turn = 0\nother_turns = { 40 = 90, 39 = 180 }")
    for text, other_turns in (
        (of_40, ((40, Turn.QUARTER),)),
        (of_both, ((39, Turn.HALF), (40, Turn.QUARTER))),
    ):
        assert load_records([(PATH, text)], EMPTY, TABLES) == RepoRecords(
            (RecordsFile("qcmr_2007_12_31", (), (replace(PAGES, other_turns=other_turns),)),)
        )


def test_load_records_reads_the_pages_of_a_table_on_more_than_one_run_and_what_drew_them() -> None:
    text = P1.replace("last = 40", 'last = 44\npages = [39, 42, 44]\nrender = "pymupdf"')
    runs = replace(PAGES, last=44, pages=(39, 42, 44), render=Renderer.PYMUPDF)
    assert load_records([(PATH, text)], EMPTY, TABLES) == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (), (runs,)),)
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(
            P1.replace("turn = 0", "turn = 45"),
            [("records_bad_value", TABLE_PAGES)],
            id="a_turn_of_45",
        ),
        pytest.param(
            P1.replace("turn = 0", "turn = 360"),
            [("records_bad_value", TABLE_PAGES)],
            id="a_turn_of_360",
        ),
        pytest.param(
            P1.replace("turn = 0", "turn = -90"),
            [("records_bad_value", TABLE_PAGES)],
            id="a_turn_of_minus_90",
        ),
        pytest.param(
            P1.replace("turn = 0", 'turn = "90"'),
            [("records_wrong_type", TABLE_PAGES)],
            id="a_turn_that_is_text",
        ),
        pytest.param(
            P1.replace("turn = 0", "turn = 90.0"),
            [("records_wrong_type", TABLE_PAGES)],
            id="a_turn_that_is_a_float",
        ),
        pytest.param(
            P1.replace("turn = 0\n", ""),
            [("records_missing_field", TABLE_PAGES)],
            id="no_turn",
        ),
        pytest.param(
            P1.replace("turn = 0", "turn = 0\nother_turns = { 39 = 45 }"),
            [("records_bad_value", TABLE_PAGES)],
            id="a_page_s_turn_of_45",
        ),
        pytest.param(
            P1.replace("turn = 0", 'turn = 0\nother_turns = { 39 = "90" }'),
            [("records_wrong_type", TABLE_PAGES)],
            id="a_page_s_turn_that_is_text",
        ),
        pytest.param(
            P1.replace("turn = 0", "turn = 0\nother_turns = { 039 = 90 }"),
            [("records_bad_value", TABLE_PAGES)],
            id="a_page_with_a_zero_before_it",
        ),
        pytest.param(
            P1.replace("turn = 0", "turn = 0\nother_turns = { 41 = 90 }"),
            [("records_bad_value", TABLE_PAGES)],
            id="a_turn_of_a_page_outside_the_run",
        ),
        pytest.param(
            P1.replace("first = 39", "first = 41"),
            [("records_bad_value", TABLE_PAGES)],
            id="pages_that_are_not_a_run",
        ),
        pytest.param(
            P1.replace("last = 40", "last = 40\npages = [40, 39]"),
            [("records_bad_value", TABLE_PAGES)],
            id="listed_pages_out_of_order",
        ),
        pytest.param(
            P1.replace("last = 40", 'last = 40\npages = ["39", "40"]'),
            [("records_wrong_type", TABLE_PAGES)],
            id="listed_pages_that_are_text",
        ),
        pytest.param(
            P1.replace("last = 40", 'last = 40\nrender = "PyMuPDF"'),
            [("records_bad_value", TABLE_PAGES)],
            id="a_renderer_with_no_name",
        ),
        pytest.param(
            P1 + P1.replace("_p1", "_again").replace("last = 40", "last = 41"),
            [("records_two_table_pages", f"{SHA}:qcmr_positions")],
            id="two_records_of_one_file_and_table",
        ),
        pytest.param(
            SCAN + P1.replace("_p1", "_ocr"),
            [("records_duplicate_id", "qcmr_2007_12_31_ocr")],
            id="an_id_of_a_word_source",
        ),
    ],
)
def test_load_records_refuses_a_table_pages_record_it_cannot_use(
    text: str, expected: list[tuple[str, str]]
) -> None:
    assert codes(load_records([(PATH, text)], EMPTY, TABLES)) == expected


def test_two_table_pages_records_of_one_file_for_two_tables_load() -> None:
    cash = P1.replace("_p1", "_cash").replace("qcmr_positions", "qcmr_cash")
    loaded = load_records([(PATH, P1 + cash)], EMPTY, TABLES | {"qcmr_cash"})
    assert isinstance(loaded, RepoRecords)
    assert [record.table for record in loaded.files[0].table_pages] == [
        "qcmr_positions",
        "qcmr_cash",
    ]


def test_a_table_pages_record_whose_sha_is_no_version_of_its_file_s_edition_is_refused() -> None:
    index = ArchiveIndex((version(OTHER, DECEMBER),))
    assert codes(load_records([(PATH, P1)], index, TABLES)) == [
        ("records_wrong_edition", "qcmr_2007_12_31_p1")
    ]


BLANK = f"""
[[note]]
id = "qcmr_2007_12_31_hr_over_under"
kind = "blank_cell"
doc_sha256 = "{SHA}"
table = "qcmr_positions"
page = 39
printed = "Office of Human Resources"
value = "over_under"
reason = "The page prints no variance for the row."
"""
NOTE = EditionNote(
    "qcmr_2007_12_31_hr_over_under",
    NoteKind.BLANK_CELL,
    SHA,
    "qcmr_positions",
    39,
    "Office of Human Resources",
    "over_under",
    "The page prints no variance for the row.",
)
CUTOFF = f"""
[[note]]
id = "qcmr_2007_12_31_cutoff"
kind = "cutoff"
doc_sha256 = "{SHA}"
table = "qcmr_positions"
page = 39
printed = "Actual thru November 2007"
value = "2007-11"
reason = "The page prints its last month of actual figures."
"""
UNREAD = f"""
[[note]]
id = "qcmr_2007_12_31_police_label"
kind = "label_unread"
doc_sha256 = "{SHA}"
table = "qcmr_positions"
page = 39
printed = ""
value = "Police"
reason = "OCR read no word of the label under the shade."
row = "dept=phl_dept_police"
box = [103.5, 237.3, 123, 245.9]
"""
READ = f"""
[[reading]]
id = "qcmr_2007_12_31_police_adopted"
doc_sha256 = "{SHA}"
table = "qcmr_positions"
page = 39
box = [301.5, 220, 330.25, 229.5]
source = "ocr"
seen = "6,5B9"
reading = "6,589"
reason = "The crop prints 6,589."
"""
REVIEWED = ReviewedReading(
    "qcmr_2007_12_31_police_adopted",
    SHA,
    "qcmr_positions",
    39,
    Box(301.5, 220.0, 330.25, 229.5),
    SourceKind.OCR,
    "6,5B9",
    "6,589",
    "The crop prints 6,589.",
)
READING = f"{PATH}:reading 1"


def test_load_records_reads_each_note_and_reading_beside_the_other_records_of_its_file() -> None:
    null = READ.replace('reading = "6,589"\n', "").replace("_adopted", "_null")
    loaded = load_records([(PATH, SCAN + P1 + BLANK + READ + null)], EMPTY, TABLES)
    accepted = replace(REVIEWED, id="qcmr_2007_12_31_police_null", reading=None)
    assert loaded == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (PLAN,), (PAGES,), (NOTE,), (REVIEWED, accepted)),)
    )
    unpaged = BLANK.replace("page = 39\n", "")
    assert load_records([(PATH, unpaged)], EMPTY, TABLES) == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (), (), (replace(NOTE, page=None),)),)
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(
            BLANK.replace('"blank_cell"', '"blank"'),
            [("records_bad_value", f"{PATH}:note 1")],
            id="a_kind_that_is_no_note_kind",
        ),
        pytest.param(
            BLANK.replace('value = "over_under"\n', ""),
            [("records_missing_field", f"{PATH}:note 1")],
            id="a_note_with_no_value",
        ),
        pytest.param(
            BLANK.replace("page = 39\n", 'page = 39\nrow = "dept=a|class=b"\n'),
            [("records_bad_value", f"{PATH}:note 1")],
            id="a_row_that_is_no_row_key",
        ),
        pytest.param(
            BLANK.replace('"blank_cell"', '"header_illegible"').replace(
                "page = 39\n", 'page = 39\nrow = "dept=phl_dept_office_of_human_resources"\n'
            ),
            [("records_bad_value", f"{PATH}:note 1")],
            id="a_row_on_a_note_of_no_blank_cell",
        ),
        pytest.param(
            BLANK + READ.replace("_police_adopted", "_hr_over_under"),
            [("records_duplicate_id", "qcmr_2007_12_31_hr_over_under")],
            id="a_note_and_a_reading_of_one_id",
        ),
        pytest.param(
            CUTOFF.replace('"2007-11"', '"November 2007"'),
            [("records_bad_value", f"{PATH}:note 1")],
            id="a_cutoff_that_names_no_month",
        ),
        pytest.param(
            CUTOFF.replace('"2007-11"', '"2007-13"'),
            [("records_bad_value", f"{PATH}:note 1")],
            id="a_cutoff_of_month_13",
        ),
        pytest.param(
            CUTOFF.replace('"2007-11"', '"0000-01"'),
            [("records_bad_value", f"{PATH}:note 1")],
            id="a_cutoff_of_year_0",
        ),
        pytest.param(
            CUTOFF.replace('"2007-11"', '"9999-12"'),
            [("records_bad_value", f"{PATH}:note 1")],
            id="a_cutoff_whose_month_ends_past_the_calendar",
        ),
        pytest.param(
            CUTOFF + CUTOFF.replace("_cutoff", "_cutoff_again").replace("2007-11", "2007-10"),
            [("records_two_cutoffs", f"{SHA}:qcmr_positions")],
            id="two_cutoffs_of_one_file_and_table",
        ),
        pytest.param(
            READ.replace('reading = "6,589"', 'reading = "6,598"'),
            [("records_bad_value", READING)],
            id="a_reading_that_moves_a_digit_clause_1",
        ),
        pytest.param(
            READ.replace('reading = "6,589"', 'reading = "6,58"'),
            [("records_bad_value", READING)],
            id="a_reading_that_drops_a_digit_clause_1",
        ),
        pytest.param(
            READ.replace('source = "ocr"', 'source = "text_layer"'),
            [("records_bad_value", READING)],
            id="a_text_layer_reading_of_a_confusable_clause_6",
        ),
        pytest.param(
            READ.replace("box = [301.5, 220, 330.25, 229.5]", "box = [330.25, 220, 301.5, 229.5]"),
            [("records_bad_value", READING)],
            id="an_inverted_box",
        ),
        pytest.param(
            READ.replace("box = [301.5, 220, 330.25, 229.5]", "box = [301.5, 220, 330.25]"),
            [("records_wrong_type", READING)],
            id="a_box_of_three_numbers",
        ),
        pytest.param(
            READ.replace('reason = "The crop prints 6,589."', 'reason = " "'),
            [("records_bad_value", READING)],
            id="a_blank_reason",
        ),
    ],
)
def test_load_records_refuses_a_note_or_reading_it_cannot_use(
    text: str, expected: list[tuple[str, str]]
) -> None:
    assert codes(load_records([(PATH, text)], EMPTY, TABLES)) == expected


def test_a_note_of_another_kind_names_no_box() -> None:
    loaded = load_records([(PATH, UNREAD)], EMPTY, TABLES)
    assert isinstance(loaded, RepoRecords), loaded
    ((note,),) = [file.notes for file in loaded.files]
    assert (note.kind, note.row, note.box) == (
        NoteKind.LABEL_UNREAD,
        RowKey.of(dept="phl_dept_police"),
        Box(103.5, 237.3, 123.0, 245.9),
    )
    refused = [("records_bad_value", f"{PATH}:note 1")]
    box = "box = [103.5, 237.3, 123, 245.9]\n"
    for text in (
        f"{BLANK}{box}",
        UNREAD.replace(box, ""),
        UNREAD.replace('row = "dept=phl_dept_police"\n', ""),
        UNREAD.replace('printed = ""', 'printed = "Police"'),
    ):
        assert codes(load_records([(PATH, text)], EMPTY, TABLES)) == refused, text


def test_two_cutoff_notes_of_one_file_for_two_tables_load() -> None:
    history = CUTOFF.replace("_cutoff", "_cutoff_history").replace("qcmr_positions", HISTORY)
    loaded = load_records([(PATH, CUTOFF + history)], EMPTY, TABLES)
    assert isinstance(loaded, RepoRecords)
    assert [note.table for note in loaded.files[0].notes] == ["qcmr_positions", HISTORY]


def test_a_null_reading_and_a_text_layer_reading_with_no_confusable_load() -> None:
    null = READ.replace('reading = "6,589"\n', "").replace(
        'source = "ocr"', 'source = "text_layer"'
    )
    printed = READ.replace('seen = "6,5B9"', 'seen = "6,589"').replace(
        'source = "ocr"', 'source = "text_layer"'
    )
    for text in (null, printed):
        assert isinstance(load_records([(PATH, text)], EMPTY, TABLES), RepoRecords), text


def test_a_note_or_reading_whose_sha_is_no_version_of_its_file_s_edition_is_refused() -> None:
    index = ArchiveIndex((version(OTHER, DECEMBER),))
    assert codes(load_records([(PATH, BLANK + READ)], index, TABLES)) == [
        ("records_wrong_edition", "qcmr_2007_12_31_hr_over_under"),
        ("records_wrong_edition", "qcmr_2007_12_31_police_adopted"),
    ]


def test_a_reading_that_swaps_a_look_alike_digit_is_refused_at_load() -> None:
    swapped = READ.replace('seen = "6,5B9"', 'seen = "63"').replace(
        'reading = "6,589"', 'reading = "53"'
    )
    assert codes(load_records([(PATH, swapped)], EMPTY, TABLES)) == [("records_bad_value", READING)]


FIX = f"""
[[correction]]
id = "qcmr_2007_12_31_city_planning_commission_adopted_total"
doc_sha256 = "{SHA}"
table = "qcmr_positions"
page = 39
box = [499.72, 231.36, 508.07, 237.54]
seen = "63"
reading = "53"
reason = "Ink fills the glyph. I confirm they should be fives not sixes."
read_by = "owner"
read_on = 2026-12-11
"""
CORRECTED = CorrectedReading(
    "qcmr_2007_12_31_city_planning_commission_adopted_total",
    SHA,
    "qcmr_positions",
    39,
    Box(499.72, 231.36, 508.07, 237.54),
    "63",
    "53",
    "Ink fills the glyph. I confirm they should be fives not sixes.",
    "owner",
    date(2026, 12, 11),
)
CORRECTION = f"{PATH}:correction 1"


@pytest.mark.parametrize(
    ("text", "id"),
    [
        pytest.param(P1, "qcmr_2007_12_31_p1", id="table_pages"),
        pytest.param(BLANK, "qcmr_2007_12_31_hr_over_under", id="note"),
        pytest.param(READ, "qcmr_2007_12_31_police_adopted", id="reading"),
        pytest.param(
            FIX, "qcmr_2007_12_31_city_planning_commission_adopted_total", id="correction"
        ),
    ],
)
def test_a_record_of_a_table_that_no_dataset_has_is_refused(text: str, id: str) -> None:
    cash = text.replace('table = "qcmr_positions"', 'table = "qcmr_cash"')
    assert codes(load_records([(PATH, cash)], EMPTY, TABLES)) == [("records_unknown_table", id)]
    assert isinstance(load_records([(PATH, cash)], EMPTY, TABLES | {"qcmr_cash"}), RepoRecords)


@pytest.mark.parametrize("text", [BLANK, READ, FIX], ids=("note", "reading", "correction"))
def test_a_note_or_a_reading_that_names_no_table_is_refused(text: str) -> None:
    (found,) = codes(
        load_records([(PATH, text.replace('table = "qcmr_positions"\n', ""))], EMPTY, TABLES)
    )
    assert found[0] == "records_missing_field"


def test_a_word_source_names_no_table() -> None:
    text = SCAN.replace("pages = []", 'table = "qcmr_positions"\npages = []')
    assert codes(load_records([(PATH, text)], EMPTY, TABLES)) == [
        ("records_unknown_field", f"{PATH}:word_source 1")
    ]


def test_a_correction_loads_with_its_reader_and_date() -> None:
    loaded = load_records([(PATH, SCAN + READ + FIX)], EMPTY, TABLES)
    assert loaded == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (PLAN,), (), (), (REVIEWED, CORRECTED)),)
    )


def corrected_as(seen: str, reading: str) -> str:
    return FIX.replace('seen = "63"', f"seen = {seen!r}".replace("'", '"')).replace(
        'reading = "53"', f"reading = {reading!r}".replace("'", '"')
    )


@pytest.mark.parametrize(
    ("seen", "reading"),
    [
        ("63", "63"),
        ("1*", "1"),
        ("63", "-53"),
        ("63", "(53)"),
        ("(4.920)", "4,920"),
        ("-63", "53"),
        ("Bob", "808"),
        ("408,491,218 1,234", "4084912181234"),
        ("12 345", "12,345"),
        ("63", "5B"),
        ("63", ""),
    ],
)
def test_a_correction_that_confirms_or_changes_the_sign_or_reads_a_label_or_two_words_is_refused(
    seen: str, reading: str
) -> None:
    text = corrected_as(seen, reading)
    assert codes(load_records([(PATH, text)], EMPTY, TABLES)) == [("records_bad_value", CORRECTION)]


def test_a_correction_of_either_kind_loads() -> None:
    for seen, reading in (("(4.920)", "(4,920)"), ("4", "0"), ("63", "43"), ("-11.0", "11.0")):
        loaded = load_records([(PATH, corrected_as(seen, reading))], EMPTY, TABLES)
        assert isinstance(loaded, RepoRecords), (seen, loaded)
        (only,) = loaded.files[0].readings
        assert isinstance(only, CorrectedReading)
        assert (only.seen, only.reading) == (seen, reading)


@pytest.mark.parametrize(
    ("text", "code"),
    [
        pytest.param(FIX + 'source = "ocr"\n', "records_unknown_field", id="a_source"),
        pytest.param(
            FIX.replace('read_by = "owner"\n', ""), "records_missing_field", id="no_reader"
        ),
        pytest.param(
            FIX.replace("read_on = 2026-12-11\n", ""), "records_missing_field", id="no_date"
        ),
        pytest.param(FIX.replace('reading = "53"\n', ""), "records_missing_field", id="no_reading"),
        pytest.param(
            FIX.replace("read_on = 2026-12-11", 'read_on = "2026-12-11"'),
            "records_wrong_type",
            id="a_date_as_text",
        ),
        pytest.param(
            FIX.replace('read_by = "owner"', 'read_by = " "'),
            "records_bad_value",
            id="a_blank_reader",
        ),
    ],
)
def test_a_correction_with_an_unknown_or_a_missing_field_is_refused(text: str, code: str) -> None:
    assert codes(load_records([(PATH, text)], EMPTY, TABLES)) == [(code, CORRECTION)]


def test_a_correction_shares_no_id_with_a_reading() -> None:
    shared = READ.replace("_police_adopted", "_city_planning_commission_adopted_total")
    assert codes(load_records([(PATH, shared + FIX)], EMPTY, TABLES)) == [
        ("records_duplicate_id", "qcmr_2007_12_31_city_planning_commission_adopted_total")
    ]


UNTESTED = FIX.replace("[[correction]]", "[[untested]]").replace(
    "_city_planning_commission_adopted_total", "_city_council_adopted_total"
)


def test_load_records_reads_an_untested_table() -> None:
    loaded = load_records([(PATH, SCAN + READ + FIX + UNTESTED)], EMPTY, TABLES)
    record = UntestedReading(
        "qcmr_2007_12_31_city_council_adopted_total",
        CORRECTED.doc_sha256,
        CORRECTED.table,
        CORRECTED.page,
        CORRECTED.box,
        CORRECTED.seen,
        CORRECTED.reading,
        CORRECTED.reason,
        CORRECTED.read_by,
        CORRECTED.read_on,
    )
    assert loaded == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (PLAN,), (), (), (REVIEWED, CORRECTED, record)),)
    )
    for text, code in (
        (UNTESTED + 'source = "ocr"\n', "records_unknown_field"),
        (UNTESTED.replace('read_by = "owner"\n', ""), "records_missing_field"),
        (UNTESTED.replace("read_on = 2026-12-11\n", ""), "records_missing_field"),
        (UNTESTED.replace('reading = "53"\n', ""), "records_missing_field"),
        (UNTESTED.replace('read_by = "owner"', 'read_by = " "'), "records_bad_value"),
    ):
        found = codes(load_records([(PATH, text)], EMPTY, TABLES))
        assert found == [(code, f"{PATH}:untested 1")]


def test_an_untested_table_whose_seen_text_is_no_number_is_refused() -> None:
    for seen, reading in (("3.810.1", "3870.1"), ("t", "0"), (".1,816,142", "1,816,142")):
        fix = corrected_as(seen, reading)
        assert isinstance(load_records([(PATH, fix)], EMPTY, TABLES), RepoRecords), seen
        text = fix.replace("[[correction]]", "[[untested]]")
        assert codes(load_records([(PATH, text)], EMPTY, TABLES)) == [
            ("records_bad_value", f"{PATH}:untested 1")
        ], seen
    for seen, reading in (("63", "63"), ("63", "-53"), ("63", "5B")):
        text = corrected_as(seen, reading).replace("[[correction]]", "[[untested]]")
        assert codes(load_records([(PATH, text)], EMPTY, TABLES)) == [
            ("records_bad_value", f"{PATH}:untested 1")
        ], seen


PANEL = (
    FIX.replace("[[correction]]", "[[panel]]")
    .replace("_city_planning_commission_adopted_total", "_city_council_adopted_total")
    .replace('read_by = "owner"\n', 'grade = "uncertain"\n')
    .replace("read_on = 2026-12-11\n", 'others = ["58", "63"]\n')
)


def test_load_records_reads_a_panel_table() -> None:
    loaded = load_records([(PATH, SCAN + READ + FIX + PANEL)], EMPTY, TABLES)
    record = PanelReading(
        "qcmr_2007_12_31_city_council_adopted_total",
        CORRECTED.doc_sha256,
        CORRECTED.table,
        CORRECTED.page,
        CORRECTED.box,
        CORRECTED.seen,
        CORRECTED.reading,
        Grade.UNCERTAIN,
        ("58", "63"),
        CORRECTED.reason,
    )
    assert loaded == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (PLAN,), (), (), (REVIEWED, CORRECTED, record)),)
    )


@pytest.mark.parametrize(
    ("before", "after", "code"),
    [
        pytest.param("", 'source = "ocr"\n', "records_unknown_field", id="a_source"),
        pytest.param("", 'read_by = "owner"\n', "records_unknown_field", id="a_reader"),
        pytest.param('grade = "uncertain"\n', "", "records_missing_field", id="no_grade"),
        pytest.param('others = ["58", "63"]\n', "", "records_missing_field", id="no_others"),
        pytest.param('reading = "53"\n', "", "records_missing_field", id="no_reading"),
        pytest.param('"uncertain"', '"sure"', "records_bad_value", id="an_unknown_grade"),
        pytest.param('["58", "63"]', '["58", "53"]', "records_bad_value", id="its_own_value_again"),
        pytest.param('["58", "63"]', '["5B"]', "records_bad_value", id="no_number"),
        pytest.param('["58", "63"]', '"58"', "records_wrong_type", id="no_list"),
    ],
)
def test_a_panel_table_with_a_bad_field_is_refused(before: str, after: str, code: str) -> None:
    text = PANEL.replace(before, after) if before else PANEL + after
    assert codes(load_records([(PATH, text)], EMPTY, TABLES)) == [(code, f"{PATH}:panel 1")]


def fy2009_history() -> Table:
    stems = sorted(
        path.stem for path in (ROOT / WORDS.replace(".", "/")).glob("bib_2009_06_30_adopted_p*.py")
    )
    pages = tuple(import_module(f"{WORDS}.{stem}").PAGE for stem in stems)
    job = ParseJob(FY2009_SHA, HISTORY, ())
    result = parse(Document(FY2009_SHA, pages), parse_context(job, repo()))
    assert isinstance(result, Parsed), result
    (only,) = result.tables
    return only


def test_a_blank_cell_note_names_its_row_where_the_label_repeats() -> None:
    text = (ROOT / FY2009).read_text(encoding="utf-8")
    atwater = RowKey.of(
        **{
            "class": "phl_class_contributions_indemnities_taxes",
            "dept": "phl_dept_atwater_kent_museum",
        }
    )
    named = load_records([(FY2009, text)], EMPTY, TABLES)
    assert isinstance(named, RepoRecords)
    ((note,),) = [[n for n in file.notes if n.page == 73] for file in named.files]
    assert (note.printed, note.value, note.row) == (
        "Contrib., Indemnities & Taxes",
        "prior_actual",
        atwater,
    )
    history = fy2009_history()
    found, used = blank_cells(history, named.files[0].notes)
    assert (found, note.id in used) == ((), True)
    rowless = load_records([(FY2009, text.replace(f'row = "{atwater}"\n', "", 1))], EMPTY, TABLES)
    assert isinstance(rowless, RepoRecords)
    assert [n.row for n in rowless.files[0].notes if n.id == note.id] == [None]
    found, used = blank_cells(history, rowless.files[0].notes)
    assert note.id not in used
    (finding,) = found
    assert (finding.severity, finding.code, finding.page) == (Severity.BLOCK, "blank_cell", 73)
    assert finding.subject.endswith(f":{atwater}")
    assert "3 rows" in finding.message


NAMED = f"""
[[glyph_names]]
id = "qcmr_2007_12_31_arial"
doc_sha256 = "{SHA}"
font = "BBBPJE+Arial-BoldMT"
like = ["{OTHER}"]
reason = "The file gives this font no map."

[glyph_names.names]
20 = "1"
3 = "\\u00a0"
564 = "fi"
"""
GLYPH_NAMES = f"{PATH}:glyph_names 1"


def test_load_records_reads_the_names_of_a_font_by_code() -> None:
    loaded = load_records([(PATH, NAMED)], EMPTY, TABLES)
    names = GlyphNames(
        "qcmr_2007_12_31_arial",
        SHA,
        "BBBPJE+Arial-BoldMT",
        (OTHER,),
        ((3, "\xa0"), (20, "1"), (564, "fi")),
        "The file gives this font no map.",
    )
    assert loaded == RepoRecords((RecordsFile("qcmr_2007_12_31", (), glyph_names=(names,)),))


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        pytest.param('20 = "1"', "20 = 1", [("records_wrong_type", GLYPH_NAMES)], id="a_number"),
        pytest.param('20 = "1"', '020 = "1"', [("records_bad_value", GLYPH_NAMES)], id="a_zero"),
        pytest.param('20 = "1"', 'A = "1"', [("records_bad_value", GLYPH_NAMES)], id="a_letter"),
        pytest.param('20 = "1"', '"٣" = "1"', [("records_bad_value", GLYPH_NAMES)], id="a_digit"),
        pytest.param('20 = "1"', '-1 = "1"', [("records_bad_value", GLYPH_NAMES)], id="below_0"),
        pytest.param('20 = "1"', '20 = ""', [("records_bad_value", GLYPH_NAMES)], id="no_text"),
        pytest.param(f'["{OTHER}"]', "[]", [("records_bad_value", GLYPH_NAMES)], id="no_like"),
        pytest.param(
            'reason = "The file gives this font no map."',
            'reason = "The file gives this font no map."\ntable = "qcmr_positions"',
            [("records_unknown_field", GLYPH_NAMES)],
            id="a_table",
        ),
    ],
)
def test_load_records_refuses_glyph_names_it_cannot_use(
    before: str, after: str, expected: list[tuple[str, str]]
) -> None:
    assert NAMED.count(before) == 1
    assert codes(load_records([(PATH, NAMED.replace(before, after))], EMPTY, TABLES)) == expected


def test_two_records_of_the_names_of_one_font_are_refused() -> None:
    again = NAMED.replace("_arial", "_again")
    assert codes(load_records([(PATH, NAMED + again)], EMPTY, TABLES)) == [
        ("records_two_glyph_names", f"{SHA}:BBBPJE+Arial-BoldMT")
    ]
    other = again.replace("Arial-BoldMT", "ArialMT")
    assert isinstance(load_records([(PATH, NAMED + other)], EMPTY, TABLES), RepoRecords)


def test_glyph_names_under_another_edition_are_misfiled() -> None:
    refused = [("records_wrong_edition", "qcmr_2007_12_31_arial")]
    for sha, edition in ((SHA, SEPTEMBER), (OTHER, DECEMBER)):
        index = ArchiveIndex((version(sha, edition),))
        assert codes(load_records([(PATH, NAMED)], index, TABLES)) == refused
    for index in (EMPTY, ArchiveIndex((version(SHA, DECEMBER),))):
        assert isinstance(load_records([(PATH, NAMED)], index, TABLES), RepoRecords)


DASHED = f"""
[[dash_rule]]
id = "qcmr_2007_12_31_no_adopted"
doc_sha256 = "{SHA}"
table = "qcmr_positions"
columns = ["adopted_total", "adopted_other"]
rows = ["breakdown=civilian|dept=phl_dept_police"]
meaning = "zero"
evidence = "The total under the dash adds only without it."
"""
DASH_RULE = f"{PATH}:dash_rule 1"


def test_load_records_reads_a_dash_rule_of_named_rows_or_of_every_row() -> None:
    rows = 'rows = ["breakdown=civilian|dept=phl_dept_police"]\n'
    rule = DashRule(
        "qcmr_2007_12_31_no_adopted",
        "qcmr_positions",
        ("adopted_total", "adopted_other"),
        (RowKey.of(dept="phl_dept_police", breakdown="civilian"),),
        DashMeaning.ZERO,
        "The total under the dash adds only without it.",
    )
    for text, expected in (
        (DASHED, rule),
        (DASHED.replace(rows, ""), replace(rule, rows=EveryRow())),
    ):
        file = RecordsFile("qcmr_2007_12_31", (), dash_rules=(DashRuleRecord(SHA, expected),))
        assert load_records([(PATH, text)], EMPTY, TABLES) == RepoRecords((file,))


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        pytest.param('"zero"', '"none"', [("records_bad_value", DASH_RULE)], id="no_meaning"),
        pytest.param("civilian|", "civilian+", [("records_bad_value", DASH_RULE)], id="no_row_key"),
        pytest.param(
            '["breakdown=civilian|dept=phl_dept_police"]',
            "[]",
            [("records_wrong_type", DASH_RULE)],
            id="an_empty_list_of_rows",
        ),
        pytest.param(
            '["adopted_total", "adopted_other"]',
            "[]",
            [("records_wrong_type", DASH_RULE)],
            id="no_column",
        ),
        pytest.param(
            '"qcmr_2007_12_31_no_adopted"', '" "', [("records_bad_value", DASH_RULE)], id="no_id"
        ),
        pytest.param(
            '"qcmr_positions"',
            '"qcmr_budget"',
            [("records_unknown_table", "qcmr_2007_12_31_no_adopted")],
            id="an_unknown_table",
        ),
    ],
)
def test_load_records_refuses_a_dash_rule_it_cannot_use(
    before: str, after: str, expected: list[tuple[str, str]]
) -> None:
    assert DASHED.count(before) == 1
    assert codes(load_records([(PATH, DASHED.replace(before, after))], EMPTY, TABLES)) == expected


def test_a_dash_rule_under_another_edition_is_misfiled() -> None:
    index = ArchiveIndex((version(SHA, SEPTEMBER),))
    refused = [("records_wrong_edition", "qcmr_2007_12_31_no_adopted")]
    assert codes(load_records([(PATH, DASHED)], index, TABLES)) == refused


LISTED = f"""
[[expected_tables]]
id = "qcmr_2007_12_31_statements"
doc_sha256 = "{SHA}"
table = "qcmr_positions"
instances = ["P-1 phl_fund_general", "P-2 phl_fund_water"]
absent = {{ "P-2 phl_fund_water" = "No page prints it." }}
no_total = {{ "P-1 phl_fund_general" = "Its page stops first." }}
"""
EXPECTED_TABLES = f"{PATH}:expected_tables 1"


def test_load_records_reads_the_statements_of_a_table_and_what_one_lacks() -> None:
    record = ExpectedTables(
        "qcmr_2007_12_31_statements",
        SHA,
        "qcmr_positions",
        ("P-1 phl_fund_general", "P-2 phl_fund_water"),
        (("P-2 phl_fund_water", "No page prints it."),),
        (("P-1 phl_fund_general", "Its page stops first."),),
    )
    *_, absent, no_total = LISTED.splitlines()
    for text, expected in (
        (LISTED, record),
        (LISTED.replace(absent, ""), replace(record, absent=())),
        (LISTED.replace(no_total, ""), replace(record, no_total=())),
    ):
        file = RecordsFile("qcmr_2007_12_31", (), expected_tables=(expected,))
        assert load_records([(PATH, text)], EMPTY, TABLES) == RepoRecords((file,))


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        pytest.param(
            '["P-1 phl_fund_general"',
            '["P-2 phl_fund_water"',
            [("records_bad_value", EXPECTED_TABLES)],
            id="one_twice",
        ),
        pytest.param(
            '{ "P-2', '{ "P-3', [("records_bad_value", EXPECTED_TABLES)], id="absent_and_not_listed"
        ),
        pytest.param(
            '"No page prints it."', '" "', [("records_bad_value", EXPECTED_TABLES)], id="no_reason"
        ),
        pytest.param(
            '{ "P-1',
            '{ "P-3',
            [("records_bad_value", EXPECTED_TABLES)],
            id="no_total_and_not_listed",
        ),
        pytest.param(
            '{ "P-1 phl_fund_general"',
            '{ "P-2 phl_fund_water"',
            [("records_bad_value", EXPECTED_TABLES)],
            id="no_total_and_absent",
        ),
        pytest.param(
            '"Its page stops first."',
            '" "',
            [("records_bad_value", EXPECTED_TABLES)],
            id="no_reason_for_no_total",
        ),
        pytest.param(
            '"qcmr_positions"',
            '"qcmr_budget"',
            [("records_unknown_table", "qcmr_2007_12_31_statements")],
            id="an_unknown_table",
        ),
    ],
)
def test_load_records_refuses_a_list_of_statements_it_cannot_use(
    before: str, after: str, expected: list[tuple[str, str]]
) -> None:
    assert LISTED.count(before) == 1
    assert codes(load_records([(PATH, LISTED.replace(before, after))], EMPTY, TABLES)) == expected


def test_load_records_refuses_a_second_list_of_one_table_of_one_file() -> None:
    second = LISTED.replace('_statements"', '_more_statements"')
    refused = [("records_two_expected_tables", f"{SHA}:qcmr_positions")]
    assert codes(load_records([(PATH, LISTED + second)], EMPTY, TABLES)) == refused


def test_a_list_of_statements_under_another_edition_is_misfiled() -> None:
    index = ArchiveIndex((version(SHA, SEPTEMBER),))
    refused = [("records_wrong_edition", "qcmr_2007_12_31_statements")]
    assert codes(load_records([(PATH, LISTED)], index, TABLES)) == refused
