import pytest
from tests.supp_tables import REVENUES, report, statements


@pytest.mark.enable_socket
def test_fy2010_revenues_pass_their_gate() -> None:
    edition = report()
    assert edition.gate.passed
    assert len(statements(edition)) == 14


@pytest.mark.enable_socket
def test_each_table_passes_alone_in_every_report() -> None:
    edition = report()
    assert [document.table for document in edition.parsed] == [REVENUES]
    assert edition.gate.passed
