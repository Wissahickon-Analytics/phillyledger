# Build step 6 plan

Build step 6 of `docs/design.md` section 15 checks the 20 tables of Table P-1 that step 5 parses
and releases them. It builds the check DSL, the engine, coverage, acknowledgments and the gate
in the kit, and in `datadesk` the release rows, their proof, the provenance check, the
encoders, the manifest, the release plan and its executor. It is the first step that publishes,
so it is for the owner, who decides what goes out and lands each pull request, and for the
Build sessions. Nine pull requests stack in the order S6-A to S6-I.

The step's check: "every positions check evaluates in every edition. The gate passes for FY2022
to FY2026. The canary passes. Two runs give identical bytes. A hand-edited cell value is caught
by `verify_cell_provenance`. Every release row carries its column's description, and the
manifest carries the vocabulary with a definition per member; a release file with a value
outside it fails validation. The Q4 FY2024 quarter-end count and the FY2025 "Year-End Actual"
are one subject. Every cell matches the pinned gov-budget-data release by edition, row key and
column, or the difference is resolved on the page. Labeled fixtures for each layout tie a number
to its row label and fund caption. This step ships the files, the manifest and a checksum
command. Both the CSV and the Parquet file are read back, and their typed contents equal the
approved rows."

## Track

Full track (`docs/plans/README.md`, "Which track a step runs on"). The step decides every
published value, its label, the kit's public shape and the release protocol.

## What a look found

All of this is from November 28, 2026, at `1afa959`, on the 56 word fixtures of step 5. The
three scripts are throwaway and are not in the repository. Each count below was run twice, once
by a delegate and once by the planning session.

1. **All six checks of design section 5.1 pass in all 20 editions.** A script computed the six
   relations over the parsed tables with the rules of design section 8.2. It gave 5,476
   instances and 5,476 `PASS`: 1,174 for each of the four row checks, one for each row, 600
   for `civilian_plus_uniform`, three parents by ten columns in each edition, and 180 for
   `all_funds_total`, one total by nine columns in each edition. No instance is `FAIL`,
   `MISSING_OPERAND` or `MISSING_TOTAL`. No total or subtotal row lacks children. The script
   failed as it should on three planted changes. So no edition needs an acknowledgment.
2. **Every cell is a number.** All 11,740 cells are `Amount` (`docs/plans/step-05.md`, fact
   11). Every cell is in at least one check: the three fund splits cover nine columns of every
   row, and `variance` covers the tenth.
3. **The last release of the old repo is 2026.08.02, and it holds all 20 editions.** Its
   manifest has sha256 `1b9c558e6761e3384d63f9e564a0ff0699dfa17f4e06fea9d611ddaab942f638`. The
   old checkout holds the extracted release, untracked, under
   `output/release-publication-0.4.1-2026-10-17/consumer-cache/releases/2026.08.02/`. Its notes
   file `release-notes/data/2026.08.02.yml` is the newest in the old checkout. The step 5 plan
   named 2026.07.31, which lacks FY2026 Q4. That one is an older copy in the reader's cache.
   The release holds one Parquet file for each edition, one line for each cell, with
   `entity_id`, `entity_qualifier`, `column_role`, `column_tag`, `value` as a float and
   `value_text`. Its document shas are those of the old repo's cut PDFs.
4. **Every cell equals the old release.** A script matched each parsed cell to the old cell by
   edition, entity id and column: 1,174 rows, 11,740 cells, 11,740 equal, none on one side
   alone, and the printed text equal in each. It matched 1,150 rows by entity id. The other 24
   are the two ids of the note "What step 5 leaves for the step 6 plan":
   `phl_group_streets_sanitation` against the old `phl_rollup_streets_and_sanitation` in 16
   editions, and `phl_group_commerce_aviation` against the old `phl_dept_commerce` in 8. No row
   was matched by position. With its marks taken off, each old label equals `Label.text`.
5. **Thirty-six prior-year cells print another row's number.** In the four FY2024 editions
   the `Commerce` row prints 53, 637 and 690 in its prior-year columns, the June 2023 count of
   Commerce with Aviation, and the `Aviation (1)` row prints 0, 0 and 0. The footnote reads "In
   FY23 and prior, positions for the Department of Aviation was reported under the Department
   of Commerce." In the four FY2025 editions `Office of Education` prints 3, 0 and 3, the June
   2024 count of `Office of Children and Families`, a row that no FY2025 edition prints, and
   no page prints a note. Each of these numbers is also printed by the June edition before,
   on the row that held it then. `Streets` is not such a case: the FY2026 editions restate its
   prior year as 0, 674 and 674 and print 1,652, 0 and 1,652 for `Sanitation`.
6. **One row prints two values for one date.** `Managing Director's Office` prints 311, 115
   and 426 as its count of June 30, 2022 in the `2022-06-30` edition, and the four FY2023
   editions print 324, 115 and 439 as its prior year. The note "The FY2022 year-end of
   `Managing Director's Office` differs between editions" has the 16 cells.
7. **The FY2026 editions move positions between rows with no note.** `Managing Director's
   Office` prints 634 as its prior year and 493 as its count at `2025-09-30`, while `Office of
   Public Safety`, `Citizens Police Oversight Commission` and `Mayor's Office-Neighborhood
   Comm. Act. Ctrs.` first print, each with a prior year of 0.
8. **`Label.printed` holds the margin digits.** On the 14 rows of fact 9 of the step 5 plan
   it reads `2 5 First Judicial District`, with `line_no` `2 5`. A mark stays in it, as in
   `Human Services (1)`, and `Label.marks` holds `(1)`.
9. **What the code has.** `checkedtables/checks/` holds only `__init__.py`. `datadesk/core`
   has no `checks` or `release` folder and no `vintage.py`, and `phillyledger/manifest.py` is
   one docstring. `put_immutable`, `retried`, `CreateOnly`, `IfMatch` and `PreconditionFailed`
   exist, and the fake `DictStore` models etags and both conditions. `RepoSnapshot` lives in
   `shell/gather.py` and holds the catalog and the index. `parse_plan.py` holds `WordKey`,
   `word_key` and `WordJob`, and `run_parse.py` holds `extract_words` and `merged_document`.
   `Table.children(key)` gives a row's direct children. No package depends on pyarrow. No
   acknowledgment, reading, note or `TablePages` record exists for the 20 editions.
10. **`IfMatch` with an etag has never run against R2.** The owner gave no go for the store's
    contract suite on R2 at step 3 (`docs/plans/step-03.md`, answer 3). The pointer of a release
    moves by that condition.
11. **Three editions are named by an alias bound to their file**: `2021-09-30`, `2025-03-31`
    and `2025-06-30` (`data/registry/aliases/qcmr_positions.toml`).
12. **The owner has not seen the 37 definitions.** `DEFINITIONS` in `core/vocab.py` was written
    while he was away (`docs/deviations/step-05.md`, "The 37 definitions"). The manifest
    publishes each line.

## The owner's answers

The owner answered two questions in the Plan session on November 29, 2026. Each row quotes what
he was shown and the option he picked. Design section 16 holds them as decisions 22 and 23.

| # | What he was shown | His choice |
|---|---|---|
| 1 | "Step 6 plan, question 1 of 2. The release code writes `releases/<id>/...` and `releases/latest.json` to a bucket. The archive bucket is private and holds the PDFs. A positions release is a few megabytes. Where should the first release go?" The option: "You create one more R2 bucket and add DATADESK_R2_RELEASE_BUCKET to .env. The last pull request runs the store's contract suite against it once, since the pointer's If-Match has never run on R2, then runs one real release after your go in that session. Nothing is public. Its public address waits for step 13, with the reader." | "New private bucket (Recommended)" |
| 2 | "Step 6 plan, question 2 of 2. 36 prior-year cells of Table P-1 print another row's number. In the four FY2024 editions, Commerce prints 53, 637 and 690 as its prior year, the June 2023 count of Commerce with Aviation, and Aviation prints 0, 0 and 0, under the footnote "In FY23 and prior, positions for the Department of Aviation was reported under the Department of Commerce." In the four FY2025 editions, Office of Education prints 3, 0 and 3, the June 2024 count of Office of Children and Families, with no note. Each number also publishes from the June edition before, under the row that held it then. What should the release do with the 36 cells? (If Education and Children and Families are one entity under two names, say so under Other.)" The option: "The cells are parsed and checked but not written. A catalog record names the rows, columns and editions with its reason, and the manifest lists the record. A record that matches no cell blocks." | "Leave out all 36 (Recommended)" |

The other options of question 1 were a bucket that anyone can read from step 6, and no upload
at step 6, with the first real upload and the first `If-Match` on R2 left for step 13. The
other options of question 2 were to leave out the 24 cells of `Commerce` and `Aviation` and
publish the 12 of `Office of Education` as printed, and to publish all 36 under the row that
prints them, listed in the manifest as a known caveat.

He was not asked about the rest of this plan, and reads it with the Codex review. Four of its
choices decide what a reader of the release sees: `label_printed` drops the margin digits
(shape 8), the two values of fact 6 both publish, each canonical in its own window (shape 10),
the rows of fact 7 publish as printed, and the cross-edition checks wait for step 8 (shape 1).
The 37 definitions of fact 12 are his to read in S6-G.

## Clauses

Root tests are in `tests/`. "The 20 tables" are those that `table_of` in
`tests/test_qcmr_positions.py` gives from the word fixtures.

| # | Clause | Owner | Test that proves it |
|---|---|---|---|
| C1 | Every positions check evaluates in every edition | S6-B | `test_each_positions_check_evaluates_in_every_edition` in `tests/test_positions_checks.py` |
| C2 | The gate passes for FY2022 to FY2026 | S6-D | `test_the_gate_passes_for_each_of_the_20_editions` in `tests/test_positions_checks.py`, and `test_each_held_report_passes_its_gate` in `tests/test_held_reports.py`, which S6-I adds |
| C3 | The canary passes | S6-I | `test_the_canary_runs_from_bytes_to_a_release` in `tests/test_canary.py` |
| C4 | Two runs give identical bytes | S6-H | `test_release_bytes_are_deterministic` in `packages/datadesk/tests/core/test_release_plan.py` |
| C5 | A hand-edited cell value is caught by `verify_cell_provenance` | S6-D | `test_a_hand_edited_cell_value_is_caught` in `tests/test_positions_checks.py` |
| C6a | Every release row carries its column's description | S6-E | `test_every_release_row_carries_its_columns_description` in `tests/test_positions_release.py` |
| C6b | The manifest carries the vocabulary with a definition per member | S6-G | `test_the_manifest_defines_every_member_of_the_vocabulary` in `tests/test_positions_release.py` |
| C6c | A release file with a value outside it fails validation | S6-G | `test_a_release_file_with_a_value_outside_the_vocabulary_fails_validation` in `tests/test_positions_release.py` |
| C7 | The Q4 FY2024 quarter-end count and the FY2025 "Year-End Actual" are one subject | S6-E | `test_the_june_2024_count_and_the_fy2025_year_end_actual_are_one_subject` in `tests/test_positions_release.py` |
| C8 | Every cell matches the pinned gov-budget-data release by edition, row key and column, or the difference is resolved on the page | S6-F | `test_every_cell_matches_the_pinned_old_release` in `tests/test_positions_names.py` |
| C9 | Labeled fixtures for each layout tie a number to its row label and fund caption | S6-F | `test_each_labeled_cell_is_released_under_its_label_and_captions` in `tests/test_positions_names.py` |
| C10 | This step ships the files, the manifest and a checksum command | S6-I | `test_a_release_holds_its_files_its_manifest_and_a_checksum_list` and `test_the_checksum_command_accepts_the_release_and_refuses_a_changed_byte` in `tests/test_canary.py` |
| C11 | Both the CSV and the Parquet file are read back, and their typed contents equal the approved rows | S6-G | `test_the_csv_and_the_parquet_file_read_back_as_the_approved_rows` in `tests/test_positions_release.py` |
| L1 | From the step's list: the check DSL, with `checks_for` and its field of `TableEntry`, and the catalog rule on a check's operands | S6-A | `test_a_check_whose_operands_are_not_its_columns_fails_the_catalog_rules` in `tests/test_table_catalog.py`, and the pins of `Check` and `RowSel` in `test_closed_lists_are_pinned` |
| L2 | From the step's list: conditional writes and a two-writer test | S6-I | `test_a_slower_writer_cannot_move_the_pointer_back` and `test_two_writers_of_one_release_id_never_mix_their_files` in `packages/datadesk/tests/shell/test_run_release.py` |

C1's test runs `run_checks` on each of the 20 tables with `checks_for("p1_ten_columns",
period)`. It requires, for each of the six check ids, the instance counts of fact 1 for that
edition, every outcome `PASS`, and no coverage finding. A check that the engine skipped would
still leave every result a pass, and the counts stop that.

C2's first test builds a `ParsedDocument` for each edition from its fixtures and runs
`check_all` on the 20. It requires 20 gates, each passed, with no acknowledgment. Its second
test parses the whole reports of the held folder through `run_parse`, as
`test_each_held_report_parses_whole` does, and skips in CI. The S6-I owner records that run.

C5's test changes one `Amount.printed` in a copy of a parsed table, leaving its words as they
are. It requires one BLOCK finding from `verify_cell_provenance` that names the cell, and a
gate from `check_all` that does not pass. A second case gives a table the cells of another
edition (follow-up F069), and requires a finding for each.

C6a's test builds the release rows of the 20 tables. Each row must hold the `kind`, `version`,
`window`, `quantity`, `dims`, `how` and `derived_from` of its column's `MeasureSpec`, and the
ten columns must give ten different tuples of those seven fields. C7's test takes, for one
department, the row of `actual_total` in `2024-06-30` and the rows of `prior_total` in the
four FY2025 editions. The five must agree on `kind`, `version`, `quantity`, `dims`, `unit`,
`basis` and `period_end`, and the two columns must differ in `window`. The June row must be
canonical, and of the other four only that of `2025-06-30` (shape 10).

C8's test compares the cells of the 20 tables, before any cell is withheld, with
`docs/evidence/baseline/qcmr_positions_2026.08.02.tsv` (shape 17). It requires 11,740 pairs and
no cell on one side alone. C9's test reads `docs/evidence/labeled/qcmr_positions.tsv` and finds
each record's release row by the printed label and the two captions. C11's test encodes the
release rows of the 20 tables both ways, decodes each, and requires rows equal to the ones
encoded, field by field with their types.

## Shapes the design leaves open

The Build sessions skip `how` and `architect`, so this plan names what the design does not. The
pull request that builds a shape records it in `docs/design.md` and in
`docs/deviations/step-06.md` (hard rule 7).

1. **What step 6 leaves for a later step.** Each is built where it is first needed (design
   section 18.4), and the pull request named here says so in design section 15.
   - S6-D: cross-edition checks, `core/checks/series.py`, go to step 8 with the first
     cross-table check. No clause of step 6 needs one, they never block (decision 2), and
     `CellSel` cannot name an edition, so the kit's closed types would change for them.
   - S6-D: the acknowledgment loader and `load_records` go to step 7, with the first record
     (fact 1). `check_all` matches against no acknowledgment.
   - S6-D: the parse cache stays dropped (design section 18.4). So `ParseJob` has no
     `cache_key`, `gather_repo` computes no code tree sha, and `codec` gains nothing.
   - S6-E: the other two members of `VintagePolicy` go to step 10.
   - S6-H: the `registry` dataset of design section 7.2 goes to step 13, with the reader.
   - S6-I: `ocr_missing`, `OcrNeeded` and the comparison keys go to steps 7 and 8.
2. **Three cases the engine rules do not state.** A `ColumnSum`, `ChildrenSum` or `CellsEqual`
   whose total has no value, while every part has one and the parts sum to zero, is
   `MISSING_OPERAND`. An operand's `evidence` is `REVIEWED` for a reviewed `Amount`, else the
   cell's source, and `None` for a cell that is not an `Amount`. `report_rows` gives the
   header first and then one row for each result.
3. **`checks_for` of P-1** is the sketch of design section 5.1. `_ALL_COLUMNS` is the ten
   column names and `_FUND_COLUMNS` the nine without `over_under`. The catalog rule: where a
   `RowDifference` or a `Ratio` names a `Derived` column as its `result`, its operands are that
   column's `of`, in order. `catalog_problems` calls `checks_for` with the era's name and each
   scope's period.
4. **`RepoSnapshot` is a core value.** It moves to `core/context.py`, since `parse_context` and
   `check_all` are pure and read it, and gains `registry` and `rows`, the row schema sources.
   `gather_repo` loads them from the data folder and returns `RepoSnapshot | Refused`.
   `load_catalog` returns `SourceCatalog | Refused`. Both import `Refused` from
   `core/registry/load.py`, and each caller ends its `match` in `assert_never`. That is the
   type work that waited on `catalog.py` and `gather.py` (`docs/progress.md`). A store key, a
   URL, a `listed_at` stamp and `Rejection.reason` still wait: step 6 changes no signature that
   takes one. Code passes an `EditionKey`, and `id()` gives the text a row publishes.
5. **One parsed document.** `ParseJob(doc_sha256, table, word_keys)`. `parse_context(job,
   repo)` narrows the schema to the version and gives empty records, with the floor of
   decision 8 as a named constant. `run_parse_job(job, doc, ctx)` returns
   `ParsedDocument(version, table, doc, result)`, in `core/context.py`, and raises `ValueError`
   when the document's sha is not the job's and the context's (follow-up F064).
6. **`check_all(parsed, repo)` returns one `CheckedEdition` for each dataset and edition**:
   `dataset`, `version`, `parsed`, `report` and `gate`, sorted. The gate's findings are the
   BLOCK findings of the parse, of coverage and of `verify_cell_provenance`. An edition whose
   parse `Failed` has a gate that does not pass.
7. **`verify_cell_provenance` reads each cell again.** For each cell with words it takes those
   words from the document by ref, lexes them with the column's spec from the era's columns,
   applies a reading that names the cell, and compares the result with the cell. A cell that
   differs, or a ref of another file, is the BLOCK finding `provenance_mismatch`.
8. **What a release row prints.** `ReleaseRow` has the fields of design section 2.2.
   `label_printed` is the label's printed words without the line-number prefix, so `First
   Judicial District` and `Human Services (1)` (fact 8), as the old release has them (fact 4).
   `caption_printed` is `Column.caption`. `box` is the box that holds the cell's words, so
   `to_release_rows` also takes the document. `entity_status` is `linked` or `none` in a closed
   table. `bound_by` is `caption` for every cell of step 6, since no note and no `TablePages`
   record exists (fact 9), and step 7 gives it its inputs. An optional text field is `None` or
   not empty, which `ReleaseRow` checks. `to_release_rows` takes the dataset's id and its
   withheld cells, and not the `DatasetSpec`, so `release/rows.py` does not import the
   catalog. A subject's and a description's `dims` are sorted (follow-up F084).
9. **`DatasetSpec` and the cells it withholds.** `catalog.toml` gains `[[dataset]]` tables,
   and `SourceCatalog` holds them: `id`, `tables`, `vintage` and `withheld`. A `withheld` record
   holds `rows`, `columns`, `editions` and `reason` (answer 2). Such a cell is parsed and
   checked and not written, and the manifest lists the record. A record that matches no cell
   in an edition it names is the BLOCK finding `unused_record` on that edition's gate. The
   step 6 records name the 36 cells of fact 5: the three prior-year columns of
   `dept=phl_dept_commerce` and `dept=phl_dept_aviation` in the four FY2024 editions, with the
   footnote as the reason, and of `dept=phl_dept_office_of_education` in the four FY2025
   editions, with the equal June 2024 cells of `Office of Children and Families` as the reason.
10. **`is_canonical` as design section 6.4 gives it.** `select_canonical` groups stated rows
    by table, instance, row key, window and subject, and marks the row of the newest edition,
    by the edition's period end. So a June count and the next year's prior-year count are one
    subject in two windows, each canonical in its own, and a reader who filters on one window
    gets one series. The two values of fact 6 both publish, one in each window. A derived
    column groups by its `how`, its operands and its period. `VintagePolicy` has the one member
    `all_vintages`.
11. **The encoders and their decoders**, in `core/release/encode.py`: `encode_parquet`,
    `decode_parquet`, `encode_csv` and `decode_csv`, each over `ReleaseRow`, and
    `encode_checks` for the rows of `report_rows`. One Arrow schema, a column for each field
    in order: text as `string`, `value` and `scale` as `decimal128(38, 6)`, dates as `date32`,
    `value_year` and `page` as `int32`, `is_canonical` as `bool`. A value that does not fit
    raises, and nothing rounds. Dictionary encoding off, zstd, no statistics, and pyarrow
    pinned to one version in `datadesk`, since the file names its writer. In the CSV an empty
    field is `None` for an optional field and `""` for another. pyarrow, `csv` and `io` enter
    `datadesk.core` by name, and `tests/test_purity.py` and the table of design section 11.1
    change with them.
12. **The manifest**, in `phillyledger/manifest.py`, which imports the standard library alone.
    `Manifest` holds `format`, `format_version`, `release_id`, `created_at`, `previous`,
    `datasets`, `vocabulary`, `withheld` and `verify`. A `DatasetEntry` holds `id`, `editions`,
    `rows`, `vintage` and `files`, and a `FileEntry` holds `path`, `sha256`, `size`, `role` and
    `format`. `vocabulary` holds the six lists, each member with its definition, which
    `datadesk` fills from `DEFINITIONS`. `withheld` lists each blocked edition and each record
    of shape 9. `render_manifest` sorts keys, and `parse_manifest` of its output gives an equal
    `Manifest`. `vocabulary_problems(manifest, rows)` names each `kind`, `version`, `window`,
    `quantity`, `how` and dimension name that a row holds and the manifest lacks. The reader may
    not import the kit, so the module has its own `Sha256` with the kit's rule. `datadesk`
    depends on `phillyledger` and imports these names by name.
13. **A release is one folder and one pointer.** Under `releases/<release id>/`:
    `manifest.json`, `qcmr_positions.parquet`, `qcmr_positions.csv`,
    `qcmr_positions.checks.parquet` and `SHA256SUMS`. `SHA256SUMS` lists every other file as
    `<sha256>  <path>`, the form `shasum -a 256 -c SHA256SUMS` reads, and the manifest's
    `verify` field holds that command. `releases/latest.json` holds the release id and the
    manifest's sha. `ReleaseId` is a `str` with a rule, `YYYY.MM.DD` with an optional `.N`,
    since it is part of every key. `plan_release(inputs)` returns `ReleasePlanned(plan, blobs)`
    or `ReleaseBlocked(findings)`. `ReleaseInputs` holds `checked`, `datasets`, `previous`,
    `release_id`, `created_at` and `accepted_diff`. `previous` is `None` or
    `PreviousRelease(manifest, rows, pointer_etag)`. `ReleasePlan` holds `release_id`, `files`,
    `manifest`, `diff`, `withheld` and `pointer`. A blocked edition keeps the rows of the
    previous release, and is absent when it was never released (decision 7). `plan_release`
    decodes its own files and raises when they are not its rows or when `vocabulary_problems`
    names one. A `RowDiff` has a sha, and a key or entity change blocks unless `accepted_diff`
    is that sha.
14. **The executor and the commands.** `Deps` gains `cache` and `public`, a store bound to the
    release bucket that `DATADESK_R2_RELEASE_BUCKET` names (answer 1), a variable that
    `datadesk release` alone requires. The bucket is private, and files are staged in the
    archive bucket. `run_release` is the sketch of design section 4.5, each put through
    `retried`. When the pointer's put raises `PreconditionFailed` and `latest.json` already
    holds the new pointer, the move is done, since a lost reply looks the same. Otherwise the
    error stands and the owner plans again. A release id names one set of bytes: a second run
    with the same id and another `created_at` stops at the staged manifest, before the
    pointer, and the owner takes a new id. `load_previous_release` reads the pointer's etag
    before and after its body and reads again when they differ. `plan_parse(snapshot)` gives
    one `ParseJob` for each current version and table of its series, and one whole-document
    `WordJob` for each version whose key the cache lacks. `run_parse(deps, repo)` returns the
    parsed documents, and `extract_words` hashes the bytes it reads and stops on another sha
    (the note "`extract_words` never hashes the bytes it reads"). `datadesk check` prints each
    edition's gate and exits 1 when one does not pass. `datadesk release <release id>` prints
    the plan and writes nothing. With `--publish` it runs `run_release`, and `--accept-diff
    <sha>` accepts a diff.
15. **The canary runs on fakes in CI.** PDFs are not in git, so it cannot fetch real bytes. It
    copies the data folder with an empty index, fetches two stand-in files from the fake HTTP,
    and reads their words from a fake reader that gives the fixture pages of `2026-03-31` and
    `2026-06-30` under the stand-in shas. No alias names those two editions by file (fact 11).
    It then runs `run_parse`, `check_all`, `plan_release` and `run_release` into a `DictStore`
    and compares the manifest with `tests/golden/canary_manifest.json`. That file holds each
    data file's sha, so the test also holds the Parquet bytes equal on every machine that runs
    it.
16. **The two-writer tests**, on `DictStore`, `FlakyStore` and `LostReplyStore`. Two writers
    with two ids and one pointer etag: the first moves the pointer, the second's move raises
    `PreconditionFailed`, and `latest.json` names the first, whose files are all there. Two
    writers with one id and different bytes: the second stops at staging and the pointer does
    not move. A put whose reply is lost is tried again and the release completes once.
17. **The two evidence files of S6-F.** `docs/evidence/baseline/qcmr_positions_2026.08.02.tsv`
    holds one line for each of the 1,174 rows: the edition, the old `entity_id` and
    `entity_qualifier`, the old label and the ten `value_text` cells in the order of the new
    columns. A test that skips in CI rebuilds it from the folder that `DATADESK_OLD_RELEASE`
    names, after checking the manifest sha of fact 3, and compares the bytes. C8's test holds
    the mapping of fact 4, with the two renamed ids as a literal table. The labeled file holds
    one line for each cell: `edition`, `sha256`, `page`, `under`, `row_label`, `group_caption`,
    `fund_caption`, `value` and `read_by`. It is read from pages rendered at 200 dpi by
    `datadesk crops`, never from extracted words. It covers both grid pages of `2021-09-30` and
    `2026-06-30`, three rows of each page with all ten cells, a `Civilian` row and `TOTAL ALL
    FUNDS` among them: 120 cells. The owner looks at the four rendered pages beside the file
    before S6-F lands, as he did for the row crops of step 4.

## Pull requests

One GitHub stack, bottom first. Each pull request also touches `docs/design.md`,
`docs/deviations/step-06.md`, `docs/progress.md` and `docs/plan-notes.md` for what it builds,
the field and list pins of `packages/checkedtables/tests/test_library_shape.py` for the kit
types it creates, `tests/test_purity.py` for the outside names its pure modules import, and the
root `pyproject.toml` when import-linter needs a new module named. Paths below drop `packages/`
and the `src` folders.

### S6-A, `step-06/a-check-dsl`: the check DSL and the positions checks

Builds on `main`. `feat(checkedtables): declare checks as six closed relations`.

- Files: `checkedtables/checks/dsl.py`, its tests, `datadesk/core/tables/qcmr_positions.py` for
  `checks_for`, `datadesk/core/tables/catalog.py`, `tests/test_table_catalog.py`.
- Owns L1. Builds the DSL as design section 2.1 gives it, with shape 3. Proves: a duplicate
  check id is refused, `add` fills a missing tolerance from the default, and `bound_of` gives
  the three bounds. Pins `Check` and `RowSel`. Shows L1's test failing on a copy of the entry
  whose `variance` names `prior_total`.

### S6-B, `step-06/b-engine`: the engine and coverage

Builds on S6-A. `feat(checkedtables): evaluate declared checks and report what none covers`.

- Files: `checkedtables/checks/engine.py`, `coverage.py`, their tests,
  `tests/test_positions_checks.py`.
- Owns C1. Builds design sections 2.1, 3.1 and 8.2, with shape 2. Proves by example each
  outcome of section 8.2 and each of the three coverage findings, with
  `test_unevaluated_check_blocks` of design section 11.3. Proves with Hypothesis that a total
  row is never one of its own parts for every `RowSel` case, and that every total or subtotal
  of an assembled table has children, holds no `Amount`, or is named by a `ColumnSum` or a
  `CellsEqual` (the note "A total with no parts").

### S6-C, `step-06/c-gate`: acknowledgments, the gate and the report

Builds on S6-B. `feat(checkedtables): match acknowledgments to failures and gate an edition`.

- Files: `checkedtables/checks/acks.py`, `report.py`, their tests.
- Builds design sections 2.1, 3.1, 8.3 and 8.4 on values the tests build. Proves each of the
  seven lists of `Gate`, `test_ack_on_an_occurrence_key_is_refused`, and with Hypothesis that
  unrelated rows above a failing row, and any order of acknowledgments or results, leave the
  gate unchanged. `render_text` and `report_rows` are proven on one report with a pass, a
  covered failure and an open one.

### S6-D, `step-06/d-check-all`: one gate for each edition

Builds on S6-C. `feat(datadesk): check each edition and gate it`.

- Files: `datadesk/core/context.py`, `parse_plan.py`, `checks/run.py`, `release/provenance.py`,
  `catalog.py` for `Refused`, `datadesk/shell/gather.py`, `cli.py` for the moved type, their
  tests, `tests/test_positions_checks.py`.
- Owns C2's first test and C5. Builds shapes 1, 4, 5, 6 and 7. Proves on built pages that a
  wrong sha stops `run_parse_job`, that a parse that `Failed` gives a gate that does not
  pass, and that a coverage finding blocks its own edition and no other.

### S6-E, `step-06/e-release-rows`: what a release row says

Builds on S6-D. `feat(datadesk): turn a checked table into release rows`.

- Files: `datadesk/core/release/rows.py`, `proof.py`, `vintage.py`, `catalog.py`,
  `measures.py` for F084, `datadesk/data/catalog.toml`, their tests,
  `tests/test_positions_release.py`.
- Owns C6a and C7. Builds shapes 8, 9 and 10. Proves each row of the proof table of design
  section 8.3 on built reports, with `acknowledged` over a pass. Proves on the 20 tables:
  11,704 rows, which is 11,740 less the 36 withheld cells, every proof `arithmetic`, every
  `bound_by` `caption`, the 14 labels of fact 8 without their digits, and each withheld
  record used.

### S6-F, `step-06/f-names`: evidence that each number has the right name

Builds on S6-E. `test(datadesk): hold each cell to the old release and to labeled pages`.

- Files: the two evidence files of shape 17, `tests/test_positions_names.py`.
- Owns C8 and C9. Tests and evidence alone. Shows C8's test failing on one changed value and on
  one dropped row of a copy of the baseline. Stops for the owner's look at the rendered pages.

### S6-G, `step-06/g-files`: the manifest and the two file formats

Builds on S6-F. `feat(phillyledger): define the release manifest and encode the rows`.

- Files: `phillyledger/manifest.py`, its tests, `datadesk/core/release/encode.py`, its tests,
  `datadesk/pyproject.toml`, `uv.lock`, `tests/test_positions_release.py`.
- Owns C6b, C6c and C11. Builds shapes 11 and 12. Proves with Hypothesis that any rows read
  back equal from both formats, and that equal rows encode to equal bytes. C6b's test requires
  the manifest's vocabulary to equal the six lists with their 37 definitions. The pull request
  text shows the owner the 37 lines (fact 12).

### S6-H, `step-06/h-plan`: the release plan

Builds on S6-G. `feat(datadesk): plan a release from checked editions`.

- Files: `datadesk/core/release/diff.py`, `plan.py`, their tests.
- Owns C4. Builds shape 13. Proves on built editions: a blocked edition keeps its previous
  rows, and is absent when it had none. A key change and an entity change each block, and each
  passes with the diff's sha. The plan of a first release has no previous and a pointer that
  must not exist. `SHA256SUMS` names every other file with its sha.

### S6-I, `step-06/i-release`: the executor, the commands and the canary

Builds on S6-H. `feat(datadesk): stage a release, verify it and move the pointer`.

- Files: `datadesk/core/parse_plan.py`, `datadesk/shell/run_parse.py`, `run_release.py`,
  `ports.py`, `settings.py`, `report.py`, `cli.py`, `tests/shell/fakes.py`, their tests,
  `tests/test_canary.py`, `tests/golden/canary_manifest.json`, `tests/test_held_reports.py`,
  `CLAUDE.md` for the two commands.
- Owns C3, C10, L2 and C2's second test. Builds shapes 14, 15 and 16.
- Runs, each recorded in the pull request, and each after the owner's go in that session: the
  store's contract suite against the release bucket (fact 10), C2's second test on the held
  folder, `datadesk release <id>` as a plan, and then with `--publish`.
- Sets the step's row in `docs/progress.md`.

## Risks to probe

1. **Parquet bytes may differ between machines.** The golden manifest of shape 15 runs on
   Linux under Python 3.12 and 3.14 and on the owner's Mac. If zstd differs, S6-G writes with
   no compression and says so.
2. **pyarrow in the gates.** It must install under `exclude-newer` on both Pythons, pass
   `ty check` as imported by name, and keep the purity pin. A failure here stops S6-G for the
   owner, since design section 3.2 puts the encoder in the core.
3. **`IfMatch` on R2** (fact 10). S6-I runs the contract suite before the first real release.
   A refusal that R2 words another way would show there.
4. **The first whole run.** `run_parse` reads 20 whole reports into an empty cache. The time
   is recorded in S6-I, and no budget is set.
5. **The labeled file is read by an agent** from images. The owner's look at four pages is the
   second reader, and fact 4, that every cell equals the old release, is the third.
6. **Codex's sandbox reads neither R2, the held folder nor the old release.** The owner agent
   records those runs (`docs/plans/README.md`, "How a pull request is verified").
7. **Sizes.** Design section 12 estimates 930 lines for the five kit modules, which takes the
   kit from 1,663 to about 2,600 of its 3,800, and about 1,300 for the `datadesk` modules of
   this step. S6-D, S6-E and S6-I are the largest diffs.

## Notes this plan leaves

`docs/plan-notes.md` changes with the pull requests. S6-I removes "`extract_words` never
hashes the bytes it reads", and each pull request removes the parts of "What step 5 leaves for
the step 6 plan" that it builds. New notes: for step 7, the acknowledgment loader, whose file
names hold an edition id with colons, the inputs of `bound_by`, and whether fact 7 is a seam.
For step 8, the cross-edition checks, with the gap in `CellSel` and the 16 cells of fact 6. For
step 13, the `registry` dataset and the public address of the release bucket. The note "Formal
verification skill, deferred to step 6" stays until S6-I lands, when the owner types
`/pstack:create-formal-verification-skill`. Shape 14 answers its open question: a retry with a
new time stops at the staged manifest. After step 6 Codex reviews the whole design against the
code (`CLAUDE.md`).
