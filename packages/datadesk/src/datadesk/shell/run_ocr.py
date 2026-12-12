"""The OCR executor, which only ``datadesk ocr --spend`` runs: one paid call for each page.

`run_ocr` is design section 4.3. The plan's pages are the declared pages of a scan that lack an
archived envelope, so a page whose envelope exists is never asked for again.
"""

from collections.abc import Sequence
from functools import partial
from hashlib import sha256

from checkedtables.refs import Sha256
from datadesk.core.fetch import pdf_key
from datadesk.core.ocr import OCR_DPI, OcrPage, ocr_envelope
from datadesk.shell.ports import Deps, IntegrityError, given
from datadesk.shell.run_fetch import put_immutable, retried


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
        When `deps` holds no OCR service.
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
        response = retried(partial(service.analyze, drawn.png, page.config))
        envelope = ocr_envelope(page, drawn.width, drawn.height, drawn.rotation, response)
        digest = Sha256(sha256(envelope).hexdigest())
        retried(partial(put_immutable, deps.store, page.key, envelope, digest))
        written.append(page.key)
    return tuple(written)
