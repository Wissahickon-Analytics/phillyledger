# A reading no sum can test

The plan of one pull request. It is not a numbered build step, so it holds its own check table
(`docs/plans/README.md`), and `docs/deviations/step-08.md` records what it changes in the
design. It builds on pull request 120 and starts once that is on `main`.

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
- He has not seen the limits of the rule as "Questions for the owner" words them, and he has
  not decided the May cell of fact 3. The build waits for his answer to both.

## What a run found

Each count is of a run at `a179f86`, from the scripts of
`.cache/astra-review/untested/` in the main checkout. An Opus helper wrote them, and the hub ran
them again to the same bytes. "The May cell" is Locally Generated Non-tax under May 31 on page
68 of FY2008 Q2.

1. **Two sums read each cell, and each passes at every value tried.** Both are BLOCK and read
   the cell as a part: its row, `months_add_to_total`, under a bound of 0.65, and its column
   under 0.55, `classes_add_up` for A056 and `lines_add_up` for A107 and the May cell, which
   are in one result. A residual is the printed total less its parts.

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
4. **What a release would change.** With A056 and A107 in, 46 rows of the two editions change,
   23 of `qcmr_cash_expense` of FY2008 Q1 and 23 of `qcmr_cash_revenue` of FY2008 Q2, and no
   row of another table. All 46 gain a check id. Two gain a value, A056 and A107, and their
   `reading` goes from `reviewed` to `untested`. Two others change proof, both in FY2008 Q1:
   A054, Materials, Equipment in April, from `unchecked` to `arithmetic`, and Debt Service-Long
   Term in July from `unchecked` to `ocr_arithmetic`. With the May cell in, one more row
   changes: its value from 17.8 to 17.6, its `reading` from `direct` to `untested`, and its
   proof from `ocr_arithmetic` to `unchecked` under shape 3. The run used the proof as it is
   tracked, which calls the three cells `arithmetic`.
5. **The old release holds the scan's value for all three**: 5.6, 27.0 and 17.8
   (`docs/evidence/baseline/qcmr_cash_expense_2026.08.02.tsv` and
   `qcmr_cash_revenue_2026.08.02.tsv`).
6. **Five reasons say "The crop shows" a value the blind read does not hold.** The `prints`
   field of each line holds `48.8` for A020 (signed 46.8), `780.0` for A024 (790.0), `8.3` for
   A060 (6.3), `[89]8.2` for A102 (96.2) and `3[68]0.8` for A109 (360.6). Follow-up 3 of pull
   request 120 named four of them, and A024 is the fifth.
7. **The pins.** `Reading` is pinned in `packages/checkedtables/tests/test_cells.py:37` and
   `test_library_shape.py:516`. The words of `_CORRECTED_NOTE` are in
   `tests/test_positions_release_plan.py:118` and in design section 4.5.
   `tests/golden/canary_manifest.json` holds no such note.

## The shapes

0. **An untested reading is a record of its own.** `checkedtables.records` gains
   `UntestedReading`, with the fields of a `CorrectedReading`: an id, a file, a table, a page,
   a box, `seen`, a `reading` that is never null, a reason, `read_by` and `read_on`.
   `CellReading` is `ReviewedReading | CorrectedReading | UntestedReading`, and every `match`
   on it ends in `assert_never`, so `ty check` names each place that must handle the new
   member. `Reading` gains `UNTESTED = "untested"` after `CORRECTED`. A records file writes it
   as `[[untested]]`, with the keys of a `[[correction]]`, and the loader refuses one that
   fails `correction_ok` as `records_bad_value`. `apply_reading` holds it to clauses 2 and 3 of
   design section 16.4, as it holds a correction: an OCR page alone, one number word or one
   glyph read as another number with the word's sign, never the number OCR read, and the
   decimals its column declares. It gives an `Amount` of the reading's number with the cell's
   text and words, `Reading.UNTESTED` and the record's id. A reading, a correction and an
   untested reading on one cell are `duplicate_reading`. It is a third record and not a field
   of a correction, so a `[[correction]]` still claims a proof and the gate still asks for it.
1. **The gate holds it to the sums, and to its own claim.** `datadesk.core.checks.run` gains
   `refused_untested_readings(tables, checks, report) -> tuple[Finding, ...]`, which
   `check_all` calls beside `unproven_corrections`. It returns a BLOCK finding
   `refused_untested_reading`, on the row's page with the subject
   `<sha8>:untested:<record id>`, for each untested cell that:
   - a `FAIL` or a `MISSING_TOTAL` reads, as its total or a part, at any severity. The finding
     joins the report before any acknowledgment is matched, so no acknowledgment covers it;
   - no `PASS` reads, since then no sum holds with it; or
   - a `PASS` refutes, as `_refuting` tells it: the result fails with the value OCR read in
     the cell's place, or the text reads as no number and the result's bound is zero. Such a
     cell takes a correction, and the record is the wrong kind.

   So an untested cell that passes its gate is read only by sums that pass with his value and
   with the scan's. No exact pass reads one, so none pins a value under decision 46.
   `correction_keeps_digits`, which `_refuting` calls for a text that reads as no number,
   takes an untested `Amount` as it takes a corrected one.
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
   question and his answer. A107's says that no reader read 27.6 from the ink and that its row
   gives the value. On a yes to question 2 the May cell of Locally Generated Non-tax gains an
   `[[untested]]` that reads "17.6" for "17.8", with the day of his answer. A009, A013 and A063
   keep their null readings. `docs/evidence/signed/fy2008_cash_cells.tsv` does not change.
6. **Five reasons say what the reads on file hold.** The reasons of A020, A024, A060, A102 and
   A109 open with "The crop shows" his value. The blind read on file of each, the `prints`
   field of its line in `docs/evidence/resolved/qcmr_cash_*.tsv`, holds the scan's digit or
   leaves it open (fact 6). Each reason is reworded as A129's is: the crop does not settle the
   digit, and the sum gives the value. A test holds every reason of the two editions to it: a
   reason says "The crop shows" a value only when the `prints` field of the cell's line holds
   that value.
7. **The evidence against the old release.** The old release holds the scan's value for all
   three cells (fact 5). The `null_reading` lines of A056 and A107 become `corrected` lines,
   which name the record and give its value (design section 8.3), and the May cell gains one
   on a yes to question 2. Each keeps the blind read already on file.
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
| K1 | `Reading` is `direct`, `reviewed`, `corrected`, `untested`, and `CellReading` holds the three records. | `test_cells.py` and `test_library_shape.py`, the two pins, changed with design section 2.1 (hard rule 6) |
| K2 | An untested reading is held to what a correction may read: an OCR page, one number word or one glyph as another number with its sign, never the number OCR read, and its column's decimals. It gives an `Amount` that is `Reading.UNTESTED` and names the record. | `test_an_untested_reading_reads_one_number_word_as_another_number`, `test_an_untested_reading_is_refused_where_a_correction_is` in `packages/checkedtables/tests/test_records.py` and `test_assemble.py` |
| K3 | Two records of any two kinds on one cell are `duplicate_reading`. | `test_an_untested_reading_beside_another_record_of_its_cell_is_a_duplicate` in `test_records.py` |
| K4 | The loader reads `[[untested]]`, refuses one that fails `correction_ok` as `records_bad_value`, and an unused one blocks as an unused correction does. | `test_load_records_reads_an_untested_table`, `test_an_untested_table_that_changes_no_number_is_refused` in `packages/datadesk/tests/shell/test_load_records.py`; `test_an_unused_untested_reading_is_an_unused_record` in `packages/datadesk/tests/core/test_records.py` |
| G1 | An untested cell that every sum reads and passes, with his value and with the scan's, stops nothing. | `test_an_untested_cell_stands_where_each_sum_passes_with_both_values` in `test_check_run.py` |
| G2 | It stops as `refused_untested_reading` when a `FAIL` reads it as a part or as the total, at `WARN` or at `BLOCK`, and when a `MISSING_TOTAL` reads it. An acknowledgment of that failure does not lift the finding. | `test_a_failing_sum_stops_an_untested_cell` (four cases), `test_an_acknowledged_failure_still_stops_an_untested_cell` |
| G3 | It stops when no `PASS` reads it. | `test_an_untested_cell_that_no_passing_sum_reads_stops` |
| G4 | It stops when a `PASS` fails with the value OCR read, and when its text reads as no number and a `PASS` has a bound of zero. | `test_an_untested_cell_that_a_sum_tells_from_the_scan_s_value_stops`, `test_an_untested_cell_of_no_number_stops_under_an_exact_pass` |
| G5 | A `PASS` that reads an untested cell proves no correction. | `test_a_sum_that_reads_an_untested_cell_proves_no_correction` |
| G6 | No gate-passing edition has an exact `BLOCK` pass that reads an untested cell, so none pins a value. | `test_an_exact_pass_that_reads_an_untested_cell_stops_it_and_pins_nothing` |
| P1 | An untested cell's proof is `unchecked` with its passing checks as `check_ids`, and its release row has `reading = untested`, the scan's words and the record's id. | `test_an_untested_cell_is_unchecked_and_keeps_its_check_ids` in `packages/datadesk/tests/core/test_proof.py`; `test_the_rows_of_the_untested_cells_carry_their_mark` in `tests/test_fy2008_cash_cells.py` |
| P2 | The notes count untested rows apart, and the note on corrected rows has its new words in every dataset. | `test_the_notes_of_the_cash_tables_count_their_null_corrected_and_untested_rows` in `tests/test_fy2008_cash_cells.py`; the pinned notes of `tests/test_positions_release_plan.py` |
| P3 | The sheet names an untested record as shape 8 gives it. | `test_the_caption_of_an_untested_reading_says_so` in `packages/datadesk/tests/shell/test_readings_command.py` |
| R1 | A056 and A107 are `[[untested]]` records with the readings the signed list gives its two `waits` rows, the list keeps its pinned sha256, and A009, A013 and A063 keep their null readings. The May cell is as question 2 is answered. | `test_the_two_cells_that_waited_are_untested_readings`, `test_the_three_open_cells_keep_their_null_readings`, `test_the_signed_list_is_the_one_the_plan_reviewed` in `tests/test_fy2008_cash_cells.py` |
| R2 | The cash gates of FY2008 Q1 and Q2 pass, each untested cell passes G1 on the real pages, and no correction of the two editions loses its proof. | `test_no_untested_reading_of_the_two_editions_is_refused`, `test_no_correction_of_the_two_editions_is_unproven` in `tests/test_fy2008_cash_cells.py` |
| R3 | 320 of the index's 323 gates pass and the same three stop, with the findings they had. | the held test of `tests/test_held_reports.py` and P2 of `tests/test_qcmr_release_plan.py`, run by the owner of the pull request |
| R4 | The release rows of every edition but the two differ in nothing, and those of the two differ as fact 4 lists them, by key and field. | `test_the_untested_cells_change_only_the_rows_fact_4_lists` in `tests/test_qcmr_release_plan.py` |
| E1 | Each cell of the old release still has one explanation, with `corrected` lines for the cells of shape 7 and no `null_reading` line for a cell that holds a value. | `tests/test_qcmr_names.py` and `tests/test_evidence.py` as they stand, with `test_an_untested_cell_has_a_corrected_line_and_no_null_line` |
| E2 | No reason of the two editions says "The crop shows" a value that the blind read on file does not hold. | `test_a_reason_claims_the_crop_only_where_the_blind_read_holds_the_value` in `tests/test_fy2008_cash_cells.py` |
| T1 | The test of a total that waits for an unread line fails when a column gives no result. | `test_a_total_waits_for_a_line_no_reader_could_read`, with the mutant of follow-up 1 run once and recorded in the pull request |
| D1 | The design holds the rule as built: decision 51, section 16.5, and the lines of sections 2.1, 3.2, 4.5, 8.3 and 16.4 that the shapes change. `docs/deviations/step-08.md` records each, and gives entries 102 and 109 their numbers (follow-up 5). | the pull request's diff, read by Codex and by the Fable delegate |

## The pull request

**UR, `feat(datadesk): publish a signed reading that no sum can test, marked untested`**, on
branch `step-08/o-untested-readings`, based on `main` once pull request 120 is on it. Tests
first. It may touch:

- `packages/checkedtables/src/checkedtables/`: `cells.py`, `records.py`, `assemble.py`.
- `packages/datadesk/src/datadesk/core/`: `records.py`, `checks/run.py`, `release/proof.py`,
  `release/plan.py`, and `release/rows.py` only where a `match` on `Reading` asks.
- `packages/datadesk/src/datadesk/shell/`: `loaders/records.py`, `report.py`.
- `packages/datadesk/src/datadesk/data/records/qcmr/qcmr_2007_09_30.toml` and
  `qcmr_2007_12_31.toml`.
- `docs/evidence/resolved/qcmr_cash_expense.tsv` and `qcmr_cash_revenue.tsv`, and
  `docs/evidence/crops/qcmr_resolved.tsv` only if a line's crop must move.
- The tests the table names, `tests/golden/canary_manifest.json` if it holds a note, and any
  test that pins the words of `_CORRECTED_NOTE`.
- `docs/design.md`, `docs/deviations/step-08.md`, `docs/progress.md`, `docs/followups.md`,
  `docs/plan-notes.md` and this plan.

It does not touch `docs/evidence/signed/fy2008_cash_cells.tsv`, any acknowledgment, any
parser, or any record of another edition.

## The release

The pull request changes published values, so a release follows it, on top of `2026.12.23`.
Its dry run must show the rows of fact 4 and no other: A056 and A107 gain a value, the May
cell changes on a yes to question 2, the rows of fact 4 gain a check id or change proof, no row
is added or removed, and the files of P-1, Table O-2, Table O-3 and the Budget in Brief are the
bytes of `2026.12.23`. The manifest's notes change for each dataset that holds a corrected row.
The owner looks at the sheets of the two editions first, where the two or three new records
are, and the release and the landing each need his word.

## The design

- **Section 16, decision 51**, with his words of December 21 and 22 and his answer to the
  questions below, and what he was shown.
- **Section 16.5, "The untested reading (decision 51)"**: the record, the two texts and the
  cell as clauses 1 to 3 of section 16.4, then the gate of shape 1.
- **Section 16.4, clause 4**: a proof reads no untested cell (shape 2).
- **Section 8.3**: the meaning of `unchecked`, and that `corrected` in the evidence files
  covers an untested record.
- **Sections 2.1 and 3.2**: `Reading`, `UntestedReading`, `CellReading` and
  `refused_untested_readings`.
- **Section 4.5**, where it gives the notes of a dataset's entry.
- **Section 12**: the sizes of the modules that grow.

## Questions for the owner

1. **The rule.** It is the record of December 11 for his own reading, with the proof taken
   out and a mark put in. In the words he is asked to say yes to:
   - It applies only to a scanned page.
   - It reads one printed number as another number, with the same sign.
   - It carries his name, the date, the page and the reason.
   - Every sum that reads the cell must hold with his value, and at least one must read it. If
     a sum can tell his value from the scan's, the cell takes a correction, as today.
   - The release marks the cell `untested`, with what the scan read beside it, and gives it no
     proof. The release's notes count such cells apart.

   Recommended: yes.
2. **The May cell of Locally Generated Non-tax, FY2008 Q2.** It publishes 17.8, as the scan
   read it. Fact 3 gives the evidence for 17.6. May it publish 17.6 as his untested reading?
   Recommended: yes. Without it the cell stays 17.8 with no mark.

## Calls the owner may overturn

- **The mark is the word `untested` in `reading`, and the proof is `unchecked`.** The row
  still lists the sums that hold with it in `check_ids`.
- **A107's 27.6 is the value that closes its row.** The scan read 27.0 and two crop reads gave
  27.8. No reader read 27.6 from the ink. He signed it after "The row closes only at 27.6",
  and its reason says so.
- **Any failing sum stops an untested cell**, an acknowledged one too. A correction may be a
  part of an acknowledged failure (decision 42), and an untested reading may not.
- **A cell that no sum reads takes no untested reading.** P40, P41 and P48 of Table O-3 are
  such cells, and they stay blank under this rule.
- **Two cells that one sum tells from the scan's values only together take neither record**,
  as two corrections in one sum prove neither today.
- **A sum that an untested value completes gives its other cells a proof.** A054 goes from
  `unchecked` to `arithmetic` on a row that reads A056 (fact 4).
- **The note on corrected rows changes its words in every dataset**, and no longer says "read
  on the page".
- **The five reasons are reworded in the build's words** (shape 6). No release file holds a
  reason.

## Risks to probe

1. **A pin of the note's words.** `tests/test_positions_release_plan.py:118` pins
   `_CORRECTED_NOTE`. Other release-plan tests and `tests/golden/canary_manifest.json` may hold
   it too.
2. **A `match` that `ty` does not see.** `engine.py:737` and `records.py:546` test `reading is
   not Reading.DIRECT`, so an untested cell is `Evidence.REVIEWED` and is not `pinnable`. G6
   holds the one place where that could matter.
3. **`correction_keeps_digits` raises on a cell that is not corrected.** `_refuting` calls it
   when the text reads as no number (shape 1).
4. **A sum of the two editions that newly evaluates.** With A056 and A107 valued, sums that
   missed an operand now run. Fact 1 lists each with its residual, and R2 holds the gates.
5. **The signed list's `waits`.** `tests/test_fy2008_cash_cells.py` pins `"waits": 2` and the
   set `WAITS`. The list keeps both rows, and the test reads them as the two untested records.

## Verification

The owner of the pull request runs `just gates`, the held tests of
`tests/test_held_reports.py`, and one dry run of the release on top of `2026.12.23`, one heavy
run at a time. Codex verifies and reviews once (`codex-review pr untested-readings <base>`),
and reads the fix round. A Fable delegate reads the diff once.
