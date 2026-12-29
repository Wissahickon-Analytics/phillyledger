from collections.abc import Iterator, Mapping, Sequence
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
from typing import Any

from botocore.awsrequest import AWSPreparedRequest, AWSResponse

from checkedtables.refs import Sha256
from checkedtables.words import Document, Page
from datadesk.core.glyphs import CodedFont, named_tool
from datadesk.core.ocr import OCR_CONFIG
from datadesk.core.parse_plan import WordKey
from datadesk.core.records import GlyphNames, Turn
from datadesk.shell.adapters.s3 import S3Store
from datadesk.shell.ports import (
    Condition,
    CreateOnly,
    EffectError,
    Http,
    HttpResponse,
    IfMatch,
    ObjectStore,
    PreconditionFailed,
    Rendered,
)

FIXTURE_TOOL = (
    "pdfplumber==0.11.10;pdfminer.six==20260107;words=2;x_tolerance=2;y_tolerance=2;"
    'use_text_flow=true;extra_attrs=["fontname"]'
)


class FakeHttp:
    def __init__(self, bodies: Mapping[str, bytes]) -> None:
        self.bodies = dict(bodies)
        self.calls: list[str] = []

    def get(self, url: str) -> HttpResponse:
        self.calls.append(url)
        body = self.bodies.get(url)
        return HttpResponse(404, b"") if body is None else HttpResponse(200, body)


class DictStore:
    def __init__(self, objects: Mapping[str, bytes] | None = None) -> None:
        self.objects = dict(objects or {})
        self.puts: list[str] = []

    def put(self, key: str, data: bytes, condition: Condition) -> str:
        self.puts.append(key)
        held = self.objects.get(key)
        match condition:
            case CreateOnly() | IfMatch(None):
                if held is not None:
                    raise PreconditionFailed(key)
            case IfMatch(etag):
                if held is None or etag != _etag(held):
                    raise PreconditionFailed(key)
        self.objects[key] = data
        return _etag(data)

    def head(self, key: str) -> str | None:
        held = self.objects.get(key)
        return None if held is None else _etag(held)

    def get(self, key: str) -> bytes:
        return self.objects[key]

    def list(self, prefix: str) -> tuple[str, ...]:
        return tuple(sorted(key for key in self.objects if key.startswith(prefix)))


class DictCache:
    def __init__(self, entries: Mapping[WordKey, bytes] | None = None) -> None:
        self.entries = dict(entries or {})

    def get(self, key: WordKey) -> bytes | None:
        return self.entries.get(key)

    def put(self, key: WordKey, data: bytes) -> None:
        self.entries[key] = data

    def keys(self) -> frozenset[WordKey]:
        return frozenset(self.entries)


class FakePdf:
    def __init__(self, texts: Mapping[bytes, str]) -> None:
        self.texts = dict(texts)

    def page1_text(self, pdf: bytes, names: Sequence[GlyphNames] = ()) -> str:
        return self.texts[pdf]

    def words(
        self, pdf: bytes, sha256: Sha256, pages: Sequence[int], names: Sequence[GlyphNames] = ()
    ) -> Document:
        raise NotImplementedError

    def fonts(self, pdf: bytes) -> tuple[CodedFont, ...]:
        raise NotImplementedError

    def render(self, pdf: bytes, page: int, dpi: int, turn: Turn) -> Rendered:
        raise NotImplementedError

    def tool(self) -> str:
        raise NotImplementedError


class FlakyHttp:
    def __init__(self, inner: Http, url: str, failures: int) -> None:
        self.inner = inner
        self.url = url
        self.failures = failures

    def get(self, url: str) -> HttpResponse:
        if url == self.url and self.failures:
            self.failures -= 1
            raise EffectError(f"planted failure for {url}")
        return self.inner.get(url)


class FlakyStore:
    def __init__(self, inner: ObjectStore, failures: int, key: str | None = None) -> None:
        self.inner = inner
        self.failures = failures
        self.key = key

    def fails(self, key: str) -> bool:
        if self.failures and self.key in (None, key):
            self.failures -= 1
            return True
        return False

    def put(self, key: str, data: bytes, condition: Condition) -> str:
        if self.fails(key):
            raise EffectError(f"planted failure for {key}")
        return self.inner.put(key, data, condition)

    def head(self, key: str) -> str | None:
        return self.inner.head(key)

    def get(self, key: str) -> bytes:
        return self.inner.get(key)

    def list(self, prefix: str) -> tuple[str, ...]:
        return self.inner.list(prefix)


class LostReplyStore(FlakyStore):
    def put(self, key: str, data: bytes, condition: Condition) -> str:
        if self.fails(key):
            self.inner.put(key, data, condition)
            raise EffectError(f"planted lost reply for {key}")
        return self.inner.put(key, data, condition)


class FixtureReader:
    def __init__(
        self, covers: Mapping[bytes, str], pages: Mapping[bytes, tuple[Page, ...]]
    ) -> None:
        self.covers = dict(covers)
        self.pages = dict(pages)
        self.read: list[Sha256] = []

    def page1_text(self, pdf: bytes, names: Sequence[GlyphNames] = ()) -> str:
        return self.covers[pdf]

    def words(
        self, pdf: bytes, sha256: Sha256, pages: Sequence[int], names: Sequence[GlyphNames] = ()
    ) -> Document:
        self.read.append(sha256)
        held = (page for page in self.pages[pdf] if not pages or page.number in pages)
        return Document(sha256, tuple(under(page, sha256, names) for page in held))

    def fonts(self, pdf: bytes) -> tuple[CodedFont, ...]:
        raise NotImplementedError

    def render(self, pdf: bytes, page: int, dpi: int, turn: Turn) -> Rendered:
        raise NotImplementedError

    def tool(self) -> str:
        return FIXTURE_TOOL


class ArchivedOcr:
    def __init__(self, responses: Mapping[bytes, bytes]) -> None:
        self.responses = dict(responses)
        self.calls: list[bytes] = []

    def analyze(self, page_png: bytes, config: str) -> bytes:
        assert config == OCR_CONFIG
        self.calls.append(page_png)
        return self.responses[page_png]


def under(page: Page, sha: Sha256, names: Sequence[GlyphNames] = ()) -> Page:
    words = tuple(replace(word, ref=replace(word.ref, doc_sha256=sha)) for word in page.words)
    source = replace(page.source, tool=named_tool(page.source.tool, names))
    return replace(page, doc_sha256=sha, words=words, source=source)


class Body(BytesIO):
    def stream(self, **_: Any) -> Iterator[bytes]:
        yield self.getvalue()


def answer(
    store: S3Store,
    status: int,
    headers: dict[str, str],
    body: bytes = b"",
    method: str | None = None,
) -> list[AWSPreparedRequest]:
    sent: list[AWSPreparedRequest] = []

    def send(request: AWSPreparedRequest, **_: Any) -> AWSResponse | None:
        if method not in (None, request.method):
            return None
        sent.append(request)
        return AWSResponse(request.url, status, headers, Body(body))

    store.client.meta.events.register("before-send.s3", send)
    return sent


def _etag(data: bytes) -> str:
    return f'"{sha256(data).hexdigest()}"'
