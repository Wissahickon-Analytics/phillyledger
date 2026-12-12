from datetime import date

import pytest

from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256
from checkedtables.table import Severity
from datadesk.core.context import Refused
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period
from datadesk.core.records import RecordsFile, RepoRecords, WordSourcePlan
from datadesk.shell.loaders.records import load_records

SHA = Sha256("27abb15278d16ba05605d62eb6b14f8e38646d6039382f6b9b9b8382938f1182")
OTHER = Sha256("7b7bae79629090785261508bdbb8fc931e6b78da077d63595a18606b1b6ba6a2")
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
PLAN = WordSourcePlan("qcmr_2007_12_31_ocr", SHA, (), SourceKind.OCR, None, REASON)


def version(sha: Sha256, edition: EditionKey) -> DocumentVersion:
    return DocumentVersion(sha, edition, "20251117160106", (), "title", None, None)


def codes(loaded: RepoRecords | Refused) -> list[tuple[str, str]]:
    assert isinstance(loaded, Refused), loaded
    assert {finding.severity for finding in loaded.findings} == {Severity.BLOCK}
    return [(finding.code, finding.subject) for finding in loaded.findings]


def test_load_records_reads_each_word_source_under_the_stem_of_its_file() -> None:
    compared = f"""
[[word_source]]
id = "qcmr_2007_09_30_ocr"
doc_sha256 = "{OTHER}"
pages = [40, 41]
source = "ocr"
compare = "text_layer"
reason = "{REASON}"
"""
    loaded = load_records([(PATH, SCAN), (OTHER_PATH, compared)], EMPTY)
    other = WordSourcePlan(
        "qcmr_2007_09_30_ocr", OTHER, (40, 41), SourceKind.OCR, SourceKind.TEXT_LAYER, REASON
    )
    assert loaded == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (PLAN,)), RecordsFile("qcmr_2007_09_30", (other,)))
    )


def test_no_records_file_is_no_record() -> None:
    assert load_records([], EMPTY) == RepoRecords(())
    assert load_records([(PATH, "")], EMPTY) == RepoRecords((RecordsFile("qcmr_2007_12_31", ()),))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("[[word_source]\n", [("records_not_toml", PATH)], id="not_toml"),
        pytest.param(
            "a = 1" + "0" * 5000 + "\n", [("records_bad_value", PATH)], id="an_integer_too_long"
        ),
        pytest.param(
            SCAN.replace("word_source", "table_pages"),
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
            SCAN.replace("pages = []", 'pages = []\ncompare = "ocr"'),
            [("records_bad_value", f"{PATH}:word_source 1")],
            id="compared_with_itself",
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
    assert codes(load_records([(PATH, text)], EMPTY)) == expected


def test_load_records_gives_every_problem_of_every_file_at_once() -> None:
    broken = SCAN.replace("pages = []", "pages = [0]")
    loaded = load_records([(PATH, "[[word_source]\n"), (OTHER_PATH, broken)], EMPTY)
    assert codes(loaded) == [
        ("records_not_toml", PATH),
        ("records_bad_value", f"{OTHER_PATH}:word_source 1"),
    ]


def test_a_word_source_waits_while_the_index_lacks_its_edition_and_its_file() -> None:
    index = ArchiveIndex((version(OTHER, SEPTEMBER),))
    assert load_records([(PATH, SCAN)], index) == RepoRecords(
        (RecordsFile("qcmr_2007_12_31", (PLAN,)),)
    )


def test_a_word_source_of_a_version_of_its_edition_loads() -> None:
    index = ArchiveIndex((version(SHA, DECEMBER),))
    assert load_records([(PATH, SCAN)], index) == RepoRecords(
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
    assert codes(load_records([(PATH, SCAN)], ArchiveIndex(indexed))) == [
        ("records_wrong_edition", "qcmr_2007_12_31_ocr")
    ]
