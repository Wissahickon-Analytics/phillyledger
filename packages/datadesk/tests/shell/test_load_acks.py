from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from checkedtables.checks.acks import AckKind, Acknowledgment, ExpectedFailure
from checkedtables.checks.engine import FailureKey
from checkedtables.refs import Sha256
from checkedtables.table import RowKey, Severity, TableId
from datadesk.core.acks_migrate import LegacyAck, render_acks
from datadesk.core.context import Refused
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period
from datadesk.core.records import AcksFile
from datadesk.shell.loaders.acks import load_acks, load_legacy_acks

SHA = Sha256("74e24b10" + "0" * 56)
OTHER = Sha256("688938f3" + "0" * 56)
PATH = "packages/datadesk/src/datadesk/data/acks/qcmr_positions/qcmr_2010_12_31.toml"
OTHER_PATH = "packages/datadesk/src/datadesk/data/acks/qcmr_positions/qcmr_2011_03_31.toml"
DECEMBER = EditionKey("qcmr", Period(date(2010, 10, 1), date(2010, 12, 31)))
MARCH = EditionKey("qcmr", Period(date(2011, 1, 1), date(2011, 3, 31)))
EMPTY = ArchiveIndex(())
ACK = f"""
[[acknowledgment]]
id = "qcmr-positions-fy2011-q2-total-all-funds"
kind = "source_omission"
reason = "TOTAL ALL FUNDS leaves out the 134 positions of the Office of Property Assessment."
reviewed_by = "S7-G"
reviewed_on = 2026-12-11

  [[acknowledgment.expects]]
  doc_sha256 = "{SHA}"
  check = "fund_split_actual"
  table = "qcmr_positions"
  row = "line=total_all_funds"
  column = "actual_total"
  residual = "-134"
  page = 35
  operands = [
    ["qcmr_positions", "line=total_all_funds", "actual_total", "26423"],
    ["qcmr_positions", "line=total_all_funds", "actual_general", "21995"],
    ["qcmr_positions", "line=total_all_funds", "actual_other", "4562"],
  ]
"""
EXPECTED = ExpectedFailure(
    FailureKey(
        SHA,
        "fund_split_actual",
        TableId("qcmr_positions"),
        RowKey.of(line="total_all_funds"),
        "actual_total",
    ),
    Decimal(-134),
    35,
    (
        ("qcmr_positions", "line=total_all_funds", "actual_total", "26423"),
        ("qcmr_positions", "line=total_all_funds", "actual_general", "21995"),
        ("qcmr_positions", "line=total_all_funds", "actual_other", "4562"),
    ),
)
ACKNOWLEDGMENT = Acknowledgment(
    "qcmr-positions-fy2011-q2-total-all-funds",
    AckKind.SOURCE_OMISSION,
    (EXPECTED,),
    "TOTAL ALL FUNDS leaves out the 134 positions of the Office of Property Assessment.",
    "S7-G",
    date(2026, 12, 11),
)
SUBJECT = f"{PATH}:acknowledgment 1"


def version(sha: Sha256, edition: EditionKey) -> DocumentVersion:
    return DocumentVersion(sha, edition, "20251117160106", (), "title", None, None)


def codes(loaded: tuple[AcksFile, ...] | tuple[LegacyAck, ...] | Refused) -> list[tuple[str, str]]:
    assert isinstance(loaded, Refused), loaded
    assert {finding.severity for finding in loaded.findings} == {Severity.BLOCK}
    return [(finding.code, finding.subject) for finding in loaded.findings]


def test_load_acks_reads_each_acknowledgment_under_the_dataset_and_stem_of_its_file() -> None:
    assert load_acks([(PATH, ACK)], EMPTY) == (
        AcksFile("qcmr_positions", "qcmr_2010_12_31", (ACKNOWLEDGMENT,)),
    )


def test_no_acks_file_is_no_acknowledgment() -> None:
    assert load_acks([], EMPTY) == ()
    assert load_acks([(PATH, "")], EMPTY) == (AcksFile("qcmr_positions", "qcmr_2010_12_31", ()),)


def test_load_acks_sorts_the_parts_of_an_expectation_and_keeps_its_total_first() -> None:
    general = '    ["qcmr_positions", "line=total_all_funds", "actual_general", "21995"],\n'
    other = '    ["qcmr_positions", "line=total_all_funds", "actual_other", "4562"],\n'
    swapped = ACK.replace(general + other, other + general)
    assert swapped != ACK
    assert load_acks([(PATH, swapped)], EMPTY) == load_acks([(PATH, ACK)], EMPTY)


def test_load_acks_reads_the_instance_of_a_table_a_missing_residual_and_a_root() -> None:
    text = (
        ACK.replace('table = "qcmr_positions"', 'table = "qcmr_positions|fund=phl_fund_general"')
        .replace('residual = "-134"\n', "")
        .replace('kind = "source_omission"', 'kind = "source_omission"\nroot = "opa-left-out"')
        .replace('"4562"', '"blank"')
    )
    loaded = load_acks([(PATH, text)], EMPTY)
    assert isinstance(loaded, tuple)
    [acknowledgment] = loaded[0].acknowledgments
    [expected] = acknowledgment.expects
    assert expected.key.table == TableId("qcmr_positions", (("fund", "phl_fund_general"),))
    assert expected.residual is None
    assert expected.operands[1:] == (
        ("qcmr_positions", "line=total_all_funds", "actual_general", "21995"),
        ("qcmr_positions", "line=total_all_funds", "actual_other", "blank"),
    )
    assert acknowledgment.root == "opa-left-out"


def test_a_dash_that_a_rule_reads_as_zero_is_written_as_zero() -> None:
    text = ACK.replace('"4562"', '"0"')
    loaded = load_acks([(PATH, text)], EMPTY)
    assert isinstance(loaded, tuple)
    [expected] = loaded[0].acknowledgments[0].expects
    assert expected.operands[2] == ("qcmr_positions", "line=total_all_funds", "actual_other", "0")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("[[acknowledgment]\n", [("acks_not_toml", PATH)], id="not_toml"),
        pytest.param(
            "a = 1" + "0" * 5000 + "\n", [("acks_bad_value", PATH)], id="an_integer_too_long"
        ),
        pytest.param(
            ACK.split("  [[acknowledgment.expects]]")[0].replace("acknowledgment", "reading"),
            [("acks_unknown_field", PATH)],
            id="an_array_of_another_kind",
        ),
        pytest.param(
            'acknowledgment = "x"\n', [("acks_wrong_type", f"{PATH}:acknowledgment")], id="no_array"
        ),
        pytest.param(
            ACK.replace('id = "qcmr-positions-fy2011-q2-total-all-funds"', 'id = ""'),
            [("acks_bad_value", SUBJECT)],
            id="a_blank_id",
        ),
        pytest.param(
            ACK.replace('kind = "source_omission"', 'kind = "extraction_error"'),
            [("acks_bad_value", SUBJECT)],
            id="a_kind_that_is_no_ack_kind",
        ),
        pytest.param(
            ACK.replace("reviewed_on = 2026-12-11", 'reviewed_on = "2026-12-11"'),
            [("acks_wrong_type", SUBJECT)],
            id="a_date_that_is_text",
        ),
        pytest.param(
            ACK.replace('reviewed_by = "S7-G"', 'reviewed_by = "S7-G"\napproved_by = "owner"'),
            [("acks_unknown_field", SUBJECT)],
            id="an_unknown_field",
        ),
        pytest.param(
            ACK.split("  [[acknowledgment.expects]]")[0],
            [("acks_missing_field", SUBJECT)],
            id="no_expectation",
        ),
        pytest.param(
            ACK.split("  [[acknowledgment.expects]]")[0] + "expects = []\n",
            [("acks_bad_value", SUBJECT)],
            id="an_empty_list_of_expectations",
        ),
        pytest.param(
            ACK.replace('  row = "line=total_all_funds"\n', ""),
            [("acks_missing_field", SUBJECT)],
            id="an_expectation_with_no_row",
        ),
        pytest.param(
            ACK.replace('  column = "actual_total"\n', ""),
            [("acks_missing_field", SUBJECT)],
            id="an_expectation_with_no_column",
        ),
        pytest.param(
            ACK.replace(
                'row = "line=total_all_funds"', 'row = "line=total_all_funds|occurrence=2"'
            ),
            [("acks_bad_value", SUBJECT)],
            id="a_row_key_with_an_occurrence_part",
        ),
        pytest.param(
            ACK.replace('row = "line=total_all_funds"', 'row = "total_all_funds"'),
            [("acks_bad_value", SUBJECT)],
            id="a_row_key_with_no_equals",
        ),
        pytest.param(
            ACK.replace('residual = "-134"', 'residual = "minus 134"'),
            [("acks_bad_value", SUBJECT)],
            id="a_residual_that_is_no_number",
        ),
        pytest.param(
            ACK.replace('residual = "-134"', "residual = -134"),
            [("acks_wrong_type", SUBJECT)],
            id="a_residual_that_is_a_toml_number",
        ),
        pytest.param(
            ACK.replace('"26423"', '"26,423"'),
            [("acks_bad_value", SUBJECT)],
            id="an_operand_with_a_comma",
        ),
        pytest.param(
            ACK.replace('"26423"', '"26423.0e0"'),
            [("acks_bad_value", SUBJECT)],
            id="an_operand_not_in_fixed_point",
        ),
        pytest.param(
            ACK.replace('"26423"', '"amount"'),
            [("acks_bad_value", SUBJECT)],
            id="an_operand_that_names_an_amount_with_no_number",
        ),
        pytest.param(
            ACK.replace('"actual_total", "26423"]', '"actual_total"]'),
            [("acks_wrong_type", SUBJECT)],
            id="an_operand_of_three_parts",
        ),
        pytest.param(
            ACK.replace(
                '["qcmr_positions", "line=total_all_funds", "actual_total"',
                '["line=total_all_funds", "actual_total"',
            ),
            [("acks_wrong_type", SUBJECT)],
            id="an_operand_that_names_no_table",
        ),
        pytest.param(
            ACK.replace(
                '["qcmr_positions", "line=total_all_funds", "actual_total"',
                '["qcmr_positions|fund", "line=total_all_funds", "actual_total"',
            ),
            [("acks_bad_value", SUBJECT)],
            id="an_operand_whose_table_instance_has_no_equals",
        ),
        pytest.param(
            ACK + ACK,
            [("acks_duplicate_id", "qcmr-positions-fy2011-q2-total-all-funds")],
            id="one_id_twice",
        ),
    ],
)
def test_load_acks_refuses_an_acknowledgment_it_cannot_use(
    text: str, expected: list[tuple[str, str]]
) -> None:
    assert codes(load_acks([(PATH, text)], EMPTY)) == expected


def test_load_acks_refuses_one_id_in_two_files() -> None:
    assert codes(load_acks([(PATH, ACK), (OTHER_PATH, ACK.replace(SHA, OTHER))], EMPTY)) == [
        ("acks_duplicate_id", "qcmr-positions-fy2011-q2-total-all-funds")
    ]


def test_an_acknowledgment_waits_while_the_index_lacks_its_edition_and_its_file() -> None:
    index = ArchiveIndex((version(OTHER, MARCH),))
    assert load_acks([(PATH, ACK)], index) == load_acks([(PATH, ACK)], EMPTY)


def test_an_acknowledgment_of_a_version_of_its_edition_loads() -> None:
    index = ArchiveIndex((version(SHA, DECEMBER),))
    assert load_acks([(PATH, ACK)], index) == load_acks([(PATH, ACK)], EMPTY)


@pytest.mark.parametrize(
    "indexed",
    [
        pytest.param((version(OTHER, DECEMBER),), id="its_edition_is_indexed_under_another_sha"),
        pytest.param((version(SHA, MARCH),), id="its_sha_is_indexed_under_another_edition"),
    ],
)
def test_an_expectation_whose_sha_is_no_version_of_its_file_s_edition_is_refused(
    indexed: tuple[DocumentVersion, ...],
) -> None:
    assert codes(load_acks([(PATH, ACK)], ArchiveIndex(indexed))) == [
        ("acks_wrong_edition", "qcmr-positions-fy2011-q2-total-all-funds")
    ]


OLD = """
layouts:
- id: qcmr_positions_fy08_q2_source_acks
  document_id_pattern: qcmr_positions_fy08_q2
  component_blocks: &blocks
  - parent: Police*Total
  acknowledge_totals:
  - label_pattern: District Attorney - Total
    expected_residuals:
    - 100.0
    reason: >-
      The source prints 635;
      the parts sum to 535.
    evidence:
    - document_id: qcmr_positions_fy08_q2
      source_sha256: d82f8c01
      pages:
      - 1
    expected_column_indices: [4]
  - label_pattern: TOTAL ALL FUNDS
    expected_residuals: [10, -9, -4]
    reason: Three totals.
    evidence:
    - pages: [2]
- id: qcmr_positions_exact_counts
  document_id_pattern: qcmr_positions_*
  component_blocks: *blocks
"""


def test_load_legacy_acks_reads_each_old_record_with_its_edition() -> None:
    december = date(2007, 12, 31)
    layout = "qcmr_positions_fy08_q2_source_acks"
    assert load_legacy_acks(OLD) == (
        LegacyAck(
            layout,
            "qcmr_positions",
            december,
            "District Attorney - Total",
            (Decimal(100),),
            "The source prints 635; the parts sum to 535.",
            (1,),
        ),
        LegacyAck(
            layout,
            "qcmr_positions",
            december,
            "TOTAL ALL FUNDS",
            (Decimal(10), Decimal(-9), Decimal(-4)),
            "Three totals.",
            (2,),
        ),
    )


OLD_MONTHS = """
layouts:
- id: collections_monthly_city_2020_source_acks
  document_id_pattern:
  - collections_monthly_city_2020_02
  - collections_monthly_city_2020_1?
  acknowledge_totals:
  - label_pattern: TOTAL GENERAL FUND AND PICA
    expected_residuals: [-2200.0]
    reason: Two months.
    evidence:
    - document_id: collections_monthly_city_2020_02
      pages: [3]
  - label_pattern: TOTAL TAX REVENUE *
    expected_residuals: [3]
    reason: The source prints 3 more.
    evidence:
    - document_id: collections_monthly_school_2020_12
      pages: [2]
"""


def test_load_legacy_acks_reads_a_month_from_the_evidence_of_a_layout_of_many_months() -> None:
    layout = "collections_monthly_city_2020_source_acks"
    assert load_legacy_acks(OLD_MONTHS) == (
        LegacyAck(
            layout,
            "collections_city",
            date(2020, 2, 29),
            "TOTAL GENERAL FUND AND PICA",
            (Decimal(-2200),),
            "Two months.",
            (3,),
        ),
        LegacyAck(
            layout,
            "collections_school",
            date(2020, 12, 31),
            "TOTAL TAX REVENUE *",
            (Decimal(3),),
            "The source prints 3 more.",
            (2,),
        ),
    )


@pytest.mark.parametrize(
    ("text", "code"),
    [
        pytest.param("layouts: [\n", "legacy_not_yaml", id="not_yaml"),
        pytest.param(
            OLD_MONTHS.replace("document_id: collections_monthly_city_2020_02", "note: February"),
            "legacy_bad_value",
            id="no_document_among_many",
        ),
        pytest.param(
            OLD_MONTHS.replace("school_2020_12", "school_2020_13"),
            "legacy_bad_value",
            id="no_month",
        ),
        pytest.param(
            OLD.replace("_fy08_q2\n  component", "\n  component"),
            "legacy_bad_value",
            id="no_quarter",
        ),
        pytest.param(
            OLD.replace("    reason: Three totals.\n", ""), "legacy_missing_field", id="no_reason"
        ),
        pytest.param(
            OLD.replace("[10, -9, -4]", "[ten]"), "legacy_wrong_type", id="a_residual_that_is_text"
        ),
    ],
)
def test_load_legacy_acks_refuses_an_old_file_it_cannot_read(text: str, code: str) -> None:
    assert codes(load_legacy_acks(text)) == [(code, "layouts")]


def test_load_acks_reads_what_render_acks_writes() -> None:
    missing = replace(
        EXPECTED, key=replace(EXPECTED.key, check_id="all_funds_total"), residual=None
    )
    rooted = replace(
        ACKNOWLEDGMENT,
        id="rooted",
        root="opa-left-out",
        expects=(missing, EXPECTED),
        reason='The page prints "(134)" — a variance.',
    )
    text = render_acks([ACKNOWLEDGMENT, rooted])
    assert load_acks([(PATH, text)], EMPTY) == (
        AcksFile("qcmr_positions", "qcmr_2010_12_31", (ACKNOWLEDGMENT, rooted)),
    )
