"""The parse executor: read the words a plan names into the word cache, join them, and parse.

`run_parse` is design section 4.4. `plan_parse` decides from the cache's keys and the archived
OCR envelopes, each read once, which files to read and which envelopes to decode, so
`extract_words` and `decode_ocr` never read the cache to decide again.
"""

from collections.abc import Sequence
from functools import partial
from hashlib import sha256

from checkedtables.kinds import SourceKind
from checkedtables.words import Document
from datadesk.core.codec import decode_document, encode_document
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.fetch import pdf_key
from datadesk.core.ocr import OCR_PREFIX, OcrPage, textract_to_document
from datadesk.core.parse_plan import (
    ParseSnapshot,
    WordJob,
    WordKey,
    ocr_word_key,
    parse_context,
    plan_parse,
    run_parse_job,
)
from datadesk.shell.ports import Deps, IntegrityError, LocalCache, ObjectStore, PdfReader
from datadesk.shell.run_fetch import retried


def run_parse(deps: Deps, repo: RepoSnapshot) -> tuple[ParsedDocument, ...]:
    """Parse every table of every current version that the index holds, from cached words.

    The words of a file that the cache lacks are read first, whole and once, from its archived
    PDF, and those of a scan's declared page from its archived envelope. The documents come
    back in the order of `plan_parse`'s jobs, then the `Waiting` result of each table of a
    scan that lacks an envelope.

    Raises
    ------
    IntegrityError
        When the archive holds other bytes under a file's key, or an envelope its page refuses.
    KeyError
        When the archive holds no PDF of a file the cache lacks.
    EffectError
        When the store, the reader or the cache fails.
    """
    plan = plan_parse(parse_snapshot(deps, repo))
    extract_words(deps.store, deps.pdf, deps.cache, plan.extract)
    decode_ocr(deps.store, deps.cache, plan.decode)
    parsed = tuple(
        run_parse_job(job, merged_document(deps.cache, job.word_keys), parse_context(job, repo))
        for job in plan.parse
    )
    return (*parsed, *plan.waiting)


def parse_snapshot(deps: Deps, repo: RepoSnapshot) -> ParseSnapshot:
    """Read what `plan_parse` decides from: the word cache's keys and the archived envelopes.

    Raises
    ------
    EffectError
        When the cache or the store fails.
    """
    archived = frozenset(deps.store.list(OCR_PREFIX))
    return ParseSnapshot(repo.index, repo.records, deps.cache.keys(), deps.pdf.tool(), archived)


def extract_words(
    store: ObjectStore, pdf: PdfReader, cache: LocalCache, jobs: Sequence[WordJob]
) -> None:
    """Read each job's pages from its archived PDF, and cache them under the job's key.

    Each job is read and put, in place of any entry its key has, whether or not the cache
    holds the key. A job's `compare` source is for the planner to schedule as a job of its own.
    Each read of the archive is tried up to three times while it raises EffectError, by
    `retried` (design section 9, 73-10). The bytes are hashed before they are read, so a page
    never names a file it is not of.

    Raises
    ------
    ValueError
        When a job's source is not the text layer, before any job is read, since the PDF reader
        reads the text layer alone, or when a job holds the glyph names of another file.
    KeyError
        When the archive holds no PDF of a job's sha.
    IntegrityError
        When the bytes under a job's key have another sha, before the reader reads them.
    EffectError
        When a read of the store fails on its third try, or the reader or the cache fails.
    """
    if refused := [job for job in jobs if job.source is not SourceKind.TEXT_LAYER]:
        raise ValueError(
            f"the PDF reader reads the text layer alone, and these jobs ask for another: {refused}"
        )
    for job in jobs:
        key = pdf_key(job.doc_sha256)
        data = retried(partial(store.get, key))
        if (read := sha256(data).hexdigest()) != job.doc_sha256:
            raise IntegrityError(f"{key} holds bytes of sha256 {read}")
        document = pdf.words(data, job.doc_sha256, job.pages, job.names)
        cache.put(job.cache_key, encode_document(document))


def decode_ocr(store: ObjectStore, cache: LocalCache, pages: Sequence[OcrPage]) -> None:
    """Read each page's archived envelope, and cache its words under the page's word key.

    Raises
    ------
    KeyError
        When the archive holds no envelope of a page.
    IntegrityError
        When an envelope is not one that `textract_to_document` takes for its page, as when it
        names another file, page, config or turn, or its response has another sha256.
    EffectError
        When the store or the cache fails.
    """
    for page in pages:
        data = store.get(page.key)
        try:
            document = textract_to_document(page.doc_sha256, [(page, data)])
        except ValueError as error:
            raise IntegrityError(f"{page.key}: {error}") from error
        cache.put(ocr_word_key(page), encode_document(document))


def merged_document(cache: LocalCache, keys: Sequence[WordKey]) -> Document:
    """Return one document that holds the pages of every document cached under `keys`.

    The pages come back ascending, whatever the order of `keys`.

    Raises
    ------
    KeyError
        When the cache holds no entry for a key.
    ValueError
        When `keys` is empty, since no document then names its file, when the entries are of
        two files, when a page is in two entries, or when an entry does not decode.
    EffectError
        When the cache fails.
    """
    if not keys:
        raise ValueError("no word key to merge")
    documents = [decode_document(_entry(cache, key)) for key in keys]
    if len(files := {document.sha256 for document in documents}) > 1:
        raise ValueError(f"the word keys hold pages of {len(files)} files: {sorted(files)}")
    pages = sorted(
        (page for document in documents for page in document.pages), key=lambda page: page.number
    )
    return Document(documents[0].sha256, tuple(pages))


def _entry(cache: LocalCache, key: WordKey) -> bytes:
    if (data := cache.get(key)) is None:
        raise KeyError(f"the word cache holds no entry {key}")
    return data
