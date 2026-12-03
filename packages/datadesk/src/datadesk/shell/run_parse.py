"""The parse executor: read the words a plan names into the word cache, join them, and parse.

`run_parse` is design section 4.4. `plan_parse` decides from the cache's keys, read once, which
files to read, so `extract_words` never reads the cache to decide again.
"""

from collections.abc import Sequence
from hashlib import sha256

from checkedtables.kinds import SourceKind
from checkedtables.words import Document
from datadesk.core.codec import decode_document, encode_document
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.fetch import pdf_key
from datadesk.core.parse_plan import (
    ParseSnapshot,
    WordJob,
    WordKey,
    parse_context,
    plan_parse,
    run_parse_job,
)
from datadesk.shell.ports import Deps, IntegrityError, LocalCache, ObjectStore, PdfReader


def run_parse(deps: Deps, repo: RepoSnapshot) -> tuple[ParsedDocument, ...]:
    """Parse every table of every current version that the index holds, from cached words.

    The words of a file that the cache lacks are read first, whole and once, from its archived
    PDF. The documents come back in the order of `plan_parse`'s jobs.

    Raises
    ------
    IntegrityError
        When the archive holds other bytes under a file's key.
    KeyError
        When the archive holds no PDF of a file the cache lacks.
    EffectError
        When the store, the reader or the cache fails.
    """
    plan = plan_parse(ParseSnapshot(repo.index, deps.cache.keys(), deps.pdf.tool()))
    extract_words(deps.store, deps.pdf, deps.cache, plan.extract)
    return tuple(
        run_parse_job(job, merged_document(deps.cache, job.word_keys), parse_context(job, repo))
        for job in plan.parse
    )


def extract_words(
    store: ObjectStore, pdf: PdfReader, cache: LocalCache, jobs: Sequence[WordJob]
) -> None:
    """Read each job's pages from its archived PDF, and cache them under the job's key.

    Each job is read and put, in place of any entry its key has, whether or not the cache
    holds the key. A job's `compare` source is for the planner to schedule as a job of its own.
    The bytes are hashed before they are read, so a page never names a file it is not of.

    Raises
    ------
    ValueError
        When a job's source is not the text layer, before any job is read, since the PDF reader
        reads the text layer alone.
    KeyError
        When the archive holds no PDF of a job's sha.
    IntegrityError
        When the bytes under a job's key have another sha, before the reader reads them.
    EffectError
        When the store, the reader or the cache fails.
    """
    if refused := [job for job in jobs if job.source is not SourceKind.TEXT_LAYER]:
        raise ValueError(
            f"the PDF reader reads the text layer alone, and these jobs ask for another: {refused}"
        )
    for job in jobs:
        key = pdf_key(job.doc_sha256)
        data = store.get(key)
        if (read := sha256(data).hexdigest()) != job.doc_sha256:
            raise IntegrityError(f"{key} holds bytes of sha256 {read}")
        cache.put(job.cache_key, encode_document(pdf.words(data, job.doc_sha256, job.pages)))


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
