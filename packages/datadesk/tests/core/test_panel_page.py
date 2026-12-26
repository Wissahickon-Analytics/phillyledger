from dataclasses import replace
from decimal import Decimal

import pytest
from packages.datadesk.tests.core.test_panel_batch import (
    READS_ALONE,
    SHA,
    TOTAL,
    batch_cell,
    edition,
    key,
    split,
    with_record,
)
from packages.datadesk.tests.core.test_panel_rule import reads
from packages.datadesk.tests.core.test_panel_sums import (
    DAY,
    O2,
    SHORT,
    checks_of,
    gated,
    with_records,
)

from checkedtables.cells import Reading
from datadesk.core.panel.batch import decide_batch
from datadesk.core.panel.cells import BatchKind
from datadesk.core.panel.page import OtherFigure, PageEdition, batch_page, other_figures
from datadesk.core.panel.reads import CellName
from datadesk.core.panel.sums import CitysOwn, ReadsUncertain, open_sums

REPORT = "qcmr:2008-03-31:none"


def name_of(dept: str, column: str) -> CellName:
    return CellName(SHA, O2, str(key(dept)), column)


def test_a_figure_that_another_report_prints_otherwise_is_listed_with_both_values() -> None:
    own = edition({"fire": {"adopted": "10"}, "police": {"adopted": "12"}, "law": {"adopted": "4"}})
    same, other = ("qcmr:2008-06-30:none", Decimal(12)), (REPORT, Decimal(13))
    reports = {
        name_of("fire", "adopted"): ((REPORT, Decimal(10)),),
        name_of("police", "adopted"): (other, same),
        name_of("law", "adopted"): (),
    }
    assert other_figures(own, reports) == (
        OtherFigure(name_of("police", "adopted"), Decimal(12), (other, same)),
    )


def test_the_page_tells_the_grades_the_uncertain_cells_the_sums_and_the_other_figures() -> None:
    printed = {
        TOTAL: {"adopted": "12", "projection": "t", "ytd_target": "9", "prior_actual": "5"},
        "fire": {"adopted": "1", "projection": "3", "ytd_target": "2", "prior_actual": "1"},
        "police": {"adopted": "10", "projection": "t", "ytd_target": "t", "prior_actual": "3"},
    }
    own = edition(printed)
    batch = {
        batch_cell("police", "projection"): split("6", "8"),
        batch_cell("police", "ytd_target"): reads("7"),
        batch_cell("fire", "adopted", "1", BatchKind.DOUBTED): reads("1"),
    }
    decided = decide_batch(own, batch, READS_ALONE).decisions
    for decision in decided:
        own = with_record(own, decision)
    own = gated(own)
    checks = checks_of(own, police_prior_actual="4")
    sums = open_sums(own, checks, {}, {})
    (ack,) = [each.acknowledgment for each in sums if isinstance(each, CitysOwn)]
    own = gated(own, [ack])
    sums = open_sums(own, checks, {}, {})
    figure = OtherFigure(name_of("fire", "adopted"), Decimal(1), ((REPORT, Decimal(4)),))
    shown = PageEdition(own, 0, {"read": ("8",)}, sums)
    page = batch_page([shown], [*batch], [], [], checks, [figure])
    assert "| `qcmr_obligations` | `qcmr:2007-12-31:none` | 1 | 0 | 1 | 0 | 1 | 0 |" in page
    assert " and graded it. It holds 3 cells. `datadesk panel page` " in page
    assert "Its gate does not pass, so the release adds no row of it." in page
    lines = page.splitlines()
    assert "| `dept=police` | `projection` | 1 | 6 | 8 |" in lines
    sums = [line for line in lines if line.startswith("| `departments_add_up` |")]
    assert sums == [
        f"| `departments_add_up` | `dept={TOTAL}` | `adopted` | 1 | 1 | 3 of its 3 numbers, 3 as"
        f" held | acknowledged as `{ack.id}` |",
        f"| `departments_add_up` | `dept={TOTAL}` | `prior_actual` | 1 | 1 | 3 of its 3 numbers, 2"
        " as held. `dept=police`, `prior_actual`: held 3, read 4 | holds the edition, since"
        " the check does not read prior_actual of dept=police as held |",
    ]
    assert "| `dept=fire` | `adopted` | 1 | 1 | `qcmr:2008-03-31:none` 4 |" in lines


def test_the_page_tells_the_rows_of_an_edition_that_releases_and_a_sum_that_now_passes() -> None:
    before = gated(edition(SHORT))
    mended = gated(edition({**SHORT, "police": {"adopted": "11"}}))
    mended = replace(mended, gate=replace(mended.gate, findings=()))
    cells = [batch_cell("police", "adopted", "10", BatchKind.DOUBTED)]
    checks = checks_of(before, police_adopted="11")
    cells += [replace(batch_cell("fire", "adopted", "1", BatchKind.FREED), batch=3)]
    page = batch_page([PageEdition(mended, 2_442, {}, ())], cells, [], [], checks, [])
    assert (
        " It holds 2 cells. 1 of them came in after the check of the sums below, and all were"
        " decided together. "
    ) in page
    assert "Its gate passes, so the release adds its 2,442 rows." in page
    assert " | 2,442 |" in page
    assert "held 10, read 11 | it passes now |" in page
    assert page.count("There is none.") == 2
    page = batch_page([PageEdition(mended, 3, {}, ())], cells, [], [], {}, [])
    assert page.count("There is none.") == 3


@pytest.mark.parametrize("records", [("police_adopted",), (f"{TOTAL}_adopted", "police_adopted")])
def test_the_page_says_what_was_done_with_a_sum_that_reads_an_uncertain_cell(
    records: tuple[str, ...],
) -> None:
    own = with_records({**SHORT, "fire": {"adopted": "0"}}, Reading.PANEL_UNCERTAIN, *records)
    others = dict.fromkeys(records, ("14",))
    read = {name_of(name, "adopted"): DAY for name in (TOTAL, "fire", "police")}
    sums = open_sums(own, {}, read, others)
    (sum_,) = sums
    assert isinstance(sum_, ReadsUncertain)
    covered = gated(own, [sum_.acknowledgment])
    start = (
        f"| `departments_add_up` | `dept={TOTAL}` | `adopted` | 1 | 2 | none of its 3 numbers | "
    )
    told = {}
    for edition_, fates in ((own, sums), (covered, open_sums(covered, {}, read, others))):
        page = batch_page([PageEdition(edition_, 0, others, fates)], [], [], [], {}, [])
        (line,) = [line for line in page.splitlines() if line.startswith("| `departments_add_up`")]
        assert line.startswith(start)
        told[edition_ is covered] = line.removeprefix(start)
    assert told == {
        False: "may take a record that names it, since it reads an uncertain cell |",
        True: f"named in the release as `{sum_.acknowledgment.id}`, since it reads an uncertain"
        " cell |",
    }
