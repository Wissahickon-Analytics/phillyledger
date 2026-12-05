# Step 6: deviations from the design

What step 6 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact, shape and answer numbers refer
to `docs/plans/step-06.md`.

- **Three decisions on the first release** (November 29, 2026, the Plan run). Design section
  4.5 left the release bucket to the step that builds the release, and the note "What step 5
  leaves for the step 6 plan" left it the prior-year columns of `Commerce` and `Office of
  Education`. Read from the 56 word fixtures, 36 prior-year cells print a number that is not
  their row's (fact 5). The owner chose "New private bucket (Recommended)" (answer 1, decision
  22) and "Leave out all 36 (Recommended)" (answer 2, decision 23). One sentence he was shown
  was wrong for Aviation's 12 cells, which the Codex review of the plan found, and shown the
  correction he answered "Answer stands (Recommended)" (answer 3). The design has
  cross-edition checks in the release's report (section 6.4), and `CellSel` cannot name an
  edition. He chose "Step 8, as planned (Recommended)" (answer 4, decision 24). The pull
  requests that build these, S6-D, S6-E and S6-I, change sections 2.2, 3.2, 4, 4.5, 6.4 and
  15. Design section 16.
- **S6-A built the check DSL as given** (November 29, 2026, S6-A). `checks/dsl.py`, `checks_for`
  of Table P-1 and the `checks_for` field of `TableEntry` keep every name, field, default and
  signature of design sections 2.1, 2.2 and 5.1. The design left two points of the catalog rule
  on a check's operands open. Shape 3 settles the first. A `RowDifference` or `Ratio` whose
  result is a derived column reads that column's `of` in order. S6-A chose the second. The rule
  reads a `FirstPresent` operand as the first of its columns that the scope prints, because the
  catalog test has a scope and no table, and section 8.2 resolves it that way on a table. No
  table of the catalog uses `FirstPresent` yet. With the real `variance` reading `prior_total`,
  `test_every_table_of_the_catalog_keeps_the_catalog_rules` fails. Design sections 2.2, 5.1 and
  11.2.
- **S6-B built the engine and coverage, and settled what the design left open** (November 29,
  2026, S6-B). `checks/engine.py` and `checks/coverage.py` keep every name, field and signature
  of design sections 2.1 and 3.1, but one. `Operand.cell` is the `StrEnum` `CellKind` and not a
  `str`, since `CLAUDE.md` (Code) gives a closed list a `StrEnum`. Its six values are the
  design's strings, and section 11.4 does not pin it. Shape 2 is built as the plan gives it, for
  an operand's evidence and for a column total with no value over parts that sum to zero. The
  design left five cases open, and the build chose these. A `CellsEqual` runs once in each file
  whose tables hold its cells, since a `CellSel` names no file. Its first left cell is the total
  and the key, its other left cells are taken away, and its scope is the tables its cells name.
  A `Ratio` over a zero denominator is `MISSING_OPERAND`. A column, a total row or a cell that
  the table lacks gives no instance. A parent is never one of its own children, and
  `total_without_parts` reads a row's children the same way. A row that any left cell of a
  `CellsEqual` names is named as a total. The tests of
  `packages/checkedtables/tests/test_check_engine.py` and `test_check_coverage.py` hold each
  rule, and `test_each_positions_check_evaluates_in_every_edition` gives the 5,476 results of
  fact 1. The Codex review of the pull request ran the engine at a caller's precision of 4, and
  the June 2026 TOTAL ALL FUNDS row, where 22,712 and 6,549 make 29,261, failed. The engine now
  computes in decimal contexts it owns, exact but for a `Ratio`'s quotient of 28 digits, and
  `test_the_callers_decimal_context_changes_no_result_and_gains_no_flag` holds it. Follow-ups 4
  and 7 of pull request 64 stay open. Two `CellsEqual` checks of one id with one first left cell
  give two results of one key, and coverage counts the result of either for both. Design sections
  2.1, 3.1, 8.2 and 12.1.
- **S6-C built the gate and the report, and settled what the design left open** (November 30,
  2026, S6-C). `checks/acks.py` and `checks/report.py` keep every name, field and signature of
  design sections 2.1 and 3.1. Section 8.4 said a different residual or total page mismatches,
  and sections 2.1 and 18.1 pin each operand, so the matcher compares the operands too and 8.4
  now says so. `test_operands_that_change_by_amounts_that_cancel_reopen_the_failure` changes 40
  and 50 to 45 and 45 under one residual, and the expectation is `mismatched`. The build chose
  six more rules, and section 8.4 holds each. An operand is the `str` of its row key, its column
  and its printed `Decimal` in fixed point, sign kept, or its `CellKind` value when it has none,
  with the total first and the parts sorted
  (`test_an_operand_with_no_value_is_named_by_its_cell_kind_and_parts_are_sorted`). A
  `FailureKey` may hold a `None` row or column (follow-up 9 of pull request 65), so the gate
  sorts by a key of its own that puts `None` first, and `FailureKey` is unchanged
  (`test_an_expectation_with_no_row_or_column_is_unused_and_sorts_before_keyed_ones`). Scope
  bounds failures, expectations and refusals alike, so one edition's bad record blocks that
  edition alone. A finding names its document by the sha8 that opens its subject, and one that
  names none blocks every gate, since dropping it would let a BLOCK finding pass in silence
  (`test_block_findings_go_to_the_gate_unless_they_name_another_document`). A double-covered
  failure is not in `covered`, since `covered` holds one acknowledgment id for each failure. Two
  failures in scope with one key raise `ValueError`, since a dictionary index would keep one and
  drop the other. Follow-up 3 of pull request 65 can give a report two results of one key. For
  `report_rows` the header names the fields of `FailureKey`, then `outcome`, `severity`,
  `residual`, `bound`, `page`, `n_parts` and `acknowledgment`. `None` and an uncovered result give
  "" (`test_report_rows_give_the_header_then_one_row_for_each_result`,
  `test_no_report_row_holds_an_operands_value`). Each `Decimal` in an operand, a row or the text
  is written by `format(value, "f")`, since `str` reads the caller's decimal context, where
  `capitals = 0` turned a covered failure into a mismatch
  (`test_the_callers_decimal_context_changes_no_gate_row_or_text`). Design sections 2.1, 3.1, 8.3
  and 8.4.
- **S6-D built one gate for each edition, and settled what the design left open** (November 30,
  2026, S6-D). Shapes 1, 4, 5, 6 and 7 are built as the plan gives them. `RepoSnapshot` moves to
  `core/context.py` with `registry` and `rows`, and `gather_repo` and `load_catalog` return
  `Refused`. `ParseJob` loses `compare_keys` and `cache_key`, and `run_parse_job` loses its
  `compare` document and returns a `ParsedDocument`. Step 8 adds the compared source back. The
  build chose six rules. `gather_repo` refuses a checkout with no registry or rows folder, and
  reads each `<table>.toml` as that table's schema, so the shell tests' checkouts copy both
  folders. `ParsedDocument` refuses words or a table of another file, and a table of another
  name. `check_all` runs each edition's checks on that edition's tables alone (follow-up 2 of
  pull request 67, `test_no_edition_s_report_holds_another_edition_s_results`). It gives a parse
  with no table the BLOCK finding `no_table`, since a check set whose name matches no table gives
  an empty report with no finding (follow-up 17 of pull request 65,
  `test_an_edition_whose_parse_gives_no_table_does_not_pass`). It raises `ValueError` for two
  files of one edition, since a `CheckedEdition` has one version. Its report holds the BLOCK
  findings of the parse and of provenance beside coverage's, since `match_acknowledgments` reads
  a gate's findings from the report. `verify_cell_provenance` keeps the design's signature. It
  finds a reading by the id the cell names, not by its box, and applies no dash rule and no
  confidence floor, so a cell that either one changed would be a mismatch. No P-1 cell has a
  dash, a reading or an OCR word, and `docs/plan-notes.md` leaves the rest to steps 7 and 9. A
  ref of another file names no word of the document, so it gives the finding of a ref that
  names no word, and a separate check for it caught nothing more. P-1 gives one table
  for each file, so `check_all` settles none of follow-ups 2 and 3 of pull request 65 or 3 and 7
  of pull request 67. Design sections 2.1, 2.2, 3.2, 4, 4.4, 4.5, 10, 11.3, 12 and 15.
- **S6-E built the release rows, their proof, the canonical choice and the withheld cells, and
  settled what the design left open** (November 30, 2026, S6-E). Shapes 8, 9 and 10 are built as
  the plan gives them, and F084 with them. `to_release_rows` takes the dataset's id, the
  document and the withheld cells, as shape 8 says, and a `Scope` in place of the
  `DocumentVersion`, since `period_of` reads the scope that the measures were built for and the
  scope gives the edition. `Proof` moves to `release/proof.py` beside `CellProof` and
  `ProofMap`. `ReleaseRow` takes the closed lists that exist for its fields, as `CLAUDE.md`
  (Code) asks: `RowKind`, `EntityStatus`, `Version`, `Window`, `Quantity`, `How`, `Basis`,
  `Reading` and `SourceKind`. `kind` stays a `str` that is a `Kind` value or `derived` (fact 13),
  checked in its constructor. The build chose these rules, and the design holds each. A
  `name=value` list joins with `|` as a row key does, a list of names with `,` as
  `derived_from` does, and a label's marks with a space. `value` is multiplied in a decimal context
  the function owns (`test_the_caller_s_decimal_context_changes_no_value`). A cell to publish that
  is not an `Amount` raises `ValueError`, since every P-1 cell is one (fact 2) and no step has
  shaped another row. `acknowledged` wins first, a cell in an open failure and no `PASS` is
  `unchecked`, and `check_ids` names the checks with a `PASS` that reads the cell
  (`test_each_amount_gets_the_proof_of_the_checks_that_read_it`). `select_canonical` reads the
  edition's period end from `edition_id` and raises for two rows of one group whose editions end
  on one day. A withheld record must match every cell it names in each edition it names, so a
  record that names two rows stops an edition that lacks one of them
  (`test_a_withheld_cell_that_an_edition_lacks_stops_that_edition_s_gate_alone`). A record that
  names an edition the index lacks is `unused_record` on every gate of the dataset, since no
  gate would otherwise see it (`test_a_withheld_record_that_names_an_edition_the_index_lacks_stops_every_gate`).
  `check_all` raises `KeyError` for a table whose dataset the catalog lacks. Design sections
  2.2, 3.2, 6.4, 8.3, 11.4, 12 and 15.
- **A quarter-end count's `value_year` is its fiscal year (decision 25)** (November 30, 2026, the
  S6-E fix round). The S6-E build gave a `quarter` window the calendar year of its period end. Asked
  which year a September or December quarter-end count publishes, the owner answered "Fiscal year".
  So `quarter`, `fiscal_ytd` and `fiscal_year` take the City's fiscal year of the period end, and
  the other windows keep the calendar year as built, which no decision covers. On the 20 tables
  1,764 of the 11,704 rows change, the three `actual_*` columns in the 10 September and December
  editions, and the September 30, 2024 count of `2024-09-30` publishes 2025
  (`test_every_release_row_publishes_the_fiscal_year_of_its_period_end`). The old release 2026.08.02
  gives each of its 3,522 quarter-end counts in the 20 editions the edition's fiscal year, 1,764 of
  them in September and December editions. Its `qcmr_positions` profile sets no `value_year_basis`,
  so it takes the default `"document"`
  (`packages/gov-budget-etl/src/gov_budget_etl/semantics.py:949` in `../gov-budget-data`), which
  uses the document's fiscal year (`normalization.py:824`). Design sections 2.2 and 16.
- **S6-F built the manifest and the two file formats, and settled what the design left open**
  (November 30, 2026, S6-F). Shapes 11 and 12 are built as the plan gives them. The design gave
  `encode_parquet` and `encode_csv` alone, and `render_manifest` and `parse_manifest` with no
  types. `encode.py` adds the two decoders, `encode_checks` and `release_vocabulary`, which S6-H's
  `plan_release` calls. `manifest.py` adds `Sha256`, `ReleaseId` (shape 13 gives its rule, and
  the reader must check the field too, so it lives here and S6-H imports it), `FileRole`,
  `FileFormat`, `Vocabulary`, `BlockedEdition`, `WithheldCells`, `WithheldEntries` and
  `VocabularyProblem`. `vocabulary_problems` takes rows as a reader reads them from a file, a
  field name to its text, since the reader cannot import `ReleaseRow`. The encoders take an
  `Iterable` where the design gave a `Sequence`. Design section 10 said release rows sort "by
  table then key", section 3.2 that `select_canonical` keeps "the order given", and
  `to_release_rows` gives a table's printed order (follow-up 6 of pull request 69). The build
  chose one rule for files alone: each file holds its rows sorted by the key of `diff_rows`, and
  its encoder refuses two rows of one key, so the bytes depend only on the set of rows. It costs
  a reader the printed order of the rows. `test_equal_rows_in_any_order_encode_to_equal_bytes`
  holds it. The build chose these too, and none is a decision of the owner: in the CSV a decimal
  is written in plain digits with no trailing zero after the point and "0" for zero, a date as
  ISO 8601 and a bool as `true` or `false`; a value fits when it is finite with at most 6 digits
  after the point and 32 before it, and both encoders refuse the rest and a lone surrogate, which
  UTF-8 cannot write; the manifest's `format` is "phillyledger-release" at `format_version` 1;
  `created_at` is a `datetime` in UTC, written as "2026-11-30T12:00:00Z"; the JSON has two
  spaces to a level and a final newline; `vocabulary` is an object of the six lists, each a
  member to its definition; `withheld` is an object of `editions` and `cells`; `role` and
  `format` of a file are closed lists; and only the optional fields of a row are nullable in the
  Parquet file. The 38th definition, `DERIVED_DEFINITION`, is new, and the owner has read none of
  the 38 (fact 12). `pyarrow` 26.0.1, `csv`, `io`, `itertools` and `phillyledger.manifest`
  enter `datadesk.core` by name, and the purity scan now covers `phillyledger.manifest`, which
  imports the standard library alone. A new import contract keeps `datadesk` from
  `phillyledger.api` and `phillyledger._shell`. Design sections 2.2, 3.2, 3.3, 10, 11.1, 12.2,
  12.3 and 12.5.
- **The Parquet encoder stays in the core, with libarrow's own reads of the environment as a
  named exception (decision 26)** (November 30, 2026, the S6-F fix round). Codex found that
  `encode_parquet` and `encode_checks` read `PYARROW_IGNORE_TIMEZONE` through pyarrow's
  conversion of Python values, which hard rule 3 forbids in `datadesk.core`. The fix round builds
  each column from bytes and reads the file with `ParquetFile`, so no Python code of the encoders
  reads the environment. libarrow's C++ code still reads settings of its own from the
  environment, such as the memory pool, the CPU instruction level and the thread count, and no
  Python code can remove those reads. The owner chose to keep the encoder in the core with those
  reads as a named exception (decision 26). Both pinned shas of
  `test_the_parquet_bytes_of_fixed_rows_are_pinned` came out the same in six runs of seven
  settings, which `docs/plan-notes.md` lists. Design sections 11.1 and 16.
- **The S6-F fix round cut two sentences of the design** (November 30, 2026, the S6-F fix
  round). The 38th definition said the publisher computed a derived value "from other columns
  of its row". A share's whole is in another row (BSALES-Q39, and the prototype's
  `Derived(How.SHARE, of=("local_tax",))` in `docs/prototype/vocab/tables.py`), so
  `DERIVED_DEFINITION` now reads "A value the publisher computed from other values, as how and
  derived_from say." C6b's literal holds it. Section 10
  gave two rules for the order of release rows: every tuple a core function returns is sorted by
  a declared key, rows by table then key, and `to_release_rows` and `select_canonical` keep the
  order given. Both sentences are cut, so the file rule is the one rule for release rows, and
  `to_release_rows` and `select_canonical` are unchanged. Design sections 2.2 and 10.
- **S6-G built the two evidence files of shape 17, and settled what the plan left open**
  (November 30, 2026, S6-G). `docs/evidence/baseline/qcmr_positions_2026.08.02.tsv` writes each
  edition as its new id, `qcmr:2021-09-30:none` for the old `qcmr_positions_fy22_q1`. Its header
  is `edition`, `entity_id`, `entity_qualifier` and `label`, then the ten new column names, which
  a literal table in `tests/test_positions_names.py` maps from the old `column_role` and
  `column_tag`. An empty `entity_qualifier` stands for none. The lines run in the order of the
  editions and then of the old `row_index`, which is the printed order. C8 maps a row to its old
  id and qualifier from its published key alone, never from an entity: `dept=<id>` and
  `breakdown=<qualifier>|dept=<id>` give that id, and literals give `line=total_all_funds` and the
  two group keys theirs. In C9 a row's `under` is the `label_printed` of its parent, and is empty
  for the root and for a row under the root. Every `group_caption` of the labeled file starts
  with `FISCAL YEAR` and a year, which `caption_printed` lacks, since it starts at the line its
  caption regex matches. So a column holds a record's captions when its `caption_printed`
  equals the record's `group_caption` without its leading `FISCAL YEAR` and year, then the
  `fund_caption`, with each run of whitespace read as one space. The test also requires that
  year to be the row's `value_year`. A printed count is read as digits in comma groups of three,
  negative in parentheses. `test_the_baseline_is_the_pinned_old_release` rebuilt the committed
  file byte for byte from the old release. The design does not change.
- **S6-H built the release plan, and settled what the plan left open** (December 1, 2026, S6-H).
  Shape 13 is built as the plan gives it, in `core/release/diff.py` and `core/release/plan.py`.
  `ReleaseInputs` takes `datasets` and `created_at` where design section 4.5 had `now`, and
  `accepted_diff` is a `Sha256 | None` and `RowDiff.sha` a `Sha256`, both of
  `phillyledger.manifest`, since every sha of a release ends in the manifest, `SHA256SUMS` or
  `latest.json`. The pointer is `PointerMove(key, new_sha256, precondition)`, and the
  precondition is the closed union `PointerAbsent | PointerAt(etag)`, so the executor matches it
  to `CreateOnly` or `IfMatch(etag)` and ends in `assert_never`. `previous_etag` is gone. A
  `RowDiff` lists `RowChange(key, before, after)` values, keyed by `ReleaseKey`, each side a
  `RowState(value, entity_id)` or None where that release has no row of the key. `ReleaseFile`
  names each file of the folder. `ReleaseInputs` refuses a dataset or an edition given twice,
  and an edition or a previous row of a dataset it does not give. No closed list is added. The
  purity pin gains `datetime.datetime` and 14 names of `phillyledger.manifest`, so the modules
  of design section 11.1 do not change. Design sections 3.2, 4.5, 7.3, 10, 11.1, 11.3, 12.3
  and 15.
- **The publishing calls of S6-H** (December 1, 2026, S6-H). The build chose these, and none is
  a decision of the owner. "A document present in both releases" is an edition, `(dataset,
  edition_id)`. `ReleaseRow` holds `doc_sha256`, but by edition a new file of an edition is still
  compared with the old one, which blocks more. In an edition both releases hold, a key on one
  side alone is `key_changed`, and the keys of an edition one release alone holds are `added` or
  `removed` (`test_diff_rows_puts_each_changed_key_in_its_list`). Only `key_changed` and
  `entity_changed` block (`test_a_value_change_and_an_added_edition_never_block`). `RowDiff.sha`
  is the sha256 of JSON with no spaces of the five lists, each sorted by key, a value written in
  plain digits with no trailing zero after the point by `format(value, "f")`, which reads no
  decimal context (`test_the_sha_is_the_sha256_of_the_diff_s_one_text`,
  `test_the_sha_writes_a_value_in_one_form_whatever_its_exponent`). So the diff of rows read
  back from the CSV against the same rows read back from the Parquet file is empty, and a diff's
  sha is one whichever decoder gave the previous rows (follow-up 16 of pull request 70,
  `test_rows_read_back_from_the_csv_and_the_parquet_file_have_an_empty_diff_and_one_sha`). An
  `accepted_diff` that is not the diff's sha blocks even when nothing needs acceptance, as an
  unused record blocks. Every edition whose gate does not pass is in `withheld.editions`, and
  every `Withheld` record of each dataset is in `withheld.cells` with its dataset. A previous
  edition that this run does not release keeps its rows, whether its gate failed or `checked`
  lacks it, since only a `Withdrawal` removes published rows. The checks file holds the
  `report_rows` of the editions whose rows this run releases, the header once, editions by id,
  and `DatasetEntry.checks` the ids of their checks. `latest.json` is JSON of `release_id` and
  `manifest_sha256` with sorted keys, two spaces to a level and a final newline. `SHA256SUMS`
  lists the manifest and every data file, sorted by path. The plan's files are sorted by path.
  A kept row of a cell its dataset now withholds is dropped, and the dropped key is a
  `key_changed` that needs acceptance
  (`test_a_kept_row_of_a_withheld_cell_is_not_written_and_its_removal_needs_acceptance`). The
  previous release's id blocks as `release_id_taken`, and a release in which no dataset has a
  row as `release_without_rows`, since it has nothing to release. A dataset with no row is
  absent from the release, with no entry and no files, and its blocked editions and `Withheld`
  records are still listed, since design section 4.5 has the others release and decision 7 has
  an edition never released absent
  (`test_a_dataset_with_no_rows_is_absent_and_its_blocked_edition_is_withheld`). Each table's
  scope is built with no notes, since none exists until step 7. Design sections 3.2 and 4.5.
- **C4 runs in three processes on five editions, and the 20 tables get a test of their own**
  (December 1, 2026, S6-H). `test_release_bytes_are_deterministic` stays at the plan's path. One
  run takes the checked editions and the previous rows from the Parquet file of a first release.
  The other runs `check_all` again over the parsed documents in reverse, and gives the editions,
  the datasets and the previous rows from the CSV in reverse. Both add a second dataset of two
  editions and block one edition, so a kept edition, an absent one and an added one are in it.
  The test plans a first release of the same editions the same two ways, with no previous
  release, since the release S6-I makes is a first one. A
  mutant that wrote the manifest's editions from a set passed that one-process test on the 20
  tables under `PYTHONHASHSEED` 1, 2 and 3, since two calls in one process share one hash order.
  So the test also starts two processes under seeds 1 and 2, which plan the same inputs and must
  give the same shas, and they catch the mutant. They run while the first process plans. The
  test planned the 20 tables at first, through the root tests' `checked()`. `just gates` then
  failed three tests of `tests/test_gates.py`, which copy `packages/` alone and run the core test
  folder there, so a core test may import nothing from the root `tests/` folder. Those tests run
  the core folder eight times, and the 20 tables took about 17 s of it each time. So the core
  tests build their editions through `packages/datadesk/tests/core/editions.py`, from the word
  fixtures and `gather_repo` on the checkout, whose index holds all 20 editions, so follow-up 10
  of pull request 69 decides no result. C4 plans `2025-06-30` and the four FY2026 editions, and
  the set mutant still fails it. `tests/test_positions_release_plan.py` holds the 20 tables: the
  11,704 rows of each rows file, the 36 withheld cells, the 5,476 check results, and two plans
  built apart that give equal bytes. The core folder takes about 11 s, against 5.8 s before this
  pull request. Design section 11.1 gives the core unit layer literal values, and these tests
  read the word fixtures and the data folder. Design sections 10, 11.1 and 11.3.
- **S6-I built the executor, the commands and the canary, and the shapes it changed** (December
  1, 2026, S6-I). Shapes 14, 15 and 16 are built in `core/parse_plan.py`, `shell/run_parse.py`,
  `shell/run_release.py`, `shell/ports.py`, `shell/settings.py`, `shell/report.py` and
  `shell/cli.py`. `Deps` gains `cache` and `public` as shape 14 gives them. `check` and `release`
  have no saved folder, and `fetch` and `check` read and write no release, so `http` and
  `public` are each `X | None`, the docstring and design section 4 say which command leaves which
  out, and the executor that reads one takes it through `given`, which raises `ValueError` for
  `None` (`test_run_release_refuses_deps_without_the_release_bucket`). `load_release_settings`
  reads the archive's four variables and `DATADESK_R2_RELEASE_BUCKET`, and `release_store` opens
  the release bucket with the archive's endpoint and keys, so `check` needs no fifth variable
  (`test_check_needs_no_release_bucket_and_release_names_it_when_it_is_missing`). `ParsePlan`
  holds `extract` and `parse` alone, since shape 1 leaves `ocr_missing` to steps 7 and 8, and
  `plan_parse` reads a `ParseSnapshot` of the index, the cache's keys and the reader's tool.
  `run_parse` returns the parsed documents, and `extract_words` raises `IntegrityError` for bytes
  of another sha before the reader reads them, which closes the note "`extract_words` never
  hashes the bytes it reads". `ReleaseBlocked` gains `diff`, so the report of a blocked plan
  names each key and entity change (follow-up 2 of pull request 72). `run_release` gives
  `put_immutable` the kit's `Sha256` built from the plan's sha, and `put_immutable` keeps its
  signature (follow-up 1 of pull request 72). `load_previous_release` holds the manifest to the
  pointer's sha, each Parquet rows file to the manifest's sha, and the rows to the dataset's id,
  row count and editions (follow-up 3 of pull request 72 with follow-up 2 of pull request 70,
  `test_load_previous_release_refuses_a_part_that_does_not_match_what_names_it`). The
  `release_command` sketch is in design section 4.5 again. Design sections 3.2, 4, 4.4, 4.5, 9,
  11.1, 11.5, 12.3 and 15.
- **The canary keeps only the withheld records of the editions it indexes** (December 1, 2026,
  S6-I). Run as shape 15 gives it, with the whole catalog, the canary's two gates each hold 291
  results, every one `PASS`, and 8 BLOCK `unused_record` findings, one for each edition the two
  withheld records name, "a withheld record names the edition qcmr:2023-09-30:none, which the
  index lacks" among them. `plan_release` then gives `ReleaseBlocked` with the one finding
  `release_without_rows`. The rule of design section 3.2 does not change. The canary's copied
  catalog drops each `[[dataset.withheld]]` record that names no edition the canary indexes,
  which is both records, and `test_the_canary_s_catalog_drops_only_the_withheld_records_of_editions_it_does_not_index`
  requires the copy to equal the catalog with no record. `test_a_withheld_record_of_an_edition_the_index_lacks_still_blocks_every_gate`
  runs the canary on the whole catalog and requires those findings and that block, and it fails
  when the rule is turned off. This is a choice of the build that the owner may overturn, and not
  his decision. Design section 11.5.
- **The publishing calls of S6-I** (December 1, 2026, S6-I). The build chose these, and none is a
  decision of the owner. A release's files are staged in the archive bucket under
  `releases/<id>/staged/<path>`, the key of the design's sketch. The manifest is staged first and
  create-only, so a second run of one id with another `created_at` stops at the staged manifest
  before any public put, and the files are published in the same order
  (`test_two_writers_of_one_release_id_never_mix_their_files`). A rerun of a release the pointer
  names plans to `release_id_taken` and exits 1. `created_at` is the clock in whole seconds.
  `datadesk check` prints each edition's dataset, id and `render_text` of its gate, and exits 1
  when one gate does not pass. `datadesk release` prints each file, each dataset's counts, each
  blocked edition and withheld record, the diff's sha and the count of each list, each key and
  entity change, and the pointer's move, and no added, removed or changed value, since a first
  release adds 11,704 rows. A plan exits 0, and says "not published" without `--publish`, and a
  blocked plan exits 1. `release` reads the previous release before it parses, so a release
  bucket it cannot read stops it at once. `load_previous_release` reads the Parquet rows file and
  not the CSV, and raises `EffectError` when the pointer changed under each of three reads. A
  `PreconditionFailed` prints the key and asks for a new plan. Design sections 4.5 and 9.
- **The S6-I fix round** (December 1, 2026, findings 1 to 3 of the Codex review of S6-I).
  `release` loads its settings before it reads its two arguments, so a refused argument prints
  through `hide_keys` (`test_no_line_either_command_prints_holds_a_key`). Both forms of the
  canary require both editions whole, and
  `test_a_slower_writer_cannot_move_the_pointer_back_on_a_retry` holds a retried pointer put to
  the plan's etag. Design sections 4.5, 9 and 11.5.
- **A failed parse blocks its own gate** (December 2, 2026, the cleanup, K3). `check_all` gives
  every `Failed` parse one BLOCK finding `parse_failed`, whose subject is `<sha8>:<table>` of
  the document's own file, beside the parse's own findings, as it gives `no_table` to a parse
  with no table. A finding whose subject names another file is out of the gate's scope, so a
  failure whose findings named another file passed its gate (follow-up 1 of pull request 68).
  `test_a_failed_parse_blocks_its_own_gate_whatever_its_findings_name` failed at `613d37d` in
  both its cases. No pinned list holds finding codes. Design section 3.2.
- **The executor reads back each published file before the pointer moves** (December 2, 2026,
  the cleanup, K4). After its puts to the release bucket, `run_release` reads each published
  file back and raises `IntegrityError` when its bytes do not have the plan's sha, and the
  pointer's put stays the last put. It read back the staged copies alone, and with a release
  store that kept the CSV 1,000 bytes short it returned `Released` and moved the pointer
  (follow-up 19 of pull request 73). No test held the pointer to move after every public file
  (follow-up 8 of pull request 73).
  `test_a_published_file_that_reads_back_short_stops_before_the_pointer_moves` and
  `test_the_pointer_moves_after_every_public_file` failed at `613d37d`. Design section 4.5.
- **A checked edition refuses a parse of another version** (December 2, 2026, the cleanup, K5).
  `CheckedEdition` raises `ValueError` when a member of `parsed` has another `version` than
  the edition's. `check_all` never builds one, and such an edition would publish one edition's
  count under another's period (follow-up 7 of pull request 72).
  `test_a_checked_edition_refuses_a_parse_of_another_version` failed at `613d37d`. Design section
  3.2.
- **The purity scan refuses `datetime.utcnow()`** (December 2, 2026, the cleanup, K7).
  `BANNED_METHOD_CALLS` in `tests/test_purity.py` gains `utcnow`, which read the clock past the
  scan (follow-up 8 of pull request 72). A `utcnow()` planted in `core/tables/birt.py` passed
  the purity test at `613d37d` and fails it now. Design section 11.1.
- **The cleanup cut or shortened sentences of the design** (December 2, 2026, the cleanup). The
  K3, K4, K5 and K7 entries above record its other changes to the design. These are the rest,
  in design sections 2.1, 2.2, 3.2, 4, 4.2, 4.5, 8.2, 8.3, 8.4, 12.3 and 16.
  - Section 2.1's comment on `Gate.double_covered` and step 4 of section 8.4 drop "in no other
    list", since a third expectation of the same failure that mismatches puts it in
    `mismatched` too. Section 8.4 no longer says an expectation with a `None` row or column is
    `unused`, since one with an occurrence key and a `None` column is `refused` (follow-up 8 of
    pull request 67).
  - Section 2.2's comment on `ReleaseRow.value_year` credits decision 25 with the `quarter`
    window alone. The decision asked about a quarter-end count, and the rule for `fiscal_ytd`
    and `fiscal_year` dates from the build (follow-up 13 of pull request 69).
  - Section 3.2 drops "Both encoders raise ValueError for the same values", since only Parquet
    refuses a text column past `2**31 - 1` bytes in all (follow-up 6 of pull request 70).
  - Section 3.2's comment on `diff_rows` drops "a key on both sides goes in value_changed,
    entity_changed or both", since an unchanged key goes in none (follow-up 9 of pull request
    72).
  - Section 4 no longer says a command that leaves out a port its executor reads fails "before
    any effect", since `fetch_command` and `release_command` read the checkout first (follow-up
    16 of pull request 73).
  - Section 4.2 drops the reason that `fixture` and `crops` build no `Deps`, "because its `http`
    needs a saved folder", since `http` is now `Http | None` (follow-up 25 of pull request 73).
  - Section 4.5 drops the reason it gave for the row-count and edition checks of
    `load_previous_release`, that `decode_csv` of a file cut short gives fewer rows. The loader
    holds the Parquet file to its sha before it decodes it, so those checks catch only a
    manifest that disagrees with its own file (follow-up 24 of pull request 73).
  - Section 4.5 drops the sentence that the plan prints no added, removed or changed value,
    since a key or entity change prints the values on both sides (follow-up 13 of pull request
    73).
  - Section 8.2 no longer says that coverage reports a check whose column, total row or cell the
    tables lack, since a `ColumnSum` over `("total", "missing")` gives one result and no finding
    (follow-up 6 of pull request 65).
  - Section 8.3 drops "The floor is a catalog value per series", since section 3.2 and
    `core/parse_plan.py` give one `CONFIDENCE_FLOOR` for every series (follow-up 12 of pull
    request 68).
  - Section 12.3's row for `core/codec.py` drops the `ParseResult` codec, which section 3.2 says
    is not built (follow-up 15 of pull request 68).
  - Decision 25's row in section 16 now says that one thing the owner was shown was wrong.
    `tests/test_positions_release.py` at `1450ccd`, lines 243 to 245, read `value_year`, so "no
    check, canonical choice or test names it" did not hold (follow-up 7 of pull request 69).
  - Decision 26's row now says that he was not shown that under
    `ARROW_DEFAULT_MEMORY_POOL=jemalloc` libarrow prints one line to stderr and the bytes stay
    the same (follow-up 14 of pull request 70).
- **The owner kept the calls and the definitions** (December 1, 2026). Pull request 73 records
  that on December 1, 2026 the owner read the 60 calls of pull requests 69 to 73 and the 38
  vocabulary definitions on one page and answered "Keep all". Each call stays worded as a
  choice of the build, which he read and kept.
- **Release `2026.12.02`** (December 2, 2026). The release was published from `613d37d`, on the
  owner's words "Publish 2026.12.02" in the session of pull request 73. Its three data files
  have these shas, which
  `test_the_plan_of_the_20_tables_gives_the_data_files_of_release_2026_12_02` requires:
  - `qcmr_positions.parquet`: `10eeb21f3efcc61d6d44ccf09e0edfd4c30d9094d7a27b17a68c163ac599d35c`
  - `qcmr_positions.csv`: `a2331b51606bb1641164ba9419802985fbc87c8bb10ed52b603e60cf255a8a72`
  - `qcmr_positions.checks.parquet`:
    `b157155f22e15517fab51bad204911d5cd4ad812b8572cffa367086dd7ee3293`
- **A derived column is dated by the operand it names** (December 3, 2026, the derived-period
  fix, `docs/plans/derived-period.md`). Codex's review of the design after step 6 found that
  release `2026.12.02` dates each `over_under` row by the fiscal year of the adopted budget,
  where the page prints it under MONTH END ACTUAL for the period ending at the quarter end
  (`docs/reviews/codex-2026-12-03.md`, finding 1). The cause was the rule of section 2.2 that a
  derived column takes its window and period from its first operand. `Derived` gains
  `dated_by`, and `dated_as` follows it to a stated column. A column whose operands are dated in
  more than one window, year or month and that names none is refused, so the next table cannot
  repeat the defect by leaving the field out. A rule by `How` cannot tell `over_under` from
  `bib_history` `budget_increase`, and a window of the column's own would repeat an operand.
  Table P-1 names `actual_total` (decision 27). The writer no longer refuses a column derived
  from a derived column (finding 10). The catalog rule dates each column on a row that no
  override meets, since a `RowKey` has at least one part, and on each row that a set of
  overrides can meet together.
  - The runs at the head. Only the 1,174 `over_under` rows change: `window` in all 1,174,
    `period_start` in 880 and `period_end` in 880, and no other field of the 11,704 rows (fact
    1). Each takes its `actual_total` row's window, `value_year` and period
    (`test_every_over_under_row_is_dated_as_its_actual_total_row`). The 4,696 rows under MONTH
    END ACTUAL end on the day their page prints, where 880 did not
    (`test_a_month_end_row_ends_on_the_day_its_page_prints`). Set back, the rows encode to the
    two rows files of `2026.12.02` by sha
    (`test_only_the_variance_s_window_and_period_differ_from_release_2026_12_02`).
  - The pin. `PINNED_DATA_FILES` in `tests/test_positions_release_plan.py` holds the shas of the
    plan of the 20 tables: Parquet
    `5d72955b409441884c47dec51fa487dde0a20ccfa7f3a134a8dfb92614c86d48`, CSV
    `1a439c59ba0da5c71d2d7454ab98db08b6347431494d48deca226c504b5eb425`, and the checks file
    unchanged at `b157155f22e15517fab51bad204911d5cd4ad812b8572cffa367086dd7ee3293`.
    `test_the_plan_of_the_20_tables_gives_the_pinned_data_files` requires them and replaces
    `test_the_plan_of_the_20_tables_gives_the_data_files_of_release_2026_12_02`.
    `RELEASE_2026_12_02` stays for the set-back test.
  - The call. The manifest gets no line about `2026.12.02`, since the bucket is private until
    step 13 and a dataset note prints in every later manifest. That the call stands is the
    planning hub's reading of the owner's "Go on all three", which decision 28 records. A later
    release can add the line.
  - Design sections 2.2, 3.2, 5.1, 5.2, 6.4, 11.2, 12.3 and 16 (decisions 27 and 28). Section
    17.2 now counts 39 fields of `ReleaseRow` (finding 15).
- **A rows file says four things the short way** (December 3, 2026, the first pull request of
  `docs/plans/rows-short-forms.md`). On December 1, 2026 the owner was shown the short forms as
  measured at `d771455` and answered "Yes, note it". A row with `entity` and no `key` takes the
  key `RowKey.of(**{key_part: entity})` under the file's `key_part`, a row with no `kind` is an
  `item`, a row with a `parent` and no `within` sits within its parent, and `since` and `until`
  give one span. The long way still loads to the same value, so `RowSource` and
  `RowSchemaSource` do not change. `key_part` in the file, in place of a `dept` written into the
  loader, is the planning session's call 2, not his words. That his "Go on all three" of
  December 3 lets it stand is the planning hub's reading, and he named no call.
  - The runs. In `qcmr_positions.toml` 57 keys, 56 kinds and 6 withins go, the 11 rows of one
    span take `since` and `until`, and `key_part` adds a line, so the file goes from 378 lines to
    263 with its comments kept. The two group rows keep their keys. The file and
    `tests/golden/qcmr_positions_rows_at_9c9b203.toml`, git blob `3e8e8d6`, load to equal values
    (`test_the_short_rows_file_equals_the_long_file_it_replaces`), and printed field by field,
    the head's value of the short file equals the base's value of the long one as text. Both
    pins of `tests/test_positions_release_plan.py` pass unedited, and each of the six blobs of
    the plan of the 20 tables keeps its sha256.
  - Design sections 3.2, 5.1, 6.1 and 7.2.
- **The rows loader reads with pydantic, in the shell** (December 3, 2026, the first pull
  request of `docs/plans/rows-short-forms.md`). On December 3, 2026 the owner was shown the
  comparison page, `compare/REPORT.md` on the branch `compare/rows-loader-pydantic` at head
  `63cc330`, which is never pushed and never merges. Asked "Hand-written or pydantic for
  `datadesk`'s TOML loaders: 'Hand-written', 'Pydantic, rows loader alone' or 'Pydantic, all
  three loaders'?", he answered "Pydantic, all three". `load_row_schema` moves to
  `datadesk.shell.loaders.rows`. Strict pydantic models private to the module read the file's
  own keys and then each row on its own, and return the dataclasses of `core/rowschemas.py` or
  `Refused`. No pydantic model or name reaches the core. That the loaders live in the shell, the
  `CLAUDE.md` sentence on pydantic, and the test that no installed package is a pydantic plug-in
  are the planning session's calls 1, 3 and 5, not his words. That his "Go on all three" lets
  them stand is the planning hub's reading, and he named no call.
  - The comparison gave both loaders 41 bad inputs, and in four the pydantic loader named
    another problem of the same record. `tests/shell/test_load_rows.py` holds pydantic's answer
    in three: a row with an unknown field and a wrong type is `rowschema_wrong_type` (the hand
    loader gave `rowschema_unknown_field`), a file of another table with an unknown key is
    `rowschema_wrong_table` (`rowschema_unknown_field`), and a row that holds `key = 5` alone is
    `rowschema_wrong_type` (`rowschema_missing_field`). In the fourth, a bad row beside two rows
    with one key, it holds the hand loader's two findings, since each row is read on its own.
    The other 37 give the code and subject that both loaders gave. A finding's words are
    pydantic's from here on.
  - Counted as design section 12 counts, `shell/loaders/rows.py` holds 179 lines and
    `core/rowschemas.py` 67, against the 200 that section 12.3 estimated for
    `core/rowschemas.py` with its loader. At `53414e8` the hand loader held 109 of the 176
    lines of `core/rowschemas.py` and used the record readers of `core/registry/load.py`. The
    new loader's imports take 25 lines and its map of pydantic's error types 15.
  - The step 5 entry "The TOML loaders are written by hand" stays as history. The registry and
    catalog loaders move in the second pull request of the plan.
  - Design sections 1.4, 3.2, 4, 7.2, 12.3, 12.4 and 12.5, and `docs/principles.md` section 8.7.
- **typer is no longer held below 0.29** (December 3, 2026, the first pull request of
  `docs/plans/rows-short-forms.md`). On November 25, 2026 the owner kept typer below 0.29 with
  the words "Keep the cap", because typer 0.29.0 depends on pydantic and the choice of pydantic
  for `datadesk` was not made. With pydantic chosen, the cap has no reason left.
  `typer>=0.28,<0.29` becomes `typer>=0.29`, and `datadesk` requires `pydantic>=2.14,<3`
  itself. The lock holds typer 0.29.3, pydantic 2.14.4 and pydantic-core 2.50.5. With the new
  lock and no test changed, the shell tests gave 280 passed and 7 skipped, as at the base.
  typer 0.29.3 still turns its own traceback printing on by default, so
  `pretty_exceptions_enable=False` stays. Design section 4 and `docs/principles.md` sections
  8.5 and 8.7.
- **The registry and the catalog read with pydantic, in the shell, and `Refused` moves to
  `core/context.py`** (December 4, 2026, the second pull request of
  `docs/plans/rows-short-forms.md`). The owner's "Pydantic, all three" of December 3, 2026 covers
  these two loaders. `load_registry` moves to `datadesk.shell.loaders.registry` and
  `load_catalog` to `datadesk.shell.loaders.catalog`. Strict pydantic models private to each
  read every record on its own, build the core's dataclasses, and turn a `ValueError` of a
  dataclass's rule, such as an alias with no table, into the record's bad_value finding.
  `datadesk.shell.loaders.findings` holds what the three loaders share: `built_by` and the map
  from pydantic's error types to codes. `core/registry/load.py` is deleted with `RecordError`
  and the eight record readers, and the core reads no TOML. `Refused` moves to `core/context.py`,
  beside the `RepoSnapshot` that `gather_repo` returns it with.
  - The runs. Every case of the old refusal tests moved to `tests/shell/test_load_registry.py`
    and `tests/shell/test_load_catalog.py` with its code and subject unedited, and each new case
    the hand loaders refused gave its code and subject there first. The 4,500-digit integer and the
    2,000-deep array, which raised out of the hand loaders, are now `registry_bad_value` and
    `catalog_bad_value`. The registry and the catalog of the checkout, printed field by field,
    are equal at `89b5390` and at this head, and so is the listing of the six blobs of the plan
    of the 20 tables.
  - A source still gives every problem, in the hand loader's order, and a registry record or a
    dataset its first. A record with two problems may name another first problem than the hand
    loader did: an unknown field beside a wrong type gives the wrong type, as in the rows
    loader. A finding's words are pydantic's.
  - Design sections 1.4, 2.2, 3.2, 4, 9, 11.1, 12.3 and 12.4, and `docs/principles.md` section
    8.7.
