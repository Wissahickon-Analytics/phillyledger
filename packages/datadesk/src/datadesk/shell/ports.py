"""The ports through which the shell reaches the outside, and the errors they raise."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from checkedtables.refs import Sha256
from checkedtables.words import Document
from datadesk.core.glyphs import CodedFont
from datadesk.core.parse_plan import WordKey
from datadesk.core.records import GlyphNames, Turn


@dataclass(frozen=True, slots=True)
class HttpResponse:
    """The status and body of one HTTP response."""

    status: int
    body: bytes

    @property
    def text(self) -> str:
        """The body decoded as UTF-8.

        Raises
        ------
        UnicodeDecodeError
            When the body is not UTF-8.
        """
        return self.body.decode("utf-8")


class Http(Protocol):
    """Answer GET requests by URL, from the web or from a folder that a browser saved."""

    def get(self, url: str) -> HttpResponse:
        """Return the status and body that `url` answers with.

        `url` may be a `held_address`, which only a saved folder answers with a copy. A failure to
        get any answer raises EffectError.
        """
        ...


@dataclass(frozen=True, slots=True)
class CreateOnly:
    """Write only when the key holds no object."""


@dataclass(frozen=True, slots=True)
class IfMatch:
    """Write only when the key's ETag is `etag`, or, when `etag` is None, when it holds none."""

    etag: str | None


type Condition = CreateOnly | IfMatch


class PreconditionFailed(Exception):
    """A conditional write found its key in a state the condition refuses.

    The message is the key. It is not an EffectError, so nothing tries the write again.
    """


class EffectError(Exception):
    """An effect failed, and trying it again may succeed."""


class IntegrityError(Exception):
    """Bytes read from a store are not the bytes that their sha, or the file that names them, says.

    It is not an EffectError, so nothing reads them again.
    """


class ObjectStore(Protocol):
    """Objects stored by key in one bucket."""

    def put(self, key: str, data: bytes, condition: Condition) -> str:
        """Write `data` under `key` when `condition` holds, and return the new ETag.

        Raises
        ------
        PreconditionFailed
            When the condition does not hold.
        EffectError
            When the write fails for another reason.
        """
        ...

    def head(self, key: str) -> str | None:
        """Return the ETag of the object under `key`, or None when there is none.

        Raises
        ------
        EffectError
            When the request fails.
        """
        ...

    def get(self, key: str) -> bytes:
        """Return the bytes stored under `key`.

        Raises
        ------
        KeyError
            When no object has that key.
        EffectError
            When the read fails for another reason.
        """
        ...

    def list(self, prefix: str) -> tuple[str, ...]:
        """Return every key that starts with `prefix`, sorted.

        Its one caller is the parse plan, which lists the archived OCR envelopes once.

        Raises
        ------
        EffectError
            When the listing fails.
        """
        ...


class OcrService(Protocol):
    """Read the words of one page image, a call that costs money."""

    def analyze(self, page_png: bytes, config: str) -> bytes:
        """Return the service's raw response to the PNG of one page, as the service sent it.

        `config` names what the service is asked, and the adapter refuses one it does not make.

        Raises
        ------
        ValueError
            When the adapter does not make the call `config` names.
        EffectError
            When the call fails.
        """
        ...


@dataclass(frozen=True, slots=True)
class Rendered:
    """One page drawn as an image, with the page's size in the frame it was drawn in.

    Attributes
    ----------
    png : bytes
        The whole page as a PNG.
    width, height : float
        The page's size in points, in the frame of the image.
    rotation : int
        The page's ``/Rotate`` in that frame, its upright frame.
    """

    png: bytes
    width: float
    height: float
    rotation: int


class PdfReader(Protocol):
    """Read the text, words and drawn rules a PDF prints, and draw its pages."""

    def page1_text(self, pdf: bytes, names: Sequence[GlyphNames] = ()) -> str:
        """Return the text of the PDF's first page, read through `names` as `words` reads it.

        Raises
        ------
        ValueError
            When `names` holds the names of another file.
        EffectError
            When the reader cannot read the file.
        """
        ...

    def words(
        self,
        pdf: bytes,
        sha256: Sha256,
        pages: Sequence[int],
        names: Sequence[GlyphNames] = (),
    ) -> Document:
        """Return the words and rules of the 1-based `pages`, ascending, or of every page.

        Empty `pages` means every page. `sha256` is the sha of `pdf`, which each page and word
        names. `names` are the file's glyph names. A glyph of a coded font with no map reads as
        its name when they name its code and the reader has no text for it without them, and every
        other glyph reads as it does without them. Each page's source is the text layer, with the
        tool string that `named_tool` gives for `tool` and `names`, so a file with no names has
        `tool` itself.

        Raises
        ------
        ValueError
            When `names` holds the names of another file.
        EffectError
            When the file lacks a page in `pages`, or the reader cannot read one.
        """
        ...

    def fonts(self, pdf: bytes) -> tuple[CodedFont, ...]:
        """Return each coded font of the PDF, and each other font that prints a nameless code.

        The codes that a font prints are those of every page. A font whose form is not
        `CodedFont`'s has no program there, and it is listed only for the codes that the reader
        cannot name.

        Raises
        ------
        EffectError
            When the reader cannot read the file.
        """
        ...

    def render(self, pdf: bytes, page: int, dpi: int, turn: Turn) -> Rendered:
        """Draw the whole 1-based `page` at `dpi` in its upright frame, for OCR and review images.

        A page with glyphs takes its frame from them, as `words` does. A page with none takes
        its ``/Rotate`` turned on by `turn`, which a `TablePages` record gives. It takes no glyph
        names: the file's own fonts draw each glyph, and the way that it runs gives the frame,
        whatever its text.

        Raises
        ------
        EffectError
            When the file lacks the page, the reader cannot draw it, or `turn` is not
            `Turn.NONE` on a page whose glyphs give its frame.
        """
        ...

    def tool(self) -> str:
        """Return the tool string of the pages `words` reads with no names, to key them first."""
        ...


class LocalCache(Protocol):
    """Bytes kept on this machine under word keys, such as encoded documents."""

    def get(self, key: WordKey) -> bytes | None:
        """Return the bytes stored under `key`, or None when there are none.

        Raises
        ------
        EffectError
            When the read fails.
        """
        ...

    def put(self, key: WordKey, data: bytes) -> None:
        """Store `data` under `key`, in place of any bytes stored there.

        Raises
        ------
        EffectError
            When the write fails.
        """
        ...

    def keys(self) -> frozenset[WordKey]:
        """Return every key that holds bytes.

        Raises
        ------
        EffectError
            When the listing fails.
        """
        ...


@dataclass(frozen=True, slots=True)
class Deps:
    """The adapters a command runs with.

    A command builds each port it has an input for. `http` is None for a command that sends no
    request, as `check` and `release`, which have no saved folder. `public` is None for a
    command that reads and writes no release, as `fetch` and `check`, so only `release` needs
    the release bucket's variable. `ocr` is None for every command but ``ocr --spend``, so no
    other command builds a client that can spend and only that one needs the Textract
    variables. An executor takes each through `given`.

    Attributes
    ----------
    store : ObjectStore
        The archive bucket. It also holds the staged files of each release.
    cache : LocalCache
        The word cache.
    public : ObjectStore or None
        The release bucket, which holds each release folder and the pointer (decision 22).
    ocr : OcrService or None
        The OCR service, which costs money for each page.
    """

    http: Http | None
    store: ObjectStore
    pdf: PdfReader
    cache: LocalCache
    public: ObjectStore | None
    ocr: OcrService | None


def given[T](port: T | None, name: str) -> T:
    """Return a port of `Deps` that a command may leave out, for an executor that reads it.

    Raises
    ------
    ValueError
        When the port is None, a bug of the command that built `Deps`.
    """
    if port is None:
        raise ValueError(f"the command built Deps without {name}")
    return port
