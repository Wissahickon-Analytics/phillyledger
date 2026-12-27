"""What the panel asks its readers, and what they answer (docs/plans/panel-readings.md).

A batch is 19 images of cells under numbers, so a reader is told no table, no row and no report.
A reader answers one line for each number, and its log must show no other file, no tool but the
one that opens an image and no folder but the batch's own, so an answer to another batch, run or
prompt is no answer to this one. No function here takes a value that a sum proves or a check gives.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from hashlib import sha256
from json import loads
from re import compile
from types import MappingProxyType
from typing import Any

from checkedtables.refs import Box, Sha256
from checkedtables.table import RowKey

BATCH_SIZE = 19
RUNS = (1, 2)
PROMPT = "prompt.md"
ANSWER_HEADER = "number\tread"
MOST_OPEN = 3

_MARKS = "0123456789,.()-"
_GLYPH = compile(r"\[(?P<few>[0-9,.()-]+)\]|(?P<any>\?)|(?P<one>[0-9,.()-])")


class Reader(StrEnum):
    """A model that reads the panel's cells, by the name of its read file."""

    ASTRA = "astra"
    SOL = "sol"
    OPUS = "opus"


MODELS = MappingProxyType(
    {
        Reader.ASTRA: "gpt-6.3-astra",
        Reader.SOL: "gpt-6.2-sol",
        Reader.OPUS: "claude-opus-5-6",
    }
)
_ANSWERED_BY = MappingProxyType({(Reader.OPUS, 1, 52): "claude-opus-5-5"})


def model_of(reader: Reader, run: int, batch: int) -> str:
    """Return the model whose answer to one call the panel takes.

    It is the reader's own of `MODELS` for every call but one. A safeguard of Opus 5.6 stopped its
    first run of batch 52 twice, the second time Claude Code gave the call to Opus 5.5, and the
    owner took that answer (decision 56).
    """
    return _ANSWERED_BY.get((reader, run, batch), MODELS[reader])


@dataclass(frozen=True, slots=True, order=True)
class CellName:
    """Which printed cell a read is of: a file, one of its tables, a row and a column.

    `table` is the table's id as `TableId` prints it, and `row_key` the row's as `RowKey` does.
    """

    doc_sha256: Sha256
    table: str
    row_key: str
    column: str

    def __post_init__(self) -> None:
        """Refuse a row key that no `RowKey` prints, and a table or a column with no name."""
        RowKey.parse(self.row_key)
        if not self.table or not self.column:
            raise ValueError(f"a cell of {self.doc_sha256[:8]} names no table or no column")

    @property
    def order(self) -> str:
        """The sha256 of the four parts joined by ``|``, which orders cells with no chance in it."""
        text = "|".join((self.doc_sha256, self.table, self.row_key, self.column))
        return sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class PanelCell:
    """A scanned cell that the panel reads.

    Attributes
    ----------
    name : CellName
        The cell.
    page : int
        Its 1-based page in the whole report.
    box : Box
        The part of the page that a reader is shown, in points in the page's upright frame. It is
        the box round the words OCR read in the cell, or the cell's lane (`scanned_cells`).
    seen : str
        What OCR read there, the words joined by one space, and empty where it read none.
    """

    name: CellName
    page: int
    box: Box
    seen: str


@dataclass(frozen=True, slots=True)
class Batch:
    """The cells of one call, in the order of their numbers. Every reader gets the same batches."""

    run: int
    number: int
    cells: tuple[PanelCell, ...]

    @property
    def name(self) -> str:
        """The batch's name, such as ``r1_b01``, which says nothing of its cells."""
        return batch_name(self.run, self.number)

    @property
    def images(self) -> tuple[str, ...]:
        """The file name of each cell's image, ``001.png`` for the first."""
        return tuple(f"{number}.png" for number in numbers(len(self.cells)))


def batch_name(run: int, number: int) -> str:
    """Return the name of a run's batch, such as ``r1_b01``, as the key and the logs give it."""
    return f"r{run}_b{number:02d}"


def batch_folder(run: int, number: int, prompt: bytes) -> str:
    """Return the folder name of a run's batch under one prompt, such as ``r1_b01_46f3b9a1``.

    It ends in the first eight hex digits of the prompt's sha256.
    """
    return f"{batch_name(run, number)}_{sha256(prompt).hexdigest()[:8]}"


def numbers(count: int) -> tuple[str, ...]:
    """Return the three-digit numbers of a batch of `count` cells, from ``001``."""
    return tuple(f"{number:03d}" for number in range(1, count + 1))


def plan_batches(cells: Sequence[PanelCell], run: int, first: int = 1) -> tuple[Batch, ...]:
    """Put the cells of one run in batches of `BATCH_SIZE`, the last one with what is left.

    The order is that of the sha256 of the run and the cell's `order`, joined by ``|``, so a
    cell sits beside other cells in each run, and the same cells always give the same batches.
    The batches are numbered from `first`.
    """

    def drawn(cell: PanelCell) -> str:
        return sha256(f"{run}|{cell.name.order}".encode()).hexdigest()

    ordered = sorted(cells, key=drawn)
    starts = range(0, len(ordered), BATCH_SIZE)
    return tuple(
        Batch(run, number, tuple(ordered[start : start + BATCH_SIZE]))
        for number, start in enumerate(starts, first)
    )


@dataclass(frozen=True, slots=True)
class Glyphs:
    """A read of a number, glyph by glyph from the left.

    Each member holds the characters that its glyph may be: one for a glyph that was read, the
    few that a reader wrote in brackets, or the ten digits for a ``?``.
    """

    options: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class BlankRead:
    """A read that says the cell prints no number."""


@dataclass(frozen=True, slots=True)
class NoValue:
    """A read that gives no value: other text, or more than three open glyphs."""

    text: str


def parse_read(text: str) -> Glyphs | BlankRead | NoValue:
    """Read what a reader wrote for one cell.

    A digit, a comma, a point, a parenthesis and a minus each stand for themselves. ``[68]`` is
    one glyph that is one of the characters in it, ``?`` is one glyph that is any digit, and
    ``blank`` is a cell with no number.
    """
    if text == "blank":
        return BlankRead()
    options: list[str] = []
    at = 0
    while at < len(text):
        found = _GLYPH.match(text, at)
        if found is None:
            return NoValue(text)
        few = found["few"] or found["one"] or _MARKS[:10]
        options.append("".join(mark for mark in _MARKS if mark in few))
        at = found.end()
    if not options or sum(len(each) > 1 for each in options) > MOST_OPEN:
        return NoValue(text)
    return Glyphs(tuple(options))


@dataclass(frozen=True, slots=True)
class PanelRead:
    """One read of one cell: what the reader wrote, verbatim, in one of its runs.

    Raises
    ------
    ValueError
        When the run is not one of `RUNS`, or the text is empty, holds a character that does
        not print or has a space at an end, so a read file holds no line that a reader could
        not have written on one.
    """

    cell: CellName
    run: int
    text: str

    def __post_init__(self) -> None:
        """Refuse a run the panel has not, and a text that is no one line of print."""
        if self.run not in RUNS:
            raise ValueError(f"the run {self.run} is none of {RUNS}")
        if not self.text or not self.text.isprintable() or self.text != self.text.strip():
            raise ValueError(f"the read {self.text!r} is no text of a reader")


@dataclass(frozen=True, slots=True)
class Call:
    """One call of one reader that `collect` took: a line of ``runs.tsv``.

    `model` is the id that the call's own log gives, `read_on` the day the log was written, and
    `prompt_sha256` the sha of the prompt that the batch folder holds.
    """

    reader: Reader
    run: int
    model: str
    batch: int
    read_on: date
    prompt_sha256: Sha256


@dataclass(frozen=True, slots=True)
class CallRefused:
    """A call whose log or answer breaks a rule of form, so it is made again.

    `why` never says what the reader read, since no call is refused for that.
    """

    why: str


@dataclass(frozen=True, slots=True)
class Answer:
    """What a reader answered, as its log holds it, before `parse_answer` reads it."""

    text: str


@dataclass(frozen=True, slots=True)
class CodexAnswer:
    """What an OpenAI reader answered, and the thread that names its session file."""

    text: str
    thread: str


@dataclass(frozen=True, slots=True)
class CodexSession:
    """What a Codex session file says of its turns: the models that took them, and the folders."""

    models: frozenset[str]
    folders: frozenset[str]


def parse_answer(answer: str, count: int) -> tuple[str, ...] | CallRefused:
    """Return the text a reader wrote for each number of its batch, in order.

    The answer is `ANSWER_HEADER` and one line for each number from ``001``, a tab between the
    number and its read, and nothing else.
    """
    header, *lines = answer.strip("\n").split("\n")
    if header != ANSWER_HEADER:
        return CallRefused("the answer does not open with its header line")
    fields = [line.split("\t") for line in lines]
    if any(len(line) != 2 or not line[1].strip() or not line[1].isprintable() for line in fields):
        return CallRefused("a line of the answer is not a number, a tab and a read")
    if tuple(number for number, _ in fields) != numbers(count):
        return CallRefused(f"the numbers of the answer are not 001 to {count:03d} in order")
    return tuple(read.strip() for _, read in fields)


def codex_answer(log: str) -> CodexAnswer | CallRefused:
    """Return the last message of a ``codex exec --json`` log whose reader used no tool.

    The images are attached, so a reader needs no tool, and no Codex log names the file that a
    tool opened. So an item that is not a message or a thought refuses the call.
    """
    events = _events(log)
    if isinstance(events, CallRefused):
        return events
    items = [event["item"] for event in events if event.get("type") == "item.completed"]
    used = {event["item"].get("type") for event in events if "item" in event}
    if tools := sorted(map(str, used - {"agent_message", "reasoning"})):
        return CallRefused(f"the log shows the items {', '.join(tools)}")
    kinds = [event.get("type") for event in events]
    if "turn.completed" not in kinds or "turn.failed" in kinds:
        return CallRefused("the log shows no turn that completed")
    threads = [event["thread_id"] for event in events if event.get("type") == "thread.started"]
    said = [item["text"] for item in items if item.get("type") == "agent_message"]
    if len(threads) != 1 or not said:
        return CallRefused("the log names no one thread, or holds no message")
    return CodexAnswer(said[-1], threads[0])


def codex_session(session: str) -> CodexSession | CallRefused:
    """Return the model and the working folder that a Codex session file names for each turn."""
    events = _events(session)
    if isinstance(events, CallRefused):
        return events
    turns = [event["payload"] for event in events if event.get("type") == "turn_context"]
    return CodexSession(
        frozenset(str(turn.get("model")) for turn in turns),
        frozenset(str(turn.get("cwd")) for turn in turns),
    )


def claude_answer(log: str, folder: str, images: Sequence[str], model: str) -> Answer | CallRefused:
    """Return the result of a ``claude -p --output-format stream-json`` log of one batch.

    `folder` is the batch folder's absolute path, `images` the names of the images in it and `model`
    the one that `model_of` gives the call. The call is refused when the log ran in another folder,
    or when it shows a tool other than ``Read``, a file outside the folder, an opened file that is
    neither an image of the batch nor the prompt, an image that never opened, or a result that is
    an error. A number past the last image opens nothing, so it refuses no call. A call is refused
    too unless Opus's own of `MODELS` took part, `model` wrote the last message and no other model
    took part.
    """
    events = _events(log)
    if isinstance(events, CallRefused):
        return events
    if {event.get("cwd") for event in events if event.get("subtype") == "init"} != {folder}:
        return CallRefused("the log is of a call in another folder")
    messages = [event["message"] for event in events if event.get("type") == "assistant"]
    models = [str(message.get("model")) for message in messages]
    if set(models) != {MODELS[Reader.OPUS], model} or models[-1] != model:
        named = ", ".join(sorted(set(models))) or "none"
        return CallRefused(f"the log names the models {named}")
    blocks = [block for message in messages for block in message["content"]]
    uses = [block for block in blocks if block.get("type") == "tool_use"]
    if tools := sorted({use["name"] for use in uses} - {"Read"}):
        return CallRefused(f"the log shows the tools {', '.join(tools)}")
    asked = {use["id"]: str(use["input"].get("file_path")).rpartition("/") for use in uses}
    if any(place != folder for place, _, _ in asked.values()):
        return CallRefused("the log shows a file outside the batch folder")
    results = [
        block
        for event in events
        if event.get("type") == "user" and isinstance(event["message"]["content"], list)
        for block in event["message"]["content"]
        if block.get("type") == "tool_result"
    ]
    opened = {asked[block["tool_use_id"]][2] for block in results if not block.get("is_error")}
    if other := sorted(opened - {PROMPT, *images}):
        return CallRefused(f"the log shows the opening of {', '.join(other)}")
    if missed := sorted(set(images) - opened):
        return CallRefused(f"the log shows no opening of {', '.join(missed)}")
    ends = [event for event in events if event.get("type") == "result"]
    if len(ends) != 1 or ends[0].get("is_error") is not False:
        return CallRefused("the log ends with no one result, or with an error")
    return Answer(ends[0]["result"])


def _events(log: str) -> list[dict[str, Any]] | CallRefused:
    """Read a log of one JSON object on each line."""
    try:
        events = [loads(line) for line in log.splitlines() if line.strip()]
    except ValueError:
        return CallRefused("the log is not one JSON object on each line")
    if not events or not all(isinstance(event, dict) for event in events):
        return CallRefused("the log holds no JSON object, or something else beside one")
    return events
