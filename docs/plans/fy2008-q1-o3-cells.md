# The 45 blank cells of Table O-3 of FY2008 Q1

The plan of one pull request, piece 1 of `docs/queue.md`. A run under the standing go builds
it (`CLAUDE.md`, decision 53), so no step of it waits for the owner. It is not a numbered build
step, so it holds its own check table (`docs/plans/README.md`), and `docs/deviations/step-08.md`
records what it changes in the design. It is built on `main` at `f09d0e1`, which holds pull
requests 121 and 122. Its release is compared with release `2026.12.24`, which
`releases/latest.json` names (`docs/progress.md`).

The owner's goal is to publish the values he signed for the 45 cells that Table O-3 of the
FY2008 Q1 report, `qcmr:2007-09-30:none`, publishes with no value. They are the last null
readings of `qcmr_personal_services`.

## The owner's decision

- **December 21, 2026.** His standing rule, in his words: "My proposal was for any cells
  needing acknowledgments or human review, let's use Astra 6.3 to review as the "human" first
  and then i will review its decision."
- **December 22, 2026.** He asked "Show me Astra's sheets for Table O-3 of FY2008 Q1". The hub
  sent one file of 15 pages: "Pages 1-2: the five cells Astra flagged, where its decision
  differs from its own blind read of the crop", "Pages 3-12: the other 37 cells" and "Pages
  13-15: the earlier sheets that hold P40, P41 and P48, the three cells of this table left
  blank in the first batch." With it the hub wrote:
  - A table of what Astra decided for the 45: "Keeps the scan's digits", 29, "Changes one
    digit", 12, and "Reads commas where the scan read points, as 4.129.697 to 4,129,697", 4.
  - "The 12 digit changes: by Astra's run, each has an exact sum that passes with its value
    and fails with the scan's. I have not rerun those sums."
  - "The seven flagged cells are F012, F013, F032, F035 and F040 on pages 1-2, and P41 and P48
    on pages 13-14. In six, the blind read saw a 6 as an 8 or the reverse, and Astra goes with
    what later reports print. F040 is the one to look at hardest. Astra overrules both the scan
    and its own blind read, 48,095,894 to 46,095,894. The column sum is off by exactly
    2,000,000 with the scan's value, and three later reports print 46,095,894."
  - "What the sums do not settle: for 29 of the 42, no sum alone fixes the value, since it
    could move together with another cell. Those rest on the ink plus later reports. Only F018
    and F019 have no later report printing the same figure, and both are clear ink."
  - "Astra's "refused" label is out of date." The hub had run the kit's rule on the four cells
    that read commas for points, "and each passes as a correction that keeps every digit."
  - "The gate has not been rerun on today's code." Astra's run "was before the stricter proof
    rule that landed with pull request 120. Rerunning it is the first step of this piece's
    plan, and anything that fails comes back to you."
  - "I told you P40, P41 and P48 stay blank "since no sum reads them". That was loose. A sum
    reads each one. It cannot run while other cells in its column are blank."
  - "I recommend signing them." and "Do you sign off on the 45 cells as Astra decided them?"

  He answered "Yes, sign off on the 45".
- **A correction by the hub, made after his yes.** "In six, the blind read saw a 6 as an 8 or
  the reverse" holds for four: F012, F013, F032 and F035. In P41 the blind reads gave a last
  digit 8, or left it open, where the scan read 9. In P48 one of two blind reads gave a first
  digit 6 where the scan read 5. No value he signed changes. Entry 132 of
  `docs/deviations/step-08.md` records it, and the digest of this piece says it again.

The 45 values are in `docs/evidence/signed/fy2008_q1_o3_cells.tsv`, called `CELLS` below. Its
`seen` and `reading` are Astra's `ocr_text` and `decision` of piece `p2` of
`.cache/astra-review/batch-2/decisions.tsv` and of P40, P41 and P48 of batch 1, and a script
compared all 45 lines with those two files.

The 45 are recorded as a reading was before decision 52. Hard rule 4 keeps that way until the
panel piece is released, and clause 9 of design section 16.6 has a cell he signed keep his
record and take no grade. So no panel reads these cells here, and no row takes a grade.

## What a run found

Each count is of a run at `12f0be8`, from the scripts of `.cache/astra-review/o3-q1/` in the
main checkout. They parse the word fixtures of pages 25 to 35, put the 45 values in a copy of
the data folder, and check the edition through `check_all`. `rerun.sh` runs `m01.py`, `m26.py`
and `m8.py` on the clean checkout that `O3_Q1_WORKTREE` and `O3_Q1_HEAD` name, writes under a
folder of its own, and says which of the eight result files differs from that of `12f0be8`. On
December 23, 2026 it gave all eight byte for byte at `05d261b`, this branch's head on `main` at
`f09d0e1`, so each count holds on this base.

1. **The list is whole.** The 45 decisions are the 45 null readings of the table in
   `qcmr_2007_09_30.toml` and the 45 null cells of the parsed table. No records file holds
   another null reading of `qcmr_personal_services`.
2. **29 are readings and 16 are corrections.** The 29 keep the text Textract read. Twelve
   change one digit: F003, F004, F013, F014, F015, F022, F027, F029, F030, F037, F040 and F041.
   Four keep every digit and read a comma where Textract read a point: F017, F024, F025 and
   F039. The parse refuses each of the four as a plain reading with `reading_refused`, so each
   is a correction that keeps its digits, in a column that declares zero decimals (decision
   49).
3. **The gate passes before and after, with no finding.** The table has 822 results in each
   state. With the 45 in, 38 go from `MISSING_OPERAND` to `PASS`: 13 of `departments_add_up`,
   13 of `parent_is_sub_blocks`, 5 of `projection_vs_adopted`, 5 of `projection_vs_target` and
   2 of `ytd_variance`. None misses an operand after. Two results are not a `PASS`, as before:
   `projection_vs_target` of Streets' General Support overtime, 145,817 off at `BLOCK`, which
   the edition's one acknowledgment covers, and `parent_is_sub_blocks` of Streets overtime in
   `projection_vs_target`, -145,817 at `WARN`. No `unpinned_value` appears or goes.
4. **No correction is unproven.** None of the 16 is flagged, and none of the table's 15 older
   corrections. Each of the 12 that change a digit has a `BLOCK` `PASS` of bound zero that
   fails with the value the scan read and reads no other corrected cell that needs a sum.
   `CELLS` names the first such result by check, row and column, with both residuals. Seven
   have that one proof alone: F003, F004, F013, F029, F037, F040 and F041. The gate asks no
   sum of the four that keep every digit.
5. **Every sum that reads a signed cell passes exactly.** Each of the 45 is read by one to
   three results, and each is a `PASS` with residual 0 and bound 0. Five are read by the `WARN`
   sum `parent_is_sub_blocks` alone: F017, F020, F021, F025 and F032.
6. **The three cells of batch 1 go in with the 42, or the gate stops.** With all 45 in, the two
   `departments_add_up` sums of `actual_fy1` that read them pass with residual 0: Class 100,
   which reads P40, and overtime, which reads P41 and P48. With any one of the three left
   null its sum misses an operand, and the gate stops on `unproven_correction`: F041 without
   P40, and F037 without P41 or P48, since that sum is the one proof of each.
7. **The release changes 743 rows of this table and edition, and 45 values.** It has 2,409
   rows in each state. The 45 gain a value, and no other value changes. `reading` changes on
   the 16 corrections, `review_id` on none. `proof` changes on 391 rows, each from `unchecked`:
   the 45 and 45 others to `arithmetic`, and 301 others to `ocr_arithmetic`. One row stays
   `unchecked`, of 392. `check_ids` changes on 743 rows, the 45 and 698 others.
   `docs/evidence/signed/fy2008_q1_o3_rows.tsv`, called `ROWS` below, lists the 743 rows by
   `row_key` and `column`, with one line for each `field` that changes and its text `before`
   and `after`. It has 1,195 lines: 743 of `check_ids`, 391 of `proof`, 45 of `value` and 16 of
   `reading`. A value is in plain digits, as `-85806`, and an empty text is no value or no
   check. A script wrote it on December 23, 2026 from `the_45_told` and `outside_told` of
   `m6.json`, sorted by row key, column and field. A second script planned the edition from
   the fixtures at `05d261b` with `plan_release`, with the 45 null and with them in. The
   fields that differ are the lines of `ROWS` and no other, in the rows the Parquet file reads
   back and in those of the CSV file. `diff_rows` of the two states gives 45 changed values
   and nothing else, with the sha
   `c36ad48d4d5ae195deeb9f817af82880695022f577f89804c9fea8afb8c31412`. Each state took about
   two seconds to parse, check and plan.
8. **Six signed reasons of the file turn false.** The records of P17, P20, P21, P39, P45 and
   P46, signed on December 21, 2026, each say of one sum that it "misses an operand and proves
   nothing". Each of those sums passes with the 45 in. P45 and P46 also say "no check that
   reads it passes". Their rows go from `unchecked` to `arithmetic`. No other record of Table
   O-3 in the file that holds a value says that a sum cannot run.
9. **The null note of the dataset goes.** `_null_notes` writes no note for a count of zero, so
   the manifest entry of `qcmr_personal_services` loses its note on rows with no value, and
   its note on corrected rows counts 16 more.
10. **One older test loses its null state.** `repo_with_null_readings` of
    `tests/test_signed_cells.py` puts the 43 cells of December 21 back as null and keeps every
    later record. With the 45 in, P45 is null there, the overtime sum of `actual_fy1` misses
    an operand, F037 is unproven and the edition's gate stops.

Not measured: no pytest ran with the 45 in, and no release was planned on top of release
`2026.12.24`, so the diff against it is worked out from fact 7. The comparisons across editions
were not run with the 45 in. They are `WARN`, and no edition's report or release file holds one.

## The shapes

1. **The records.** Each of the 45 null readings of `CELLS` becomes the record its line
   names, where it stands, with its `id`, `doc_sha256`, `table`, `page`, `box` and `seen` as
   they are. A `reading` line keeps `[[reading]]` and `source = "ocr"` and gains `reading`. A
   `correction` line becomes a `[[correction]]` with `reading`, `read_by = "owner"` and
   `read_on = 2026-12-22`, and loses `source`, as the corrections of December 21 are written.
2. **The reason of each.** A script builds it whole from `CELLS`, the results that read the cell
   and his answer, and no sentence of it is written by hand. Four hand-written sentences about
   what a reader or a sum showed were false in December (entry 132 of
   `docs/deviations/step-08.md`). Its sentences come in this order, with one space between
   them.
   - `Textract read <seen>.`
   - For each result of fact 5 that reads the cell, in the order of check, row key and column:
     `As <reading>, the check <id> of <row key> in <column> passes.`, with ` at WARN` before
     `passes` where the result is `WARN`. After the sentence of the proving check of a
     correction that changes a digit: `With <seen> it is <n> off and fails.`, where `<n>` is
     `residual_seen` less its sign, with commas.
   - For the four that keep every digit: `The reading keeps every digit Textract read.`
   - `Asked on December 22, 2026 "Do you sign off on the 45 cells as Astra decided them?", the
     owner answered "Yes, sign off on the 45" (docs/plans/fy2008-q1-o3-cells.md).`

   No reason says what the crop shows, whether `ink` is `read` or `unsettled`. `ink` rests on
   Astra's reads, which are in `.cache` alone, so no sentence rests on it. No reason names
   another report, since a comparison across editions decides nothing at a gate (decision 2).
3. **The six earlier reasons.** In each record of fact 8 the sentence on the sum that missed an
   operand is cut, and in P45 and P46 the sentence `As <value>, no check that reads it
   passes.` too. After his answer of December 21 each gains `With the 45 cells the owner
   signed on December 22, 2026 in, the check <id> of <row key> in <column> passes
   (docs/plans/fy2008-q1-o3-cells.md).`, with ` at WARN` before `passes` in P21. Nothing else
   of the six changes. So no reason says he was shown a passing sum that did not yet pass.
4. **The older null state.** `repo_with_null_readings` puts back as null the 43 and the 45,
   a state whose gates pass as they do at the base, where the 45 are null. The test
   `test_the_signed_records_change_43_values_and_no_other` becomes
   `test_the_signed_records_change_88_values_and_no_other`: the 43 of its own list and the 45
   of `CELLS`, each from no value to its signed value, and nothing in the other four lists of
   `diff_rows`.
5. **No code changes.** No file under `packages/*/src` changes but the records file. No
   closed list gains a member and no check changes.

## The check

Each test is written first. A test of the records as built fails at the base. A test that its
row says holds at the base passes there, and the Opus owner shows that it fails on a planted
change.
One pull request owns every clause. The new file is `tests/test_fy2008_q1_o3_cells.py`. Its
tests of the records alone and of the fixtures run in CI, and its two held tests of release
rows read the held scan as `tests/test_signed_cells.py` does. The file parses, checks and plans
each state once, behind `functools.cache`: the repo as built and the repo with the 45 put back
as null, from the fixtures for the CI tests and from the held scan for the held tests. The test
of C7 parses its three states once each.

| Clause | What it says | The test that proves it |
| --- | --- | --- |
| C1 | The signed list and the list of rows are the ones this plan reviewed. | Holds at the base: `test_the_signed_list_is_the_one_the_plan_reviewed` pins the sha256 of `CELLS`, `2cceef7b999815953bc07b3017943fdfccdaa9e65a9c257b6409fe2517c82279`, with 29 readings and 16 corrections, 7 lines `read` and 38 `unsettled`. It pins that of `ROWS`, `437450cc2a4518e2a551b0a2511d1e5704e6542ec5149ac5c624bb32627a43b1`, with 1,195 lines of 743 rows. |
| C2 | The 45 records are the owner's, each where its null reading stood. | `test_the_signed_cells_are_the_owner_s_45`: each line's record by id, kind, `seen` and reading, `source` OCR on a reading, `read_by` `owner` and `read_on` December 22, 2026 on a correction. `test_no_reading_of_table_o3_is_null_but_the_one_of_march_2007`: no records file holds a null reading of `qcmr_personal_services` but the one of March 31, 2007 that decision 68 allows, by its id. Holds at the base: `test_each_signed_record_stands_where_its_null_reading_stood` pins the id, sha, table, page and box of the 45, as a literal the first commit takes at the base. |
| C3 | Each reason is the text that shape 2 builds, to the letter. | On the fixtures, `test_each_reason_says_what_the_list_and_the_results_give`: the test takes each committed reason apart by one pattern for each sentence of shape 2, with nothing left over, and compares what it reads with the sources: the text after `Textract read` with `seen`, the value after each `As` with `reading`, the checks, row keys, columns and `at WARN` marks, in order, with the results of the fixtures that read the cell and pass, the number after `it is` with `residual_seen`, the sentence on kept digits with the four of fact 2, and the last sentence with a literal of his question and answer. `test_a_false_reason_is_refused` puts five false reasons through the same comparison, and each fails: `seen` after `As`, a result left out, an added sentence, a wrong residual and `at WARN` left out. The script that writes the 45 reasons is not in the test file, and no test calls it. |
| C4 | Nothing else in the records file changed but the six reasons, and each of those by shape 3 alone. | Holds at the base: `test_the_rest_of_the_records_file_is_as_it_was` pins the sha256 of the file less the 45 records and less the `reason` line of the six, as a literal the first commit takes at the base. `test_the_six_earlier_reasons_change_by_the_sentences_of_shape_3`: each reason is its reason at the base, a literal of the first commit, less the cut sentences and with the new sentence at its end. |
| C5 | Each correction that changes a digit is proven by the sum the list names, and none is unproven. | On the fixtures: `test_each_correction_is_proven_by_the_sum_the_list_names` requires of each of the 12 the result `CELLS` names as a `PASS` of severity `BLOCK` with residual 0 and bound 0, a failure of that check with the value the scan read at the listed residual, and no other corrected cell that needs a sum among the cells it reads. `test_no_correction_of_table_o3_of_fy2008_q1_is_unproven`: 31 corrected cells and no `unproven_correction`. |
| C6 | The gate passes, every sum that reads a signed cell passes exactly, and the 45 change 38 results and no other. | On the fixtures: `test_the_gate_of_table_o3_of_fy2008_q1_passes_with_the_45`: no finding, 822 results, none a `MISSING_OPERAND`, and the two results of fact 3 that are not a `PASS`, by check, row, column, severity and residual, the `BLOCK` one covered by its acknowledgment. `test_every_sum_that_reads_a_signed_cell_passes_exactly`: each of the 45 is read by at least one result, each a `PASS` with residual 0 and bound 0, and the five of fact 5 are the ones no `BLOCK` result reads. `test_the_45_let_38_sums_run_and_change_no_other_result` compares the results by key with the 45 and with a null reading in the place of each: the same 822 keys, 784 equal as whole `Result` values, and 38 from `MISSING_OPERAND` to `PASS`, which are 13 of `departments_add_up`, 13 of `parent_is_sub_blocks`, 5 of `projection_vs_adopted`, 5 of `projection_vs_target` and 2 of `ytd_variance`. Each of the 38 keeps its severity, its bound, and the table, row, column and page of its total and of each part, and the operands that differ are signed cells alone. |
| C7 | With the other 42 in, P40 is needed to prove F041, and P41 and P48 are each needed to prove F037. | On the fixtures: `test_a_cell_of_batch_1_put_back_as_null_leaves_a_correction_unproven`: with P40 null in memory the gate stops on `unproven_correction` of F041 alone, and with P41 or with P48 null on that of F037 alone. |
| C8 | The pinned counts of the table's sums move by those 38 results. | The pins move in `tests/test_personal_services_checks.py`: the citywide sums from 370, 17, 15 to 383, 17, 2, the parents sums from 1167, 20, 19 to 1180, 20, 6, `SCAN_GAPS` from 13, 12, 13 to 0, 0, 0, and `SCAN_CITYWIDE_GAPS` loses its 13 entries of `2007-09-30`. In `tests/test_held_reports.py` the citywide sums go from 2263, 57, 44 to 2276, 57, 31 and the parents sums from 6448, 124, 55 to 6461, 124, 42. Each count of `FAIL` stays. C6 holds which results moved. |
| C9 | The release holds each signed value, marked, and its rows change by the lines of `ROWS` and no other. | On the fixtures: `test_the_rows_change_by_the_lines_of_the_list_and_no_other` plans the edition with the 45 and with a null reading in the place of each. In the rows the Parquet file reads back, and in those of the CSV file, the keys are the same, and the fields that differ, each by row key, column, field and its text before and after, are the lines of `ROWS`, a value compared as a number. `diff_rows` of the two gives 45 changed values, each from no value to its signed value, nothing in its other four lists, and the sha of fact 7. On the held scan, on the rows that the Parquet file and the CSV file each read back: `test_the_rows_of_the_signed_cells_carry_their_value_and_their_record` requires of each of the 45 its value, the text Textract read as `printed`, `reading` as reviewed for the 29 and corrected for the 16, its record's id as `review_id` and `arithmetic` as `proof`. `test_the_signed_records_change_45_values_and_no_other` requires the same diff and the same lines of `ROWS`. `test_the_two_tables_keep_their_rows` in `tests/test_signed_cells.py` passes with no edit. |
| C10 | The older tests of signed cells hold, with the null state of shape 4. | In `tests/test_signed_cells.py`: the test of shape 4. `UNSIGNED` holds P07 and P08 alone, and its test, `test_the_five_unsigned_proposals_keep_their_null_readings` at the base, is `test_the_two_unsigned_proposals_keep_their_null_readings`. `SIGNED_LATER` gains the 16 corrections of `CELLS`, so `test_the_corrections_of_the_two_tables_are_the_38` allows them and no other. `READS` gives `PASS` with residual 0 for the six results of fact 8, and `PROOFS` gives `arithmetic` for P45 and P46. `test_each_signed_record_says_why` passes with the reasons of shape 3. The `REST` pin of `qcmr_2007_09_30` there and in `tests/test_fy2008_cash_cells.py` moves, and C4 holds what those two pins held. In `tests/test_fy2008_cash_cells.py`, shape 3 takes away the only two reasons that say "no check that reads it passes", so `test_a_reason_says_no_sum_runs_only_where_none_does` requires "No sum that reads it runs" to occur and still refuses either phrase in the reason of a cell whose results refute it. `test_a_planted_claim_that_no_check_passes_is_refused` puts the second phrase in P45's reason in memory and requires the same check to name P45. |
| C11 | The notes say what the release holds. | `test_the_notes_of_the_two_tables_count_their_corrected_rows` in `tests/test_signed_cells.py` counts 45 corrected rows of `qcmr_personal_services`, where it counts 29 at the base. On the fixtures, `test_table_o3_has_no_note_on_rows_with_no_value` in the new file: with the 45 in, no row of the planned edition has a record and no value, and its manifest entry holds no note that opens with the null note's words. With the 45 null, that note counts 45. C2 holds that no records file has a null reading of the table but the one of decision 68. The test of the counted notes in `tests/test_fy2008_cash_cells.py` requires no note where a count is zero, as `_null_notes` writes them, and passes with no edit. |
| C12 | Each sentence of the design, the deviations, the progress notes and the follow-ups that this changes is true. | The sentences are listed under "The design". Codex reads each against the code. |

Two clauses are proven by one run, which only reads the two buckets. The Opus owner runs it
once the gates pass and records it in the pull request before Codex verifies. The root runs it
again at the top head, where it is the dry run of the third condition of the standing go, and
says in the pull request how it compared the columns.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| C13 | The planned release changes the 45 values alone. | The dry run of release `2026.12.25`, or of the id that step 3 of "The release" takes, prints `release 2026.12.25, previous 2026.12.24`, the line `diff c36ad48d4d5ae195deeb9f817af82880695022f577f89804c9fea8afb8c31412: added 0, removed 0, value changed 45, entity changed 0, key changed 0`, and for the files of `qcmr_cash`, `qcmr_obligations`, `qcmr_positions` and `bib_obligation_history` the shas of release `2026.12.24`. C9 holds that sha to the 45 lines of `CELLS`. |
| C14 | Outside this table and edition no row changes, and inside it the rows change as `ROWS` says. | A script the pull request holds in its text keeps the `ReleasePlanned` that `release_command` returns for that dry run, and prints it with `render_plan`. It reads each dataset's Parquet bytes from its `blobs` by the sha in `plan.files`, and compares every field of every row with the rows that `load_previous_release` reads, by `key_of`. The keys are the same, and the fields that differ are the lines of `ROWS`, each of `qcmr_personal_services` and `qcmr:2007-09-30:none`, and no other. |

## The pull request

One pull request, `step-08/p-o3-fy2008-q1`, on `main`: `feat(datadesk): publish the owner's
readings of the 45 blank cells of Table O-3 of FY2008 Q1`. The branch is local until the build.
The signed list, `ROWS` and this plan are its first commits. One Opus owner builds it, tests
first, and opens it ready for review. Codex verifies and reviews it with `codex-review pr
fy2008-q1-o3-cells main`.

Before any test, the Opus owner runs `rerun.sh` at its base. A result file that differs from
that of `12f0be8` is read, and a number of "What a run found" that differs goes to the root
before a pin moves. `m7.py`, the helper's list of pins, is not run again, since pull request
121 moved one of the pins it asserts. Then the commits go in this order: the literals of C2 and
C4 taken at the base, the records with the tests of C1 to C7, the pins of C8 to C11, the docs.

Files it may touch:

- `packages/datadesk/src/datadesk/data/records/qcmr/qcmr_2007_09_30.toml`, and no other file
  under `packages/*/src`.
- Tests under `tests/`: the new `test_fy2008_q1_o3_cells.py`, `test_signed_cells.py`,
  `test_fy2008_cash_cells.py`, `test_personal_services_checks.py` and `test_held_reports.py`.
  A pin of another test file moves only by a signed cell or by a sum that a signed cell lets
  run, and the pull request lists each with its old and new value.
- Docs: `docs/design.md`, `docs/deviations/step-08.md`, `docs/progress.md`,
  `docs/followups.md` and `docs/queue.md`, and `docs/plan-notes.md` where the grep of "The
  design" finds a sentence there.

No word fixture changes and none is regenerated, and `CELLS` and `ROWS` stay as they are. No
run calls Textract, and no delegate writes to a bucket. Nothing under `../gov-budget-data` is
touched.

## The release

The release changes the 45 rows of `CELLS`, each from no value to its `reading`. It removes no
row, adds 0 rows to each dataset and edition, and changes no key and no entity. `ROWS` lists
those 45 values and each other field that changes, which are `reading`, `proof` and
`check_ids` of 743 rows of this table and edition. No label and no period changes.

No step waits for the owner. The root publishes and lands, and no delegate does.

1. The Opus owner builds the pull request. Once the gates pass, it runs the dry run of C13
   and C14 and records it in the pull request.
2. Codex verifies and reviews, then come the fix rounds that `docs/plans/README.md` gives a
   run, and the Fable read. The root confirms each finding. It writes each confirmed follow-up
   into `docs/followups.md`, and the state of piece 1 into `docs/queue.md`, in commits of those
   files alone.
3. At the top head, with the six gates and CI passing and no finding that blocks, the root runs the
   dry run again as release `2026.12.25`. It requires the lines of C13 and the comparison of C14.
   If the pointer names another release than `2026.12.24`, that release is the new base: the root
   takes the next id that no release holds, writes both ids in C13 and wherever a file of the pull
   request names them, and runs the gates, CI and the dry run again at the new head. Every later
   step uses that one id. A dry run that differs from C13 or C14 is a finding that blocks and goes
   to a fix round. One that changes or removes a published value outside `CELLS`, or changes a key
   or an entity, stops the run (stop 5).
4. The root draws the sheets with `datadesk readings <folder>`, in a folder out of git. One
   sheet stacks every reading of the edition, so the root cuts the crops of the 45 from
   `qcmr_2007_09_30.png` into a paged PDF and names both files in the digest. The release does
   not wait for him to check them (entry 139 of `docs/deviations/step-08.md`).
5. The root writes the head, the diff's sha and the release id into the pull request's text. It
   publishes that id with `datadesk release <id> --publish --accept-diff` and the sha of C13, and
   adds the line the run prints, `released <id>: the pointer names it`.
6. The root lands the pull request by squash, with its title and a blank body, and sends the
   digest: the release id, the counts of C13 and of `ROWS`, the two files of step 4, the calls
   below, the follow-ups, the series lines of risk 3, and the hub's correction of "In six".

Each release run needs the four `DATADESK_R2_*` variables and `DATADESK_R2_RELEASE_BUCKET`. A
dry run only reads the two buckets. A `--publish` run stages the plan in the archive bucket,
writes the release bucket and moves the pointer.

## The design

- Section 16, the table of decisions: a new row, 54, records his sign-off of the 45 in his
  words and what he was shown, with the hub's correction marked as made after it.
- At `05d261b` a `grep` of `docs/design.md` for `null reading` beside `O-3`,
  `personal_services` or `FY2008 Q1` finds rows 35, 48 and 50 of that table alone. They are
  history and stay. The build greps again at its base, there and in `docs/plan-notes.md`, and
  changes a sentence it finds that the 45 make false.
- `docs/deviations/step-08.md`: a new section 8 of its list of calls, for decision 54, with one
  entry for each call below, from 142, each marked a choice of the run. The line numbers here are
  those of `05d261b`. In entry 99, at line 1532, "Twelve null readings of O-2 and O-3 in FY2008 Q1
  and Q2 still hold a point form" counts eight. The sentence at line 1763, under "The proposed
  corrections, and the null readings that name a number", says that the eight he did not sign keep
  their null readings. It becomes what held on December 21, 2026, and a dated sentence after it
  says that P09, P42 and P44 have values since decision 50, that P40, P41 and P48 have them since
  this one, and that P07 and P08 alone keep a null reading. Entries 95 and 96, at lines 1510 to
  1518, say that no passing check reads P45 or P46. Each gains a dated sentence that the sum of
  fact 8 passes since this pull request, with the count of the 24 that a passing `BLOCK` check of
  bound 0 reads, which the build takes from a run. Entry 118, at line 1629, says that P40, P41 and
  P48 stay blank, and gains a dated sentence too.
- `docs/followups.md`, line 1266: the follow-up on P40, P41 and P48 closes. The root adds the
  confirmed follow-ups of this pull request (step 2 of "The release").
- `docs/progress.md`: one entry, with release `2026.12.25` and its count of null readings of
  Table O-3 at 0.
- `docs/queue.md`: the Opus owner cuts the paragraph on this plan's revision and writes the
  plan's path alone in the Plan cell of piece 1. The root sets its State to `landed, release
  2026.12.25`, as it is once the pull request is on `main`.

## Questions for the owner

None. No part of this plan falls under one of the seven stops of the standing go. It spends
nothing, changes no check and no hard rule, and its diff changes the values that `CELLS` lists
and no key or entity.

## Calls the owner may overturn

Each is recorded in `docs/deviations/step-08.md` as a choice of the run.

1. **The six earlier reasons are reworded.** Each loses a sentence that turned false and gains
   one that names the sum and the day it came to pass. What he signed on December 21 does not
   change.
2. **A reason names no later report.** His sign-off rested in part on what later reports print, and
   this plan records that. A record's reason holds Textract's text, the sums of its own edition
   that read the cell, and his answer.
3. **No reason says what the crop shows.** For 38 of the 45, one of Astra's reads on file
   leaves a glyph open or gives another text (`ink` of `CELLS`). Those reads are in `.cache`
   alone, so no reason rests on them, and the 38 rows carry no mark of doubt. The value
   published is the one he signed. The panel piece commits its reads (clause 3 of design
   section 16.6), and whether it reads a signed cell again is the fourth open question there.
4. **F020, F021 and F032 are read by a `WARN` sum alone.** Each keeps the scan's digits, and
   the sum of its department's parts passes exactly. Their rows say `arithmetic`, as the
   release's rule gives it for any passing sum.

## Risks to probe

1. **The base.** The rerun at the base is the guard, and each literal of C2 and C4 is taken
   there.
2. **A false sentence in a reason.** Each of the 45 reasons states the record's own text, the
   results that read its cell and his answer, and C3 reads each sentence back against them, so a
   result that changes fails the test. The six of shape 3 are the only hand-written reasons the
   diff touches. It cuts from them and adds one built sentence. A false sentence found before the
   release is corrected as `docs/plans/README.md` says, in a commit of its own that Codex reads.
3. **The comparisons across editions.** The Opus owner runs `datadesk check` at the base and at the
   head and gives the series lines of `qcmr_personal_services` in the pull request. Three gates are
   held at both, so the command exits 1 at both. The comparison takes actuals and adopted or
   proposed budgets alone. So it reads 35 of the 45, and the digest lists each of those that it
   says differs. It says nothing of the other ten. F003, F004, F014, F019, F022, F027, F029 and
   F039 are each a target, a projection or a difference. F018 and F024 are year-to-date actuals
   through September 30, 2007, which no other edition prints.
4. **A pin the Plan run did not find.** Fact 7 and C8 were counted on one edition, and no
   pytest ran with the 45 in. A count of the held run that differs is reported with both
   numbers before it is changed.
5. **Memory.** One heavy run at a time on the 16 GB machine: the pytest gate, the held tests,
   `datadesk check`, `datadesk readings` and each release run.

## Verification

The six gates of `just gates` at the head. Its pytest gate may run as six processes by file,
to stay within memory. The pull request then says so and shows that the tests they collected
are those of one `uv run pytest --collect-only`. The held tests of
`tests/test_fy2008_q1_o3_cells.py`, `tests/test_signed_cells.py`, `tests/test_held_reports.py`
and `tests/test_qcmr_release_plan.py`, with none skipped. A worktree has no `.env`: those tests,
`datadesk readings`, `datadesk check` and each release run are run from the worktree's root
with `--env-file /Users/nhand/DataProjects/phillyledger/.env`, and the held tests also need
`DATADESK_HELD_PDFS`. Then `codex-review pr fy2008-q1-o3-cells main`, the fix round and
`codex-review fix fy2008-q1-o3-cells <reviewed-head>`, and one read of the whole diff by a
Fable delegate. A finding that blocks after the fix round goes to the second round that
`docs/plans/README.md` gives a run, and one still open after it stops the run.

## Codex review

Codex read this plan at `84d3e8e` (`.codex-review/fy2008-q1-o3-cells-plan-84d3e8e5.md`). On its
own run in memory it got the 45 values, the 38 results that come to pass, the two failures,
the 743 rows and the proof of each of the 12. It gave ten findings. The hub opened each quote
and ran each command, kept all ten and revised the plan for each.

1. **The rerun before the tests stops on the planned base.** Kept. `m7.py` asserts a pin of
   `tests/test_fy2008_cash_cells.py` that the untested-readings pull request redefines. Codex
   would bring the script into line with it. The plan drops `m7.py` from the rerun instead,
   since it lists pins and measures none of facts 1 to 7, and `rerun.sh` ran on that branch at
   `6fb6e58` to the same bytes.
2. **C14 read an object that holds no row.** Kept. The rows are in `ReleasePlanned.blobs`, and
   C14 says so.
3. **C3 let a reason leave the shape.** Kept. The tail is fixed to the letter and tested as a
   whole. The crop part stays the Opus owner's words, bounded by its opening, its ending and
   seven words it may not hold, and read against the sheet.
4. **C8 did not hold which 38 results moved.** Kept. C6 gains the comparison by key.
5. **The release needs the release before it, not only the landing.** Kept, in the opening
   lines, C13 and "The release".
6. **The release evidence came after the review, and C13 claimed more than a dry run shows.**
   Kept. The dry run is recorded before Codex verifies, C13 speaks of the planned release, and
   the publication is recorded in "The release".
7. **C7 said more than its test.** Kept. It says which of the three proves which correction.
8. **The list of sentences missed three.** Kept, under "The design".
9. **C1 and half of C2 hold at the base.** Kept. Each row says so.
10. **Two instructions for the gates.** Kept, under "Verification". The pytest gate may still
    run as six processes, with the collected tests shown equal to those of one run.

### The revision for the standing go

This revision, of December 23, 2026, brings the plan to decisions 52 and 53 and to its base,
`main` at `f09d0e1`. Since Codex read the plan:

- No step waits for the owner. The root runs the dry run again at the top head, publishes and
  lands ("The release"), and each confirmed follow-up goes into `docs/followups.md`.
- `ROWS` lists the release's changes field by field. C1, C9, C13 and C14 hold the release to
  it and to the sha of the diff.
- Code builds each of the 45 reasons whole, and no reason says what the crop shows (shape 2,
  C3, call 3 and risk 2). Finding 3 kept a crop part in the Opus owner's words, and this
  revision drops it.
- The row of his sign-off is 54, and `docs/queue.md` joins the files. Each line number and
  name that pull requests 121 and 122 moved is cited as it stands at `05d261b`.

Codex read the revision at `8e3466d` (`.codex-review/fy2008-q1-o3-cells-plan-8e3466de.md`). Its
own run in memory gave the 822 results, the 38 that come to pass, the 1,195 lines of `ROWS` in
both files and the sha of the diff. It gave seven findings. The root ran or opened each, and
kept all seven.

1. **Shape 3 breaks a test of the cash cells.** A run gave P45 and P46 as the only reasons with
   "no check that reads it passes", and the test requires one. C10 names the change.
2. **C6 compared four fields of a result.** The checks file also prints the total's page and the
   count of parts. C6 compares whole results. A run gave 784 equal and 38 that differ in signed
   operands and the residual alone.
3. **C3 checked the reasons with the function that wrote them.** C3 reads each sentence back
   against its source, and five false reasons fail.
4. **The next free id contradicted C13 and the publish command.** Step 3 takes one id for every
   later step.
5. **The digest promised eight comparisons that `datadesk check` does not make.** Risk 3 names
   them, and says that the command exits 1 on the three held gates.
6. **One sentence of the deviations would still name P09, P42 and P44 as null.** It is dated.
7. **Call 2 called a citywide sum one of the cell's page.** It says edition.
