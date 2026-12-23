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

The rule grades a cell `agreed` when one candidate alone has support and no sum that reads the cell fails with it. A candidate has support when enough other reports print it, or when every read that the setting asks gives it. A cell that is neither `agreed` nor `proven` is `uncertain`.

Each of the 32 settings ran on the first half of the cells. The tables by reader, by grade and by pair of digits leave that half out. The pick has the fewest wrong `agreed` cells, then the most cells whose candidates hold the proven value, then the most `agreed` cells, and then it is the strictest. The table lists the settings from the strictest. The pick is `models` for the reads, 2 for the reports and `open_3` for the classifier. With it 0 of 195 `agreed` cells are wrong, and the candidates of 300 cells hold the proven value.

- **Reads.** `models` asks every read of each model to give the value with no digit left open. `models_ocr` asks OCR too, `models_ink` the classifier, and `all` both.
- **Reports.** This many other reports must print the value, where the reads do not agree on it.
- **Classifier.** At `rank` it only ranks the candidates of an uncertain cell, so where the setting asks for its read, no cell is `agreed` by reads. At `best` its best digits are one more read. At `open_3` and `open_2` that read also stays open to each other digit with that many of its 9 votes.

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
| models_ocr | 2 | rank | 1 | 298 | 184 |  |
| models_ocr | 2 | best | 1 | 298 | 184 |  |
| models_ocr | 2 | open_3 | 0 | 300 | 184 |  |
| models_ocr | 2 | open_2 | 0 | 300 | 184 |  |
| models_ocr | 1 | rank | 1 | 298 | 184 |  |
| models_ocr | 1 | best | 1 | 298 | 184 |  |
| models_ocr | 1 | open_3 | 0 | 300 | 184 |  |
| models_ocr | 1 | open_2 | 0 | 300 | 184 |  |
| models | 2 | rank | 1 | 298 | 195 |  |
| models | 2 | best | 1 | 298 | 195 |  |
| models | 2 | open_3 | 0 | 300 | 195 | picked |
| models | 2 | open_2 | 0 | 300 | 195 |  |
| models | 1 | rank | 1 | 298 | 195 |  |
| models | 1 | best | 1 | 298 | 195 |  |
| models | 1 | open_3 | 0 | 300 | 195 |  |
| models | 1 | open_2 | 0 | 300 | 195 |  |

The rule changed once after a first score of these cells, and the owner said yes to both changes. The classifier now ranks the candidates of an uncertain cell before the models do, and the first half alone led to that. A point before three digits now reads as a comma in a column of whole numbers, and cells of both halves showed the need. The second half had been counted under the earlier rule. No setting was picked from it. The notes of the build under `docs/deviations/` give the counts.

## Each reader and the rule

The other half has 299 cells. A reader is right when it gives the proven value with no digit left open. It allows the value when it gives it or leaves it open. It is sure and wrong when it gives another value with no digit left open. The rest of its reads give no value, or leave a digit open and rule the proven value out.

The rule is right when its value is the proven one, whatever the grade. It allows the value when a candidate is the proven one, and it is sure and wrong when it grades another value `agreed`.

OCR's row follows from how the cells were chosen and does not show how well OCR reads. The `misread` cells are the ones whose text a record had to correct, and in the other groups no digit that it read is wrong.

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
| the rule | 284 | 299 | 1 |

## The rule by grade

| Grade | Cells | The value is right | The candidates hold the proven value |
|---|---|---|---|
| `agreed` | 200 | 199 | 200 |
| `uncertain` | 99 | 85 | 99 |
| no candidate, so blank | 0 | 0 | 0 |

The candidates of 99 of the 99 uncertain cells hold the proven value (100.0%). The value of an uncertain cell is the candidate that ranks first.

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
| the rule, from every read | 284 | 299 | 1 |
| the rule, from the first read of each model | 283 | 299 | 2 |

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
| qcmr_positions, dept=phl_dept_mayors_office, actual_total, page 40 of 27abb152 | 57 | 67 | `agreed` |

## The first batch

The rule decides 3 cells first, with their sums and at the picked thresholds. Each is blank today in an edition that passes its gate.

The owner left them blank. On December 21, 2026 he was asked "Do you sign off on the 169 cells of batch 1, with A009, A063 and A013 left blank and the five waiting for batch 2?" and answered "Yes, sign off on the 169".

### qcmr_cash_expense, grid=expense, line=debt_service_long_term, m10, page 71 of 7b7bae79

The panel rule reads 3.6 and grades it uncertain. The reads are astra 3.8 and 3.8, sol 3.6 and 3.6, opus 3.[68] and 3.[68], OCR 3.6 and the classifier's votes 3:9|6:9. With 3.6, classes_add_up of grid=expense|line=current_year_appropriation in m10 passes and months_add_to_total of grid=expense|line=debt_service_long_term in total passes. With 3.8, classes_add_up of grid=expense|line=current_year_appropriation in m10 passes and months_add_to_total of grid=expense|line=debt_service_long_term in total passes.

No `BLOCK` sum fails with the value. After his yes the release would publish 3.6, graded `uncertain`.

### qcmr_cash_revenue, grid=revenue, line=sales_tax, m04, page 71 of 7b7bae79

The panel rule reads 11.8 and grades it uncertain. The reads are astra 11.8 and 11.6, sol 11.8 and 11.[68], opus 11.[68] and 11.[68], OCR 11.8 and the classifier's votes 1:9|1:9|8:6,6:3. With 11.8, lines_add_up of grid=revenue|line=total_current_revenue in m04 passes and months_add_to_total of grid=revenue|line=sales_tax in total passes. With 11.6, lines_add_up of grid=revenue|line=total_current_revenue in m04 passes and months_add_to_total of grid=revenue|line=sales_tax in total passes.

No `BLOCK` sum fails with the value. After his yes the release would publish 11.8, graded `uncertain`.

### qcmr_cash_revenue, grid=revenue, line=business_income_receipts_tax, m09, page 71 of 7b7bae79

The panel rule reads 23.6 and grades it uncertain. The reads are astra 23.8 and 23.8, sol 23.8 and 23.8, opus 23.[86] and 23.[86], OCR 23.6 and the classifier's votes 2:9|3:9|6:7,8:2. With 23.6, lines_add_up of grid=revenue|line=total_current_revenue in m09 passes and months_add_to_total of grid=revenue|line=business_income_receipts_tax in total passes. With 23.8, lines_add_up of grid=revenue|line=total_current_revenue in m09 passes and months_add_to_total of grid=revenue|line=business_income_receipts_tax in total passes.

No `BLOCK` sum fails with the value. After his yes the release would publish 23.6, graded `uncertain`.

## The question

Do you approve the panel rule and its thresholds as this page gives them?
