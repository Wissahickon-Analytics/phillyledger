import json
from dataclasses import replace
from hashlib import sha256
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st
from packages.datadesk.tests.core.fixtures.textract import TITLE, Read, response

from checkedtables.kinds import SourceKind
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.words import Word, WordSource
from datadesk.core.ocr import (
    OCR_CONFIG,
    OcrPage,
    ocr_envelope,
    ocr_pages,
    textract_to_document,
)
from datadesk.core.records import EditionRecords, Renderer, TablePages, Turn, WordSourcePlan

SHA = Sha256("dd05f1236aeb94dd0abd5eec080efee193daf95b175103213da8c1b73ca51d7b")
OTHER = Sha256("b" * 64)
PAGE = OcrPage(SHA, 34, Turn.QUARTER, OCR_CONFIG)
NEXT = replace(PAGE, number=35)
RESPONSE = response(TITLE)
SCAN = WordSourcePlan("ws", SHA, (), SourceKind.OCR, "a scan")
P1 = TablePages("tp", SHA, "qcmr_positions", 34, 35, Turn.QUARTER, "a scan")


def envelope(page: OcrPage = PAGE, data: bytes = RESPONSE) -> bytes:
    return ocr_envelope(page, 792.0, 612.0, 90, data)


def edited(data: bytes, **changes: Any) -> bytes:
    return json.dumps({**json.loads(data), **changes}).encode()


def test_a_word_s_box_text_and_confidence_come_from_its_word_block() -> None:
    (page,) = textract_to_document(SHA, [(PAGE, envelope())]).pages
    assert (page.number, page.width, page.height, page.rotation) == (34, 792.0, 612.0, 90)
    assert page.source == WordSource(SourceKind.OCR, f"{OCR_CONFIG};turn=90;words=1")
    assert page.rules == ()
    assert page.words[0] == Word(
        WordRef(SHA, 34, 0),
        "TABLE",
        Box(0.468 * 792.0, 0.069 * 612.0, (0.468 + 0.05) * 792.0, (0.069 + 0.012) * 612.0),
        None,
        None,
        99.6,
    )
    assert [(w.ref.index, w.text, w.confidence) for w in page.words] == [
        (0, "TABLE", 99.6),
        (1, "P-1", 98.25),
        (2, "1,184", 91.5),
    ]


def test_two_envelopes_swapped_under_each_other_s_keys_are_refused() -> None:
    first, second = envelope(PAGE), envelope(NEXT)
    assert [p.number for p in textract_to_document(SHA, [(NEXT, second), (PAGE, first)]).pages] == [
        34,
        35,
    ]
    with pytest.raises(ValueError, match="the envelope's page is 35, not 34"):
        textract_to_document(SHA, [(PAGE, second), (NEXT, first)])


@pytest.mark.parametrize(
    ("made_for", "field"),
    [
        pytest.param(replace(PAGE, doc_sha256=OTHER), "doc_sha256", id="another_file"),
        pytest.param(replace(PAGE, config=f"{OCR_CONFIG};v2"), "config", id="another_config"),
        pytest.param(replace(PAGE, turn=Turn.NONE), "turn", id="another_turn"),
    ],
)
def test_an_envelope_its_page_does_not_name_is_refused(made_for: OcrPage, field: str) -> None:
    with pytest.raises(ValueError, match=f"the envelope's {field} is"):
        textract_to_document(SHA, [(PAGE, envelope(made_for))])


def test_a_response_whose_sha256_is_not_the_envelope_s_is_refused() -> None:
    held = json.loads(envelope())
    changed = edited(envelope(), response=held["response"].replace("1,184", "1,134"))
    with pytest.raises(ValueError, match="sha256 is not the envelope's"):
        textract_to_document(SHA, [(PAGE, changed)])


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"format": 2}, id="another_format"),
        pytest.param({"page": True}, id="a_page_of_true"),
        pytest.param({"turn": 90.0}, id="a_turn_that_is_a_float"),
        pytest.param({"width": "792"}, id="a_width_that_is_text"),
        pytest.param({"rotation": None}, id="no_rotation"),
        pytest.param({"extra": 1}, id="a_key_it_does_not_hold"),
        pytest.param({"response": "[]"}, id="a_response_of_no_blocks"),
    ],
)
def test_an_envelope_of_another_form_is_refused(changes: dict[str, Any]) -> None:
    data = edited(envelope(), **changes)
    if "response" in changes:
        data = edited(data, response_sha256=sha256(changes["response"].encode()).hexdigest())
    with pytest.raises(ValueError):
        textract_to_document(SHA, [(PAGE, data)])


def test_an_envelope_with_a_key_missing_is_refused() -> None:
    held = json.loads(envelope())
    del held["rotation"]
    with pytest.raises(ValueError, match="holds the keys"):
        textract_to_document(SHA, [(PAGE, json.dumps(held).encode())])


def test_one_response_to_one_page_gives_one_envelope_in_ascii_with_sorted_keys() -> None:
    data = envelope(data=response([("Café", 99.0, (0.1, 0.1, 0.1, 0.1))]))
    assert data == envelope(data=response([("Café", 99.0, (0.1, 0.1, 0.1, 0.1))]))
    assert data.isascii()
    held = json.loads(data)
    assert list(held) == sorted(held)
    assert held["response_sha256"] == sha256(held["response"].encode()).hexdigest()
    assert (held["doc_sha256"], held["page"], held["turn"], held["config"]) == (
        SHA,
        34,
        90,
        OCR_CONFIG,
    )
    (page,) = textract_to_document(SHA, [(PAGE, data)]).pages
    assert page.words[0].text == "Café"


@pytest.mark.parametrize(
    ("width", "data"),
    [
        pytest.param(float("nan"), RESPONSE, id="a_nan_width"),
        pytest.param(792.0, b"\xff\xfe", id="a_response_that_is_not_utf8"),
    ],
)
def test_an_envelope_that_cannot_hold_its_values_is_not_written(width: float, data: bytes) -> None:
    with pytest.raises(ValueError):
        ocr_envelope(PAGE, width, 612.0, 90, data)


def test_an_envelope_s_key_names_its_file_and_page_and_hashes_the_config_and_the_turn() -> None:
    digest = sha256(f'["{OCR_CONFIG}",90]'.encode()).hexdigest()
    assert PAGE.key == f"ocr/{SHA}/34/{digest}.json"
    others = (
        replace(PAGE, config=f"{OCR_CONFIG};v2"),
        replace(PAGE, turn=Turn.NONE),
        NEXT,
        replace(PAGE, doc_sha256=OTHER),
    )
    assert len({PAGE.key, *(other.key for other in others)}) == 5


def test_the_ocr_pages_of_a_scan_are_the_pages_its_table_pages_records_declare() -> None:
    assert ocr_pages(EditionRecords((SCAN,), (P1,))) == (PAGE, NEXT)
    cash = replace(P1, id="tp2", table="qcmr_cash", first=36, last=36, turn=Turn.NONE)
    assert ocr_pages(EditionRecords((SCAN,), (P1, cash))) == (
        PAGE,
        NEXT,
        OcrPage(SHA, 36, Turn.NONE, OCR_CONFIG),
    )


def test_a_page_with_a_turn_of_its_own_is_one_ocr_page_at_that_turn() -> None:
    turned = replace(P1, other_turns=((35, Turn.HALF),))
    cash = replace(P1, id="tp2", table="qcmr_cash", first=35, last=35, turn=Turn.HALF)
    upside_down = replace(NEXT, turn=Turn.HALF)
    assert ocr_pages(EditionRecords((SCAN,), (turned,))) == (PAGE, upside_down)
    assert ocr_pages(EditionRecords((SCAN,), (turned, cash))) == (PAGE, upside_down)


def test_a_table_on_more_than_one_run_has_no_ocr_page_between_its_runs() -> None:
    summary = replace(P1, first=22, last=36, pages=(22, 24, 36))
    schedules = replace(P1, id="tp2", table="qcmr_cash", first=23, last=37, pages=(23, 25, 37))
    found = ocr_pages(EditionRecords((SCAN,), (summary, schedules)))
    assert [page.number for page in found] == [22, 23, 24, 25, 36, 37]
    assert [page.number for page in ocr_pages(EditionRecords((SCAN,), (summary,)))] == [22, 24, 36]


def test_a_page_that_pymupdf_drew_has_an_envelope_key_of_its_own() -> None:
    drawn = replace(P1, turn=Turn.NONE, render=Renderer.PYMUPDF)
    page, _ = ocr_pages(EditionRecords((SCAN,), (drawn,)))
    config = "textract:AnalyzeDocument;FeatureTypes=TABLES;image=png;dpi=300;render=pymupdf"
    assert page == OcrPage(SHA, 34, Turn.NONE, config)
    digest = sha256(f'["{config}",0]'.encode()).hexdigest()
    assert page.key == f"ocr/{SHA}/34/{digest}.json"
    (asked, _) = ocr_pages(EditionRecords((SCAN,), (replace(drawn, render=Renderer.PDFIUM),)))
    assert asked == OcrPage(SHA, 34, Turn.NONE, OCR_CONFIG)


@pytest.mark.parametrize(
    "records",
    [
        pytest.param(EditionRecords((), (P1,)), id="no_word_source"),
        pytest.param(EditionRecords((SCAN,), ()), id="no_table_pages"),
        pytest.param(EditionRecords((replace(SCAN, pages=(34,)),), (P1,)), id="named_pages"),
        pytest.param(
            EditionRecords((replace(SCAN, source=SourceKind.TEXT_LAYER),), (P1,)), id="text_layer"
        ),
    ],
)
def test_a_file_that_is_not_a_scan_has_no_ocr_page(records: EditionRecords) -> None:
    assert ocr_pages(records) == ()


fractions = st.floats(0, 0.5)
reads = st.lists(
    st.tuples(
        st.text(min_size=1),
        st.floats(0, 100),
        st.tuples(fractions, fractions, fractions, fractions),
    ),
    max_size=6,
)


@given(reads, st.floats(1, 2000), st.floats(1, 2000))
def test_each_word_block_gives_one_word_in_page_points(
    words: list[Read], width: float, height: float
) -> None:
    data = ocr_envelope(PAGE, width, height, 90, response(words))
    (page,) = textract_to_document(SHA, [(PAGE, data)]).pages
    assert [(w.text, w.confidence) for w in page.words] == [(t, c) for t, c, _ in words]
    for word, (_, _, (left, top, across, down)) in zip(page.words, words, strict=True):
        assert word.box == Box(
            left * width, top * height, (left + across) * width, (top + down) * height
        )
