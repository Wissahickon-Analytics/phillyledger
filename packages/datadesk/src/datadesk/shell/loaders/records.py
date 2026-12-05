"""Read the records files of the checkout with strict pydantic models.

A records file is ``data/records/<series>/<stem>.toml``, and its stem names one edition as
`EditionKey.stem` writes it, such as ``qcmr_2007_12_31``, since an edition id holds colons. It
holds an array of tables for each kind of record. Only ``[[word_source]]`` has a reader yet, and
each other kind joins with its reader (design section 2.2), so an array of another name is an
unknown field. Each record is read on its own, and its reader builds the core's value, so a value
that breaks the rule of its dataclass is a finding of the record.
"""

from collections import Counter
from collections.abc import Sequence
from pathlib import PurePosixPath
from tomllib import TOMLDecodeError, loads
from typing import Annotated

from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError

from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256
from checkedtables.table import Finding, Severity
from datadesk.core.context import Refused
from datadesk.core.domain import ArchiveIndex
from datadesk.core.records import RecordsFile, RepoRecords, WordSourcePlan
from datadesk.shell.loaders.findings import built_by, finding


class _WordSource(BaseModel):
    """One ``[[word_source]]``. TOML has no null, so a record with no compared source omits it."""

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    doc_sha256: Annotated[Sha256, built_by(Sha256)]
    pages: list[int]
    source: Annotated[SourceKind, built_by(SourceKind)]
    compare: Annotated[SourceKind, built_by(SourceKind)] | None = None
    reason: str

    def plan(self) -> WordSourcePlan:
        """Return the record as the core holds it, which refuses pages no word job reads."""
        return WordSourcePlan(
            self.id, self.doc_sha256, tuple(self.pages), self.source, self.compare, self.reason
        )


_WORD_SOURCE = TypeAdapter(Annotated[WordSourcePlan, built_by(_WordSource.plan, _WordSource)])


def load_records(texts: Sequence[tuple[str, str]], index: ArchiveIndex) -> RepoRecords | Refused:
    """Read the records from the text of each records file, and hold them to the index.

    A record waits while the index holds neither its file nor the edition its records file
    names, since a scan's record must exist before its fetch indexes it (shape 3 of
    docs/plans/step-07.md). Once the index holds either, the record's file must be a version of
    that edition.

    Parameters
    ----------
    texts : Sequence[tuple[str, str]]
        Each records file's path, whose stem names its edition and which the findings name, and
        its text, in the order to read them.
    index : ArchiveIndex
        The archive index of the checkout.

    Returns
    -------
    RepoRecords or Refused
        One `RecordsFile` for each path, in order. Or every problem as a BLOCK finding, and no
        exception: for a file, with the path as subject, records_not_toml, records_bad_value for
        TOML that `tomllib` cannot read for another reason, and records_unknown_field for an
        array of a kind with no reader; records_wrong_type, with ``"<path>:<array>"``, for a
        key of a kind that holds no array; for a record, with the subject
        ``"<path>:<array> <n>"``, its first problem as pydantic reports it, which is
        records_unknown_field, records_missing_field, records_wrong_type or records_bad_value,
        such as a sha that is not one, a source that is no `SourceKind` or pages that
        `WordSourcePlan` refuses;
        records_duplicate_id, with the id as subject; records_two_word_sources, with the sha as
        subject, for two word sources of one file; and records_wrong_edition, with the record's
        id as subject, for a record whose file is no version of the edition its records file
        names.
    """
    files: list[RecordsFile] = []
    findings: list[Finding] = []
    for path, text in texts:
        try:
            arrays = loads(text)
        except TOMLDecodeError as error:
            findings.append(Finding(Severity.BLOCK, "records_not_toml", path, str(error)))
            continue
        except (ValueError, RecursionError) as error:
            findings.append(Finding(Severity.BLOCK, "records_bad_value", path, str(error)))
            continue
        plans: list[WordSourcePlan] = []
        for name, records in arrays.items():
            if name != "word_source":
                message = f"no reader reads the array {name}"
                findings.append(Finding(Severity.BLOCK, "records_unknown_field", path, message))
                continue
            if not isinstance(records, list):
                subject = f"{path}:{name}"
                findings.append(
                    Finding(Severity.BLOCK, "records_wrong_type", subject, "not an array")
                )
                continue
            for number, record in enumerate(records, 1):
                try:
                    plans.append(_WORD_SOURCE.validate_python(record))
                except ValidationError as error:
                    findings.append(finding("records", f"{path}:{name} {number}", error))
        files.append(RecordsFile(PurePosixPath(path).stem, tuple(plans)))
    findings += _repeated(files)
    findings += _misfiled(files, index)
    if findings:
        return Refused(tuple(findings))
    return RepoRecords(tuple(files))


def _repeated(files: Sequence[RecordsFile]) -> list[Finding]:
    """Return a finding for each id that two records share and each file of two word sources."""
    plans = [plan for file in files for plan in file.word_sources]
    return [
        *(
            Finding(Severity.BLOCK, "records_duplicate_id", id, f"{count} records have the id {id}")
            for id, count in Counter(plan.id for plan in plans).items()
            if count > 1
        ),
        *(
            Finding(
                Severity.BLOCK,
                "records_two_word_sources",
                sha,
                f"{count} word source records name the file {sha}",
            )
            for sha, count in Counter(plan.doc_sha256 for plan in plans).items()
            if count > 1
        ),
    ]


def _misfiled(files: Sequence[RecordsFile], index: ArchiveIndex) -> list[Finding]:
    """Return a finding for each record whose file is no version of its records file's edition.

    A record whose file the index holds must be filed under that file's edition, and a records
    file whose edition the index holds may name no file that the index lacks.
    """
    editions = {version.edition.stem() for version in index.versions}
    found: list[Finding] = []
    for file in files:
        for plan in file.word_sources:
            held = index.by_sha(plan.doc_sha256)
            filed = None if held is None else held.edition.stem()
            if filed == file.stem or (filed is None and file.stem not in editions):
                continue
            if filed is None:
                message = f"the index holds {file.stem} and lacks the file {plan.doc_sha256}"
            else:
                message = (
                    f"the index holds the file {plan.doc_sha256} under {filed}, not {file.stem}"
                )
            found.append(Finding(Severity.BLOCK, "records_wrong_edition", plan.id, message))
    return found
