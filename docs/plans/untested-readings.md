# A reading no sum can test

The plan of one pull request. It is not a numbered build step, so it holds its own check table
(`docs/plans/README.md`), and `docs/deviations/step-08.md` records what it changes in the
design. It builds on pull request 120, which is on `main` as `12f0be8`.

The owner's goal is to publish the values he signed for scanned cells where no sum on the page
can tell his value from the scan's, each marked so that a reader of the release sees that no
sum tests it. With it go two places where release `2026.12.23` and its records say more than
the evidence holds.

## The owner's decision

- **December 21, 2026.** Question 3 of `docs/plans/fy2008-cash.md` said that publishing A056
  and A107 "takes a new kind of record: his reading of a digit, marked in the release as one
  that no sum can test", and recommended "yes to the rule, planned as the next small piece,
  with the two cells blank in this release". He answered "Yes" (decision 50).
- **December 22, 2026.** The hub told him pull request 120 was verified and gave "Two things
  to weigh before you say publish. Neither is a wrong number." The first: "Four record reasons
  say too much. For A020, A060, A102 and A109 the reason says "The crop shows" your value. No
  reader on file read it from the ink alone. Each stands on its sum and your sign-off." The
  second: "The release's notes miscount nine rows. Seven values are counted as read "on the
  page" where the sum and your sign-off give the digit. A056 and A107 are counted as cells a
  reviewer could not read, though you signed both." It ended "I would publish and fix both
  with the next piece, the rule for a reading no sum can test, since that piece changes these
  notes anyway." He answered "Okay do it".
- **December 22, 2026, after Codex's review.** The hub showed him this plan with question 1 in
  its six lines, as "Questions for the owner" words them, and "A056 at 5.8 and A107 at 27.6
  both meet it. I recommend yes." For question 2 it sent him the sheet of the May cell and gave
  three things. For 17.6: "its row closes exactly at 17.6 and is 0.2 off at 17.8. Its column is
  0.1 off at 17.6 and 0.3 off at 17.8, and no passing revenue month column in the 50
  text-layer reports is 0.3 off." For 17.8: "the ink. The scan and both blind crop reads gave
  17.8." And "One caveat: the column evidence assumes A107 is 27.6, a value no reader read
  from the ink. The row evidence does not depend on A107." It said "I recommend yes. Without it
  the cell stays 17.8 with no mark." It named three of the calls below: A107's 27.6 "is the
  value that closes its row. Its reason will say that no reader read it from the ink"; "P40,
  P41 and P48 of Table O-3 stay blank, since no sum reads them"; and "The note on corrected
  rows drops "read on the page" in every dataset." It ended "Yes to both questions as
  recommended, and start the Opus build?" He answered "Yes".
- A hub finding of December 22, 2026, made after his yes: the reason he was given for P40, P41
  and P48 was loose, since one sum reads each of them, `departments_add_up` under `actual_fy1`,
  which is exact and misses an operand.
- A finding of December 22, 2026, made after his yes: two claims of the hub quoted above were
  false. No reader had read 27.6 from the ink, it said, and Opus 5.6's two blind crop reads of
  December 21 both gave 27.6, with the digit marked as a 6 or an 8. No reader on file had read
  his value of A020, A060, A102 or A109 from the ink, it said, and at least one of the same two
  reads of each gave it. He was told of A107 and asked whether to correct its record before the
  release, and he answered "Fix it first" (entry 131 of `docs/deviations/step-08.md`).
- The hub's message said the plan lists nine calls and gave those three. The other six are
  his to read in "Calls the owner may overturn" before the release.

## What a run found

Each count is of a run at `a179f86`, whose files are those of `main` at `12f0be8`, from the
scripts of `.cache/astra-review/untested/` in the main checkout. An Opus helper wrote them, and
the hub ran them again to the same bytes. "The May cell" is Locally Generated Non-tax under
May 31 on page 68 of FY2008 Q2.

1. **Two sums read each cell, and each passes at every value tried.** Both are BLOCK and read
   the cell as a part: its row, `months_add_to_total`, under a bound of 0.65, and its column
   under 0.55, `classes_add_up` for A056 and `lines_add_up` for A107 and the May cell, which
   are in one result. No other result reads any of the three, the checks between the two
   pages among them. A residual is the printed total less its parts.

   | Cell at | Column | Its row |
   |---|---|---|
   | A056 at 5.6, as the scan read | 0.2 | 0.2 |
   | A056 at 5.8, as signed | 0.0 | 0.0 |
   | A107 at 27.0, as the scan read, the May cell at 17.8 | 0.3 | 0.6 |
   | A107 at 27.0, the May cell at 17.6 | 0.5 | 0.6 |
   | A107 at 27.6, as signed, the May cell at 17.8 | -0.3 | 0.0 |
   | A107 at 27.6, the May cell at 17.6 | -0.1 | 0.0 |
   | A107 at 27.8, as two crop reads gave, the May cell at 17.8 | -0.5 | -0.2 |
   | A107 at 27.8, the May cell at 17.6 | -0.3 | -0.2 |

   The May cell's own row is -0.2 at 17.8 and 0.0 at 17.6. As the records stand, both sums of
   A056 and of A107 miss an operand, and so does the May column.
2. **The gate refuses all three as corrections, and nothing else moves.** Planted as
   `[[correction]]` records, each gives one `unproven_correction`, "every passing check passes
   with the value OCR read for the corrected cell", and `_refuting` returns no result for any
   of them, with A056 and A107 in and with the May cell in as well. No other finding of either
   cash gate changes.
3. **What the sums of the 50 editions with a text layer do.** A row or a column of rounded
   months is exact in half of them or fewer, so a miss of 0.1 or 0.2 says little, and a
   larger one says a lot.

   | Sum, text layer | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 | more | Total |
   |---|---|---|---|---|---|---|---|
   | Expense rows, `months_add_to_total` | 317 | 321 | 58 | 3 | 1 | 0 | 700 |
   | Revenue rows, `months_add_to_total` | 315 | 305 | 77 | 3 | 1 | 0 | 701 |
   | Expense month columns, `classes_add_up` | 300 | 267 | 32 | 1 | 0 | 0 | 600 |
   | Revenue month columns, `lines_add_up` | 218 | 284 | 86 | 0 | 0 | 12 | 600 |

   The 12 are the failing months of one edition, December 31, 2024, each off by 132 or more.
   So A056's 5.6 leaves two sums 0.2 off, as 58 of 700 rows and 32 of 600 columns are, and no
   sum can tell it from 5.8. Three later reports print 5.8 for the month (fact 5 of
   `docs/plans/fy2008-cash.md`). A107's 27.0 leaves
   its row 0.6 off, which no row of 1,401 is. Of the six pairs of fact 1, only 27.6 with 17.6
   leaves the May column within 0.2. Every other pair leaves it 0.3 or 0.5 off, which no
   revenue month column that passes is. The ink leans the other way on the May cell. The scan
   read 17.8 at a confidence of 97.80, Astra's two crop reads gave 17.8, and its five runs with
   the context gave 17.6 three times and 17.8 twice (fact 8 of `docs/plans/fy2008-cash.md`).
   On these two scans a 6 often reads as an 8: ten of their 43 corrections on file read a 6
   where the scan read an 8.
4. **What a release would change.** With A056 and A107 in, the rows of 46 keys change, 23 of
   `qcmr_cash_expense` of FY2008 Q1 and 23 of `qcmr_cash_revenue` of FY2008 Q2, and no row of
   another table. All 46 gain a check id: 44 gain one, and A056 and A107 gain two. Those two
   also gain a value, and their `reading` goes from `reviewed` to `untested`. Two others change
   proof, both in FY2008 Q1: A054, Materials, Equipment in April, from `unchecked` to
   `arithmetic`, and Debt Service-Long Term in July from `unchecked` to `ocr_arithmetic`. The
   May cell is one of the 46, since A107 completes its column. On a yes to question 2 no other
   key changes, and the May row also changes its value from 17.8 to 17.6, its `reading` from
   `direct` to `untested`, its `review_id` from none to its record and its proof from
   `ocr_arithmetic` to `unchecked`. The run planted the cells as corrections, so it calls them
   `arithmetic` where shape 3 gives `unchecked`.
5. **The old release holds the scan's value for all three**: 5.6, 27.0 and 17.8
   (`docs/evidence/baseline/qcmr_cash_expense_2026.08.02.tsv` and
   `qcmr_cash_revenue_2026.08.02.tsv`).
6. **Five reasons say "The crop shows" his value where the blind read does not hold it.** Of the
   cash records of the two editions, 159 have a reason that opens "The crop shows". For 144 the
   cell agrees with the old release, so it has no line and no blind read on file, and all 144
   are plain readings that keep the scan's digits. The other 15 have a line in
   `docs/evidence/resolved/qcmr_cash_*.tsv`: 12 corrections and 3 readings. The `prints` field
   of the line holds the record's value for ten of them and not for five: `48.8` for A020
   (signed 46.8), `780.0` for A024 (790.0), `8.3` for A060 (6.3), `[89]8.2` for A102 (96.2) and
   `3[68]0.8` for A109 (360.6). Follow-up 3 of pull request 120 named four of them, and A024 is
   the fifth.
7. **The pins.**
   - `Reading`: `packages/checkedtables/tests/test_cells.py:37` and `test_library_shape.py:516`.
     `FIELD_SNAPSHOT` of `test_library_shape.py` pins each kit dataclass's fields.
   - The words of `_CORRECTED_NOTE`: `tests/test_positions_release_plan.py:118` and design
     section 3.3 (line 3785). `tests/golden/canary_manifest.json` holds no such note, and
     `tests/test_bib_history_release_plan.py` asserts no note.
   - The evidence: `LINE_KINDS` of `tests/test_evidence.py` pins 7 `null_reading` and 19
     `corrected` lines, `LINE_READERS` pins two readers, and `named_values()` takes a
     correction or a record of `recorded()`, which leaves the two `WAITS` out.
   - The records files: `REST` of `tests/test_signed_cells.py` pins the sha256 of
     `qcmr_2007_09_30.toml` less the 43 cells of an earlier list, so it holds the blocks of
     A020, A024, A056 and A060. `signed_records()` there takes two classes of record.
   - The release: `RowState` holds a value and an entity alone, so the diff a dry run prints
     shows no change of `reading`, `proof`, `review_id` or `check_ids`. `planned_on_2026_12_15`
     of `tests/test_qcmr_release_plan.py` plans on an older release.
   - The held gates: `tests/test_qcmr_release_plan.py` and `tests/test_held_reports.py` hold
     which three gates stop and a count, and not the findings that stop them.
8. **The May cell has no crop and no line.** `docs/evidence/crops/qcmr_resolved.tsv` holds two
   rows of that column, Other Governments and A107. `tests/test_evidence.py:495` asks one crop
   for each line.

## The shapes

0. **An untested reading is a record of its own.** `checkedtables.records` gains
   `UntestedReading`, with the fields of a `CorrectedReading`: an id, a file, a table, a page,
   a box, `seen`, a `reading` that is never null, a reason, `read_by` and `read_on`.
   `CellReading` is `ReviewedReading | CorrectedReading | UntestedReading`, and every `match`
   on it ends in `assert_never`, so `ty check` names each place that must handle the new
   member. `Reading` gains `UNTESTED = "untested"` after `CORRECTED`. A records file writes it
   as `[[untested]]`, with the keys of a `[[correction]]`.
   - **It reads one number as another.** `checkedtables.lex` gains `untested_ok(seen, reading)`:
     `correction_ok` holds, and `seen`, less the mark glyphs that end it, reads as a number. So
     "5.6" to "5.8" passes, and "3.810.1" to "3870.1", "t" to "0" and ".1,816,142" to
     "1,816,142" fail, though each is a correction. The loader refuses an `[[untested]]` that
     fails it as `records_bad_value`.
   - **The cell.** `apply_reading` takes it as clause 3 of design section 16.4 takes a
     correction, with two differences: only an `Amount` takes it, so an `Unreadable` is
     `reading_refused`, and `untested_ok` of the cell's text stands where `correction_ok`
     does. It gives an `Amount` of the reading's number with the cell's text and words,
     `Reading.UNTESTED` and the record's id. `assemble` refuses a count of decimals that is
     not its column's, as it does for a correction. Two records of any two kinds on one cell
     are `duplicate_reading`.
   - So `seen_value` of an untested `Amount` is never None, and `correction_keeps_digits`
     keeps its contract: it is not called on one.

   It is a third record and not a field of a correction, so a `[[correction]]` still claims a
   proof and the gate still asks for it.
1. **The gate holds it to the sums, and to its own claim.** `datadesk.core.checks.run` gains
   `refused_untested_readings(tables, checks, report) -> tuple[Finding, ...]`, whose findings
   join an edition's report beside those of `unproven_corrections`, before any acknowledgment
   is matched, so no acknowledgment covers one. It returns a BLOCK finding
   `refused_untested_reading`, on the row's page with the subject
   `<sha8>:untested:<record id>`, for each untested cell unless all of these hold. "Reads" is
   as its total or as a part, at any severity.
   - **A sum reads it.** At least one result reads the cell.
   - **Every sum that reads it is whole and holds.** Each such result is a `PASS`. A `FAIL`, a
     `MISSING_TOTAL` and a `MISSING_OPERAND` each stop it, an acknowledged failure too.
   - **None is exact.** No such result has a bound of zero. An exact sum either tells his value
     from the scan's, and then the cell takes a correction, or does not turn on the cell at
     all, as `0 = general - general`.
   - **Each holds with the scan's value.** Each such result is a `PASS` again when the checks
     run with `seen_value` in the cell's place. One that fails tells the two values apart, so
     the cell takes a correction. One that can no longer be evaluated stops it as well.
   - **Two in one sum hold with every mix.** A result reads two untested cells at most. One
     that reads two is also a `PASS` with both at the scan's values. One that reads three or
     more stops each of them.

   The function swaps cells with `_with_cell` and runs `run_checks` again, once for each cell
   and once for each pair that one result reads. `_refuting` and `unpinned_values` do not
   change. In an edition that passes its gate no exact result reads an untested cell, so no
   pin of decision 46 rests on one, and a stopped edition publishes nothing.
2. **A proof of a correction reads no untested cell.** In `unproven_corrections` a proof is one
   `PASS` that refutes the value OCR read and reads no other corrected cell that needs a sum.
   It must also read no untested cell, since that cell's value could be the scan's, and the
   sum could then pass with both of the scan's values.
3. **Its row is marked and has no proof.** `_proven` of `core/release/proof.py` gives an
   untested cell `Proof.UNCHECKED`, whatever reads it, and keeps its `check_ids`, the checks
   that pass with it. Its release row has `reading = untested`, the scan's words in `printed`
   and the record in `review_id`. The mark is the fourth member of `Reading`, and the meaning
   of `unchecked` in design section 8.3 gains "or the cell is an untested reading". A
   release file writes `reading` as text that `Reading` checks (`_named(Reading)` in
   `core/release/encode.py`), so no file of a dataset without such a row changes.
4. **The notes count it apart, and say less of a correction.** `_null_notes` of
   `core/release/plan.py` counts the rows whose `reading` is `untested` under a fourth note:
   "Rows whose value a named reader gave in place of the scan's words, where each sum that
   reads the cell holds with either, so printed holds those words, reading is untested and
   review_id names the record". `_CORRECTED_NOTE` becomes "Rows whose value a named reader
   gave in place of the scan's words, so printed holds those words, reading is corrected and
   review_id names the record". It no longer says "read on the page", which the records of
   seven rows of `2026.12.23` do not bear out (A129, A136, A144, A152, A153, A156 and P44).
   `_NULL_NOTE` keeps its words. It miscounts A056 and A107 today, and shape 5 gives both a
   value.
5. **The records.** In `data/records/qcmr/qcmr_2007_09_30.toml` the null reading of A056
   becomes an `[[untested]]` of the same id, box and seen text, with the reading "5.8". In
   `qcmr_2007_12_31.toml` the null reading of A107 becomes one with the reading "27.6". Both
   name the owner and December 21, 2026. Each reason gives the sums that read the cell with
   their residual at his value and at the scan's, what the blind reads on file hold, and the
   question and his answer. A107's says that two blind reads gave 27.8 and two gave 27.6, and
   that its row gives the value. On a yes to question 2 the May cell of Locally Generated
   Non-tax gains an `[[untested]]` that reads "17.6" for "17.8", with the day of his answer.
   A009, A013 and A063 keep their null readings. `docs/evidence/signed/fy2008_cash_cells.tsv` does not change.
6. **Five reasons say what the reads on file hold.** The reasons of A020, A024, A060, A102 and
   A109 open with "The crop shows" his value, and the blind read on file of each holds the
   scan's digit or leaves it open (fact 6). Each is reworded as A129's is: the crop does not
   settle the digit, and the sum gives the value. A test holds each record of the two editions
   whose cell has a line: its reason opens "The crop shows" a value only when that value is
   one of the texts `glyph_texts` gives of the line's `prints`. That covers every correction
   that makes the claim. It does not cover the 144 plain readings of fact 6, which have no
   blind read on file and stand on his look at their sheets.
   - **A sixth reason, a hub finding of December 22, 2026 made after the owner's yes.** The
     reason of A054, Materials, Equipment in April of FY2008 Q1, says "No sum that reads it
     runs, since each misses another cell." With A056 valued, `months_add_to_total` of its row
     runs and passes (fact 4), so the sentence is false. The build puts in its place the sum
     that now reads the cell and its residual, taken from a run, and leaves the rest of the
     reason as it is. A015 holds the same sentence, and it stays, since a run shows that no sum
     that reads A015 runs. A second test holds each record of the two editions that makes the
     claim to the results that read its cell. It changes no published value.
   - **A seventh reason, found by Codex's review on December 22, 2026, after the owner's yes, and
     allowed by the hub.** The reason of A030 claimed 3.810.1, and its line's blind read is
     `3,810.1`. It now says that the crop does not settle the first separator.
7. **The evidence against the old release.** The old release holds the scan's value for all
   three cells (fact 5). The `null_reading` lines of A056 and A107 become `corrected` lines,
   which name the record and give its value (design section 8.3), and keep the blind read
   they hold. `named_values()` of `tests/test_evidence.py` takes an untested record too, and
   `LINE_KINDS` becomes 5 `null_reading` and 21 `corrected`. On a yes to question 2 the May
   cell needs a line as well: the build adds its row to
   `docs/evidence/crops/qcmr_resolved.tsv`, draws the crop with `datadesk crops`, and takes
   one blind read of it through `codex exec`, by a reader shown neither value. The line holds
   what that read prints, whatever it is, and names the reader and the day, so `corrected` is
   22 and `LINE_READERS` gains that reader. A `corrected` line's read need not hold the value
   (design section 8.3). No other pin of `tests/test_evidence.py` or `tests/test_qcmr_names.py`
   moves.
8. **The sheet.** `reading_caption` of `shell/report.py` prints an untested record as
   `<id> page <n>: seen '<seen>' | untested <reading> | read by <name> on <day>`, so `datadesk
   readings` draws it on its edition's sheet for the owner's look (decision 30).
9. **The first follow-up of pull request 120.** `test_a_total_waits_for_a_line_no_reader_could_read`
   of `tests/test_cash_checks.py` collects a total's outcomes in a set, so a column that gives
   no result goes unseen. It compares the columns too.

## The check

One pull request, UR, owns every clause.

| Clause | What must hold | Test |
|---|---|---|
| K1 | `Reading` is `direct`, `reviewed`, `corrected`, `untested`. `CellReading` is the three records, and `UntestedReading` has a correction's fields. | `test_cells.py` and `test_library_shape.py`, the two pins of `Reading` and `FIELD_SNAPSHOT`, changed with design section 2.1 (hard rule 6); `test_cell_reading_is_the_three_records` in `packages/checkedtables/tests/test_records.py` |
| K2 | `untested_ok` holds only where `correction_ok` does and `seen` reads as a number. An untested reading is taken by an `Amount` on an OCR page alone, with its column's decimals, and gives an `Amount` that is `Reading.UNTESTED` and names the record. | `test_untested_ok_reads_one_number_as_another` and `test_untested_ok_refuses_a_text_that_reads_as_no_number` (cases "3.810.1" to "3870.1", "t" to "0", ".1,816,142" to "1,816,142") in `packages/checkedtables/tests/test_lex.py`; `test_an_untested_reading_gives_an_untested_amount`, `test_an_untested_reading_is_refused_where_a_correction_is`, `test_an_unreadable_cell_takes_no_untested_reading` in `test_records.py` and `test_assemble.py` |
| K3 | Two records of any two kinds on one cell are `duplicate_reading`. | `test_an_untested_reading_beside_another_record_of_its_cell_is_a_duplicate` in `test_records.py` |
| K4 | The loader reads `[[untested]]`, refuses one that fails `untested_ok` as `records_bad_value`, and an unused one blocks as an unused correction does. | `test_load_records_reads_an_untested_table`, `test_an_untested_table_whose_seen_text_is_no_number_is_refused` in `packages/datadesk/tests/shell/test_load_records.py`; `test_an_unused_untested_reading_is_an_unused_record` in `packages/datadesk/tests/core/test_records.py` |
| G1 | An untested cell stops nothing when a sum reads it and every sum that reads it passes with his value and with the scan's. Two in one sum stop nothing when it passes with all four mixes. | `test_an_untested_cell_stands_where_each_sum_passes_with_both_values`, `test_two_untested_cells_of_one_sum_stand_where_it_passes_with_every_mix` in `test_check_run.py` |
| G2 | It stops as `refused_untested_reading` when a `FAIL` reads it as a part or as the total, at `WARN` or at `BLOCK`. An acknowledgment of that failure does not lift the finding. Each case holds a second sum that reads the cell and passes. | `test_a_failing_sum_stops_an_untested_cell` (four cases), `test_an_acknowledged_failure_still_stops_an_untested_cell` |
| G3 | It stops when a `MISSING_TOTAL` reads it, and when a `MISSING_OPERAND` does, each beside a sum that reads the cell and passes. | `test_a_sum_with_no_total_stops_an_untested_cell`, `test_a_sum_that_misses_an_operand_stops_an_untested_cell` |
| G4 | It stops when no result reads it. | `test_an_untested_cell_that_no_sum_reads_stops` |
| G5 | It stops when an exact result reads it: one that fails with the scan's value, and one that passes with any value, as `0 = general - general`. Each case holds a rounded sum that passes with both values. | `test_an_exact_sum_stops_an_untested_cell` (two cases) |
| G6 | It stops when a rounded `PASS` is not a `PASS` with the scan's value: one that fails, and a ratio whose denominator the scan's value makes zero. | `test_an_untested_cell_that_a_sum_tells_from_the_scan_s_value_stops`, `test_a_sum_the_scan_s_value_leaves_unevaluated_stops_an_untested_cell` |
| G7 | Two untested cells of one sum both stop when it passes with each at the scan's value and fails with both (10.0 for 6.1 and 4.1 read as 6.0 and 4.0, under 0.15). Three in one sum all stop. | `test_two_untested_cells_that_one_sum_tells_apart_only_together_stop`, `test_three_untested_cells_of_one_sum_stop` |
| G8 | A `PASS` that reads an untested cell proves no correction. | `test_a_sum_that_reads_an_untested_cell_proves_no_correction` |
| P1 | An untested cell's proof is `unchecked` with its passing checks as `check_ids`, and its release row has `reading = untested`, the scan's words and the record's id. | `test_an_untested_cell_is_unchecked_and_keeps_its_check_ids` in `packages/datadesk/tests/core/test_proof.py`; `test_the_rows_of_the_untested_cells_carry_their_mark` in `tests/test_fy2008_cash_cells.py` |
| P2 | Each of the five datasets' manifest entries holds the notes that its decoded rows give, in the new words, with untested rows counted apart, and none holds "read on the page". | `test_the_notes_of_every_dataset_count_its_rows_in_the_new_words` in `tests/test_qcmr_release_plan.py`, a held test; `test_the_note_on_the_corrected_row_of_the_budget_in_brief` in `tests/test_bib_history_release_plan.py`; the pinned notes of `tests/test_positions_release_plan.py`; `test_the_notes_of_the_cash_tables_count_their_null_corrected_and_untested_rows` in `tests/test_fy2008_cash_cells.py` |
| P3 | The sheet names an untested record as shape 8 gives it. | `test_the_caption_of_an_untested_reading_says_so` in `packages/datadesk/tests/shell/test_readings_command.py` |
| R1 | A056 and A107 are `[[untested]]` records with the readings the signed list gives its two `waits` rows, the list keeps its pinned sha256, and A009, A013 and A063 keep their null readings. The May cell is as question 2 is answered. | `test_the_two_cells_that_waited_are_untested_readings`, `test_the_three_open_cells_keep_their_null_readings`, `test_the_signed_list_is_the_one_the_plan_reviewed` in `tests/test_fy2008_cash_cells.py` |
| R2 | The cash gates of FY2008 Q1 and Q2 pass. Each untested cell's row and column sums, run again on the real pages apart from the gate, have the residuals of fact 1 at his value and at the scan's. No correction of the two editions loses its proof, and no proof reads an untested cell. | `test_no_untested_reading_of_the_two_editions_is_refused`, `test_each_untested_cell_passes_its_row_and_its_column_at_both_values`, `test_no_correction_of_the_two_editions_is_unproven`, and `test_each_correction_is_proven_by_the_sum_the_list_names`, which also refuses an untested operand, in `tests/test_fy2008_cash_cells.py` |
| R3 | 320 of the index's 323 gates pass, and what `render_text` gives of each of the three that stop is byte for byte what it gave at `12f0be8`. | `test_the_held_gates_of_table_o2_print_what_they_printed` in `tests/test_obligations_checks.py` and `test_the_held_gate_of_table_o3_prints_what_it_printed` in `tests/test_held_reports.py`, each a pinned sha256; `test_every_edition_of_every_dataset_releases` in `tests/test_qcmr_release_plan.py` |
| E1 | Each cell of the old release still has one explanation, with `corrected` lines for the cells of shape 7 and no `null_reading` line for a cell that holds a value. | `tests/test_qcmr_names.py` and `tests/test_evidence.py`, with `named_values()` and the two pins as shape 7 gives them, and `test_an_untested_cell_has_a_corrected_line_and_no_null_line` |
| E2 | No record of the two editions whose cell has a line says "The crop shows" a value that the line's blind read does not hold. | `test_a_reason_claims_the_crop_only_where_the_blind_read_holds_the_value` in `tests/test_fy2008_cash_cells.py`, which reads the number the reason claims. It fails on the five reasons of fact 6 and on A030's as they stood at `12f0be8`, and the pull request quotes that run. A030 joins by Codex's review of December 22, 2026, after the owner's yes, and the hub allowed it (shape 6). |
| E3 | No record of the two editions says "No sum that reads it runs" where a passing or a failing sum reads its cell, and at least one record makes the claim. Added as a hub finding of December 22, 2026, after the owner's yes (shape 6). | `test_a_reason_says_no_sum_runs_only_where_none_does` in `tests/test_fy2008_cash_cells.py`, which fails on A054 with A056 valued and the old reason in place, and the pull request quotes that run |
| T1 | The test of a total that waits for an unread line fails when a column gives no result. | `test_a_total_waits_for_a_line_no_reader_could_read`, with the mutant of follow-up 1 run once and recorded in the pull request |
| D1 | The design holds the rule as built: decision 51, section 16.5, and the lines of sections 2.1, 2.2, 3.1, 3.2, 3.3, 8.3, 12 and 16.4 that "The design" names. `docs/deviations/step-08.md` records each, and gives entries 102 and 109 their numbers (follow-up 5). | the pull request's diff, read by Codex and by the Fable delegate |

Two clauses are proven by a run that the pull request quotes.

| Clause | What it says | The run that proves it |
|---|---|---|
| R4 | The release rows differ from those of `2026.12.23` as fact 4 lists them, and in nothing else. | A script the pull request holds in its text, run at the verified head, plans the dry run on the release that `releases/latest.json` names and compares each decoded row of every dataset with that release's row, by key and by every field. It prints the diff's sha, which is the one `--accept-diff` is given. No key is added or removed. The 46 keys of fact 4 differ and no other: 44 gain one check id, A056 and A107 gain two with their value and `reading`, and A054 and Debt Service-Long Term in July change proof. On a yes to question 2 the May row also differs in `value`, `reading`, `review_id` and `proof`. |
| R5 | The two records files change in the blocks of this plan alone. | A script in the pull request's text takes each of `qcmr_2007_09_30.toml` and `qcmr_2007_12_31.toml` at `12f0be8` and at the verified head, drops the blocks of A020, A024, A030, A054, A056, A060, A102, A107, A109 and the May cell, and prints one sha256 for both sides of each file. A054 joins the list by the hub's finding of December 22, 2026, made after the owner's yes, and A030 by Codex's review of that day, also after it and allowed by the hub (shape 6). |

A count that a run does not bear out is a finding for the hub, and no test is changed to fit
it.

## The pull request

**UR, `feat(datadesk): publish a signed reading that no sum can test, marked untested`**, on
branch `step-08/o-untested-readings`, based on `main` at `12f0be8`. Tests first. Its first
commit holds the two pinned tests of R3 alone, with the sha256 that each gate's text has at
`12f0be8`, so they pass there before any other file changes. It may touch:

- `packages/checkedtables/src/checkedtables/`: `cells.py`, `lex.py`, `records.py`,
  `assemble.py`.
- `packages/datadesk/src/datadesk/core/`: `records.py`, `checks/run.py`, `release/proof.py`,
  `release/plan.py`, and `release/rows.py` only where a `match` on `Reading` asks.
- `packages/datadesk/src/datadesk/shell/`: `loaders/records.py`, `report.py`.
- `packages/datadesk/src/datadesk/data/records/qcmr/qcmr_2007_09_30.toml` and
  `qcmr_2007_12_31.toml`.
- `docs/evidence/resolved/qcmr_cash_expense.tsv` and `qcmr_cash_revenue.tsv`. On a yes to
  question 2, one new row of `docs/evidence/crops/qcmr_resolved.tsv`.
- The tests the tables name, and `tests/test_signed_cells.py`: `signed_records()` takes the
  third class, and `REST` takes the new sha256 of `qcmr_2007_09_30.toml`, which R5 ties to the
  blocks of this plan.
- One line of `tests/test_positions_checks.py`, found by the build on December 22, 2026 and
  allowed by the hub. `test_the_rest_of_the_records_file_of_fy2008_q2_is_as_it_was` drops the
  blocks of the other tables by their kind, and its pattern `others` takes `untested`. Its pinned
  sha256 stays.
- `docs/design.md`, `docs/deviations/step-08.md`, `docs/progress.md`, `docs/followups.md`,
  `docs/plan-notes.md` and this plan.

It does not touch `docs/evidence/signed/fy2008_cash_cells.tsv`, any acknowledgment, any
parser, any word fixture, or any record of another edition.

## The release

The pull request changes published values, so a release follows it, on top of `2026.12.23`.
The diff its dry run prints shows values and entities alone (fact 7): no row added or removed,
and two values changed, A056 and A107, or three on a yes to question 2. The script of R4 shows
the rest, field by field. The data files of P-1, Table O-2, Table O-3 and the Budget in Brief
are the bytes of `2026.12.23`, and the manifest's notes change for each dataset that holds a
corrected row. The owner looks at the sheets of the two editions first, where the two or three
new records are, and the release and the landing each need his word.

## The design

- **Section 16, decision 51**, with his words of December 21 and 22 and his answer to the
  questions below, and what he was shown.
- **Section 16.5, "The untested reading (decision 51)"**: the record, `untested_ok` and the
  cell as shape 0 gives them, then the gate of shape 1.
- **Section 16.4, clause 4**: a proof reads no untested cell (shape 2).
- **Section 8.3**: the meaning of `unchecked`, and that `corrected` in the evidence files
  covers an untested record.
- **Section 2.1**: `Reading`, `UntestedReading` and `CellReading`. **Section 2.2**: the kinds
  of record a file holds and their order, with `[[untested]]` after `[[correction]]`.
- **Section 3.1**: `untested_ok`, `apply_reading` and the decimals that `assemble` refuses.
  `correction_keeps_digits` keeps its words. **Section 3.2**: `refused_untested_readings`.
- **Section 3.3**, where line 3785 gives the note on corrected rows, and the new note.
- **Section 12**: the public names of `lex.py` and `records.py`, and the sizes of the modules
  that grow.

## Questions for the owner

1. **The rule.** It is the record of December 11 for his own reading, with the proof taken
   out and a mark put in. In the words he is asked to say yes to:
   - It applies only to a scanned page.
   - It reads one printed number as another number, with the same sign.
   - It carries his name, the date, the page and the reason.
   - At least one sum must read the cell. Every sum that reads it must be whole and must
     hold, with his value and with the scan's. A blank elsewhere in a sum stops the cell. If
     a sum can tell his value from the scan's, the cell takes a correction, as today.
   - One sum may read two such cells at most, and must hold with every mix of their values.
   - The release marks the cell `untested`, with what the scan read beside it, and gives it no
     proof. The release's notes count such cells apart.

   Recommended: yes. He answered "Yes" on December 22, 2026.
2. **The May cell of Locally Generated Non-tax, FY2008 Q2.** It publishes 17.8, as the scan
   read it. Fact 3 gives the evidence for 17.6. May it publish 17.6 as his untested reading?
   Recommended: yes. Without it the cell stays 17.8 with no mark. With it the build takes one
   more blind read of the cell's crop for the evidence file (shape 7). He answered "Yes" on
   December 22, 2026, so the May cell is an `[[untested]]` that reads "17.6", read on that day.

## Calls the owner may overturn

- **The mark is the word `untested` in `reading`, and the proof is `unchecked`.** The row
  still lists the sums that hold with it in `check_ids`.
- **A107's 27.6 is the value that closes its row.** The scan read 27.0, two blind crop reads
  gave 27.8, and two more gave 27.6 with the digit marked as a 6 or an 8. He signed it after
  "The row closes only at 27.6".
- **Any sum that fails, or that a blank leaves unevaluated, stops an untested cell**, an
  acknowledged failure too. A correction may be a part of an acknowledged failure (decision
  42), and an untested reading may not.
- **A cell that no sum reads takes no untested reading.** P40, P41 and P48 of Table O-3 are not
  such cells, and they stay blank under this rule all the same. One result reads each,
  `departments_add_up` under `actual_fy1` in TOTAL GENERAL FUND. It is exact and it misses an
  operand, and the rule refuses a cell for either.
- **No exact sum reads an untested cell.** So the rule serves the tables whose sums are
  rounded, the cash tables today.
- **One sum reads two untested cells at most.** A107 and the May cell are two in one column,
  which passes with all four mixes of their values, the widest at 0.5 under a bound of 0.55.
- **A sum that an untested value completes gives its other cells a proof.** A054 goes from
  `unchecked` to `arithmetic` on a row that reads A056 (fact 4).
- **The note on corrected rows changes its words in every dataset**, and no longer says "read
  on the page".
- **The five reasons are reworded in the build's words** (shape 6). No release file holds a
  reason.

## Risks to probe

1. **A pin of the note's words.** `tests/test_positions_release_plan.py:118` pins
   `_CORRECTED_NOTE`. Other release-plan tests may hold it too.
2. **A `match` that `ty` does not see.** `engine.py:737` and `records.py:546` test `reading is
   not Reading.DIRECT`, so an untested cell is `Evidence.REVIEWED` and is not `pinnable`. A
   pin may count it as a sure cell of an exact sum, and G5 holds that no such sum survives the
   gate.
3. **The cost of the runs.** The gate runs an edition's checks once more for each untested
   cell and each pair. The two editions hold two or three cells.
4. **A sum of the two editions that newly evaluates.** With A056 and A107 valued, sums that
   missed an operand now run. Fact 1 lists each with its residual, and R2 holds the gates.
5. **The signed list's `waits`.** `tests/test_fy2008_cash_cells.py` pins `"waits": 2` and the
   set `WAITS`. The list keeps both rows, and the test reads them as the two untested records.
6. **The pins of R3 outlive this plan.** The plan of each held FY2008 gate changes its own
   pin on purpose.

## Verification

The owner of the pull request runs `just gates`, the held tests that the check names
(`tests/test_held_reports.py`, `tests/test_qcmr_release_plan.py` and the held test of
`tests/test_qcmr_names.py`), and one dry run of the release on top of `2026.12.23`, one heavy
run at a time. Codex verifies and reviews once (`codex-review pr untested-readings <base>`),
and reads the fix round. A Fable delegate reads the diff once.

A worktree has no `.env`. The held tests, `datadesk crops`, `datadesk readings` and the dry
run are run from the worktree's root with `--env-file
/Users/nhand/DataProjects/phillyledger/.env`, and the held tests also need
`DATADESK_HELD_PDFS`. The pull request quotes pytest's summary line of the held tests, with
none skipped. `just gates` keeps the skips of its opt-in contract tests: the Textract contract
and the object store contract that writes stay off. The dry run needs the four `DATADESK_R2_*`
variables and `DATADESK_R2_RELEASE_BUCKET`, and only reads the two buckets. A `--publish` run
writes both buckets and moves the pointer, and it waits for the owner's word. No run calls
Textract.

## Codex review

Codex read the plan once at `a1ab27d` (`.codex-review/untested-readings-plan-a1ab27d2.md`).
The hub reran each command and opened each quote, and kept all thirteen findings.

1. **A reading can pass with no second number to compare.** Kept. Shape 0 now asks that the
   scan's text read as a number (`untested_ok`), in the kit and the loader, and not in the
   gate as Codex proposed, so `seen_value` is never None for such a cell (K2, K4).
2. **An unevaluated sum counted as a passing one.** Kept. Every result that reads the cell
   must be a `PASS`, before and after the swap (shape 1, G3, G6), and question 1 says so.
3. **Two swaps that fail only together.** Kept. One result reads two untested cells at most
   and must pass with both at the scan's values (shape 1, G1, G7). The cap of two is the
   hub's, and it is a call he may overturn.
4. **The evidence tests could not pass as they stand.** Kept. Shape 7 and E1 name the changes
   to `named_values()` and the two pins, and the crop, the blind read and the line that a yes
   to question 2 needs (fact 8).
5. **The test of the reasons asked for blind reads that are not on file.** Kept. The hub
   counted 159 such reasons, 144 with no line (fact 6). E2 is narrowed to a record whose cell
   has a line, which holds all 12 corrections that make the claim.
6. **The held gates could lose findings unseen.** Kept. R3 pins the text of each of the three
   gates at `12f0be8`, in the pull request's first commit.
7. **The expected release changes were wrong in one place and could not be shown.** Kept.
   Fact 4 now says the May row is one of the 46, and R4 is a run that compares every field of
   every row with `2026.12.23`, as F15 of `docs/plans/fy2008-cash.md` did.
8. **An exact pass can survive the swap.** Kept. Shape 1 refuses any exact result that reads
   an untested cell (G5). `unpinned_values` does not change, since a stopped edition
   publishes nothing.
9. **Two clauses lacked tests of their own.** Kept. G2 and G3 put each refusal beside a
   passing sum, and R2 runs the real sums again apart from the gate.
10. **The Budget in Brief was outside the note's test.** Kept (P2).
11. **The verification left out the environment and let held tests skip.** Kept
    ("Verification").
12. **The design list named the wrong section and left three out.** Kept. The note is in
    section 3.3, and D1 names sections 2.2, 3.1 and 12. `correction_keeps_digits` is not
    widened, as Codex suggested under finding 1.
13. **The pins missed the union and a hash of a records file.** Kept (K1, fact 7, R5).
