# The score of the panel rule

3 models and a digit classifier each read an image of a scanned cell, and the text that OCR read is one more read. The rule picks the cell's value from those reads and grades it. This page scores the readers and the rule on cells whose value an exact sum proves. `datadesk panel score` counted every number here from the files of `docs/evidence/panel/`, the records and the checks.

## The 600 scored cells

A correction gives the value of each `misread` cell. In each other cell OCR read a word under the confidence floor, or a record gives the value. A `number` has several digits and a `digit` has one. The groups named for a year hold cells of `qcmr:2007-09-30:none` and `qcmr:2007-12-31:none`.

The cells were chosen because they are hard and a sum proves them. They are not a random sample, so no count here is a rate for all scanned cells. They were split into two halves before any model read one.

| Group | Sets the thresholds | Scores the rule |
|---|---|---|
| `misread` | 32 | 32 |
| `number_fy2008` | 134 | 134 |
| `number_later` | 97 | 96 |
| `digit_fy2008` | 20 | 20 |
| `digit_later` | 18 | 17 |
| all | 301 | 299 |

| Edition | `bib_history` | `qcmr_cash_lifecycle` | `qcmr_obligations` | `qcmr_personal_services` | `qcmr_positions` |
|---|---|---|---|---|---|
| `bib:2011-06-30:adopted` | 3 | 0 | 0 | 0 | 0 |
| `bib:2014-06-30:adopted` | 3 | 0 | 0 | 0 | 0 |
| `qcmr:2007-09-30:none` | 0 | 2 | 43 | 111 | 5 |
| `qcmr:2007-12-31:none` | 0 | 0 | 48 | 100 | 38 |
| `qcmr:2008-03-31:none` | 0 | 0 | 0 | 7 | 1 |
| `qcmr:2008-06-30:none` | 0 | 0 | 0 | 6 | 3 |
| `qcmr:2008-09-30:none` | 0 | 0 | 2 | 8 | 0 |
| `qcmr:2008-12-31:none` | 0 | 0 | 6 | 8 | 1 |
| `qcmr:2009-03-31:none` | 0 | 2 | 1 | 12 | 0 |
| `qcmr:2009-06-30:none` | 0 | 0 | 1 | 7 | 3 |
| `qcmr:2009-09-30:none` | 0 | 0 | 0 | 10 | 3 |
| `qcmr:2009-12-31:none` | 0 | 1 | 1 | 4 | 4 |
| `qcmr:2010-03-31:none` | 0 | 0 | 1 | 9 | 1 |
| `qcmr:2010-06-30:none` | 0 | 0 | 1 | 12 | 2 |
| `qcmr:2010-09-30:none` | 0 | 0 | 9 | 28 | 2 |
| `qcmr:2010-12-31:none` | 0 | 0 | 2 | 4 | 0 |
| `qcmr:2011-03-31:none` | 0 | 0 | 0 | 6 | 2 |
| `qcmr:2011-06-30:none` | 0 | 0 | 0 | 0 | 1 |
| `qcmr:2011-09-30:none` | 0 | 0 | 1 | 7 | 4 |
| `qcmr:2011-12-31:none` | 0 | 0 | 1 | 10 | 4 |
| `qcmr:2012-03-31:none` | 0 | 0 | 2 | 15 | 5 |
| `qcmr:2012-06-30:none` | 0 | 0 | 0 | 1 | 1 |
| `qcmr:2012-09-30:none` | 0 | 0 | 0 | 1 | 1 |
| `qcmr:2012-12-31:none` | 0 | 0 | 1 | 3 | 2 |
| `qcmr:2013-03-31:none` | 0 | 0 | 0 | 4 | 3 |
| `qcmr:2013-06-30:none` | 0 | 0 | 2 | 4 | 0 |
| `qcmr:2013-09-30:none` | 0 | 0 | 0 | 3 | 0 |
| `qcmr:2013-12-31:none` | 0 | 0 | 1 | 0 | 0 |

## The thresholds

The rule grades a cell `agreed` when it is not `proven`, one candidate alone has support and no sum that reads the cell fails with it. A candidate has support when enough other reports print it, or when every read that the setting asks gives it. A value that the reads support and too few reports print also needs the classifier's consent, which it has when the classifier's best digits give the same value. Without the consent the cell keeps the value and is `uncertain`. A cell that is neither `agreed` nor `proven` is `uncertain` when it has a candidate. A cell with no candidate stays blank and has no grade.

Each of the 32 settings ran on the first half of the cells. The tables by reader, by grade and by pair of digits leave that half out. The pick has the fewest wrong `agreed` cells, then the most cells whose candidates hold the proven value, then the most `agreed` cells. On a tie the setting whose classifier leaves the most digits open comes first, since a sum can only choose among what a read allows, and then the strictest. The table lists the settings from the strictest. The pick is `models` for the reads, 2 for the reports and `open_2` for the classifier. With it 0 of 180 `agreed` cells are wrong, and the candidates of 300 cells hold the proven value.

- **Reads.** `models` asks every read of each model to give the value with no digit left open. `models_ocr` asks OCR too, `models_ink` the classifier, and `all` both. The consent asks the classifier at every setting, so `models_ink` and `all` ask it twice, and the pick passes over them.
- **Reports.** This many other reports must print the value, where the reads do not agree on it.
- **Classifier.** At `rank` it only ranks the candidates of an uncertain cell and gives its consent, so where the setting asks for its read, no cell is `agreed` by reads. At `best` its best digits are one more read. At `open_3` and `open_2` that read also stays open to each other digit with that many of its 9 votes.

| Reads | Reports | Classifier | Wrong `agreed` | Hold the value | `agreed` |  |
|---|---|---|---|---|---|---|
| all | 2 | rank | 0 | 298 | 73 |  |
| all | 2 | best | 1 | 298 | 173 |  |
| all | 2 | open_3 | 0 | 300 | 174 |  |
| all | 2 | open_2 | 0 | 300 | 173 |  |
| all | 1 | rank | 0 | 298 | 75 |  |
| all | 1 | best | 1 | 298 | 173 |  |
| all | 1 | open_3 | 0 | 300 | 174 |  |
| all | 1 | open_2 | 0 | 300 | 173 |  |
| models_ink | 2 | rank | 0 | 298 | 73 |  |
| models_ink | 2 | best | 1 | 298 | 181 |  |
| models_ink | 2 | open_3 | 0 | 300 | 182 |  |
| models_ink | 2 | open_2 | 0 | 300 | 181 |  |
| models_ink | 1 | rank | 0 | 298 | 75 |  |
| models_ink | 1 | best | 1 | 298 | 181 |  |
| models_ink | 1 | open_3 | 0 | 300 | 182 |  |
| models_ink | 1 | open_2 | 0 | 300 | 181 |  |
| models_ocr | 2 | rank | 1 | 298 | 173 |  |
| models_ocr | 2 | best | 1 | 298 | 173 |  |
| models_ocr | 2 | open_3 | 0 | 300 | 173 |  |
| models_ocr | 2 | open_2 | 0 | 300 | 173 |  |
| models_ocr | 1 | rank | 1 | 298 | 173 |  |
| models_ocr | 1 | best | 1 | 298 | 173 |  |
| models_ocr | 1 | open_3 | 0 | 300 | 173 |  |
| models_ocr | 1 | open_2 | 0 | 300 | 173 |  |
| models | 2 | rank | 1 | 298 | 180 |  |
| models | 2 | best | 1 | 298 | 180 |  |
| models | 2 | open_3 | 0 | 300 | 180 |  |
| models | 2 | open_2 | 0 | 300 | 180 | picked |
| models | 1 | rank | 1 | 298 | 180 |  |
| models | 1 | best | 1 | 298 | 180 |  |
| models | 1 | open_3 | 0 | 300 | 180 |  |
| models | 1 | open_2 | 0 | 300 | 180 |  |

The way of picking changed too, after the results had been seen. If the pick passed over no setting, another would have been picked: `models_ink` for the reads, 2 for the reports and `open_3` for the classifier, with 182 `agreed` cells against 180. On the second half it gives 281 of the 299 cells the proven value, and the pick 284. It was passed over after both counts had been seen.

This table gives the second half at each choice of reads, from the strictest, with the picked reports and classifier. No count of that half goes into the pick. A stricter choice can leave fewer wrong `agreed` values and more wrong values among the uncertain ones.

| Reads | `agreed` | Wrong `agreed` | `uncertain` | Wrong `uncertain` | Right in all |
|---|---|---|---|---|---|
| `all` | 177 | 0 | 122 | 18 | 281 |
| `models_ink` | 180 | 0 | 119 | 18 | 281 |
| `models_ocr` | 181 | 0 | 118 | 15 | 284 |
| `models` | 184 | 0 | 115 | 15 | 284 |

The rule changed once after a first score of these cells, and the owner said yes to both changes. The classifier now ranks the candidates of an uncertain cell before the models do, and the first half alone led to that. A point before three digits now reads as a comma in a column of whole numbers, and cells of both halves showed the need. The second half had been counted under the earlier rule. No setting was picked from it. The notes of the build under `docs/deviations/` give the counts.

The rule changed a second time after the owner had approved it. A tie now goes to the setting whose classifier leaves the most digits open, and a value that the reads agree on now needs the classifier's consent. Both changes, and the way of picking that goes with them, were chosen after the reads of these cells and of the second and third batches had been seen. So neither half is an untouched check any more. The owner said yes to both changes and was then asked about the settings that the pick passes over.

## Each reader and the rule

The other half has 299 cells. A reader is right when it gives the proven value with no digit left open. It allows the value when it gives it or leaves it open. It is sure and wrong when it gives another value with no digit left open. The rest of its reads give no value, or leave a digit open and rule the proven value out.

The rule is right when its value is the proven one, whatever the grade. It allows the value when a candidate is the proven one, and it is sure and wrong when it grades another value `agreed`.

OCR's row follows from how the cells were chosen and does not show how well OCR reads. The `misread` cells are the ones whose text a record had to correct, and in the other groups no digit that it read is wrong.

A reader is asked to read what is inside the box that OCR drew round the cell. So no reader is asked for a digit that OCR left out of the box, and no count here shows how often that happens.

|  | Right | Allows the proven value | Sure and wrong |
|---|---|---|---|
| gpt-6.3-astra, read 1 | 213 | 233 | 54 |
| gpt-6.3-astra, read 2 | 218 | 233 | 47 |
| gpt-6.2-sol, read 1 | 224 | 227 | 70 |
| gpt-6.2-sol, read 2 | 219 | 227 | 69 |
| claude-opus-5-6, read 1 | 196 | 287 | 7 |
| claude-opus-5-6, read 2 | 196 | 290 | 4 |
| OCR | 273 | 273 | 16 |
| the digit classifier, `best` | 259 | 259 | 23 |
| the digit classifier, `open_3` | 239 | 269 | 9 |
| the digit classifier, `open_2` | 218 | 277 | 3 |
| the rule | 284 | 299 | 0 |

## The rule by grade

| Grade | Cells | The value is right | The candidates hold the proven value |
|---|---|---|---|
| `agreed` | 184 | 184 | 184 |
| `uncertain` | 115 | 100 | 115 |
| no candidate, so blank | 0 | 0 | 0 |

In 100 of the 115 uncertain cells the value is the proven one. The candidates of 115 of the 115 uncertain cells hold the proven value (100.0%). The value of an uncertain cell is the one that its reads agree on, where only the classifier's consent is missing, and otherwise the candidate that ranks first. In 94 of the 115 cells it is the value that the classifier's best digits give, and 80 of those 94 are right.

These cells were ranked with no sum, since their sums were kept from the rule. A released uncertain cell is ranked by its sums first, so its share is not measured here. No cell here takes `proven`, which rests on a sum, so this page does not measure how often that grade is right. A sum with a tolerance proves a value against the other candidates alone, so it can also pass with a value that no read allows.

## Pairs of digits

Under each pair is the count of its printed digits that the reader gave as the other digit of the pair, out of all of its printed digits that were compared. A digit in two pairs counts in both. The next column counts the digits given as a digit that no pair here joins to them, out of every digit compared. The last counts the digits that were not compared, since the reader gave no value, left a digit open or gave another number of digits. The rule's row takes its value whatever the grade.

|  | 6 and 8 | 5 and 6 | 8 and 9 | 0 and 8 | 3 and 8 | Any other pair | Not compared |
|---|---|---|---|---|---|---|---|
| gpt-6.3-astra, read 1 | 37 of 193 | 19 of 185 | 6 of 194 | 3 of 233 | 0 of 188 | 6 of 1039 | 195 |
| gpt-6.3-astra, read 2 | 32 of 186 | 15 of 173 | 7 of 191 | 0 of 238 | 0 of 194 | 2 of 1021 | 213 |
| gpt-6.2-sol, read 1 | 52 of 241 | 31 of 221 | 5 of 231 | 4 of 282 | 2 of 239 | 5 of 1201 | 33 |
| gpt-6.2-sol, read 2 | 49 of 234 | 28 of 209 | 9 of 227 | 4 of 269 | 2 of 230 | 5 of 1155 | 79 |
| claude-opus-5-6, read 1 | 1 of 109 | 6 of 99 | 0 of 118 | 0 of 142 | 1 of 113 | 0 of 665 | 569 |
| claude-opus-5-6, read 2 | 0 of 94 | 5 of 97 | 0 of 99 | 0 of 141 | 0 of 103 | 0 of 645 | 589 |
| OCR | 6 of 250 | 7 of 224 | 0 of 241 | 0 of 284 | 0 of 248 | 3 of 1213 | 21 |
| the digit classifier, `best` | 13 of 243 | 5 of 212 | 0 of 232 | 0 of 274 | 0 of 240 | 7 of 1155 | 79 |
| the digit classifier, `open_3` | 4 of 179 | 2 of 163 | 0 of 177 | 0 of 220 | 0 of 184 | 3 of 937 | 297 |
| the digit classifier, `open_2` | 2 of 140 | 0 of 129 | 0 of 140 | 0 of 170 | 0 of 147 | 1 of 762 | 472 |
| the rule | 7 of 254 | 3 of 226 | 0 of 243 | 0 of 293 | 0 of 250 | 6 of 1234 | 0 |

## Where every read of every model agrees

In 343 of the 600 cells of both halves every read of every model gives one same value with no digit left open. This table tells what the classifier's best digits give there. It has no consent to give where it gives another value or none. The last column counts the cells where the value of the models is not the proven one.

| Scans | The classifier | Cells | The models are wrong |
|---|---|---|---|
| `qcmr:2007-09-30:none` and `qcmr:2007-12-31:none` | gives it too | 88 | 1 |
| `qcmr:2007-09-30:none` and `qcmr:2007-12-31:none` | gives another value | 8 | 2 |
| `qcmr:2007-09-30:none` and `qcmr:2007-12-31:none` | gives none | 9 | 0 |
| the later scans | gives it too | 218 | 0 |
| the later scans | gives another value | 1 | 0 |
| the later scans | gives none | 19 | 0 |

## The same wrong value from every model

In 12 of the 600 cells of both halves every model gave one same wrong value, in one of its reads or more, with no digit left open. The classifier's votes stand glyph by glyph.

| Cell | Half | Proven | Wrong | Reads that gave it | Classifier's votes | OCR |
|---|---|---|---|---|---|---|
| qcmr_obligations, dept=phl_dept_finance_school_district_contribution, adopted, page 20 of 27abb152 | score | 35000000 | 36000000 | 5 of 6 | 3:9 5:7,6:2 0:9 0:9 0:9 0:9 0:9 0:9 | 35,000,000 |
| qcmr_personal_services, metric=positions, section=phl_dept_district_attorney, projection, page 24 of 27abb152 | score | 436 | 438 | 5 of 6 | 4:9 3:9 6:8,8:1 | 436 |
| qcmr_positions, dept=phl_dept_board_of_pensions, prior_total, page 39 of 27abb152 | score | 65 | 66 | 5 of 6 | 6:9 5:9 | 66 |
| qcmr_positions, dept=phl_dept_city_planning_commission, adopted_total, page 39 of 27abb152 | set | 53 | 63 | 6 of 6 | 6:5,5:4 3:9 | 63 |
| qcmr_positions, dept=phl_dept_city_planning_commission, prior_total, page 39 of 27abb152 | set | 50 | 60 | 6 of 6 | 5:7,6:2 0:9 | 50 |
| qcmr_positions, dept=phl_dept_district_attorney, adopted_total, page 39 of 27abb152 | set | 586 | 686 | 5 of 6 | 5:9 8:9 6:9 | 586 |
| qcmr_positions, dept=phl_dept_district_attorney, prior_total, page 39 of 27abb152 | score | 535 | 636 | 4 of 6 | 5:6,6:3 3:9 5:9 | 635 |
| qcmr_positions, dept=phl_dept_finance, actual_general, page 39 of 27abb152 | set | 159 | 169 | 5 of 6 | 1:9 5:9 9:9 | 159 |
| qcmr_positions, dept=phl_dept_fire, adopted_total, page 39 of 27abb152 | score | 2503 | 2603 | 4 of 6 | 2:9 5:9 0:9 3:9 | 2,503 |
| qcmr_positions, dept=phl_dept_mayors_office, actual_total, page 40 of 27abb152 | score | 57 | 67 | 6 of 6 | 5:9 7:9 | 67 |
| qcmr_positions, dept=phl_dept_office_of_behavioral_health_and_intellectual_dis, actual_total, page 40 of 27abb152 | set | 255 | 266 | 4 of 6 | 2:9 5:9 5:9 | 255 |
| qcmr_positions, dept=phl_dept_police, adopted_general, page 40 of 27abb152 | set | 7508 | 7608 | 5 of 6 | 7:9 5:9 0:9 8:5,6:4 | 7,508 |

## What the design left open

### The third reader and the number of reads

The readers are `gpt-6.3-astra`, `gpt-6.2-sol` and `claude-opus-5-6`, and each reads every cell 2 times. This table counts the cells of both halves where the reads of a model differ.

| Model | Cells |
|---|---|
| gpt-6.3-astra | 129 |
| gpt-6.2-sol | 88 |
| claude-opus-5-6 | 147 |

This table scores the rule on the second half at the picked thresholds, from every read and from the first read of each model alone.

|  | Right | Allows the proven value | Sure and wrong |
|---|---|---|---|
| the rule, from every read | 284 | 299 | 0 |
| the rule, from the first read of each model | 283 | 299 | 0 |

### What leaves a digit open

A model's own mark does, and so does the classifier where the setting lets it. This table counts the cells with no proven value among their candidates, at each setting of the classifier.

| Classifier | Sets the thresholds | Scores the rule |
|---|---|---|
| `rank` | 3 of 301 | 3 of 299 |
| `best` | 3 of 301 | 0 of 299 |
| `open_3` | 1 of 301 | 0 of 299 |
| `open_2` | 1 of 301 | 0 of 299 |

### A sum that fails with every candidate

The rule writes no acknowledgment, so a `BLOCK` sum that fails with a cell's value holds its edition. In the first batch such sums read 0 cells.

### The cells the owner signed

The owner signed 269 cells. The panel read 65 of them again, the ones among the scored cells, and not the other 204. The rule, with no sum, gives 1 of the 65 another value than his, or none. A difference changes nothing in the release.

| Cell | His reading | The rule | Grade |
|---|---|---|---|
| qcmr_positions, dept=phl_dept_mayors_office, actual_total, page 40 of 27abb152 | 57 | 67 | `uncertain` |

## The first batch

The rule decides 3 cells first, with their sums and at the picked thresholds. Each was blank when the batch was drawn, in an edition that passes its gate.

The owner left them blank. On December 21, 2026 he was asked "Do you sign off on the 169 cells of batch 1, with A009, A063 and A013 left blank and the five waiting for batch 2?" and answered "Yes, sign off on the 169".

In 3 of these cells the only two candidates differ in one digit, 6 or 8. The same is true of 23 uncertain cells of the second half, and the value is right in 21 of them.

### qcmr_cash_expense, grid=expense, line=debt_service_long_term, m10, page 71 of 7b7bae79

The panel rule reads 3.6 and grades it uncertain. The reads are astra 3.8 and 3.8, sol 3.6 and 3.6, opus 3.[68] and 3.[68], OCR 3.6 and the classifier's votes 3:9|6:9. With 3.6, classes_add_up of grid=expense|line=current_year_appropriation in m10 passes and months_add_to_total of grid=expense|line=debt_service_long_term in total passes. With 3.8, classes_add_up of grid=expense|line=current_year_appropriation in m10 passes and months_add_to_total of grid=expense|line=debt_service_long_term in total passes.

No `BLOCK` sum fails with the value. With his yes a release would publish 3.6, graded `uncertain`.

### qcmr_cash_revenue, grid=revenue, line=sales_tax, m04, page 71 of 7b7bae79

The panel rule reads 11.8 and grades it uncertain. The reads are astra 11.8 and 11.6, sol 11.8 and 11.[68], opus 11.[68] and 11.[68], OCR 11.8 and the classifier's votes 1:9|1:9|8:6,6:3. With 11.8, lines_add_up of grid=revenue|line=total_current_revenue in m04 passes and months_add_to_total of grid=revenue|line=sales_tax in total passes. With 11.6, lines_add_up of grid=revenue|line=total_current_revenue in m04 passes and months_add_to_total of grid=revenue|line=sales_tax in total passes.

No `BLOCK` sum fails with the value. With his yes a release would publish 11.8, graded `uncertain`.

### qcmr_cash_revenue, grid=revenue, line=business_income_receipts_tax, m09, page 71 of 7b7bae79

The panel rule reads 23.6 and grades it uncertain. The reads are astra 23.8 and 23.8, sol 23.8 and 23.8, opus 23.[86] and 23.[86], OCR 23.6 and the classifier's votes 2:9|3:9|6:7,8:2. With 23.6, lines_add_up of grid=revenue|line=total_current_revenue in m09 passes and months_add_to_total of grid=revenue|line=business_income_receipts_tax in total passes. With 23.8, lines_add_up of grid=revenue|line=total_current_revenue in m09 passes and months_add_to_total of grid=revenue|line=business_income_receipts_tax in total passes.

No `BLOCK` sum fails with the value. With his yes a release would publish 23.6, graded `uncertain`.

## The clauses that this piece rewrote

Section 16.6 of the design states the rule. Building it settled what the section had left to a plan. A yes to the rule is a yes to each clause as it stands here.

### Clause 1

As it stood:

> 1. The cells. The rule reads the number of every cell of a scanned page that needs a record
>    before its edition's gate passes, and of every cell that a null reading leaves blank. A heading
>    or a row label that OCR misread is not its subject. A cell that the owner signed keeps his
>    record (clause 9), and a cell that the catalog withholds stays withheld.

As it stands:

> 1. The cells. The rule reads each cell of a scanned page that has no value, a null reading's cell
>    among them, and each number under the confidence floor that `unpinned_values` names, since no
>    exact sum pins it. A cell whose text holds no digit and is more than one glyph is a label, and
>    it is not the rule's subject. A cell of the fund summary or the revenue schedules of the Budget
>    in Brief for FY2011 to FY2015 in which OCR read no word, and which all six reads of the panel
>    give as two hyphens, is a dash, and the rule does not decide it (decision 72). A cell that takes
>    its value from a build's record keeps that record. A cell that the owner signed keeps his record
>    (clause 9), and a cell that the catalog withholds stays withheld.

### Clause 2

As it stood:

> 2. The readers. At least three models of at least two vendors read the crop of the cell, each more
>    than once: `gpt-6.3-astra`, `claude-opus-5-6` and a third that the plan names. A read is blind:
>    the reader sees the crop and is told no sum, no other read, no other report and no candidate.
>    The digit classifier, as a `datadesk` command, scores each glyph from the ink alone. What OCR
>    read counts as one more read.

As it stands:

> 2. The readers. Three models of two vendors read the crop of the cell, each twice:
>    `gpt-6.3-astra`, `gpt-6.2-sol` and `claude-opus-5-6`. A read is blind: the reader sees the crop
>    and is told no sum, no other read, no other report and no candidate. The digit classifier,
>    `datadesk panel ink`, votes on each digit glyph from the ink alone. It takes the nine known
>    digits of the same report that differ least from the glyph, and each gives one vote to its digit.
>    What OCR read counts as one more read. A letter in OCR's text gives no value.

### Clause 4

As it stood:

> 4. The candidates. A value is a candidate when a read gave it, or when it fits a read at every
>    glyph but the ones that read left open. A sum adds no candidate and opens no glyph (hard rule
>    4). So where no read leaves a glyph open, no sum changes it. The second open question below
>    asks whether the classifier's score is a read that can leave one open.

As it stands:

> 4. The candidates. A value is a candidate when a read gave it, or when it fits a read at every
>    glyph but the ones that read left open. A sum adds no candidate and opens no glyph (hard rule
>    4). So where no read leaves a glyph open, no sum changes it. In a column that prints no decimals
>    a point before three digits reads as a comma, since a scan can lose the tail of one. In the cash
>    tables a read with no mark for the point has it before its last digit (decision 61). The second
>    open question below asks whether the classifier's score is a read that can leave one open.

### Clause 5

As it stood:

> 5. The checks. Code evaluates every result that reads the cell with each candidate in its place,
>    and looks for another report that prints the same figure. The plan says which reports count:
>    one that prints the same period's figure from a text layer, or from a scanned cell that the
>    rule settled without this one.

As it stands:

> 5. The checks. Code evaluates every result that reads the cell, of any severity, with each
>    candidate in its place, and looks for another report that prints the same figure. A figure is a
>    table, a row key and the fixed subject of section 6.4, so a cell with no value is matched the
>    same way. Another report counts when its cell is read direct, from a text layer or from words
>    that are each at or over the floor, whether or not its gate holds it. It counts once for each
>    value it prints. A cell with a record does not count, the panel's own included.

### Clause 6

As it stood:

> 6. The grade. Code gives each cell with a candidate one grade, the first of these three that
>    holds, and no model and no person writes one. In the first two, no result that reads the cell
>    fails with the value.
>    - `proven`: one passing sum reads the cell and stands alone, as section 16.4 asks of a
>      correction's proof: it reads no untested cell and no other cell whose own grade needs a
>      sum. Its bound is zero, or the cell has another candidate and the sum fails with each other
>      candidate in the cell's place.
>    - `agreed`: one candidate alone has this support: another report prints it for the same
>      figure, or every blind read gave it with no glyph left open.
>    - `uncertain`: any other cell. Its value is the candidate that the rule ranks first: by the sums
>      that pass with it, then by another report, then by the blind reads, then by the classifier's
>      score. The plan fixes the order that breaks a tie on all four, so the same read files always
>      give the same value. The release lists the other candidates beside it.
>
>    In the words of hard rule 4, the rule settles a cell that is `proven` or `agreed`, and it does
>    not settle one that is `uncertain`. A cell with no candidate stays blank.

As it stands:

> 6. The grade. Code gives each cell with a candidate one grade, the first of these three that
>    holds, and no model and no person writes one. In the first two, no result that reads the cell
>    fails with the value.
>    - `proven`: one candidate alone has a passing sum that reads the cell and stands alone, as
>      section 16.4 asks of a correction's proof: it reads no other cell that is untested, that is
>      unpinned or whose own proof is a sum. Its bound is zero, or the cell has another candidate
>      and that same sum fails with each other candidate in the cell's place.
>    - `agreed`: one candidate alone has this support: as many other reports as the thresholds ask
>      print it for the same figure, or every read that they ask gave it with no glyph left open and
>      the classifier's best digits give the same value.
>    - `uncertain`: any other cell. Where the reads agree on a value and only the classifier's does
>      not, the cell keeps the value that the reads agree on. A cell that is still unsettled starts
>      from the value that all six model reads give, when they agree, before the classifier's votes
>      rank its candidates (decision 67). The value of any other is the candidate that the rule ranks
>      first: by the count of results that pass with it, then of other reports that print it, then of
>      the classifier's votes for its digits, then of model reads that give it or fit it at every glyph
>      but the open ones. A tie on all four goes to the value that OCR read, and then to the lesser
>      number, so the same read files always give the same value. The release lists the other
>      candidates beside it.
>
>    A sum with a tolerance passes with each value near the printed one. So it proves a value against
>    the other candidates alone, and it can pass with a neighbour that no read allows. A result that
>    misses an operand is neither a pass nor a failure, and one that misses its total is a failure.
>
>    In the words of hard rule 4, the rule settles a cell that is `proven` or `agreed`, and it does
>    not settle one that is `uncertain`. A cell with no candidate stays blank.

### Clause 8

As it stood:

> 8. The scores. Before the rule decides a cell, the panel reads the scanned cells whose digits an
>    exact sum already proves, with those sums kept from the rule. The plan splits those cells in
>    two before any read. It sets the thresholds of clause 6 on one half: how many reads there are,
>    and what `agreed` asks. The score page gives, for each reader and for the rule, the share it
>    got right on the other half, by grade and by pair of digits. The release's note on its
>    uncertain cells gives the measured share.

As it stands:

> 8. The scores. Before the rule decides a cell, the panel reads 600 scanned cells whose digits an
>    exact sum already proves, and the rule gets no sum of any of them. They are the 64 cells whose
>    value a correction gives, the 461 other hard cells of two or more digits and 75 of one digit,
>    where a hard cell has a word under the floor or its value from a record. They are no random
>    sample of the scanned cells.
>    The plan split them in two, stratum by stratum, before any read. Code tries 32 settings on one
>    half: which reads `agreed` asks, how many other reports it asks, and what the classifier may do.
>    It picks the one with the fewest wrong `agreed` cells, then the most cells whose candidates hold
>    the proven value, then the most `agreed` cells, then the one whose classifier leaves the most
>    glyphs open, then the strictest. It passes over the settings that ask the classifier's read of an
>    `agreed` cell, since clause 6 already asks for its value. The score page counts, on the other
>    half, what each reader and the rule got right, by grade and by pair of digits. For the uncertain
>    cells it gives the share whose candidates hold the proven value, by that name. No sum ranked the
>    scored cells, so the page says that this share does not measure a released uncertain cell, which
>    its sums ranked first. The release's note on its uncertain cells gives that share for the two
>    scans of FY2008 alone, and beside it the same count for the `proven` cells of the batches,
>    decided again with no sum.

### Clause 10

As it stood:

> 10. The release. Each cell with a candidate takes a value in its table, with its grade, with what
>     OCR read in `printed`, and for an uncertain cell with the other candidates. An edition is still
>     released only when its gate passes. So a `BLOCK` sum that fails with every candidate, a row that
>     does not bind or a heading that OCR misread holds its edition as before. The dataset's notes
>     count each grade. The plan maps the grades onto the `reading` and `proof` columns and changes
>     each pinned list that it must, with this design (hard rule 6).

As it stands:

> 10. The release. Each cell with a candidate takes a value in its table, with what OCR read in
>     `printed` and the id of its record in `review_id`. Its `reading` is `panel_proven`,
>     `panel_agreed` or `panel_uncertain`. The `proof` of a proven or an agreed cell follows the sums
>     that read it, as a reviewed cell's does, and an uncertain cell's is `unchecked`. The dataset's
>     notes count each grade. The note on uncertain cells lists the other candidates of each by its
>     `review_id`, since no column holds them, and gives the two counts of clause 8. An edition is still
>     released only when its gate passes. So a `BLOCK` sum that fails with every candidate, a row that
>     does not bind or a heading that OCR misread holds its edition as before. The gate also refuses a
>     `proven` cell whose proof no longer stands.

### What the clauses leave open

As it stood:

> The clauses leave four things open. The plan settles each from a run, and each goes on the page
> that he approves.
>
> - The third reader, and how many reads each reader gives.
> - What leaves a glyph open: a reader's own mark alone, or also a classifier score for another
>   digit above a threshold that the score page sets. Only an open glyph can take a digit that no
>   read gave. P44 of `docs/plans/fy2008-cash.md` is a cell that turns on this.
> - Whether a sum of a scanned page that fails with every candidate takes an acknowledgment that
>   the rule writes. Until one does, such a sum at `BLOCK` holds its edition.
> - Whether the panel reads again the cells he signed, and what a difference does.

As it stands:

> The clauses left four things open. The plan settles them so, and each goes on the page that he
> approves.
>
> - The third reader is `gpt-6.2-sol`, a second OpenAI model, since no third vendor has a route that
>   a subscription covers. Each model reads a cell twice. The page counts the cells where a model's
>   two reads differ, and scores the rule from the first read of each model alone.
> - A reader's own mark leaves a glyph open. The classifier leaves one open only where the picked
>   setting lets it, to each other digit that has three, or two, of its nine votes. Only an open
>   glyph can take a digit that no read gave. The page counts, for each setting of the classifier,
>   the cells whose candidates lack the proven value. P44 of `docs/plans/fy2008-cash.md` is a cell
>   that turns on this.
> - The rule writes no acknowledgment. So a `BLOCK` sum that fails with the cell's value holds its
>   edition, as clause 10 says, and the page names each such sum of the first batch.
> - The panel reads again the cells he signed that are among the 600, 65 of 269, for the score
>   alone. The page lists each one that the rule reads otherwise, and a difference changes nothing in
>   the release.

## The question

Do you approve the panel rule and its thresholds as this page gives them?
