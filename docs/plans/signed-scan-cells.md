# The owner's readings of 43 scanned cells of Tables O-2 and O-3

This plan takes a Plan run and Codex's review of the plan (`docs/plans/README.md`, "Which track
a step runs on"). Its diff changes published values and what the kit accepts as a correction, so
the light track does not fit. Design section 15 has no entry for it, so the plan holds its own
check table. Its design changes are recorded in `docs/deviations/step-08.md`.

Step 8 left 51 scanned cells of Tables O-2 and O-3 with a null reading and a proposed value
(`docs/deviations/step-08.md`, "The proposed corrections, and the null readings that name a
number"). On December 21, 2026 the owner signed 43 of the 51. Today's rules take 9 of the 43 as
records. This plan widens the corrected reading of design section 16.4 so that the other 34 are
records too, writes the 43 records and one acknowledgment, and releases them.

## The owner's decision

On December 21, 2026 the hub sent him 15 sign-off sheets, `signoff_a.png` to `signoff_o.png`,
drawn from the City's archived files. For each of the 51 cells, and for two published cells in
doubt, a sheet shows its crop, its row under the column heads, what Textract read, the proposed value, the old release's value, the
earlier readers' reads and two blind reads by `gpt-6.3-astra`. With the sheets came a message
with this table:

| My take | Cells | Which |
| --- | --- | --- |
| Accept, a blocking check proves the value | 25 | Group A's 15, plus 10 from group C: P17, P27 to P32, P36 to P38 |
| Accept, read and not proven | 18 | P01 to P06, P10 to P13, P39, P43, P45 to P47, P49 to P51 |
| Leave blank, a digit is in doubt | 5 | P40, P41, P42, P44, P48 |
| Wait with the held FY2008 Q2 | 3 | P07 to P09 |

Of the cells where only a separator is in doubt it said "These tables print whole numbers, so it
can only be a comma." It also said "The corrections get tested when written. Each one runs
through the checks, so a wrong value that breaks a sum stops its edition and shows up at once."
It asked "Do you sign off on the 43 corrections, with the 5 left blank?" He answered "Yes, sign
off on the 43".

Everything under "The rule" was worked out after he answered and is not his words. Two things
the message told him do not hold as written, and the hub tells him both with this plan.

- It called 18 cells "read and not proven". Fact 4 shows that a passing sum of severity `BLOCK`
  reads 12 of the 18, a passing `WARN` sum alone reads 4, and no passing sum reads P45 and P46.
- It said the corrections would go "in this first release". The release as built is ready now
  (fact 9), so this plan releases the 43 after it.

## What a run found

Each run was on December 21, 2026 at `6cfc661` and only read the bucket. A sheet id such as P04
is the cell's id on the sign-off sheets, and the table under "The records" gives its record.

1. **Today's two rules.** On the 43 pairs of Textract's text and the signed value,
   `correction_ok` passes 4 (P16, P17, P23, P35) and `transliteration_ok` passes 5 (P38, P39,
   P49, P50, P51). In the last four the signed value is the text Textract read. 34 pass neither.
2. **Two kinds.** 38 of the 43 are no plain reading. 24 of them keep every digit Textract saw,
   as `digits_kept` tells it, and keep its sign. 20 of the 24 read a point where the page prints
   a comma or nothing, such as `4.524`, `(1.043)`, `6.436.292` and `9.1,145`. The other 4 read
   a `B`, a `D` or a `Q` for the 8 or the 0 it stands for. The other 14 of the 38 change a
   digit. 4 swap look-alike digits, 3 read a 1 or a 4 for a 0, and 7 read a comma, a `t` or an
   `a` for a 0.
3. **The probe.** The 38 went in as corrections and the 5 as readings, in memory, with
   `correction_ok` patched to pass in the probe's process alone. The 24 parses of the 12
   editions then ran through `check_all`. All 43 records apply, every page's source is OCR, and
   no run gives `stale_reading`, `reading_refused` or `unused_record`. Every check that reads
   one of the 43 has bound 0. Without the patch exactly the 34 of fact 1 are `reading_refused`.
   As a control, P15 as 4,525 gives a `BLOCK` failure of its row with residual -1.
4. **The sums.** A `PASS` of severity `BLOCK` and bound zero reads each of the 14 that change a
   digit. Each of those 14 passes fails with the value Textract read, or reads a cell whose
   text is no number. Of the 24 that keep their digits, such a `PASS` reads 21. A `WARN`
   `parent_is_sub_blocks` `PASS` alone reads P47. One check each reads P45 and P46, a
   `departments_add_up` that is `MISSING_OPERAND`, since other cells of their columns hold null
   readings. Of the 5 readings, a `BLOCK` `PASS` reads P38 and P49, and a `WARN` `PASS` alone
   reads P39, P50 and P51.
5. **P04 and the total of its column.** P04 is the School District contribution's
   year-to-date variance in O-2 of FY2009 Q2, where Textract read `4`. Its row's `ytd_variance`
   check passes at 0 and at no other value. With P04 in, `departments_add_up` of
   `line=total_general_fund`, `ytd_variance`, runs for the first time and fails by -1: the total
   prints -3,034,771 and its parts add to -3,034,770. The total row's own `ytd_variance` check
   passes, each of the 107 `ytd_variance` row checks of the table passes, and
   `departments_add_up` of `ytd_actual` passes. The same check of `ytd_target` fails by -1 on
   `main` and is covered by the acknowledgment
   `qcmr-obligations-fy2009-q2-total-general-fund-ytd-target`, whose reason says the page
   prints 2,508,833,163 over 74 departments that add to 2,508,833,164. So the variance total is
   one off because the target total is.
6. **P30 and the parent line of its block.** P30 is Human Services' Performance Management and
   Accountability, Class 100, projection against target, in O-3 of FY2011 Q1, where Textract
   read `(55.000)`. Its row's `projection_vs_target` check passes with -55,000 at `BLOCK` and
   bound zero. `parent_is_sub_blocks` of that block's `projection_vs_target` then fails at
   `WARN` by 655,000. On `main` the same check of that block fails at `WARN` in 8 of its 11
   columns, by 212,688,106 in `actual_fy1`. With P30 in, each of the 18 row checks of the
   block's six rows passes. Today's clause 4 stops a corrected cell that a failing `WARN` sum
   reads.
7. **The gates.** Before, 23 of the 24 gates pass and O-2 of FY2008 Q1 fails, as decision 48
   holds it. With the 43 in and today's clause 4, three more fail: O-3 of FY2008 Q1 with
   `unproven_correction` for P45 and P46, O-2 of FY2009 Q2 with the failure of fact 5, and O-3
   of FY2011 Q1 with `unproven_correction` for P30. 49 `BLOCK` results and 22 `WARN` results
   go from `MISSING_OPERAND` to `PASS`, one of each goes to `FAIL` (facts 5 and 6), and no
   result that passed changes.
8. **The corrections on `main`.** There are 11. The ten of FY2008 Q2's Table P-1 change a
   look-alike digit, and BIB-Q66's `.1,816,142` keeps its digits.
9. **The release as built.** `datadesk release 2026.12.21` at `6cfc661` plans a release on
   `2026.12.15` with 74, 74 and 75 editions of the three new tables and 259,791 rows of them.
   Its diff, `ed96fe423e64a38808f87962a91e5ea061d43ce15787af0613fd556a0276601e`, adds 259,791
   rows and removes or changes none.
10. **Why five stay blank.** Astra read 24 of 25 control cells right in each pass. Its one miss
    read 352,800 twice where a check proves 352,600, on page 26 of FY2008 Q1. P40, P41, P42,
    P44 and P48 each turn on a 6, an 8 or a 9 of that scan, and no sum proves them.

## The rule

A correction stays the reading of a named person who looked at the page, on an OCR page alone,
with a file, a page, a box, the text OCR read, a reason, a reader and a date. What changes is
which numbers it may read and which sums it must pass.

**Shape 1, the two texts** (`checkedtables/lex.py`):

```python
def correction_ok(seen: str, reading: str) -> bool: ...
def keeps_digits(seen: str, reading: str) -> bool: ...
```

`correction_ok` holds when `reading` reads as one signed number through the reader of
`lex_cell`, `seen` holds no font code, `seen` does not read as that number with an equal
`as_tuple()`, and, when `seen` reads as a number, the two have one sign. So a correction always
changes what OCR read and never the sign of a number OCR read.

`keeps_digits` holds when `digits_kept(seen, reading)` holds and `reading` is negative exactly
when `seen` holds a `(`, a `)` or a minus glyph. `digits_kept` is clause 1 of the reading rule
and does not change.

`LOOK_ALIKE_DIGITS` and the rule of one lead point go, since no rule reads them any longer.
`transliteration_ok` does not change, so a plain reading still cannot change a digit or drop a
point.

| `seen` | `reading` | `correction_ok` | `keeps_digits` |
| --- | --- | --- | --- |
| `63` | `53` | yes | no |
| `63` | `43` | yes | no |
| `4` | `0` | yes | no |
| `t` | `0` | yes | no |
| `6B` | `58` | yes | no |
| `63` | `5.3` | yes | no |
| `.63` | `53` | yes | no |
| `.1,816,142` | `1,816,142` | yes | yes |
| `(4.920)` | `(4,920)` | yes | yes |
| `12.037.221` | `12,037,221` | yes | yes |
| `9.1,145` | `91,145` | yes | yes |
| `D` | `0` | yes | yes |
| `6B` | `68` | yes | yes |
| `63` | `63` | no, it confirms | |
| `63` | `-63` | no, the sign | |
| `(63)` | `63` | no, the sign | |
| `63` | `abc` | no, no number | |
| `(cid:3)` | `5` | no, a font code | |

**Shape 2, applying it** (`checkedtables/records.py`, `checkedtables/assemble.py`).
`reading_for` and `apply_reading` keep their names and their parameters, and a correction that
fails `correction_ok` is `reading_refused` as today. The loader calls `correction_ok` too and
refuses with `records_bad_value`, as today. One function is new:

```python
def correction_keeps_digits(amount: Amount) -> bool: ...
```

It gives `keeps_digits` of a corrected `Amount`'s text, less its mark words, and the number the
cell prints. It raises `ValueError` for an `Amount` that is not corrected, a bug of the caller.

`assemble` refuses one more correction as `reading_refused`, beside `_count_refusal`: one whose
reading prints another count of decimals than its column's `fmt.decimals`, when that is not
None. Each column of O-2 and O-3 declares `decimals=0`, so `12.037.221` reads there as
12,037,221 and as nothing else. A plain reading keeps today's rule, under which no column
format applies.

**Shape 3, the sums** (`datadesk/core/checks/run.py`, `unproven_corrections`). For each
corrected cell:

1. It stops when it is the total of a `FAIL`, or a `MISSING_TOTAL` reads it. This is today's
   rule.
2. An exact pass of the cell is a `PASS` of bound zero that reads it and fails with the value
   OCR read, as `_fails_as_read` tells it. A text that reads as no number fails every check.
3. It stops when a `FAIL` of severity `WARN` reads it as a part and the cell has no exact pass.
   Today such a failure stops it always.
4. A cell that `correction_keeps_digits` needs no passing check. Any other needs a `PASS` that
   fails with the value OCR read, as today.

The finding stays `unproven_correction` with today's subject. A corrected part of a `BLOCK`
`FAIL` still stops its gate unless an acknowledgment covers the failure.

**Shape 4, the records.** Each of the 43 takes the place of the null `[[reading]]` of the same
id in its edition's file under `packages/datadesk/src/datadesk/data/records/qcmr/`, and keeps
its id, file, table, page, box and `seen`. 38 are `[[correction]]` records with `read_by =
"owner"` and `read_on = 2026-12-21`. 5 are `[[reading]]` records of the number. Each reason
says what the crop shows, names the passing sum by check and row when one reads the cell, and
quotes the question and his answer of "The owner's decision". The eight unsigned proposals keep
their null readings.

**Shape 5, the acknowledgment.** `data/acks/qcmr_obligations/qcmr_2008_12_31.toml` gains
`qcmr-obligations-fy2009-q2-total-general-fund-ytd-variance`, of kind `source_arithmetic`. It
expects the `departments_add_up` failure of `line=total_general_fund`, `ytd_variance`, with
residual -1 and each operand, P04's 0 among them. Its reason gives the sums of fact 5 and names
the acknowledgment of the target total. The Build session reviews it against a 300 dpi crop of
the total.

## The records

| Sheet | Record id | Scan read | He reads | Record | Sums that read it |
| --- | --- | --- | --- | --- | --- |
| P01 | `qcmr_2008_12_31_o2_capital_program_office_projection_vs_target` | `,` | `0` | correction, changes a digit | `departments_add_up` passes, `projection_vs_target` passes |
| P02 | `qcmr_2008_12_31_o2_city_council_projection_vs_target` | `t` | `0` | correction, changes a digit | `departments_add_up` passes, `projection_vs_target` passes |
| P03 | `qcmr_2008_12_31_o2_fairmount_park_projection_vs_target` | `t` | `0` | correction, changes a digit | `departments_add_up` passes, `projection_vs_target` passes |
| P04 | `qcmr_2008_12_31_o2_finance_school_district_contribution_ytd_variance` | `4` | `0` | correction, changes a digit | `ytd_variance` passes, `departments_add_up` BLOCK FAIL |
| P05 | `qcmr_2009_06_30_o2_art_museum_projection_vs_adopted` | `D` | `0` | correction, keeps its digits | `departments_add_up` passes, `projection_vs_adopted` passes |
| P06 | `qcmr_2012_03_31_o2_city_treasurer_projection_vs_target` | `,` | `0` | correction, changes a digit | `departments_add_up` passes, `projection_vs_target` passes |
| P10 | `qcmr_2009_12_31_o2_streets_traffic_engineering_projection_vs_adopted` | `a` | `0` | correction, changes a digit | `components_add_up` passes, `projection_vs_adopted` passes |
| P11 | `qcmr_2011_09_30_o2_streets_highways_projection_vs_adopted` | `Q` | `0` | correction, keeps its digits | `components_add_up` passes, `projection_vs_adopted` passes |
| P12 | `qcmr_2010_09_30_o2_public_health_environmental_protection_services_projection_vs_adopted` | `2.853,000` | `2,853,000` | correction, keeps its digits | `components_add_up` passes, `projection_vs_adopted` passes |
| P13 | `qcmr_2010_09_30_o2_public_health_administration_and_support_svcs_projection` | `11.186,792` | `11,186,792` | correction, keeps its digits | `components_add_up` passes, `projection_vs_adopted` passes, `projection_vs_target` passes |
| P14 | `qcmr_2007_09_30_o3_city_council_positions_ytd_variance` | `B` | `8` | correction, keeps its digits | `departments_add_up` passes, `ytd_variance` passes |
| P15 | `qcmr_2007_09_30_o3_first_judicial_district_municipal_court_overtime_target` | `4.524` | `4,524` | correction, keeps its digits | `projection_vs_target` passes, `parent_is_sub_blocks` passes at WARN |
| P16 | `qcmr_2007_09_30_o3_managing_directors_office_positions_actual_fy2` | `67` | `87` | correction, changes a digit | `departments_add_up` passes |
| P17 | `qcmr_2007_09_30_o3_police_overtime_projection_vs_target` | `(1,469,455)` | `(1,469,465)` | correction, changes a digit | `projection_vs_target` passes, `departments_add_up` BLOCK MISSING_OPERAND |
| P18 | `qcmr_2007_09_30_o3_public_health_administration_and_support_svcs_class_100_projection` | `6.436.292` | `6,436,292` | correction, keeps its digits | `projection_vs_adopted` passes, `projection_vs_target` passes, `parent_is_sub_blocks` passes at WARN |
| P19 | `qcmr_2007_09_30_o3_public_health_administration_and_support_svcs_class_100_ytd_actual` | `1.438,420` | `1,438,420` | correction, keeps its digits | `ytd_variance` passes, `parent_is_sub_blocks` passes at WARN |
| P20 | `qcmr_2007_09_30_o3_revenue_class_100_adopted` | `13.002.458` | `13,002,458` | correction, keeps its digits | `projection_vs_adopted` passes, `departments_add_up` BLOCK MISSING_OPERAND |
| P21 | `qcmr_2007_09_30_o3_streets_street_lighting_class_100_adopted` | `657.688` | `657,688` | correction, keeps its digits | `projection_vs_adopted` passes, `parent_is_sub_blocks` WARN MISSING_OPERAND |
| P22 | `qcmr_2007_09_30_o3_streets_traffic_engineering_class_100_ytd_variance` | `(1.043)` | `(1,043)` | correction, keeps its digits | `ytd_variance` passes, `parent_is_sub_blocks` passes at WARN |
| P23 | `qcmr_2007_09_30_o3_streets_general_support_overtime_ytd_target` | `13,553` | `13,563` | correction, changes a digit | `ytd_variance` passes, `parent_is_sub_blocks` passes at WARN |
| P24 | `qcmr_2008_12_31_o3_board_of_ethics_overtime_adopted` | `1` | `0` | correction, changes a digit | `departments_add_up` passes, `projection_vs_adopted` passes |
| P25 | `qcmr_2009_09_30_o3_human_services_performance_management_and_accountability_overtime_ytd_variance` | `a` | `0` | correction, changes a digit | `ytd_variance` passes, `parent_is_sub_blocks` passes at WARN |
| P26 | `qcmr_2010_03_31_o3_public_health_early_childhood_youth_and_womens_health_overtime_target` | `9.1,145` | `91,145` | correction, keeps its digits | `projection_vs_target` passes, `parent_is_sub_blocks` passes at WARN |
| P27 | `qcmr_2010_09_30_o3_first_judicial_district_common_pleas_court_overtime_projection_vs_target` | `(4.920)` | `(4,920)` | correction, keeps its digits | `projection_vs_target` passes, `parent_is_sub_blocks` passes at WARN |
| P28 | `qcmr_2010_09_30_o3_first_judicial_district_office_of_court_administrator_class_100_ytd_variance` | `(198.254)` | `(198,254)` | correction, keeps its digits | `ytd_variance` passes, `parent_is_sub_blocks` passes at WARN |
| P29 | `qcmr_2010_09_30_o3_human_services_administration_and_management_overtime_projection_vs_adopted` | `(31.474)` | `(31,474)` | correction, keeps its digits | `projection_vs_adopted` passes, `parent_is_sub_blocks` passes at WARN |
| P30 | `qcmr_2010_09_30_o3_human_services_performance_management_and_accountability_class_100_projection_vs_target` | `(55.000)` | `(55,000)` | correction, keeps its digits | `projection_vs_target` passes, `parent_is_sub_blocks` WARN FAIL |
| P31 | `qcmr_2010_09_30_o3_human_services_community_based_prevention_services_overtime_projection_vs_target` | `24.101` | `24,101` | correction, keeps its digits | `projection_vs_target` passes, `parent_is_sub_blocks` passes at WARN |
| P32 | `qcmr_2010_09_30_o3_streets_street_lighting_overtime_projection` | `77.766` | `77,766` | correction, keeps its digits | `projection_vs_adopted` passes, `projection_vs_target` passes, `parent_is_sub_blocks` passes at WARN |
| P33 | `qcmr_2012_03_31_o3_atwater_kent_museum_positions_ytd_variance` | `,` | `0` | correction, changes a digit | `departments_add_up` passes, `ytd_variance` passes |
| P34 | `qcmr_2012_03_31_o3_capital_program_office_overtime_adopted` | `1` | `0` | correction, changes a digit | `departments_add_up` passes, `projection_vs_adopted` passes |
| P35 | `qcmr_2012_03_31_o3_first_judicial_district_overtime_adopted` | `258,000` | `256,000` | correction, changes a digit | `departments_add_up` passes, `projection_vs_adopted` passes, `parent_is_sub_blocks` passes at WARN |
| P36 | `qcmr_2013_09_30_o3_public_health_early_childhood_youth_and_womens_health_overtime_projection_vs_target` | `(1.537)` | `(1,537)` | correction, keeps its digits | `projection_vs_target` passes, `parent_is_sub_blocks` passes at WARN |
| P37 | `qcmr_2013_09_30_o3_public_health_early_childhood_youth_and_womens_health_overtime_projection_vs_adopted` | `(1.537)` | `(1,537)` | correction, keeps its digits | `projection_vs_adopted` passes, `parent_is_sub_blocks` passes at WARN |
| P38 | `qcmr_2013_12_31_o3_first_judicial_district_common_pleas_court_class_100_ytd_actual` | `33,042,397.` | `33,042,397` | reading | `ytd_variance` passes, `parent_is_sub_blocks` passes at WARN |
| P39 | `qcmr_2007_09_30_o3_first_judicial_district_traffic_court_class_100_ytd_target` | `1,061,797` | `1,061,797` | reading | `parent_is_sub_blocks` passes at WARN, `ytd_variance` BLOCK MISSING_OPERAND |
| P43 | `qcmr_2007_09_30_o3_public_health_administration_and_support_svcs_class_100_adopted` | `6.525.771` | `6,525,771` | correction, keeps its digits | `projection_vs_adopted` passes, `parent_is_sub_blocks` passes at WARN |
| P45 | `qcmr_2007_09_30_o3_register_of_wills_overtime_actual_fy1` | `D` | `0` | correction, keeps its digits | `departments_add_up` BLOCK MISSING_OPERAND |
| P46 | `qcmr_2007_09_30_o3_revenue_class_100_actual_fy2` | `12.037.221` | `12,037,221` | correction, keeps its digits | `departments_add_up` BLOCK MISSING_OPERAND |
| P47 | `qcmr_2007_09_30_o3_streets_street_lighting_overtime_actual_fy2` | `95.923` | `95,923` | correction, keeps its digits | `parent_is_sub_blocks` passes at WARN |
| P49 | `qcmr_2010_09_30_o3_streets_street_lighting_overtime_projection_vs_adopted` | `6,604` | `6,604` | reading | `projection_vs_adopted` passes, `parent_is_sub_blocks` passes at WARN |
| P50 | `qcmr_2010_09_30_o3_streets_traffic_engineering_overtime_actual_fy3` | `350,988` | `350,988` | reading | `parent_is_sub_blocks` passes at WARN |
| P51 | `qcmr_2010_12_31_o3_public_health_infectious_disease_control_class_100_actual_fy2` | `2,642,223` | `2,642,223` | reading | `parent_is_sub_blocks` passes at WARN |

The last column is from the probe of fact 3: each check that reads the cell with the signed
value in, at `BLOCK` and bound zero unless it says otherwise. Each id of a null reading on `main`
holds the cell's file, page, box and `seen`.

## The check

Each test is written first and fails at `6cfc661`, unless its row says it passes with no edit.
One pull request owns every clause.

| Clause | What it says | The test that proves it |
| --- | --- | --- |
| S1 | A plain reading keeps its rule. | Pass with no edit: `test_transliteration_refuses_a_digit_swap`, `test_the_reading_rule_gives_each_result_of_section_16_2` and `test_confusable_glyphs_are_pinned` in `packages/checkedtables/tests/test_lex.py`, `test_a_reading_cannot_change_a_digit` in `test_records.py`, and `test_a_reading_that_swaps_a_look_alike_digit_is_refused_at_load` in `packages/datadesk/tests/shell/test_load_records.py`. |
| S2 | A correction is a number that differs from what OCR read and keeps the sign of a number OCR read. | In `test_lex.py`: `test_a_correction_gives_each_result_of_its_rule` holds the table of shape 1. `test_a_correction_never_confirms_what_ocr_read_and_keeps_its_sign`, a Hypothesis test, holds it for every pair `correction_ok` passes. `test_the_look_alike_digits_are_pinned`, `test_a_correction_may_drop_one_point_that_ocr_read_before_the_first_digit` and `test_a_correction_keeps_the_sign_the_point_and_every_other_digit` go with the rule they prove. |
| S3 | `keeps_digits` tells a correction that changes no digit and no sign. | In `test_lex.py`: `test_keeps_digits_gives_each_result_of_its_rule` holds the last column of shape 1's table. `test_a_correction_that_keeps_its_digits_prints_the_digit_glyphs_ocr_saw`, a Hypothesis test, holds for every pair it passes that `digits_kept` passes and that the reading is negative exactly when `seen` prints a sign. |
| S4 | The kit applies a correction of either kind and tells the gate which it is. | In `test_records.py`: `test_a_correction_that_changes_another_digit_is_refused` becomes `test_a_correction_that_changes_another_digit_is_applied`. `test_a_correction_of_an_unreadable_cell_that_fails_its_rule_is_refused` keeps its name with a pair that confirms. `test_a_corrected_amount_tells_whether_it_keeps_its_digits` covers a cell with mark words, a negative cell and a cell that is not corrected. The other tests of a correction there pass with no edit. |
| S5 | A correction prints the decimals its column declares. | In `packages/checkedtables/tests/test_assemble.py`: `test_a_correction_prints_the_decimals_its_column_declares`. In a column of `decimals=0`, `1.816` as `1,816` applies and as `18.16` is `reading_refused`. In a column of one decimal, `29.8` as `29.6` applies and as `298` is refused. A column whose decimals is None refuses neither. `test_a_correction_in_a_count_column_is_applied` passes with no edit. |
| S6 | The kit's shape does not change: no type gains a field, no closed list a member and no function a `bool` parameter. | Pass with no edit, in `packages/checkedtables/tests/test_library_shape.py`: `test_kit_dataclass_fields_are_pinned`, `test_closed_lists_are_pinned` and `test_no_bool_parameters_and_at_most_four`. |
| S7 | The loader reads a correction of either kind and refuses what is none. | In `test_load_records.py`: `test_a_correction_that_keeps_every_digit_or_changes_another_or_adds_a_sign_is_refused` becomes `test_a_correction_that_confirms_or_reads_no_number_or_changes_the_sign_is_refused`, each `records_bad_value`. `test_a_correction_of_either_kind_loads` loads `(4.920)` as `(4,920)` and `4` as `0`. |
| S8 | A correction that keeps its digits needs no passing sum. | In `packages/datadesk/tests/core/test_check_run.py`: `test_a_correction_that_keeps_its_digits_needs_no_passing_check`, once read by no result and once by a `MISSING_OPERAND` alone. `test_a_correction_that_keeps_its_digits_is_stopped_as_the_total_of_a_fail_and_by_a_missing_total`. |
| S9 | A correction that changes a digit is proven as before. | Pass with no edit: `test_a_pass_proves_a_corrected_part_only_when_the_value_ocr_read_fails_it` and `test_a_pass_proves_a_corrected_total_only_when_the_value_ocr_read_fails_it` in `test_check_run.py`. In `tests/test_positions_checks.py`: `test_a_correction_that_no_result_reads_stops_its_edition`, `test_a_correction_that_no_passing_check_reads_stops_its_edition`, `test_a_correction_in_a_pass_and_in_a_covered_fail_stops_its_edition`, `test_a_correction_in_a_pass_and_in_a_covered_missing_total_stops_its_edition`, `test_a_corrected_part_of_a_covered_fail_passes_its_gate`, `test_a_corrected_part_of_an_open_fail_stops_its_edition`, `test_a_corrected_part_of_a_covered_fail_that_no_pass_reads_stops_its_edition` and `test_the_corrections_of_fy2008_q2_are_the_owner_s_ten`. In `tests/test_bib_history_scans.py`: `test_the_owner_s_correction_is_read_by_three_passing_checks_alone`. |
| S10 | A failing `WARN` sum stops a corrected part unless an exact pass proves the cell. | In `test_check_run.py`: `test_a_warn_fail_stops_a_corrected_part_that_no_exact_pass_proves`, once with no `PASS` and once with a `PASS` under `PerOperand`, and `test_a_warn_fail_does_not_stop_a_corrected_part_that_an_exact_pass_proves`. In `tests/test_positions_checks.py`, `test_a_corrected_part_of_a_warn_fail_stops_its_edition` becomes `test_a_corrected_part_of_a_warn_fail_passes_when_an_exact_pass_proves_it`: with `all_funds_total` at `WARN`, the three corrected totals give no `unproven_correction`, and each is read by a `PASS` of bound zero that the test names. |
| S11 | The 43 records are the owner's, and no other line of the 12 files changed. | In a new `tests/test_signed_cells.py`, which reads the records alone and runs in CI: `test_the_signed_cells_are_the_owner_s_43` requires the 38 corrections and the 5 readings of "The records" by id, `seen` and reading, each correction with `read_by` `owner` and `read_on` December 21, 2026, and in each reason his words. `test_the_corrections_of_the_two_tables_are_the_38` requires no other correction of O-2 or O-3. `test_the_rest_of_the_twelve_records_files_is_as_it_was` pins the sha256 of each file's text less the 43 records, which the build takes at `6cfc661` less the 43 null readings. `test_the_eight_unsigned_proposals_keep_their_null_readings` names P07 to P09, P40, P41, P42, P44 and P48 by record id. |
| S12 | Each signed cell has the sums of "The records". | In `tests/test_signed_cells.py`, on the held reports: `test_each_signed_cell_is_read_by_the_sums_of_the_plan` requires of each of the 43 the check ids of the `BLOCK` and `WARN` passes that read it, and of each of the 14 that change a digit a `BLOCK` `PASS` of bound zero. `test_no_check_that_reads_a_signed_cell_has_a_tolerance` requires bound 0 of every result that reads one. |
| S13 | FY2009 Q2's variance total is one off as its target total is, and the acknowledgment covers it. | `test_the_variance_total_of_fy2009_q2_is_one_off_as_its_target_total_is` in `tests/test_signed_cells.py`: the failure of fact 5 with residual -1, covered by the acknowledgment of shape 5; P04's 0 among its operands; a `PASS` of the total row's `ytd_variance` and of `departments_add_up` of `ytd_actual`; and the failure of `ytd_target` with residual -1 under its own acknowledgment. |
| S14 | Every gate stands as it stood. | `test_the_gates_of_the_twelve_editions_pass_with_the_signed_cells` in `tests/test_signed_cells.py`: 23 of the 24 gates pass with no `unproven_correction`, and O-2 of FY2008 Q1 fails with the findings it has at `6cfc661`. `test_every_edition_of_every_dataset_releases` in `tests/test_qcmr_release_plan.py` passes with no edit. |
| S15 | The release marks each signed cell. | `test_the_rows_of_the_signed_cells_carry_their_value_and_their_record` in `tests/test_signed_cells.py`, on the rows the plan's Parquet file and CSV file each read back: each of the 38 has its signed value, the text Textract read as `printed`, the reading `corrected` and its record's id; each of the 5 has the reading `reviewed`; each row's proof is the one `proof_of` gives from the results that read its cell; P45 and P46 are `unchecked`. O-2 keeps 58,164 rows and O-3 keeps 153,494. |
| S16 | Each sentence of the design, the docstrings and the rules that this changes is true. | The sentences are listed under "The design". Codex reads each against the code. |

Two clauses are proven by a run that the pull request quotes.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| S17 | The other three datasets are as the release as built. | The dry run at the verified head prints for the nine files of `qcmr_cash`, `qcmr_positions` and `bib_obligation_history` the shas of "The release". |
| S18 | The new release follows the one before it and adds no row. | The plan the `--publish` run printed names the previous release, and its diff adds no row and removes none. The run was given the diff's sha with `--accept-diff`. It ends with `released <id>: the pointer names it`. |

## The pull request

One pull request, `step-08/m-signed-cells`, on `main`:
`feat(datadesk): publish the owner's readings of 43 scanned cells of Tables O-2 and O-3`. This
plan is its first commit. One Build session on Opus builds it, tests first, and Codex verifies
and reviews it with `codex-review pr signed-scan-cells main`. Its commits go in this order, each
with the gates passing: the kit (shapes 1 and 2), the gate (shape 3), then the records and the
acknowledgment with every pin they move (shapes 4 and 5).

Files it may touch:

- `packages/checkedtables/src/checkedtables/`: `lex.py`, `records.py`, `assemble.py`, and their
  tests with `test_library_shape.py`.
- `packages/datadesk/src/datadesk/`: `core/checks/run.py`, `shell/loaders/records.py`, and
  their tests. `core/release/proof.py` and `core/release/provenance.py` only when a test of S15
  shows that a corrected cell with no passing check needs it.
- Data: the records files of the 12 editions under `data/records/qcmr/`, of September 30, 2007,
  December 31, 2008, June 30, 2009, September 30, 2009, December 31, 2009, March 31, 2010,
  September 30, 2010, December 31, 2010, September 30, 2011, March 31, 2012, September 30, 2013
  and December 31, 2013. `data/acks/qcmr_obligations/qcmr_2008_12_31.toml`. `data/catalog.toml`
  only where a note counts cells that this changes.
- Tests under `tests/`: the new `test_signed_cells.py`, `test_positions_checks.py` for S10, and
  each pin that the 43 values move in `test_obligations_checks.py`,
  `test_personal_services_checks.py`, `test_qcmr_obligations.py`,
  `test_qcmr_personal_services.py`, `test_qcmr_release_plan.py`, `test_held_reports.py`,
  `test_catalog_data.py`, `test_evidence.py` and `golden/canary_manifest.json`. A pin moves
  only by a signed cell or by a sum that a signed cell lets run, and the pull request lists
  each.
- Docs: `docs/design.md`, `docs/deviations/step-08.md`, `docs/progress.md`,
  `docs/followups.md`, `docs/plan-notes.md`, and under `docs/evidence/` the lines of
  `resolved/qcmr_obligations.tsv`, `resolved/qcmr_personal_services.tsv` and
  `crops/qcmr_resolved.tsv` that name a signed cell.

No word fixture changes and none is regenerated. No run calls Textract, and none writes to a
bucket before the owner's go. Nothing under `../gov-budget-data` is touched.

The tests of S12 to S15 read the held reports. The Build session runs them from the worktree's
root with `--env-file /Users/nhand/DataProjects/phillyledger/.env` and `DATADESK_HELD_PDFS`, one
heavy run at a time, and the pull request quotes pytest's summary line with none skipped.

## The release

The order is fixed, and each stop is the owner's.

1. Before the build, he answers the questions below, with his go.
2. The release as built is his to publish at any time: `datadesk release 2026.12.21 --publish
   --accept-diff ed96fe423e64a38808f87962a91e5ea061d43ce15787af0613fd556a0276601e` at
   `6cfc661`. It does not wait for this plan.
3. The pull request is built and verified: the gates, Codex's review, the fix round and the
   Fable read.
4. The Build session draws the sheets of the 12 editions with `datadesk readings` and sends
   them to him, since a reading is released only after his look at its sheet (decision 30).
5. It runs the dry run at the verified head with a release id that no release holds, and shows
   him the lines of S17 and S18.
6. It publishes only on his go typed in that session, with `--accept-diff` and the sha of the
   dry run's diff.

The nine files of S17, as the dry run of fact 9 printed them:

- `bib_obligation_history.checks.parquet`: `bbb083557ae4ae893f6952073f65eb5913df99f05b57b6e2696a2f068ef911ea`
- `bib_obligation_history.csv`: `96250dbcabb6d74d1a2c610a1c03164b2c2c7a0727e8e8ac48ab5293f5cfcbb8`
- `bib_obligation_history.parquet`: `ac0d3c35cb918227c3dc0ae78502a44246a7089a19acae320823d3c1ba16d4d8`
- `qcmr_cash.checks.parquet`: `7d0917f0b9be7187b79cc9fabd16f56154749090a6a4cd4bc9623bad36138c8f`
- `qcmr_cash.csv`: `11146dc5606eaf03e1679500c33ecda4c50a672cd34934826861d1c39fe1dde4`
- `qcmr_cash.parquet`: `b6a69dbb0a2a829aeda404a2d73a5b6684e5f2ab93696fe714bd9064ae9d1d7f`
- `qcmr_positions.checks.parquet`: `dde879ce6d68cb10e9a92fe26c6cf9f37490ed778c7174b3b563fab521d593d8`
- `qcmr_positions.csv`: `b1007c7742ae9ea67c3dd9565bda7a164bdcfeb5e8fa592e7cf7b5cc8e39e0c9`
- `qcmr_positions.parquet`: `62d89b822244941de5c1569c63c020ffe7de34387e46faa7d8b22703f7659ffb`

If the release as built is not published by step 5, the dry run of this plan is the first
release of the three tables. S18 then reads that its diff adds the 259,791 rows of fact 9.

## The design

These sentences change in the same pull request.

- `docs/design.md`, section 16.4. The opening and clause 2 state shape 1 in place of the
  look-alike digits and the lead point. Clause 3 states the decimals test of shape 2. Clause 4
  states shape 3. The section says that decision 49 replaces the second and the fourth of the
  five limits of decision 36, as far as the owner's answer to this plan's questions goes.
- `docs/design.md`, section 16. A row for decision 49 holds the question and the answer of
  "The owner's decision" and what he was shown, and then, marked as worked out after he
  answered, the rule of this plan. His answer to the questions below goes in the same row with
  the hub's words.
- The docstrings of `correction_ok`, `apply_reading`, `seen_value`, `unproven_corrections` and
  `check_all`, and the module docstring of `checkedtables/records.py`.
- `docs/deviations/step-08.md`: a new entry for the rule, and "The proposed corrections, and
  the null readings that name a number" says which 43 are records and which 8 wait.
- `docs/followups.md`: the five blank cells of fact 10 and the three of FY2008 Q2.
- `docs/plan-notes.md`: the note of risk 1 for the plan of the FY2008 cash cells.
- `docs/progress.md`: the note every session needs on what a correction may be.

## Questions for the owner

The hub asks these with the plan, and one go answers them all. He may strike any one, and the
cells that need it then keep their null readings.

1. **Any digit, when a sum proves it.** One limit he was shown for decision 36 reads "It may
   only swap digits that ink fill makes look alike, such as 5 and 6." Ten of the 43 read a 0
   where Textract read a 1, a 4, a comma, a `t` or an `a`. Each is proven by a passing sum of
   its own row. Recommended: yes.
2. **No sum, when the scan read every digit.** Another limit reads "The corrected value must
   make the page's sums hold, or the report is stopped." 24 of the 43 keep every digit the scan
   read and change a point, a comma or a letter that stands for a digit. A passing sum reads 22
   of them anyway. No sum can run on P45 and P46 until other blank cells of their columns are
   read, so the two would publish as his reading with the proof `unchecked`. Recommended: yes,
   since he signed both as "read and not proven".
3. **A failing warning sum.** P30 is proven by its row, and the parent line of its block fails
   against its divisions in 8 of 11 columns without it (fact 6). The rule would let a failing
   `WARN` sum pass a correction that an exact sum proves. Recommended: yes.

## Calls the owner may overturn

- **The acknowledgment of fact 5.** P04 publishes only with it. Without it P04 keeps its null
  reading and FY2009 Q2 publishes as today.
- **Five of the 43 are readings and not corrections.** Today's rule takes them, and a reading
  that confirms what OCR read is no correction.
- **The 43 follow the release as built.** They could wait in one release with it.
- **The decimals test of shape 2.** It is what lets a reading that keeps its digits go without
  a sum, and the owner was not asked about it.

## Risks to probe

1. **A sum with a tolerance.** Step 8 built a `PASS` under `PerOperand` to prove a correction
   when the value OCR read fails it, and this plan leaves that as it is. With any digit allowed,
   a sum that allows 0.65 can pass two readings of one cell. No check with a tolerance reads
   any of the 43, and S12 pins that. The plan of the FY2008 cash cells decides what such a
   `PASS` proves, and `docs/plan-notes.md` says so. Stop and report if a signed cell is read by
   a check with a bound above zero.
2. **The proof of a corrected cell with no passing check.** `proof_of` gives `unchecked` when no
   result proves a cell, and no corrected cell has reached it without a `PASS`. Probe
   `verify_cell_provenance` and the release's rows with P45 and P46 first.
3. **The text of the number a cell prints.** `correction_keeps_digits` needs the digits and the
   sign of an `Amount`'s `Decimal`. Probe a negative number, a zero and a number with a
   trailing zero, such as -55,000.
4. **The three corrected totals of S10.** The plan read that Table P-1's sums have bound zero
   and did not run it. If one has not, the test of S10 keeps its old result for that cell.
5. **The old release.** It holds P01 to P06 at 0, and its O-2 holds no division row and no O-3
   of these editions. Probe what `tests/test_evidence.py` asks of a line of
   `docs/evidence/resolved/qcmr_obligations.tsv` whose cell goes from a null reading to a value
   the old release agrees with.
6. **Notes and pins that count cells.** The catalog notes and the tests of step 8 may count
   null readings of the two tables. Each count moves by the signed cells of its edition and by
   nothing else.
7. **BIB-Q66 and the ten of Table P-1.** Their gates, their proofs and their files do not
   change (S9, S17). BIB-Q66 keeps its digits, so shape 3 asks no sum of it, and its three
   passing checks still read it.

## Verification

`just gates` passes at the head. Codex runs `codex-review pr signed-scan-cells main` once, the
blocking findings go to one fix round, and Codex reads the fix diff. A fresh Fable delegate
reads the whole diff once. The pull request quotes the held run of S12 to S15, the dry run of
S17 and, after the owner's go, the publish run of S18.
