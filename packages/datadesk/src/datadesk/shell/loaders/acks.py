"""Read the acknowledgments of the checkout with strict pydantic models.

An acknowledgments file is ``data/acks/<dataset>/<stem>.toml``. Its folder names the release
dataset whose gate matches it, and its stem names one edition as `EditionKey.stem` writes it,
such as ``qcmr_2010_12_31``, since an edition id holds colons (design section 8.4). It holds one
array, ``[[acknowledgment]]``, and each acknowledgment holds its ``[[acknowledgment.expects]]``.
Each acknowledgment is read on its own, and its reader builds the kit's value, so a value that
breaks the rule of its dataclass is a finding of the acknowledgment.

`load_legacy_acks` reads the old repo's records, which ``datadesk acks migrate`` moves here. It
is the one reader of YAML.
"""

from calendar import monthrange
from collections import Counter
from collections.abc import Sequence
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import PurePosixPath
from re import compile
from tomllib import TOMLDecodeError, loads
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError
from yaml import YAMLError, safe_load

from checkedtables.checks.acks import AckKind, Acknowledgment, ExpectedFailure
from checkedtables.checks.engine import CellKind, FailureKey
from checkedtables.refs import Sha256
from checkedtables.table import Finding, RowKey, Severity, TableId
from datadesk.core.acks_migrate import LegacyAck
from datadesk.core.context import Refused
from datadesk.core.domain import ArchiveIndex
from datadesk.core.records import AcksFile
from datadesk.shell.loaders.findings import built_by, finding

_NO_NUMBER = frozenset(kind.value for kind in CellKind if kind is not CellKind.AMOUNT)


def _row(text: str) -> RowKey:
    """Read a row key that an expectation can match, which has no occurrence part.

    A list table numbers a repeated key by print order, so a key with an occurrence part moves
    when a row is added above it, and `match_acknowledgments` refuses it (design section 3.2).

    Raises
    ------
    ValueError
        When the text is no row key, or the key has an occurrence part.
    """
    key = RowKey.parse(text)
    if key.has_occurrence:
        raise ValueError(f"the row key {text!r} has an occurrence part")
    return key


def _table(text: str) -> TableId:
    """Read a table id as ``str(TableId)`` writes it, the name and then each instance part.

    Raises
    ------
    ValueError
        When an instance part has no ``=``.
    """
    name, *parts = text.split("|")
    pieces = [part.partition("=") for part in parts]
    if not all(separator for _, separator, _ in pieces):
        raise ValueError(f"a table instance part has no =: {text!r}")
    return TableId(name, tuple((part, value) for part, _, value in pieces))


def _number(text: str) -> Decimal:
    """Read a residual or an operand's value, a finite number written in fixed point.

    `match_acknowledgments` compares an operand's value as text, so "26,423" or "2.6423E4"
    would never match the "26423" that the engine writes.

    Raises
    ------
    ValueError
        When the text is not a finite number written as ``format(value, "f")`` writes it.
    """
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"{text!r} is no number") from None
    if not value.is_finite() or format(value, "f") != text:
        raise ValueError(f"{text!r} is no finite number written in fixed point")
    return value


class _Expectation(BaseModel):
    """One ``[[acknowledgment.expects]]``. TOML has no null, so a MISSING_TOTAL omits `residual`.

    Each operand is ``[table, row key, column, value]``. The table is written as ``str(TableId)``
    writes it, and the value is a number in fixed point or the kind of a cell with no number,
    such as "blank". A dash that a rule reads as zero is "0", since the engine gives it the
    value 0 (67-12).
    """

    model_config = ConfigDict(strict=True, extra="forbid")

    doc_sha256: Annotated[Sha256, built_by(Sha256)]
    check: str
    table: Annotated[TableId, built_by(_table)]
    row: Annotated[RowKey, built_by(_row)]
    column: str
    residual: Annotated[Decimal, built_by(_number)] | None = None
    page: int
    operands: list[Annotated[list[str], Field(min_length=4, max_length=4)]]

    def expected(self) -> ExpectedFailure:
        """Return the expectation, its total first and its parts sorted, as the matcher compares.

        Raises
        ------
        ValueError
            When an operand names no table or no row key, or its value is neither a number in
            fixed point nor the kind of a cell with no number.
        """
        for table, row, _, value in self.operands:
            _table(table)
            RowKey.parse(row)
            if value not in _NO_NUMBER:
                _number(value)
        operands = [(table, row, column, value) for table, row, column, value in self.operands]
        key = FailureKey(self.doc_sha256, self.check, self.table, self.row, self.column)
        ordered = tuple(operands[:1] + sorted(operands[1:]))
        return ExpectedFailure(key, self.residual, self.page, ordered)


class _Acknowledgment(BaseModel):
    """One ``[[acknowledgment]]``. TOML has no null, so an acknowledgment with no root omits it."""

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    kind: Annotated[AckKind, built_by(AckKind)]
    root: str | None = None
    reason: str
    reviewed_by: str
    reviewed_on: date
    expects: list[Annotated[ExpectedFailure, built_by(_Expectation.expected, _Expectation)]]

    def acknowledgment(self) -> Acknowledgment:
        """Return the acknowledgment, which refuses a blank id and an empty list of expectations.

        Raises
        ------
        ValueError
            When the id is blank (67-5) or it expects no failure.
        """
        return Acknowledgment(
            self.id,
            self.kind,
            tuple(self.expects),
            self.reason,
            self.reviewed_by,
            self.reviewed_on,
            self.root,
        )


_ACKNOWLEDGMENT = TypeAdapter(
    Annotated[Acknowledgment, built_by(_Acknowledgment.acknowledgment, _Acknowledgment)]
)


def load_acks(
    texts: Sequence[tuple[str, str]], index: ArchiveIndex
) -> tuple[AcksFile, ...] | Refused:
    """Read the acknowledgments from the text of each acknowledgments file, held to the index.

    An expectation waits while the index holds neither its file nor the edition that its file's
    stem names, as a record does (`load_records`). Once the index holds either, the expectation's
    file must be a version of that edition, since `check_all` gives a gate the acknowledgments of
    its own edition's file, and `match_acknowledgments` leaves an expectation of another file in
    no list.

    Parameters
    ----------
    texts : Sequence[tuple[str, str]]
        Each acknowledgments file's path, whose folder names its dataset, whose stem names its
        edition and which the findings name, and its text, in the order to read them.
    index : ArchiveIndex
        The archive index of the checkout.

    Returns
    -------
    tuple[AcksFile, ...] or Refused
        One `AcksFile` for each path, in order. Or every problem as a BLOCK finding, and no
        exception: for a file, with the path as subject, acks_not_toml, acks_bad_value for TOML
        that `tomllib` cannot read for another reason, and acks_unknown_field for an array of
        another name; acks_wrong_type, with ``"<path>:acknowledgment"``, when it is not an
        array; for an acknowledgment, with the subject ``"<path>:acknowledgment <n>"``, its
        first problem as pydantic reports it, which is acks_unknown_field, acks_missing_field
        (such as an expectation with no row or no column, 65-9), acks_wrong_type or
        acks_bad_value (such as a blank id, a kind that is no `AckKind`, a row key with an
        occurrence part, or a number not in fixed point); acks_duplicate_id, with the id as
        subject, for two acknowledgments of one id in any files; and acks_wrong_edition, with
        the acknowledgment's id as subject, for an expectation whose file is no version of the
        edition its acknowledgments file names.
    """
    files: list[AcksFile] = []
    found: list[Finding] = []
    for path, text in texts:
        try:
            arrays = loads(text)
        except TOMLDecodeError as error:
            found.append(Finding(Severity.BLOCK, "acks_not_toml", path, str(error)))
            continue
        except (ValueError, RecursionError) as error:
            found.append(Finding(Severity.BLOCK, "acks_bad_value", path, str(error)))
            continue
        acknowledgments: list[Acknowledgment] = []
        for name, records in arrays.items():
            if name != "acknowledgment":
                message = f"no reader reads the array {name}"
                found.append(Finding(Severity.BLOCK, "acks_unknown_field", path, message))
                continue
            if not isinstance(records, list):
                subject = f"{path}:{name}"
                found.append(Finding(Severity.BLOCK, "acks_wrong_type", subject, "not an array"))
                continue
            for number, record in enumerate(records, 1):
                try:
                    acknowledgments.append(_ACKNOWLEDGMENT.validate_python(record))
                except ValidationError as error:
                    found.append(finding("acks", f"{path}:{name} {number}", error))
        place = PurePosixPath(path)
        files.append(AcksFile(place.parent.name, place.stem, tuple(acknowledgments)))
    found += _repeated(files)
    found += _misfiled(files, index)
    if found:
        return Refused(tuple(found))
    return tuple(files)


def _repeated(files: Sequence[AcksFile]) -> list[Finding]:
    """Return a finding for each id that two acknowledgments share."""
    ids = Counter(ack.id for file in files for ack in file.acknowledgments)
    return [
        Finding(
            Severity.BLOCK, "acks_duplicate_id", id, f"{count} acknowledgments have the id {id}"
        )
        for id, count in ids.items()
        if count > 1
    ]


def _misfiled(files: Sequence[AcksFile], index: ArchiveIndex) -> list[Finding]:
    """Return a finding for each acknowledgment that expects a failure of another edition's file.

    An expectation whose file the index holds must be filed under that file's edition, and a file
    whose edition the index holds may name no file that the index lacks.
    """
    editions = {version.edition.stem() for version in index.versions}
    found: list[Finding] = []
    for file in files:
        for ack in file.acknowledgments:
            for sha in sorted({expected.key.doc_sha256 for expected in ack.expects}):
                held = index.by_sha(sha)
                filed = None if held is None else held.edition.stem()
                if filed == file.stem or (filed is None and file.stem not in editions):
                    continue
                if filed is None:
                    message = f"the index holds {file.stem} and lacks the file {sha}"
                else:
                    message = f"the index holds the file {sha} under {filed}, not {file.stem}"
                found.append(Finding(Severity.BLOCK, "acks_wrong_edition", ack.id, message))
    return found


class _OldEvidence(BaseModel):
    """One ``evidence`` item of an old record, whose pages are pages of the old cut file."""

    model_config = ConfigDict(strict=True, extra="ignore")

    pages: list[int]
    document_id: str | None = None


class _OldAck(BaseModel):
    """One ``acknowledge_totals`` item. Its fingerprints, indices and hypotheses are not read."""

    model_config = ConfigDict(strict=True, extra="ignore")

    label_pattern: str
    expected_residuals: list[int | float]
    reason: str
    evidence: Annotated[list[_OldEvidence], Field(min_length=1, max_length=1)]


class _OldLayout(BaseModel):
    """One old layout, which names one document, or many as a list or with a ``*`` or ``?``."""

    model_config = ConfigDict(strict=True, extra="ignore")

    id: str
    document_id_pattern: str | list[str]
    acknowledge_totals: list[_OldAck] = []

    def legacy(self) -> tuple[LegacyAck, ...]:
        """Return each old record of the layout, with its edition read from its document id.

        A layout of one document names it for each of its records. In a layout of many, the
        evidence of each record names its own.

        Raises
        ------
        ValueError
            When a record's document id names no fiscal quarter and no month.
        """
        return tuple(self._record(old) for old in self.acknowledge_totals)

    def _record(self, old: _OldAck) -> LegacyAck:
        (evidence,) = old.evidence
        pattern = self.document_id_pattern
        whole = isinstance(pattern, str) and not {"*", "?", "["} & set(pattern)
        dataset, end = _old_edition(str(pattern if whole else evidence.document_id))
        return LegacyAck(
            self.id,
            dataset,
            end,
            old.label_pattern,
            tuple(Decimal(str(residual)) for residual in old.expected_residuals),
            old.reason,
            tuple(evidence.pages),
        )


def _old_edition(document_id: str) -> tuple[str, date]:
    """Return the dataset of an old document id and the last day of its period.

    Raises
    ------
    ValueError
        When the id is neither "<dataset>_fy<yy>_q<n>" nor "collections_monthly_<city or
        school>_<yyyy>_<mm>".
    """
    if quarterly := _OLD_QUARTER.fullmatch(document_id):
        year, quarter = 2000 + int(quarterly["year"]), int(quarterly["quarter"])
        ends = (
            date(year - 1, 9, 30),
            date(year - 1, 12, 31),
            date(year, 3, 31),
            date(year, 6, 30),
        )
        return quarterly["dataset"], ends[quarter - 1]
    if monthly := _OLD_MONTH.fullmatch(document_id):
        year, month = int(monthly["year"]), int(monthly["month"])
        return f"collections_{monthly['series']}", date(year, month, monthrange(year, month)[1])
    raise ValueError(f"{document_id!r} names no fiscal quarter and no month")


class _OldFile(BaseModel):
    """The old layout file, of which only its layouts' acknowledgments are read."""

    model_config = ConfigDict(strict=True, extra="ignore")

    layouts: list[_OldLayout]


_OLD_QUARTER = compile(r"(?P<dataset>[a-z_]+)_fy(?P<year>[0-9]{2})_q(?P<quarter>[1-4])")
_OLD_MONTH = compile(
    r"collections_monthly_(?P<series>city|school)_(?P<year>20[0-9]{2})_(?P<month>0[1-9]|1[0-2])"
)
_OLD_FILE = TypeAdapter(_OldFile)


def load_legacy_acks(text: str) -> tuple[LegacyAck, ...] | Refused:
    """Read the ``acknowledge_totals`` records of an old layout file of gov-budget-data.

    The file is YAML, such as ``config/layouts/qcmr-positions.yml``. Its anchors and aliases are
    read as YAML reads them. A document id, such as "qcmr_positions_fy08_q2", names the dataset
    and the fiscal quarter, so FY2008 Q2 is the edition that ends 2007-12-31. One of
    ``collections-monthly.yml`` names a month, so "collections_monthly_city_2016_02" is the
    edition of `collections_city` that ends 2016-02-29.

    Returns
    -------
    tuple[LegacyAck, ...] or Refused
        Each record, layout by layout, in file order. Or one BLOCK finding, with the subject
        "layouts": legacy_not_yaml for text that is not YAML, and else the first problem as
        pydantic reports it, which is legacy_missing_field, legacy_wrong_type or
        legacy_bad_value, such as a document id that names no fiscal quarter and no month.
    """
    try:
        tree = safe_load(text)
    except YAMLError as error:
        return Refused((Finding(Severity.BLOCK, "legacy_not_yaml", "layouts", str(error)),))
    try:
        old = _OLD_FILE.validate_python(tree)
        return tuple(record for layout in old.layouts for record in layout.legacy())
    except ValidationError as error:
        return Refused((finding("legacy", "layouts", error),))
    except ValueError as error:
        return Refused((Finding(Severity.BLOCK, "legacy_bad_value", "layouts", str(error)),))
