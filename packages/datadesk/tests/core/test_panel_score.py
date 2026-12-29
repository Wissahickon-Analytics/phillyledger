import ast
import inspect
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import partial
from itertools import count
from re import findall, search

import pytest
from hypothesis import given
from hypothesis import strategies as st

from checkedtables.checks.engine import CellKind, FailureKey, Operand, Outcome, Result
from checkedtables.kinds import SourceKind
from checkedtables.records import CorrectedReading, ReviewedReading
from checkedtables.refs import Box, Sha256
from checkedtables.table import RowKey, Severity, TableId
from datadesk.core.panel import score
from datadesk.core.panel.cells import Half, ScoreCell, Stratum, column_of
from datadesk.core.panel.clauses import Rewritten, rewritten_clauses
from datadesk.core.panel.ink import parse_votes
from datadesk.core.panel.reads import RUNS, CellName, PanelCell, Reader
from datadesk.core.panel.rule import (
    AgreedReads,
    CellReads,
    Decided,
    Decision,
    Grade,
    InkUse,
    ModelRun,
    NoCandidate,
    Thresholds,
    Tried,
    candidates,
    decide,
    glyphs_of,
)
from datadesk.core.panel.score import (
    SETTINGS,
    ReadCell,
    choose_thresholds,
    of_fy2008,
    score_decision,
    score_page,
    tally_settings,
)
from datadesk.core.records import RecordsFile, RepoRecords

SHA = Sha256("a" * 64)
CASH = "qcmr_cash_revenue"
RUNS_OF_ALL = tuple(ModelRun(reader, run) for reader in Reader for run in RUNS)
PLACES = count()
D = Decimal


def one(
    half: Half,
    value: str,
    texts: Sequence[str],
    seen: str = "t",
    votes: str = "none",
    reports: Sequence[tuple[str, str]] = (),
    place: int | None = None,
) -> ReadCell:
    at = next(PLACES) if place is None else place
    name = CellName(SHA, CASH, f"grid=revenue|line=l{at}", "m09")
    cell = PanelCell(name, 71, Box(at, 0, at + 1, 1), seen)
    printed = tuple((report, D(number)) for report, number in reports)
    drawn = ScoreCell(Stratum.NUMBER_LATER, half, "qcmr:2009-06-30:none", cell, D(value), printed)
    return ReadCell(drawn, reads(texts, votes))


def place_of(each: ReadCell, at: int) -> PanelCell:
    name = replace(each.score.cell.name, row_key=f"grid=revenue|line=l{at}")
    return replace(each.score.cell, name=name)


def reads(texts: Sequence[str], votes: str = "none") -> CellReads:
    every = [*texts] * (len(RUNS_OF_ALL) // len(texts))
    return CellReads(dict(zip(RUNS_OF_ALL, every, strict=True)), parse_votes(votes))


to_set = partial(one, Half.SET)


SPLIT = ("6", "6", "6", "5", "5", "5")
NOTHING = ("blank",)


TWO_SAY_8 = [("e1", "8"), ("e2", "8")]


@pytest.mark.parametrize(
    ("cells", "pick"),
    [
        pytest.param([to_set("6", NOTHING)], ("models_ocr", 2, "open_2"), id="every_setting_ties"),
        pytest.param(
            [to_set("6", ["6"], seen="8", votes="6:9")],
            ("models", 2, "open_2"),
            id="the_models_agree",
        ),
        pytest.param(
            [to_set("6", ["6"], seen="6", votes="6:9")],
            ("models_ocr", 2, "open_2"),
            id="and_ocr",
        ),
        pytest.param(
            [to_set("6", ["6"], seen="8", votes="8:9")],
            ("models_ocr", 2, "open_2"),
            id="the_classifier_withholds_its_consent",
        ),
        pytest.param(
            [to_set("6", SPLIT, reports=[("e1", "6")])],
            ("models_ocr", 1, "open_2"),
            id="one_report",
        ),
        pytest.param(
            [to_set("6", SPLIT, reports=[("e1", "6"), ("e2", "6")])],
            ("models_ocr", 2, "open_2"),
            id="two_reports",
        ),
        pytest.param(
            [to_set("6", NOTHING, seen="1", votes="1:6,6:3")],
            ("models_ocr", 2, "open_2"),
            id="a_second_digit_with_three_votes",
        ),
        pytest.param(
            [to_set("6", ["6"], seen="6", votes="6:7,8:2", reports=TWO_SAY_8)],
            ("models_ocr", 2, "open_3"),
            id="a_second_digit_with_two_votes_takes_a_grade",
        ),
        pytest.param(
            [to_set("6", ["6"], seen="6", votes="6:6,8:3", reports=TWO_SAY_8)],
            ("models_ocr", 2, "best"),
            id="a_second_digit_with_three_votes_takes_a_grade",
        ),
    ],
)
def test_a_tie_of_settings_takes_the_widest_classifier_and_then_the_strictest(
    cells: list[ReadCell], pick: tuple[str, int, str]
) -> None:
    assert choose_thresholds(cells) == Thresholds(AgreedReads(pick[0]), pick[1], InkUse(pick[2]))


def test_the_pick_has_the_fewest_wrong_then_the_most_held_then_the_most_agreed() -> None:
    right = to_set("6", ["6"], seen="8", votes="6:9")
    wrong = to_set("6", ["8"], seen="5", votes="8:9")
    assert choose_thresholds([right, right]).agreed_reads is AgreedReads.MODELS
    assert choose_thresholds([right, right, wrong]).agreed_reads is AgreedReads.MODELS_OCR
    misled = to_set("7", SPLIT, seen="1", votes="8:9", reports=TWO_SAY_8)
    helped = to_set("6", NOTHING, seen="1", votes="6:9")
    strictest = partial(Thresholds, AgreedReads.MODELS_OCR, 2)
    assert choose_thresholds([helped]) == strictest(InkUse.OPEN_2)
    assert choose_thresholds([helped, misled]) == strictest(InkUse.RANK)
    contested = to_set("6", ["6"], seen="6", votes="6:6,8:3", reports=TWO_SAY_8)
    opened = to_set("7", ("1", "1", "1", "2", "2", "2"), seen="1", votes="1:6,7:3")
    assert choose_thresholds([contested]) == strictest(InkUse.BEST)
    assert choose_thresholds([contested, opened]) == strictest(InkUse.OPEN_2)


TWO_SAY_6 = [("e1", "6"), ("e2", "6")]
PASSED_OVER = to_set(
    "5", ["6"], seen="6", votes="6:5,5:4", reports=[("e1", "5"), ("e2", "5")], place=4
)


def test_the_pick_passes_over_the_reads_that_ask_the_classifier_twice() -> None:
    agreed = {each.thresholds: each.agreed for each in tally_settings([PASSED_OVER])}
    assert agreed.keys() == set(SETTINGS)
    asked_twice = Thresholds(AgreedReads.MODELS_INK, 2, InkUse.OPEN_3)
    assert (agreed[asked_twice], agreed[replace(asked_twice, agreed_reads=AgreedReads.MODELS)]) == (
        1,
        0,
    )
    pick = choose_thresholds([PASSED_OVER])
    assert pick == Thresholds(AgreedReads.MODELS_OCR, 2, InkUse.OPEN_2)


def test_each_of_the_settings_is_tried_once() -> None:
    assert len(SETTINGS) == len(set(SETTINGS)) == 32
    assert SETTINGS[0] == Thresholds(AgreedReads.ALL, 2, InkUse.RANK)


TEXTS = st.lists(
    st.sampled_from(["6", "8", "5", "[68]", "?", "blank", "1.8", "none"]), min_size=6, max_size=6
)
VOTES = st.sampled_from(["none", "6:9", "8:5,6:4", "6:7,8:2"])


@given(st.lists(st.tuples(TEXTS, VOTES), min_size=2, max_size=4), TEXTS, VOTES, VOTES)
def test_no_read_of_the_scoring_half_moves_a_threshold(
    setting: list[tuple[list[str], str]], scoring: list[str], votes: str, others: str
) -> None:
    held = [
        to_set("6", texts, seen="6", votes=own, place=at) for at, (texts, own) in enumerate(setting)
    ]
    scored = [
        one(Half.SCORE, "6", texts, seen="8", votes=own, place=100 + at)
        for at, (texts, own) in enumerate([(scoring, votes), (["8"], others), (["6"], votes)])
    ]
    assert choose_thresholds([*held, *scored]) == choose_thresholds(held)


@given(TEXTS, VOTES, st.sampled_from(SETTINGS))
def test_no_sum_reaches_the_rule_on_a_score_cell(
    texts: list[str], votes: str, thresholds: Thresholds
) -> None:
    decision = score_decision(one(Half.SCORE, "6", texts, "8", votes, place=1), thresholds)
    if isinstance(decision, Decided):
        assert [each.tried for each in decision.ranked] == [()] * len(decision.ranked)
        assert decision.grade is not Grade.PROVEN


def lines_of(page: str, heading: str) -> list[str]:
    _, _, rest = page.partition(f"\n## {heading}")
    return rest.partition("\n## ")[0].splitlines()


def row(page: str, heading: str, *opening: str) -> list[str]:
    cells = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in lines_of(page, heading)
        if line.startswith("|")
    ]
    (found,) = [each for each in cells if each[: len(opening)] == list(opening)]
    return found[len(opening) :]


MADE_UP = [
    to_set("6", ["6"], seen="8", votes="6:9", place=1),
    to_set("6", ["6"], seen="8", votes="6:9", place=2),
    to_set("6", ["[68]"], seen="8", place=3),
    one(Half.SCORE, "23.6", ["23.6"], seen="23.8", votes="2:9|3:9|6:5,8:4", place=11),
    one(Half.SCORE, "23.6", ["23.8"], seen="23.6", votes="2:9|3:9|8:5,6:4", place=12),
    one(
        Half.SCORE,
        "5.6",
        ("5.6", "5.8", "5.[68]", "5.6", "blank", "5.5"),
        seen="5.6",
        votes="5:9|6:9",
        place=13,
    ),
    one(Half.SCORE, "5.6", ("5.0", "5.0", "5.0", "[03].6", "5.0", "5.0"), seen="5.B", place=14),
    one(Half.SCORE, "7", NOTHING, seen="1", votes="1:6,7:3", place=15),
    one(Half.SCORE, "7", NOTHING, place=16),
]
NO_RECORDS = RepoRecords(())


REWRITTEN = (
    Rewritten(
        "Clause 1", "1. It reads two\n   cells.\n\n   - Or three.", "1. It reads four cells."
    ),
    Rewritten("Clause 4", "", "4. A new clause."),
)


def page_of(
    batch: Sequence[Decision] = (),
    records: RepoRecords = NO_RECORDS,
    extra: Sequence[ReadCell] = (),
) -> str:
    return score_page([*MADE_UP, *extra], batch, records, REWRITTEN)


def test_the_page_gives_the_pick_and_the_counts_behind_it() -> None:
    assert choose_thresholds(MADE_UP) == Thresholds(AgreedReads.MODELS, 2, InkUse.OPEN_2)
    page = page_of()
    assert row(page, "The thresholds", "models", "2", "open_2") == ["0", "3", "2", "picked"]
    assert row(page, "The thresholds", "models", "2", "open_3") == ["0", "3", "2", ""]
    assert row(page, "The thresholds", "all", "2", "rank") == ["0", "3", "0", ""]
    assert sum(line.count("|") == 8 for line in lines_of(page, "The thresholds")) == 34


def test_the_page_scores_each_choice_of_reads_on_the_scoring_half() -> None:
    page = page_of(
        extra=[
            one(Half.SCORE, "6", ["6"], seen="6", votes="6:9", place=21),
            one(Half.SCORE, "6", ["6"], seen="8", votes="8:9", place=22),
        ]
    )
    thresholds = "The thresholds"
    assert row(page, thresholds, "`models`") == ["3", "1", "4", "2", "4"]
    assert row(page, thresholds, "`models_ocr`") == ["1", "0", "6", "4", "3"]
    assert row(page, thresholds, "`models_ink`") == ["1", "0", "6", "4", "3"]
    assert row(page, thresholds, "`all`") == ["1", "0", "6", "4", "3"]


def test_the_page_gives_a_cell_with_no_candidate_no_grade() -> None:
    told = " ".join(lines_of(page_of(), "The thresholds"))
    assert "neither `agreed` nor `proven` is `uncertain` when it has a candidate" in told
    assert "A cell with no candidate stays blank and has no grade" in told


def test_the_page_says_that_the_rule_changed_after_a_first_score() -> None:
    told = " ".join(lines_of(page_of(), "The thresholds"))
    assert "The rule changed once after a first score of these cells" in told
    assert "The second half had been counted under the earlier rule" in told


def test_the_page_says_that_the_rule_changed_a_second_time() -> None:
    told = " ".join(lines_of(page_of(), "The thresholds"))
    assert "The rule changed a second time" in told
    assert (
        "after the reads of these cells and of the second and third batches had been seen" in told
    )
    assert "neither half is an untouched check any more" in told


def test_the_page_counts_the_setting_that_the_pick_passes_over() -> None:
    more = one(Half.SCORE, "6", ["6"], seen="8", votes="8:9", place=21)
    twice = replace(PASSED_OVER, score=replace(PASSED_OVER.score, cell=place_of(PASSED_OVER, 5)))
    closed_at_three = to_set("6", ["6"], seen="8", votes="6:7,8:2", place=6)
    page = page_of(extra=[PASSED_OVER, twice, closed_at_three, more])
    told = " ".join(lines_of(page, "The thresholds"))
    assert row(page, "The thresholds", "models_ink", "2", "open_3") == ["0", "6", "5", ""]
    assert row(page, "The thresholds", "models", "2", "open_2") == ["0", "6", "3", "picked"]
    assert (
        "would have been picked: `models_ink` for the reads, 2 for the reports and `open_3` for the"
        " classifier, with 5 `agreed` cells against 3." in told
    )
    assert "On the second half it gives 2 of the 7 cells the proven value, and the pick 3." in told
    assert "passed over after both counts had been seen" in told
    assert "would have been picked" not in page_of(extra=[closed_at_three])


def fy2008(cell: ReadCell, edition: str = "qcmr:2007-09-30:none") -> ReadCell:
    return replace(cell, score=replace(cell.score, stratum=Stratum.NUMBER_FY2008, edition=edition))


def test_the_page_tells_what_the_classifier_reads_where_every_model_read_agrees() -> None:
    q2 = "qcmr:2007-12-31:none"
    misread = fy2008(one(Half.SET, "6", ["8"], seen="8", votes="8:9", place=33), q2)
    page = page_of(
        extra=[
            fy2008(one(Half.SET, "6", ["6"], seen="6", votes="6:5,8:4", place=31)),
            fy2008(one(Half.SCORE, "6", ["8"], seen="6", votes="6:9", place=32), q2),
            replace(misread, score=replace(misread.score, stratum=Stratum.MISREAD)),
            fy2008(one(Half.SCORE, "6", ["6"], seen="6", place=34)),
            fy2008(one(Half.SCORE, "6", ["6", "8"], seen="6", votes="6:9", place=35)),
        ]
    )
    heading = "Where every read of every model agrees"
    scans = "`qcmr:2007-09-30:none` and `qcmr:2007-12-31:none`"
    assert row(page, heading, scans, "gives it too") == ["2", "1"]
    assert row(page, heading, scans, "gives another value") == ["1", "1"]
    assert row(page, heading, scans, "gives none") == ["1", "0"]
    later = "the later scans"
    assert row(page, heading, later, "gives it too") == ["4", "1"]
    assert row(page, heading, later, "gives another value") == ["0", "0"]
    assert row(page, heading, later, "gives none") == ["0", "0"]
    assert of_fy2008([MADE_UP[0], misread]) == (misread,)


def test_the_page_scores_each_reader_and_the_rule_on_the_scoring_half() -> None:
    page = page_of()
    assert "OCR's row follows from how the cells were chosen" in " ".join(
        lines_of(page, "Each reader and the rule")
    )
    readers = "Each reader and the rule"
    assert row(page, readers, "gpt-6.3-astra, read 1") == ["2", "2", "2"]
    assert row(page, readers, "gpt-6.3-astra, read 2") == ["1", "1", "3"]
    assert row(page, readers, "gpt-6.2-sol, read 1") == ["1", "2", "2"]
    assert row(page, readers, "OCR") == ["2", "2", "2"]
    assert row(page, readers, "the digit classifier, `best`") == ["2", "2", "2"]
    assert row(page, readers, "the digit classifier, `open_3`") == ["1", "4", "0"]
    assert row(page, readers, "the rule") == ["2", "4", "1"]


def test_the_page_gives_each_grade_and_names_the_share_for_what_it_measures() -> None:
    page = page_of()
    grades = "The rule by grade"
    assert row(page, grades, "`agreed`") == ["2", "1", "2"]
    assert row(page, grades, "`uncertain`") == ["3", "1", "2"]
    assert row(page, grades, "no candidate, so blank") == ["1", "0", "0"]
    told = " ".join(lines_of(page, grades))
    assert "The candidates of 2 of the 3 uncertain cells hold the proven value (66.7%)" in told
    assert "ranked with no sum" in told
    assert "its share is not measured here" in told
    outranked = one(Half.SCORE, "8", ("6", "6", "6", "6", "6", "8"))
    page = page_of(extra=[outranked])
    assert row(page, grades, "`uncertain`") == ["4", "1", "3"]
    told = " ".join(lines_of(page, grades))
    assert "The candidates of 3 of the 4 uncertain cells hold the proven value (75.0%)" in told


def test_the_page_says_how_often_an_uncertain_value_is_right() -> None:
    grades = "The rule by grade"
    told = " ".join(lines_of(page_of(), grades))
    assert "In 1 of the 3 uncertain cells the value is the proven one" in told
    outranked = one(Half.SCORE, "8", ("6", "6", "6", "6", "6", "8"), place=21)
    told = " ".join(lines_of(page_of(extra=[outranked]), grades))
    assert "In 1 of the 4 uncertain cells the value is the proven one" in told


def test_the_page_counts_the_uncertain_values_that_the_classifier_s_best_digits_give() -> None:
    grades = "The rule by grade"
    told = " ".join(lines_of(page_of(), grades))
    assert "In 2 of the 3 cells it is the value that the classifier's best digits give" in told
    assert "1 of those 2 are right" in told
    split = ("6", "8")
    page = page_of(
        extra=[
            one(Half.SCORE, "6", split, seen="8", votes="6:5,8:4", place=21),
            one(Half.SCORE, "6", split, seen="8", votes="5:5,6:4", reports=TWO_SAY_6[:1], place=22),
        ]
    )
    told = " ".join(lines_of(page, grades))
    assert "In 3 of the 5 cells it is the value that the classifier's best digits give" in told
    assert "2 of those 3 are right" in told


def test_the_page_counts_each_pair_of_digits_that_a_reader_takes_for_another() -> None:
    assert row(page_of(), "Pairs of digits", "gpt-6.3-astra, read 1") == [
        *("1 of 4", "0 of 6", "0 of 0", "0 of 0", "0 of 2"),
        *("1 of 10", "2"),
    ]


def test_the_page_lists_a_wrong_value_that_every_model_gave_with_the_votes() -> None:
    lines = lines_of(page_of(), "The same wrong value from every model")
    listed = {place: line for line in lines for place in ("l12", "l13", "l14") if place in line}
    told = {place: [each.strip() for each in line.split("|")] for place, line in listed.items()}
    assert {place: cells[-6:-1] for place, cells in told.items()} == {
        "l12": ["23.6", "23.8", "6 of 6", "2:9 3:9 8:5,6:4", "23.6"],
        "l14": ["5.6", "5.0", "5 of 6", "none", "5.B"],
    }


def test_a_cell_with_two_wrong_values_from_every_model_is_one_cell_and_two_rows() -> None:
    twice = one(Half.SCORE, "5", ("6", "8"), place=17)
    lines = lines_of(page_of(extra=[twice]), "The same wrong value from every model")
    assert "In 3 of the 10 cells of both halves" in " ".join(lines)
    wrong = [line.split("|")[4].strip() for line in lines if "line=l17" in line]
    assert wrong == ["6", "8"]


def test_the_page_answers_the_four_open_things_with_the_run_s_counts() -> None:
    again = one(Half.SCORE, "8", ("6", "8", "6", "6", "6", "6"), seen="8", votes="6:9", place=21)
    page = page_of(extra=[again])
    things = "What the design left open"
    assert row(page, things, "gpt-6.3-astra") == ["2"]
    assert row(page, things, "gpt-6.2-sol") == ["2"]
    assert row(page, things, "claude-opus-5-6") == ["1"]
    assert row(page, things, "the rule, from every read") == ["2", "5", "1"]
    assert row(page, things, "the rule, from the first read of each model") == ["2", "5", "2"]
    assert row(page, things, "`rank`") == ["0 of 3", "3 of 7"]
    assert row(page, things, "`open_3`") == ["0 of 3", "2 of 7"]


def signed(place: int, reading: str, page: int = 71) -> CorrectedReading:
    box = Box(place + 0.2, 0, place + 0.9, 1)
    day = date(2026, 12, 21)
    return CorrectedReading(f"r{place}", SHA, CASH, page, box, "t", reading, "r", "owner", day)


def test_the_page_lists_each_signed_cell_that_the_rule_reads_otherwise() -> None:
    asked = 'Asked on December 21, 2026 "Do you sign them?", the owner answered "Yes".'
    source = SourceKind.OCR
    box = Box(11, 0, 12, 1)
    others = (
        ReviewedReading("asked", SHA, CASH, 71, box, source, "23.8", "23.6", asked),
        ReviewedReading("built", SHA, CASH, 71, Box(13, 0, 14, 1), source, "5.6", "5.6", "a build"),
    )
    readings = (signed(12, "23.6"), signed(13, "5.6", page=72), *others)
    page = page_of(records=RepoRecords((RecordsFile("f", (), (), (), readings),)))
    lines = lines_of(page, "What the design left open")
    assert "The owner signed 3 cells" in " ".join(lines)
    assert "read 2 of them again" in " ".join(lines)
    listed = [line for line in lines if search(r"line=l1\d", line)]
    assert [each.strip() for each in "".join(listed).split("|")][-4:-1] == [
        "23.6",
        "23.8",
        "`agreed`",
    ]


SALES_TAX = CellName(SHA, CASH, "grid=revenue|line=sales_tax", "m04")


def in_batch(
    value: str, *outcomes: tuple[str, Outcome, Severity], name: CellName = SALES_TAX
) -> Decision:
    cell = PanelCell(name, 71, BOX, value)
    given = reads([value], "|".join(f"{digit}:9" for digit in value if digit.isdigit()))
    found = candidates(glyphs_of(cell, given, InkUse.RANK), column_of(cell.name))
    root = RowKey.of(line="root")
    table = TableId(CASH)
    total = Operand(table, root, "m04", 71, None, CellKind.AMOUNT, None)
    tried = [
        Tried(
            Result(
                FailureKey(SHA, check, table, root, "m04"), outcome, None, D(1), total, (), severity
            ),
            frozenset(),
        )
        for check, outcome, severity in outcomes
    ]
    thresholds = Thresholds(AgreedReads.MODELS, 2, InkUse.RANK)
    return decide(cell, given, dict.fromkeys(found, tried), (), thresholds)


BOX = Box(50, 0, 51, 1)


def test_the_page_shows_the_first_batch_and_the_sum_that_would_hold_it() -> None:
    question = '"Do you sign, with A009 left blank?"'
    asked = f'Asked on December 21, 2026 {question}, the owner answered "Yes".'
    record = ReviewedReading("x", SHA, CASH, 71, BOX, SourceKind.OCR, "1", "1", asked)
    records = RepoRecords((RecordsFile("f", (), (), (), (record,)),))
    batch = "The first batch"
    passes = in_batch("11.8", ("lines_add_up", Outcome.PASS, Severity.BLOCK))
    told = " ".join(lines_of(page_of([passes], records), batch))
    assert "line=sales_tax" in told
    assert "The panel rule reads 11.8 and grades it agreed." in told
    assert "lines_add_up of line=root in m04 passes" in told
    assert "would publish 11.8" in told
    assert "holds the edition" not in told
    assert f"On December 21, 2026 he was asked {question}" in told
    fails = in_batch(
        "11.8",
        ("lines_add_up", Outcome.FAIL, Severity.BLOCK),
        ("warns", Outcome.FAIL, Severity.WARN),
    )
    held = page_of([fails], records)
    (told,) = [line for line in lines_of(held, batch) if "holds the edition" in line]
    assert "lines_add_up of line=root in m04" in told
    assert "warns" not in told
    assert "would publish" not in held
    open_things = " ".join(lines_of(held, "What the design left open"))
    assert "lines_add_up of line=root in m04" in open_things
    empty = NoCandidate(passes.cell, reads(NOTHING))
    assert "stays blank" in " ".join(lines_of(page_of([empty], records), batch))


def test_the_page_counts_the_uncertain_cells_that_turn_on_the_digits_of_the_first_batch() -> None:
    def between(value: str, *texts: str, half: Half = Half.SCORE) -> ReadCell:
        return one(half, value, texts)

    setting = Thresholds(AgreedReads.MODELS, 2, InkUse.RANK)
    batch = [
        score_decision(between(texts[0], *texts), setting)
        for texts in [
            *(("3.8", "3.6"), ("26.1", "28.1"), ("5", "6"), ("6", "8", "5"), ("6.6", "8.8")),
            *(("6", "6.8"), ("3.6", "39.6"), ("7",)),
        ]
    ]
    page = page_of(
        batch,
        extra=[
            between("6", "6", "8"),
            between("6.6", "6.8", "6.6"),
            between("6.8", "6.8", "6.6"),
            between("5", "5", "6"),
            between("6", "6", "8", "5"),
            between("6.6", "6.6", "8.8"),
            between("6", "6", "6.8"),
            between("3.6", "3.6", "39.6"),
            between("6", "6", "8", half=Half.SET),
        ],
    )
    told = [line for line in lines_of(page, "The first batch") if "differ in one digit" in line]
    assert [findall(r"\d+", line) for line in told] == [
        ["2", "6", "8", "3", "2"],
        ["1", "5", "6", "1", "1"],
    ]
    assert "differ in one digit" not in page_of(batch[3:])


def test_a_sum_that_fails_with_one_cell_holds_every_cell_of_its_edition_and_no_other() -> None:
    passing = ("adds_up", Outcome.PASS, Severity.BLOCK)
    batch = [
        in_batch("23.6", ("adds_up", Outcome.FAIL, Severity.BLOCK)),
        in_batch("11.8", passing, name=replace(SALES_TAX, column="m05")),
        in_batch("3.6", passing, name=CellName(SHA, "qcmr_cash_expense", "grid=expense", "m10")),
        in_batch("512", passing, name=CellName(SHA, "qcmr_obligations", "dept=d", "adopted")),
        in_batch("4.1", passing, name=replace(SALES_TAX, doc_sha256=Sha256("b" * 64))),
    ]
    page = page_of(batch)
    assert findall(r"would publish ([\d.]+),", page) == ["512", "4.1"]
    assert page.count("One fails with another cell of its edition") == 2
    assert findall(r"would publish ([\d.]+),", page_of(batch[1:])) == ["11.8", "3.6", "512", "4.1"]


def test_the_page_asks_one_question_and_shows_each_rewritten_clause() -> None:
    page = page_of()
    assert page.count("?") == 1
    assert page.rstrip().endswith(
        "Do you approve the panel rule and its thresholds as this page gives them?"
    )
    shown = page.partition("## The clauses that this piece rewrote\n")[2].partition("\n## ")[0]
    assert shown.partition("### ")[2] == (
        "Clause 1\n\n"
        "As it stood:\n\n> 1. It reads two\n>    cells.\n>\n>    - Or three.\n\n"
        "As it stands:\n\n> 1. It reads four cells.\n\n"
        "### Clause 4\n\n"
        "It did not stand before.\n\n"
        "As it stands:\n\n> 4. A new clause.\n"
    )
    assert page.index("## The first batch") < page.index("## The clauses that this piece rewrote")


BEFORE = """### 16.6 The panel reading

The opening is no clause.

1. The cells. It reads two
   cells.
2. The readers. Three.

   - A list of its own.
3. A clause that goes.

A paragraph that is no clause.

The clauses leave two things open.

- The third reader.

### 16.7 Another section

2. A list that is no clause of the section.
"""


def test_a_clause_is_rewritten_when_a_word_of_it_changed() -> None:
    assert rewritten_clauses(BEFORE, BEFORE) == ()
    flowed = BEFORE.replace("It reads two\n   cells.", "It\n   reads two cells.")
    assert rewritten_clauses(BEFORE, flowed) == ()
    after = (
        BEFORE.replace("Three.", "Four.")
        .replace("3. A clause that goes.\n", "4. A clause that comes.\n")
        .replace("The clauses leave", "Another opening.\n\nThe clauses left")
        .replace("The third reader.", "The third reader is known.")
        .replace("2. A list that", "2. Another list that")
        .replace("no clause.\n\nThe", "still no clause.\n\nThe")
    )
    assert rewritten_clauses(BEFORE, after) == (
        Rewritten(
            "Clause 2",
            "2. The readers. Three.\n\n   - A list of its own.",
            "2. The readers. Four.\n\n   - A list of its own.",
        ),
        Rewritten("Clause 3", "3. A clause that goes.", ""),
        Rewritten(
            "What the clauses leave open",
            "The clauses leave two things open.\n\n- The third reader.",
            "The clauses left two things open.\n\n- The third reader is known.",
        ),
        Rewritten("Clause 4", "", "4. A clause that comes."),
    )


def test_a_design_with_no_section_of_the_panel_is_refused() -> None:
    with pytest.raises(ValueError, match="no section 16.6"):
        rewritten_clauses(BEFORE, "## 16. Another")


def test_no_number_is_typed_into_the_page_s_text() -> None:
    tree = ast.parse(inspect.getsource(score))
    docs = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Module | ast.FunctionDef | ast.ClassDef)
        and isinstance(node.body[0], ast.Expr)
    }
    typed = [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in docs
        and search(r"[1-9]", node.value)
        and node.value not in score.PAIRS
    ]
    assert typed == []
