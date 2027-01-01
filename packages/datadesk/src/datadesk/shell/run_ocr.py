"""The OCR executors: ``datadesk ocr --spend`` pays for a page, and ``--saved`` imports one.

`run_ocr` and `import_saved` are design section 4.3. The plan's pages are the declared pages of a
scan that lack an archived envelope, so a page whose envelope exists is never asked for or imported
again.
"""

from collections.abc import Callable, Sequence
from functools import partial
from hashlib import sha256
from pathlib import Path

from checkedtables.refs import Sha256
from datadesk.core.fetch import pdf_key
from datadesk.core.ocr import OCR_DPI, OcrPage, ocr_envelope, textract_to_document
from datadesk.shell.ports import Deps, IntegrityError, given
from datadesk.shell.run_fetch import put_immutable, retried

_SAVED_CONFIG = "a3b7235bd9eb1755dee8d098dd4e98b7f22810abf199d5db66e9ece5495b442f"


class OcrStopped(Exception):
    """An OCR run stopped before it wrote any envelope. The message says why."""


def run_ocr(deps: Deps, pages: Sequence[OcrPage]) -> tuple[str, ...]:
    """Ask the OCR service for each page, and archive each response in its envelope.

    Each page is drawn at `OCR_DPI` in the frame its turn gives, by the reader that draws every
    crop, and its envelope is put create-only at the page's key. Each read, call and put is
    tried up to three times while it raises EffectError. A file's PDF is read once.

    Returns
    -------
    tuple[str, ...]
        The key of each envelope written, in the order of `pages`.

    Raises
    ------
    ValueError
        When `deps` holds no OCR service, or the service does not make a page's call, as Textract
        makes none for a page whose response is saved.
    KeyError
        When the archive holds no PDF of a page's file.
    IntegrityError
        When the archive holds other bytes under a file's key.
    PreconditionFailed
        When a page's key holds another envelope, as after a racing run.
    EffectError
        When a read, a call or a put fails on its third try, or the reader cannot draw a page.
    """
    service = given(deps.ocr, "the OCR service")

    def ask(page: OcrPage, png: bytes) -> bytes:
        return retried(partial(service.analyze, png, page.config))

    return _archive(deps, pages, ask)


def import_saved(deps: Deps, pages: Sequence[OcrPage], folder: Path) -> tuple[str, ...]:
    """Archive the response that the old repo saved for each page in its envelope, and pay nothing.

    `folder` is the old repo's cache, and it is only read. Every response is read and checked
    before the first envelope is put. The page is drawn as `run_ocr` draws it, for its size alone,
    and the envelope is put as `run_ocr` puts it. No service is called.

    Returns
    -------
    tuple[str, ...]
        The key of each envelope written, in the order of `pages`.

    Raises
    ------
    OcrStopped
        Before any put, for a page with no saved response or with two, or whose saved file is not a
        response that `textract_to_document` reads.
    KeyError, IntegrityError, PreconditionFailed, EffectError
        As `run_ocr` raises them.
    """
    saved = {page: _saved_response(folder, page) for page in pages}
    return _archive(deps, pages, lambda page, _: saved[page])


def _archive(
    deps: Deps, pages: Sequence[OcrPage], response_to: Callable[[OcrPage, bytes], bytes]
) -> tuple[str, ...]:
    """Draw each page, and put the envelope of the response to its PNG at its key."""
    held: dict[Sha256, bytes] = {}
    written: list[str] = []
    for page in pages:
        if page.doc_sha256 not in held:
            key = pdf_key(page.doc_sha256)
            data = retried(partial(deps.store.get, key))
            if (read := sha256(data).hexdigest()) != page.doc_sha256:
                raise IntegrityError(f"{key} holds bytes of sha256 {read}")
            held[page.doc_sha256] = data
        drawn = deps.pdf.render(held[page.doc_sha256], page.number, OCR_DPI, page.turn)
        response = response_to(page, drawn.png)
        envelope = ocr_envelope(page, drawn.width, drawn.height, drawn.rotation, response)
        digest = Sha256(sha256(envelope).hexdigest())
        retried(partial(put_immutable, deps.store, page.key, envelope, digest))
        written.append(page.key)
    return tuple(written)


def _saved_response(folder: Path, page: OcrPage) -> bytes:
    """Return the one saved response to a page of a file, at the path that names both.

    The old repo saved it under a report's name, the file's sha256 and `_SAVED_CONFIG`, which is
    the sha256 of ``analyze_document:TABLES:v1``, the region and 300 dpi, one to a line. Its older
    files stand under the report's name alone and name no file, so none is read.
    """
    name = f"*/{page.doc_sha256}/{_SAVED_CONFIG}/page_{page.number:03d}.json"
    paths = sorted(folder.glob(name))
    if len(paths) != 1:
        raise OcrStopped(
            f"page {page.number} of {page.doc_sha256} has {len(paths)} saved responses at "
            f"{folder / name}"
        )
    response = paths[0].read_bytes()
    try:
        textract_to_document(page.doc_sha256, [(page, ocr_envelope(page, 1, 1, 0, response))])
    except ValueError as error:
        raise OcrStopped(f"{paths[0]} holds no response of Textract: {error}") from error
    return response
