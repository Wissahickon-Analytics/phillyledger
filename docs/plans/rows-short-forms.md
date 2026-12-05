# The short forms of the rows file, on pydantic loaders

This plan takes a Plan run and Codex's review of the plan. Design section 15 has no entry for
this work, so the plan holds its own check table. Its design changes are recorded in
`docs/deviations/step-06.md`, since the work lands after step 6 and before step 7.

It is two pull requests in one stack. The first moves the rows loader to pydantic and gives the
rows file its short forms. The second moves the registry and catalog loaders to pydantic.
Neither may change a byte that the plan of the 20 tables gives, and R7 and G4 hold that.

The plan is rebased on `main` at `53414e8`, where the derived-period fix landed (pull request
77). That fix changed the rows Parquet and the CSV of the plan on purpose and left release
`2026.12.02` as published, so R7, G4 and risk 1 name the pin it left in
`tests/test_positions_release_plan.py`. The names and the shas were read from that file at
`53414e8`. Codex reviewed the plan before this revision and has not read it.

## The owner's words

- December 1, 2026. Shown the short forms as measured at `d771455`, he answered "Yes, note it".
  The forms: a row's key derived from its entity, `kind` defaulting to `item`, `within`
  defaulting to `parent`, `since` and `until` for a single span, and the two group rows keeping
  an explicit key.
- December 2, 2026. Asked "Do you take my picks for the cleanup, with the short-forms pull
  request starting from the pydantic comparison: 'Yes to both' or 'I have changes'?", he
  answered "Yes to both".
- December 3, 2026. Shown the comparison page (`compare/REPORT.md` on the branch
  `compare/rows-loader-pydantic`, head `63cc330`, never pushed and never to merge), and asked
  "Hand-written or pydantic for `datadesk`'s TOML loaders: 'Hand-written', 'Pydantic, rows
  loader alone' or 'Pydantic, all three loaders'?", he first wrote "I am inclined to use
  pydantic. I feel like it will be easier to add new things in the future. And the dependency
  is too much of a problem? And the code will be easier to maintain right? I am familiar with
  pydantic vs. having to do handwritten stuff". The planning session answered with two more
  runs and told him it would plan pydantic "on the stable API with the loaders in the shell, as
  a recorded design change you read in the plan before your go", as two pull requests, with
  the typer cap going. Asked the same question again, he answered "Pydantic, all three".
- December 3, 2026, in the planning hub, as design decision 28 and
  `docs/plans/derived-period.md` record it. Shown one message that covered this plan, the plan
  of the derived-period fix and pull request 76, and asked "Do you give the go to build both
  plans as recommended and to merge pull request 76: 'Go on all three' or 'I have changes'?",
  he answered "Go on all three". The hub says the message showed this plan's two pull requests
  and its five calls, with the `CLAUDE.md` sentence quoted, and that the second pull request
  was not measured. The planning session of this plan did not see that message.

What is not his decision, and is marked so where it appears: everything under "Calls the owner
may overturn", and the list of what is left alone, which is the planning hub's later check.
That "Go on all three" lets each of the five calls stand is the hub's reading. He named no
call.

Left alone: the long shape of `data/registry/departments.toml`, an alias's `editions` shas,
`tables` on each alias, the two withheld records of the catalog, periods as an idea, and the
check DSL. `parse_index` reads JSON and is not one of the three TOML loaders, so it stays as it
is. No TOML file but `data/rows/qcmr_positions.toml` changes.

## The short forms

A rows file may say each of these four things the short way. The long way still loads, and
both give one value, so `RowSource` and `RowSchemaSource` do not change.

| Short form | Rule | Refused |
| --- | --- | --- |
| No `key` on an entity row | The file names `key_part`, such as `key_part = "dept"`, and a row with `entity` and no `key` has the key `RowKey.of(**{key_part: entity})`, one part and never two. A `key` the row writes wins and is read with `RowKey.parse`, as today. | A row with no `key` and no `entity`, or with no `key` in a file with no `key_part`: `rowschema_missing_field`. A `key_part` that is empty or holds `\|` or `=`, which `RowKey` refuses in a part's name: `rowschema_bad_value`. An entity id that holds `\|` or `=`, in a row with no `key`: `rowschema_bad_value`, with the row as subject. |
| No `kind` | The row is an `item`. | |
| No `within` | A row with a `parent` sits within that parent. A `within` the row writes wins. | |
| `since`, `until` | One span. `since` alone leaves the end open, and `until` alone leaves the start open. A row of two or more spans keeps `periods`. | `since` or `until` beside `periods`: `rowschema_bad_value`. A value that is not a string: `rowschema_wrong_type`. A date that `date.fromisoformat` refuses, the empty string among them: `rowschema_bad_value`. `""` stays the open end inside `periods` and nowhere else. |

On today's file, recounted on `main` at `9c9b203`: 57 of the 59 entity rows have the key
`dept=` plus the entity id, 56 of the 66 rows are items, all 6 rows with a `parent` have the
same `within`, and 11 of the 13 rows with `periods` have one span, 8 of them open-ended. The
file goes from 378 lines to 263: 57 `key` lines, 56 `kind` lines and 6 `within` lines go, the
three closed spans take two lines each, and `key_part` adds one. The two group rows keep
`key = "group=commerce_with_aviation"` and `key = "group=streets_with_sanitation"`, since a
group's key is not its entity id. City Representative keeps `periods` for its four spans, and
so does the one other row of more than one span.

## What step 7's seams need

Step 7's check asks that "Each entity seam from FY2008 to FY2021 has paired fixtures, as at
step 5" (design section 15). `docs/plan-notes.md` says the rows file holds FY2022 to FY2026
alone, and that older editions have no row for Streets, Commerce, Aviation, City
Representative, the Office of Arts and Culture and the Office of Children and Families. Each
short form expands to the long form before `schema_for` runs, so a seam the long file can say,
the short file can say. Seam by seam:

| Seam | Dossier | In the short file |
| --- | --- | --- |
| Streets is the department in FY2008 to FY2013 and again in FY2026 | QPOS-Q12 | `entity` alone gives the key. Two spans, so `periods`, widened from today's one. |
| Streets with Sanitation, one row in FY2018 to FY2025 | QPOS-Q12 | The group row with its explicit key, `since` and `until`. Today's `since` moves back. |
| The City Rep. / Commerce row of four FY2008 editions | QPOS-Q13 | A group row with an explicit key, `since` and `until`, or `periods` if the four are not one run. |
| A department that starts or ends inside the range, such as OPA from FY2011 Q2 | QPOS-Q14 | `entity` and `since` or `until`. A span starts on any date, so a start inside a fiscal year needs nothing new. |
| A spelling that changes on one id | QPOS-Q14 | One row, `entity` alone. The spellings and their years are in the registry, which this plan leaves alone. |
| A department that another replaces, each with its own id: the Board of Revision of Taxes and the Office of Property Assessment, which today's file holds as two rows, and Fairmount Park and Recreation before Parks and Recreation (`QPOS.md`, line 97) | QPOS-Q14 | One row for each id, each `entity` with `since` or `until`. Where each span ends is for step 7's paired fixtures. |
| An entity's spelling in one file | QPOS-Q09 | `editions` on an alias in the registry, unchanged. |
| A row that one edition drops | MSCH-Q23 | `absent_editions` on the row, unchanged. |

One thing the short forms take away: a row with a `parent` that does not sit within it can no
longer be written, since no `within` now means the parent. No row needs that today, and the
kit closes a row's blocks at "its `within` or else its `parent`" either way
(`checkedtables/rows.py`, line 329). What differs is line 396: with no `within` a definition is
a candidate anywhere, and with one it is a candidate only inside the open block. If a P-1
edition of FY2008 to FY2021 prints Civilian or Uniform outside its department's block, the
step 7 plan adds a way to say so. That is a note for `docs/plan-notes.md`.

Not covered, and not needed by step 7: MSCH-Q23 also gives a School table line another label
in one file. `docs/plan-notes.md` leaves how the rows file says that to the step 9 plan, and
no short form here stands in its way.

## The pull requests

One stack on `main`, built with `gh stack`, bottom first.

1. `rows-short-forms/a-rows`: `feat(datadesk): load the rows file with pydantic and take its
   short forms`. Owns R1 to R9.
2. `rows-short-forms/b-registry-catalog`: `refactor(datadesk): load the registry and the
   catalog with pydantic`. Builds on the first. Owns G1 to G5.

Neither makes a call to R2, a request to the City, a spend or a release. `just gates` and every
run have the four `DATADESK_CONTRACT_S3_*` variables unset.

### What the first builds

- `datadesk/shell/loaders/rows.py` holds `load_row_schema(table: str, toml_text: str) ->
  RowSchemaSource | Refused`, the name and signature the design gives. Its pydantic models are
  private to the module, strict, and refuse an unknown field. They return the dataclasses of
  `core/rowschemas.py`, which keeps `RegistryLabels`, `SchemaLabels`, `RowSource`,
  `RowSchemaSource` and `schema_for` and loses its loader and its `tomllib` import.
- The loader starts from `packages/datadesk/src/datadesk/core/rowschemas_pydantic.py` on the
  comparison branch, with two changes. A value with a rule of its own is built as
  `compare/stable_api.py` there shows, with `GetPydanticSchema` over
  `core_schema.no_info_after_validator_function(RowKey.parse, handler(str))`, so nothing comes
  from `pydantic.experimental`. And the derived key is `RowKey.of(**{key_part: entity})`,
  where the prototype formatted `dept=` and the id into text and parsed it, which turned the
  id `x|fund=y` into a key of two parts.
- The loader validates the file's own keys, and then each `[[row]]` on its own, so one bad row
  hides no other row's problem and the repeated-key check still runs over the rows that built.
  It catches every `ValueError` of `tomllib.loads`, as the hand loader does, and not
  `TOMLDecodeError` alone: an integer of 4,500 digits raises a plain `ValueError` there.
- One private function turns a `ValidationError` into findings: the subject is `"<table>"` for
  a problem of the file's own keys and `"<table>:row <n>"` for a row, each row gives its first
  problem, and one map names every pydantic error type that a case of R4 raises. A type the map
  does not name is `rowschema_wrong_type`. The message is pydantic's `msg` with the field's
  place before it, and never its `input` or its URL.
- `shell/gather.py`, `tests/shell/test_gather.py` and the other tests import the loader from
  its new home.
- `tests/test_registry_data.py` reads raw rows by `row["key"]`. Its `row_index` and
  `schema_problems` take a row's key as the loader derives it, and its scan of raw spellings
  stays. `test_a_row_key_of_another_entity_or_parent_fails_the_schema_test` changes Law's
  entity and relies on Law's written key to see it. It plants `key = "dept=phl_dept_law"`
  beside the other entity, so it still fails for the reason its name gives.
- `packages/datadesk/pyproject.toml` gains `pydantic>=2.14,<3`, and `typer>=0.28,<0.29` becomes
  `typer>=0.29`. `uv.lock` follows.
- `data/rows/qcmr_positions.toml` is rewritten in the short forms, by hand or by
  `compare/shorten.py` with `key_part` added. Its comments stay.

### What the second builds

- `datadesk/shell/loaders/registry.py` holds `load_registry(texts: Sequence[tuple[str, str]])
  -> Registry | Refused`, and `datadesk/shell/loaders/catalog.py` holds `load_catalog(text:
  str) -> SourceCatalog | Refused`. `core/catalog.py` keeps its types.
- `datadesk/shell/loaders/findings.py` takes the first pull request's private function and
  serves all three loaders. A loader gives it its prefix (`rowschema`, `registry`, `catalog`)
  and the subject of the record it validated.
- Each loader validates record by record and keeps the hand loader's rule for what one record
  gives: a registry record its first problem, a catalog dataset its first, and a catalog
  source every problem. A catalog finding's subject is the record's own `id`, read from the
  raw record, so `catalog_duplicate_id` is still given beside a source's other problems.
- `gather_repo` handles each outcome of each loader and ends in `assert_never`, in place of
  the `case _` that follow-up 68-10 names. `docs/progress.md` has this wait for the plan that
  next changes the file, which is this one.
- `core/registry/load.py` is deleted, with `RecordError` and the eight record readers.
  `Refused` moves to `core/context.py`, beside the `RepoSnapshot` that `gather_repo` returns it
  with.
- No TOML file changes.

## The check

A test of new behavior is written first and fails at its base. A test that holds something
unchanged, as R7, G2 and G4 do, has a passing run at the base, a passing run at the head and
one planted change that makes it fail. Each run is recorded in the pull request. A case that a
refusal test gains for a rule the hand loader already had is first run on the hand loader at
the base, and the test holds the code and subject it gives there.
"Code and subject" means a finding's `code` and `subject`. A finding's words are pydantic's
from here on, and no clause holds them.

| Clause | Pull request | What it says | The test, and the run that proves it |
| --- | --- | --- | --- |
| R1 | 1 | The short file and a copy of today's file load to equal values. | `test_the_short_rows_file_equals_the_long_file_it_replaces` in the new `tests/test_rows_short_forms.py`. It loads `data/rows/qcmr_positions.toml` and `tests/golden/qcmr_positions_rows_at_9c9b203.toml` and requires `==` of the two `RowSchemaSource`. The copy is git blob `3e8e8d6` of `main` at `9c9b203`, and the test requires its sha256, `df5d8069ac1f4c436cdaed40d732bf871e65ce653e64c20909159286e23f0cae`. A recorded run, by "Across two revisions" below, shows that the base's hand loader gives the same value from the copy. The derived-period fix did not touch the file: `main` at `53414e8` holds the same blob, 378 lines. |
| R2 | 1 | No rows file writes the long way what a short form says. | `test_no_row_writes_out_what_a_short_form_says` in the same file, over each file of `ROWS_PATH` as `tomllib` reads it: no row has `kind = "item"`, a `key` of one part whose value is the row's `entity`, a `within` equal to its `parent`, or `periods` of one span. It fails on the copy of today's file, and on the short file with its 57 keys written back and `key_part` cut. `test_the_positions_file_names_its_key_part_and_its_two_group_keys` requires `key_part = "dept"` and that the rows with a `key` and an `entity` are the two group rows, by their keys. |
| R3 | 1 | Each short form gives the long form's value, and each refusal of "The short forms" comes back with its code and subject. | In the new `packages/datadesk/tests/shell/test_load_rows.py`: `test_an_entity_row_with_no_key_takes_its_file_s_key_part`, `test_a_key_the_row_writes_wins`, `test_a_row_with_no_kind_is_an_item`, `test_a_row_with_no_within_sits_within_its_parent`, `test_a_within_the_row_writes_wins` with a `within` that is not the `parent`, `test_since_and_until_give_one_span` with its three cases, and `test_load_row_schema_refuses_a_short_form_that_breaks_a_rule`, parametrized over the refusals of the table: the two missing keys, the two bad `key_part` values, an entity id with `\|` in a row with no key, `since` beside `periods`, `until` beside `periods`, `since = 5`, a date that is none, `since = ""` and `until = ""`. Each case that loads returns `RowSchemaSource`, and each refusal names its row. |
| R4 | 1 | The pydantic loader refuses what the hand loader refused. | The 19 parametrized cases and `test_an_entity_row_with_labels_is_refused` move from `tests/core/test_rowschemas.py` to `tests/shell/test_load_rows.py` with each code and subject unedited. The parametrized test gains the 21 other cases of `compare/run.py`, among them the 8 of the two kinds that section 8.7 of `docs/principles.md` names: a value that is not a string where one is required (`table`, `key`, `entity`, `kind`), a sha that is not a string, and a list with an item that is not a string (`labels`, `forms`, `drop`). For 37 of the 41 the expected code and subject are what both loaders gave in the comparison run. None of the 41 is a short form that now loads, since the comparison's pydantic loader took the short forms and refused all 41. "The four that differed" says what R4 holds for the other four. |
| R5 | 1 | No exception leaves the loader. | Every refusal of R3 and R4 returns `Refused`. `test_an_integer_too_long_to_read_is_refused` passes `table`, then `root = ` and 4,500 digits, and requires the hand loader's answer, `rowschema_bad_value` with the table as subject. It fails for a loader that catches `TOMLDecodeError` alone. `test_a_pydantic_error_the_map_does_not_name_is_a_wrong_type` builds a `ValidationError` of a type outside the map and requires `rowschema_wrong_type`. |
| R6 | 1 | `datadesk.core`, `checkedtables` and `phillyledger` import no pydantic, and nothing imports `pydantic.experimental`. | A new import-linter contract, `only the loaders import pydantic`: sources `checkedtables`, `phillyledger` and `datadesk`, forbidden `pydantic` and `pydantic_core`, ignored `datadesk.shell.loaders.* -> pydantic` and `-> pydantic_core`. `test_no_module_imports_pydantic_experimental` in `tests/test_workspace.py` reads the imports of every module under the three `packages/*/src` trees. Ruff's `banned-api` cannot hold this, since `pyproject.toml`, line 57, turns `TID251` off outside `checkedtables` and `datadesk.core`. `test_no_installed_package_is_a_pydantic_plugin` in the same file requires that `importlib.metadata.entry_points(group="pydantic")` is empty. `PURE_IMPORTS["datadesk.core"]` in `tests/test_purity.py` gains no name and loses each name that only the loader imported. Recorded runs: `from pydantic import BaseModel` planted in `core/rowschemas.py` fails `lint-imports` and the purity test, and `from pydantic.experimental.pipeline import validate_as` planted in the loader, and used there, fails the new test by name. |
| R7 | 1 | No byte of the release plan changes. | `test_the_plan_of_the_20_tables_gives_the_pinned_data_files` in `tests/test_positions_release_plan.py` passes unedited, with the three shas of `PINNED_DATA_FILES` as `main` holds them at `53414e8`: the rows Parquet `5d72955b409441884c47dec51fa487dde0a20ccfa7f3a134a8dfb92614c86d48`, the CSV `1a439c59ba0da5c71d2d7454ab98db08b6347431494d48deca226c504b5eb425` and the checks Parquet `b157155f22e15517fab51bad204911d5cd4ad812b8572cffa367086dd7ee3293`. `test_only_the_variance_s_window_and_period_differ_from_release_2026_12_02` passes unedited too, with the three shas of `RELEASE_2026_12_02`. The two tests hash the three data files alone, so a recorded run, by "Across two revisions", also prints the path and sha256 of every blob that the test module's `twenty()` plans, `manifest.json`, `SHA256SUMS` and `latest.json` among them, and the two listings are equal. The planted change: one row's key changed in the rows file, which the first test fails on. |
| R8 | 1 | `datadesk` depends on pydantic, and typer is no longer capped. | `test_datadesk_requires_pydantic_and_typer_with_no_upper_bound` in `tests/test_workspace.py` reads `packages/datadesk/pyproject.toml`: one requirement names `pydantic`, and the typer requirement has no `<`. The lock alone cannot show either, since typer 0.29 brings pydantic with it. `just gates` at the head, with `uv.lock` holding pydantic 2.14 or later and typer 0.29 or later. The shell tests pass unedited, and the contract `only the command line imports typer` is kept. The pull request records the count of passed and skipped shell tests at the base and at the head. |
| R9 | 1 | Each sentence of "The design changes" that the first pull request owns is true at its head. | Read against the code at the head. `rg -n "0\.28" docs/design.md docs/principles.md CLAUDE.md` gives no sentence that says typer is held at 0.28. |
| G1 | 2 | The registry and catalog loaders refuse what the hand loaders refused. | Every case of `test_load_registry_refuses_text_that_breaks_a_rule`, `test_load_catalog_returns_a_finding_for_each_problem`, `test_load_catalog_returns_every_problem_it_finds` and `test_an_entry_s_field_shape_and_repeated_id_are_each_a_finding` moves to `tests/shell/test_load_registry.py` and `tests/shell/test_load_catalog.py` with each code and subject unedited. The last requires three findings for one source, `catalog_unknown_field`, `catalog_unknown_shape` and `catalog_duplicate_id`. `test_an_alias_needs_a_table` and `test_a_withheld_record_that_names_nothing_is_refused` build a value and expect `ValueError`, so they stay in the core tests. Each loader test gains, by the base-first rule above: the cases of section 8.7's two kinds for its own fields, the integer of 4,500 digits, and for the catalog a withheld record with no rows, no columns, no editions and an empty reason, each through `load_catalog`. The five refusal cases of `tests/shell/test_gather.py` pass with only their imports edited. |
| G2 | 2 | The registry and the catalog of the checkout load to the values they loaded to. | A recorded run, by "Across two revisions": the `Registry` of every file under `REGISTRY_PATH` and the `SourceCatalog` of `CATALOG_PATH`, at the first pull request's head and at the second's. The planted change: one alias's `last_fy` changed, which the listings differ on. `tests/test_registry_data.py`, `tests/test_catalog_data.py` and `tests/test_canary.py` pass with only their imports edited. |
| G3 | 2 | The hand-written record readers are gone, and the core reads no TOML. | `rg -n "tomllib\|RecordError\|fields_of" packages/datadesk/src/datadesk/core` gives nothing. `PURE_IMPORTS["datadesk.core"]` holds no `tomllib` name. `test_refused_needs_a_finding` passes with `Refused` imported from `datadesk.core.context`. |
| G4 | 2 | No byte of the release plan changes. | As R7, the two tests with `PINNED_DATA_FILES` and `RELEASE_2026_12_02` unedited, and the listing of every blob, between the first head and the second. The planted change: one character of a withheld reason in `data/catalog.toml`, which leaves the three data files as they are and changes `manifest.json`, `SHA256SUMS` and `latest.json`. The listing differs on it and the two tests do not. |
| G5 | 2 | Each sentence of "The design changes" that the second pull request owns is true at its head. | Read against the code at the head. |
| G6 | 2 | `gather_repo` handles every outcome of every loader. | `test_gather_repo_gives_every_finding_of_the_checkout_at_once` in `tests/shell/test_gather.py` passes with only its imports edited. A recorded run: a third outcome added to `load_catalog`'s return type fails `ty check` in `gather.py`. |

### The four that differed

The comparison run gave both loaders 41 bad inputs. Both refused all 41 as findings. In four,
which no test holds today, the comparison's pydantic loader named another problem:

| Case | Hand-written | The comparison's pydantic loader | R4 holds |
| --- | --- | --- | --- |
| A row with an unknown field and a wrong type | `rowschema_unknown_field` | `rowschema_wrong_type` | pydantic's |
| A file for another table that also has an unknown key | `rowschema_unknown_field` | `rowschema_wrong_table` | pydantic's |
| A row that holds `key = 5` alone | `rowschema_missing_field` | `rowschema_wrong_type` | pydantic's |
| A bad row beside two rows with one key | the bad row and `rowschema_duplicate_key` | the bad row alone | the hand loader's |

The first three still refuse the file and name a true problem of the same record. The fourth
came from validating the whole file as one model, which builds no rows when one fails. The
loader of this plan validates each row on its own, so it gives both findings. That was not
run.

### Across two revisions

A dataclass of one revision never equals the same dataclass of another, since each import
makes its own class. Codex ran it: the base's `RowSchemaSource` and a second import of the
same source gave `False` under `==`. So a run that compares two revisions works on text.

- Each revision runs in its own checkout with its own synced environment.
- One script, kept in the pull request's text, prints a value field by field, in order, each
  value with the name of its type. For the release plan it prints each path and the sha256 of
  its bytes.
- The two outputs are compared as text. The procedure is first run base against base, and
  then on the planted change its clause names, where it must differ.

## The design changes

Hard rule 7: each goes into `docs/design.md` and `docs/deviations/step-06.md` in the pull
request that makes it true.

| Where | What changes | Pull request |
| --- | --- | --- |
| Section 7.2 | The bullet "A row definition that names an entity carries no labels" gains the key: such a row carries no key either when its file names `key_part`, and a group row keeps its key. `load_row_schema` is named at its new home. | 1 |
| Section 6.1 | The row "Row set and labels" reads `periods`, or `since` and `until` for one span, and `absent_editions`. | 1 |
| Section 5, the excerpt of `qcmr_positions.toml` | Rewritten in the short forms, with `key_part` and the four rules in the text under it. | 1 |
| Section 3.2, the listing of `core/rowschemas.py` | Loses `load_row_schema`, which is listed under `shell/loaders/rows.py`. `RowSource` keeps its fields. | 1 |
| Sections 1 and 4, `gather_repo` | At the first head: the rows files go to a loader of `datadesk.shell.loaders`, and the catalog and the registry to their pure loaders in the core. At the second: all three go to `datadesk.shell.loaders`, which returns the core's values, and `Refused` is of `core/context.py`. The index keeps `parse_index` at both. | each for its own |
| Section 4, typer | The sentence that names typer 0.28.0 names the locked version, if the run still shows what it says. | 1 |
| Section 3.2, the listings of `core/registry/load.py` and `core/catalog.py` | The two loaders move, the record readers go, and `Refused` is listed in `core/context.py`. The listing of `core/records.py`, whose `load_records` step 7 builds, is not touched. | 2 |
| Section 11.1, the modules that `datadesk.core` imports from | Follows the pin of `tests/test_purity.py`. `tomllib` goes when the last core loader does. | 2, and 1 if a name goes there |
| Section 9, `load_catalog` | Named at its new home. | 2 |
| Sections 12.3 and 12.4 | The new modules of `shell/loaders/` with their counted lines, the smaller core modules, and the totals. | each for its own |
| Section 12.5 | The contract `only the loaders import pydantic` and the ban on `pydantic.experimental`. | 1 |
| `docs/principles.md`, section 8.7 | The two bullets below. | 1, and 2 for one sentence |
| `docs/followups.md`, F050 | Closed, with the branch and head of the run. | 1 |
| `docs/plan-notes.md`, step 7 | The short forms, the frozen copy of R1, the note on `within`, and that the step 7 plan says where `load_records` lives and what reads its TOML. | 1 |
| `docs/progress.md` | One line for each pull request. | each for its own |

`docs/deviations/step-06.md` gains three entries in the first pull request: the short forms,
with the December 1 words and the counts; pydantic for the rows loader in the shell, with the
December 3 words, the comparison's branch and head, and the four cases that change; and the
typer cap, with the reason it had. The second pull request adds one entry for the other two
loaders and the move of `Refused`. The step 5 entry "The TOML loaders are written by hand"
stays as history.

Section 8.7's first bullet, in the first pull request:

> - `checkedtables` takes no runtime validation library such as pydantic, because it is
>   published with no dependencies. `datadesk` reads a rows file with strict pydantic models,
>   in `datadesk.shell.loaders` alone. The owner chose pydantic for `datadesk`'s three TOML
>   loaders on December 3, 2026, with the words "Pydantic, all three", after a run that read
>   the rows file with the hand-written loader and with a strict pydantic loader
>   (`docs/deviations/step-06.md`). A model is private to its loader, which returns the core's
>   dataclasses or `Refused`, so `datadesk.core` imports no pydantic. The loaders use nothing
>   of `pydantic.experimental`. typer is no longer held below 0.29: the cap of November 25,
>   2026 existed only to keep pydantic out.

In the second pull request, "reads a rows file" becomes "reads its catalog, its registry and
its rows files".

Section 8.7's second bullet says "No event system and no plug-in loading." pydantic looks for
plug-ins among the installed packages when a model is built, and loads each one it finds.
Codex ran it with a test entry point: the plug-in loaded and its hook ran. So the bullet reads,
in the first pull request:

> - No event system and no plug-in loading of our own. Plans are small dataclasses and
>   executors are short loops (section 6). pydantic loads any plug-in that an installed
>   package declares. The locked environment declares none, and
>   `test_no_installed_package_is_a_pydantic_plugin` holds that.

## Calls the owner may overturn

Each is the planning session's, not his words. The Build makes the first choice unless he says
otherwise with his go.

1. **The loaders live in the shell.** `shell/gather.py` is the one caller of all three, and
   the core imports their types alone. So the core stays free of pydantic, whose import reads
   seven environment keys and the `entry_points.txt` of each installed package, and hard rule
   3 keeps the one exception of decision 26. The other choice keeps the loaders in the core
   and records a second exception. He was told of this choice on December 3 and did not answer
   on it.
2. **`key_part` in the file.** He was shown "a row's key derived from its entity". The
   prototype wrote `dept=` into the loader, which would give a fund row of a later table a
   `dept=` key without a word. One line in the file says the part, and a file without it
   refuses a row with no key. The other choice hardcodes `dept`.
3. **One sentence in `CLAUDE.md`, "Code"**, after the typer rule: "Import pydantic only in
   `datadesk.shell.loaders`. A model there is private, and a loader returns the core's
   dataclasses or `Refused`." The other choice leaves `CLAUDE.md` as it is, with the rule in
   section 8.7 and the contract alone.
4. **The full track.** See "Track".
5. **No pydantic plug-in, held by a test.** The other choice sets `PYDANTIC_DISABLE_PLUGINS`
   in the process before the loaders import pydantic, which stops the discovery itself and
   makes the shell write to its own environment at import.

## Files

- First pull request. New: `packages/datadesk/src/datadesk/shell/loaders/__init__.py` and
  `rows.py`, `packages/datadesk/tests/shell/test_load_rows.py`,
  `tests/test_rows_short_forms.py`, `tests/golden/qcmr_positions_rows_at_9c9b203.toml`.
  Changed: `core/rowschemas.py`, `shell/gather.py`, `data/rows/qcmr_positions.toml`,
  `packages/datadesk/tests/core/test_rowschemas.py`,
  `packages/datadesk/tests/shell/test_gather.py`, `tests/test_registry_data.py`,
  `tests/test_purity.py`, `tests/test_workspace.py`, `packages/datadesk/pyproject.toml`, the
  root `pyproject.toml`, `uv.lock`, `CLAUDE.md` if call 3 stands, and the docs of "The design
  changes".
- Second pull request. New: `shell/loaders/registry.py`, `catalog.py` and `findings.py`,
  `packages/datadesk/tests/shell/test_load_registry.py` and `test_load_catalog.py`. Deleted:
  `core/registry/load.py`. Changed: `shell/loaders/rows.py`, `core/catalog.py`,
  `core/context.py`, `shell/gather.py`, `shell/cli.py`,
  `packages/datadesk/tests/core/test_registry.py` and `test_catalog.py`,
  `packages/datadesk/tests/shell/test_gather.py` and `test_load_rows.py`,
  `tests/test_registry_data.py`, `tests/test_catalog_data.py`, `tests/test_canary.py`,
  `tests/test_purity.py`, and the docs of "The design changes".

No word fixture and no file under `data/registry/` or `data/catalog.toml` changes.

## Risks to probe

1. **R7 must hold as written.** If either test gives other shas, the session stops and
   reports the first differing row to the owner. It pins no other sha, and it edits neither
   `PINNED_DATA_FILES` nor `RELEASE_2026_12_02`.
2. **The second pull request was not measured.** The comparison ran the rows loader alone.
   `core/registry/load.py` gives each record its first problem, and `core/catalog.py` gives a
   source every problem and a dataset its first. G1 holds every case to its code and subject,
   and "What the second builds" keeps each rule by validating record by record. If a case
   cannot be met, the session stops and reports the case with both answers. It does not edit
   the expectation.
3. **typer 0.29.** The comparison run locked typer 0.29.3 and the shell tests gave 280 passed
   and 7 skipped. Design sections 4 and 9 hold sentences on what typer prints and how it ends,
   and the shell tests hold them. A test that fails there is a finding to report, not a test to
   change.
4. **A finding's words.** They change in 37 of the 41 cases. A test outside the loader tests
   that holds a finding's words is named in the pull request with its old and new words.
5. **The derived key in pydantic.** A row's model does not see the file's `key_part`. The
   prototype filled the key in a `mode="before"` validator, and the validation context can
   carry the part. A refusal for a missing key must keep the subject `"<table>:row <n>"`.
6. **The frozen copy of R1 ends at step 7.** The first change to the rows file after this
   stack deletes `tests/golden/qcmr_positions_rows_at_9c9b203.toml` and R1's test, whose work
   is done once the stack lands. R2 and R3 stay.
7. **`within`**, as "What step 7's seams need" says.
8. **Start time.** The loader module took 207 ms to import with pydantic, against 58.5 ms. The
   pull request records `datadesk --help` wall time at the base and at the head. No budget is
   named, so no test holds it.
9. **Another session works on `main`.** The stack is cut from `main` as it stands when the
   Build starts, which is `53414e8` or later, and `docs/design.md` is the likely place of a
   conflict. The derived-period fix added an entry to `docs/deviations/step-06.md`, notes to
   `docs/plan-notes.md` and a note to `docs/progress.md`, and this stack adds its own beside
   them.
10. **Kept as they are.** F052, a `drop` pattern that is no regex, and F053, the order of
    findings, are not fixed here.

## Track

The planning session recommends the full track for both pull requests, and the owner decides.
Against the four conditions of `docs/plans/README.md`:

- A published value: the catalog's withheld records and vintage decide which cells a release
  writes, and the second pull request rewrites their loader.
- The label or the period a value is published under: the rows file gives each row its key and
  its periods, and the registry gives its label. Both pull requests rewrite how they are read,
  and the first rewrites the rows file.
- The kit's public shape: not touched.
- The release protocol: not touched.

R7, G2 and G4 must show that nothing published changes. The diff can change it, so the light
track does not fit.

## Verification

One Build session on Opus for each pull request, as `docs/plans/README.md` gives it: one Opus
owner, `just gates`, `codex-review pr rows-short-forms <base>`, one fix round, `codex-review
fix rows-short-forms <reviewed-head>`, and one Fable read of the whole diff. The base is `main`
for the first and `rows-short-forms/a-rows` for the second. The Build starts on the owner's
go, which covers both pull requests in order.

Every commit is under the owner's git identity as it stands, with no `Co-Authored-By` line, no
"Generated with" line and no model or tool named (hard rule 10). Each delegate's brief says so.

## Codex review

Codex reviewed this plan at `4da70b7` (`.codex-review/rows-short-forms-plan-4da70b76.md`) and
raised sixteen findings. The planning session confirmed each by the lines it cites, the fifth
and sixth also by runs of its own, and the eighth and eleventh by the comparison's code. It
revised the plan for all sixteen.

1. R7's test hashes the three data files alone. A change to a withheld reason moved
   `manifest.json`, `SHA256SUMS` and `latest.json` and left the test green. R7 and G4 gain the
   listing of every blob, and G4's planted change is that one.
2. `tests/shell/test_gather.py` imports all three loaders and `Refused`. It is in both file
   lists.
3. `tests/test_registry_data.py` reads `row["key"]`, and gave 57 problems on the short file.
   The first pull request adapts it and keeps what each of its tests detects.
4. Ruff's `TID251` is off outside the pure packages (`pyproject.toml`, line 57), so the ban on
   `pydantic.experimental` is a test.
5. `==` across two imports of one dataclass is `False`. "Across two revisions" compares text.
6. `tomllib.loads` raises a plain `ValueError` for an integer of 4,500 digits, which the hand
   loader catches and the comparison's loader did not. R5 and G1 hold the case.
7. R2 passed with the 57 keys written back and `key_part` cut. Its key rule no longer reads
   `key_part`, and a second test holds the positions file's own header and group keys.
8. R3 gains a `within` that is not the parent, and `since = ""` and `until = ""`, which the
   comparison's loader took as open ends.
9. The lock cannot show a direct dependency on pydantic, since typer brings it. R8 reads
   `packages/datadesk/pyproject.toml`.
10. Two tests G1 named build values and never call a loader. They stay in the core tests, and
    the loaders validate record by record so the catalog still gives a source three findings.
11. The comparison's loader formatted the derived key and parsed it, so the id `x|fund=y` gave
    two parts. The key is built with `RowKey.of`.
12. The loader listings are in design section 3.2, section 11.1 lists `tomllib` for the core,
    and the first head has two core loaders left. The table of design changes says each. Where
    step 7's `load_records` lives stays with the step 7 plan.
13. pydantic loads the plug-ins of installed packages, against section 8.7's second bullet.
    The bullet is reworded, a test holds that none is installed, and call 5 gives the owner the
    other choice.
14. The seam table called a replaced department one row. The Board of Revision of Taxes and
    the Office of Property Assessment are two ids, as are Fairmount Park, Recreation and their
    successor. The School line's label in one file is step 9's.
15. `gather_repo` ends in `case _` (follow-up 68-10), and `docs/progress.md` has it wait for
    the plan that next changes the file. G6 owns it.
16. A test that holds something unchanged cannot fail at its base. The check now asks such a
    test for a passing base, a passing head and one planted change.
