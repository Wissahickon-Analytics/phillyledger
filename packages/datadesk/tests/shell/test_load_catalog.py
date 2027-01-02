from dataclasses import replace

import pytest
from packages.datadesk.tests.core.fixtures.collections_pages import DECEMBER_2014_URL
from packages.datadesk.tests.core.test_catalog import (
    CAPTURE,
    HELD,
    POSITIONS,
    QCMR,
    REUSED,
    SCHOOL,
    WAGE,
)

from checkedtables.table import Severity
from datadesk.core.catalog import SourceCatalog
from datadesk.core.context import Refused
from datadesk.shell.loaders.catalog import load_catalog

QCMR_TEXT = """
[[source]]
id = "qcmr"
series = "qcmr"
shape = "document_finder"
listing_url = "https://api.phila.gov/phila/document-finder/v1/151831"
category = "Quarterly City Managers Report"
first_period_end = 2021-09-30
"""
CAPTURE_TEXT = """
[[source.capture]]
period_end = 2009-06-30
url = "https://web.archive.org/web/20101001204248id_/http://www.phila.gov/pdfs/qcmr_081809.pdf"
title = "Quarterly City Managers Report - June 30, 2009"
found_on = "https://web.archive.org/web/20101223203003/http://www.phila.gov/finance/reports-Quarterly.html"
"""
SCHOOL_TEXT = f"""
[[source]]
id = "collections_school"
series = "collections_school"
shape = "phila_documents"
listing_url = "{SCHOOL.listing_url}"
category = ""
first_period_end = 2014-07-31

[[source.mistitled]]
url = "{DECEMBER_2014_URL}"
period_end = 2014-12-31
reason = "Two pages title the report of December 2014 as December 2015."
"""
WAGE_TEXT = f"""
[[source]]
id = "wage_industry"
series = "wage_industry"
shape = "phila_documents"
listing_url = "{WAGE.listing_url}"
other_listing_urls = {list(WAGE.other_listing_urls)}
category = ""
first_period_end = 2014-01-31

[[source.mistitled]]
url = "{REUSED}"
period_end = 2026-06-30
reason = "Two pages list the file, and it prints June 2026."

[[source.held]]
period_end = 2024-06-30
sha256 = "{HELD.sha256}"
title = "July to June FY2024 Wage Taxes"
listed_at = "20250211140116"
reason = "The address now serves the report of June 2026."
"""
POSITIONS_TEXT = """
[[dataset]]
id = "qcmr_positions"
tables = ["qcmr_positions"]
vintage = "all_vintages"
notes = ["One line for the manifest."]

[[dataset.withheld]]
rows = ["dept=phl_dept_commerce", "dept=phl_dept_aviation"]
columns = ["prior_general", "prior_total"]
editions = ["qcmr:2023-09-30:none"]
reason = "The grid prints a footnote."
"""


def codes(loaded: SourceCatalog | Refused) -> list[tuple[str, str]]:
    assert isinstance(loaded, Refused), loaded
    assert {finding.severity for finding in loaded.findings} == {Severity.BLOCK}
    return [(finding.code, finding.subject) for finding in loaded.findings]


def test_load_catalog_reads_each_source_entry() -> None:
    loaded = load_catalog(QCMR_TEXT)
    assert loaded == SourceCatalog((QCMR,))
    assert isinstance(loaded, SourceCatalog)
    assert loaded.entry("qcmr") == QCMR


def test_load_catalog_reads_each_dataset_with_the_cells_it_withholds() -> None:
    loaded = load_catalog(QCMR_TEXT + POSITIONS_TEXT)
    assert loaded == SourceCatalog((QCMR,), (POSITIONS,))
    assert isinstance(loaded, SourceCatalog)
    assert loaded.dataset("qcmr_positions") == POSITIONS


def test_load_catalog_reads_the_places_of_a_dataset_s_value_field() -> None:
    text = POSITIONS_TEXT.replace("notes = [", "value_places = 7\nnotes = [")
    assert load_catalog(text) == SourceCatalog((), (replace(POSITIONS, value_places=7),))


def test_load_catalog_reads_the_captures_of_a_source() -> None:
    assert load_catalog(QCMR_TEXT + CAPTURE_TEXT) == SourceCatalog(
        (replace(QCMR, captures=(CAPTURE,)),)
    )


def test_load_catalog_reads_the_mistitled_files_of_a_source() -> None:
    assert load_catalog(SCHOOL_TEXT) == SourceCatalog((SCHOOL,))


def test_load_catalog_reads_the_pages_and_the_held_copies_of_a_source() -> None:
    assert load_catalog(WAGE_TEXT) == SourceCatalog((WAGE,))


def test_the_empty_text_is_the_empty_catalog() -> None:
    assert load_catalog("") == SourceCatalog(())


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("[[source]\n", [("catalog_not_toml", "catalog")], id="not_toml"),
        pytest.param(
            QCMR_TEXT.replace('category = "Quarterly City Managers Report"\n', ""),
            [("catalog_missing_field", "qcmr")],
            id="missing_field",
        ),
        pytest.param(
            QCMR_TEXT + 'lag_days = "45"\n',
            [("catalog_unknown_field", "qcmr")],
            id="unknown_field",
        ),
        pytest.param(
            f'title = "Sources"\n{QCMR_TEXT}',
            [("catalog_unknown_field", "catalog")],
            id="unknown_top_level_key",
        ),
        pytest.param(
            QCMR_TEXT.replace("2021-09-30", '"2021-09-30"'),
            [("catalog_wrong_type", "qcmr")],
            id="a_date_written_as_a_string",
        ),
        pytest.param(
            QCMR_TEXT.replace("2021-09-30", "2021-09-30T00:00:00"),
            [("catalog_wrong_type", "qcmr")],
            id="a_date_and_time",
        ),
        pytest.param(
            QCMR_TEXT.replace('id = "qcmr"', "id = 7"),
            [("catalog_wrong_type", "source 1")],
            id="an_id_that_is_not_a_string",
        ),
        pytest.param(
            QCMR_TEXT.replace('"document_finder"', '"rss"'),
            [("catalog_unknown_shape", "qcmr")],
            id="unknown_shape",
        ),
        pytest.param(
            QCMR_TEXT + CAPTURE_TEXT.replace("2009-06-30", "2009-06-29"),
            [("catalog_bad_value", "qcmr")],
            id="a_capture_of_a_day_that_ends_no_quarter",
        ),
        pytest.param(
            QCMR_TEXT + CAPTURE_TEXT.replace("id_/", "/"),
            [("catalog_bad_value", "qcmr")],
            id="a_capture_url_that_does_not_give_the_bytes",
        ),
        pytest.param(
            QCMR_TEXT + CAPTURE_TEXT.replace("found_on = ", "linked_from = "),
            [("catalog_missing_field", "qcmr"), ("catalog_unknown_field", "qcmr")],
            id="a_capture_with_an_unknown_field_and_no_page_that_links_it",
        ),
        pytest.param(
            QCMR_TEXT + CAPTURE_TEXT.replace("2009-06-30", '"2009-06-30"'),
            [("catalog_wrong_type", "qcmr")],
            id="a_capture_date_written_as_a_string",
        ),
        pytest.param(
            SCHOOL_TEXT.replace("2014-12-31", "2014-12-30"),
            [("catalog_bad_value", "collections_school")],
            id="a_mistitled_file_of_a_day_that_ends_no_month",
        ),
        pytest.param(
            WAGE_TEXT.replace(HELD.sha256, HELD.sha256[:-1]),
            [("catalog_bad_value", "wage_industry")],
            id="a_held_copy_with_a_sha_cut_short",
        ),
        pytest.param(
            WAGE_TEXT.replace("2024-06-30", "2024-06-29"),
            [("catalog_bad_value", "wage_industry")],
            id="a_held_copy_of_a_day_that_ends_no_month",
        ),
        pytest.param(
            QCMR_TEXT + QCMR_TEXT,
            [("catalog_duplicate_id", "qcmr")],
            id="duplicate_id",
        ),
        pytest.param(
            'source = "qcmr"\n',
            [("catalog_wrong_type", "source")],
            id="source_is_not_an_array_of_tables",
        ),
        pytest.param(
            'dataset = "qcmr_positions"\n',
            [("catalog_wrong_type", "dataset")],
            id="dataset_is_not_an_array_of_tables",
        ),
        pytest.param(
            POSITIONS_TEXT.replace("all_vintages", "newest_upload"),
            [("catalog_bad_value", "qcmr_positions")],
            id="a_vintage_policy_that_is_no_member",
        ),
        pytest.param(
            POSITIONS_TEXT.replace("notes = [", "value_places = 5\nnotes = ["),
            [("catalog_bad_value", "qcmr_positions")],
            id="a_value_field_of_fewer_places_than_six",
        ),
        pytest.param(
            POSITIONS_TEXT.replace("notes = [", 'value_places = "7"\nnotes = ['),
            [("catalog_wrong_type", "qcmr_positions")],
            id="places_that_are_not_a_number",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('"dept=phl_dept_aviation"', '"phl_dept_aviation"'),
            [("catalog_bad_value", "qcmr_positions")],
            id="a_row_key_with_no_part",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('columns = ["prior_general", "prior_total"]\n', ""),
            [("catalog_bad_value", "qcmr_positions")],
            id="a_withheld_record_with_no_column",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('reason = "The grid prints a footnote."', "reason = 7"),
            [("catalog_wrong_type", "qcmr_positions")],
            id="a_reason_that_is_not_a_string",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('vintage = "all_vintages"\n', ""),
            [("catalog_missing_field", "qcmr_positions")],
            id="a_dataset_with_no_vintage",
        ),
        pytest.param(
            POSITIONS_TEXT + "lag_days = 45\n",
            [("catalog_unknown_field", "qcmr_positions")],
            id="an_unknown_field_of_a_withheld_record",
        ),
        pytest.param(
            POSITIONS_TEXT.replace("[[dataset.withheld]]", "[[dataset.withhled]]"),
            [("catalog_unknown_field", "qcmr_positions")],
            id="an_unknown_field_of_a_dataset",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('id = "qcmr_positions"', "id = 7"),
            [("catalog_wrong_type", "dataset 1")],
            id="a_dataset_id_that_is_not_a_string",
        ),
        pytest.param(
            POSITIONS_TEXT + POSITIONS_TEXT,
            [("catalog_duplicate_id", "qcmr_positions")],
            id="duplicate_dataset_id",
        ),
        pytest.param(
            QCMR_TEXT.replace('series = "qcmr"', "series = 7"),
            [("catalog_wrong_type", "qcmr")],
            id="a_series_that_is_not_a_string",
        ),
        pytest.param(
            QCMR_TEXT.replace('"document_finder"', "7"),
            [("catalog_wrong_type", "qcmr")],
            id="a_shape_that_is_not_a_string",
        ),
        pytest.param(
            QCMR_TEXT.replace('"https://api.phila.gov/phila/document-finder/v1/151831"', "7"),
            [("catalog_wrong_type", "qcmr")],
            id="a_listing_url_that_is_not_a_string",
        ),
        pytest.param(
            QCMR_TEXT.replace('"Quarterly City Managers Report"', "7"),
            [("catalog_wrong_type", "qcmr")],
            id="a_category_that_is_not_a_string",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('"all_vintages"', "7"),
            [("catalog_wrong_type", "qcmr_positions")],
            id="a_vintage_that_is_not_a_string",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('tables = ["qcmr_positions"]', "tables = [7]"),
            [("catalog_wrong_type", "qcmr_positions")],
            id="a_table_that_is_not_a_string",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('"One line for the manifest."', "7"),
            [("catalog_wrong_type", "qcmr_positions")],
            id="a_note_that_is_not_a_string",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('"dept=phl_dept_aviation"', "7"),
            [("catalog_wrong_type", "qcmr_positions")],
            id="a_withheld_row_that_is_not_a_string",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('"prior_total"', "7"),
            [("catalog_wrong_type", "qcmr_positions")],
            id="a_withheld_column_that_is_not_a_string",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('"qcmr:2023-09-30:none"', "7"),
            [("catalog_wrong_type", "qcmr_positions")],
            id="a_withheld_edition_that_is_not_a_string",
        ),
        pytest.param(
            POSITIONS_TEXT.replace(
                'rows = ["dept=phl_dept_commerce", "dept=phl_dept_aviation"]\n', ""
            ),
            [("catalog_bad_value", "qcmr_positions")],
            id="a_withheld_record_with_no_row",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('editions = ["qcmr:2023-09-30:none"]\n', ""),
            [("catalog_bad_value", "qcmr_positions")],
            id="a_withheld_record_with_no_edition",
        ),
        pytest.param(
            POSITIONS_TEXT.replace('"The grid prints a footnote."', '""'),
            [("catalog_bad_value", "qcmr_positions")],
            id="a_withheld_record_with_an_empty_reason",
        ),
        pytest.param(
            '[[dataset]]\nid = "qcmr_positions"\nvintage = "all_vintages"\n'
            '[[dataset.withheld]]\nreason = ""\n',
            [("catalog_bad_value", "qcmr_positions")],
            id="a_withheld_record_with_every_field_empty",
        ),
    ],
)
def test_load_catalog_returns_a_finding_for_each_problem(
    text: str, expected: list[tuple[str, str]]
) -> None:
    assert codes(load_catalog(text)) == expected


def test_load_catalog_returns_every_problem_it_finds() -> None:
    text = QCMR_TEXT.replace('series = "qcmr"\n', "") + QCMR_TEXT.replace(
        'id = "qcmr"', 'id = "qcmr_again"'
    ).replace('"document_finder"', '"rss"')
    assert codes(load_catalog(text)) == [
        ("catalog_missing_field", "qcmr"),
        ("catalog_unknown_shape", "qcmr_again"),
    ]


def test_an_entry_s_field_shape_and_repeated_id_are_each_a_finding() -> None:
    text = QCMR_TEXT + QCMR_TEXT.replace("document_finder", "rss") + "extra=1\n"
    assert codes(load_catalog(text)) == [
        ("catalog_unknown_field", "qcmr"),
        ("catalog_unknown_shape", "qcmr"),
        ("catalog_duplicate_id", "qcmr"),
    ]


def test_an_integer_too_long_to_read_is_refused() -> None:
    assert codes(load_catalog(f"x = {'1' * 4500}\n")) == [("catalog_bad_value", "catalog")]


def test_an_array_nested_past_the_recursion_limit_is_refused() -> None:
    text = f"x = {'[' * 2000}{']' * 2000}\n"
    assert codes(load_catalog(text)) == [("catalog_bad_value", "catalog")]
