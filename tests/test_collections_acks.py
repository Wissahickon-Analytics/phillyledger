from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

from tests.test_collections_city import JULY_2024, checked

from checkedtables.checks.acks import Acknowledgment, match_acknowledgments
from datadesk.core.acks_migrate import LegacyAck, Rekeyed, Unmatched, propose_rekey
from datadesk.core.context import Refused
from datadesk.shell.loaders.acks import load_legacy_acks

REPO = Path(__file__).parents[1]
LEGACY = REPO / "packages/datadesk/tests/core/fixtures/legacy_collections_2024_07.yml"
DAY = date(2026, 12, 30)
TAXES, GRAND = "parts_add_to_totals", "lines_add_to_general_fund_and_pica"


def old_records() -> tuple[LegacyAck, ...]:
    records = load_legacy_acks(LEGACY.read_text(encoding="utf-8"))
    assert not isinstance(records, Refused), records
    return records


def proposed() -> tuple[Acknowledgment, ...]:
    proposals = [propose_rekey(old, [checked(JULY_2024)], "S9-D", DAY) for old in old_records()]
    return tuple(each.acknowledgment for each in proposals if isinstance(each, Rekeyed))


def test_each_old_record_of_july_2024_expects_the_two_cells_of_its_residual() -> None:
    assert [
        (ack.id, [(e.key.check_id, e.key.column, e.residual, e.page) for e in ack.expects])
        for ack in proposed()
    ] == [
        (
            "collections-city-2024-07-total-tax-revenue",
            [
                (TAXES, "fytd_prior", Decimal(188954), 2),
                (TAXES, "month_prior", Decimal(188954), 2),
            ],
        ),
        (
            "collections-city-2024-07-total-general-fund-and-pica",
            [
                (GRAND, "fytd_prior", Decimal(188955), 4),
                (GRAND, "month_prior", Decimal(188955), 4),
            ],
        ),
    ]


def test_july_2024_uses_its_two_records_and_loses_one_when_a_failure_is_gone() -> None:
    july, acks = checked(JULY_2024), proposed()
    shas = frozenset({july.version.sha256})
    gate = match_acknowledgments(july.report, acks, shas)
    expected = {(each.key, ack.id) for ack in acks for each in ack.expects}
    assert {(failure.key, ack) for failure, ack in gate.covered} == expected
    assert (gate.unused, gate.mismatched, gate.double_covered) == ((), (), ())
    gone = acks[0].expects[0]
    results = tuple(each for each in july.report.results if each.key != gone.key)
    without = match_acknowledgments(replace(july.report, results=results), acks, shas)
    assert without.unused == ((acks[0].id, gone),)
    assert {(f.key, ack) for f, ack in without.covered} == expected - {(gone.key, acks[0].id)}


def test_an_old_label_that_no_row_prints_whole_is_the_start_of_one() -> None:
    tax, grand = old_records()
    wrapped = replace(tax, label_pattern="TOTAL TAX")
    other_row = replace(grand, label_pattern="TOTAL GENERAL FUND")
    july = [checked(JULY_2024)]
    assert isinstance(propose_rekey(wrapped, july, "S9-D", DAY), Rekeyed)
    assert propose_rekey(other_row, july, "S9-D", DAY) == Unmatched(other_row)
