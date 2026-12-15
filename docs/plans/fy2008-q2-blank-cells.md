# The 40 blank cells of FY2008 Q2

This plan takes a Plan run and Codex's review of the plan (`docs/plans/README.md`, "Which track
a step runs on"). Its diff changes published values and one rule of the gate, so the light
track does not fit. Design section 15 has no entry for it, so the plan holds its own check
table. Its design changes are recorded in `docs/deviations/step-07.md`.

Release `2026.12.14` holds all 76 editions of Table P-1. In FY2008 Q2, the QCMR for December
31, 2007 (`qcmr:2007-12-31:none`, sha256 `27abb152...`), 40 cells publish with no value: each
has a null reading (decision 31), because ink fills the 5s, 6s and 8s of the City's scan. This
plan gives each of the 40 a value. A run shows that the page's own sums settle 34 of them and
that the other three reports of FY2008 settle the last six. On December 15, 2026 the owner
answered yes to the four questions below. Nothing is built before his go, and nothing is
published before his go in the Build session.

## The owner's words

He has said four things that bear on these cells, and nothing else.

- December 11, 2026, decision 36: "why would they publish blank? can we publish the correct
  values? I confirm they should be fives not sixes. can we acknowledge and release?" He was
  shown eight sheets of 43 cells, the 40 among them, each with its crop, what the scan read, a
  proposed value and the evidence. His answer was to a question about three cells, and decision
  36's row records that the other 40 kept their null readings.
- December 14, 2026, decision 41: "For the 1816142 number, can we acknowledge it and pubish the
  correct number? The rule should be to publish as many correct values as possible, and
  acknowledge the ones that aren't parsed correctly and need to be reviewed by a human".
- December 14, 2026, to the hub: "Plan the 40 blank cells of FY2008 Q2".
- December 15, 2026, to this Plan session: "Yes, all four". "Questions for the owner" holds
  what he was asked and shown.

Not his words: that the general rule of decision 41 reaches these 40 cells (follow-up 100-9),
each value in the table below, and every rule and count in this plan. Twice he was offered a
blank as the recommended choice and chose the number, so this plan recommends a blank nowhere
that a value is proven.

## What a run found

Every count comes from runs of this Plan session at `main` `ac6edfe`, on the word fixtures of
the four FY2008 editions, through the helpers of `tests/test_positions_checks.py`. A copy of the
tree in a scratch folder took the 40 values, the rule of shape 1 and the three new `expects`,
and ran the suite and a dry run. No file of the repo changed, and nothing was written to a
bucket.

1. **The 40 cells.** 16 are on page 39 and 24 on page 40. 17 are prior-year counts (June 30,
   2007), 11 are the FY2008 adopted budget and 12 are the December 31, 2007 actuals. 15 of the
   40 words have a confidence of 95 or more.
2. **One sum settles 29.** Each has a sum of its page in which it is the only cell with no
   value, and exactly one look-alike candidate of its seen text makes that sum hold. 26 settle
   at once. Three more settle once those are filled: Public Property and Streets
   `actual_general`, and TOTAL ALL FUNDS `adopted_other`.
3. **The sums together settle 5 more.** Eleven prior-year cells stay open. The page's three
   column sums, four row sums and the row of TOTAL ALL FUNDS allow five joint answers for them.
   All five give Board of Pensions 65 and 65, Office of Behavioral Health 35 and 226, and TOTAL
   ALL FUNDS `prior_other` 4,602.
4. **The other three reports settle the last 6.** The five answers differ in the Mayor's Office
   (56 and 59, 66 and 69, or 86 and 89), Procurement (54 and 56, 64 and 66, or 84 and 86) and
   TOTAL ALL FUNDS (`prior_general` 23,050, 23,060 or 23,080, and `prior_total` 27,652, 27,662
   or 27,682). The reports of September 30, 2007 (pages 40 and 41), March 31, 2008 (pages 39 and
   40) and June 30, 2008 (pages 40 and 41) print the same June 30, 2007 counts: 56, 59, 54, 56,
   23,050 and 27,652. That is one of the five answers, and the one that differs from the scan's
   words in the fewest cells, two. Each of those cells is read `direct` in its own edition, at
   a confidence of 96.7 or more, and by a passing check there.
5. **The four reports agree everywhere else.** With the 40 filled, the four editions share 354
   prior-year and adopted cells, and none differs. For all 28 prior-year and adopted cells
   among the 40, the other three reports print one figure, and it is the value of the table.
6. **33 are as the scan read, and 7 change one digit.** Six of the seven take a 5 for a 6 and
   one, Public Property's 158, a 6 for an 8. Each passes `correction_ok`. No cell fits neither
   kind of record.
7. **Two grand totals run for the first time, and fail.** Today the edition gives 278 results
   and one failure, covered. Filled, it gives 279 results and four failures: `all_funds_total`
   at `adopted_total` (-9: the page prints 29,346 and its 53 rows add to 29,355) and at
   `actual_total` (-4: 27,592 against 27,596), `fund_split_adopted` of TOTAL ALL FUNDS (-9:
   29,346 against 23,987 + 5,368), and the `fund_split_actual` the acknowledgment covers today
   (-4). The -9 is the City's: FY2008 Q1, Q3 and Q4 print the same 29,346, 23,987 and 5,368
   over the same department budgets, and each has it acknowledged.
8. **The rule as built then stops the edition.** Clause 4 of section 16.4 gives
   `unproven_correction` for a corrected cell that any failing check reads. Three corrected
   cells are among the 53 rows of the two failing column sums: City Planning Commission
   `adopted_total` and the Mayor's Office `actual_total`, which are the owner's of December 11,
   and the Zoning Board's `adopted_total`. The gate does not pass, with those three findings.
9. **With shape 1 and three more `expects`, the gate passes.** 279 results, four failures, four
   covered, no finding. All 600 cells are an `Amount`, and a passing check reads each one.
10. **What the 600 rows hold.** All have a value. 393 are `ocr_arithmetic`, 95 `arithmetic` and
    112 `acknowledged`, and none is `unchecked`. The 112 are the 54 cells of each of the two
    total columns and the four other operands of the two fund splits, as in FY2008 Q3 (112) and
    Q1 (110). 487 rows are `direct`, 103 `reviewed` and 10 `corrected`. Against `main`, 40 rows
    gain a value and 424 more change only `proof`, `check_ids` or `ack_ids`, because sums that
    could not run now do.
11. **The release.** A dry run of `datadesk release 2026.12.15` from the scratch copy, which
    reads the two buckets and writes nothing, printed "release 2026.12.15, previous 2026.12.14",
    "dataset qcmr_positions: 76 editions, 46396 rows, 6 checks" and "diff 0509bdb4...: added 0,
    removed 0, value changed 40, entity changed 0, key changed 0". The notes of
    `qcmr_positions` count 12 blank rows and 10 corrected rows, and the note of the null rows is
    gone. The three files of `bib_obligation_history` keep their shas.
12. **The other 75 editions do not move.** With the count of FY2008 Q2's results set to 279,
    `test_the_plan_less_fy2008_q2_is_release_2026_12_11` passes on the scratch copy: the rows
    and the checks of the other 75 encode to the files of `2026.12.11` by sha.
13. **23 tests move.** `uv run pytest` on the scratch copy gave 23 failed, 2,100 passed and 20
    skipped. Each is in "What this moves" below. Two are in `tests/test_gates.py` and fail only
    because their clean copy runs the two tests of `test_acks_migrate.py`.
14. **Against the old release.** 34 of the 40 values equal what the old repo published. Six
    differ. Four are the scan's misread that the old pipeline kept: District Attorney 635,
    Public Property 158, Zoning Board 6 and TOTAL ALL FUNDS 27,662. Two are cells the old
    pipeline read as another digit than Textract: Procurement `prior_general` 64, which fails
    its own row (64 + 2 is not 56), and Revenue `actual_general` 260 (260 + 209 is not 459).
15. **Shape 1 on planted cases**, each on the scratch copy. A corrected total of a covered
    failing sum is still `unproven_correction`. With the acknowledgment taken out, the gate
    does not pass, on four open failures and with no `unproven_correction`. A corrected part
    of a covered failing sum that no `PASS` reads, TOTAL ALL FUNDS `actual_general` with
    Revenue's null reading kept, is `unproven_correction`. With the two column failures set to
    `WARN`, the three corrected parts are `unproven_correction` again.
16. **The evidence of shape 4.** With its lines and the pins of B10 set on the scratch copy,
    `tests/test_evidence.py` and `tests/test_positions_names.py` gave 10 passed and 1 skipped.
    All 64 crop lines of `main` hold their cell's box inside both of their crop boxes.

## The 40 cells

"Seen" is Textract's word and its confidence. "Candidates" counts the texts that put a 5, a 6
or an 8 at each 5, 6 or 8 of the seen text, so every such digit is in doubt. A value in bold
changes a digit and is a correction. "One sum" is fact 2, "all sums" fact 3 and "other reports"
fact 4. The last column gives the one figure that the reports of September 30, 2007, March 31,
2008 and June 30, 2008 all print for the cell, and no report but this one prints an actual of
December 31, 2007.

| # | Record, after `qcmr_2007_12_31_` | Page | Seen | Candidates | Value | Settled by | The page's sums | The other three reports |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `atwater_kent_museum_adopted_total` | 39 | 5 (88.1) | 3 | 5 | one sum | split 5 + 0 = 5; variance 5 - 5 = 0 | 5 |
| 2 | `atwater_kent_museum_actual_general` | 39 | 5 (97.7) | 3 | 5 | one sum | split 5 + 0 = 5 | none |
| 3 | `board_of_pensions_prior_other` | 39 | 65 (99.7) | 9 | 65 | all sums | every answer gives 65 | 65 |
| 4 | `board_of_pensions_prior_total` | 39 | 66 (59.4) | 9 | **65** | all sums | every answer gives 65 | 65 |
| 5 | `city_council_adopted_total` | 39 | 195 (85.7) | 3 | 195 | one sum | split 195 + 0 = 195; variance 195 - 185 = 10 | 195 |
| 6 | `city_planning_commission_prior_total` | 39 | 50 (91.4) | 3 | 50 | one sum | split 44 + 6 = 50 | 50 |
| 7 | `city_planning_commission_actual_total` | 39 | 51 (99.2) | 3 | 51 | one sum | split 45 + 6 = 51; variance 53 - 51 = 2 | none |
| 8 | `district_attorney_prior_total` | 39 | 635 (95.4) | 9 | **535** | one sum | civilian + uniform 513 + 22 = 535; split 424 + 111 = 535 | 535 |
| 9 | `district_attorney_adopted_total` | 39 | 586 (98.6) | 27 | 586 | one sum | civilian + uniform 545 + 41 = 586; split 442 + 144 = 586; variance 586 - 556 = 30 | 586 |
| 10 | `fairmount_park_prior_general` | 39 | 155 (78.2) | 9 | 155 | one sum | split 155 + 1 = 156 | 155 |
| 11 | `finance_actual_general` | 39 | 159 (89.3) | 3 | 159 | one sum | split 159 + 12 = 171 | none |
| 12 | `fire_prior_other` | 39 | 58 (92.4) | 9 | 58 | one sum | civilian + uniform 54 + 4 = 58; split 2,399 + 58 = 2,457 | 58 |
| 13 | `fire_adopted_total` | 39 | 2,503 (99.4) | 3 | 2,503 | one sum | civilian + uniform 2,389 + 114 = 2,503; split 2,425 + 78 = 2,503; variance 2,503 - 2,388 = 115 | 2,503 |
| 14 | `first_judicial_district_adopted_other` | 39 | 533 (94.8) | 3 | 533 | one sum | split 1,920 + 533 = 2,453 | 533 |
| 15 | `historical_commission_prior_total` | 39 | 6 (90.9) | 3 | 6 | one sum | split 6 + 0 = 6 | 6 |
| 16 | `historical_commission_actual_general` | 39 | 6 (99.6) | 3 | 6 | one sum | split 6 + 0 = 6 | none |
| 17 | `mayors_office_prior_general` | 40 | 56 (93.5) | 9 | 56 | other reports | answers: 56, 66, 86 | 56 |
| 18 | `mayors_office_prior_total` | 40 | 59 (90.1) | 3 | 59 | other reports | answers: 59, 69, 89 | 59 |
| 19 | `mayors_office_of_community_empowerment_and_oppo_adopted_other` | 40 | 96 (84.5) | 3 | **95** | one sum | split 0 + 95 = 95 | 95 |
| 20 | `mayors_office_of_community_empowerment_and_oppo_actual_total` | 40 | 157 (99.8) | 3 | 157 | one sum | split 0 + 157 = 157; variance 95 - 157 = -62 | none |
| 21 | `office_of_behavioral_health_and_intellectual_dis_prior_general` | 40 | 35 (81.2) | 3 | 35 | all sums | every answer gives 35 | 35 |
| 22 | `office_of_behavioral_health_and_intellectual_dis_prior_other` | 40 | 226 (71.8) | 3 | 226 | all sums | every answer gives 226 | 226 |
| 23 | `office_of_behavioral_health_and_intellectual_dis_actual_total` | 40 | 255 (56.6) | 9 | 255 | one sum | split 28 + 227 = 255; variance 293 - 255 = 38 | none |
| 24 | `office_of_homeless_services_prior_other` | 40 | 46 (90.0) | 3 | 46 | one sum | split 132 + 46 = 178 | 46 |
| 25 | `police_adopted_general` | 40 | 7,508 (72.6) | 9 | 7,508 | one sum | column: 53 rows add to 23,987; civilian + uniform 884 + 6,624 = 7,508; split 7,508 + 166 = 7,674 | 7,508 |
| 26 | `procurement_prior_general` | 40 | 54 (90.4) | 3 | 54 | other reports | answers: 54, 64, 84 | 54 |
| 27 | `procurement_prior_total` | 40 | 56 (74.2) | 9 | 56 | other reports | answers: 56, 66, 86 | 56 |
| 28 | `procurement_adopted_total` | 40 | 65 (99.7) | 9 | 65 | one sum | split 62 + 3 = 65; variance 65 - 61 = 4 | 65 |
| 29 | `public_property_actual_general` | 40 | 158 (67.8) | 9 | **156** | one sum, second pass | split 156 + 0 = 156 | none |
| 30 | `public_property_actual_total` | 40 | 156 (99.3) | 9 | 156 | one sum | variance 173 - 156 = 17 | none |
| 31 | `records_adopted_total` | 40 | 76 (98.4) | 3 | 76 | one sum | split 76 + 0 = 76; variance 76 - 70 = 6 | 76 |
| 32 | `recreation_actual_total` | 40 | 486 (99.2) | 9 | 486 | one sum | split 465 + 21 = 486; variance 542 - 486 = 56 | none |
| 33 | `revenue_actual_general` | 40 | 250 (65.8) | 3 | 250 | one sum | split 250 + 209 = 459 | none |
| 34 | `streets_actual_general` | 40 | 686 (60.6) | 27 | **586** | one sum, second pass | split 586 + 0 = 586 | none |
| 35 | `streets_actual_total` | 40 | 586 (99.4) | 27 | 586 | one sum | variance 625 - 586 = 39 | none |
| 36 | `l_and_i_zoning_board_of_adjustment_adopted_total` | 40 | 6 (75.8) | 3 | **5** | one sum | split 5 + 0 = 5; variance 5 - 4 = 1 | 5 |
| 37 | `total_all_funds_prior_general` | 40 | 23,050 (99.7) | 3 | 23,050 | other reports | answers: 23,050, 23,060, 23,080 | 23,050 |
| 38 | `total_all_funds_prior_other` | 40 | 4,602 (98.0) | 3 | 4,602 | all sums | every answer gives 4,602 | 4,602 |
| 39 | `total_all_funds_prior_total` | 40 | 27,662 (88.8) | 9 | **27,652** | other reports | answers: 27,652, 27,662, 27,682 | 27,652 |
| 40 | `total_all_funds_adopted_other` | 40 | 5,368 (71.7) | 27 | 5,368 | one sum, second pass | column: 53 rows add to 5,368 | 5,368 |

One sum settles 29, all sums 5 and the other reports 6. 33 are plain readings and 7 are
corrections.

## The rule

Hard rule 4 keeps its words. Each published value is the scan's words, or a named person's
reading of the crop, and each is a record with a page and a reason. What is new is the reason a
record may give: a sum of the page, and for six cells the other three reports. That is the
owner's call (questions 1 and 2). No code repairs a value, and no code searches: the runs of
this plan tried each look-alike digit to find what to propose, and the records hold the result
for a person to check.

**Shape 1, the sums** (`core/checks/run.py`, `_unproven`). A corrected `Amount` is
`unproven_correction` when no `PASS` reads it, when a `MISSING_TOTAL` reads it, when a `FAIL` of
severity `WARN` reads it, or when it is the total of a `FAIL`. A corrected cell that is a part
of a `FAIL` of severity `BLOCK` is no longer a finding of its own. That failure stops the gate
unless an acknowledgment covers it, and an `ExpectedFailure` pins the check, the row, the
column, the residual, the page and every operand, the corrected value among them. A `WARN`
failure that no acknowledgment claims stops no gate (section 8.4, rule 5), so the exception
leaves it out. The finding still joins the report before any acknowledgment is matched. This
changes clause 4 of section 16.4 and the fourth limit the owner was shown on December 11
(question 3).

**Shape 2, the records** (`data/records/qcmr/qcmr_2007_12_31.toml`). Each of the 40 records
keeps its id, its page and its box, so it reads the cell its id names. 33 stay a `[[reading]]`
and take `reading` equal to `seen`, a confirmation by clause 8 of section 16.2. The 7 in bold
become a `[[correction]]` with the
same id, `read_by = "owner"` and `read_on` the day he reads the sheet of the seven (question
1). Each of the 40 takes a new `reason` that names its ground with the operands as the page's
words give them: the sum of the table above, or, for the six, the three other reports with
their pages and the figure. The file then holds 103 readings, none null, and 10 corrections.
No other record changes: less the blocks of the 40 ids, its text has the sha256
`68a24f86bfb561ecd4e48628edc9bcfc222d991a24e6c92f5b969060dc8da321`, at `ac6edfe` and after.

**Shape 3, the acknowledgment** (`data/acks/qcmr_positions/qcmr_2007_12_31.toml`). Its one
acknowledgment gains three `expects`, so it holds the four failures of fact 7, the shape of the
files of FY2008 Q1, Q3 and Q4. The file is what `datadesk acks migrate` proposes for the old
record once the 40 are filled: the old residual -9 now names two failures, and the reason's
last sentence names +10 alone. Before the file is written, a named reviewer of the Build
session compares the proposal with the page (`CLAUDE.md`, the `acks migrate` command): the
printed totals 29,346, 23,987, 5,368, 27,592, 22,982 and 4,614 on a crop of the row TOTAL ALL
FUNDS of page 40, drawn from the City's file, and the 53 operands of each column sum with the
words of pages 39 and 40. `reviewed_by` and `reviewed_on` name that reviewer and day. The
edition's reading sheet cannot show these totals, since they are direct words with no record,
so the owner gets that crop with the sheet (the release, stop 4).

**Shape 4, the evidence.** `docs/evidence/resolved/qcmr_positions.tsv` loses 31 of its 40
`null_reading` lines, the cells that now equal the old release in value and in text. Nine stay
with a value: `corrected` for the four of fact 14 whose old text is the scan's, `same_value`
for Board of Pensions `prior_total`, Mayor's Office of Comm. Svcs. `adopted_other` and
Streets `actual_general`, whose value equals the old one under other words, and `old_misread`
for Procurement `prior_general` and Revenue `actual_general`. The file then holds 65 lines, 14
of them of FY2008 Q2. `docs/evidence/crops/qcmr_positions_resolved.tsv` keeps a crop for each
line that stays. No kind is added.

## The check

Each test is written first and fails at `ac6edfe`, unless its row says it passes with no edit.
The counts are for a yes to all four questions, which he gave on December 15, 2026.

| Clause | What it says | The test that proves it |
| --- | --- | --- |
| B1 | A corrected cell is read by a passing check, by no sum that lacks its total and by no failing sum of severity `WARN`, and is the total of no failing sum. A failing sum of severity `BLOCK` may count it among its parts. | In `tests/test_positions_checks.py`: `test_a_corrected_part_of_a_covered_fail_passes_its_gate`, on the edition as recorded, where City Planning Commission `adopted_total`, the Zoning Board's `adopted_total` and the Mayor's Office `actual_total` are each a part of a covered `all_funds_total` failure. `test_a_corrected_part_of_an_open_fail_stops_its_edition`, the same with the acknowledgment taken out: the gate does not pass, on the open failures, with no `unproven_correction`. `test_a_correction_in_a_pass_and_in_a_covered_fail_stops_its_edition` keeps its claim, on the total of `fund_split_actual`, and counts four covered failures. `test_a_correction_in_a_pass_and_in_a_covered_missing_total_stops_its_edition` and `test_a_correction_that_no_result_reads_stops_its_edition` pass with no edit. `test_a_correction_that_no_passing_check_reads_stops_its_edition` keeps its claim and plants the null reading of Records `adopted_total` that it read from the records. `test_a_reviewed_amount_that_no_passing_check_reads_stops_nothing` keeps its claim on Board of Pensions `prior_general` and plants two nulls, Board of Pensions `prior_other` and TOTAL ALL FUNDS `prior_general`, since either alone leaves a `PASS`. `test_a_corrected_part_of_a_covered_fail_that_no_pass_reads_stops_its_edition`: a planted correction of TOTAL ALL FUNDS `actual_general`, with Revenue's `actual_general` null, is read by the covered `fund_split_actual` and by no `PASS`, and is `unproven_correction` for lack of a passing check. `test_a_corrected_part_of_a_warn_fail_stops_its_edition`: with the two column failures given severity `WARN`, the three corrected parts are `unproven_correction`. `test_the_ten_corrections_of_fy2008_q2_are_each_read_by_a_passing_check_and_are_the_total_of_no_failure`. |
| B2 | The 40 cells take the values of the table, 33 as the scan read and 7 as the owner's corrections, and no other record changed. | In `tests/test_positions_checks.py`: `test_the_forty_cells_of_fy2008_q2_take_the_values_of_the_plan` holds the table as data: each id with its row key, its column, its page, its box at `ac6edfe`, `seen`, `reading` and kind. It requires each record to equal its line, the parsed cell of that row and column to carry that id as `review_id` with the line's text, value and reading kind, and no reading of the file to be null. `test_the_corrections_of_fy2008_q2_are_the_owner_s_ten` keeps `OWNER_THREE` whole and adds the seven with `read_by` `owner` and the day of his word. `test_the_rest_of_the_records_file_of_fy2008_q2_is_as_it_was` requires the sha256 of shape 2. `test_every_record_of_the_scans_is_used_and_the_gates_of_all_26_scans_pass` counts 408 readings and 10 corrections. |
| B3 | Each of the 40 reasons names a ground that is true. | `test_each_reason_of_the_forty_spells_a_passing_sum_or_the_three_other_reports` in `tests/test_positions_checks.py`: for the 34, the reason spells the operands of a `PASS` of the edition's report that reads the cell. For the six, it names the three reports, their pages and the figure, and the test reads that figure from the cell of each of the three editions. |
| B4 | The four reports of FY2008 print one count in every prior-year and adopted cell they share. | `test_the_four_reports_of_fy2008_agree_in_each_prior_year_and_adopted_cell_they_share` in `tests/test_positions_checks.py`: 354 cells, none differs, and each of the 28 such cells among the 40 is `direct` and read by a `PASS` in each of the other three editions. |
| B5 | FY2008 Q2 passes its gate with four failures, each acknowledged. | `test_fy2008_q2_passes_its_gate_with_its_four_failures_acknowledged` replaces `test_fy2008_q2_passes_its_gate_with_its_four_sums_held`. It keeps the four sums of decision 36 as `PASS`, and requires 279 results, the four failures of fact 7 with their residuals and operands, each covered by `qcmr-positions-fy2008-q2-total-all-funds`, no finding, and that each of the 600 cells is an `Amount` that a `PASS` reads. `test_the_gates_of_all_76_editions_pass` passes with no edit. |
| B6 | Ten of the 12 known residual cells reproduce, and the two the old pipeline misread are named. | `test_ten_known_residual_cells_reproduce_and_two_of_fy2008_q2_are_named_as_misreads` replaces `test_nine_known_residual_cells_reproduce_and_three_of_fy2008_q2_are_named`. The table gains FY2008 Q2's `adopted_total` on page 40 (`all_funds_total` -9, 29346 against 53 parts that add to 29355, and `fund_split_adopted` -9, 29346, 23987 and 5368), and its `actual_total` gains `all_funds_total` -4 (27592, 53 parts, 27596). The District Attorney's and TOTAL ALL FUNDS' `prior_total` have no failure, hold a corrected `Amount` of 535 and 27,652 with its record's id, and every sum that reads them is a `PASS`. Question 4 asked the owner for it. |
| B7 | The acknowledgment is the tool's proposal for the old record. | In `packages/datadesk/tests/core/test_acks_migrate.py`: `test_the_seven_old_records_give_six_acknowledgments_and_name_two_unmatched_residuals`, where FY2008 Q2 has the four `expects` of `expects("-4", 40)` and leaves +10 alone unmatched, and `test_render_migration_names_each_file_and_each_old_residual_no_failure_has`, with `UNMATCHED` less its -9 line. `test_the_district_attorney_s_old_residual_names_no_failure_of_fy2008_q2` passes with no edit. |
| B8 | All 76 editions release, and the other 75 are as published. | In `tests/test_positions_release_plan.py`: `test_the_plan_releases_all_76_editions` passes with no edit. `test_the_plan_less_fy2008_q2_is_release_2026_12_11` counts 279 results of FY2008 Q2 and keeps the three shas of `RELEASE_2026_12_11`. `test_the_plan_of_the_76_tables_gives_the_pinned_data_files` takes new shas, and `tests/test_bib_history_release_plan.py::test_the_plan_gives_the_pinned_data_files` moves with them while its three files of `bib_obligation_history` keep theirs. |
| B9 | The release marks each row of FY2008 Q2. | In `tests/test_positions_release_plan.py`, on the rows the Parquet file and the CSV file each read back: `test_the_rows_of_fy2008_q2_are_600_with_a_value_and_10_corrected` (the row of each of the 40 cells, by its row key and column, has the line's value, the scan's words as `printed`, its reading kind and its record's id, and the three rows of December 11 keep theirs). `test_each_row_of_fy2008_q2_has_the_proof_its_checks_give` keeps its rule for each row, also requires `row.ack_ids` to be the acknowledgments of the covered failures that read the cell, counts 393 `ocr_arithmetic`, 95 `arithmetic`, 112 `acknowledged` and none `unchecked`, and requires each of the 112 to name `qcmr-positions-fy2008-q2-total-all-funds`. `test_the_notes_count_the_blank_and_the_corrected_rows` (12 and 10, and no note of null rows). `test_the_plan_of_the_76_tables_holds_no_null_reading_and_12_blank_rows`. |
| B10 | Each of the nine cells that differ from the old release has a named line with a crop. | In `tests/test_evidence.py`, `test_each_resolved_line_has_a_known_kind_and_the_fields_its_kind_needs` requires that the `corrected` lines are the seven of shape 4 and decision 36, each with a value, a review id and `read_by` `owner` with the day of its record. `test_each_resolved_line_prints_what_its_kind_claims` passes with no edit on the new file. `test_each_resolved_line_names_one_crop_of_its_page_in_the_city_s_file` also requires the `band_box` and the `zoom_box` of each line to hold its `cell_box`, and its `turn` to be the turn the records give the page, and `test_a_crop_that_misses_its_cell_is_refused` holds that a line with both boxes moved to `1,1,5,5` fails (follow-ups 90-1 and 93-6). The two P1 tests of `tests/test_positions_names.py` compare 34,740 parsed and 34,692 released cells, with 65 pairs resolved, 48 of them withheld. |
| B11 | Each sentence of the design, the docstrings and the rules that this changes is true. | The sentences are listed under "The design". Codex reads each against the code. |

B12 is the one clause the pull request cannot prove before the owner's go.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| B12 | The new release follows `2026.12.14` and changes 40 values. | The plan the `--publish` run printed names `previous 2026.12.14`, 76 editions and 46,396 rows of `qcmr_positions`, the three shas of `PINNED_76_DATA_FILES`, the three files of `bib_obligation_history` at the shas of `2026.12.14`, and a diff of "added 0, removed 0, value changed 40, entity changed 0, key changed 0", whose sha the run was given with `--accept-diff`. The run ends with `released <id>: the pointer names it`, and a read of both buckets finds the files. The pull request quotes the outputs. |

## What this moves

Each line is pinned today. None is reworded here: question 4 asked the owner for all of them,
and he said yes on December 15, 2026. The Build's pull request moves each with decision 42.

| Pinned today | Where | It becomes |
| --- | --- | --- |
| "Nine of the 12 known residual cells reproduce, and the three of FY2008 Q2 whose sums hold a null reading are named." | Step 7's check, design section 15, and `test_nine_known_residual_cells_reproduce_and_three_of_fy2008_q2_are_named` | Ten reproduce and two are named as the old pipeline's misreads (B6). The check keeps its words, and one sentence follows it, as decision 36's did |
| "name_three_unmatched_residuals" | `test_acks_migrate.py`, of step 7 | Two unmatched, +100 and +10 (B7) |
| R7 of `docs/plans/fy2008-q2-readings.md`: "A corrected cell must be read by a passing check and by no failing one." | `_unproven`, and six tests of `tests/test_positions_checks.py` | B1. Four of the six keep their claims, `test_the_three_corrections_..._and_by_no_failure` becomes the test of the ten, and four new tests hold the part of a failing sum |
| R8: "The three cells are the owner's, and no other line of the file changed." | `test_the_corrections_of_fy2008_q2_are_the_owner_s_three`, the sha `52a3e25f...` of the file less its three corrections, and the counts 415 and 3 | Ten corrections, the three of December 11 unchanged. The sha of the file less the 40 records. 408 and 10 (B2) |
| R9: "one failure in all, and that one covered" | `test_fy2008_q2_passes_its_gate_with_its_four_sums_held` | Four failures, each covered (B5). The four sums of decision 36 still hold |
| R10: the 278 results of FY2008 Q2, and the shas of `PINNED_76_DATA_FILES` | `tests/test_positions_release_plan.py` and `tests/test_bib_history_release_plan.py` | 279 results. The scratch copy gave `qcmr_positions.parquet` `62d89b82...`, `.csv` `b1007c77...` and `.checks.parquet` `dde879ce...`, in place of `61daa102...`, `e8af8286...` and `0e4db8b8...` (B8) |
| R11: 600 rows with 40 null and 3 corrected, each corrected row `arithmetic`, the counts 446, 69, 3 and 42, and the notes' 12, 40 and 3 | `tests/test_positions_release_plan.py`, four tests | 600 rows with a value and 10 corrected. City Planning Commission's and the Mayor's Office's corrected rows are `acknowledged`, as each cell of the two total columns is. 393, 95, 112 and 0. Notes of 12 and 10, and no note of null rows (B9) |
| R12: the `corrected` lines are the three cells, `read_by` `owner 2026-12-11`, and 96 pairs resolved | `tests/test_evidence.py` and the two P1 tests | Seven `corrected` lines, each with its own day, and 65 pairs (B10) |
| The manifest's count of rows with no value | The notes of `qcmr_positions` | "Rows with no value, since a reviewer could not read the cell on the page with confidence": 40 today, and the note goes. The 12 blank rows of FY2010 stay |
| "Its 40 null readings stay" | Design section 17.3 | The line says what is left (see "The design") |

Decision 31 stands as a rule. After this no record of the QCMR uses a null reading, and its
tests on planted records pass with no edit.

## The pull request

One pull request, `fy2008-q2-blank-cells/a-readings`, on `main`:
`feat(datadesk): publish the 40 blank cells of FY2008 Q2`. One Build session on Opus builds it,
tests first, and Codex verifies and reviews it with
`codex-review pr fy2008-q2-blank-cells main`. Its commits go in this order, each with the gates
passing: the rule (shape 1) with the tests of B1 that need no new record; then the records,
the acknowledgment, the two evidence files and every pin and test they move (shapes 2 to 4),
since the two P1 tests hold the resolved file equal to the cells that differ from the old
release; then the design and the other docs.

Files it may touch:

- `packages/datadesk/src/datadesk/core/checks/run.py`, for `_unproven`, its docstring and the
  docstring of `check_all`.
- Data: `data/records/qcmr/qcmr_2007_12_31.toml` and
  `data/acks/qcmr_positions/qcmr_2007_12_31.toml`.
- Tests: `tests/test_positions_checks.py`, `tests/test_positions_release_plan.py`,
  `tests/test_positions_names.py`, `tests/test_bib_history_release_plan.py`,
  `tests/test_evidence.py`, `tests/test_held_reports.py` and
  `packages/datadesk/tests/core/test_acks_migrate.py`.
- Docs: `docs/design.md`, `docs/deviations/step-07.md`, `docs/progress.md`,
  `docs/followups.md`, `docs/evidence/resolved/qcmr_positions.tsv`,
  `docs/evidence/crops/qcmr_positions_resolved.tsv`, `docs/evidence/coverage.tsv` and
  `docs/evidence/dossiers/QPOS.md`.

No file of `packages/checkedtables` changes. No word fixture changes and none is regenerated.
Nothing under `../gov-budget-data` is touched. No run calls Textract and none spends.

`tests/test_held_reports.py` skips without `DATADESK_HELD_PDFS` and without the archive's
settings, and it fails today when it runs: `check_all` on the 76 parsed reports also returns
the 19 editions of `bib_obligation_history`, each `not_parsed`, and the test requires every
returned edition to be one of its reports with a passing gate. The pull request restricts both
of its assertions to the editions of `qcmr_positions`, as `checked_76` does in
`tests/test_positions_checks.py`, and requires 76 of them. The Build session runs it from the
worktree's root as
`uv run --env-file /Users/nhand/DataProjects/phillyledger/.env pytest tests/test_held_reports.py`,
with `DATADESK_HELD_PDFS` naming a folder that holds the 76 archived reports, and the pull
request quotes pytest's summary line, with both tests passed and none skipped.

## The release

The order is fixed, and each stop is the owner's.

1. He answered the four questions below on December 15, 2026. The build waits for his go.
2. The seven corrections carry his name and `read_on = 2026-12-15`, the day of his answer to
   the question that named the seven values, with the sheet of the seven that this Plan
   session sent him. He confirms or changes each on the edition's sheet at stop 4, before
   anything is published.
3. The pull request is built and verified: the gates, Codex's review, the fix round and the
   Fable read.
4. The Build session draws the edition's sheet with `datadesk readings` and sends it to him,
   since a reading is released only after his look at its sheet (decision 30). The sheet shows
   all 103 readings and 10 corrections of the edition, the 40 among them. With it he gets the
   crop of the row TOTAL ALL FUNDS that shape 3 names, and the two sums the City gets wrong.
5. It runs the dry run at the verified head, with a release id that no release holds, and
   shows him B12's lines. It tells him that 424 more rows of FY2008 Q2 change only their proof
   marks, which the diff does not count (fact 10).
6. It publishes only on his go typed in that session, with `--accept-diff` and the sha of the
   dry run's diff. Until then the 40 cells stay blank in `2026.12.14`.
7. It reads both buckets back, and records the release's id and date in `docs/progress.md`.
8. The landing is the owner's.

The sheet, the crop, the dry run, the publish and the read-back each read a bucket. Each runs
with `uv run --env-file /Users/nhand/DataProjects/phillyledger/.env`, which holds the four
`DATADESK_R2_*` variables and `DATADESK_R2_RELEASE_BUCKET`. No Textract variable is needed.

## The design

The pull request changes these, and each must be true of the code at its head:

- Section 16: a new row, decision 42, holds the four questions as he was asked them, what he
  was shown and his words, "Yes, all four", as "Questions for the owner" records them. What
  this plan and the build work out is marked as such.
- Section 16.4: clause 4 takes shape 1, and the opening paragraph says that decision 42
  changed the fourth limit he was shown. Clause 3 ends "so a `PASS` gives it `arithmetic`". It
  gains that a covered failure which also reads the cell gives `acknowledged`, since that proof
  wins over a `PASS` (section 8.3).
- The docstring of `check_all` in `core/checks/run.py` says "so no acknowledgment can carry a
  correction". It takes shape 1.
- Sections 3.2 and 9: the comment and the row of `unproven_correction`.
- Section 5.1's sentence on the old repo's seven records: FY2008 Q2's -9 now names two
  failures, and the District Attorney's +100 and the +10 name none because two corrected
  readings make those sums hold.
- Section 15, step 7: its check keeps its words, and one sentence follows the one decision 36
  added: "Decision 42 fills the 40 null readings of FY2008 Q2
  (`docs/plans/fy2008-q2-blank-cells.md`): ten of the 12 reproduce, and the other two, the
  District Attorney's and TOTAL ALL FUNDS' prior-year totals, were the old pipeline's misreads
  of a filled 5, which two corrected readings now read."
- Section 17.3: the line on FY2008 Q2 says what is left: no cell is blank, 103 cells are
  `reviewed` and 10 `corrected`, and six values rest on the other three reports of the year.
- `docs/evidence/coverage.tsv`: the lines of QPOS-Q16, QPOS-Q17 and QPOS-Q19.
- `docs/followups.md`: 87-5 and 88-4 (the 28 null rows), 88-2 (the seven "other digits"
  reasons), 93-7, 93-13 and 100-9 are settled for FY2008 Q2, and 90-1 and 93-6 by B10's crop
  test. 88-3 stands in part: 194 other cells of the table whose words hold a 5, a 6 or an 8
  are `direct` with no record, and a passing check reads each.
- `docs/progress.md`: the notes that count 40 null readings.

## Questions for the owner

Asked once, the real calls first. Each has this plan's recommendation.

1. **Who reads.** Route 1, recommended: he looks at the sheet before the release, as on
   December 12 and 14. The seven digit changes are corrections in his name, and the other 33
   are plain readings that he checks on the edition's sheet (decision 30). Hard rule 4, the
   closed lists and the release's marks all stay as they are. Route 2: publish before he looks,
   marked as awaiting review. That needs a new member of the closed list `Reading`, a new mark
   in the release, and a change to hard rule 4, since a value would publish that no person has
   read. It gains nothing, since every release already waits for his go.
2. **What counts as proof where no sum of the page settles a cell.** Six cells (fact 4). May a
   reading's reason name the other three reports of the same fiscal year, which print the same
   June 30, 2007 count? Recommended: yes. No code compares editions, and the manifest's note
   that "no check compares a value across editions" stays true. A test compares the four
   reports on the fixtures (B4), and the gate still holds each of the six to a passing sum of
   its own page. Without it, 34 cells publish and six stay blank: the Mayor's Office and
   Procurement `prior_general` and `prior_total`, and TOTAL ALL FUNDS `prior_general` and
   `prior_total`. The two column sums of those totals then stay unchecked.
3. **A corrected cell among the rows of a total the City adds up wrong.** On December 11 he was
   shown "The corrected value must make the page's sums hold, or the report is stopped." As
   built, that stops FY2008 Q2 once the cells are filled (fact 8). Recommended: shape 1. A
   corrected cell still needs a sum that holds with it, and may also be one of the rows of a
   total whose error is acknowledged as the City's. Without it, one cell of each total column
   must stay blank on purpose so that the two grand totals do not run, and 38 publish.
4. **The finish tests.** Step 7's check and the clauses R7 to R12 of
   `docs/plans/fy2008-q2-readings.md` pin counts that these 40 values change, each listed in
   "What this moves". Only he may change a check (hard rule 2). Recommended: yes to each line of
   that table.

**What he was asked.** On December 14, 2026 this Plan session sent him one message with two
images drawn at 300 dpi from the City's held files: a sheet of the seven cells whose value
changes a digit, each above the same cell of the September 2007 report where that report
prints it, with the sum that holds; and the Mayor's Office row of June 30, 2007 counts above
the same row of the September 2007 report. The message said "the page's own sums settle 34 of
the 40 cells, and the other three FY2008 reports settle the last 6. 33 come out exactly as the
scan read them. 7 change one digit, always a 5, 6 or 8", and "I recommend yes to each." Its
four questions, in its words:

1. "Who reads. You look at a sheet before the release, as on December 12 and 14. The 7 digit
   changes go in as corrections under your name, and the other 33 as plain readings you check
   on the report's sheet. The other choice is to publish before you look, marked "awaiting
   review". That needs a new mark in the release and a change to the rule that every published
   number is someone's reading of the page, and it gains nothing, since every release waits
   for your go anyway."
2. "Six cells that no sum of the page settles. Example (second image): Mayor's Office, June 30,
   2007 count. The scan reads 56 and 59, and the page's sums also allow 66 and 69, or 86 and
   89. The September 2007, March 2008 and June 2008 reports all print 56 and 59 for that same
   count. May a reading give those three reports as its reason? Without it, 6 cells stay
   blank: Mayor's Office, Procurement and TOTAL ALL FUNDS, two each."
3. "The City's own bad totals. With the cells filled, two grand totals of this report can be
   tested for the first time. Both are off, by 9 and by 4. These are the City's errors: the
   other three reports print the same 29,346 over rows that add to 29,355. On December 11 you
   were shown "The corrected value must make the page's sums hold, or the report is stopped."
   As built, that stops the whole report, because three corrected cells (two are yours from
   December 11) are among the 53 rows those totals add. My recommendation: a corrected cell
   still needs a sum that holds with it, and it may also be one of the rows of a total we have
   acknowledged as the City's error. Without it, two cells must stay blank on purpose so that
   those totals are not tested."
4. "Finish tests. Step 7's finish test says nine of the 12 known City errors show up and three
   in FY2008 Q2 are named as untestable. It becomes ten of 12, with the other two (635 and
   27,662) named as old misreads. The December 11 tests that count "40 blank, 3 corrected"
   take the new counts, 0 and 10. Only you may change a finish test."

It ended: "Do you approve all four as recommended, and do you read the seven cells on the
sheet as proposed (65, 535, 95, 156, 586, 5 and 27,652)?"

The session's closing message of December 14 repeated the four in short, with "recommend yes
to each" and "No correction is written in your name before your word":

1. "Who reads. You look at a sheet before the release. The 7 digit changes go in as corrections
   under your name, and the other 33 as plain readings."
2. "Six cells no sum settles. May a reading give the other three FY2008 reports as its reason?
   Without it 6 cells stay blank."
3. "The City's bad totals. May a corrected cell be one of the rows of a total we acknowledge as
   the City's error? Without it 2 cells stay blank on purpose."
4. "Finish tests. May step 7's finish test and the December 11 tests take the new counts (ten
   of 12 known errors, 0 blank and 10 corrected)?"

It also told him what Codex's review changed in question 3: "The first draft of the rule change
let a warning-level failure carry a correction. It now applies to blocking failures only, which
keeps question 3 true as I put it to you." It ended: "Do you approve all four as recommended,
and do you read the seven cells on the sheet as 65, 535, 95, 156, 586, 5 and 27,652?" The app
showed that question under the message as "Do you approve all four recommendations and read
the seven cells as proposed?", with the answers "Yes, all four" and "Not yet".

**His word.** December 15, 2026, in the Plan session: "Yes, all four". He said nothing else.

**Not his words.** He named no cell and no value. This plan takes his answer as his reading of
the seven cells as well, because the one question asked both and question 1 puts the seven in
his name. He looks at the edition's sheet before the release (the release, stop 4) and may
change any of them there. His answer is no go to build, to publish or to land, and each is
still his. The table of the 40, the counts and the rules of this plan are the plan's.

## Calls the owner may overturn

Each is the recommended choice, and a later release can replace it.

- Each of the 33 keeps a record, so its row is `reviewed`. 14 of them sit on words at or above
  the floor and would publish as `direct` with no record.
- A corrected cell that is a part of an acknowledged failing total has proof `acknowledged`, as
  every cell of those two columns has in FY2008 Q1, Q3 and Q4. Three corrected rows take it, two
  of them the rows of December 11 that R11 pinned as `arithmetic`.
- The acknowledgment keeps its id and its kind, `source_arithmetic`. Its reviewer is the
  Build session's, as `S7-G` is for the six files of step 7, and the owner sees the crop of the
  totals before the release.
- The six reasons name the other reports, and no column or note of the release says which
  values rest on them. The record that `review_id` names does.
- The words of the two notes that stay.
- That "Yes, all four" is his reading of the seven cells ("Questions for the owner").

## Risks to probe

- **The total of a failing sum.** Shape 1 reads `result.total` for a `BLOCK` `FAIL` and every
  operand for a `MISSING_TOTAL` and for a `WARN` `FAIL`. B1's tests hold each, and the test of
  the total fails if the rule drops the branch whole. Every failure of Table P-1 is `BLOCK`
  today, so the `WARN` test plants its severity.
- **The migrate test renders every file with one reviewer and one day.** `S7-G` and December
  11, 2026 (`test_acks_migrate.py`, lines 21 and 86). FY2008 Q2's file takes a new reviewer and
  day, so the test names them for that file.
- **The pinned shas.** A release row holds no reason and no `read_on`, so the Build's three
  shas should equal the scratch copy's. If they differ, the pull request says which field
  moved.
- **The crop file.** A crop line may name several columns of one row. A line keeps the columns
  whose resolved lines stay.
- **Sizes.** Shape 1 adds about three lines to `core/checks/run.py`. The pull request counts
  them and says so in `docs/progress.md`.

## Verification

Codex verifies and reviews the pull request in one pass with
`codex-review pr fy2008-q2-blank-cells main`. Its sandbox has no network, so B12 and the run of
`tests/test_held_reports.py` are proven by the Build session, which records each run in the
pull request. Codex also checks that `git diff --stat main -- packages/checkedtables
packages/datadesk/tests/fixtures` is empty.

## Codex review

Codex reviewed this plan at `b60ee2e` on December 14, 2026
(`.codex-review/fy2008-q2-blank-cells-plan-b60ee2eb.md`). It reproduced the 40 values in
memory, the 354 shared cells, the 279 results and four failures, the proof counts, the three
shas of the positions files, the 40 changed values and the 424 rows whose marks alone change,
and the unchanged files of the other 75 editions and of the Budget in Brief. It raised 11
findings. Each was confirmed by a run or by the quoted lines, and all 11 are kept.

| # | Finding | How it was confirmed | What changed |
| --- | --- | --- | --- |
| 1 | The held-report test fails even with all 76 PDFs | Codex's command at `ac6edfe`: `check_all` on the 76 parsed reports returns 95 editions, 19 of them `bib_obligation_history` with `not_parsed`. `tests/test_held_reports.py`, lines 102 to 109, requires each to be one of its reports with a passing gate | "The pull request" gives the test its change, to the editions of `qcmr_positions`, and requires both tests passed and none skipped |
| 2 | The records commit cannot pass its gates before the evidence commit | The scratch copy's suite: the two P1 tests fail until the resolved file loses its 31 lines (fact 16) | The evidence files and B10's pins go in the commit of the records. The docs are the last commit |
| 3 | The new acknowledgment lacks its review against the page | `CLAUDE.md`, lines 151 and 152, and design section 8.4: "A person reviews each proposal against the page before it becomes a file". `shell/cli.py`, line 444, draws a sheet from the readings alone, and 29,346 and 27,592 have no record | Shape 3 names the review, the crop and who is recorded. The owner gets the crop with the sheet |
| 4 | B2 could accept a reading on the wrong cell | The records file, lines 17 to 33: two readings of Atwater Kent Museum on page 39, each with `seen` "5", at two boxes. B2 as written held no box, row or column | B2 pins the box, the row key and the column of each of the 40 and requires the parsed cell to carry the id. B9 requires the same of the rows of both files |
| 5 | B10 could pass with a crop that misses its cell | `docs/followups.md`, 93-6: a line "passes with both at `1,1,5,5`". A run: all 64 crop lines of `main` hold their cell in both boxes, so the test can require it | B10's crop test requires both boxes to hold the cell and the records' turn, with a test of a moved crop |
| 6 | B1 had no corrected part of a failing sum that no `PASS` reads | A run on the scratch copy with shape 1: the planted case is `unproven_correction` for lack of a passing check (fact 15). Board of Pensions `prior_general` keeps a `PASS` with either planted null alone and has none with both | B1 gains that test, and names the two nulls |
| 7 | Shape 1 let an uncovered `WARN` failure carry a correction | Design section 8.4, rule 5: "A `WARN` failure with no claim is in no list", and `checks/acks.py`, lines 216 to 220. A run: with the two column failures set to `WARN`, the rule with the `BLOCK` condition gives the three findings again (fact 15) | Shape 1 holds the exception to a `BLOCK` failure, B1 gains the `WARN` test, and question 3's words to the owner stay true |
| 8 | B9 did not hold the `ack_ids` it publishes | `tests/test_positions_release_plan.py`, lines 420 to 433: `acked` is computed, and only `proof` and `check_ids` are asserted | B9 requires `row.ack_ids` and the acknowledgment's id on each of the 112 |
| 9 | Two more sentences become false | `core/checks/run.py`, line 103: "so no acknowledgment can carry a correction". Design section 16.4, clause 3: "so a `PASS` gives it `arithmetic`" | Both are under "The design", and the file list names the docstring of `check_all` |
| 10 | Two counts were wrong | The table: 15 words are at 95 or more, and one is the District Attorney's correction, so 14 of the 33. Codex's command gives 194 `direct` cells with a 5, a 6 or an 8, where follow-up 88-3's 213 counts words | "Calls the owner may overturn" says 14, and "The design" says 194 cells. Neither count was in the message to the owner |
| 11 | The release's runs did not name their settings | `CLAUDE.md`, the `readings` and `release` commands, and `shell/settings.py`, line 72 | "The release" names the environment file and its variables |
