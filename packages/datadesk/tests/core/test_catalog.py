from dataclasses import replace
from datetime import date

import pytest

from checkedtables.table import RowKey, Severity
from datadesk.core.catalog import (
    DatasetSpec,
    ListingShape,
    SourceCatalog,
    SourceEntry,
    Withheld,
    load_catalog,
)
from datadesk.core.domain import EditionKey, Period
from datadesk.core.registry.load import Refused
from datadesk.core.vintage import VintagePolicy

QCMR = SourceEntry(
    id="qcmr",
    series="qcmr",
    shape=ListingShape.DOCUMENT_FINDER,
    listing_url="https://api.phila.gov/phila/document-finder/v1/151831",
    category="Quarterly City Managers Report",
    first_period_end=date(2021, 9, 30),
)
QCMR_TEXT = """
[[source]]
id = "qcmr"
series = "qcmr"
shape = "document_finder"
listing_url = "https://api.phila.gov/phila/document-finder/v1/151831"
category = "Quarterly City Managers Report"
first_period_end = 2021-09-30
"""
SEPTEMBER = EditionKey("qcmr", Period(date(2023, 7, 1), date(2023, 9, 30)))
DECEMBER = EditionKey("qcmr", Period(date(2023, 10, 1), date(2023, 12, 31)))
POSITIONS = DatasetSpec(
    id="qcmr_positions",
    tables=("qcmr_positions",),
    vintage=VintagePolicy.ALL_VINTAGES,
    notes=("One line for the manifest.",),
    withheld=(
        Withheld(
            rows=(RowKey.of(dept="phl_dept_commerce"), RowKey.of(dept="phl_dept_aviation")),
            columns=("prior_general", "prior_total"),
            editions=("qcmr:2023-09-30:none",),
            reason="The grid prints a footnote.",
        ),
    ),
)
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


def test_a_dataset_withholds_the_cells_of_its_records_in_the_editions_they_name() -> None:
    assert POSITIONS.withheld_in(SEPTEMBER) == {
        (RowKey.of(dept=dept), column)
        for dept in ("phl_dept_commerce", "phl_dept_aviation")
        for column in ("prior_general", "prior_total")
    }
    assert POSITIONS.withheld_in(DECEMBER) == frozenset()


def test_dataset_refuses_an_id_the_catalog_lacks() -> None:
    with pytest.raises(KeyError, match="qcmr_cash"):
        SourceCatalog((QCMR,), (POSITIONS,)).dataset("qcmr_cash")


def test_catalog_refuses_one_dataset_id_twice() -> None:
    with pytest.raises(ValueError, match="qcmr_positions"):
        SourceCatalog((), (POSITIONS, POSITIONS))


def test_a_withheld_record_that_names_nothing_is_refused() -> None:
    (record,) = POSITIONS.withheld
    for build in (
        lambda: replace(record, rows=()),
        lambda: replace(record, columns=()),
        lambda: replace(record, editions=()),
        lambda: replace(record, reason=""),
    ):
        with pytest.raises(ValueError, match="withheld"):
            build()


def test_the_empty_text_is_the_empty_catalog() -> None:
    assert load_catalog("") == SourceCatalog(())


def test_entry_refuses_an_id_the_catalog_lacks() -> None:
    with pytest.raises(KeyError, match="collections_city"):
        SourceCatalog((QCMR,)).entry("collections_city")


def test_catalog_refuses_one_id_twice() -> None:
    with pytest.raises(ValueError, match="qcmr"):
        SourceCatalog((QCMR, QCMR))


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
            POSITIONS_TEXT.replace("all_vintages", "newest_covering"),
            [("catalog_bad_value", "qcmr_positions")],
            id="a_vintage_policy_that_is_no_member",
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
            POSITIONS_TEXT.replace('id = "qcmr_positions"', "id = 7"),
            [("catalog_wrong_type", "dataset 1")],
            id="a_dataset_id_that_is_not_a_string",
        ),
        pytest.param(
            POSITIONS_TEXT + POSITIONS_TEXT,
            [("catalog_duplicate_id", "qcmr_positions")],
            id="duplicate_dataset_id",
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
