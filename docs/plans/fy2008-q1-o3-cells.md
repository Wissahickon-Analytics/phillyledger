# The 45 blank cells of Table O-3 of FY2008 Q1

The plan of one pull request. It is not a numbered build step, so it holds its own check table
(`docs/plans/README.md`), and `docs/deviations/step-08.md` records what it changes in the
design. It is built on `main` once the pull request of `docs/plans/untested-readings.md` has
landed, since both change `qcmr_2007_09_30.toml` and the notes of the release. Its release is
compared with that pull request's release, so it waits for that one too.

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
  digit 6 where the scan read 5. No value he signed changes. The hub tells him with this plan.

The 45 values are in `docs/evidence/signed/fy2008_q1_o3_cells.tsv`, called `CELLS` below. Its
`seen` and `reading` are Astra's `ocr_text` and `decision` of piece `p2` of
`.cache/astra-review/batch-2/decisions.tsv` and of P40, P41 and P48 of batch 1, and a script
compared all 45 lines with those two files.

## What a run found

Each count is of a run at `12f0be8`, from the scripts of `.cache/astra-review/o3-q1/` in the
main checkout. An Opus helper wrote them, and the hub ran them again to the same bytes and
added `m8.py`. They parse the word fixtures of pages 25 to 35, put the 45 values in a copy of
the data folder, and check the edition through `check_all`. `rerun.sh` runs `m01.py`, `m26.py`
and `m8.py` on the checkout that `O3_Q1_WORKTREE` and `O3_Q1_HEAD` name, writes under a folder
of its own, and says which of the eight result files differs from that of `12f0be8`.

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

11. **The untested-readings branch changes none of this.** `rerun.sh` on that branch at
    `6fb6e58` gives the eight result files of facts 1 to 7 byte for byte.

Not measured: no pytest ran with the 45 in, and no whole release was planned, so the diff
against the release before is worked out from fact 7. The comparisons across editions were not
run with the 45 in. They are `WARN`, and no edition's report or release file holds one.

## The shapes

1. **The records.** Each of the 45 null readings of `CELLS` becomes the record its line
   names, where it stands, with its `id`, `doc_sha256`, `table`, `page`, `box` and `seen` as
   they are. A `reading` line keeps `[[reading]]` and `source = "ocr"` and gains `reading`. A
   `correction` line becomes a `[[correction]]` with `reading`, `read_by = "owner"` and
   `read_on = 2026-12-22`, and loses `source`, as the corrections of December 21 are written.
2. **The reason of each.** Two parts, with one space between them.
   - The crop part, which the Opus owner writes from the cell's crop on Astra's sheet, `p2_01`
     to `p2_12` of `.cache/astra-review/batch-2/sheets/` and `01` to `03` of
     `batch-1/sheets/`, beside `blind_read` and `ink_read` of the two decision files. It opens
     `The crop shows ` where the line's `ink` is `read`, which is where every read on file
     gives the signed text: Astra's blind reads and its ink read. It opens `The crop does not
     settle ` where `ink` is `unsettled`, names each glyph that a read on file leaves open or
     reads otherwise, and says of that glyph only what it could be. It ends `Textract read
     <seen>.` on a correction, and so or `as Textract read.` on a reading. 7 lines are `read`
     and 38 are `unsettled`.
   - The tail, which `CELLS`, the results and his answer fix to the letter. For each result of
     fact 5 that reads the cell, in the order of check, row key and column: `As <reading>, the
     check <id> of <row key> in <column> passes.`, with ` at WARN` before `passes` where the
     result is `WARN`. After the sentence of the proving check of a correction that changes a
     digit: `With <seen> it is <n> off and fails.`, where `<n>` is `residual_seen` less its
     sign, with commas. For the four that keep every digit: `The reading keeps every digit
     Textract read.` Last: `Asked on December 22, 2026 "Do you sign off on the 45 cells as
     Astra decided them?", the owner answered "Yes, sign off on the 45"
     (docs/plans/fy2008-q1-o3-cells.md).`

   No reason names another report, since a comparison across editions decides nothing at a
   gate (decision 2).
3. **The six earlier reasons.** In each record of fact 8 the sentence on the sum that missed an
   operand is cut, and in P45 and P46 the sentence `As <value>, no check that reads it
   passes.` too. After his answer of December 21 each gains `With the 45 cells the owner
   signed on December 22, 2026 in, the check <id> of <row key> in <column> passes
   (docs/plans/fy2008-q1-o3-cells.md).`, with ` at WARN` before `passes` in P21. Nothing else
   of the six changes. So no reason says he was shown a passing sum that did not yet pass.
4. **The older null state.** `repo_with_null_readings` puts back as null the 43 and the 45,
   a state whose gates pass as they do at `12f0be8`, where the 45 are null. The test
   `test_the_signed_records_change_43_values_and_no_other` becomes
   `test_the_signed_records_change_88_values_and_no_other`: the 43 of its own list and the 45
   of `CELLS`, each from no value to its signed value, and nothing in the other four lists of
   `diff_rows`.
5. **No code changes.** No file under `packages/*/src` changes but the records file. No
   closed list gains a member and no check changes.

## The check

Each test is written first. A test of the records as built fails at the base. A test that its
row says holds at the base passes there, and the session shows that it fails on a planted
change.
One pull request owns every clause. The new file is `tests/test_fy2008_q1_o3_cells.py`. Its
tests of the records alone and of the fixtures run in CI, and its tests of release rows read
the held reports as `tests/test_signed_cells.py` does.

| Clause | What it says | The test that proves it |
| --- | --- | --- |
| C1 | The signed list is the one this plan reviewed. | Holds at the base: `test_the_signed_list_is_the_one_the_plan_reviewed` pins the sha256 of `CELLS`, `2cceef7b999815953bc07b3017943fdfccdaa9e65a9c257b6409fe2517c82279`, with 29 readings and 16 corrections, 7 lines `read` and 38 `unsettled`. |
| C2 | The 45 records are the owner's, each where its null reading stood. | `test_the_signed_cells_are_the_owner_s_45`: each line's record by id, kind, `seen` and reading, `source` OCR on a reading, `read_by` `owner` and `read_on` December 22, 2026 on a correction. `test_no_reading_of_table_o3_is_null`: no records file holds a null reading of `qcmr_personal_services`. Holds at the base: `test_each_signed_record_stands_where_its_null_reading_stood` pins the id, sha, table, page and box of the 45, as a literal the first commit takes at the base. |
| C3 | Each reason is its crop part and the tail of shape 2, and nothing else. | On the fixtures, `test_each_reason_is_its_crop_part_and_the_tail_the_list_gives`: the test builds each tail from `CELLS`, the results that read the cell and his answer, and requires the reason to end with it, one space after the crop part. So a missing or added sentence, a wrong value after `As`, a result left out and a missing `The reading keeps every digit Textract read.` each fail. `test_each_crop_part_opens_and_ends_as_shape_2_says`: it opens as `ink` says, ends `Textract read <seen>.` on a correction and so or `as Textract read.` on a reading, and holds none of `the check`, `Asked`, `FY`, `report`, `edition`, `quarter` and `later`. The Build session reads each crop part against its sheet and the reads on file, and the pull request says so. |
| C4 | Nothing else in the records file changed but the six reasons, and each of those by shape 3 alone. | Holds at the base: `test_the_rest_of_the_records_file_is_as_it_was` pins the sha256 of the file less the 45 records and less the `reason` line of the six, as a literal the first commit takes at the base. `test_the_six_earlier_reasons_change_by_the_sentences_of_shape_3`: each reason is its reason at the base, a literal of the first commit, less the cut sentences and with the new sentence at its end. |
| C5 | Each correction that changes a digit is proven by the sum the list names, and none is unproven. | On the fixtures: `test_each_correction_is_proven_by_the_sum_the_list_names` requires of each of the 12 the result `CELLS` names as a `PASS` of severity `BLOCK` with residual 0 and bound 0, a failure of that check with the value the scan read at the listed residual, and no other corrected cell that needs a sum among the cells it reads. `test_no_correction_of_table_o3_of_fy2008_q1_is_unproven`: 31 corrected cells and no `unproven_correction`. |
| C6 | The gate passes, every sum that reads a signed cell passes exactly, and the 45 change 38 results and no other. | On the fixtures: `test_the_gate_of_table_o3_of_fy2008_q1_passes_with_the_45`: no finding, 822 results, none a `MISSING_OPERAND`, and the two results of fact 3 that are not a `PASS`, by check, row, column, severity and residual, the `BLOCK` one covered by its acknowledgment. `test_every_sum_that_reads_a_signed_cell_passes_exactly`: each of the 45 is read by at least one result, each a `PASS` with residual 0 and bound 0, and the five of fact 5 are the ones no `BLOCK` result reads. `test_the_45_let_38_sums_run_and_change_no_other_result` compares the results by key with the 45 and with a null reading in the place of each: the same 822 keys, 38 from `MISSING_OPERAND` to `PASS`, which are 13 of `departments_add_up`, 13 of `parent_is_sub_blocks`, 5 of `projection_vs_adopted`, 5 of `projection_vs_target` and 2 of `ytd_variance`, and the other 784 the same in outcome, severity, residual and bound. |
| C7 | With the other 42 in, P40 is needed to prove F041, and P41 and P48 are each needed to prove F037. | On the fixtures: `test_a_cell_of_batch_1_put_back_as_null_leaves_a_correction_unproven`: with P40 null in memory the gate stops on `unproven_correction` of F041 alone, and with P41 or with P48 null on that of F037 alone. |
| C8 | The pinned counts of the table's sums move by those 38 results. | The pins move in `tests/test_personal_services_checks.py`: the citywide sums from 370, 17, 15 to 383, 17, 2, the parents sums from 1167, 20, 19 to 1180, 20, 6, `SCAN_GAPS` from 13, 12, 13 to 0, 0, 0, and `SCAN_CITYWIDE_GAPS` loses its 13 entries of `2007-09-30`. In `tests/test_held_reports.py` the citywide sums go from 2263, 57, 44 to 2276, 57, 31 and the parents sums from 6448, 124, 55 to 6461, 124, 42. Each count of `FAIL` stays. C6 holds which results moved. |
| C9 | The release holds each signed value, marked, and changes no other value. | On the rows the plan's Parquet file and CSV file each read back: `test_the_rows_of_the_signed_cells_carry_their_value_and_their_record` requires of each of the 45 its value, the text Textract read as `printed`, `reading` as reviewed for the 29 and corrected for the 16, its record's id as `review_id` and `arithmetic` as `proof`. `test_the_signed_records_change_45_values_and_no_other` plans the rows with the 45 and with a null reading in the place of each: `diff_rows` gives 45 changed values, each from no value to its signed value, and nothing in its other four lists. Outside the 45 no field of a row differs but `proof` and `check_ids`: 698 rows in `check_ids`, and 346 of them in `proof`, 301 to `ocr_arithmetic` and 45 to `arithmetic`, each from `unchecked`. `test_the_two_tables_keep_their_rows` in `tests/test_signed_cells.py` passes with no edit. |
| C10 | The older tests of signed cells hold, with the null state of shape 4. | In `tests/test_signed_cells.py`: the test of shape 4. `UNSIGNED` holds P07 and P08 alone, and its test is `test_the_two_unsigned_proposals_keep_their_null_readings`. `SIGNED_LATER` gains the 16 corrections of `CELLS`, so `test_the_corrections_of_the_two_tables_are_the_38` allows them and no other. `READS` gives `PASS` with residual 0 for the six results of fact 8, and `PROOFS` gives `arithmetic` for P45 and P46. `test_each_signed_record_says_why` passes with the reasons of shape 3. The `REST` pin of `qcmr_2007_09_30` there and in `tests/test_fy2008_cash_cells.py` moves, and C4 holds what those two pins held. |
| C11 | The notes say what the release holds. | `test_the_notes_of_the_two_tables_count_their_corrected_rows` in `tests/test_signed_cells.py` counts 16 more corrected rows of `qcmr_personal_services` than at the base. `test_table_o3_has_no_note_on_rows_with_no_value` in the new file: no row of the dataset has a record and no value, and its manifest entry holds no note that opens with the null note's words. The test of the counted notes in `tests/test_fy2008_cash_cells.py` requires a counted note where its count is not zero and none where it is zero, as `_null_notes` writes them. |
| C12 | Each sentence of the design, the deviations, the progress notes and the follow-ups that this changes is true. | The sentences are listed under "The design". Codex reads each against the code. |

Two clauses are proven by a run that the Opus owner records in the pull request before Codex
verifies it. The run only reads the two buckets.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| C13 | The planned release changes the 45 values alone. | The dry run, with a release id that no release holds, prints a diff of `added 0, removed 0, value changed 45, entity changed 0, key changed 0` against the release that `releases/latest.json` names, which is the release of the untested-readings pull request, and for the files of `qcmr_cash`, `qcmr_obligations`, `qcmr_positions` and `bib_obligation_history` the shas of that release. The pull request gives that release's id and the sha of the diff. |
| C14 | Outside this table and edition no row changes, and inside it the rows change as fact 7 says. | A script the pull request holds in its text keeps the `ReleasePlanned` that `release_command` returns for that dry run, reads each dataset's Parquet bytes from its `blobs` by the sha in `plan.files`, and compares every field of every row with the rows of the release before, by `key_of`: the same keys, 743 rows that differ, each of `qcmr_personal_services` and `qcmr:2007-09-30:none`, by the fields and counts of fact 7. |

## The pull request

One pull request, `step-08/p-o3-fy2008-q1`, on `main`: `feat(datadesk): publish the owner's
readings of the 45 blank cells of Table O-3 of FY2008 Q1`. The signed list and this plan are
its first commits. One Build session on Opus builds it, tests first, and Codex verifies and
reviews it with `codex-review pr fy2008-q1-o3-cells main`.

Before any test, the session runs `rerun.sh` at its base. A result file that differs from
that of `12f0be8` is read, and a number of "What a run found" that differs goes to the hub
before a pin moves. `m7.py`, the helper's list of pins, is not run again: it holds the pins of
`12f0be8`, and the untested-readings pull request moves one of them. Then the commits go in
this order: the literals of C2 and C4 taken at the base, the records with the tests of C1 to
C7, the pins of C8 to C11, the docs.

Files it may touch:

- `packages/datadesk/src/datadesk/data/records/qcmr/qcmr_2007_09_30.toml`, and no other file
  under `packages/*/src`.
- Tests under `tests/`: the new `test_fy2008_q1_o3_cells.py`, `test_signed_cells.py`,
  `test_fy2008_cash_cells.py`, `test_personal_services_checks.py` and `test_held_reports.py`.
  A pin of another test file moves only by a signed cell or by a sum that a signed cell lets
  run, and the pull request lists each with its old and new value.
- Docs: `docs/design.md`, `docs/deviations/step-08.md`, `docs/progress.md`,
  `docs/followups.md` and `docs/plan-notes.md`.

No word fixture changes and none is regenerated. No run calls Textract, and none writes to a
bucket before the owner's go. Nothing under `../gov-budget-data` is touched.

## The release

Each stop is the owner's.

1. The pull request is built and the gates pass.
2. Once `releases/latest.json` names the release of the untested-readings pull request, the
   Build session runs the dry run of C13 and C14 at its head and records both in the pull
   request. A dry run made against release `2026.12.23` would also show that pull request's
   three cash values, so it is not made.
3. Codex verifies and reviews, then the fix round and the Fable read. The dry run is repeated
   at the verified head if a file under `packages/*/src` changed after it.
4. The session draws the edition's sheet with `datadesk readings`, cuts the 45 records and
   the six of shape 3 into a paged PDF and sends it to him, since a reading is released only
   after his look at its sheet (decision 30).
5. It publishes only on his go typed in that session, with `--accept-diff` and the sha of the
   dry run's diff. If the pointer names another release by then, it repeats the dry run
   first. After the run it records in the pull request the release before, the accepted sha
   and the line `released <id>: the pointer names it`.
6. The landing needs his word too.

Each release run needs the four `DATADESK_R2_*` variables and `DATADESK_R2_RELEASE_BUCKET`. A
dry run only reads the two buckets. A `--publish` run stages the plan in the archive bucket,
writes the release bucket and moves the pointer.

## The design

- Section 16, the table of decisions: a new row, 52 where the untested-readings pull request
  took 51, records his sign-off of the 45 in his words and what he was shown, with the hub's
  correction marked as made after it.
- At `12f0be8` a `grep` of `docs/design.md` for `null reading` beside `O-3`,
  `personal_services` or `FY2008 Q1` finds rows of that table alone. They are history and
  stay. The build greps again at its base and changes a sentence it finds that the 45 make
  false.
- `docs/deviations/step-08.md`: a new entry for this pull request. The sentence at line 1482,
  "Twelve null readings of O-2 and O-3 in FY2008 Q1 and Q2 still hold a point form", counts
  eight, and the sentence at 1556 no longer names P40, P41 and P48 as waiting. Calls 95 and
  96, at lines 1460 to 1468, say that no passing check reads P45 or P46. Each gains a dated
  sentence that the sum of fact 8 passes since this pull request, with the count of the 24
  that a passing `BLOCK` check of bound 0 reads, which the build takes from a run. So does the
  entry of the untested-readings pull request that says P40, P41 and P48 stay blank.
- `docs/followups.md`, line 1266: the follow-up on P40, P41 and P48 closes.
- `docs/progress.md`: one entry, with the release's count of null readings of Table O-3 at 0.
- `docs/plan-notes.md`: a note that Table O-3 of FY2008 Q2 is the one O-3 gate still held.

## Questions for the owner

None. He signed the 45 values, and fact 3 found nothing that fails.

## Calls the owner may overturn

1. **The six earlier reasons are reworded.** Each loses a sentence that turned false and gains
   one that names the sum and the day it came to pass. What he signed on December 21 does not
   change.
2. **A reason names no later report.** His sign-off rested in part on what later reports
   print, and this plan records that. A record's reason holds the crop, Textract's text, the
   sums of its own page and his answer.
3. **38 reasons say the crop does not settle a glyph.** That is every cell where one of
   Astra's reads leaves a glyph open or reads it otherwise. The value published is the one he
   signed.
4. **F020, F021 and F032 are read by a `WARN` sum alone.** Each keeps the scan's digits, and
   the sum of its department's parts passes exactly. Their rows say `arithmetic`, as the
   release's rule gives it for any passing sum.
5. **This pull request waits for the untested-readings one.** Stacking the two would start it
   sooner and tie their landings together.

## Risks to probe

1. **The base moves.** The untested-readings pull request changes the corrected note's words,
   adds a note and changes two records of this file. The rerun at the base is the guard, and
   each literal of C2 and C4 is taken there.
2. **A crop sentence that says too much.** The Build session reads each of the 45 reasons
   against its sheet, and the pull request says so. A sentence that a sheet does not bear out
   is cut to what `ink` allows.
3. **The comparisons across editions.** The session runs `datadesk check` at the base and at
   the head and gives the series lines of `qcmr_personal_services` in the pull request. A
   signed value that differs from what another edition prints stops nothing, and the list of
   them goes to the owner before the release.
4. **A pin the Plan run did not find.** Fact 7 and C8 were counted on one edition. A count of
   the held run that differs is reported with both numbers before it is changed.
5. **Memory.** One heavy run at a time on the 16 GB machine.

## Verification

The six gates of `just gates` at the head. Its pytest gate may run as six processes by file,
to stay within memory. The pull request then says so and shows that the tests they collected
are those of one `uv run pytest --collect-only`. The held tests of
`tests/test_fy2008_q1_o3_cells.py`, `tests/test_signed_cells.py`, `tests/test_held_reports.py`
and `tests/test_qcmr_release_plan.py`, with none skipped. A worktree has no `.env`: those tests,
`datadesk readings`, `datadesk check` and each release run are run from the worktree's root
with `--env-file /Users/nhand/DataProjects/phillyledger/.env`, and the held tests also need
`DATADESK_HELD_PDFS`. Then `codex-review pr fy2008-q1-o3-cells main`, one fix round and
`codex-review fix`, and one read of the whole diff by a Fable delegate.

## Codex review

Codex read this plan at `84d3e8e` (`.codex-review/fy2008-q1-o3-cells-plan-84d3e8e5.md`). On its
own run in memory it got the 45 values, the 38 results that come to pass, the two failures,
the 743 rows and the proof of each of the 12. It gave ten findings. The hub opened each quote
and ran each command, kept all ten and revised the plan for each.

1. **The rerun before the tests stops on the planned base.** Kept. `m7.py` asserts a pin of
   `tests/test_fy2008_cash_cells.py` that the untested-readings pull request redefines. Codex
   would bring the script into line with it. The plan drops `m7.py` from the rerun instead,
   since it lists pins and measures none of facts 1 to 7, and `rerun.sh` ran on that branch at
   `6fb6e58` to the same bytes (fact 11).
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

