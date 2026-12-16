from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from packages.datadesk.tests.shell.canary import (
    canary_catalog,
    fetched,
    fixture_reader,
    listed,
    parse_the_served_tables_alone,
)

from datadesk.core.acks_migrate import LegacyAck, Unchecked, Unmatched
from datadesk.shell.cli import AcksStopped, acks_migrate_command
from datadesk.shell.gather import ACKS_PATH

DAY = date(2026, 12, 11)
OLD = """
layouts:
- id: qcmr_positions_fy26_q4_source_acks
  document_id_pattern: qcmr_positions_fy26_q4
  acknowledge_totals:
  - label_pattern: TOTAL ALL FUNDS
    expected_residuals: [1.0]
    reason: planted
    evidence:
    - pages: [2]
- id: qcmr_positions_fy08_q2_source_acks
  document_id_pattern: qcmr_positions_fy08_q2
  acknowledge_totals:
  - label_pattern: District Attorney - Total
    expected_residuals: [100.0]
    reason: planted
    evidence:
    - pages: [1]
"""


@pytest.fixture(autouse=True)
def served_tables(monkeypatch: pytest.MonkeyPatch) -> None:
    parse_the_served_tables_alone(monkeypatch)


def old(layout: str, end: date, label: str, residual: int, page: int) -> LegacyAck:
    return LegacyAck(layout, "qcmr_positions", end, label, (Decimal(residual),), "planted", (page,))


def test_acks_migrate_reads_each_old_record_against_the_checks_of_the_checkout(
    tmp_path: Path,
) -> None:
    root = tmp_path / "checkout"
    deps = fetched(root, listed(), fixture_reader(listed()), canary_catalog())
    (tmp_path / "old.yml").write_text(OLD, encoding="utf-8")
    proposals = acks_migrate_command(deps, root, tmp_path / "old.yml", "S7-G", DAY)
    assert proposals == (
        Unmatched(
            old("qcmr_positions_fy26_q4_source_acks", date(2026, 6, 30), "TOTAL ALL FUNDS", 1, 2)
        ),
        Unchecked(
            old(
                "qcmr_positions_fy08_q2_source_acks",
                date(2007, 12, 31),
                "District Attorney - Total",
                100,
                1,
            )
        ),
    )


@pytest.mark.parametrize(
    ("text", "said"),
    [
        pytest.param(None, "cannot be read: ", id="no_old_file"),
        pytest.param("layouts: [\n", "legacy_not_yaml", id="an_old_file_that_is_not_yaml"),
    ],
)
def test_acks_migrate_stops_before_the_archive_for_an_old_file_it_cannot_read(
    tmp_path: Path, text: str | None, said: str
) -> None:
    root = tmp_path / "checkout"
    deps = fetched(root, listed(), fixture_reader(listed()), canary_catalog())
    if text is not None:
        (tmp_path / "old.yml").write_text(text, encoding="utf-8")
    with pytest.raises(AcksStopped, match=said):
        acks_migrate_command(deps, root, tmp_path / "old.yml", "S7-G", DAY)


def test_acks_migrate_stops_before_the_archive_for_a_checkout_it_cannot_read(
    tmp_path: Path,
) -> None:
    root = tmp_path / "checkout"
    deps = fetched(root, listed(), fixture_reader(listed()), canary_catalog())
    (root / ACKS_PATH / "qcmr_positions" / "qcmr_2010_12_31.toml").write_text("[[a]\n")
    (tmp_path / "old.yml").write_text(OLD, encoding="utf-8")
    with pytest.raises(AcksStopped, match="acks_not_toml"):
        acks_migrate_command(deps, root, tmp_path / "old.yml", "S7-G", DAY)
