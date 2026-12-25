"""The score of the panel rule: the thresholds that one half picks, and the page of the other half.

The scored cells are ones whose value an exact sum proves, and no sum of theirs is given to the
rule (design section 16.6, clause 8). `score_page` writes the page on which the owner approves the
rule. It counts each number that it prints, and it says what the counts do not measure.
"""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import product
from re import compile

from checkedtables.records import CellReading, CorrectedReading, UntestedReading
from checkedtables.refs import Sha256
from datadesk.core.panel.cells import (
    BatchCell,
    Half,
    ScoreCell,
    Stratum,
    column_of,
    record_reads,
)
from datadesk.core.panel.clauses import SECTION, Rewritten
from datadesk.core.panel.ink import NO_INK_READ, VOTERS, number_in, render_votes
from datadesk.core.panel.reads import MODELS, RUNS, CellName, PanelCell, Reader
from datadesk.core.panel.rule import (
    AgreedReads,
    Candidate,
    CellReads,
    Chosen,
    Decided,
    Decision,
    Grade,
    InkUse,
    Machine,
    ModelRun,
    NoCandidate,
    Source,
    Thresholds,
    candidates,
    decide,
    digits_of,
    failing_blocks,
    glyphs_of,
    listed,
    write_reason,
)
from datadesk.core.records import RepoRecords
from datadesk.core.tables.catalog import entry

ASKED_ONCE = (AgreedReads.MODELS_OCR, AgreedReads.MODELS)
SETTINGS = tuple(
    Thresholds(agreed, reports, ink)
    for agreed, reports, ink in product(
        (AgreedReads.ALL, AgreedReads.MODELS_INK, *ASKED_ONCE), (2, 1), InkUse
    )
)
PAIRS = ("68", "56", "89", "08", "38")

_MARKS = ("Right", "Allows the proven value", "Sure and wrong")
_HALVES = ("Sets the thresholds", "Scores the rule")
_NOT_BEFORE = "It did not stand before."
_OWNER = "owner"
_ANSWERED = "the owner answered"
_ASKED = compile(
    r'Asked on (?P<day>[^"]+) "(?P<question>[^"]+)", the owner answered "(?P<answer>[^"]+)"'
)


@dataclass(frozen=True, slots=True)
class ReadCell:
    """A scored cell with every read of it. It holds no result of a check."""

    score: ScoreCell
    reads: CellReads

    def holds(self, found: Iterable[Candidate]) -> bool:
        """Return whether one of the candidates is the value that the sum proves."""
        return any(each.value == self.score.value for each in found)


@dataclass(frozen=True, slots=True)
class Tally:
    """What one setting gives on the setting half.

    Attributes
    ----------
    wrong : int
        The cells it grades `agreed` with another value than the proven one.
    holding : int
        The cells whose candidates hold the proven value.
    agreed : int
        The cells it grades `agreed`.
    """

    thresholds: Thresholds
    wrong: int
    holding: int
    agreed: int


def score_decision(each: ReadCell, thresholds: Thresholds) -> Decided | NoCandidate:
    """Decide a scored cell from its reads and the other reports, with no result of a check."""
    return _decided(each, _found(each, thresholds.ink), thresholds)


def of_fy2008(cells: Sequence[ReadCell]) -> tuple[ReadCell, ...]:
    """Return the scored cells of the scans of FY2008, whatever their stratum.

    The strata named for that year give the scans. A `misread` cell can be of any scan.
    """
    scans = fy2008_scans([each.score for each in cells])
    return tuple(each for each in cells if each.score.edition in scans)


def fy2008_scans(drawn: Iterable[ScoreCell]) -> tuple[str, ...]:
    """Return the ids of the editions of the strata that are named for FY2008, sorted."""
    named = (Stratum.NUMBER_FY2008, Stratum.DIGIT_FY2008)
    return tuple(sorted({each.edition for each in drawn if each.stratum in named}))


def _found(each: ReadCell, ink: InkUse) -> tuple[Candidate, ...]:
    cell = each.score.cell
    return candidates(glyphs_of(cell, each.reads, ink), column_of(cell.name))


def _decided(
    each: ReadCell, found: Sequence[Candidate], thresholds: Thresholds
) -> Decided | NoCandidate:
    unsummed = dict.fromkeys(found, ())
    return decide(each.score.cell, each.reads, unsummed, each.score.other_reports, thresholds)


def tally_settings(cells: Sequence[ReadCell]) -> tuple[Tally, ...]:
    """Run each of `SETTINGS` on the setting half of `cells`, and on no cell of the other half."""
    own = _half(cells, Half.SET)
    found = {ink: [_found(each, ink) for each in own] for ink in InkUse}
    tallies = []
    for setting in SETTINGS:
        allowed = found[setting.ink]
        agreed = [
            decision.value == each.score.value
            for each, values in zip(own, allowed, strict=True)
            if isinstance(decision := _decided(each, values, setting), Decided)
            and decision.grade is Grade.AGREED
        ]
        holding = sum(each.holds(values) for each, values in zip(own, allowed, strict=True))
        tallies.append(Tally(setting, agreed.count(False), holding, len(agreed)))
    return tuple(tallies)


def choose_thresholds(cells: Sequence[ReadCell]) -> Thresholds:
    """Pick the setting of the rule from the setting half alone.

    It has the fewest wrong `agreed` cells, then the most cells whose candidates hold the proven
    value, then the most `agreed` cells. Of those that tie, the one whose classifier leaves the most
    digits open comes first, since a sum can only choose among what a read allows. The strictest of
    those that still tie comes first in `SETTINGS`.

    The pick is one of `ASKED_ONCE`. The other choices of reads ask the classifier for its read, and
    the rule already asks it for its consent at every setting (decision 58).
    """
    return _picked(tally_settings(cells)).thresholds


def _picked(tallies: Sequence[Tally]) -> Tally:
    return _best([each for each in tallies if each.thresholds.agreed_reads in ASKED_ONCE])


def _best(tallies: Sequence[Tally]) -> Tally:
    widest = tuple(reversed(InkUse))
    return min(
        tallies,
        key=lambda each: (
            each.wrong,
            -each.holding,
            -each.agreed,
            widest.index(each.thresholds.ink),
        ),
    )


def _half(cells: Iterable[ReadCell], half: Half) -> list[ReadCell]:
    return [each for each in cells if each.score.half is half]


@dataclass(frozen=True, slots=True)
class _Answer:
    """What a reader or the rule says of one cell.

    `value` is the number it gives, or None when it gives none or leaves a glyph open. `sure` is
    whether it gives that number as settled, and `allowed` holds each number it does not rule out.
    """

    value: Decimal | None
    sure: bool
    allowed: frozenset[Decimal]


def _read_answer(each: ReadCell, source: Source, ink: InkUse) -> _Answer:
    cell = each.score.cell
    read = glyphs_of(cell, each.reads, ink)[source]
    found = candidates({source: read}, column_of(cell.name))
    given = next((one.value for one in found if one.given), None)
    return _Answer(given, given is not None, frozenset(one.value for one in found))


def _rule_answer(each: ReadCell, thresholds: Thresholds) -> _Answer:
    decision = score_decision(each, thresholds)
    if not isinstance(decision, Decided):
        return _Answer(None, False, frozenset())
    allowed = frozenset(one.candidate.value for one in decision.ranked)
    return _Answer(decision.value, decision.grade is not Grade.UNCERTAIN, allowed)


type _Answers = Mapping[str, Sequence[_Answer]]


def _answers(scored: Sequence[ReadCell], pick: Thresholds) -> _Answers:
    """Return what each reader says of each cell, and the rule last, by the name of its row."""
    sources: dict[str, tuple[Source, InkUse]] = {
        f"{MODELS[reader]}, read {run}": (ModelRun(reader, run), InkUse.RANK)
        for reader in Reader
        for run in RUNS
    }
    sources["OCR"] = (Machine.SCAN, InkUse.RANK)
    for ink in InkUse:
        if ink is not InkUse.RANK:
            sources[f"the digit classifier, `{ink}`"] = (Machine.INK, ink)
    found = {name: [_read_answer(each, *own) for each in scored] for name, own in sources.items()}
    return {**found, "the rule": [_rule_answer(each, pick) for each in scored]}


def owner_readings(records: RepoRecords) -> tuple[CellReading, ...]:
    """Return the readings that the owner gave a value and signed.

    A correction and an untested reading name him as their reader. A plain reading names no reader,
    and its reason quotes his answer.
    """
    return tuple(
        each
        for file in records.files
        for each in file.readings
        if each.reading is not None
        and (
            each.read_by == _OWNER
            if isinstance(each, CorrectedReading | UntestedReading)
            else _ANSWERED in each.reason
        )
    )


@dataclass(frozen=True, slots=True)
class GradeCount:
    """What the rule gives the cells of one grade, among cells whose value a sum proves.

    Attributes
    ----------
    cells : int
        The cells that take the grade.
    right : int
        Those whose value is the proven one.
    holding : int
        Those with the proven value among their candidates.
    """

    cells: int
    right: int
    holding: int


def count_grade(cells: Sequence[ReadCell], pick: Thresholds, grade: Grade) -> GradeCount:
    """Count what the rule gives the scoring half of `cells` that it grades `grade`."""
    return _counted([(each.score.value, own) for each, own in _graded(cells, pick, grade)])


def count_without_sums(
    proven: Iterable[tuple[BatchCell, Decimal, CellReads]], pick: Thresholds
) -> GradeCount:
    """Count the cells that a sum proves and that are `uncertain` when no sum is given.

    Each cell of a batch comes with the value of its `proven` record and its reads, and is decided
    as a scored cell is: its other reports count, and no result does. The proven value is one that
    the rule chose among those reads, so the candidates always hold it.
    """
    decided = []
    for each, value, reads in proven:
        found = candidates(glyphs_of(each.cell, reads, pick.ink), column_of(each.cell.name))
        own = decide(each.cell, reads, dict.fromkeys(found, ()), each.other_reports, pick)
        if isinstance(own, Decided) and own.grade is Grade.UNCERTAIN:
            decided.append((value, own))
    return _counted(decided)


def _counted(own: Sequence[tuple[Decimal, Decided]]) -> GradeCount:
    return GradeCount(
        len(own),
        sum(decision.value == value for value, decision in own),
        sum(value in {one.candidate.value for one in decision.ranked} for value, decision in own),
    )


type _Graded = Sequence[tuple[ReadCell, Decided]]


def _graded(cells: Sequence[ReadCell], pick: Thresholds, grade: Grade) -> _Graded:
    return [
        (each, decision)
        for each in _half(cells, Half.SCORE)
        if isinstance(decision := score_decision(each, pick), Decided) and decision.grade is grade
    ]


def _right(own: _Graded) -> int:
    return sum(decision.value == each.score.value for each, decision in own)


def tell_share(count: GradeCount) -> str:
    """Say how many uncertain cells take the proven value and how many allow it.

    The page says it of every scan and the release's note of the scans of FY2008. It counts scored
    cells, whose value no sum ranked, and it is no error rate of a release.
    """
    share = "no share"
    if count.cells:
        share = f"{round(Decimal(100 * count.holding) / count.cells, 1)}%"
    return (
        f"In {count.right} of the {count.cells} uncertain cells the value is the proven one."
        f" The candidates of {count.holding} of the {count.cells} uncertain cells hold the proven"
        f" value ({share})."
    )


def score_page(
    cells: Sequence[ReadCell],
    batch: Sequence[Decision],
    records: RepoRecords,
    rewritten: Sequence[Rewritten],
) -> str:
    """Write the page on which the owner approves the rule and its thresholds, in Markdown.

    Parameters
    ----------
    cells : Sequence[ReadCell]
        Every scored cell, of both halves.
    batch : Sequence[Decision]
        The first batch, decided with its sums at the setting that `choose_thresholds` picks.
    records : RepoRecords
        The records, which hold the readings the owner signed and his answers.
    rewritten : Sequence[Rewritten]
        Each clause of the panel reading that the piece rewrote.

    Raises
    ------
    ValueError
        When a joint choice changed a cell of the batch, since the page has no words for one.
    """
    tallies = tally_settings(cells)
    pick = _picked(tallies).thresholds
    scored = _half(cells, Half.SCORE)
    answers = _answers(scored, pick)
    uncertain = _graded(cells, pick, Grade.UNCERTAIN)
    first = [own for own in batch if not isinstance(own, Chosen)]
    if len(first) < len(batch):
        raise ValueError("a joint choice changed a cell of the first batch")
    return _text(
        "# The score of the panel rule",
        f"{len(MODELS)} models and a digit classifier each read an image of a scanned cell, and the"
        " text that OCR read is one more read. The rule picks the cell's value from those reads and"
        " grades it. This page scores the readers and the rule on cells whose value an exact sum"
        " proves. `datadesk panel score` counted every number here from the files of"
        " `docs/evidence/panel/`, the records and the checks.",
        _sample([each.score for each in cells]),
        _thresholds(tallies, cells),
        _readers(scored, answers),
        _grades(
            len(scored),
            {grade: count_grade(cells, pick, grade) for grade in (Grade.AGREED, Grade.UNCERTAIN)},
            uncertain,
        ),
        _pairs(scored, answers),
        _where_models_agree(cells),
        _same_wrong(cells),
        _left_open(cells, scored, first, pick),
        _signed(cells, owner_readings(records), pick),
        _first_batch(first, records, uncertain),
        _clauses(rewritten),
        "## The question",
        "Do you approve the panel rule and its thresholds as this page gives them?\n",
    )


def _sample(drawn: Sequence[ScoreCell]) -> str:
    tables = sorted({_table_of(each.cell.name) for each in drawn})
    editions = sorted({each.edition for each in drawn})
    named = fy2008_scans(drawn)
    places = Counter((each.edition, _table_of(each.cell.name)) for each in drawn)
    halves = Counter((each.stratum, each.half) for each in drawn)
    split = [(f"`{own}`", *(halves[own, half] for half in Half)) for own in Stratum]
    total = ("all", *(sum(each.half is half for each in drawn) for half in Half))
    return _text(
        f"## The {len(drawn)} scored cells",
        "A correction gives the value of each `misread` cell. In each other cell OCR read a word"
        " under the confidence floor, or a record gives the value. A `number` has several digits"
        " and a `digit` has one. The groups named for a year hold cells of"
        f" {_coded(named) or 'no edition'}.",
        "The cells were chosen because they are hard and a sum proves them. They are not a random"
        " sample, so no count here is a rate for all scanned cells. They were split into two halves"
        " before any model read one.",
        markdown_table(("Group", *_HALVES), [*split, total]),
        markdown_table(
            ("Edition", *(f"`{table}`" for table in tables)),
            [(f"`{own}`", *(places[own, table] for table in tables)) for own in editions],
        ),
    )


def _thresholds(tallies: Sequence[Tally], cells: Sequence[ReadCell]) -> str:
    own = _picked(tallies)
    pick = own.thresholds
    opening = [ink for ink in InkUse if ink not in (InkUse.RANK, InkUse.BEST)]
    return _text(
        "## The thresholds",
        "The rule grades a cell `agreed` when it is not `proven`, one candidate alone has support"
        " and no sum that reads the cell fails with it. A candidate has support when enough other"
        " reports print it, or when every read that the setting asks gives it. A value that the"
        " reads support and too few reports print also needs the classifier's consent, which it has"
        " when the classifier's best digits give the same value. Without the consent the cell keeps"
        " the value and is `uncertain`. A cell that is neither `agreed` nor `proven` is `uncertain`"
        " when it has a candidate. A cell with no candidate stays blank and has no grade.",
        f"Each of the {len(tallies)} settings ran on the first half of the cells. The tables by"
        " reader, by grade and by pair of digits leave that half out. The pick has the fewest wrong"
        " `agreed` cells, then the most cells whose candidates hold the proven value, then the most"
        " `agreed` cells. On a tie the setting whose classifier leaves the most digits open comes"
        " first, since a sum can only choose among what a read allows, and then the strictest. The"
        " table lists the settings from the strictest."
        f" The pick is {_setting(pick)}. With it {own.wrong} of {own.agreed}"
        f" `agreed` cells are wrong, and the candidates of {own.holding} cells hold the proven"
        " value.",
        "- **Reads.** `models` asks every read of each model to give the value with no digit left"
        " open. `models_ocr` asks OCR too, `models_ink` the classifier, and `all` both. The consent"
        " asks the classifier at every setting, so `models_ink` and `all` ask it twice, and the"
        " pick passes over them.\n"
        "- **Reports.** This many other reports must print the value, where the reads do not agree"
        " on it.\n"
        "- **Classifier.** At `rank` it only ranks the candidates of an uncertain cell and gives"
        " its consent, so where the setting asks for its read, no cell is `agreed` by reads. At"
        " `best` its best digits"
        f" are one more read. At {_coded(opening)} that read also stays open to each other digit"
        f" with that many of its {VOTERS} votes.",
        markdown_table(
            ("Reads", "Reports", "Classifier", "Wrong `agreed`", "Hold the value", "`agreed`", ""),
            [
                (
                    *(each.thresholds.agreed_reads, each.thresholds.reports, each.thresholds.ink),
                    *(each.wrong, each.holding, each.agreed, "picked" if each is own else ""),
                )
                for each in tallies
            ],
        ),
        *_passed_over(tallies, own, cells),
        "This table gives the second half at each choice of reads, from the strictest, with the"
        " picked reports and classifier. No count of that half goes into the pick. A stricter"
        " choice can leave fewer wrong `agreed` values and more wrong values among the uncertain"
        " ones.",
        _by_reads(cells, pick),
        "The rule changed once after a first score of these cells, and the owner said yes to both"
        " changes. The classifier now ranks the candidates of an uncertain cell before the models"
        " do, and the first half alone led to that. A point before three digits now reads as a"
        " comma in a column of whole numbers, and cells of both halves showed the need. The second"
        " half had been counted under the earlier rule. No setting was picked from it. The notes of"
        " the build under `docs/deviations/` give the counts.",
        "The rule changed a second time after the owner had approved it. A tie now goes to the"
        " setting whose classifier leaves the most digits open, and a value that the reads agree on"
        " now needs the classifier's consent. Both changes, and the way of picking that goes with"
        " them, were chosen after the reads of these cells and of the second and third batches had"
        " been seen. So neither half is an untouched check any more. The owner said yes to both"
        " changes and was then asked about the settings that the pick passes over.",
    )


def _setting(own: Thresholds) -> str:
    return (
        f"`{own.agreed_reads}` for the reads, {own.reports} for the reports and `{own.ink}` for the"
        " classifier"
    )


def _passed_over(
    tallies: Sequence[Tally], own: Tally, cells: Sequence[ReadCell]
) -> tuple[str, ...]:
    """Say which setting the pick would be if it passed over none, when that is another one."""
    other = _best(tallies)
    if other is own:
        return ()
    ours, theirs = (
        sum(count_grade(cells, each.thresholds, grade).right for grade in Grade)
        for each in (own, other)
    )
    return (
        "The way of picking changed too, after the results had been seen. If the pick passed over"
        f" no setting, another would have been picked: {_setting(other.thresholds)}, with"
        f" {other.agreed} `agreed` cells against {own.agreed}. On the second half it gives {theirs}"
        f" of the {len(_half(cells, Half.SCORE))} cells the proven value, and the pick {ours}. It"
        " was passed over after both counts had been seen.",
    )


def _by_reads(cells: Sequence[ReadCell], pick: Thresholds) -> str:
    rows = []
    for reads in dict.fromkeys(each.agreed_reads for each in SETTINGS):
        setting = replace(pick, agreed_reads=reads)
        agreed = count_grade(cells, setting, Grade.AGREED)
        unsure = count_grade(cells, setting, Grade.UNCERTAIN)
        rows.append(
            (
                *(f"`{reads}`", agreed.cells, agreed.cells - agreed.right),
                *(unsure.cells, unsure.cells - unsure.right, agreed.right + unsure.right),
            )
        )
    return markdown_table(
        ("Reads", "`agreed`", "Wrong `agreed`", "`uncertain`", "Wrong `uncertain`", "Right in all"),
        rows,
    )


def _readers(scored: Sequence[ReadCell], answers: _Answers) -> str:
    return _text(
        "## Each reader and the rule",
        f"The other half has {len(scored)} cells. A reader is right when it gives the proven value"
        " with no digit left open. It allows the value when it gives it or leaves it open. It is"
        " sure and wrong when it gives another value with no digit left open. The rest of its reads"
        " give no value, or leave a digit open and rule the proven value out.",
        "The rule is right when its value is the proven one, whatever the grade. It allows the"
        " value when a candidate is the proven one, and it is sure and wrong when it grades another"
        " value `agreed`.",
        "OCR's row follows from how the cells were chosen and does not show how well OCR reads. The"
        " `misread` cells are the ones whose text a record had to correct, and in the other groups"
        " no digit that it read is wrong.",
        "A reader is asked to read what is inside the box that OCR drew round the cell. So no"
        " reader is asked for a digit that OCR left out of the box, and no count here shows how"
        " often that happens.",
        markdown_table(
            ("", *_MARKS), [(name, *_marks(scored, own)) for name, own in answers.items()]
        ),
    )


def _marks(cells: Sequence[ReadCell], answers: Sequence[_Answer]) -> tuple[int, int, int]:
    proven = [(each.score.value, own) for each, own in zip(cells, answers, strict=True)]
    return (
        sum(own.value == value for value, own in proven),
        sum(value in own.allowed for value, own in proven),
        sum(own.sure and own.value != value for value, own in proven),
    )


def _grades(scored: int, counts: Mapping[Grade, GradeCount], uncertain: _Graded) -> str:
    blank = scored - sum(own.cells for own in counts.values())
    by_ink = [
        (each, decision)
        for each, decision in uncertain
        if _read_answer(each, Machine.INK, InkUse.BEST).value == decision.value
    ]
    return _text(
        "## The rule by grade",
        markdown_table(
            ("Grade", "Cells", "The value is right", "The candidates hold the proven value"),
            [
                *(
                    (f"`{grade}`", own.cells, own.right, own.holding)
                    for grade, own in counts.items()
                ),
                ("no candidate, so blank", blank, 0, 0),
            ],
        ),
        f"{tell_share(counts[Grade.UNCERTAIN])} The value of an uncertain cell is the one that its"
        " reads agree on, where only the classifier's consent is missing, and otherwise the"
        f" candidate that ranks first. In {len(by_ink)} of the {len(uncertain)} cells it is the"
        " value that the classifier's best digits give, and"
        f" {_right(by_ink)} of those {len(by_ink)} are right.",
        "These cells were ranked with no sum, since their sums were kept from the rule. A released"
        " uncertain cell is ranked by its sums first, so its share is not measured here. No cell"
        f" here takes `{Grade.PROVEN}`, which rests on a sum, so this page does not measure how"
        " often that grade is right. A sum with a tolerance proves a value against the other"
        " candidates alone, so it can also pass with a value that no read allows.",
    )


def _pairs(scored: Sequence[ReadCell], answers: _Answers) -> str:
    named = [" and ".join(pair) for pair in PAIRS]
    return _text(
        "## Pairs of digits",
        "Under each pair is the count of its printed digits that the reader gave as the other digit"
        " of the pair, out of all of its printed digits that were compared. A digit in two pairs"
        " counts in both. The next column counts the digits given as a digit that no pair here"
        " joins to them, out of every digit compared. The last counts the digits that were not"
        " compared, since the reader gave no value, left a digit open or gave another number of"
        " digits. The rule's row takes its value whatever the grade.",
        markdown_table(
            ("", *named, "Any other pair", "Not compared"),
            [(name, *_swaps(scored, own)) for name, own in answers.items()],
        ),
    )


def _swaps(cells: Sequence[ReadCell], answers: Sequence[_Answer]) -> tuple[str, ...]:
    compared: list[tuple[str, str]] = []
    left = 0
    for each, own in zip(cells, answers, strict=True):
        printed = digits_of(each.score.value)
        given = "" if own.value is None else digits_of(own.value)
        if len(given) == len(printed):
            compared += zip(printed, given, strict=True)
        else:
            left += len(printed)
    wrong = Counter(frozenset(each) for each in compared if each[0] != each[1])
    pairs = [
        f"{wrong[frozenset(pair)]} of {sum(printed in pair for printed, _ in compared)}"
        for pair in PAIRS
    ]
    others = wrong.total() - sum(wrong[frozenset(pair)] for pair in PAIRS)
    return (*pairs, f"{others} of {len(compared)}", str(left))


def _where_models_agree(cells: Sequence[ReadCell]) -> str:
    """Tell how often the classifier gives the value of every model read, and which are wrong."""
    scans = fy2008_scans(each.score for each in cells)
    counts: Counter[tuple[bool, str]] = Counter()
    wrong: Counter[tuple[bool, str]] = Counter()
    for each in cells:
        runs = [_read_answer(each, run, InkUse.RANK).value for run in each.reads.models]
        if None in runs or len(set(runs)) > 1:
            continue
        best = _read_answer(each, Machine.INK, InkUse.BEST).value
        if best is None:
            gives = "gives none"
        elif best == runs[0]:
            gives = "gives it too"
        else:
            gives = "gives another value"
        place = each.score.edition in scans, gives
        counts[place] += 1
        wrong[place] += runs[0] != each.score.value
    named = {True: _coded(scans) or "no scan", False: "the later scans"}
    return _text(
        "## Where every read of every model agrees",
        f"In {counts.total()} of the {len(cells)} cells of both halves every read of every model"
        " gives one same value with no digit left open. This table tells what the classifier's best"
        " digits give there. It has no consent to give where it gives another value or none. The"
        " last column counts the cells where the value of the models is not the proven one.",
        markdown_table(
            ("Scans", "The classifier", "Cells", "The models are wrong"),
            [
                (name, gives, counts[place, gives], wrong[place, gives])
                for place, name in named.items()
                for gives in ("gives it too", "gives another value", "gives none")
            ],
        ),
    )


def _same_wrong(cells: Sequence[ReadCell]) -> str:
    rows = []
    for each in cells:
        cell, reads = each.score.cell, each.reads
        votes = NO_INK_READ if reads.votes is None else render_votes(reads.votes).replace("|", " ")
        for found in _found(each, InkUse.RANK):
            gave = [source for source in found.given if isinstance(source, ModelRun)]
            if found.value != each.score.value and {run.reader for run in gave} == set(Reader):
                times = f"{len(gave)} of {len(reads.models)}"
                wrong = (each.score.value, found.value, times, votes, cell.seen)
                rows.append((_cell(cell), each.score.half, *wrong))
    misled = len({name for name, *_ in rows})
    header = ("Cell", "Half", "Proven", "Wrong", "Reads that gave it", "Classifier's votes", "OCR")
    return _text(
        "## The same wrong value from every model",
        f"In {misled} of the {len(cells)} cells of both halves every model gave one same wrong"
        " value, in one of its reads or more, with no digit left open. The classifier's votes stand"
        " glyph by glyph.",
        *([markdown_table(header, rows)] if rows else []),
    )


def _left_open(
    cells: Sequence[ReadCell],
    scored: Sequence[ReadCell],
    batch: Sequence[Decided | NoCandidate],
    pick: Thresholds,
) -> str:
    differ = {
        reader: sum(
            len({text for run, text in each.reads.models.items() if run.reader is reader}) > 1
            for each in cells
        )
        for reader in Reader
    }
    rule = {
        "the rule, from every read": scored,
        "the rule, from the first read of each model": [_first_reads(each) for each in scored],
    }
    lacking = []
    for ink in InkUse:
        halves = [[each.holds(_found(each, ink)) for each in _half(cells, half)] for half in Half]
        lacking.append((f"`{ink}`", *(f"{own.count(False)} of {len(own)}" for own in halves)))
    failing = [
        f"- {_cell(own.cell)}, with {own.value}: {', '.join(names)}."
        for own in batch
        if isinstance(own, Decided) and (names := failing_blocks(own))
    ]
    return _text(
        "## What the design left open",
        "### The third reader and the number of reads",
        f"The readers are {_coded(MODELS.values())}, and each reads every cell {len(RUNS)} times."
        " This table counts the cells of both halves where the reads of a model differ.",
        markdown_table(
            ("Model", "Cells"), [(MODELS[reader], own) for reader, own in differ.items()]
        ),
        "This table scores the rule on the second half at the picked thresholds, from every read"
        " and from the first read of each model alone.",
        markdown_table(
            ("", *_MARKS),
            [
                (name, *_marks(own, [_rule_answer(each, pick) for each in own]))
                for name, own in rule.items()
            ],
        ),
        "### What leaves a digit open",
        "A model's own mark does, and so does the classifier where the setting lets it. This table"
        " counts the cells with no proven value among their candidates, at each setting of the"
        " classifier.",
        markdown_table(("Classifier", *_HALVES), lacking),
        "### A sum that fails with every candidate",
        "The rule writes no acknowledgment, so a `BLOCK` sum that fails with a cell's value holds"
        f" its edition. In the first batch such sums read {len(failing)} cells.",
        *(["\n".join(failing)] if failing else []),
    )


def _first_reads(each: ReadCell) -> ReadCell:
    models = {run: text for run, text in each.reads.models.items() if run.run == RUNS[0]}
    return replace(each, reads=replace(each.reads, models=models))


def _signed(cells: Sequence[ReadCell], signed: Sequence[CellReading], pick: Thresholds) -> str:
    again = [(each, own) for each in cells for own in signed if record_reads(own, each.score.cell)]
    differ = []
    for each, own in again:
        cell, decision = each.score.cell, score_decision(each, pick)
        his = number_in(own.reading or "", column_of(cell.name))
        if not isinstance(decision, Decided):
            differ.append((_cell(cell), own.reading, "none", "no candidate"))
        elif decision.value != his:
            differ.append((_cell(cell), own.reading, decision.value, f"`{decision.grade}`"))
    return _text(
        "### The cells the owner signed",
        f"The owner signed {len(signed)} cells. The panel read {len(again)} of them again, the ones"
        f" among the scored cells, and not the other {len(signed) - len(again)}. The rule, with no"
        f" sum, gives {len(differ)} of the {len(again)} another value than his, or none. A"
        " difference changes nothing in the release.",
        *([markdown_table(("Cell", "His reading", "The rule", "Grade"), differ)] if differ else []),
    )


def _first_batch(
    batch: Sequence[Decided | NoCandidate], records: RepoRecords, uncertain: _Graded
) -> str:
    files = {(own.cell.name.doc_sha256, _table_of(own.cell.name)) for own in batch}
    asked = dict.fromkeys(
        found.group("day", "question", "answer")
        for own in owner_readings(records)
        if (own.doc_sha256, own.table) in files and (found := _ASKED.search(own.reason))
    )
    held = {_edition(own) for own in batch if isinstance(own, Decided) and failing_blocks(own)}
    said = [
        f'The owner left them blank. On {day} he was asked "{question}" and answered "{answer}".'
        for day, question, answer in asked
    ]
    pairs = Counter(
        pair for own in batch if isinstance(own, Decided) and (pair := _pair_between(own))
    )
    for pair, cells in pairs.items():
        alike = [own for own in uncertain if _pair_between(own[1]) == pair]
        said.append(
            f"In {cells} of these cells the only two candidates differ in one digit,"
            f" {' or '.join(pair)}. The same is true of {len(alike)} uncertain cells of the second"
            f" half, and the value is right in {_right(alike)} of them."
        )
    for own in batch:
        said.append(f"### {_cell(own.cell)}")
        if not isinstance(own, Decided):
            said.append("No read gives a value, so the cell stays blank.")
            continue
        said.append(write_reason(own))
        if failing := failing_blocks(own):
            said.append(
                "A `BLOCK` sum that fails with the value holds the edition at its earlier rows:"
                f" {', '.join(failing)}."
            )
        elif _edition(own) in held:
            said.append(
                "No `BLOCK` sum fails with the value. One fails with another cell of its edition,"
                " so this value is not published."
            )
        else:
            said.append(
                "No `BLOCK` sum fails with the value. With his yes a release would publish"
                f" {own.value}, graded `{own.grade}`."
            )
    return _text(
        "## The first batch",
        f"The rule decides {len(batch)} cells first, with their sums and at the picked thresholds."
        " Each was blank when the batch was drawn, in an edition that passes its gate.",
        *said,
    )


def _pair_between(own: Decided) -> str | None:
    """Return the two digits that a cell turns on, as `PAIRS` writes a pair, or None.

    A cell turns on two digits when it has two candidates and they print alike but for one digit.
    """
    printed = [f"{each.candidate.value:f}" for each in own.ranked]
    if len(printed) != 2 or len(printed[0]) != len(printed[1]):
        return None
    apart = ["".join(sorted(each)) for each in zip(*printed, strict=True) if len(set(each)) > 1]
    return apart[0] if len(apart) == 1 and apart[0].isdigit() else None


def _edition(own: Decided | NoCandidate) -> tuple[Sha256, str]:
    """Name the edition whose gate holds a cell by its file and its table's dataset."""
    return own.cell.name.doc_sha256, entry(_table_of(own.cell.name)).dataset


def _clauses(rewritten: Sequence[Rewritten]) -> str:
    shown = []
    for own in rewritten:
        shown.append(f"### {own.name}")
        shown += ["As it stood:", _quoted(own.before)] if own.before else [_NOT_BEFORE]
        shown += ["As it stands:", _quoted(own.after)] if own.after else ["It no longer stands."]
    return _text(
        "## The clauses that this piece rewrote",
        f"Section {SECTION} of the design states the rule. Building it settled what the section had"
        " left to a plan. A yes to the rule is a yes to each clause as it stands here.",
        *shown,
    )


def _quoted(text: str) -> str:
    return "\n".join(f"> {line}".rstrip() for line in text.splitlines())


def _table_of(name: CellName) -> str:
    return name.table.partition("|")[0]


def _cell(cell: PanelCell) -> str:
    name = cell.name
    row = f"{name.table}, {name.row_key}, {name.column}".replace("|", ", ")
    return f"{row}, page {cell.page} of {name.doc_sha256[:8]}"


def _coded(names: Iterable[str]) -> str:
    return listed([f"`{name}`" for name in names])


def _text(*parts: str) -> str:
    return "\n\n".join(parts)


def markdown_table(header: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    """Return a table of a page in Markdown, a line for each of `rows` under its header."""
    text = [f"| {' | '.join(str(each) for each in line)} |" for line in (header, *rows)]
    return "\n".join((text[0], f"|{'---|' * len(header)}", *text[1:]))
