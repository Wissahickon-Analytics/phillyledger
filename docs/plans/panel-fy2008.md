# The panel reads the two held tables of FY2008 Q2

The plan of piece 3 of `docs/queue.md`, with the part of piece 4 that the same report needs. A
run under the standing go builds it (`CLAUDE.md`, decision 53). It is not a numbered build step,
so it holds its own check table (`docs/plans/README.md`), and `docs/deviations/step-08.md`
records what it changes in the design. It is built on `main` at `890a0fa`. Its release is
compared with release `2026.12.26`.

The owner's goal is to publish the three FY2008 tables that are still held, with every scanned
number read by the panel rule that he approved on December 23, 2026 (decision 55) and marked
with its grade. He reads no digit. This piece takes two of the three, Table O-2 and Table O-3 of
FY2008 Q2. Table O-2 of FY2008 Q1 becomes the next piece ("The cut").

The plan put no question to him. Three calls sit beside stop 7, and "Beside the stops" names them.
Once the reads of batch 2 were in, he was asked for two changes to the rule and approved both
(decision 57). Shapes 9 and 10 hold them. After two outside reviews of the rule he was asked for two
more, with a corrected release note, and then for the way the setting is picked, and he approved
each (decision 58). Shapes 11 to 13 hold them.

## The counts

Every count is from a run of December 23, 2026 at `890a0fa` that read the archive alone. The
root's `piece3_facts.py` and its output are in
`/Users/nhand/DataProjects/phillyledger/.cache/panel-fy2008/`. This plan's `probe1.py` and
`probe2.py` are in `.cache/panel-fy2008-plan/` of the worktree. The root's runs of December
24, 2026, `p3_verify.py`, `p3_contradicted.py` and `p3_freed.py` in its folder, give the counts that
Codex's review of this plan changed. All are out of git.

| | Table O-2, FY2008 Q2 | Table O-3, FY2008 Q2 | Table O-2, FY2008 Q1 |
|---|---:|---:|---:|
| Pages | 20 and 21 | 22 to 32 | 23 and 24 |
| Cells the rule reads | 239, each a null reading | 555, none with a record | 261, each a null reading |
| Open `BLOCK` failures | 3 | 62 | 0, with 3 acknowledged |
| Of those, read by no cell of the rule | 3 | 2 | |
| `BLOCK` results that miss an operand | 133 | 76 | 128 |
| An exact `BLOCK` sum can prove the cell today | 20 | 58 | 17 |
| An exact `BLOCK` sum reads it and no unsure cell outside the rule | 239 | 516 | 190 |
| Findings that no reading mends | 1 `heading_mismatch` | 3 `heading_mismatch` | 11 `missing_row`, 10 `unknown_row`, 8 `blank_cell` |
| Cells of the table, headings left out | 918 | 2,442 | 810 |

**The second batch is 813 cells, and 812 of them need new reads.** In batches of 19 that is 43.

- 794 are the rule's cells, the 239 and the 555.
- 16 are sure numbers that something else on paper contradicts (shape 3). 14 are operands of the
  five failures that no cell of the rule reads. Two are figures that every other report prints
  otherwise: the City Representative's adopted budget, 10,108,154 here and 10,106,154 in two later
  reports, and the total of adopted positions, 23,978 here and 23,987 in three reports.
- Three lose their only proof when those 16 are blank. One is Indemnities' projection less its
  adopted budget, which the panel has read as a score cell, so its reads are used again.

**Every row of FY2008 Q2 binds.** Its two gates show no `missing_row`, `unknown_row` or
`blank_cell`. So a note on four headings is the whole of the shape work, and it changes no cell.

**One pass of the rule would waste the sums.** `decide_cells` tries each cell with every other
cell as the edition has it. Today an exact sum can prove 78 of the 794 cells. For 755 an exact
sum reads the cell and no unsure cell outside the rule, so it can run once the cells beside it
are settled. Shape 4 gives the order that lets those sums run.

**The five failures that no cell of the rule reads.** Each is a printed difference of three
cells. 14 of the 15 are read `direct` at 95.2 to 99.7, and the other is Indemnities' difference,
a lone `o` that a build's reading gives as 0. In Table O-2 they are Indemnities
(`projection_vs_target`, residual 600,000), Fleet Vehicle Lease Purchase (`ytd_variance`, -60)
and Space Rentals (`ytd_variance`, 99,950). In Table O-3 they are Class 100 of Public Property
(`projection_vs_adopted`, -200) and of Human Services' Administration & Management
(`ytd_variance`, 200). Indemnities' target reads 25,013,915 beside a projection of 25,613,915.

**Other reports print many of the same figures.** For 127 figures of Table O-2 with a value today,
another report prints the same figure in sure words, and 126 agree. For Table O-3 it is 862, and
828 agree. Of the 35 that differ, 33 are cells of the rule and two are the figures above. Each of
the 222 rows of Table O-3 has at least one that agrees, and 83 of the 102 rows of Table O-2 do. The
old release holds no cell of either edition, so this is the check of the names (clause 11).

**The four headings.** Page 20 reads `FISCAL YEAR 2003` at 96.5, and page 21 reads `FISCAL YEAR
2008`. Pages 26, 27 and 31 read `FY 05 FY 08 FY 07` at 80.6, 70.6 and 95.3, and the other eight
pages of Table O-3 read `FY 06` in that caption.

**One run of an edition's checks** takes 6 ms for Table O-2 and 19 ms for Table O-3 (`probe2.py`).

**What the build counts** (December 24, 2026). Batch 3 is 50 cells: 34 sure numbers in doubt and
16 that they free. The three models read 43 of them, and the other 7 are score cells that they had
read (shape 6). The table is the count under decision 58. Before it Table O-2 had 28, 56 and 166 and
Table O-3 had 138, 293 and 137, with 2 and 13 failing sums. `docs/evidence/panel/batch_2.md` has
every cell and sum.

| | Table O-2, FY2008 Q2 | Table O-3, FY2008 Q2 |
|---|---:|---:|
| Panel records graded `proven` | 52 | 138 |
| Graded `agreed` | 81 | 292 |
| Graded `uncertain` | 117 | 138 |
| Numbers of the batches that keep the scan's reading | 15 | 30 |
| `BLOCK` sums that still fail, each named in the release | 0 | 13 |
| Cells of the table that the release adds | 918 | 2,442 |

Every row of both tables now has a figure that another report prints the same (clause 11).

## The cut

Queue rows 3 and 4 split the work by its kind, the cells the panel reads and the rest. A reading
alone releases nothing, since each of the three gates is also held by a finding that no reading
mends. So this plan cuts by report.

- **This piece is all of FY2008 Q2**, in one stack, the headings first, then the reads, then the
  records. The cells are fixed before any read, so each is read once.
- **Table O-2 of FY2008 Q1 is the next piece.** It shades seven rows, and page 24 drawn at 300
  dpi shows the shade as a pattern of dots over the digits. OCR read no label of six of them, no
  word of Human Services, and a word in 15 of their 63 value cells, each a fragment or a
  misread such as `1.64.817.088` (`probe1.out`). `departments_add_up` needs all seven rows in a
  column, so no total can run or prove a cell until they have values, and the kit has no record
  that gives a value to a cell with no word. Reading the 261 other cells now would decide them
  without those sums. That plan first draws the 63 cells and counts how many the three models
  can read.

## The shapes

1. **A misread heading.** `NoteKind.HEADER_MISREAD`, written as a `[[note]]`. `printed` is a run
   of words of one header line as OCR read them, and `value` is the same count of words as the
   page prints them. `reread_headers(notes, sha, pages)` in `core/records.py` gives each such word
   its text from `value` before the page is cut, so the heading checks and `caption_printed` both
   read the page's words. A note holds only on a scanned page, and only when another page of the
   same table's run prints `value` in its header, word for word. Any other is the `BLOCK` finding
   `header_note_unproven`. So code holds each note to the report, and no person and no model
   reads a heading. The two parsers call it where they call `illegible_pages`. Four notes go in
   `data/records/qcmr/qcmr_2007_12_31.toml`.
2. **A batch is a pinned list.** `docs/evidence/panel/batch_cells.tsv` names each cell of each
   batch: `batch`, `kind`, `doc_sha256`, `table`, `row_key`, `column`, `page`, `box`, `seen`,
   `before` and `other_reports`. `kind` is `rule` for a cell of clause 1, `doubted` for a sure
   number of shape 3 and `freed` for a cell that loses its proof when the doubted ones are blank.
   `before` is the id of the null reading that the cell had when the batch was drawn, or nothing.
   `other_reports` holds each other edition that prints the figure in sure words, with its value, as
   `score_cells.tsv` does, so CI decides a cell with every report and not the few in its fixtures. A
   test pins the file's sha256, and a held test draws it again from the archive. Batch 1 is the
   three cash cells. `before_the_panel(repo, cells, batch)` returns the checkout as it stood before
   a batch: for each cell of that batch or a later one, the null reading that `before` names stands,
   and any other record of the cell is gone. So is each acknowledgment that `datadesk panel sums`
   wrote for the file of such a cell. The clear words, the known digits and the classifier's votes
   of a batch are drawn from that checkout. They bar the rule's cells there, the score cells and the
   batch's own cells. So the 603 lines of `ink.tsv`, the draw of the score cells and
   `docs/evidence/panel/scores.md` keep their bytes, whatever a batch holds. Decisions 58, 61 and
   63 alone changed the page, each with a yes of its own. Batch 2 numbers its calls from 33, so no
   call of the first 192 is drawn again. A cell that the panel has read keeps those reads, by its
   key, and is in no new call.
3. **The 16 sure numbers.** A number that the scan read at 95 or more and that has no record is
   `doubted` when a `BLOCK` sum fails with it and reads no cell of the rule, or when another report
   prints the figure in sure words and none prints it the same. The panel reads each one blind
   beside the rule's cells, and no record is written for one before that. `decide_batch` then gives
   it a null reading in two cases. In one, a read gives or allows another value that mends what
   contradicts it: the failing sum passes with that value, or another report prints it. In the
   other, no model read gives the scan's number. The cell is then a null reading's cell, which
   clause 1 of section 16.6 gives to the rule, and code writes the reason from the reads. Any other
   doubted number keeps the scan's reading, stays `direct` and takes no record. A `freed` cell is
   the rule's only when it has lost its proof. Indemnities' difference keeps the reading that a
   build gave it.
4. **The order of a batch.** `decide_batch(edition, cells, thresholds)` in `core/panel/batch.py`
   calls `decide` for every decision and changes no line of it.
   - First it decides every cell of the batch on the records as they stand, and each cell that is
     `proven` or `agreed` takes its record. It repeats that while a round settles a cell. A round
     may leave out a cell that shares no result with a cell the last round settled.
   - It then takes the cells that are left one at a time, in the order of shape 1 of
     `docs/plans/panel-readings.md`, decides each on the records as they then stand, and gives it
     its record.
   - Last, it decides again each cell of the batch that a failing result reads, of any severity,
     and each `proven` cell whose proof no longer stands. It takes them one at a time in the same
     order, on the records as they then stand, until a whole pass changes no record. A pass that
     returns to an earlier state stops the command with an error.

   So at the end no `proven` or `agreed` cell sits in a failing result, as clause 6 asks. A number
   that was `agreed` before its neighbours had values does not keep that grade once a sum fails
   with it. A test replays every step and compares each record.
5. **A cell with no null reading.** `render_panel` writes the record of a cell whose `before` is
   empty under a new id, built as the file's ids are. A cell with no candidate and no record
   takes a `[[reading]]` with a null reading, whose reason code writes from the reads. So no
   cell of the batch is left `unreadable_cell` or `unpinned_value`.
6. **A `BLOCK` sum that still fails.** After the batch has its records, `datadesk panel sums
   <folder>` draws each operand with no record of each open `BLOCK` failure as the panel draws a
   cell, with the value that the edition holds beside it, in folders of 19, and prints the
   `codex exec` line of each. `gpt-6.3-astra` says of each operand what the image prints. Run again
   with the logs, the command writes `docs/evidence/panel/sum_checks.tsv` and refuses a log with a
   tool call, as `collect` does. Then, in this order:
   - An operand that the check reads otherwise and that the panel has not read is a `doubted` cell
     of batch 3, with each cell that it would free. A freed cell that batch 2 holds stays there. One
     that is a score cell keeps the reads it has and is in no call. The three models read the others
     blind, each twice, and the classifier votes. `decide_batch` then decides batches 2 and 3 as
     one, on the checkout as it stood before batch 2, and batch 3 is drawn from that checkout too.
     So a number that the check doubts takes part in the choice of its row (shape 9), and deciding
     batch 2 again moves no word that a reader of batch 3 was shown. This pass runs once. A cell
     that has no reads after it holds its edition.
   - Five sure numbers are in batch 3 whatever the check reads, and `is_told_of` in
     `core/panel/cells.py` names them: `ytd_actual` of the District Attorney, Records and the Zoning
     Board of Adjustment in Table O-2, `ytd_actual` of City Council's class 100 and `projection` of
     the Zoning Board's positions in Table O-3. The owner had been told that the panel would read
     all five again (decision 57), and the check read each as held.
   - A sum that still fails, that reads no cell with a panel record, and whose every operand the
     check read as held, is the City's own. It takes a `source_arithmetic` acknowledgment that pins
     each operand and names the check.
   - A sum that reads an `uncertain` cell takes a record of shape 10. Any other holds its edition,
     as the page that the owner approved says of a `BLOCK` sum that fails with a cell's value. The
     check changes no value, since it is not a blind read (hard rule 4).
7. **The page of the piece.** `batch_page` in `core/panel/page.py` writes
   `docs/evidence/panel/batch_2.md`, and `datadesk panel page` prints it. It gives, for each
   edition, the cells in each grade, the rows that the release adds, each uncertain cell with
   its candidates, each sum of shape 6 with what the check read and what the run did, and each
   figure that another report prints otherwise. A test rebuilds it.
8. **The other candidates stay in the dataset's note**, by `review_id`, as release `2026.12.26`
   holds them (call 6).
9. **The open cells of a row are chosen together** (December 24, 2026, decision 57, its first
   change). `decide` tries one cell at a time, so where two misread cells of a row hold each other
   in place it mends neither. This change leaves `decide` as it was. `choose_together` in
   `core/panel/joint.py` is a step of `decide_batch` that follows the last pass of shape 4.
   - **Its cells** are the open cells of one row of one table: each `uncertain` cell, and each
     doubted number that keeps the scan's. A cell takes only a value that `candidates` gives it from
     its reads (hard rule 4).
   - **What counts** is each result that reads one of those cells and fails or misses its total, of
     any severity, with every other cell as held. A combination is taken when it alone has the
     fewest, and fewer than the values that stand. A tie changes nothing in the row.
   - **The order.** Rows go in the order of shape 1 of `docs/plans/panel-readings.md`, each where
     the first of its open cells stands, until a pass takes none. Each combination taken leaves
     fewer results of the edition failing, and the code stops with an error when one does not. Then
     the rounds and the last pass of shape 4 run again over the cells that no combination changed,
     and then this step, until nothing changes.
   - **The grade.** A cell whose value a combination changed stays `uncertain`, though every read
     agree on it. Only another combination gives it another value. Its reason is code's, and it
     tells the combination by column and the failing results before and after.
   - **One cell with a build's record is read again**: `ytd_actual` of the Zoning Board of
     Adjustment in Table O-2, held as 167,440. The check of shape 6 shows it as it shows any
     operand, batch 3 may hold it, and its panel record then takes the build's place.
     `is_read_again` in `core/panel/cells.py` names it, and no other cell with a record is let
     through.
10. **A failing sum that reads an uncertain cell** (December 24, 2026, decision 57, its second
    change). It no longer holds its edition, and the release names it.
   - **Which sum.** `open_sums` in `core/panel/sums.py` gives a failing `BLOCK` sum the outcome
     `ReadsUncertain` when at least one operand is `uncertain` as the edition stands, each other one
     has a record of any kind, was read as held by the check or was read by the panel, a score cell
     too, and the sum has a residual. A sum with no printed total holds its edition. So does one
     that reads a `proven` or an `agreed` cell and no `uncertain` one, and one with an operand that
     nobody read again, a dash among them.
   - **Its record.** An acknowledgment of the new kind `uncertain_reading`. Code writes its reason:
     the sum, its page and its residual, each uncertain cell with its value and its other
     candidates, and that the run does not know whether a reading or the City's sum is wrong. Its
     date is the last day in `sum_checks.tsv` or `runs.tsv` on which an operand was read.
   - **The gate.** The record pins each operand, so it covers nothing once a value changes.
     `refused_acknowledgments` in `core/checks/run.py` stops the edition when the record covers a
     sum that reads no uncertain cell, and when another kind covers one that does.
   - **The release.** The last note of the dataset names each such sum with its check, row, column
     and residual, and the page of shape 7 says that the release names it. An uncertain cell keeps
     the proof `unchecked`, and a sure number of the sum is `acknowledged` with the record's id. The
     note also names a `WARN` sum that fails with an uncertain cell. Such a sum never held a table,
     so it takes no record.
11. **On a tie the classifier's widest use is picked** (December 24, 2026, decision 58, its first
    change). `THRESHOLDS` is `models`, 2, `open_2`.
    - **The order.** `choose_thresholds` takes the fewest wrong `agreed` cells, then the most cells
      whose candidates hold the proven value, then the most `agreed` cells, as before. Then the
      setting whose classifier leaves the most digits open comes first, and then the strictest reads
      and reports. A sum can only choose among what a read allows, so on a tie the wider candidates
      are the better ones.
    - **What it passes over.** The consent of shape 12 asks the classifier at every setting, so
      `all` and `models_ink` ask it twice. The pick passes over both. All 32 settings are still
      counted, and the page's table shows them. By the order above `models_ink`, 2, `open_3` would
      have been picked, with 182 `agreed` cells against 180. The page says so, with its score on the
      other half beside the pick's, and says that it was passed over after both had been seen.
    - **The lists stay.** Batches 2 and 3 were drawn, and the sums checked, by the rule as it stood
      before this decision. `DRAWN_BY` in `core/panel/rule.py` is that rule. A test that draws a
      list again uses it, so `batch_cells.tsv`, `sum_checks.tsv`, `runs.tsv`, the four read files
      and the split of the score cells keep every byte.
12. **The classifier's consent** (decision 58, its second change). A value that the reads agree on,
    and that fewer other reports print than the setting asks, is `agreed` only when the classifier's
    best digits give the same value. The values are compared and not the digits, so 23.60 and 23.6
    are one. Without the consent the cell is `uncertain`: where the classifier reads another number,
    and where it has no read. The cell keeps the value that its reads agree on, and does not take
    the one that would rank first. A sum still makes it `proven`, and enough other reports still
    make it `agreed`. It holds at every setting that the score page tries.
13. **The note on uncertain cells** (decision 58). `panel_notes` gives it two counts, from the
    records and the read files with no parse: the uncertain cells of the scoring half in the two
    scans of FY2008, and the uncertain cells among those that the panel's records grade `proven`,
    each decided again with its sums withheld and its other reports kept. The note says that the
    second kind of cell is harder, that its proven value is the rule's own choice among the reads,
    and that no sum ranked the cells of either count while the sums rank the rows it is about. The
    score page keeps its counts over every scan. It does not hold the second count, which a later
    batch would change.

## The check

| # | Clause | Pull request | Test |
|---|---|---|---|
| 1 | A `HEADER_MISREAD` note gives a header's words as the page prints them, and stands only when another page of the run prints them | 1 | `test_a_misread_heading_takes_its_note_s_words`, `test_a_header_note_that_no_other_page_prints_is_refused`, `test_a_header_note_of_a_text_page_is_refused`, `test_closed_lists_are_pinned` with the new kind |
| 2 | The four headings of FY2008 Q2 give no `heading_mismatch`, and each `caption_printed` is the page's | 1 | `test_the_headings_of_fy2008_q2_read_as_their_other_pages_print_them`, on the fixtures |
| 3 | A batch is the pinned list. Batch 1 is the three cash cells and the score page keeps its bytes | 1 | `test_each_panel_file_has_its_pinned_sha256`, `test_the_first_batch_is_the_three_cash_cells`, `test_the_score_page_is_rebuilt_from_the_read_files`, `test_undoing_a_batch_gives_the_records_before_it`, `test_undoing_a_batch_removes_a_null_reading_that_the_batch_brought`. Held: the draw of the score cells and `test_the_ink_file_is_the_command_s`, both byte for byte |
| 4 | Batch 2 is the rule's cells of the two editions, the 16 doubted numbers and each cell that they free, with every other report that prints the figure, written before any read | 1 | `test_each_failure_that_no_rule_cell_reads_has_its_operands_in_the_batch`, `test_the_second_batch_is_the_rule_s_cells_the_doubted_and_the_freed`, `test_a_freed_cell_with_reads_is_in_no_call`, on the fixtures. Held: `test_the_batch_cells_are_the_archive_s`, which also holds `other_reports` |
| 5 | A later batch draws no call of an earlier one, and follow-ups 124-4 to 124-7 are closed | 1 | `test_a_second_batch_draws_no_call_of_the_first`, `test_a_folder_that_holds_another_file_is_refused`, `test_an_answer_to_another_prompt_or_run_is_refused`, `test_a_collect_that_stops_writes_no_file`, `test_ink_stops_when_an_envelope_is_missing` |
| 6 | A cell with no null reading takes a record, a cell with no candidate a null reading, and the held notes test counts the grades | 1 | `test_a_cell_with_no_null_reading_takes_a_panel_record`, `test_a_cell_with_no_candidate_takes_a_null_reading`. Held: `test_the_notes_of_every_dataset_count_its_rows_in_the_new_words`, mended by `mend_counted_notes.patch` |
| 7 | Each cell of batch 2 has two blind reads of each model and the classifier's votes, and no earlier row changes | 2 | `test_each_cell_has_two_reads_of_each_of_the_three_models`, `test_the_rows_of_the_first_603_cells_are_unchanged`, `test_runs_names_the_model_and_the_prompt_of_each_read`. Held: `test_the_ink_file_is_the_command_s` |
| 8 | The order of a batch, every record is `decide`'s on the records before it, and at the end no settled cell sits in a failing result | 3 | `test_a_round_gives_the_settled_cells_their_records_and_the_next_reads_them`, `test_the_cells_left_are_decided_one_at_a_time_in_order`, `test_a_sum_that_reads_a_proven_or_an_uncertain_cell_proves_none`, `test_three_cells_that_agree_in_one_round_lose_the_grade_when_their_sum_fails`, `test_a_failing_warning_takes_the_grade_too`, `test_no_settled_cell_of_the_records_sits_in_a_failing_result`, `test_a_decision_changes_when_one_of_its_reports_is_removed`, `test_the_panel_records_are_the_rule_s_and_no_other`, which replays each batch from `batch_cells.tsv` and the read files |
| 9 | A failing sum: the check, the one second pass with every read that batch 2 has, and a `source_arithmetic` acknowledgment only where no operand has a panel record and each is as held | 3 | `test_a_sure_number_that_no_other_read_mends_keeps_the_scan_s_reading`, `test_a_sure_number_takes_a_null_reading_when_another_read_mends_the_sum`, `test_a_sure_number_that_no_read_gives_takes_a_null_reading`, `test_the_third_batch_is_what_the_check_reads_otherwise_and_what_it_frees`, `test_the_third_batch_of_the_checkout_holds_the_five_numbers_that_the_owner_was_told_of`, `test_a_freed_cell_that_the_panel_has_read_is_in_no_call_and_is_decided_on_those_reads`, `test_the_third_batch_asks_for_no_score_cell_that_it_frees`, the tests of clause 7 on batch 3, `test_each_acknowledgment_of_the_batch_has_every_operand_read_as_held`, `test_a_failing_sum_that_reads_a_panel_cell_takes_no_acknowledgment`, `test_a_log_of_the_check_with_a_tool_call_is_refused`, `test_a_block_sum_that_fails_with_every_candidate_holds_the_edition_and_its_earlier_rows`. A test plants a third batch when the real one is empty |
| 10 | The release adds the rows of each of the two editions whose gate passes, with its grades, and changes no other row | 3 | `test_the_second_batch_adds_the_rows_of_its_page_and_changes_no_other`, `test_each_panel_row_has_the_grade_the_value_and_the_words_of_its_record`, `test_a_panel_row_has_its_grade_its_printed_words_and_its_record`, `test_the_notes_count_each_grade_and_list_the_other_candidates`, the gate count of `tests/test_qcmr_release_plan.py` |
| 11 | Each row and column has its name. The old release holds no cell of the two editions, so the figures that other reports print are the witness | 3 | Held: `test_the_figures_of_fy2008_q2_are_the_ones_that_other_reports_print`, each agrees or is a line of a pinned list with both values, and each row has one that agrees or is named. In CI: `test_two_rows_with_their_names_swapped_fail_that_comparison`, the same for two columns, and `test_every_cell_of_the_three_tables_matches_the_old_release` with its `old_lacks` lines unchanged |
| 12 | Code writes the page of the piece | 3 | `test_the_batch_page_is_rebuilt_from_the_read_files` |
| 13 | The open cells of a row take the one combination of their reads' values that leaves the fewest results failing, and stay `uncertain`. Batches 2 and 3 are decided as one, and one cell with a build's record is read again (decision 57, its first change) | 3 | `test_two_cells_of_a_row_that_mend_a_sum_only_together_both_change`, `test_a_row_keeps_its_values_when_no_combination_alone_has_the_fewest`, which plants a tie, a combination that mends nothing and a value that no read gives, `test_a_combination_is_taken_only_when_it_has_fewer_failing_than_the_values_that_stand`, `test_a_cell_elsewhere_that_the_mended_sum_reads_gets_its_grade_back`, `test_a_cell_that_changed_with_its_row_stays_uncertain_though_every_reader_reads_it_so`, `test_a_sure_number_changes_with_the_open_cells_of_its_row`, `test_a_joint_choice_that_leaves_no_fewer_results_failing_stops_with_an_error`, `test_a_joint_choice_that_returns_to_an_earlier_state_stops_with_an_error`, `test_every_step_is_decide_s_on_the_records_before_it`, which tries every combination, `test_the_record_of_a_cell_that_changed_with_its_row_tells_the_whole_combination`, `test_a_third_batch_is_decided_as_one_with_the_second`, `test_the_check_is_shown_one_cell_with_a_build_s_record_and_no_other`, `test_the_check_of_the_checkout_shows_one_cell_with_a_record`, `test_undoing_the_batch_of_the_cell_that_is_read_again_gives_the_build_s_record_back`, and the replay of clause 8 on the real reads |
| 14 | A failing `BLOCK` sum that reads an `uncertain` cell takes a record that says so, only when something has read each other operand again and it has a residual. The record stops covering when a value changes and stops the edition when no operand is uncertain. The release and the page name the sum and its residual (decision 57, its second change) | 3 | `test_closed_lists_are_pinned` with the new kind, `test_a_failing_sum_that_reads_an_uncertain_cell_takes_a_record_that_says_so`, `test_a_failing_sum_that_reads_a_panel_cell_takes_no_acknowledgment` for a `proven` and an `agreed` cell, `test_an_uncertain_cell_frees_no_sum_with_an_operand_that_nothing_read_again`, `test_a_sum_with_no_printed_total_holds_its_edition_whatever_it_reads`, `test_the_record_of_a_sum_covers_nothing_once_a_value_of_it_changes`, `test_the_record_names_the_sum_its_residual_and_each_uncertain_cell_with_its_candidates`, `test_a_sum_whose_every_operand_has_a_record_takes_the_day_of_the_panel_s_last_read`, `test_a_cell_of_a_batch_is_read_on_the_day_of_its_last_call_once_every_call_is_in`, `test_a_record_of_an_uncertain_reading_stands_only_while_its_sum_reads_one`, `test_no_other_kind_covers_a_sum_that_reads_an_uncertain_cell`, `test_no_record_of_an_uncertain_reading_covers_a_sum_with_no_residual`, `test_the_notes_name_each_failing_sum_that_reads_an_uncertain_row_with_its_residual`, `test_the_notes_name_a_failing_sum_that_no_record_covers_since_it_never_blocks`, `test_a_sure_number_that_such_a_sum_reads_is_acknowledged_and_the_uncertain_one_unchecked`, `test_the_page_says_what_was_done_with_a_sum_that_reads_an_uncertain_cell`, `test_sums_prints_the_records_of_both_kinds_and_a_line_for_each_sum_that_still_holds`, `test_each_open_sum_of_a_made_up_batch_that_reads_an_uncertain_cell_takes_a_record`, and `test_the_acknowledgments_files_of_the_batch_are_rebuilt_from_its_records_and_checks` on the committed files |
| 15 | The setting is picked from the setting half by a rule. On a tie the classifier's widest use comes first and then the strictest reads and reports. The pick passes over the reads that ask the classifier twice, and the page counts what it passed over. The lists drawn before keep every byte and are drawn again by the rule of their day (decision 58, its first change) | 3 | `test_a_tie_of_settings_takes_the_widest_classifier_and_then_the_strictest`, `test_the_pick_has_the_fewest_wrong_then_the_most_held_then_the_most_agreed`, `test_the_pick_passes_over_the_reads_that_ask_the_classifier_twice`, `test_the_page_counts_the_setting_that_the_pick_passes_over`, `test_the_thresholds_are_the_setting_half_s`, `test_the_page_says_that_the_rule_changed_a_second_time`, `test_the_third_batch_of_the_checkout_is_what_its_sum_checks_give` by `DRAWN_BY`, and `test_each_panel_file_has_its_pinned_sha256` with the pins of the lists and the reads unmoved |
| 16 | A value that the reads agree on and too few reports print is `agreed` only with the classifier's consent, at every setting. Without it the cell is `uncertain` and keeps the value (decision 58, its second change) | 3 | `test_reads_that_agree_need_the_consent_of_the_classifier`, `test_no_setting_agrees_a_value_by_reads_without_the_consent`, `test_the_rule_that_drew_the_lists_asks_for_no_consent`, `test_the_page_tells_what_the_classifier_reads_where_every_model_read_agrees`, `test_the_page_shows_what_the_owner_was_told`, and the replay of clause 8, which rebuilds every record |
| 17 | The note on uncertain cells gives the share on the scored cells of the two scans of FY2008 and on the `proven` cells decided with no sum, says that these are harder and what neither count measures, and the score page does not hold the second count (decision 58) | 3 | `test_the_notes_count_each_grade_and_list_the_other_candidates`, `test_the_uncertain_note_counts_the_scored_cells_of_the_fy2008_scans_alone`, `test_the_uncertain_note_counts_the_proven_cells_again_with_no_sum`, `test_the_counts_of_the_note_are_the_checkout_s`, `test_the_first_batch_its_page_and_its_records_are_the_same_once_the_records_stand` |

Clause 10 does not ask that a gate pass. No honest test can, since a sum of shape 6 may hold an
edition. The pull request names each gate that still stops, and its pin moves to what the gate
then prints.

## The pull requests

One stack, bottom first. `panel-fy2008/a-plan` holds this plan, and its commit is the first of
pull request 1.

1. **`panel-fy2008/b-shape`, the headings and the batch.** Clauses 1 to 6. `core/records.py`,
   `core/tables/qcmr_common.py`, `qcmr_obligations.py`, `qcmr_personal_services.py`,
   `core/panel/cells.py`, `reads.py`, `rule.py`, `shell/loaders/records.py`, `loaders/panel.py`,
   `run_panel.py`, `cli.py`, `report.py`. Data: four notes in `qcmr_2007_12_31.toml` and no
   reading, `docs/evidence/panel/batch_cells.tsv`, and 11 word fixtures of pages 22 to 32 of
   FY2008 Q2, written on purpose. Tests under `packages/datadesk/tests`, `fixtures/o3.py` among
   them, `packages/checkedtables/tests/test_library_shape.py`, and in `tests/`:
   `test_panel_reads.py`, `test_panel_release.py`, `test_panel_scores.py`,
   `test_qcmr_release_plan.py`, `test_word_fixtures.py` (628 fixtures become 639),
   `test_fy2008_cash_cells.py` (the `REST` pin of the records file and the finding of Table O-2),
   `test_qcmr_personal_services.py` and `test_personal_services_checks.py` (the scans with
   fixtures), `test_obligations_checks.py` and `test_held_reports.py` (the two gates).
   `docs/design.md`, `docs/deviations/step-08.md`, `docs/followups.md`, `CLAUDE.md` where a
   command changes. Both gates still stop on the same failing sums and lose their heading
   findings alone, so its dry run shows an empty diff.
2. **`panel-fy2008/c-reads`, the reads.** Clause 7. Data alone: `runs.tsv` and the four read
   files under `docs/evidence/panel/`, and their pins in `tests/test_panel_reads.py`. Its session
   runs the 258 calls and `datadesk panel ink`, and records them in the pull request.
3. **`panel-fy2008/d-records`, the records and the release.** Clauses 8 to 17. New: in
   `core/panel/`, `batch.py`, `joint.py`, `sums.py` and `page.py`, and `shell/run_batch.py`.
   Changed: `core/panel/cells.py`, `rule.py` and `score.py`, `core/checks/run.py`,
   `core/release/plan.py` and `proof.py`, `shell/run_panel.py`, `cli.py` and `loaders/panel.py`, and
   the kit's `checks/acks.py` with the kind of shape 10. Data: the records of batches 2 and 3 in
   `qcmr_2007_12_31.toml`, the acknowledgments in `data/acks/qcmr_personal_services/`, the two notes
   on held editions in `data/catalog.toml`, `scores.md` and `approval.tsv` with decision 58,
   `sum_checks.tsv`, `batch_2.md`, the list of clause 11 at `docs/evidence/panel/other_figures.tsv`,
   and the rows of batch 3 in `batch_cells.tsv`, `runs.tsv` and the four read files. Tests in
   `tests/`: `test_panel_reads.py` (its pins and the reads of batch 3), `test_panel_release.py`,
   `test_qcmr_release_plan.py`, `test_qcmr_names.py`, `test_evidence.py`,
   `test_fy2008_cash_cells.py` (its `REST` pin, the gate of Table O-2 and the datasets that
   release), `test_obligations_checks.py`, `test_personal_services_checks.py`,
   `test_held_reports.py`. `docs/design.md` (sections 4.2, 12, 15 and 16.6), `CLAUDE.md` for the two
   commands, `docs/deviations/step-08.md`, `docs/progress.md`, `docs/followups.md`, and
   `docs/queue.md` with rows 3 and 4 as "The cut" has them.

A pin moves only after a run shows every other block of its file unchanged, in the pull request that
changes the file.

Three and not two. The cells must be settled and reviewed before 258 calls read them, and the
records must be built from reads that Codex has reviewed.

## The calls to models

| Reader | Calls | Reads of a cell | Route |
|---|---:|---:|---|
| `gpt-6.3-astra` | 86 | 1,624 | `codex exec` |
| `gpt-6.2-sol` | 86 | 1,624 | `codex exec -m gpt-6.2-sol` |
| `claude-opus-5-6` | 86, one of them answered by `claude-opus-5-5` (decision 56) | 1,624 | `claude -p` |
| the digit classifier | 0 | 812 | `datadesk panel ink`, on this machine |
| Textract | 0 | 812 | the archived envelopes of pages 20 to 32 |
| `gpt-6.3-astra`, the check of shape 6 | 29 | 546, one of each operand | `codex exec` |
| the three models, batch 3 | 18, six of each | 86 of each | as above |

258 calls read batch 2, 172 of them through Codex. 29 calls checked 546 operands of the 23 sums that
failed once batch 2 had its records. 12 of the 18 calls of batch 3 went through Codex.

| Part | Prepaid Codex credits | Balance after it |
|---|---:|---:|
| Batch 2 | 655 | 33,665.17 |
| The check of the failing sums | 277 | 33,157.42 |
| Batch 3 | 71 | 33,086.72 |

The Opus calls ran on the Claude plan. The balance also paid for Codex's reviews of pull request
129, between the first two rows. The routes and the spend guard are those of "The readers" of
`docs/plans/panel-readings.md`. No Textract call and no `--spend`.

**When they run.** The OpenAI share of the week read 96% on December 24, 2026, and it resets on
December 26, 2026 at 16:54 EST. The owner was asked that day "Do you want me to spend up to 1,000 of
your paid Codex credits to start on the two FY2008 Q2 tables now, instead of waiting for December
26?" and answered "Yes". The balance was 34,320.56 before the first call, so the session reads it
before each call and starts none under 33,320.56. Under that floor the run waits for the reset. The
session of pull request 2 runs the calls two or three at a time, about three hours at 100 seconds a
call.

## The release

One release on top of `2026.12.26`, with the next free id, after pull request 3 is verified.

- It adds every row of `qcmr_obligations`, edition `qcmr:2007-12-31:none`, when that gate
  passes, and every row of `qcmr_personal_services`, edition `qcmr:2007-12-31:none`, when that
  gate passes. `docs/evidence/panel/batch_2.md` gives the count of rows for each, and the grade
  of each row that the rule read. The tables hold 918 and 2,442 cells that a release can hold.
- It changes and removes no row, and changes no key and no entity. The root compares `value`,
  `reading`, `proof`, `check_ids`, `review_id` and `caption_printed` of every row of release
  `2026.12.26` with the plan and finds no change.
- The notes of the two datasets change: the count of each grade, the other candidates of each
  uncertain row, and the note on held editions, which then names Table O-2 of FY2008 Q1 and each
  edition that a sum still holds. The notes of `qcmr_cash` change too, since its three panel rows
  take the two counts and the words of decision 58.
- An edition that a sum still holds adds no row. When both are held, the dry run shows an empty
  diff and the piece lands with no release.

Decision 58 changed the thresholds and `scores.md`, so the approval of decision 55 no longer covers
a release. His yes to decision 58 does. It was the one line of `approval.tsv`, which named the new
page by its sha256, until his yes to decision 61 took its place. He reads `batch_2.md` after the
landing, as decision 52 gives him one page for each batch.

## Beside the stops

As the plan was reviewed, no clause of section 16.6, no threshold and no hard rule changed, and
`decide` was called as it is. Two changes to the rule came after the reads of batch 2, and both are
stop 7's: a choice among several cells (shape 9), and a release with a failing sum that is named
(shape 10). The owner was asked and said yes on December 24, 2026 (decision 57). They stand under
the numbered clauses in a paragraph of their own.

Two more changes to the rule came after the records of batches 2 and 3, and they are stop 7's too:
the wider setting (shape 11) and the classifier's consent (shape 12). The owner was asked and said
yes the same day, and was asked again about the settings that the pick passes over (decision 58).
They change `decide`, the thresholds, clauses 6, 8 and 10 and the score page. No hard rule changed.

Two changes of the build came after the root had seen that a sum or a gate would stop without them.
A score cell counts as one that the panel has read (`82b9c4c`), and batch 3 holds a freed cell that
the panel has read. The root holds that both are within the yes of decision 57 and clause 1 of
section 16.6. Calls 13 and 14 put them to the owner.

Three calls of the plan are near stop 7. Codex's review of this plan tested each against it. It
found no change to the rule once the settling rounds of shape 4 end with their last pass.

- **Shape 3 lets the panel read 16 sure numbers**, and gives the rule each one that the reads put
  in question. The second pass of shape 6 does the same. Clause 1 names a null reading's cell, and
  it does not name a sure number that a sum or another report contradicts.
- **Shape 4 sets the order of a batch**, which section 16.6 leaves open after the first batch.
  It adds a paragraph to that section and rewrites the sentence on the first batch. No numbered
  clause changes, since the approved page holds them. Its last pass is what clause 6 asks of a
  settled cell.
- **The classifier's follow-up is not taken.** Reading a point as a comma in `ink_text` would
  change 20 rows of `ink.tsv`, then the score page, and so the approval. Batch 2 gets the
  classifier that he approved.

## Calls the owner may overturn

1. **The cut by report**, and Table O-2 of FY2008 Q1 as the next piece.
2. **Code proves a misread heading from another page of the same table.** No reader reads it.
3. **The panel reads 16 sure numbers** that a sum or every other report contradicts. One keeps the
   scan's number when a read gives it and no other value that was read mends the contradiction. The
   other choice leaves both editions held until he rules on each sum.
4. **A batch is decided in settling rounds, then one cell at a time, and then again where a sum
   fails.** The other choice, one pass, can prove 78 cells where this order can reach 755.
5. **A failing sum is acknowledged as the City's own when no operand has a panel record and Astra's
   check reads every operand as held.** The pull request lists each acknowledgment with its
   operands, and `batch_2.md` shows it.
6. **The other candidates of an uncertain row stay in the dataset's note**, hundreds of them. A
   column would change the bytes of every data file of every dataset and the reader's schema.
   Step 13 sets that schema and takes the question.
7. **A cell with no candidate is published with no value**, under a null reading that code
   writes.
8. **An edition that a sum still holds stays held, and the piece lands.** Its records are in,
   and the page names each sum.
9. **One second pass and no third** for the numbers that the check reads otherwise.
10. **A tie among any of a row's open cells leaves the whole row as it stands**, though another part
    of the row have one best combination of its own. The words of decision 57 are "only when a
    single combination leaves the fewest sums failing". With the records of batch 2 no row
    is held back by such a tie.
11. **Three details of the second change of decision 57** (shape 10). A sure number that a named sum
    reads has the proof `acknowledged` and not `unchecked`. A sum with an operand that nobody read
    again still holds its edition, and a dash is such an operand. No other kind of acknowledgment
    covers a sum that reads an uncertain cell.
12. **Batch 3 holds the five sure numbers that he was told of**, though the check read each as held.
    They were named after the reads of batch 2 and the answers of the check had been seen. The panel
    gave each another number, `uncertain`. The other choice keeps the scan's five numbers.
13. **A score cell counts as an operand that the panel has read** (`82b9c4c`). The owner's words are
    "after the re-read". The root's brief had taken them as batches 2 and 3 alone, and then 13 such
    operands held 7 of the 15 failing sums, and so both tables. The panel had read each of the 13
    six times in batch 1. The root made the change after it had seen that result.
14. **Batch 3 also holds a freed cell that the panel has read**, seven of them, each a score cell.
    The change was made after the result was seen, since the gate of Table O-3 stopped on one of
    them: Revenue's `ytd_variance` of class 100, 213,381, a number under the floor with no record.
    It keeps that number and is marked `uncertain`. No other record changed.
15. **`test_each_acknowledgment_of_the_batch_has_every_operand_read_as_held` leaves out the records
    of kind `uncertain_reading`.** It holds clause 9, which is about `source_arithmetic` alone since
    decision 57.
16. **A cell that loses only the classifier's consent keeps the value that its reads agree on**
    (shape 12). The owner was not shown this choice or its reason: ranking the candidates of such a
    cell afresh gives 281 of the 299 scored cells their proven value, and keeping it gives 284.

## Left out

- A look at the figures that every other report prints otherwise. Shape 3 lets another report's
  figure put a number in doubt and never lets it supply one. `other_figures.tsv` holds two such:
  23,978 for 23,987 and 507,778 for 567,778. No read gives the other number of either. A third,
  the Free Library's adopted budget, left the list with decision 58. The classifier's second choice
  allows the 41,531,065 that two other reports print, and the table then takes it.
- Table O-2 of FY2008 Q1, its seven shaded rows and its 261 cells ("The cut").
- ~~An acknowledgment of a failing sum that reads a cell the panel decided. It would release an
  edition that clause 10 holds, which is a change to the rule, and his to approve. The page of the
  piece names each such sum, so he can decide it with the counts in hand.~~ He decided it on
  December 24, 2026 (decision 57), and shape 10 takes it.
- ~~A choice among the candidates of several cells at once. Hard rule 4 lets a sum choose among
  the values that readers read, and clause 6 of section 16.6 tries one cell at a time. That is a
  change to the rule, and his to approve.~~ He approved it on December 24, 2026 (decision 57), and
  shape 9 builds it.
- The note of a kept row (`docs/followups.md`, "What the panel's grades leave"). No panel
  reading changes here, and no edition with a panel row is kept from an earlier release.
- The 204 signed cells that the panel has not read, and the 3,230 readings of builds.

## Risks to probe

1. **Neither table may release.** An open total of the departments reads 23.5 cells of the rule on
   average in Table O-2, and 14.8 or 11.2 in Table O-3, where it lacks an operand or fails today
   (`*.results.tsv` of the root's output). One wrong value among them fails the total and holds the
   table. In the test 85 of 99 `uncertain` cells were right when this was written, and 100 of 115
   are under decision 58.
2. **A wrong `agreed` value in an early round.** The score page had one in 200 when this was
   written, and has none in 184 under decision 58. A later sum then fails, and the last pass takes
   its grade, or a neighbour's candidate makes the sum pass and is marked `uncertain`, or in the
   worst case `proven`. The page lists each figure that another report prints otherwise.
3. **A sure number that is misread in a column with no printed difference.** The three prior
   years of Table O-3 and the prior year of Table O-2 are read by `departments_add_up` alone, a
   sum of 52 operands in Table O-3. Shape 6 finds such a cell, and so does another report that
   prints the figure.
4. **The time of the replay in CI.** At 19 ms a run and about three candidates a cell, one round
   of Table O-3 is about 30 seconds. If the replay takes more than a minute, a round leaves out the
   cells that shape 4 lets it leave out, and a test holds the two to the same records.
5. **The numbering of calls.** `plan_batches` orders every cell together today, so adding cells
   would move the 603. Clause 5 holds it.
6. **The lone `o` and `O`.** 74 of the 555 cells of Table O-3. OCR gives no value for a letter, so
   their candidates come from the models and the classifier. Another 187 are a lone `0`.
7. **The names.** 19 rows of Table O-2 have no figure today that another report prints and that
   agrees, since most of their cells are blank. The test of clause 11 names each row that still has
   none after the reads.
8. **The records file is shared.** `qcmr_2007_12_31.toml` holds 685 records, those of Table P-1
   and of cash among them, and their pins must not move. Table O-2 holds one correction of the
   owner's and 121 readings with a value. Each keeps its record and takes no grade (section
   16.6, clause 1).
9. **Memory.** `batches` and `ink` draw 13 pages at 300 dpi, and a dry run holds 6 GB. One heavy
   run at a time.
10. **A header word that a note changes keeps its box and its ref.** `verify_cell_provenance`
   reads cells alone, so no provenance check reads a header.

## Verification

The six gates of `just gates` at each head. The pytest gate may run as six processes by file,
and the pull request then says so. A worktree has no `.env`, so each command that reads the
bucket runs with `--env-file /Users/nhand/DataProjects/phillyledger/.env`. Codex reviews this
plan once (`codex-review plan panel-fy2008`), verifies and reviews each pull request
(`codex-review pr panel-fy2008 <base>`) and reads each fix diff. A Fable delegate reads each
whole diff once. Codex's sandbox has no network, so the sessions of pull requests 2 and 3 record
the model calls, and the root runs the held tests of clauses 3, 4, 6, 7, 10 and 11. They need the
four `DATADESK_R2_*` settings and `DATADESK_HELD_PDFS`, and a held test with no folder skips, so the
root writes the count that passed and the count that skipped in each pull request.

## Codex review

Codex reviewed this plan once, at `3b79b1a`, on December 24, 2026
(`.codex-review/panel-fy2008-plan-3b79b1a7.md`). All ten findings are kept, and the text above holds
what each changed.

| Finding | What the plan now says |
|---|---|
| 1. The 14 null readings free a fifteenth cell | The kind `freed`. The root's run gives the same cell, and two more for the two figures that other reports contradict |
| 2. Undoing a later batch does not give back the classifier's first run | No null reading before the reads, and each batch is drawn from the checkout before it (shape 2) |
| 3. A later failure can void an `agreed` grade and still be acknowledged | The last pass of shape 4, and no acknowledgment of a sum that reads a panel record. Decision 57 lets the record of shape 10 cover one that reads an uncertain cell |
| 4. The names test proves nothing for these editions | Clause 11 compares the figures that other reports print |
| 5. Files that a pull request must change were not listed | The lists of pull requests 1 and 3 |
| 6. CI lacks the reports that can decide a grade | The column `other_reports` of `batch_cells.tsv` |
| 7. Nothing verified the reads of batch 3 | Clause 9 runs the tests of clause 7 on it |
| 8. A held test with no folder skips | The settings and the counts, under "Verification" |
| 9. 44 calls is no upper bound | The count is made after the batch has its records |
| 10. The classifier gives a lone letter a value | Risk 6 |
