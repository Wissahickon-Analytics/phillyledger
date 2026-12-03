from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
from json import loads
from types import MappingProxyType
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from phillyledger.manifest import (
    BlockedEdition,
    DatasetEntry,
    FileEntry,
    FileFormat,
    FileRole,
    Manifest,
    ReleaseId,
    Sha256,
    Vocabulary,
    VocabularyProblem,
    WithheldCells,
    WithheldEntries,
    parse_manifest,
    render_manifest,
    vocabulary_problems,
)

HEX = "7c4a2e5abb00a5084cdb24fb35325cd1f2cdee42cfd9b30cf7c62c46c2f22918"
WORDS = Vocabulary(
    kind=MappingProxyType({"actual": "A recorded result.", "derived": "Computed."}),
    version=MappingProxyType({"none": "Not a budget amount."}),
    window=MappingProxyType({"quarter": "One quarter."}),
    quantity=MappingProxyType({"cash": "Cash received."}),
    how=MappingProxyType({"difference": "The first less the rest."}),
    dim=MappingProxyType({"fund": "The fund."}),
)
FILE = FileEntry("p.parquet", Sha256(HEX), 10, FileRole.ROWS, FileFormat.PARQUET)
SMALL = Manifest(
    format="phillyledger-release",
    format_version=1,
    release_id=ReleaseId("2026.11.30"),
    created_at=datetime(2026, 11, 30, 12, 0, tzinfo=UTC),
    previous=None,
    datasets=(
        DatasetEntry(
            id="p",
            editions=("qcmr:2024-06-30:none",),
            rows=3,
            vintage="all_vintages",
            checks=("variance",),
            notes=("A note.",),
            files=(FILE,),
        ),
    ),
    vocabulary=WORDS,
    withheld=WithheldEntries(
        editions=(BlockedEdition("p", "qcmr:2024-09-30:none"),),
        cells=(WithheldCells("p", ("dept=a",), ("prior_total",), ("qcmr:2024-06-30:none",), "R."),),
    ),
    verify="shasum -a 256 -c SHA256SUMS",
)
SMALL_TEXT = """\
{
  "created_at": "2026-11-30T12:00:00Z",
  "datasets": [
    {
      "checks": [
        "variance"
      ],
      "editions": [
        "qcmr:2024-06-30:none"
      ],
      "files": [
        {
          "format": "parquet",
          "path": "p.parquet",
          "role": "rows",
          "sha256": "7c4a2e5abb00a5084cdb24fb35325cd1f2cdee42cfd9b30cf7c62c46c2f22918",
          "size": 10
        }
      ],
      "id": "p",
      "notes": [
        "A note."
      ],
      "rows": 3,
      "vintage": "all_vintages"
    }
  ],
  "format": "phillyledger-release",
  "format_version": 1,
  "previous": null,
  "release_id": "2026.11.30",
  "verify": "shasum -a 256 -c SHA256SUMS",
  "vocabulary": {
    "dim": {
      "fund": "The fund."
    },
    "how": {
      "difference": "The first less the rest."
    },
    "kind": {
      "actual": "A recorded result.",
      "derived": "Computed."
    },
    "quantity": {
      "cash": "Cash received."
    },
    "version": {
      "none": "Not a budget amount."
    },
    "window": {
      "quarter": "One quarter."
    }
  },
  "withheld": {
    "cells": [
      {
        "columns": [
          "prior_total"
        ],
        "dataset": "p",
        "editions": [
          "qcmr:2024-06-30:none"
        ],
        "reason": "R.",
        "rows": [
          "dept=a"
        ]
      }
    ],
    "editions": [
      {
        "dataset": "p",
        "edition": "qcmr:2024-09-30:none"
      }
    ]
  }
}
"""
texts = st.text()
lines = st.text(min_size=1)
terms = st.dictionaries(lines, lines, max_size=3).map(MappingProxyType)
release_ids = st.builds(
    lambda day, n: ReleaseId(
        f"{day.year:04}.{day.month:02}.{day.day:02}" + ("" if n is None else f".{n}")
    ),
    st.dates(),
    st.none() | st.integers(1, 99),
)
files = st.builds(
    FileEntry,
    path=lines,
    sha256=st.text("0123456789abcdef", min_size=64, max_size=64).map(Sha256),
    size=st.integers(0, 2**40),
    role=st.sampled_from(FileRole),
    format=st.sampled_from(FileFormat),
)
datasets = st.builds(
    DatasetEntry,
    id=texts,
    editions=st.tuples(texts),
    rows=st.integers(0, 10**6),
    vintage=texts,
    checks=st.lists(texts, max_size=2).map(tuple),
    notes=st.lists(texts, max_size=2).map(tuple),
    files=st.lists(files, max_size=2, unique_by=lambda file: file.path).map(tuple),
)
manifests = st.builds(
    Manifest,
    format=st.just("phillyledger-release"),
    format_version=st.just(1),
    release_id=release_ids,
    created_at=st.datetimes(timezones=st.just(UTC)),
    previous=st.none() | release_ids,
    datasets=st.lists(datasets, max_size=2, unique_by=lambda dataset: dataset.id).map(tuple),
    vocabulary=st.builds(
        Vocabulary,
        kind=terms,
        version=terms,
        window=terms,
        quantity=terms,
        how=terms,
        dim=terms,
    ),
    withheld=st.builds(
        WithheldEntries,
        editions=st.lists(st.builds(BlockedEdition, texts, texts), max_size=2).map(tuple),
        cells=st.lists(
            st.builds(
                WithheldCells,
                texts,
                st.lists(texts, max_size=2).map(tuple),
                st.lists(texts, max_size=2).map(tuple),
                st.lists(texts, max_size=2).map(tuple),
                texts,
            ),
            max_size=2,
        ).map(tuple),
    ),
    verify=texts,
).filter(
    lambda m: (
        len({f.path for d in m.datasets for f in d.files}) == sum(len(d.files) for d in m.datasets)
    )
)


def keys_in_order(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    keys = [key for key, _ in pairs]
    assert keys == sorted(keys)
    return dict(pairs)


@given(manifests)
def test_a_rendered_manifest_parses_back_equal(manifest: Manifest) -> None:
    assert parse_manifest(render_manifest(manifest)) == manifest


@given(manifests)
def test_a_rendered_manifest_sorts_its_keys_at_every_level(manifest: Manifest) -> None:
    text = render_manifest(manifest)
    loads(text, object_pairs_hook=keys_in_order)
    assert text.endswith("}\n")


def test_a_manifest_renders_as_this_text() -> None:
    assert render_manifest(SMALL) == SMALL_TEXT
    assert parse_manifest(SMALL_TEXT) == SMALL


@pytest.mark.parametrize(
    ("change", "message"),
    [
        pytest.param(
            ("{", '{\n  "extra": 1,', 1), "manifest is not an object", id="an_unknown_key"
        ),
        pytest.param(
            ('  "verify": "shasum -a 256 -c SHA256SUMS",\n', "", 1),
            "manifest is not",
            id="a_missing_key",
        ),
        pytest.param(('"rows": 3', '"rows": 3, "rows": 4', 1), "twice", id="a_key_given_twice"),
        pytest.param(
            ('"rows": 3', '"rows": true', 1), "rows is not a whole number", id="a_bool_count"
        ),
        pytest.param(
            ('"size": 10', '"size": -1', 1), "size is not a whole number", id="a_negative_size"
        ),
        pytest.param(
            ('"format_version": 1', '"format_version": 2', 1), "format", id="another_version"
        ),
        pytest.param(("7c4a", "7C4A", 1), "64 lowercase hex", id="an_uppercase_sha"),
        pytest.param(
            ('"2026.11.30"', '"2026.11.31"', 1), "names no day", id="a_release_id_of_no_day"
        ),
        pytest.param(("12:00:00Z", "12:00:00+00:00", 1), "final Z", id="a_time_without_z"),
        pytest.param(("12:00:00Z", "12:00:00+01:00", 1), "final Z", id="a_time_not_in_utc"),
        pytest.param(('"role": "rows"', '"role": "notes"', 1), "notes", id="an_unknown_role"),
        pytest.param(('"variance"', "7", 1), r"checks\[0\] is not text", id="a_number_for_text"),
        pytest.param(('"A note."', '""', 1), None, id="an_empty_note_is_text"),
        pytest.param(
            ('"The fund."', '""', 1), "empty member or definition", id="an_empty_definition"
        ),
    ],
)
def test_parse_refuses_a_manifest_that_breaks_a_rule(
    change: tuple[str, str, int], message: str | None
) -> None:
    old, new, count = change
    assert SMALL_TEXT.count(old) >= count
    text = SMALL_TEXT.replace(old, new, count)
    if message is None:
        assert parse_manifest(text).datasets[0].notes == ("",)
        return
    with pytest.raises(ValueError, match=message):
        parse_manifest(text)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        pytest.param({"format": "other"}, "format other 1", id="another_format"),
        pytest.param({"created_at": datetime(2026, 11, 30)}, "not in UTC", id="a_naive_time"),
        pytest.param(
            {"created_at": datetime(2026, 11, 30, tzinfo=timezone(timedelta(hours=-5)))},
            "not in UTC",
            id="a_time_west_of_utc",
        ),
        pytest.param({"datasets": SMALL.datasets * 2}, "given twice", id="a_dataset_twice"),
        pytest.param(
            {"datasets": (*SMALL.datasets, replace(SMALL.datasets[0], id="q"))},
            "given twice",
            id="a_file_path_twice",
        ),
    ],
)
def test_a_manifest_refuses_another_format_a_time_not_in_utc_and_a_name_given_twice(
    changes: dict[str, Any], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        replace(SMALL, **changes)


def test_a_file_and_a_dataset_refuse_a_count_below_zero_and_a_file_an_empty_path() -> None:
    for changes in ({"size": -1}, {"path": ""}):
        with pytest.raises(ValueError, match="needs a path and a size"):
            replace(FILE, **changes)
    with pytest.raises(ValueError, match="-1 rows"):
        replace(SMALL.datasets[0], rows=-1)


@pytest.mark.parametrize("text", ["2026.11.30", "2024.02.29", "2026.11.30.1", "2026.11.30.12"])
def test_a_release_id_is_a_day_with_an_optional_number(text: str) -> None:
    release = ReleaseId(text)
    assert (type(release), release, repr(release)) == (ReleaseId, text, f"ReleaseId('{text}')")
    assert (type(str(release)), str(release)) == (str, text)


@pytest.mark.parametrize(
    ("value", "message"),
    [
        pytest.param("2026-11-30", "is not YYYY.MM.DD", id="dashes"),
        pytest.param("26.11.30", "is not YYYY.MM.DD", id="a_short_year"),
        pytest.param("2026.11.30.0", "is not YYYY.MM.DD", id="a_number_0"),
        pytest.param("2026.11.30.01", "is not YYYY.MM.DD", id="a_leading_zero"),
        pytest.param("2026.11.30.", "is not YYYY.MM.DD", id="an_empty_number"),
        pytest.param("2026.11.30\n", "is not YYYY.MM.DD", id="a_trailing_newline"),
        pytest.param(
            "\N{FULLWIDTH DIGIT TWO}026.11.30", "is not YYYY.MM.DD", id="a_digit_not_ascii"
        ),
        pytest.param(None, "is not YYYY.MM.DD", id="none"),
        pytest.param("2026.13.01", "names no day", id="month_13"),
        pytest.param("2025.02.29", "names no day", id="february_29_of_2025"),
    ],
)
def test_a_release_id_refuses_any_other_value(value: Any, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        ReleaseId(value)


@given(st.text("0123456789abcdef", min_size=64, max_size=64))
def test_the_reader_s_sha256_holds_64_lowercase_hex_characters_and_equals_its_text(
    text: str,
) -> None:
    sha = Sha256(text)
    assert (type(sha), sha, repr(sha)) == (Sha256, text, f"Sha256('{text}')")
    assert (type(str(sha)), str(sha)) == (str, text)


@pytest.mark.parametrize(
    "value",
    ["", HEX.upper(), HEX[:63], f"{HEX}0", f"{HEX}\n", f"\N{FULLWIDTH DIGIT ZERO}{HEX[1:]}", None],
)
def test_the_reader_s_sha256_refuses_any_other_value(value: Any) -> None:
    with pytest.raises(ValueError, match="is not 64 lowercase hex characters"):
        Sha256(value)


def row(**changes: str | None) -> dict[str, str | None]:
    base: dict[str, str | None] = {
        "kind": "actual",
        "version": "none",
        "window": "quarter",
        "quantity": "",
        "how": None,
        "dims": "fund=phl_fund_general",
    }
    return {**base, **changes}


def test_a_row_of_defined_words_has_no_vocabulary_problem() -> None:
    rows = [row(), row(kind="derived", how="difference", quantity="cash", dims="")]
    assert vocabulary_problems(SMALL, rows) == ()


@pytest.mark.parametrize(
    ("changes", "problem"),
    [
        pytest.param({"kind": "estimate"}, ("kind", "estimate"), id="kind"),
        pytest.param({"kind": ""}, ("kind", ""), id="an_empty_kind"),
        pytest.param({"version": None}, ("version", ""), id="no_version"),
        pytest.param({"version": "adopted"}, ("version", "adopted"), id="version"),
        pytest.param({"window": "month"}, ("window", "month"), id="window"),
        pytest.param({"quantity": "accruals"}, ("quantity", "accruals"), id="quantity"),
        pytest.param({"how": "ratio"}, ("how", "ratio"), id="how"),
        pytest.param({"dims": "fund=a|residency=all"}, ("dim", "residency"), id="a_second_dim"),
        pytest.param({"dims": "fund"}, (), id="a_dim_with_no_value"),
    ],
)
def test_each_word_the_manifest_lacks_is_a_problem(
    changes: dict[str, str | None], problem: tuple[str, str] | tuple[()]
) -> None:
    expected = (VocabularyProblem(*problem),) if problem else ()
    assert vocabulary_problems(SMALL, [row(), row(**changes)]) == expected


def test_vocabulary_problems_name_each_word_once_and_sorted() -> None:
    rows = [row(window="month", kind="estimate"), row(kind="estimate"), row(dims="tax_base=all")]
    assert vocabulary_problems(SMALL, rows) == (
        VocabularyProblem("dim", "tax_base"),
        VocabularyProblem("kind", "estimate"),
        VocabularyProblem("window", "month"),
    )


DIMS = ("fund", "residency", "tax_base")
NAMES = st.text("abcdefghijklmnopqrstuvwxyz_", min_size=1, max_size=8)
DEFINED_DIMS = st.lists(st.sampled_from(DIMS).map(lambda name: f"{name}=all"), max_size=4)
UNDEFINED_DIMS = st.one_of(NAMES, st.tuples(st.sampled_from(DIMS), NAMES).map("".join)).filter(
    lambda name: name not in DIMS
)


@given(DEFINED_DIMS, UNDEFINED_DIMS, st.data())
def test_a_dimension_name_outside_the_vocabulary_is_a_problem_at_any_place(
    defined: list[str], undefined: str, data: st.DataObject
) -> None:
    place = data.draw(st.integers(0, len(defined)))
    dims = "|".join([*defined[:place], f"{undefined}=all", *defined[place:]])
    words = replace(WORDS, dim=MappingProxyType(dict.fromkeys(DIMS, "A dimension.")))
    manifest = replace(SMALL, vocabulary=words)
    assert vocabulary_problems(manifest, [row(dims=dims)]) == (VocabularyProblem("dim", undefined),)
