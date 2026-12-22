# The 45 blank cells of Table O-3 of FY2008 Q1

The plan of one pull request. It is not a numbered build step, so it holds its own check table
(`docs/plans/README.md`), and `docs/deviations/step-08.md` records what it changes in the
design. It is built on `main` once the pull request of `docs/plans/untested-readings.md` has
landed, since both change `qcmr_2007_09_30.toml` and the notes of the release.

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
the data folder, and check the edition through `check_all`. `run.sh` reruns them, and
`O3_Q1_WORKTREE` and `O3_Q1_HEAD` point them at another checkout.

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

Not measured: no pytest ran with the 45 in, and no whole release was planned, so the diff
against the release before is worked out from fact 7. The comparisons across editions were not
run with the 45 in. They are `WARN`, and no edition's report or release file holds one.

## The shapes

1. **The records.** Each of the 45 null readings of `CELLS` becomes the record its line
   names, where it stands, with its `id`, `doc_sha256`, `table`, `page`, `box` and `seen` as
   they are. A `reading` line keeps `[[reading]]` and `source = "ocr"` and gains `reading`. A
   `correction` line becomes a `[[correction]]` with `reading`, `read_by = "owner"` and
   `read_on = 2026-12-22`, and loses `source`, as the corrections of December 21 are written.
2. **The reason of each.** In this order, and nothing else:
   - One sentence on the crop. It opens `The crop shows` where the line's `ink` is `read`,
     which is where every read on file gives the signed text: Astra's blind reads and its ink
     read. It opens `The crop does not settle` where `ink` is `unsettled`, names each glyph
     that a read on file leaves open or reads otherwise, and says of that glyph only what it
     could be. It gives the text Textract read. 7 lines are `read` and 38 are `unsettled`.
   - One sentence for each result of fact 5 that reads the cell: `As <reading>, the check
     <id> of <row key> in <column> passes.`, with ` at WARN` before `passes` for
     `parent_is_sub_blocks`. After the proving check of a correction that changes a digit:
     `With <seen> it is <n> off and fails.`, with `residual_seen` less its sign.
   - For the four that keep every digit: `The reading keeps every digit Textract read.`
   - `Asked on December 22, 2026 "Do you sign off on the 45 cells as Astra decided them?",
     the owner answered "Yes, sign off on the 45" (docs/plans/fy2008-q1-o3-cells.md).`

   No reason names another report, since a comparison across editions decides nothing at a
   gate (decision 2). The Opus owner writes each crop sentence from the cell's crop on Astra's
   sheet, `p2_01` to `p2_12` of `.cache/astra-review/batch-2/sheets/` and `01` to `03` of
   `batch-1/sheets/`, beside `blind_read` and `ink_read` of the two decision files.
3. **The six earlier reasons.** In each record of fact 8 the sentence on the sum that missed an
   operand is cut, and in P45 and P46 the sentence `As <value>, no check that reads it
   passes.` too. After his answer of December 21 each gains `With the 45 cells the owner
   signed on December 22, 2026 in, the check <id> of <row key> in <column> passes
   (docs/plans/fy2008-q1-o3-cells.md).`, with ` at WARN` before `passes` in P21. So no reason
   says he was shown a passing sum that did not yet pass.
4. **The older null state.** `repo_with_null_readings` puts back as null the 43 and the 45,
   a state whose gates pass as they do at `12f0be8`, where the 45 are null. The test
   `test_the_signed_records_change_43_values_and_no_other` becomes
   `test_the_signed_records_change_88_values_and_no_other`: the 43 of its own list and the 45
   of `CELLS`, each from no value to its signed value, and nothing in the other four lists of
   `diff_rows`.
5. **No code changes.** No file under `packages/*/src` changes but the records file. No
   closed list gains a member and no check changes.

## The check

Each test is written first and fails at the base, unless its row says it passes with no edit.
One pull request owns every clause. The new file is `tests/test_fy2008_q1_o3_cells.py`. Its
tests of the records alone and of the fixtures run in CI, and its tests of release rows read
the held reports as `tests/test_signed_cells.py` does.

| Clause | What it says | The test that proves it |
| --- | --- | --- |
| C1 | The signed list is the one this plan reviewed. | `test_the_signed_list_is_the_one_the_plan_reviewed` pins the sha256 of `CELLS`, `2cceef7b999815953bc07b3017943fdfccdaa9e65a9c257b6409fe2517c82279`, with 29 readings and 16 corrections, 7 lines `read` and 38 `unsettled`. |
| C2 | The 45 records are the owner's, each where its null reading stood. | `test_the_signed_cells_are_the_owner_s_45`: each line's record by id, kind, `seen` and reading, `source` OCR on a reading, `read_by` `owner` and `read_on` December 22, 2026 on a correction. `test_each_signed_record_stands_where_its_null_reading_stood` pins the id, sha, table, page and box of the 45 null readings, as a literal the first commit takes at the base. `test_no_reading_of_table_o3_is_null`: no records file holds a null reading of `qcmr_personal_services`. |
| C3 | Each reason says what shape 2 allows and no more. | `test_each_reason_opens_as_its_ink_reads`: `The crop shows ` for `read` and `The crop does not settle ` for `unsettled`. `test_each_reason_names_the_sums_that_read_its_cell`, on the fixtures: the phrases `the check <id> of <row> in <column> passes`, with ` at WARN` where the result is `WARN`, are those of the results that read the cell and no other, and each of the 12 holds `With <seen> it is <n> off and fails.` after its proving check. `test_each_reason_ends_with_the_question_and_his_answer`. `test_no_reason_names_another_report`: none of the 45 holds `FY20`, `report` or `edition`. |
| C4 | Nothing else in the records file changed but the six reasons. | `test_the_rest_of_the_records_file_is_as_it_was` pins the sha256 of the file less the 45 records and less the `reason` line of the six, as a literal the first commit takes at the base, where the test passes. `test_the_six_earlier_reasons_say_which_sum_now_passes`: each of the six holds its question and answer of December 21 as before, the sentence of shape 3 after them, and none of `misses an operand`, `proves nothing` and `no check that reads it passes`. |
| C5 | Each correction that changes a digit is proven by the sum the list names, and none is unproven. | On the fixtures: `test_each_correction_is_proven_by_the_sum_the_list_names` requires of each of the 12 the result `CELLS` names as a `PASS` of severity `BLOCK` with residual 0 and bound 0, a failure of that check with the value the scan read at the listed residual, and no other corrected cell that needs a sum among the cells it reads. `test_no_correction_of_table_o3_of_fy2008_q1_is_unproven`: 31 corrected cells and no `unproven_correction`. |
| C6 | The gate passes, and every sum that reads a signed cell passes exactly. | On the fixtures: `test_the_gate_of_table_o3_of_fy2008_q1_passes_with_the_45`: no finding, 822 results, none a `MISSING_OPERAND`, and the two results of fact 3 that are not a `PASS`, by check, row, column, severity and residual, the `BLOCK` one covered by its acknowledgment. `test_every_sum_that_reads_a_signed_cell_passes_exactly`: each of the 45 is read by at least one result, each a `PASS` with residual 0 and bound 0, and the five of fact 5 are the ones no `BLOCK` result reads. |
| C7 | The 45 stand together. | On the fixtures: `test_a_signed_cell_put_back_as_null_stops_the_gate`: with P40 null in memory the gate stops on `unproven_correction` of F041 alone, and with P41 or with P48 null on that of F037 alone. |
| C8 | The counts of the table's sums move by the 38 results alone. | The pins of fact 3 move in `tests/test_personal_services_checks.py`: the citywide sums from 370, 17, 15 to 383, 17, 2, the parents sums from 1167, 20, 19 to 1180, 20, 6, `SCAN_GAPS` from 13, 12, 13 to 0, 0, 0, and `SCAN_CITYWIDE_GAPS` loses its 13 entries of `2007-09-30`. In `tests/test_held_reports.py` the citywide sums go from 2263, 57, 44 to 2276, 57, 31 and the parents sums from 6448, 124, 55 to 6461, 124, 42. Each count of `FAIL` stays. |
| C9 | The release holds each signed value, marked, and changes no other value. | On the rows the plan's Parquet file and CSV file each read back: `test_the_rows_of_the_signed_cells_carry_their_value_and_their_record` requires of each of the 45 its value, the text Textract read as `printed`, `reading` as reviewed for the 29 and corrected for the 16, its record's id as `review_id` and `arithmetic` as `proof`. `test_the_signed_records_change_45_values_and_no_other` plans the rows with the 45 and with a null reading in the place of each: `diff_rows` gives 45 changed values, each from no value to its signed value, and nothing in its other four lists. Outside the 45 no field of a row differs but `proof` and `check_ids`: 698 rows in `check_ids`, and 346 of them in `proof`, 301 to `ocr_arithmetic` and 45 to `arithmetic`, each from `unchecked`. `test_the_two_tables_keep_their_rows` in `tests/test_signed_cells.py` passes with no edit. |
| C10 | The older tests of signed cells hold, with the null state of shape 4. | In `tests/test_signed_cells.py`: the test of shape 4. `UNSIGNED` holds P07 and P08 alone, and its test is `test_the_two_unsigned_proposals_keep_their_null_readings`. `SIGNED_LATER` gains the 16 corrections of `CELLS`, so `test_the_corrections_of_the_two_tables_are_the_38` allows them and no other. `READS` gives `PASS` with residual 0 for the six results of fact 8, and `PROOFS` gives `arithmetic` for P45 and P46. `test_each_signed_record_says_why` passes with the reasons of shape 3. The `REST` pin of `qcmr_2007_09_30` there and in `tests/test_fy2008_cash_cells.py` moves, and C4 holds what those two pins held. |
| C11 | The notes say what the release holds. | `test_the_notes_of_the_two_tables_count_their_corrected_rows` in `tests/test_signed_cells.py` counts 16 more corrected rows of `qcmr_personal_services` than at the base. `test_table_o3_has_no_note_on_rows_with_no_value` in the new file: no row of the dataset has a record and no value, and its manifest entry holds no note that opens with the null note's words. The test of the counted notes in `tests/test_fy2008_cash_cells.py` requires a counted note where its count is not zero and none where it is zero, as `_null_notes` writes them. |
| C12 | Each sentence of the design, the progress notes and the follow-ups that this changes is true. | The sentences are listed under "The design". Codex reads each against the code. |

Two clauses are proven by a run that the pull request quotes.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| C13 | The new release follows the one before it and changes the 45 values alone. | The dry run at the verified head, with a release id that no release holds, prints a diff of `added 0, removed 0, value changed 45, entity changed 0, key changed 0` against the release that `releases/latest.json` names, and for the files of `qcmr_cash`, `qcmr_obligations`, `qcmr_positions` and `bib_obligation_history` the shas of that release. |
| C14 | Outside this table and edition no row changes. | A script the pull request holds in its text reads `ReleasePlanned.plan` of that dry run and the rows of the release before, by key: 743 rows differ, each of `qcmr_personal_services` and `qcmr:2007-09-30:none`, by the fields and counts of fact 7. |

## The pull request

One pull request, `step-08/p-o3-fy2008-q1`, on `main`: `feat(datadesk): publish the owner's
readings of the 45 blank cells of Table O-3 of FY2008 Q1`. The signed list and this plan are
its first commits. One Build session on Opus builds it, tests first, and Codex verifies and
reviews it with `codex-review pr fy2008-q1-o3-cells main`.

Before any test, the session reruns `run.sh` and `m8.py` at its base with `O3_Q1_WORKTREE` and
`O3_Q1_HEAD` set. A number that differs from "What a run found" goes to the hub before a pin
moves. Then its commits go in this order: the literals of C2 and C4 taken at the base, the
records with the tests of C1 to C7, the pins of C8 to C11, the docs.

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

1. The pull request is built and verified: the gates, Codex's review, the fix round and the
   Fable read.
2. The Build session draws the edition's sheet with `datadesk readings`, cuts the 45 records
   and the six of shape 3 into a paged PDF and sends it to him, since a reading is released
   only after his look at its sheet (decision 30).
3. It runs the dry run of C13 and C14 at the verified head and shows him their lines.
4. It publishes only on his go typed in that session, with `--accept-diff` and the sha of the
   dry run's diff. The landing needs his word too.

A dry run only reads the two buckets. A `--publish` run stages the plan in the archive bucket,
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
  eight, and the sentence at 1556 no longer names P40, P41 and P48 as waiting.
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
5. **Memory.** One heavy run at a time on the 16 GB machine. The gates run split into six
   pytest processes by file, and the pull request says so.

## Verification

`just gates` at the head, with pytest's summary line quoted. The held tests of
`tests/test_fy2008_q1_o3_cells.py`, `tests/test_signed_cells.py`, `tests/test_held_reports.py`
and `tests/test_qcmr_release_plan.py`, with none skipped. A worktree has no `.env`: those tests,
`datadesk readings`, `datadesk check` and each release run are run from the worktree's root
with `--env-file /Users/nhand/DataProjects/phillyledger/.env`, and the held tests also need
`DATADESK_HELD_PDFS`. Then `codex-review pr fy2008-q1-o3-cells main`, one fix round and
`codex-review fix`, and one read of the whole diff by a Fable delegate.
