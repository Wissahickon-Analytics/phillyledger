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
def correction_ok(seen: str, reading: str) -> bool: ...
```

`correction_ok` holds when each text reads as one signed number through the reader of
`lex_cell`, the two numbers have the same sign, the same exponent and as many digits, each
place holds the same digit or two of `LOOK_ALIKE_DIGITS`, and at least one place differs. So a
correction changes look-alike digits and nothing else: it adds no point and no sign, which
clauses 4 and 5 of section 16.2 let a plain reading add. `63` to `53`, `1,766` to `1,756` and
`(6.3)` to `(5.3)` pass. `63` to `43`, `63` to `63`, `63` to `530`, `63` to `5.3`, `63` to
`-53`, `(63)` to `53` and `6B` to `58` fail, the last because `6B` reads as no number.
`transliteration_ok` and `digits_kept` do not change.

**Shape 3, applying it.** `reading_for` and `apply_reading` keep their names and their four
parameters, and take a `CellReading` where they took a `ReviewedReading`. Each handles the two
members by a `match` that ends in `assert_never`. For a `CorrectedReading`:

1. It is a candidate for a cell only when the page's source is `SourceKind.OCR`, by the same box
   test as a reading. A reading and a correction on one cell are `duplicate_reading`.
2. Only an `Amount` takes it, else `reading_refused`. An OCR word under the confidence floor
   still lexes as an `Amount`, and `assemble` applies an accepted record before the floor.
3. Its box holds each of the cell's words and the cell's text equals `seen`, else
   `stale_reading`. A source that is not OCR is `stale_reading` too.
4. `correction_ok(kept, reading)` holds, where `kept` is the text less its mark words, else
   `reading_refused`.
5. It gives `Amount(number, cell.text, cell.words, SourceKind.OCR, Reading.CORRECTED, id,
   marks)`.

`Reading` gains `CORRECTED = "corrected"`, and an `Amount` names a `review_id` exactly when its
reading is not `DIRECT`. An operand of a corrected cell has `Evidence.REVIEWED`, so `proof_of`
gives the cell `arithmetic` in a `PASS`.

**Shape 4, the sums.** `check_all` lists the corrected `Amount`s of the edition's parsed
tables, and looks each up in the results of the edition's report by table, row and column. It
gives BLOCK `unproven_correction`, on the cell's page and naming the record's id, for each one
that no `PASS` reads, or that a result of `report.failures()` reads, a `FAIL` or a
`MISSING_TOTAL`. It does so before any acknowledgment is matched, so an acknowledgment cannot
carry a correction. An `Operand` holds no reading kind and no record id, so the report alone
cannot find a corrected cell, and a reviewed `Amount` that no `PASS` reads is not one.

**Shape 5, the records file** (`datadesk`). A records file takes `[[correction]]` with `id`,
`doc_sha256`, `page`, `box`, `seen`, `reading`, `reason`, `read_by` and `read_on`, a TOML date.
The loader's model is strict and forbids other keys, and refuses a correction whose two texts
fail `correction_ok` as `records_bad_value`, as it refuses a reading that fails `digits_kept`. `RecordsFile.readings` and `EditionRecords.readings` hold `CellReading`s, so
`records_for`, `unused_records`, `parse_context` and `verify_cell_provenance` carry a correction
as they carry a reading. A correction no cell takes is BLOCK `unused_record`.

**Shape 6, the release.** A corrected cell's row has the reading's number as `value`, the words
read as `printed`, `reading` `corrected`, the record's id as `review_id` and its proof. No
column is added, so `ROW_SCHEMA` and every pinned file of the 20 newer editions stand. The
manifest's notes gain a third count beside the blank and the null rows: "Rows whose value a
named reader read on the page, where the scan's words hold a look-alike digit, so printed holds
those words, reading is corrected and review_id names the record". The null rows' note is
published for the first time, and its words are false of 33 of the 40 records, whose reasons
say "The crop cannot be read with confidence". It becomes: "Rows with no value, since a
reviewer could not read the cell on the page with confidence, so printed holds the words read
and review_id names the reading".

**Shape 7, the sheet.** `datadesk readings` draws a correction on its edition's sheet as it
draws a reading, and its caption gives `seen`, `reading`, `read_by` and `read_on`.

**Shape 8, the three records.** `qcmr_2007_12_31.toml` gains three corrections at its end, with
the boxes of fact 2, `read_by = "owner"` and `read_on = 2026-12-11`:
`qcmr_2007_12_31_city_planning_commission_adopted_total`,
`qcmr_2007_12_31_human_services_actual_general` and
`qcmr_2007_12_31_mayors_office_actual_total`. City Planning Commission's confirming reading
goes, and its correction takes its id. Each `reason` names the filled glyph, his words "I
confirm they should be fives not sixes", and the sum that then holds, with the operands as the
page's words give them. The file then holds 110 readings, 40 of them null, and 3 corrections.
No other line of it changes: less the three corrections, its text has the sha256
`52a3e25ff0b4b8b38af1ad464caeb1eada19b6d0ba81e6016dc0d677bdb3d086`, that of the file at
`cd2c95b` less the ten lines of that confirming reading.

**Shape 9, the catalog's note.** The note of `qcmr_positions` in `catalog.toml` that says why
FY2008 Q2 is withheld goes, and no note takes its place: the counts of shape 6 say what the
rows hold. The canary's catalog keeps the full catalog's notes, so
`tests/golden/canary_manifest.json` loses that one note and changes nowhere else.

## The check

Each test is written first and fails at `cd2c95b`, unless its row says it must pass unchanged.

| Clause | What it says | The test that proves it |
| --- | --- | --- |
| R1 | A plain reading still cannot change a digit. | `test_transliteration_refuses_a_digit_swap`, `test_the_reading_rule_gives_each_result_of_section_16_2` and `test_confusable_glyphs_are_pinned` in `packages/checkedtables/tests/test_lex.py`, and `test_a_reading_cannot_change_a_digit` in `test_records.py`, pass with no edit. `test_a_reading_that_swaps_a_look_alike_digit_is_refused_at_load` in `packages/datadesk/tests/shell/test_load_records.py`: a `[[reading]]` of `63` as `53` is `records_bad_value`. |
| R2 | A correction changes look-alike digits and nothing else. | In `packages/checkedtables/tests/test_lex.py`: `test_the_look_alike_digits_are_pinned` requires `("5", "6", "8")`. `test_a_correction_gives_each_result_of_its_rule` holds the passes and the failures of shape 2 as a table, with `63` to `-53` and `63` to `5.3` among the failures. `test_a_correction_keeps_the_sign_the_point_and_every_other_digit`, a Hypothesis test, holds for every pair `correction_ok` passes that the two numbers have one sign, one exponent and as many digits, differ in a place, and differ only where both digits are look-alikes. |
| R3 | A correction applies on an OCR page alone, to the `Amount` its box holds, and names its reader. | In `packages/checkedtables/tests/test_records.py`: `test_a_correction_gives_a_corrected_amount_that_names_it` (`Reading.CORRECTED`, the id, the cell's text and words kept), once on a word above the floor and once on one under it, `test_a_correction_of_an_unreadable_cell_is_refused` (the word `6B`), `test_a_correction_on_a_text_layer_is_no_candidate_and_is_stale_when_applied`, `test_a_correction_whose_box_or_seen_is_off_is_stale`, `test_a_correction_that_changes_another_digit_is_refused`, `test_a_reading_and_a_correction_on_one_cell_are_duplicates`, and `test_a_correction_needs_an_id_a_reason_and_a_reader`. `test_a_correction_in_a_count_column_is_applied` in `test_assemble.py` holds that the count-column rule lets it through. `test_cells.py` holds that an `Amount` names a review exactly when its reading is not direct, and `test_check_engine.py` that an operand of a corrected cell has `Evidence.REVIEWED`. |
| R4 | The kit's shape is pinned with the new names. | `FIELD_SNAPSHOT` in `packages/checkedtables/tests/test_library_shape.py` gains `CorrectedReading`, and `test_closed_lists_are_pinned` gains `Reading` with its three members. `test_no_bool_parameters_and_at_most_four` passes with no edit. |
| R5 | The loader reads a correction and refuses a bad one. | In `packages/datadesk/tests/shell/test_load_records.py`: `test_a_correction_loads_with_its_reader_and_date`, `test_a_correction_that_keeps_every_digit_or_changes_another_or_adds_a_sign_is_refused`, `test_a_correction_with_an_unknown_or_a_missing_field_is_refused`, and `test_a_correction_shares_no_id_with_a_reading`. |
| R6 | A correction no cell takes, or one the records lose, stops its edition. | In `packages/datadesk/tests/core/`: `test_an_unused_correction_is_an_unused_record` and `test_a_corrected_cell_whose_record_is_gone_is_a_provenance_mismatch`. |
| R7 | A corrected cell must be read by a passing check and by no failing one. | In `tests/test_positions_checks.py`, on FY2008 Q2 with planted records: `test_a_correction_that_no_result_reads_stops_its_edition` and `test_a_correction_that_no_passing_check_reads_stops_its_edition` (a cell whose only sum holds a null reading), each with `unproven_correction`, the record's id, its page and a blocked gate. `test_a_correction_in_a_pass_and_in_a_covered_fail_stops_its_edition` and `test_a_correction_in_a_pass_and_in_a_covered_missing_total_stops_its_edition`. `test_a_reviewed_amount_that_no_passing_check_reads_stops_nothing`, on Board of Pensions `prior_general`. `test_the_three_corrections_of_fy2008_q2_are_each_read_by_a_passing_check_and_by_no_failure`. |
| R8 | The three cells are the owner's, and no other line of the file changed. | In `tests/test_positions_checks.py`: `test_the_corrections_of_fy2008_q2_are_the_owner_s_three` requires exactly three corrections in the records, of this edition, with the ids of shape 8, the pages, boxes and `seen` of fact 2, the readings 53, 57 and 1,756, `read_by` `owner`, `read_on` December 11, 2026, and in each reason his words and the sum of its row. `test_the_rest_of_the_records_file_of_fy2008_q2_is_as_it_was` requires the sha256 of shape 8 of the file's text less its three corrections. `test_every_record_of_the_scans_is_used_and_the_gates_of_twenty_five_scans_pass` counts 415 readings and 3 corrections where it counted 416 readings, and its name and its claim become all 26 scans. |
| R9 | The four sums hold, and FY2008 Q2 passes its gate. | `test_fy2008_q2_passes_its_gate_with_its_four_sums_held` in `tests/test_positions_checks.py` replaces `test_fy2008_q2_is_withheld_with_its_open_failures_each_pinned`. It requires a `PASS` of the four instances of fact 1 with the operands (1797, 1756, 41), (57, 54, 3), (53, 49, 4) and (10, 67, 57), one failure in all, and that one covered by `qcmr-positions-fy2008-q2-total-all-funds`. `test_the_gate_of_fy2008_q2_stops_no_other_edition` becomes a test that all 76 gates pass. |
| R10 | All 76 editions release, and the other 75 are as published. | In `tests/test_positions_release_plan.py`: `test_the_plan_releases_all_76_editions` (76 editions, 46,396 rows, no `BlockedEdition`). `test_the_plan_less_fy2008_q2_is_release_2026_12_11`: the three shas that `PINNED_76_DATA_FILES` holds at `cd2c95b` stay under the name `RELEASE_2026_12_11`, and the plan's rows less the 600 of FY2008 Q2, and its checks file's results less that document's 278, encode to them (fact 5). `test_the_plan_of_the_76_tables_gives_the_pinned_data_files` with new shas. `left_out` and its two tests expect the one edition they leave out. |
| R11 | The release marks each row of FY2008 Q2. | In `tests/test_positions_release_plan.py`, on the rows the Parquet file and the CSV file each read back: `test_the_rows_of_fy2008_q2_are_600_with_40_null_and_3_corrected` (each corrected row has the value 53, 57 or 1,756, `printed` 63, 67 or 1,766, `reading` `corrected`, its record's id and proof `arithmetic`, and each null row no value, its words and `unchecked`). `test_each_row_of_fy2008_q2_has_the_proof_its_checks_give`: a row's proof and `check_ids` are those its reading and the results that read its cell give by the table of section 8.3, and the 560 rows with a value count 446 `ocr_arithmetic`, 69 `arithmetic`, 3 `acknowledged` and 42 `unchecked`. `test_the_notes_count_the_blank_the_null_and_the_corrected_rows` (12, 40 and 3, with the words of shape 6). The test of the null note's words on a planted plan takes the new words. |
| R12 | Each of the three differs from the old release by a named line with a crop. | `docs/evidence/resolved/qcmr_positions.tsv` gains three lines of a new kind, `corrected`, and `docs/evidence/crops/qcmr_positions_resolved.tsv` a crop for each. `KINDS` gains the kind, and `NEEDED`, which lists columns, does not change. In `tests/test_evidence.py`, `test_each_resolved_line_has_a_known_kind_and_the_fields_its_kind_needs` requires of a `corrected` line a value, a review id and `read_by` `owner 2026-12-11`, and that the `corrected` lines are the three cells. `test_each_resolved_line_prints_what_its_kind_claims` requires that its old and new texts are equal, and that `prints` holds a class such as `[56]` and spells both that text and, with its grouping commas out, the value. The two P1 tests of `tests/test_positions_names.py` compare 34,740 parsed and 34,692 released cells, with 96 pairs resolved. |
| R13 | The sheet shows a correction. | `test_the_sheet_draws_a_correction_with_its_reader` in `packages/datadesk/tests/shell/test_readings_command.py`. |
| R14 | Each sentence of the design, the docstrings and the rules that this changes is true. | The sentences are listed under "The design". Codex reads each against the code. |

R15 is the one clause the pull request cannot prove before the owner's go.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| R15 | The new release holds the pinned files and follows `2026.12.11`. | The plan the `--publish` run printed names `previous 2026.12.11`, 76 editions, 46,396 rows, the three shas of `PINNED_76_DATA_FILES` and a diff that adds 600 rows and removes or changes none, whose sha the run was given with `--accept-diff`. The run ends with `released <id>: the pointer names it`, and a read of both buckets finds the five files. The pull request quotes the outputs, as pull request 91 did. |

## The pull request

One pull request, `fy2008-q2-readings/a-corrections`, on `main`:
`feat(datadesk): publish the owner's readings of three FY2008 Q2 cells`. One Build session on
Opus builds it, tests first, and Codex verifies and reviews it with
`codex-review pr fy2008-q2-readings main`. Its commits go in this order, each with the gates
passing: the kit (shapes 1 to 3), the records file and the gate (shapes 4, 5 and 7), then the
three records with every pin they move (shapes 6, 8 and 9).

Files it may touch:

- `packages/checkedtables/src/checkedtables/`: `lex.py`, `records.py`, `cells.py`,
  `assemble.py`, `checks/engine.py`, and their tests with `test_library_shape.py`.
- `packages/datadesk/src/datadesk/`: `shell/loaders/records.py`, `core/records.py`,
  `core/parse_plan.py`, `core/checks/run.py`, `core/release/provenance.py`,
  `core/release/proof.py`, `core/release/rows.py`, `core/release/encode.py`,
  `core/release/plan.py`, `shell/report.py`, `shell/cli.py`, and their tests.
- Data: `data/records/qcmr/qcmr_2007_12_31.toml`, and `data/catalog.toml`, which loses its note
  on FY2008 Q2 (shape 9).
- The twelve tests of fact 7: in `tests/test_positions_checks.py`, the three that R8 and R9
  name; in `tests/test_positions_names.py`, the two P1 tests; in
  `tests/test_positions_release_plan.py`, `test_the_plan_releases_every_edition_but_fy2008_q2`,
  `test_the_note_on_fy2008_q2_counts_its_cells_with_no_value_and_its_open_failures`,
  `test_no_null_reading_reaches_a_file_of_the_plan_of_the_76_tables`,
  `test_no_file_of_the_plan_of_the_76_tables_holds_a_withheld_cell_or_a_row_of_fy2008_q2`,
  `test_the_plan_of_the_76_tables_gives_the_pinned_data_files`, and the two that use `left_out`.
  Each keeps what it proves of the other editions and of the withheld cells of decision 32.
- Also `tests/test_catalog_data.py`, `tests/test_evidence.py`, `tests/test_held_reports.py` and
  `tests/golden/canary_manifest.json`. The golden manifest is rebuilt with the command of
  `docs/progress.md`, and its diff is the one note of shape 9 and no sha of a data file.
- Docs: `docs/design.md`, `docs/deviations/step-07.md`, `docs/progress.md`,
  `docs/followups.md`, `docs/evidence/resolved/qcmr_positions.tsv`,
  `docs/evidence/crops/qcmr_positions_resolved.tsv`, `docs/evidence/coverage.tsv` and
  `docs/evidence/dossiers/QPOS.md`.

No word fixture changes and none is regenerated. Nothing under `../gov-budget-data` is touched.

`tests/test_held_reports.py` skips without `DATADESK_HELD_PDFS` and without the archive's
settings, and a worktree has no `.env`. The Build session runs it from the worktree's root as
`uv run --env-file /Users/nhand/DataProjects/phillyledger/.env pytest tests/test_held_reports.py`,
with `DATADESK_HELD_PDFS` naming a folder that holds the 76 archived reports. The pull request
quotes pytest's summary line, with both tests passed and none skipped. The words of the scans
come from the 52 archived envelopes, so no run calls Textract and none spends.

## The release

The order is fixed, and each stop is the owner's.

1. Before the build, he answers the two questions below, with his go.
2. The pull request is built and verified: the gates, Codex's review, the fix round and the
   Fable read.
3. The Build session draws the edition's sheet with `datadesk readings` and sends it to him,
   since a reading is released only after his look at its sheet (decision 30).
4. It runs the dry run at the verified head, with a release id that no release holds.
   `plan_release` refuses the previous release's id as `release_id_taken`, and `2026.12.11` is
   taken. It shows him R15's lines.
5. It publishes only on his go typed in that session, with `--accept-diff` and the sha of the
   dry run's diff. The release is published from the verified head and before the landing, as
   `2026.12.11` was. Until it is published, FY2008 Q2 stays withheld.
6. It reads both buckets back, and records the release's id and date in `docs/progress.md` in a
   commit that changes only Markdown, as S7-I did.
7. The landing is the owner's.

## The design

The pull request changes these, and each must be true of the code at its head:

- Section 16: decision 36's row gains what the build worked out, marked as such. A new section
  16.4, "The corrected reading (decision 36)", holds shapes 2 to 4 as rules, and says that
  clause 1 of section 16.2 stands for every `ReviewedReading`.
- Decision 35's row loses the sentence "S7-G's crops show the digits as Textract read them",
  which stands after the mark and is not his words (follow-up 89-12). His words stay.
- Sections 2.1 and 3.1: `CorrectedReading`, `CellReading`, `Reading.CORRECTED`, the `Amount`
  rule, `LOOK_ALIKE_DIGITS`, `correction_ok`, and the two functions' types.
- Sections 2.2 and 3.2: the `[[correction]]` array, `unproven_correction`, the release row of a
  corrected cell, and the two counting notes' words.
- Section 4.5: the sentence that a note says why FY2008 Q2 is withheld goes.
- Section 8.3: `arithmetic` covers a corrected value, and the resolved file's kinds gain
  `corrected`.
- Section 9: a row for `unproven_correction`.
- Section 12: the estimates of `lex.py` and `records.py`, which stand at 251 against 230 and at
  140 against 140 today.
- Section 15, step 7: its check keeps its words, and one sentence follows it: "Decision 36 of
  December 11, 2026 ends the withholding: FY2008 Q2 has three corrected readings
  (`docs/plans/fy2008-q2-readings.md`), and the plan of the 76 tables releases all 76
  editions." Question 1 asks the owner for it.
- Section 17.3: the line on FY2008 Q2 says what is left, the 40 null readings.
- `docs/followups.md`: 88-1 is settled by the correction of City Planning Commission's cell,
  and 89-12 by the cut above. 88-2 and 88-3 stand.

## Questions for the owner

1. **Step 7's check.** Its sentence says FY2008 Q2 "is withheld with its open failures, each
   pinned by a test, until the owner reviews it (decision 5)". This plan replaces that test with
   R9's and adds the sentence above to section 15. Only he may change a check (hard rule 2).
   The hub reads his "can we acknowledge and release?" and "Yes, plan it" as covering it, and
   asks him to say so with the go.

   **What he was asked.** On December 11, 2026, after this plan and Codex's review of it, the
   hub sent him: "Step 7's finish test says FY2008 Q2 stays withheld "until the owner reviews
   it". The plan adds a sentence that your decision ends the withholding and replaces the test
   that pins the four failures. Only you may change a finish test. I recommend yes." The message
   asked both questions and ended "Do you approve both as recommended, so that I merge pull
   request 92 once its CI passes and start the build session?"

   **His word.** "Yes".
2. **Which digits look alike.** He was shown "such as 5 and 6". The plan pins 5, 6 and 8. The
   null records of this scan say "Ink fills the 5s, 6s and 8s", and of the ten cells on the
   hub's sheets whose proposed value changes a digit, nine take a 5 for a 6 and one, Public
   Property's 158, a 6 for an 8. The other choice is 5 and 6 alone. It covers every correction
   of every later scan, so it is asked once.

   **What he was asked.** The same message said: "Which digits count as look-alikes. I showed
   you "such as 5 and 6". The plan uses 5, 6 and 8, because this scan fills all three; one of the
   40 blank cells needs a 6 for an 8. The narrower choice is 5 and 6 only. I recommend 5, 6 and
   8."

   **His word.** The same "Yes".

The same message told him, above the two questions, what the plan builds, what Codex's review
changed, and what FY2008 Q2 will publish: his three cells marked `corrected` with the scan's 63,
67 and 1,766 beside them, 40 cells blank, 42 values `unchecked`, and the other 515 as the scan
read them. It said that before the release he would get the edition's reading sheet, and that
the publish needs his go in the Build session.

Worked out after he answered, and not his words: question 1's answer adds the plan's sentence to
step 7's check in design section 15 and lets the test of R9 replace the one that pinned the four
failures; question 2's answer pins `LOOK_ALIKE_DIGITS` as 5, 6 and 8; and his "Yes" was the go
to land pull request 92 and start the build. He was not asked about "Calls the owner may
overturn" one by one, so each stays a call he may overturn.

## Calls the owner may overturn

Each is the recommended choice, and a later release can replace it.

- The release marks a corrected cell by `reading` `corrected`. The reader's name and the date
  stay in the record that `review_id` names, and no release file holds them.
- A corrected cell in a passing sum has proof `arithmetic`, as a reviewed one has.
- `read_by` is `owner`, as the evidence files write "owner 2026-12-11".
- The words of the two counting notes, and that the catalog's note on FY2008 Q2 goes with no
  note in its place.
- A correction keeps the sign and the point the scan read. A cell whose sign or point the scan
  lost takes a plain reading or a null one.
- FY2008 Q2 publishes 42 values that no passing check reads, as `unchecked`, since each of
  their sums has a cell with no value (fact 6). It publishes 446 values as Textract read them
  with a tied sum, though the scan fills its 5s, 6s and 8s (follow-up 88-3).

## Risks to probe

- **The check stage reads each reading again.** `verify_cell_provenance` looks a cell's reading
  up by `review_id` and applies it. A correction it is not given is `provenance_mismatch`
  (`core/release/provenance.py`, lines 88 to 97). R6 pins it.
- **Shape 4 waits on no gate.** `proof_of` reads `Gate.covered`, and the new finding is part of
  the gate. So the rule reads the parsed tables and the report's results, before any
  acknowledgment is matched.
- **The codecs read one form of each field.** `decode_csv` and `decode_parquet` must read
  `corrected`, and `RELEASE_2026_12_02` and `PINNED_DATA_FILES` of the 20 editions must not
  move.
- **All three words lex as an `Amount`.** `1,766` at 97.1 and `67` at 96.8 are above the floor
  of 95. `63` at 77.3 is under it, and would be floored to `Unreadable` if no record were
  accepted. R3 covers both, and the refusal of a cell that reads as no number.
- **The loader's date.** `read_on` is a TOML date, as `reviewed_on` of an acknowledgment is
  (`shell/loaders/acks.py`).
- **Sizes.** `core/checks/run.py` stands at 202 against 150 and `core/release/plan.py` at 299
  against 210. The pull request counts what it adds and says so in `docs/progress.md`.

## Verification

Codex verifies and reviews the pull request in one pass with
`codex-review pr fy2008-q2-readings main`. Its sandbox has no network, so R15 and the run of
`tests/test_held_reports.py` are proven by the Build session, which records each run in the
pull request.

## Codex review

Codex reviewed this plan at `b2f6f66` on December 11, 2026
(`.codex-review/fy2008-q2-readings-plan-b2f6f66d.md`). It reproduced the 75 passing gates, the
four open failures, the three words with their boxes and confidences, and, with the three
values set in memory, the 278 results, the one covered failure and the proof counts of fact 6.
It raised 13 findings. Each was confirmed by a run or by the quoted lines, and all 13 are kept.

| # | Finding | How it was confirmed | What changed |
| --- | --- | --- | --- |
| 1 | The check report cannot find a corrected cell: an `Operand` holds no reading kind and no record id | `docs/design.md`, the `Operand` and `CheckReport` of section 2.1. A run of the sketch's rows found four reviewed cells of FY2008 Q2 that no `PASS` reads, Board of Pensions `prior_general` among them | Shape 4 lists the corrected cells from the parsed tables and looks them up in the results. R7 gains a correction no result reads and a reviewed `Amount` with no `PASS` |
| 2 | A covered `MISSING_TOTAL` could carry a correction | `CheckReport.failures()` is "FAIL and MISSING_TOTAL" | Shape 4 names `report.failures()`. R7 gains a covered `FAIL` and a covered `MISSING_TOTAL`, each beside a `PASS` |
| 3 | R8 did not hold the rest of the records file, and named no id for two records | The Atwater Kent Museum reading's reason could change with every count kept. Codex's command gives `52a3e25f...` for the file less the confirming reading | Shape 8 names the three ids and the sha. R8 gains the test of the rest of the file and of each reason |
| 4 | R10 left the checks file of the other editions unheld | A run on the sketch: the checks file less the 278 results of FY2008 Q2 encodes to the sha of `2026.12.11` | R10 sets all three files back |
| 5 | R11 left the proof of 557 rows unheld | `test_every_released_cell_is_proven_by_arithmetic_and_bound_by_its_caption` reads the 20 newer editions alone | R11 gains the proof of each row, in both files, and the four counts. R3 gains the operand's evidence |
| 6 | `NEEDED` lists columns and no kinds | `tests/test_evidence.py`, lines 34 and 69 to 76 | R12 adds the kind to `KINDS` alone, with its own rules in both evidence tests |
| 7 | The golden manifest holds the catalog's note and was not among the files | `tests/golden/canary_manifest.json`, line 43, and `tests/test_canary.py`, line 87 | Shape 9, and the file is listed with the diff it may show |
| 8 | The release could come before what decision 36's row set, and the day's id is taken | The row said "Until that pull request lands". `plan_release` gives `release_id_taken` for the previous id | "The release" fixes the order and says the release comes before the landing, as `2026.12.11` did. The row and the sentence of section 15 say so, and R15 names `--accept-diff` |
| 9 | Shape 2 let a correction add a sign or a point | Clauses 4 and 5 of section 16.2 | `correction_ok` compares the two numbers: one sign, one exponent, as many digits. `digits_corrected` is gone |
| 10 | The null rows' note is false of 33 of the 40 | `core/release/plan.py`, lines 491 to 494, and 33 reasons that say "cannot be read with confidence" | Shape 6 gives new words, and R11 holds them |
| 11 | Both held-report tests can skip | `tests/test_held_reports.py`, lines 28 to 37 and 62 to 66 | "The pull request" says how the run is made and what the pull request quotes |
| 12 | The three words all lex as an `Amount`, so none tests an `Unreadable` | `assemble.py` applies an accepted record before the floor. Codex's probe gave `Amount` for all three | A correction takes an `Amount` alone. R3 refuses `6B` and runs a count column |
| 13 | Follow-up 89-12's sentence stood in decision 35's row | `docs/followups.md`, 89-12 | "The design" cuts the sentence |
