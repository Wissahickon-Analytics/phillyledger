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
doubt, a sheet shows its crop, its row under the column heads, what Textract read, the proposed
value, the old release's value, the earlier readers' reads and two blind reads by
`gpt-6.3-astra`. With the sheets came a message with this table:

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
   a comma or nothing, such as `4.524`, `(1.043)`, `6.436.292` and `9.1,145`, and each of the
   20 texts is one number word of clause 2 of the reading rule, as `_number_words` tells it.
   The other 4 are a `B`, a `D` or a `Q` alone, read as the 8 or the 0 it stands for. The
   other 14 of the 38 change a digit. 4 swap look-alike digits and 3 read a 1 or a 4 as a 0,
   and those 7 texts are number words. 7 read a comma, a `t` or an `a` as a 0, and each of
   those texts is one glyph alone.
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
11. **The declared decimals.** Each column of O-2, O-3 and Table P-1 declares `decimals=0`.
    Each cash column declares `decimals=None`, and a cash page can print `291.8` where OCR
    read `2918` (QCASH, and the `29.18` of design section 16.2).
12. **The rule below, tried.** A prototype of shape 1 gives each line of its table. It takes
    the 38 as corrections of the kind "The records" names, and each of the 11 of fact 8.

## The rule

A correction stays the reading of a named person who looked at the page, on an OCR page alone,
with a file, a page, a box, the text OCR read, a reason, a reader and a date. What changes is
which numbers it may read and which sums it must pass. A changed digit needs a sum. A
correction that keeps every digit, in a column that declares its decimals, needs none, since
those digits leave one value.

**Shape 1, the two texts** (`checkedtables/lex.py`):

```python
def correction_ok(seen: str, reading: str) -> bool: ...
def keeps_digits(seen: str, reading: str) -> bool: ...
```

`correction_ok` holds when each of these holds.

1. `reading` reads as one signed number through the reader of `lex_cell`.
2. `seen`, less the mark words that end it, is one number word, as clause 2 of the reading
   rule tells one, or one glyph alone. So a label word, a font code and two amounts that the
   cut put in one cell take no correction (VAL, "Two count cells in one lane").
3. For a number word, `reading` has the sign the word prints. So a correction never changes a
   sign OCR read.
4. When the word, less the marks at its end, reads as a number through the same reader,
   `reading` is another number. So a correction always changes what OCR read.

`keeps_digits` holds when each of these holds.

1. `seen`, less the mark words that end it, is one number word, or one confusable glyph
   alone, such as `D`. Decision 34 lets a plain reading read a lone `O` as 0, and this lets a
   correction read each confusable of clause 1 so.
2. `digits_kept(seen, reading)` holds. It is clause 1 of the reading rule and does not change.
3. `reading` has the sign the word prints, and no sign for a confusable alone.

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
| `(5,678)‡` | `(5,688)` | yes | no |
| `242,096 *` | `242,098` | yes | no |
| `.1,816,142` | `1,816,142` | yes | yes |
| `(4.920)` | `(4,920)` | yes | yes |
| `12.037.221` | `12,037,221` | yes | yes |
| `9.1,145` | `91,145` | yes | yes |
| `29.18` | `291.8` | yes | yes |
| `D` | `0` | yes | yes |
| `6B` | `68` | yes | yes |
| `63` | `63` | no, it confirms | |
| `1*` | `1` | no, it confirms | |
| `242,096 *` | `242,096` | no, it confirms | |
| `63` | `-63` | no, the sign | |
| `(63)` | `63` | no, the sign | |
| `(5,678)‡` | `5,678` | no, the sign | |
| `(6.436.292)` | `6,436,292` | no, the sign | |
| `Bob` | `808` | no, a label word | |
| `.-63` | `-63` | no, no number word | |
| `408,491,218 1,234` | `4084912181234` | no, two words | |
| `12 345` | `12,345` | no, two words | |
| `(cid:3)` | `5` | no, a font code | |
| `63` | `abc` | no, no number | |

**Shape 2, applying it** (`checkedtables/records.py`, `checkedtables/assemble.py`).
`reading_for` and `apply_reading` keep their names and their parameters, and a correction that
fails `correction_ok` is `reading_refused` as today. The loader calls `correction_ok` too and
refuses with `records_bad_value`, as today. Four things change.

- `apply_reading` gives `correction_ok` the cell's text less each mark of an `Amount` that
  ends it, with a space before the mark or none. Today it leaves out only a mark after a
  space, so `1*` took `1` as a correction.
- When the cell is an `Amount`, `apply_reading` also refuses a correction whose number is the
  number the cell prints, or has another sign, whatever the two texts are.
- `seen_value` reads that same text. So `(5,678)‡` gives -5,678, and a sum can be tried with
  the value OCR read.
- One function is new:

  ```python
  def correction_keeps_digits(amount: Amount) -> bool: ...
  ```

  It gives `keeps_digits` of that same text of a corrected `Amount` and the number the cell
  prints. It raises `ValueError` for an `Amount` that is not corrected, a bug of the caller.

`assemble` refuses one more correction as `reading_refused`, beside `_count_refusal`: one of
either kind whose reading prints another count of decimals than its column's `fmt.decimals`,
when that is not None. Each column of O-2 and O-3 declares `decimals=0`, so `12.037.221` reads
there as 12,037,221 and as nothing else. A plain reading keeps today's rule, under which no
column format applies.

**Shape 3, the sums** (`datadesk/core/checks/run.py`):

```python
def unproven_corrections(
    tables: Sequence[Table],
    checks: Sequence[CheckSet],
    report: CheckReport,
    declared: Collection[tuple[TableId, str]],
) -> tuple[Finding, ...]: ...
```

`declared` holds the table and the name of each column whose `ColumnSpec` declares its
decimals. `check_all` builds it from the columns of each table's era. For each corrected cell:

1. It stops when it is the total of a `FAIL`, or a `MISSING_TOTAL` reads it. This is today's
   rule.
2. An exact pass of the cell is a `PASS` of severity `BLOCK` and bound zero that reads it and
   fails with the value OCR read, as `_fails_as_read` tells it. A text that reads as no number
   fails every check. This is the pass that pins a cell under decision 46.
3. It stops when a `FAIL` of severity `WARN` reads it as a part and the cell has no exact pass.
   Today such a failure stops it always.
4. A cell that `correction_keeps_digits`, in a column of `declared`, needs no passing check.
   Any other needs a `PASS` that fails with the value OCR read, as today. So a correction in a
   cash column needs its sum whatever it changes, until the plan of the FY2008 cash cells
   settles those columns.

The finding stays `unproven_correction` with today's subject. A corrected part of a `BLOCK`
`FAIL` still stops its gate unless an acknowledgment covers the failure.

**Shape 4, the records.** Each of the 43 takes the place of the null `[[reading]]` of the same
id in its edition's file under `packages/datadesk/src/datadesk/data/records/qcmr/`, and keeps
its id, `doc_sha256`, table, page, box and `seen`. 38 are `[[correction]]` records with
`read_by = "owner"` and `read_on = 2026-12-21`. 5 are `[[reading]]` records of the number. Each
reason says what the crop shows, names by check and row each passing sum that reads the cell,
and quotes the question and his answer of "The owner's decision". The eight unsigned proposals
keep their null readings.

**Shape 5, the acknowledgment.** `data/acks/qcmr_obligations/qcmr_2008_12_31.toml` gains
`qcmr-obligations-fy2009-q2-total-general-fund-ytd-variance`, of kind `source_arithmetic`. It
expects the `departments_add_up` failure of `line=total_general_fund`, `ytd_variance`, with
residual -1 and each operand, P04's 0 among them. Its reason gives the sums of fact 5 and names
the acknowledgment of the target total. The Build session reviews it against a 300 dpi crop of
the total.

**Shape 6, the manifest note** (`datadesk/core/release/plan.py`). `_CORRECTED_NOTE` says today
that the scan's words "hold a look-alike digit or a point before the first digit", which is
false of P01's comma. It becomes "Rows whose value a named reader read on the page in place of
the scan's words, so printed holds those words, reading is corrected and review_id names the
record". The note counts 10 rows of O-2 and 28 of O-3, and still 10 of Table P-1 and 1 of the
Budget in Brief.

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
holds the cell's `doc_sha256`, page, box and `seen`.

## The check

Each test is written first and fails at `6cfc661`, unless its row says it passes with no edit.
One pull request owns every clause. The table holds when the owner says yes to each of
"Questions for the owner".

| Clause | What it says | The test that proves it |
| --- | --- | --- |
| S1 | A plain reading keeps its rule. | Pass with no edit: `test_transliteration_refuses_a_digit_swap`, `test_the_reading_rule_gives_each_result_of_section_16_2` and `test_confusable_glyphs_are_pinned` in `packages/checkedtables/tests/test_lex.py`, `test_a_reading_cannot_change_a_digit` in `test_records.py`, and `test_a_reading_that_swaps_a_look_alike_digit_is_refused_at_load` in `packages/datadesk/tests/shell/test_load_records.py`. |
| S2 | A correction reads one number word or one glyph as another number, and keeps the sign of a number word, or drops the minus that leads it and changes nothing else (decision 69). | In `test_lex.py`: `test_a_correction_gives_each_result_of_its_rule` holds the third column of shape 1's table. `test_a_correction_never_confirms_what_ocr_read_and_changes_a_sign_only_by_dropping_a_minus`, a Hypothesis test over number words, lone glyphs, label words and pairs of words, each with and without marks at its end, holds the four rules of `correction_ok` for every pair it passes. Four tests go with the rule they prove, and the `corrections` strategy with them: `test_the_look_alike_digits_are_pinned`, `test_a_correction_may_drop_one_point_that_ocr_read_before_the_first_digit`, `test_a_correction_keeps_the_sign_the_point_and_every_other_digit` and `test_a_lead_point_adds_only_the_unchanged_reading_and_only_before_a_digit`. |
| S3 | `keeps_digits` tells a correction of one number word, or of one confusable alone, that changes no digit and no sign. | In `test_lex.py`: `test_keeps_digits_gives_each_result_of_its_rule` holds the last column of shape 1's table for each pair that `correction_ok` passes, and requires no of `Bob` as `808` and of `408,491,218 1,234` as `4084912181234`, which `digits_kept` passes. `test_a_correction_that_keeps_its_digits_prints_the_digit_glyphs_ocr_saw`, a Hypothesis test, holds for every pair it passes that `digits_kept` passes, that `seen` is one number word or one confusable, and that the reading has the sign the word prints. |
| S4 | The kit applies a correction of either kind, refuses one that confirms an `Amount` or changes its sign, but for a minus that it drops (decision 69), and tells the gate which kind it is. | In `test_records.py`: `test_a_correction_that_changes_another_digit_is_refused` becomes `test_a_correction_that_changes_another_digit_is_applied`. `test_a_correction_of_an_unreadable_cell_that_fails_its_rule_is_refused` keeps its name, with a label word and with two amounts in one cell. `test_a_correction_that_confirms_an_amount_with_a_mark_is_refused` applies `1*` as `1`. `test_a_correction_that_changes_the_sign_of_an_amount_is_refused` applies `(5,678)‡` as `5,678`. `test_seen_value_reads_a_cell_less_a_mark_with_no_space` requires -5,678 of `(5,678)‡` corrected to `(5,688)`. `test_a_corrected_amount_tells_whether_it_keeps_its_digits` covers a cell with marks, a negative cell and a cell that is not corrected. The other tests of a correction there pass with no edit. |
| S5 | A correction of either kind prints the decimals its column declares. | In `packages/checkedtables/tests/test_assemble.py`: `test_a_correction_prints_the_decimals_its_column_declares`. In a money column of `decimals=0`, `1.816` as `1,816` and `63` as `53` apply, and `1.816` as `18.16` and `63` as `5.3` are `reading_refused`. In a column of one decimal, `29.8` as `29.6` and `63` as `5.3` apply, and `29.8` as `298` is refused. A column whose decimals is None refuses none of them. `test_a_correction_in_a_count_column_is_applied` passes with no edit. |
| S6 | The kit's shape does not change: no type gains a field, no closed list a member and no function a `bool` parameter. | Pass with no edit, in `packages/checkedtables/tests/test_library_shape.py`: `test_kit_dataclass_fields_are_pinned`, `test_closed_lists_are_pinned` and `test_no_bool_parameters_and_at_most_four`. |
| S7 | The loader reads a correction of either kind and refuses what is none. | In `test_load_records.py`: `test_a_correction_that_keeps_every_digit_or_changes_another_or_adds_a_sign_is_refused` becomes `test_a_correction_that_confirms_or_changes_the_sign_or_reads_a_label_or_two_words_is_refused`, each `records_bad_value`. `test_a_correction_of_either_kind_loads` loads `(4.920)` as `(4,920)` and `4` as `0`. |
| S8 | A correction that keeps its digits needs no passing sum, where its column declares its decimals. | In `packages/datadesk/tests/core/test_check_run.py`: `test_a_correction_that_keeps_its_digits_needs_no_passing_check`, once read by no result and once by a `MISSING_OPERAND` alone. `test_a_correction_that_keeps_its_digits_is_stopped_as_the_total_of_a_fail_and_by_a_missing_total`. `test_a_correction_that_keeps_its_digits_needs_a_pass_where_the_column_declares_no_decimals`: `29.18` as `291.8`, in a column outside `declared`, is `unproven_correction`. `test_a_correction_of_a_lone_glyph_that_is_no_confusable_needs_a_pass`: `t` as `0` that no result reads is `unproven_correction`. In `tests/test_cash_checks.py`, `test_a_cash_correction_that_moves_a_point_needs_a_pass`: on a scanned cash page of the fixtures, through `check_all`, a correction planted in memory that keeps its digits and moves a point, with the checks that read its cell taken out, is `unproven_correction`. |
| S9 | A correction that changes a digit is proven as before. | `test_a_pass_proves_a_corrected_part_only_when_the_value_ocr_read_fails_it` and `test_a_pass_proves_a_corrected_total_only_when_the_value_ocr_read_fails_it` in `test_check_run.py` pass with their cases as they are, and their helper `unproven_of` gains the new argument alone. New there: `test_a_pass_proves_a_corrected_cell_with_a_mark_only_when_the_value_ocr_read_fails_it`, with `(5,678)‡` corrected to `(5,688)` under a `PASS` that -5,678 passes too. Pass with no edit, in `tests/test_positions_checks.py`: `test_a_correction_that_no_result_reads_stops_its_edition`, `test_a_correction_that_no_passing_check_reads_stops_its_edition`, `test_a_correction_in_a_pass_and_in_a_covered_fail_stops_its_edition`, `test_a_correction_in_a_pass_and_in_a_covered_missing_total_stops_its_edition`, `test_a_corrected_part_of_a_covered_fail_passes_its_gate`, `test_a_corrected_part_of_an_open_fail_stops_its_edition`, `test_a_corrected_part_of_a_covered_fail_that_no_pass_reads_stops_its_edition` and `test_the_corrections_of_fy2008_q2_are_the_owner_s_ten`. In `tests/test_bib_history_scans.py`: `test_the_owner_s_correction_is_read_by_three_passing_checks_alone`. |
| S10 | A failing `WARN` sum stops a corrected part unless an exact pass proves the cell. | In `test_check_run.py`: `test_a_warn_fail_stops_a_corrected_part_that_no_exact_pass_proves`, once with no `PASS`, once with a `PASS` under `PerOperand` and once with a `WARN` `PASS` of bound zero, and `test_a_warn_fail_does_not_stop_a_corrected_part_that_an_exact_pass_proves`. In `tests/test_positions_checks.py`, `test_a_corrected_part_of_a_warn_fail_stops_its_edition` becomes `test_a_corrected_part_of_a_warn_fail_passes_when_an_exact_pass_proves_it`: with `all_funds_total` at `WARN`, the three corrected totals give no `unproven_correction`, and each is read by a `BLOCK` `PASS` of bound zero that the test names. |
| S11 | The 43 records are the owner's, each where its null reading stood, and no other line of the 12 files changed. | In a new `tests/test_signed_cells.py`, which reads the records alone and runs in CI: `test_the_signed_cells_are_the_owner_s_43` requires the 38 corrections and the 5 readings of "The records" by id, `seen` and reading, each correction with `read_by` `owner` and `read_on` December 21, 2026. `test_each_signed_record_stands_where_its_null_reading_stood` pins, for each of the 43 ids, the records file, `doc_sha256`, table, page, box and `seen` of the null reading at `6cfc661`, as literals the build takes from that commit. `test_each_signed_record_says_why` requires in each reason the question and his answer, and the check and row of each passing sum that "The records" names for the cell. `test_the_corrections_of_the_two_tables_are_the_38` requires no other correction of O-2 or O-3. `test_the_rest_of_the_twelve_records_files_is_as_it_was` pins the sha256 of each file's text less the 43 records, which the build takes at `6cfc661` less the 43 null readings. `test_the_eight_unsigned_proposals_keep_their_null_readings` names P07 to P09, P40, P41, P42, P44 and P48 by record id. The Build session reads what each reason says of the crop against the cell's sign-off sheet, and the pull request says so. |
| S12 | Each signed cell is read by the check results of "The records", and by no other. | In `tests/test_signed_cells.py`, on the held reports: `test_each_signed_cell_is_read_by_the_results_of_the_plan` requires of each of the 43 the whole set of results that read it, each by check id, row, column, total or part, severity, outcome and bound. So it pins the residual 655,000 of P30's `WARN` failure, the residual -1 of P04's `BLOCK` failure, and the `MISSING_OPERAND` results of P17, P20, P21, P39, P45 and P46. `test_each_signed_cell_that_changes_a_digit_has_an_exact_pass` requires of each of the 14 a `BLOCK` `PASS` of bound zero, which also fails with the value OCR read for the seven whose text reads as a number: P04, P16, P17, P23, P24, P34 and P35. `test_no_check_that_reads_a_signed_cell_has_a_tolerance` requires bound 0 of every result that reads one. |
| S13 | FY2009 Q2's variance total is one off as its target total is, and the acknowledgment covers it. | `test_the_variance_total_of_fy2009_q2_is_one_off_as_its_target_total_is` in `tests/test_signed_cells.py`: the failure of fact 5 with residual -1, covered by the acknowledgment of shape 5; P04's 0 among its operands; a `PASS` of the total row's `ytd_variance` and of `departments_add_up` of `ytd_actual`; and the failure of `ytd_target` with residual -1 under its own acknowledgment. |
| S14 | Every gate stands as it stood. | `test_the_gates_of_the_twelve_editions_pass_with_the_signed_cells` in `tests/test_signed_cells.py`: 23 of the 24 gates pass with no `unproven_correction`, and O-2 of FY2008 Q1 fails with the findings it has at `6cfc661`. `test_every_edition_of_every_dataset_releases` in `tests/test_qcmr_release_plan.py` passes with no edit. |
| S15 | The release holds each signed value, marked, and changes no other value. | In `tests/test_signed_cells.py`, on the rows the plan's Parquet file and CSV file each read back: `test_the_rows_of_the_signed_cells_carry_their_value_and_their_record` requires of each of the 43 its signed value, the text Textract read as `printed`, its record's id, and the reading `corrected` for the 38 and `reviewed` for the 5. `test_the_rows_of_the_signed_cells_carry_their_proof` pins each proof as a literal: `acknowledged` for P04, `unchecked` for P45 and P46, and `arithmetic` for the other 40. `test_the_signed_records_change_43_values_and_no_other` plans the rows of O-2 and O-3 of the 12 editions twice, once with the 43 records and once with a null reading in the place of each, and requires of `diff_rows` 43 changed values, each of a signed cell from no value to its signed value, and nothing in its other four lists. O-2 keeps 58,164 rows and O-3 keeps 153,494. |
| S16 | The manifest note on corrected rows is true of every corrected row, with its count. | `CORRECTED_NOTE` in `tests/test_positions_release_plan.py` takes the words of shape 6, and `test_the_notes_count_the_blank_and_the_corrected_rows` there keeps the count 10. `test_the_notes_of_the_two_tables_count_their_corrected_rows` in `tests/test_signed_cells.py` requires the note with 10 for O-2 and with 28 for O-3. |
| S17 | Each sentence of the design, the docstrings, the messages and the rules that this changes is true. | The sentences are listed under "The design". Codex reads each against the code. |

Two clauses are proven by a run that the pull request quotes.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| S18 | The data of the other three datasets is as the release as built. | The dry run at the verified head prints for the nine files of `qcmr_cash`, `qcmr_positions` and `bib_obligation_history` the shas of "The release". |
| S19 | The new release follows the one before it and changes the 43 values alone. | The plan the `--publish` run printed names the previous release, 74, 74 and 75 editions of the three tables of step 8, and the six files of O-2 and O-3 with the shas of the dry run at the verified head. After the release as built, its diff is `added 0, removed 0, value changed 43, entity changed 0, key changed 0`. The run was given the diff's sha with `--accept-diff`. It ends with `released <id>: the pointer names it`. |

## The pull request

One pull request, `step-08/m-signed-cells`, on `main`:
`feat(datadesk): publish the owner's readings of 43 scanned cells of Tables O-2 and O-3`. This
plan is its first commit. One Build session on Opus builds it, tests first, and Codex verifies
and reviews it with `codex-review pr signed-scan-cells main`. Its commits go in this order, each
with the gates passing: the kit with the loader's message and tests (shapes 1 and 2, S1 to S7),
the gate (shape 3), then the records, the acknowledgment and the note with every pin they move
(shapes 4 to 6).

Files it may touch:

- `packages/checkedtables/src/checkedtables/`: `lex.py`, `records.py`, `assemble.py`, the
  docstring of `Reading` in `cells.py`, and their tests.
- `packages/datadesk/src/datadesk/`: `core/checks/run.py`, `shell/loaders/records.py`,
  `core/release/plan.py` for shape 6, the docstring of `reading` in `core/release/rows.py`,
  and their tests. `core/release/proof.py` and `core/release/provenance.py` only when a test
  of S15 shows that a corrected cell with no passing check needs it.
- Data: the records files of the 12 editions under `data/records/qcmr/`, of September 30, 2007,
  December 31, 2008, June 30, 2009, September 30, 2009, December 31, 2009, March 31, 2010,
  September 30, 2010, December 31, 2010, September 30, 2011, March 31, 2012, September 30, 2013
  and December 31, 2013. `data/acks/qcmr_obligations/qcmr_2008_12_31.toml`. `data/catalog.toml`
  only where a note counts cells that this changes.
- Tests under `tests/`: the new `test_signed_cells.py`, `test_positions_checks.py` for S10,
  `test_cash_checks.py` for S8, `test_positions_release_plan.py` for S16, and each pin that
  the 43 values or the note's words move in `test_obligations_checks.py`,
  `test_personal_services_checks.py`, `test_qcmr_obligations.py`,
  `test_qcmr_personal_services.py`, `test_qcmr_release_plan.py`, `test_held_reports.py`,
  `test_catalog_data.py`, `test_evidence.py` and `golden/canary_manifest.json`. A pin moves
  only by a signed cell, by a sum that a signed cell lets run, or by the words of shape 6, and
  the pull request lists each.
- Docs: `docs/design.md`, `docs/deviations/step-08.md`, `docs/progress.md`,
  `docs/followups.md`, `docs/plan-notes.md`, and under `docs/evidence/` the lines of
  `resolved/qcmr_obligations.tsv`, `resolved/qcmr_personal_services.tsv` and
  `crops/qcmr_resolved.tsv` that name a signed cell.

No word fixture changes and none is regenerated. No run calls Textract, and none writes to a
bucket before the owner's go. Nothing under `../gov-budget-data` is touched.

A worktree has no `.env`. The tests of S12 to S16 that read the held reports, `datadesk
readings` and each release run are run from the worktree's root with `--env-file
/Users/nhand/DataProjects/phillyledger/.env`, and the held tests also need
`DATADESK_HELD_PDFS`. The Build session runs one heavy run at a time, and the pull request
quotes pytest's summary line with none skipped.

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
   him the lines of S18 and S19.
6. It publishes only on his go typed in that session, with `--accept-diff` and the sha of the
   dry run's diff.

Each release run needs the four `DATADESK_R2_*` variables and `DATADESK_R2_RELEASE_BUCKET`. A
dry run only reads the two buckets. A `--publish` run stages the plan in the archive bucket,
writes the release bucket and moves the pointer, and his go of step 2 or of step 6 covers
those writes of that run and no other.

The nine files of S18, as the dry run of fact 9 printed them:

- `bib_obligation_history.checks.parquet`: `bbb083557ae4ae893f6952073f65eb5913df99f05b57b6e2696a2f068ef911ea`
- `bib_obligation_history.csv`: `96250dbcabb6d74d1a2c610a1c03164b2c2c7a0727e8e8ac48ab5293f5cfcbb8`
- `bib_obligation_history.parquet`: `ac0d3c35cb918227c3dc0ae78502a44246a7089a19acae320823d3c1ba16d4d8`
- `qcmr_cash.checks.parquet`: `7d0917f0b9be7187b79cc9fabd16f56154749090a6a4cd4bc9623bad36138c8f`
- `qcmr_cash.csv`: `11146dc5606eaf03e1679500c33ecda4c50a672cd34934826861d1c39fe1dde4`
- `qcmr_cash.parquet`: `b6a69dbb0a2a829aeda404a2d73a5b6684e5f2ab93696fe714bd9064ae9d1d7f`
- `qcmr_positions.checks.parquet`: `dde879ce6d68cb10e9a92fe26c6cf9f37490ed778c7174b3b563fab521d593d8`
- `qcmr_positions.csv`: `b1007c7742ae9ea67c3dd9565bda7a164bdcfeb5e8fa592e7cf7b5cc8e39e0c9`
- `qcmr_positions.parquet`: `62d89b822244941de5c1569c63c020ffe7de34387e46faa7d8b22703f7659ffb`

The manifest is not among them, since shape 6 changes the words of one note of
`qcmr_positions` and of `bib_obligation_history`.

If the release as built is not published by step 5, the dry run of this plan is the first
release of the three tables. S19's diff is then `added 259791, removed 0, value changed 0,
entity changed 0, key changed 0`, and the third test of S15 alone shows the 43 values.

## The design

These sentences change in the same pull request.

- `docs/design.md`, section 16.4. The opening and clause 2 state shape 1 in place of the
  look-alike digits and the lead point. Clause 3 states shape 2. Clause 4 states shape 3. The
  section says that decision 49 replaces the second and the fourth of the five limits of
  decision 36, as far as the owner's answer to this plan's questions goes.
- `docs/design.md`, section 16. A row for decision 49 holds the question and the answer of
  "The owner's decision" and what he was shown, and then, marked as worked out after he
  answered, the rule of this plan. His answer to the questions below goes in the same row with
  the hub's words.
- `docs/design.md`, each other statement of the old rule: the sentence on `CorrectedReading`
  in section 2.1, the block of `LOOK_ALIKE_DIGITS` and `correction_ok` in section 3.1, the
  comment on `unproven_correction` in section 3.2, the manifest note in section 3.3, the row
  of `unproven_correction` in section 9, and the rows of `lex.py` and `records.py` in section
  12.1.
- The docstrings of `correction_ok`, `CorrectedReading`, `apply_reading`, `seen_value`,
  `unproven_corrections` and `check_all`, of `Reading` in `cells.py` and of `reading` in
  `core/release/rows.py`, and the module docstring of `checkedtables/records.py`.
- The two messages that say a correction "changes more of" its text "than look-alike digits",
  in `shell/loaders/records.py` and in `checkedtables/records.py`.
- `docs/deviations/step-08.md`: a new entry for the rule, and "The proposed corrections, and
  the null readings that name a number" says which 43 are records and which 8 wait.
- `docs/followups.md`: the five blank cells of fact 10 and the three of FY2008 Q2.
- `docs/plan-notes.md`: the note of risk 1 for the plan of the FY2008 cash cells.
- `docs/progress.md`: the note every session needs on what a correction may be.

## Questions for the owner

The hub asks these with the plan, and one go answers them all. The check table and the release
assume a yes to each. If he strikes one, the cells that need it keep their null readings.
Before the build the hub then reruns the probe of fact 3 on the cells that stay and revises
S11 to S16, S19 and, where P04 goes, shape 5.

1. **Any digit, when a sum proves it.** One limit he was shown for decision 36 reads "It may
   only swap digits that ink fill makes look alike, such as 5 and 6." Ten of the 43 read a 0
   where Textract read a 1, a 4, a comma, a `t` or an `a`. Each is proven by a passing sum of
   its own row. Recommended: yes.
2. **No sum, when the scan read every digit.** Another limit reads "The corrected value must
   make the page's sums hold, or the report is stopped." 24 of the 43 keep every digit the scan
   read and change a point, a comma or a letter that stands for a digit. The text the scan read
   is one number, and its column prints whole numbers, so the digits leave one value. A passing
   sum reads 22 of them anyway. No sum can run on P45 and P46 until other blank cells of their
   columns are read, so the two would publish as his reading with the proof `unchecked`.
   Recommended: yes, since he signed both as "read and not proven".
3. **A failing warning sum.** P30 is proven by its row, and the parent line of its block fails
   against its divisions in 8 of 11 columns without it (fact 6). The rule would let a failing
   `WARN` sum pass a correction that an exact sum proves. Recommended: yes.

## Calls the owner may overturn

- **The acknowledgment of fact 5.** P04 publishes only with it. Without it P04 keeps its null
  reading and FY2009 Q2 publishes as today.
- **Five of the 43 are readings and not corrections.** Today's rule takes them, and a reading
  that confirms what OCR read is no correction.
- **The 43 follow the release as built.** They could wait in one release with it.
- **The decimals test of shape 2 and the declared columns of shape 3.** They are what lets a
  reading that keeps its digits go without a sum, and the owner was not asked about them.
- **A confusable alone.** Shape 1 lets a correction read a `B`, a `D` or a `Q` that stands
  alone as its digit with no sum. Decision 34 covered a lone `O` in a plain reading.
- **The words of the manifest note** of shape 6, which every release with a corrected row
  prints.

## Risks to probe

1. **A sum with a tolerance.** Step 8 built a `PASS` under `PerOperand` to prove a correction
   when the value OCR read fails it, and this plan leaves that as it is. With any digit allowed,
   a sum that allows 0.65 can pass two readings of one cell. No check with a tolerance reads
   any of the 43, and S12 pins that. The plan of the FY2008 cash cells decides what such a
   `PASS` proves, and `docs/plan-notes.md` says so. Stop and report if a signed cell is read by
   a check with a bound above zero.
2. **The proof of a signed cell.** The plan took the proofs of S15 from `_proven` and the
   results of "The records", and ran none. No corrected cell has reached `proof_of` without a
   `PASS`. Probe `verify_cell_provenance` and the release's rows with P45 and P46 first. If a
   proof is not the one S15 names, stop and report.
3. **The text of the number a cell prints.** `correction_keeps_digits` needs the digits and the
   sign of an `Amount`'s `Decimal`. Probe a negative number, a zero and a number with a
   trailing zero, such as -55,000.
4. **The three corrected totals of S10.** The plan read that Table P-1's sums are `BLOCK` with
   bound zero and did not run it. If one is not, the test of S10 keeps its old result for that
   cell.
5. **The old release.** It holds P01 to P06 at 0, and its O-2 holds no division row and no O-3
   of these editions. Probe what `tests/test_evidence.py` asks of a line of
   `docs/evidence/resolved/qcmr_obligations.tsv` whose cell goes from a null reading to a value
   the old release agrees with.
6. **Notes and pins that count cells.** The catalog notes and the tests of step 8 may count
   null readings of the two tables. Each count moves by the signed cells of its edition and by
   nothing else.
7. **BIB-Q66 and the ten of Table P-1.** Their gates, their proofs and their data files do not
   change (S9, S18). BIB-Q66 keeps its digits and its three passing checks still read it. The
   plan did not read whether its column declares its decimals, and it passes either way, since
   its text reads as no number.
8. **A mark that is a raised digit.** `lex_cell` also takes a small raised digit after a
   number as a mark, by its size. The loader sees two texts and cannot tell one, so a record
   whose `seen` ends in such a word is refused at load, as today. Probe that
   `apply_reading` and `seen_value` leave out every mark `lex_cell` took, of each kind.
9. **The cash test of S8.** The plan did not pick its fixture. `tests/test_cash_checks.py`
   reads scanned cash pages from `packages/datadesk/tests/fixtures/scans`, and
   `tests/test_positions_checks.py` shows how a test plants a correction and takes a check out.

## Verification

`just gates` passes at the head. Codex runs `codex-review pr signed-scan-cells main` once, the
blocking findings go to one fix round, and Codex reads the fix diff. A fresh Fable delegate
reads the whole diff once. The pull request quotes the held run of S12 to S16, the dry run of
S18 and, after the owner's go, the publish run of S19.

## Codex review

Codex reviewed the plan at `64702c3` (`.codex-review/signed-scan-cells-plan-64702c3a.md`) and
gave twelve findings. The hub confirmed each, by rerunning its probe or by reading the lines it
cites, and revised the plan for each. None was dropped.

1. **Labels and two amounts as unchecked corrections.** `digits_kept("Bob", "808")` holds, and
   so does a text of two amounts. Shape 1 now takes one number word or one glyph alone, so
   neither is a correction of any kind (S2, S3, S4, S7).
2. **The no-sum rule in cash.** Cash columns declare no decimals, so `29.18` as `291.8` kept
   its digits and needed no sum. Shape 3 now gives the rule to declared columns alone (S8).
3. **A mark with no space.** `1*` as `1` confirmed, and `(5,678)‡` as `5,678` changed the sign.
   Rules 3 and 4 of shape 1, `apply_reading` and `seen_value` now leave out the mark (S4, S9).
4. **A fourth test of the old rule.** S2 names it and the strategy it uses, and the kit's
   commit holds the loader's tests.
5. **The decimals test on a changed digit.** S5 now tries both kinds on both sides.
6. **Where a record stands.** S11 pins each record's file, sha, table, page, box and `seen`,
   and what its reason holds.
7. **Results that are no pass.** S12 pins every result that reads a signed cell.
8. **Other statements of the old rule, and the manifest note.** "The design" lists them, shape
   6 rewords the note, and S16 pins it.
9. **The release diff.** S19 pins all five counts, the editions and the six files, and S15
   proves that the 43 values are the only change.
10. **The five readings in the release.** S15 pins the value, text, record and proof of all 43.
11. **A struck recommendation.** "Questions for the owner" says what the hub then revises.
12. **The release runs' settings.** "The pull request" and "The release" name them.
