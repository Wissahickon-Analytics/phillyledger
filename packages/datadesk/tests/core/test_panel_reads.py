import json
from collections.abc import Sequence
from hashlib import sha256
from typing import Any

import pytest

from checkedtables.refs import Box, Sha256
from datadesk.core.panel.reads import (
    ANSWER_HEADER,
    MODELS,
    RUNS,
    Answer,
    BlankRead,
    CallRefused,
    CellName,
    CodexAnswer,
    CodexSession,
    Glyphs,
    NoValue,
    PanelCell,
    Reader,
    batch_folder,
    claude_answer,
    codex_answer,
    codex_session,
    model_of,
    parse_answer,
    parse_read,
    plan_batches,
)

SHA = Sha256("a" * 64)
FOLDER = "/tmp/panel/r1_b01"
IMAGES = ("001.png", "002.png")
OPUS = "claude-opus-5-6"
STAND_IN = "claude-opus-5-5"
READS = f"{ANSWER_HEADER}\n001\t11.8\n002\tblank"
ALL = "0123456789"


def cell(number: int) -> PanelCell:
    name = CellName(SHA, "o2", f"dept=d{number}", "m04")
    return PanelCell(name, 1, Box(0, 0, 1, 1), "1")


@pytest.mark.parametrize(
    ("text", "options"),
    [
        ("11.[68]", ("1", "1", ".", "68")),
        ("11.[86]", ("1", "1", ".", "68")),
        ("(1,234)", ("(", "1", ",", "2", "3", "4", ")")),
        ("-5", ("-", "5")),
        ("?0", (ALL, "0")),
        ("??[35]", (ALL, ALL, "35")),
        ("1[.,]5", ("1", ",.", "5")),
        ("[8]", ("8",)),
    ],
)
def test_a_read_is_the_characters_each_glyph_may_be(text: str, options: tuple[str, ...]) -> None:
    assert parse_read(text) == Glyphs(options)


def test_blank_is_a_read_of_no_number() -> None:
    assert parse_read("blank") == BlankRead()


@pytest.mark.parametrize(
    "text", ["????", "[12][34][56][78]", "Blank", "1 2", "$5", "[]", "[6", "٣"]
)
def test_other_text_and_more_than_three_open_glyphs_give_no_value(text: str) -> None:
    assert parse_read(text) == NoValue(text)


def test_a_batch_holds_19_cells_in_the_order_of_the_run_and_the_cell() -> None:
    cells = [cell(number) for number in range(40)]
    first, second = plan_batches(cells, 1), plan_batches(cells, 2)
    assert [len(batch.cells) for batch in first] == [19, 19, 2]
    assert [batch.name for batch in first] == ["r1_b01", "r1_b02", "r1_b03"]
    assert plan_batches(cells[::-1], 1) == first
    later = plan_batches(cells, 1, first=33)
    assert [batch.name for batch in later] == ["r1_b33", "r1_b34", "r1_b35"]
    assert [batch.cells for batch in later] == [batch.cells for batch in first]
    order = [each.name for batch in first for each in batch.cells]
    assert order != [each.name for batch in second for each in batch.cells]
    keys = [
        sha256(f"1|{sha256(f'{SHA}|o2|{name.row_key}|m04'.encode()).hexdigest()}".encode())
        for name in order
    ]
    assert [key.hexdigest() for key in keys] == sorted(key.hexdigest() for key in keys)


def test_a_batch_folder_is_named_for_its_call_and_its_prompt() -> None:
    assert batch_folder(1, 33, b"Read each image.\n") == "r1_b33_34d4d104"
    assert batch_folder(1, 33, b"Read them again.\n") == "r1_b33_86fe77b6"


def test_an_answer_gives_the_read_of_each_number_in_order() -> None:
    assert parse_answer(f"{READS}\n", 2) == ("11.8", "blank")


@pytest.mark.parametrize(
    "answer",
    [
        "001\t11.8\n002\tblank",
        f"{ANSWER_HEADER}\n001\t11.8",
        f"{ANSWER_HEADER}\n001\t11.8\n001\tblank",
        f"{ANSWER_HEADER}\n002\t11.8\n001\tblank",
        f"{ANSWER_HEADER}\n001\t11.8\n002\t",
        f"{ANSWER_HEADER}\n001\t11.8\n002\tblank\tunsure",
        f"{READS}\n003\t5",
        f"{ANSWER_HEADER}\n001\t11\x078\n002\tblank",
        f"{READS}\nThe second is faint.",
        "",
    ],
)
def test_an_answer_of_another_form_is_refused(answer: str) -> None:
    assert isinstance(parse_answer(answer, 2), CallRefused)


def log(*events: dict[str, Any]) -> str:
    return "".join(f"{json.dumps(event)}\n" for event in events)


def codex_log(*items: dict[str, Any], end: str = "turn.completed") -> str:
    said = [{"type": "item.completed", "item": item} for item in items]
    return log({"type": "thread.started", "thread_id": "t1"}, *said, {"type": end})


def message(text: str) -> dict[str, Any]:
    return {"type": "agent_message", "text": text}


def use(number: int, name: str, path: str) -> dict[str, Any]:
    return {"type": "tool_use", "id": f"u{number}", "name": name, "input": {"file_path": path}}


def claude_log(
    uses: Sequence[dict[str, Any]],
    *,
    model: str = OPUS,
    ended_by: str | None = None,
    failed: Sequence[str] = (),
    is_error: bool = False,
    cwd: str = FOLDER,
) -> str:
    results = [
        {"type": "tool_result", "tool_use_id": each["id"], "is_error": each["id"] in failed}
        for each in uses
    ]
    return log(
        {"type": "system", "subtype": "init", "model": model, "cwd": cwd},
        {"type": "assistant", "message": {"model": model, "content": list(uses)}},
        {"type": "user", "message": {"content": results}},
        {
            "type": "assistant",
            "message": {"model": ended_by or model, "content": [message(READS)]},
        },
        {"type": "result", "is_error": is_error, "result": READS},
    )


def opened(*paths: str) -> list[dict[str, Any]]:
    return [use(number, "Read", path) for number, path in enumerate(paths)]


BOTH = [f"{FOLDER}/{name}" for name in IMAGES]


def test_a_run_whose_log_shows_another_file_or_a_tool_is_refused() -> None:
    def answer(text: str) -> Answer | CallRefused:
        return claude_answer(text, FOLDER, IMAGES, OPUS)

    assert answer(claude_log(opened(*BOTH))) == Answer(READS)
    assert answer(claude_log(opened(*BOTH, f"{FOLDER}/prompt.md"))) == Answer(READS)
    past = opened(*BOTH, f"{FOLDER}/003.png")
    assert answer(claude_log(past, failed=["u2"])) == Answer(READS)
    refused = [
        claude_log(opened(*BOTH, "/tmp/panel/key.tsv")),
        claude_log(opened(*BOTH, FOLDER)),
        claude_log(opened(*BOTH, f"{FOLDER}/../r1_b02/001.png")),
        claude_log(opened(*BOTH, "score_cells.tsv")),
        claude_log(opened(*BOTH, f"{FOLDER}/score_cells.tsv")),
        claude_log(opened(*BOTH), cwd="/tmp/panel/r2_b01"),
        claude_log(opened(*BOTH)).partition("\n")[2],
        claude_log([*opened(*BOTH), use(9, "Bash", BOTH[0])]),
        claude_log(opened(BOTH[0])),
        claude_log(opened(*BOTH), failed=["u1"]),
        claude_log(opened(*BOTH), model="claude-sonnet-5"),
        claude_log(opened(*BOTH), ended_by=STAND_IN),
        claude_log(opened(*BOTH), is_error=True),
        "no json",
        "",
    ]
    assert [each for each in refused if not isinstance(answer(each), CallRefused)] == []

    thought = {"type": "reasoning", "text": "a 6 or an 8"}
    assert codex_answer(codex_log(thought, message("wait"), message(READS))) == (
        CodexAnswer(READS, "t1")
    )
    command = {"type": "command_execution", "command": "ls .."}
    refused = [
        codex_log(command, message(READS)),
        codex_log({"type": "mcp_tool_call"}, message(READS)),
        codex_log(message(READS), end="turn.failed"),
        codex_log(),
        log({"type": "item.started", "item": command}) + codex_log(message(READS)),
        "no json",
        "",
    ]
    assert [each for each in refused if not isinstance(codex_answer(each), CallRefused)] == []


def test_the_session_file_names_the_model_and_the_folder_of_each_turn() -> None:
    turn = {"type": "turn_context", "payload": {"model": "gpt-6.3-astra", "cwd": FOLDER}}
    other = {"type": "turn_context", "payload": {"model": "gpt-6.2-sol", "cwd": "/tmp"}}
    assert codex_session(log({"type": "session_meta"}, turn, turn)) == CodexSession(
        frozenset({"gpt-6.3-astra"}), frozenset({FOLDER})
    )
    assert codex_session(log(turn, other)) == CodexSession(
        frozenset({"gpt-6.3-astra", "gpt-6.2-sol"}), frozenset({FOLDER, "/tmp"})
    )


def test_one_call_alone_is_answered_by_another_model() -> None:
    asked = {(reader, run, batch) for reader in Reader for run in RUNS for batch in range(1, 200)}
    others = {call: model_of(*call) for call in asked if model_of(*call) != MODELS[call[0]]}
    assert others == {(Reader.OPUS, 1, 52): STAND_IN}


def test_an_answer_of_the_stand_in_is_taken_only_after_opus_had_the_call() -> None:
    def answer(text: str) -> Answer | CallRefused:
        return claude_answer(text, FOLDER, IMAGES, STAND_IN)

    assert answer(claude_log(opened(*BOTH), ended_by=STAND_IN)) == Answer(READS)
    refused = [
        claude_log(opened(*BOTH)),
        claude_log(opened(*BOTH), model=STAND_IN),
        claude_log(opened(*BOTH), model=STAND_IN, ended_by=OPUS),
        claude_log(opened(*BOTH), ended_by="claude-sonnet-5"),
    ]
    assert [each for each in refused if not isinstance(answer(each), CallRefused)] == []
