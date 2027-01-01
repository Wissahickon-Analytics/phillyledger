import json
from base64 import b64encode
from pathlib import Path
from typing import Any

import pytest
from botocore.awsrequest import AWSPreparedRequest, AWSResponse
from botocore.exceptions import EndpointConnectionError
from packages.datadesk.tests.shell.fakes import Body, DictCache, DictStore
from packages.datadesk.tests.shell.test_run_ocr import SAVED_FIRST, SCAN, SHA

from datadesk.core.fetch import pdf_key
from datadesk.core.ocr import OCR_CONFIG
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.textract import TextractOcr, textract_ocr
from datadesk.shell.ports import Deps, EffectError
from datadesk.shell.run_ocr import run_ocr
from datadesk.shell.settings import TextractSettings

SETTINGS = TextractSettings("TEXTRACTKEYPLANTED", "textract-secret-PLANTED", "us-east-1")
PNG = b"\x89PNG\r\n\x1a\n page"
BODY = b'{ "DocumentMetadata":{"Pages":1},  "Blocks":[ ] }'
AMBIENT = {
    "AWS_PROFILE": "a-profile-that-does-not-exist",
    "AWS_ACCESS_KEY_ID": "AMBIENTKEYPLANTED",
    "AWS_SECRET_ACCESS_KEY": "ambient-secret",
    "AWS_DEFAULT_REGION": "eu-west-1",
    "AWS_REGION": "eu-west-1",
    "AWS_ENDPOINT_URL": "http://elsewhere.invalid",
    "AWS_ENDPOINT_URL_TEXTRACT": "http://textract.elsewhere.invalid",
    "AWS_USE_FIPS_ENDPOINT": "true",
}


def answer(ocr: TextractOcr, status: int, body: bytes) -> list[AWSPreparedRequest]:
    sent: list[AWSPreparedRequest] = []

    def send(request: AWSPreparedRequest, **_: Any) -> AWSResponse:
        sent.append(request)
        headers = {"Content-Type": "application/x-amz-json-1.1"}
        return AWSResponse(request.url, status, headers, Body(body))

    ocr.client.meta.events.register("before-send.textract", send)
    return sent


def header(request: AWSPreparedRequest, name: str) -> str:
    value = request.headers[name]
    return value.decode() if isinstance(value, bytes) else value


def test_analyze_asks_for_tables_on_the_png_and_returns_the_bytes_textract_sent() -> None:
    ocr = textract_ocr(SETTINGS)
    sent = answer(ocr, 200, BODY)
    assert ocr.analyze(PNG, OCR_CONFIG) == BODY
    (request,) = sent
    assert request.url == "https://textract.us-east-1.amazonaws.com/"
    assert header(request, "X-Amz-Target") == "Textract.AnalyzeDocument"
    assert "Credential=TEXTRACTKEYPLANTED/" in header(request, "Authorization")
    assert "/us-east-1/textract/" in header(request, "Authorization")
    assert request.body is not None
    assert json.loads(request.body) == {
        "Document": {"Bytes": b64encode(PNG).decode()},
        "FeatureTypes": ["TABLES"],
    }


def test_each_call_returns_its_own_body() -> None:
    ocr = textract_ocr(SETTINGS)
    answer(ocr, 200, BODY)
    assert ocr.analyze(PNG, OCR_CONFIG) == BODY
    other = textract_ocr(SETTINGS)
    second = b'{"Blocks":[],"DocumentMetadata":{"Pages":1}}'
    answer(other, 200, second)
    assert other.analyze(PNG, OCR_CONFIG) == second
    assert ocr.analyze(PNG, OCR_CONFIG) == BODY


def test_the_client_ignores_the_ambient_aws_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def request() -> tuple[str, str]:
        ocr = textract_ocr(SETTINGS)
        sent = answer(ocr, 200, BODY)
        ocr.analyze(PNG, OCR_CONFIG)
        (made,) = sent
        return made.url, header(made, "Authorization").split("Credential=")[1].split(",")[0]

    for name in AMBIENT:
        monkeypatch.delenv(name, raising=False)
    without = request()
    (tmp_path / "config").write_text("[default]\nregion = eu-west-1\n")
    monkeypatch.setenv("AWS_CONFIG_FILE", str(tmp_path / "config"))
    for name, value in AMBIENT.items():
        monkeypatch.setenv(name, value)
    assert request() == without
    assert without[0] == "https://textract.us-east-1.amazonaws.com/"
    assert without[1].startswith("TEXTRACTKEYPLANTED/")


@pytest.mark.parametrize(
    ("status", "code"),
    [
        pytest.param(400, "ThrottlingException", id="throttled"),
        pytest.param(400, "AccessDeniedException", id="refused"),
        pytest.param(500, "InternalServerError", id="failed"),
    ],
)
def test_each_failure_is_an_effect_error(status: int, code: str) -> None:
    ocr = textract_ocr(SETTINGS)
    sent = answer(ocr, status, json.dumps({"__type": code, "message": "planted"}).encode())
    with pytest.raises(EffectError, match="AnalyzeDocument") as raised:
        ocr.analyze(PNG, OCR_CONFIG)
    assert raised.value.__cause__ is not None
    assert len(sent) == 1


def test_a_failure_to_connect_is_an_effect_error() -> None:
    ocr = textract_ocr(SETTINGS)

    def refuse(**_: Any) -> None:
        raise EndpointConnectionError(endpoint_url="https://textract.us-east-1.amazonaws.com")

    ocr.client.meta.events.register("before-send.textract", refuse)
    with pytest.raises(EffectError):
        ocr.analyze(PNG, OCR_CONFIG)


def test_a_config_the_adapter_does_not_make_is_refused_before_any_request() -> None:
    ocr = textract_ocr(SETTINGS)
    sent = answer(ocr, 200, BODY)
    with pytest.raises(ValueError, match="dpi=200"):
        ocr.analyze(PNG, OCR_CONFIG.replace("dpi=300", "dpi=200"))
    assert sent == []


def test_a_page_whose_response_is_saved_is_refused_before_any_request() -> None:
    ocr = textract_ocr(SETTINGS)
    sent = answer(ocr, 200, BODY)
    store = DictStore({pdf_key(SHA): SCAN})
    deps = Deps(None, store, PdfPlumberReader(), DictCache(), None, ocr)
    with pytest.raises(ValueError, match="render=pymupdf"):
        run_ocr(deps, (SAVED_FIRST,))
    assert (sent, store.puts) == ([], [])
