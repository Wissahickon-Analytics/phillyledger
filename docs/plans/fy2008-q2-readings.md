# The owner's readings of FY2008 Q2, and the release of all 76 editions

This plan takes a Plan run and Codex's review of the plan (`docs/plans/README.md`, "Which track
a step runs on"). Its diff changes published values and the kit's public shape, so the light
track does not fit. Design section 15 has no entry for it, so the plan holds its own check
table. Its design changes are recorded in `docs/deviations/step-07.md`.

Release `2026.12.11` holds 75 of the 76 editions of Table P-1. FY2008 Q2, the QCMR for December
31, 2007 (`qcmr:2007-12-31:none`, sha256 `27abb152...`), is withheld by decision 5: four of its
sums fail, and they trace to three cells where the City's scan prints a filled glyph that
Textract read as a 6. The owner reads each as a 5. The reading rule of section 16.2 lets no
reading change a digit, so this plan adds one narrow kind of record for such a reading, gives
the three cells theirs, and releases the edition.

## The owner's decision

On December 11, 2026, after step 7's stack landed at `cd2c95b`, the owner asked the step 7 hub
"can we get the 2008 Q4 back in?". The hub took that to mean FY2008 Q2 and told him so.

**What he was shown.** Eight sheets the hub drew from the City's held file, pages 39 and 40 at
300 dpi, of 43 cells: the 40 with a null reading and the three behind the four blocking
failures. Each entry shows the crop, what the scan read, the digits the blot allows, a proposed
value and the evidence for it. Sheet 1 was sent again with the message he answered, with entries
1 to 3 named as the three cells. That message said the edition passes its checks in a trial
with the three cells left blank, and gave this table:

| Cell | Scan reads | The page's sums give |
|---|---|---|
| City Planning Commission, adopted budget, total | 63 | 49 + 4 = 53 |
| Mayor's Office, December 2007 actual, total | 67 | 54 + 3 = 57 |
| Human Services, December 2007 actual, General Fund | 1,766 | 1,797 - 41 = 1,756 |

It also said: "For the first one, the reports before and after (FY2008 Q1 and Q3) also print
53", "The build agent looked at these three crops and wrote that they print 63, 67 and 1,766,
as the scan read", and "Today's rule lets no reading change a digit the scan read, so filling
any of the 43 blanks from a sum or from another report needs a new rule."

**The question and his words.** Asked "Should the three cells (63, 67 and 1,766) publish blank
so that FY2008 Q2 can be released?", he answered: "why would they publish blank? can we publish
the correct values? I confirm they should be fives not sixes. can we acknowledge and release?"

**The second message.** The hub answered that the correct values can publish, that it needs the
reading rule changed, and that an acknowledgment is the wrong record, since it would publish
the sixes and call the failures the City's arithmetic. It proposed "A new kind of record for
your own reading of a blotted digit, kept narrow":

- "It applies only to a scanned page, never to a PDF with real text."
- "It may only swap digits that ink fill makes look alike, such as 5 and 6."
- "It carries your name, the date, the page and the reason."
- "The corrected value must make the page's sums hold, or the report is stopped."
- "The release marks the cell as your reading, with what the scan read beside it."

It said "FY2008 Q2 would publish with the three cells corrected and 40 cells still blank", and
asked "Should I write the plan for this now, covering the three cells you confirmed?" He
answered "Yes, plan it".

Four readings are the hub's and not his words:

- that he reads the three cells as 53, 57 and 1,756;
- that "acknowledge" is his own confirmation of the digits, and not an acknowledgment record of
  section 8.4;
- that the five limits he was shown stand as the outline of the rule, whose exact form is
  "The rule" below;
- that he said nothing of the other 40 cells, which keep their null readings.

This pull request records the decision as decision 36 of design section 16, in these words and
with the readings marked as the hub's.

## What a run found

Every count comes from runs of this Plan session at `main` `cd2c95b`, on a copy of the tree in
a scratch folder, with the warm word cache of step 7. The sketch let `digits_kept` take a 5, a 6
and an 8 as one glyph and gave the three cells the readings 53, 57 and 1,756. It was then
deleted. The build does not change `digits_kept`.

1. **Today the edition blocks on four sums.** `datadesk check` passes 75 gates. FY2008 Q2 gives
   "results 278, failures 5, covered 1". The four open failures are `fund_split_actual` of Human
   Services (-10, page 39, operands 1797, 1766, 41) and of the Mayor's Office (+10, page 40, 67,
   54, 3), `fund_split_adopted` of City Planning Commission (+10, page 39, 63, 49, 4) and
   `variance` of the Mayor's Office (+10, page 40, 10, 67, 67).
2. **The three words.** City Planning Commission `adopted_total` is the word `63` on page 39,
   box `[499.72, 231.36, 508.07, 237.54]`, confidence 77.3, and has the confirming reading
   `qcmr_2007_12_31_city_planning_commission_adopted_total`. Human Services `actual_general` is
   `1,766` on page 39, box `[542.25, 402.24, 561.51, 409.85]`, confidence 97.1. The Mayor's
   Office `actual_total` is the second `67` of its line on page 40, box
   `[660.08, 146.71, 668.79, 153.32]`, confidence 96.8. The last two are above the floor and
   have no record.
3. **With the three readings, all 76 gates pass.** FY2008 Q2 gives "results 278, failures 1,
   covered 1", and the one failure is TOTAL ALL FUNDS -4, which its acknowledgment covers.
4. **The release adds 600 rows and changes no other.** A dry run of `datadesk release
   2026.12.12` on top of `2026.12.11`, which reads the two buckets and writes nothing, gave "76
   editions, 46396 rows, 6 checks" and a diff of "added 600, removed 0, value changed 0, entity
   changed 0, key changed 0".
5. **Set back, the rows files are release `2026.12.11` byte for byte.** With the 600 rows of
   FY2008 Q2 taken out, `encode_parquet` and `encode_csv` of the other 45,796 give the two rows
   files of `PINNED_76_DATA_FILES`, by sha.
6. **What the 600 rows hold.** 40 have no value, the null readings. Of the 560 with a value,
   446 are `ocr_arithmetic` and 69 `arithmetic`, each in a passing check, 3 are `acknowledged`
   and 42 are `unchecked`. The three corrected cells are among the 69, each in a passing check:
   `fund_split_adopted`, `fund_split_actual`, and `fund_split_actual` with `variance`.
7. **Twelve tests pin the edition as withheld.** `uv run pytest` on the sketch gave 17 failed,
   1,893 passed and 18 skipped. Five of the 17 are kit tests that failed only because the
   sketch changed `digits_kept`. The other twelve are in "The pull request" below.
8. **The trial he did not take.** With null readings on the three cells in place of values, all
   76 gates also pass, with 43 cells of the edition blank.

## The rule

A correction is the reading of a named person who looked at the page, of a cell on a scan whose
ink fill makes two digits look alike. It is a record of its own, never a field or a flag on a
`ReviewedReading`, so a plain reading still cannot change a digit.

**Shape 1, the record** (`checkedtables/records.py`):

```python
@dataclass(frozen=True, slots=True)
class CorrectedReading:
    id: str            # never blank: a corrected Amount names it
    doc_sha256: Sha256
    page: int
    box: Box           # where the reader looked
    seen: str          # what OCR returns inside the box, joined: "63"
    reading: str       # what the reader reads on the rendered page: "53". Never null
    reason: str        # never blank
    read_by: str       # never blank: the person who read the page
    read_on: date

type CellReading = ReviewedReading | CorrectedReading
```

It has no `source` field: a correction reads OCR words and no other. `CellRecords.readings`
holds `CellReading`s, and an id that two records share is refused as today.

**Shape 2, the test of the two texts** (`checkedtables/lex.py`):

```python
LOOK_ALIKE_DIGITS: Final = ("5", "6", "8")
def digits_corrected(seen: str, reading: str) -> bool: ...
def correction_ok(seen: str, reading: str) -> bool: ...
```

`digits_corrected` holds when the digit glyphs of `seen`, read as clause 1 of section 16.2
reads them, are as many as the digits of `reading`, each place holds the same digit or two of
`LOOK_ALIKE_DIGITS`, and at least one place differs. A font code or a decimal digit that is not
ASCII fails, as in `digits_kept`. `correction_ok` holds when `reading` reads as one signed
number, `digits_corrected` holds, and clauses 2 to 5 of section 16.2 hold. So `63` to `53` and
`1,766` to `1,756` pass. `63` to `43`, `63` to `63`, `63` to `530`, `6.3` to `53` and `(63)` to
`53` fail. `transliteration_ok` and `digits_kept` do not change.

**Shape 3, applying it.** `reading_for` and `apply_reading` keep their names and their four
parameters, and take a `CellReading` where they took a `ReviewedReading`. Each handles the two
members by a `match` that ends in `assert_never`. For a `CorrectedReading`:

1. It is a candidate for a cell only when the page's source is `SourceKind.OCR`, by the same box
   test as a reading. A reading and a correction on one cell are `duplicate_reading`.
2. Only an `Amount` or an `Unreadable` takes it, else `reading_refused`.
3. Its box holds each of the cell's words and the cell's text equals `seen`, else
   `stale_reading`. A source that is not OCR is `stale_reading` too.
4. `correction_ok(kept, reading)` holds, where `kept` is the text less its mark words, else
   `reading_refused`.
5. It gives `Amount(number, cell.text, cell.words, SourceKind.OCR, Reading.CORRECTED, id,
   marks)`.

`Reading` gains `CORRECTED = "corrected"`, and an `Amount` names a `review_id` exactly when its
reading is not `DIRECT`. The check engine's evidence of a corrected cell is that of a reviewed
one, so `proof_of` gives it `arithmetic` in a `PASS`.

**Shape 4, the sums.** `check_all` gives an edition BLOCK `unproven_correction`, on the cell's
page and naming the record, for each corrected `Amount` that no `PASS` of its report reads, or
that a `FAIL` reads, covered or not. The rule reads the check report alone and no gate, so an
acknowledgment cannot carry a correction.

**Shape 5, the records file** (`datadesk`). A records file takes `[[correction]]` with `id`,
`doc_sha256`, `page`, `box`, `seen`, `reading`, `reason`, `read_by` and `read_on`, a TOML date.
The loader's model is strict and forbids other keys, and refuses a correction whose two texts
fail `digits_corrected` as `records_bad_value`, as it refuses a reading that fails
`digits_kept`. `RecordsFile.readings` and `EditionRecords.readings` hold `CellReading`s, so
`records_for`, `unused_records`, `parse_context` and `verify_cell_provenance` carry a correction
as they carry a reading. A correction no cell takes is BLOCK `unused_record`.

**Shape 6, the release.** A corrected cell's row has the reading's number as `value`, the words
read as `printed`, `reading` `corrected`, the record's id as `review_id` and its proof. No
column is added, so `ROW_SCHEMA` and every pinned file of the 20 newer editions stand. The
manifest's notes gain a third count beside the blank and the null rows: "Rows whose value a
named reader read on the page, where the scan's words hold a look-alike digit, so printed holds
those words, reading is corrected and review_id names the record".

**Shape 7, the sheet.** `datadesk readings` draws a correction on its edition's sheet as it
draws a reading, and its caption gives `seen`, `reading`, `read_by` and `read_on`.

**Shape 8, the three records.** `qcmr_2007_12_31.toml` gains three corrections with the boxes of
fact 2, `read_by = "owner"` and `read_on = 2026-12-11`. City Planning Commission's confirming
reading goes, and its correction takes its id. Each `reason` names the filled glyph, his words
"I confirm they should be fives not sixes", and the sum that then holds, with the operands as
the page's words give them. The file then holds 110 readings, 40 of them null, and 3
corrections.

## The check

Each test is written first and fails at `cd2c95b`, unless its row says it must pass unchanged.

| Clause | What it says | The test that proves it |
| --- | --- | --- |
| R1 | A plain reading still cannot change a digit. | `test_transliteration_refuses_a_digit_swap`, `test_the_reading_rule_gives_each_result_of_section_16_2` and `test_confusable_glyphs_are_pinned` in `packages/checkedtables/tests/test_lex.py`, and `test_a_reading_cannot_change_a_digit` in `test_records.py`, pass with no edit. `test_a_reading_that_swaps_a_look_alike_digit_is_refused_at_load` in `packages/datadesk/tests/shell/test_load_records.py`: a `[[reading]]` of `63` as `53` is `records_bad_value`. |
| R2 | A correction changes only look-alike digits, and at least one. | In `test_lex.py`: `test_the_look_alike_digits_are_pinned` requires `("5", "6", "8")`. `test_a_correction_gives_each_result_of_its_rule` holds the passes and the failures of shape 2 as a table. `test_a_correction_differs_only_where_both_digits_look_alike`, a Hypothesis test, holds for every pair `correction_ok` passes that the two digit strings are as long, differ in a place, and differ only where both digits are look-alikes. |
| R3 | A correction applies on an OCR page alone, to the cell its box holds, and names its reader. | In `test_records.py`: `test_a_correction_gives_a_corrected_amount_that_names_it` (`Reading.CORRECTED`, the id, the cell's text and words kept), `test_a_correction_on_a_text_layer_is_no_candidate_and_is_stale_when_applied`, `test_a_correction_whose_box_or_seen_is_off_is_stale`, `test_a_correction_that_changes_another_digit_is_refused`, `test_a_reading_and_a_correction_on_one_cell_are_duplicates`, and `test_a_correction_needs_an_id_a_reason_and_a_reader`. `test_cells.py` holds that an `Amount` names a review exactly when its reading is not direct. |
| R4 | The kit's shape is pinned with the new names. | `FIELD_SNAPSHOT` in `packages/checkedtables/tests/test_library_shape.py` gains `CorrectedReading`, and `test_closed_lists_are_pinned` gains `Reading` with its three members. `test_no_bool_parameters_and_at_most_four` passes with no edit. |
| R5 | The loader reads a correction and refuses a bad one. | In `test_load_records.py`: `test_a_correction_loads_with_its_reader_and_date`, `test_a_correction_that_keeps_every_digit_or_changes_another_is_refused`, `test_a_correction_with_an_unknown_or_a_missing_field_is_refused`, and `test_a_correction_shares_no_id_with_a_reading`. |
| R6 | A correction no cell takes, or one the records lose, stops its edition. | In `packages/datadesk/tests/core/`: `test_an_unused_correction_is_an_unused_record` and `test_a_corrected_cell_whose_record_is_gone_is_a_provenance_mismatch`. |
| R7 | A corrected cell must be read by a passing check and by no failing one. | In `tests/test_positions_checks.py`, on FY2008 Q2 with planted records: `test_a_correction_that_no_passing_check_reads_stops_its_edition` (a correction of a cell whose only sum holds a null reading gives `unproven_correction` and a blocked gate), `test_a_correction_in_a_failing_sum_stops_its_edition_though_an_acknowledgment_covers_it`, and `test_the_three_corrections_of_fy2008_q2_are_each_read_by_a_passing_check`. |
| R8 | The three cells are the owner's, and nothing else of the file changed. | `test_the_corrections_of_fy2008_q2_are_the_owner_s_three` in `tests/test_positions_checks.py`: the records hold exactly three corrections, of this edition, with the ids, pages, boxes, `seen` and `reading` of fact 2 and shape 8, `read_by` `owner` and `read_on` December 11, 2026. `test_every_record_of_the_scans_is_used_and_the_gates_of_twenty_five_scans_pass` counts 415 readings and 3 corrections where it counted 416 readings, and its name and its claim become all 26 scans. |
| R9 | The four sums hold, and FY2008 Q2 passes its gate. | `test_fy2008_q2_passes_its_gate_with_its_four_sums_held` in `tests/test_positions_checks.py` replaces `test_fy2008_q2_is_withheld_with_its_open_failures_each_pinned`. It requires a `PASS` of the four instances of fact 1 with the operands (1797, 1756, 41), (57, 54, 3), (53, 49, 4) and (10, 67, 57), one failure in all, and that one covered by `qcmr-positions-fy2008-q2-total-all-funds`. `test_the_gate_of_fy2008_q2_stops_no_other_edition` becomes a test that all 76 gates pass. |
| R10 | All 76 editions release, and the other 75 are as published. | In `tests/test_positions_release_plan.py`: `test_the_plan_releases_all_76_editions` (76 editions, 46,396 rows, no `BlockedEdition`), `test_the_plan_less_fy2008_q2_is_release_2026_12_11` (fact 5, against the two rows-file shas that `PINNED_76_DATA_FILES` holds at `cd2c95b`, kept under the name `RELEASE_2026_12_11`), and `test_the_plan_of_the_76_tables_gives_the_pinned_data_files` with new shas. `left_out` and its two tests expect the one edition they leave out. |
| R11 | The release marks each kind of row of FY2008 Q2. | In `tests/test_positions_release_plan.py`: `test_the_rows_of_fy2008_q2_are_600_with_40_null_and_3_corrected` (each corrected row has the value 53, 57 or 1,756, `printed` 63, 67 or 1,766, `reading` `corrected`, its record's id and proof `arithmetic`, and each null row no value, its words and `unchecked`), `test_the_notes_count_the_blank_the_null_and_the_corrected_rows` (12, 40 and 3), and a round trip of a corrected row through the Parquet and the CSV codec in `tests/test_positions_release.py`. |
| R12 | Each of the three differs from the old release by a named line with a crop. | `docs/evidence/resolved/qcmr_positions.tsv` gains three lines of a new kind, `corrected`, with `read_by` `owner 2026-12-11`, and `docs/evidence/crops/qcmr_positions_resolved.tsv` a crop for each. `KINDS` and `NEEDED` gain the kind. `test_each_resolved_line_prints_what_its_kind_claims` requires of a `corrected` line that `prints` holds a class such as `[56]` and can spell both the old text and the new value. The two P1 tests of `tests/test_positions_names.py` compare 34,740 parsed and 34,692 released cells, with 96 pairs resolved. |
| R13 | The sheet shows a correction. | `test_the_sheet_draws_a_correction_with_its_reader` in `packages/datadesk/tests/shell/test_readings_command.py`. |
| R14 | Each sentence of the design, the docstrings and the rules that this changes is true. | The sentences are listed under "The design". Codex reads each against the code. |

R15 is the one clause the pull request cannot prove before the owner's go.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| R15 | The new release holds the pinned files and follows `2026.12.11`. | The plan the `--publish` run printed names `previous 2026.12.11`, 76 editions, 46,396 rows, the three shas of `PINNED_76_DATA_FILES` and a diff that adds 600 rows and removes or changes none. The run ends with `released <id>: the pointer names it`, and a read of both buckets finds the five files. The pull request quotes the outputs, as pull request 91 did. |

## The pull request

One pull request, `fy2008-q2-readings/a-corrections`, on `main`:
`feat(datadesk): publish the owner's readings of three FY2008 Q2 cells`. One Build session on
Opus builds it, tests first, and Codex verifies and reviews it with
`codex-review pr fy2008-q2-readings main`. Its commits go in this order, each with the gates
passing: the kit (shapes 1 to 3), the records file and the gate (shapes 4, 5 and 7), then the
three records with every pin they move (shapes 6 and 8).

Files it may touch:

- `packages/checkedtables/src/checkedtables/`: `lex.py`, `records.py`, `cells.py`,
  `assemble.py`, `checks/engine.py`, and their tests with `test_library_shape.py`.
- `packages/datadesk/src/datadesk/`: `shell/loaders/records.py`, `core/records.py`,
  `core/parse_plan.py`, `core/checks/run.py`, `core/release/provenance.py`,
  `core/release/proof.py`, `core/release/rows.py`, `core/release/encode.py`,
  `core/release/plan.py`, `shell/report.py`, `shell/cli.py`, and their tests.
- Data: `data/records/qcmr/qcmr_2007_12_31.toml` and `data/catalog.toml`, whose note on FY2008
  Q2 changes from why it is withheld to what its rows hold.
- The twelve tests of fact 7: in `tests/test_positions_checks.py`, the three that R8 and R9
  name; in `tests/test_positions_names.py`, the two P1 tests; in
  `tests/test_positions_release_plan.py`, `test_the_plan_releases_every_edition_but_fy2008_q2`,
  `test_the_note_on_fy2008_q2_counts_its_cells_with_no_value_and_its_open_failures`,
  `test_no_null_reading_reaches_a_file_of_the_plan_of_the_76_tables`,
  `test_no_file_of_the_plan_of_the_76_tables_holds_a_withheld_cell_or_a_row_of_fy2008_q2`,
  `test_the_plan_of_the_76_tables_gives_the_pinned_data_files`, and the two that use `left_out`.
  Each keeps what it proves of the other editions and of the withheld cells of decision 32.
- Also `tests/test_catalog_data.py`, `tests/test_evidence.py` and `tests/test_held_reports.py`.
  The last reads the bucket, so the owner of the pull request runs it with `.env` and records
  the run.
- Docs: `docs/design.md`, `docs/deviations/step-07.md`, `docs/progress.md`,
  `docs/followups.md`, `docs/evidence/resolved/qcmr_positions.tsv`,
  `docs/evidence/crops/qcmr_positions_resolved.tsv`, `docs/evidence/coverage.tsv` and
  `docs/evidence/dossiers/QPOS.md`.

No word fixture changes and none is regenerated. Nothing under `../gov-budget-data` is touched.

## The release

After the pull request is verified, the Build session draws the edition's sheet with `datadesk
readings` and sends it to the owner, since a reading is released only after his look at its
sheet (decision 30). It then runs the dry run with the id of the day, shows him R15's lines,
and publishes only on his go typed in that session, with the diff's sha if the command asks for
one. It reads both buckets back and records the release in `docs/progress.md` in a commit that
changes only Markdown, as S7-I did. The landing is the owner's.

## The design

The pull request changes these, and each must be true of the code at its head:

- Section 16: decision 36's row gains what the build worked out, marked as such. A new section
  16.4, "The corrected reading (decision 36)", holds shapes 2 to 4 as rules, and says that
  clause 1 of section 16.2 stands for every `ReviewedReading`.
- Sections 2.1 and 3.1: `CorrectedReading`, `CellReading`, `Reading.CORRECTED`, the `Amount`
  rule, `LOOK_ALIKE_DIGITS`, `digits_corrected`, `correction_ok`, and the two functions' types.
- Sections 2.2 and 3.2: the `[[correction]]` array, `unproven_correction`, the release row of a
  corrected cell, and the third note.
- Section 4.5: the sentence that a note says why FY2008 Q2 is withheld goes.
- Section 8.3: `arithmetic` covers a corrected value, and the resolved file's kinds gain
  `corrected`.
- Section 9: a row for `unproven_correction`.
- Section 12: the estimates of `lex.py` and `records.py`, which stand at 251 against 230 and at
  140 against 140 today.
- Section 15, step 7: its check keeps its words, and one sentence follows it: "Decision 36
  ended the withholding on December 11, 2026: `docs/plans/fy2008-q2-readings.md` gives FY2008
  Q2 three corrected readings, and all 76 editions release." Question 1 asks the owner for it.
- Section 17.3: the line on FY2008 Q2 says what is left, the 40 null readings.
- `docs/followups.md`: 88-1 is settled by the correction of City Planning Commission's cell,
  and 89-12 by the new row. 88-2 and 88-3 stand.

## Questions for the owner

1. **Step 7's check.** Its sentence says FY2008 Q2 "is withheld with its open failures, each
   pinned by a test, until the owner reviews it (decision 5)". This plan replaces that test with
   R9's and adds the sentence above to section 15. Only he may change a check (hard rule 2).
   The hub reads his "can we acknowledge and release?" and "Yes, plan it" as covering it, and
   asks him to say so with the go.
2. **Which digits look alike.** He was shown "such as 5 and 6". The plan pins 5, 6 and 8. The
   null records of this scan say "Ink fills the 5s, 6s and 8s", and of the ten cells on the
   hub's sheets whose proposed value changes a digit, nine take a 5 for a 6 and one, Public
   Property's 158, a 6 for an 8. The other choice is 5 and 6 alone. It covers every correction
   of every later scan, so it is asked once.

## Calls the owner may overturn

Each is the recommended choice, and a later release can replace it.

- The release marks a corrected cell by `reading` `corrected`. The reader's name and the date
  stay in the record that `review_id` names, and no release file holds them.
- A corrected cell in a passing sum has proof `arithmetic`, as a reviewed one has.
- `read_by` is `owner`, as the evidence files write "owner 2026-12-11".
- The wording of the third note and of the catalog's note on FY2008 Q2.
- FY2008 Q2 publishes 42 values that no passing check reads, as `unchecked`, since each of
  their sums has a cell with no value (fact 6). It publishes 446 values as Textract read them
  with a tied sum, though the scan fills its 5s, 6s and 8s (follow-up 88-3).

## Risks to probe

- **The check stage reads each reading again.** `verify_cell_provenance` looks a cell's reading
  up by `review_id` and applies it. A correction it is not given is `provenance_mismatch`
  (`core/release/provenance.py`, lines 88 to 97). R6 pins it.
- **Shape 4 needs no gate.** `proof_of` reads `Gate.covered`, and the new finding is part of
  the gate. The rule is stated on the report alone so the two do not wait on each other.
- **The codecs read one form of each field.** `decode_csv` and `decode_parquet` must read
  `corrected`, and `RELEASE_2026_12_02` and `PINNED_DATA_FILES` of the 20 editions must not
  move. If the canary's golden manifest moves, the diff says why.
- **A correction above the floor.** Two of the three words are above the floor of 95 and lex as
  an `Amount`. The third is under it and `Unreadable` until its record applies. R3 covers both.
- **The loader's date.** `read_on` is a TOML date, as `reviewed_on` of an acknowledgment is
  (`shell/loaders/acks.py`).
- **Sizes.** `core/checks/run.py` stands at 202 against 150 and `core/release/plan.py` at 299
  against 210. The pull request counts what it adds and says so in `docs/progress.md`.

## Verification

Codex verifies and reviews the pull request in one pass with
`codex-review pr fy2008-q2-readings main`. Its sandbox has no network, so R15 and the run of
`tests/test_held_reports.py` are proven by the Build session, which records each run in the
pull request.
