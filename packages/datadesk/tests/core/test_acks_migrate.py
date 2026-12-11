from datetime import date
from decimal import Decimal

from packages.datadesk.tests.core.editions import checked_editions

from checkedtables.checks.acks import AckKind, ExpectedFailure, match_acknowledgments
from checkedtables.table import RowKey
from datadesk.core.acks_migrate import (
    LegacyAck,
    Rekeyed,
    Unchecked,
    Unmatched,
    propose_rekey,
    render_migration,
)

DAY = date(2026, 12, 11)
TOTAL = "TOTAL ALL FUNDS"
FY2008_Q2 = "qcmr:2007-12-31:none"
EDITIONS = (
    "qcmr:2007-09-30:none",
    FY2008_Q2,
    "qcmr:2008-03-31:none",
    "qcmr:2008-06-30:none",
    "qcmr:2010-12-31:none",
    "qcmr:2011-03-31:none",
)
TAF = RowKey.of(line="total_all_funds")
DA = RowKey.of(dept="phl_dept_district_attorney")


def old(fy: str, end: date, label: str, residuals: tuple[str, ...], page: int) -> LegacyAck:
    reason = f"{fy} {label}" + (" omission" if fy.startswith("fy11") else "")
    return LegacyAck(
        f"qcmr_positions_{fy}_source_acks",
        "qcmr_positions",
        end,
        label,
        tuple(Decimal(residual) for residual in residuals),
        reason,
        (page,),
    )


SEVEN = (
    old("fy08_q1", date(2007, 9, 30), TOTAL, ("-9.0", "-3.0"), 2),
    old("fy08_q2", date(2007, 12, 31), "District Attorney - Total", ("100.0",), 1),
    old("fy08_q2", date(2007, 12, 31), TOTAL, ("10", "-9", "-4"), 2),
    old("fy08_q3", date(2008, 3, 31), TOTAL, ("-9.0", "-4.0"), 2),
    old("fy08_q4", date(2008, 6, 30), TOTAL, ("-9.0", "-6.0"), 2),
    old("fy11_q2", date(2010, 12, 31), TOTAL, ("-134.0",), 2),
    old("fy11_q3", date(2011, 3, 31), TOTAL, ("-138.0",), 2),
)
BOTH = (
    ("all_funds_total", "actual_total", "{actual}"),
    ("all_funds_total", "adopted_total", "-9"),
    ("fund_split_actual", "actual_total", "{actual}"),
    ("fund_split_adopted", "adopted_total", "-9"),
)


def expects(actual: str, page: int) -> list[tuple[str, RowKey, str, Decimal, int]]:
    return [
        (check, TAF, column, Decimal(residual.format(actual=actual)), page)
        for check, column, residual in BOTH
    ]


def test_the_seven_old_records_give_six_acknowledgments_and_name_three_unmatched_residuals() -> (
    None
):
    checked = checked_editions(EDITIONS)
    proposals = [propose_rekey(record, checked, "S7-G", DAY) for record in SEVEN]
    assert proposals[1] == Unmatched(SEVEN[1])
    rekeyed = [proposal for proposal in proposals if isinstance(proposal, Rekeyed)]
    assert [(p.old, p.stem, p.unmatched) for p in rekeyed] == [
        (SEVEN[0], "qcmr_2007_09_30", ()),
        (SEVEN[2], "qcmr_2007_12_31", (Decimal(10), Decimal(-9))),
        (SEVEN[3], "qcmr_2008_03_31", ()),
        (SEVEN[4], "qcmr_2008_06_30", ()),
        (SEVEN[5], "qcmr_2010_12_31", ()),
        (SEVEN[6], "qcmr_2011_03_31", ()),
    ]
    acks = [proposal.acknowledgment for proposal in rekeyed]
    assert [(ack.id, ack.kind, ack.reviewed_by, ack.reviewed_on) for ack in acks] == [
        ("qcmr-positions-fy2008-q1-total-all-funds", AckKind.SOURCE_ARITHMETIC, "S7-G", DAY),
        ("qcmr-positions-fy2008-q2-total-all-funds", AckKind.SOURCE_ARITHMETIC, "S7-G", DAY),
        ("qcmr-positions-fy2008-q3-total-all-funds", AckKind.SOURCE_ARITHMETIC, "S7-G", DAY),
        ("qcmr-positions-fy2008-q4-total-all-funds", AckKind.SOURCE_ARITHMETIC, "S7-G", DAY),
        ("qcmr-positions-fy2011-q2-total-all-funds", AckKind.SOURCE_OMISSION, "S7-G", DAY),
        ("qcmr-positions-fy2011-q3-total-all-funds", AckKind.SOURCE_OMISSION, "S7-G", DAY),
    ]
    assert acks[1].reason == (
        "fy08_q2 TOTAL ALL FUNDS No failure of the new checks has the residual +10 or -9."
    )
    named = [
        [(e.key.check_id, e.key.row, e.key.column, e.residual, e.page) for e in ack.expects]
        for ack in acks
    ]
    assert named == [
        expects("-3", 41),
        [("fund_split_actual", TAF, "actual_total", Decimal(-4), 40)],
        expects("-4", 40),
        expects("-6", 41),
        [
            ("all_funds_total", TAF, "actual_total", Decimal(-134), 35),
            ("fund_split_actual", TAF, "actual_total", Decimal(-134), 35),
        ],
        [
            ("all_funds_total", TAF, "actual_total", Decimal(-138), 35),
            ("fund_split_actual", TAF, "actual_total", Decimal(-138), 35),
        ],
    ]
    for each, ack in zip(checked, acks, strict=True):
        failures = {failure.key: failure for failure in each.report.failures()}
        for expected in ack.expects:
            assert expected == ExpectedFailure.of(failures[expected.key])
        gate = match_acknowledgments(each.report, [ack], frozenset({each.version.sha256}))
        assert {failure.key for failure, _ in gate.covered} == {e.key for e in ack.expects}


def test_the_district_attorney_s_old_residual_names_no_failure_of_fy2008_q2() -> None:
    (checked,) = checked_editions([FY2008_Q2])
    on_da = [failure for failure in checked.report.failures() if failure.total.row == DA]
    assert on_da == []
    assert propose_rekey(SEVEN[1], [checked], "S7-G", DAY) == Unmatched(SEVEN[1])


def test_an_old_record_of_an_edition_that_was_not_checked_is_unchecked() -> None:
    assert propose_rekey(SEVEN[0], [], "S7-G", DAY) == Unchecked(SEVEN[0])


def test_render_migration_names_each_file_and_each_old_residual_no_failure_has() -> None:
    checked = checked_editions([FY2008_Q2])
    proposals = [propose_rekey(record, checked, "S7-G", DAY) for record in (*SEVEN[1:3], SEVEN[0])]
    text = render_migration(proposals)
    assert text.startswith("# qcmr_positions/qcmr_2007_12_31.toml\n[[acknowledgment]]\n")
    assert text.count("[[acknowledgment]]") == 1
    assert text.endswith(
        "unmatched qcmr_positions_fy08_q2_source_acks 'District Attorney - Total' +100:"
        " no failure has it\n"
        "unmatched qcmr_positions_fy08_q2_source_acks 'TOTAL ALL FUNDS' +10: no failure has it\n"
        "unmatched qcmr_positions_fy08_q2_source_acks 'TOTAL ALL FUNDS' -9: no failure has it\n"
        "unchecked qcmr_positions_fy08_q1_source_acks 'TOTAL ALL FUNDS': no checked edition\n"
    )
