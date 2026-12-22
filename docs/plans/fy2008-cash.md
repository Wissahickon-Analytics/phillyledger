# The owner's readings of 169 scanned cells, and the cash tables of FY2008 Q1 and Q2

This plan takes a Plan run and Codex's review of the plan (`docs/plans/README.md`, "Which track
a step runs on"). Its diff changes published values, the gate's rule for a correction, two cash
checks and one rule of the kit's check engine, so the light track does not fit. Design section
15 has no entry for it, so the plan holds its own check table. Its design changes are recorded
in `docs/deviations/step-08.md`. It builds on pull request 119
(`docs/plans/signed-scan-cells.md`) and tightens that plan's rule for a correction (shape 0).

Decision 48 holds five gates of the FY2008 scans. Two are the cash tables of FY2008 Q1 and Q2,
which stop on `check_all_missing`, since 169 of their cells have a null reading. On December 21,
2026 the owner signed 169 cells of a review batch: 166 of those cash cells, two cells of Table
O-3 in FY2008 Q1 and one of Table O-2 in FY2008 Q2. `docs/evidence/signed/fy2008_cash_cells.tsv`
lists them. This plan records 167 of them, writes two acknowledgments, lets two cash totals be
checked where a line prints nothing, and releases the two cash tables. Five cash cells keep
their null readings: the three he left blank, and two he signed that no rule can record yet.

These are the first corrections under a sum with a tolerance. Pull request 119 left three
follow-ups for that: its second and third, two gaps of the gate, and its tenth, what such a sum
proves. This plan settles them before it writes a record (fact 11, shape 0).

## The owner's decision

On December 21, 2026 the hub sent him the results of batch 1, a review by `gpt-6.3-astra` of 177
cells, each with its crop, the page's sums, the same figure in the other FY2008 reports and the
old release's value. The 177 are the 169 cash cells of FY2008 Q1 and Q2 with a null reading and
the 8 cells of Tables O-2 and O-3 that decision 49 left unsigned. Astra decided 175. He was sent
sheets 01 to 17 of the batch, which hold the 8 cells and the 55 cash cells with a flag, and was
told that the sheets of the other 114 cash cells, 18 to 46, were on disk. The message gave this
table:

| My take | Cells | Which |
| --- | --- | --- |
| Accept: a check proves it, or it confirms what the scan read | 165 | 162 cash cells, plus P09, P42, P44 |
| Leave blank: Astra could not decide between a 6 and an 8 | 2 | A009, A063 |
| Leave blank: the sums pass with Astra's value and with the scan's | 5 | A013, A056, A107, A152, A153 |
| Wait for the next batch | 5 | P07, P08, P40, P41, P48 |

It said "FY2008 Q1 cash passes" and "FY2008 Q2 cash passes with two new acknowledgments". Of the
two it said "Total disbursements (3,982.7) is 179.4 above its parts, because the prior-year
encumbrances row prints a total of 0.0 while its months add to 179.4" and "Total cash receipts
(3,787.9) is 0.4 above its parts, where the check allows 0.3." It asked "Do you sign off on the
165, with 7 left blank and 5 waiting for the next batch?"

He answered "Should you show me any pictures to sign off on ones Astra couldn't figure out? And
opus 5.6 is out. Should we ask for its review on any?" The hub then sent four sheets, and later
six, `contested_1.png` to `contested_6.png`, of ten contested cells: the seven left blank, and
A129, A144 and P44. The four set each cell beside clear prints of digits from its own page. The
six add each reader's value: the scan, Astra, two blind reads and one review with the full
context by `claude-opus-5-6`, and the estimate of a prototype digit classifier that he had
proposed. Messages with the sheets gave each reader's score on the cells a check proves. They
said of A056 "Three later reports print 5.8, and both sums close", of A107 "The row closes only
at 27.6", of A152 "Its parts add to it, and Q3 and Q4 print it" and of A153 "Two separate sums
give it". The message with the six sheets said "Sign 169: the 165 from before, plus A056, A107,
A152 and A153. As before, that carries the two new FY2008 Q2 cash acknowledgments", "Leave blank
3: A009, A063 and A013" and "Wait for batch 2 on 5: P07, P08, P40, P41 and P48". It asked "Do
you sign off on the 169 cells of batch 1, with A009, A063 and A013 left blank and the five
waiting for batch 2?" The hub asked the same question once more, under news of another batch,
and he answered "Yes, sign off on the 169".

Everything under "The shapes" was worked out after he answered and is not his words. Three
things the messages told him do not hold as written, or left something out. The hub tells him
each with this plan.

- The message that added four cells did not say that no rule recorded them. Fact 3 shows that
  a sum the page prints proves A152 and A153 once it runs (shape 2). Fact 5 shows that no sum on
  the page can tell A056 or A107 from the value the scan read, so this plan records neither.
- "The row closes only at 27.6" means that A107's row adds exactly at 27.6 alone. Its check also
  passes at 27.0, which is 0.6 off under a bound of 0.65, as the first message's table said.
- The first message put the receipts gap of 0.4 down to the page. It did not say that Total
  Current Revenue's own months add to 3,696.7 where the scan read its Total as 3,696.3. Fact 8
  found that after he answered.

## What a run found

Each run was on December 21, 2026, on the code of pull request 119 at `54c8f33`, and only read
the two buckets. That pull request's fix round, `69ad904`, changes a docstring, a row of design
section 16 and one record's reason, and no rule. A sheet id such as A056 is the cell's id on the
batch's sheets. `docs/evidence/signed/fy2008_cash_cells.tsv` gives each cell's record as
`reading`, `correction` or `waits`, and for a correction the sum that proves it, with what it
misses by at his value and at the scan's, and its bound.

1. **The 169 under the rule of pull request 119.** Each was planted as TOML in a scratch copy of
   the data folder and went through the real loader, cell rule and gate. 148 are plain readings
   under section 16.2: 134 give the text Textract read, and 14 read a comma as the point, as
   `12,0` is 12.0. They are 147 cash cells and P42. The other 21 are corrections. 17 pass, each
   with a `PASS` of severity `BLOCK` that fails with the value OCR read and reads no other
   corrected cell: P09 and P44 by an `Exact` sum, 15 cash cells by a sum under
   `PerOperand(0.1)`. Two of the 15, A030 and A111, keep every digit (`3.810.1` as 3,810.1) and
   still need their sum, since a cash column declares no decimals. `transliteration_ok` refuses
   `3.810.1` as 3,810.1 and `correction_ok` takes it, so each is a `[[correction]]`. Four are
   `unproven_correction`: A056, A107, A152 and A153.
2. **What a pass under a tolerance proves.** Every cash sum but `year_opens_in_july` and
   `year_closes_in_june` allows 0.05 for each printed number, under a strict bound: 0.65 for
   twelve months and their total, 0.55 for ten lines, 0.15 for two parts. Such a pass refutes
   the scan's value when the scan's value fails it. It does not single out the signed value:
   for the 17 cash cells where the scan read another number, between 3 and 13 values of one
   decimal pass every check that reads the cell.
3. **Two totals are never checked where a line prints nothing.** `disbursements_add_up` and
   `receipts_add_up` are `ChildrenSum` checks, and a child that prints no number in a month
   makes the result `MISSING_OPERAND`. Release `2026.12.21` holds 14 such results of the first
   and 120 of the second, all in the ten scans from FY2008 Q3 to FY2010 Q4. On page 68 of
   FY2008 Q2, Prior Year Vouchers Payable prints nothing in December and February, so nothing
   checks TOTAL DISBURSEMENTS in those months against its parts. With the blank line left out,
   December adds 278.1 + 21.5 = 299.6 and February 226.8 + 4.8 = 231.6. The scan's 289.6 and
   231.8 miss by -10.0 and 0.2 under a bound of 0.15. So A152 and A153 are each proven, each
   without the other in place. With the two totals declared as shape 2 gives them, on all 76
   cash editions the index holds: the 134 results become `PASS`, 948 and 842 stay `PASS`, no
   result is a new `FAIL`, no other check changes, and the gates of the 74 published editions
   are as they were, with each acknowledgment still matched. In the 1,796 instances with no
   valueless child the parts, their order and their values are the ones `ChildrenSum` reads.
4. **The engine also drops a part it could not read.** `PlusIfPrinted` leaves out any part with
   no value (`_term_parts` in `checkedtables/checks/engine.py`, design section 8.2 item 3), so
   an `Unreadable` part is left out as a blank one is. With the two totals of shape 2 and the
   null readings of today, that gives four false failures in FY2008 Q1 and Q2, of 68.0, 4.7,
   46.3 and 7.9, each the size of a part no reader could read. With an `Unreadable` part kept
   as a missing operand (shape 1) there is none, and no result of another check changes in the
   76 editions. `closing_balance_adds_up` has the same gap today for TRAN.
5. **No sum can tell A056 or A107 from the scan's value, and no rule of fit is safe.** A056
   (FY2008 Q1, Materials & Equipment, July, scan 5.6, signed 5.8): its row and its column are
   exact at 5.8 and 0.2 off at 5.6, under bounds of 0.65 and 0.55. FY2008 Q2, Q3 and Q4 print
   5.8 for the same month. A107 (FY2008 Q2, Other Governments-PICA, May, scan 27.0, signed
   27.6): its row is exact at 27.6 and 0.6 off at 27.0, and its column is 0.3 off either way.
   No other report prints the figure, and the value comes from the row: both crop reads gave
   27.8, and Astra's reason is that the other months leave 27.6 for the printed total. Two
   rules that would take a correction on its fit were tried on the 50 editions with a text
   layer, 30,511 cells: one that asks for one exact sum that the scan's value misses, and one
   that asks every sum to be exact. Given a wrong value 0.1 away they accept 9.31% and 8.10%
   of 61,022 trials, and 0.2 away 1.62% and 0.47%. The first also accepts 23.8 for A013 and
   3.8 for A063, two cells he left blank. Comparisons across editions decide nothing at a gate
   (decision 2). So this plan records neither cell, and question 3 asks the owner about a rule
   for them.
6. **The gates.** With the 167 records in, the five null readings left and the two
   acknowledgments of shape 4: FY2008 Q1 cash passes with nothing covered, and FY2008 Q2 cash
   passes with four failures covered and no acknowledgment unused. Table O-3 of FY2008 Q1
   passes as it does today, with one failure covered. Table O-2 of FY2008 Q2 loses
   `check_all_missing` and still stops on `heading_mismatch` on page 20 and three open
   failures, of 600,000, -60 and 99,950. No blank cell stops a gate.
7. **The two failures of FY2008 Q2 cash.** Both are in the Total column of page 68.
   `disbursements_add_up` reads TOTAL DISBURSEMENTS, 3,982.7, against 3,676.2 + 0.0 + 127.1: a
   residual of 179.4 under a bound of 0.2. The 0.0 is the Total that Prior Year Encumbrances
   prints where its months add to 179.4, which
   `qcmr-cash-fy2008-q2-prior-year-encumbrances-months` acknowledges already, and TOTAL
   DISBURSEMENTS' own months add to 3,982.7 once A152 and A153 are in. `receipts_add_up` reads
   TOTAL CASH RECEIPTS, 3,787.9, against 3,696.3 + 90.3 + 0.9 + 0.0 + 0.0: a residual of 0.4
   under a bound of 0.3. Its own months add to 3,787.9.
8. **Two cells of FY2008 Q2 that no reviewer had seen.** Textract read both with confidence,
   so neither has a null reading, and both came up after he answered. They went through the
   review of batch 1 on December 21, 2026, and each has a sheet, `c1.png` and `c2.png` of
   `.cache/astra-review/batch-1/two-cells/`. Total Current Revenue's Total reads 3,696.3. At
   3,696.3 its budget sum and the lines of its column are exact, its months are 0.4 off and
   `receipts_add_up` fails by 0.4. At 3,696.7 its months and `receipts_add_up` are exact, the
   lines are 0.4 off and `budget_adds_total_and_accruals` fails by -0.4 under a bound of 0.2.
   So one failure stands at either value, and the ink decides: the last digit is a 3. Astra
   decided 3,696.3 in each of five runs with the context, the 15 known digits nearest its
   shape are all 3s, and the classifier's ink alone gives 3,696.3 at 98.9%. The cell stands as
   the scan read it, and the acknowledgment of shape 4 covers the page's gap. Locally
   Generated Non-tax, May, reads 17.8. Its row adds to 269.9 against a printed 269.7 and is
   exact at 17.6, its column is 0.3 off at 17.8 and 0.1 off at 17.6 with A107 at 27.6, and
   each check passes either way. It is not settled. Astra's two crop reads gave 17.8, and its
   five runs with the context gave 17.6 three times and 17.8 twice. The classifier gives 17.6
   with the sums, and its ink alone gave 17.8 in one run and 17.6 in the next. No other
   report prints the figure. The old release holds 3,696.3 and 17.8.
9. **What a blank costs.** Each null reading turns the sums that read it to `MISSING_OPERAND`:
   one month of `lines_add_up` or `classes_add_up` and one row of `months_add_to_total` for
   each of A009, A013, A063, A056 and A107. Two signed readings then have no passing sum and
   publish with the proof `unchecked`: A015, which needs A009 or A013, and A054, which needs
   A056 or A063. A113 has one under shape 2, 192.1 + 49.3 + 7.9 = 249.3. A112, A115 and A154 are
   `acknowledged`.
10. **The old release.** `tests/test_qcmr_names.py` holds each cell to
    `docs/evidence/baseline/`, and a difference needs a rule or a line in
    `docs/evidence/resolved/`. With the 167 in, the old release differs in number on 10 signed
    cells (A020, A023, A024, A060, A067 and A075 of FY2008 Q1, and A093, A102, A109 and A136
    of FY2008 Q2) and on three `under_over` cells of FY2008 Q1 that a rule covers today. It
    holds 11.6, 23.6, 3.6, 5.6 and 27.0 for the five cells that stay null, and 299.6 and 231.6
    for A152 and A153, as he signed them.

11. **Two gaps of the gate** (follow-ups 2 and 3 of pull request 119). The gate tries each
    corrected cell alone with the value OCR read, so two corrections that one sum reads can
    prove each other: 63 read as 53 and 10 read as 20 under a total of 73 give no finding. And
    it takes a text that reads as no number to fail every check, so any `PASS` proves its
    correction: with A111 recorded as 3,810.2 in place of 3,810.1, today's gate has no
    finding. The follow-up's own example does not hold in a cash column, where `6.1‡` lexes as
    6.1 with its mark and the gate stops it. The gap there is a text such as `6.1%‡`, which
    reads as no number. No cash cell of the 26 scans prints a mark or a percent sign, of
    15,672 with words. With both gaps closed as shape 0 closes them, none of the 49
    corrections on this branch and none of this plan's 19 changes its outcome, and the gate
    and the report are equal to today's in each of the 17 pairs of edition and dataset that
    hold a correction or a cash table of FY2008 Q1 or Q2. Each of the 19 has a proof that
    reads no other corrected cell. Of the 36 results that refute a scan's value for the 19,
    5 read a second corrected cell: A024 with A030, A129 with A136, and A152 with A153. For
    the 49 it is 11 of 47. A third rule was measured and left out: reading the value OCR read
    as `correction_ok` reads `seen` changes no record once shape 0 is in.

## The shapes

**Shape 0, what proves a correction** (`datadesk/core/checks/run.py`). A pass under a tolerance
refutes a value and picks none (fact 2). The value of a cash correction is the owner's reading,
and its sum shows that the scan's value cannot stand while the sum's other cells are right. So
the gate asks two things more of a proof.

- A text that reads as no number leaves nothing to refute. A `PASS` proves such a cell only
  when its bound is zero, which one value of the cell passes, or when the correction keeps
  every digit OCR saw (`correction_keeps_digits`).
- A `PASS` proves a corrected cell only when no other corrected cell it reads needs a sum. Two
  corrections that one sum reads each need a proof of their own. One result must do both: it
  refutes the value OCR read, and it reads no other corrected cell that needs a sum. A result
  that refutes beside a second result that stands alone proves nothing. The exact pass that
  lets a corrected part of a failing `WARN` sum stand is held to the same rules.

`unproven_corrections` keeps its signature. `_fails_as_read` gives way to a function that
returns the results in place of a `bool`, so the gate can see which cells each proof reads:

```python
def _refuting(
    tables: Sequence[Table],
    checks: Sequence[CheckSet],
    at: CellAt,
    cell: Amount,
    passing: Sequence[Result],
) -> tuple[Result, ...]: ...
```

The three messages of today stay. Two are added: "no exact passing check reads", for a text
that reads as no number, and "each check that proves it reads another corrected cell beside".
A wider rule, which lets a proof read a cell that an exact pass of its own proves, as `_pinned`
takes its pins, is left out until a cell needs it: none of the 68 does.

**Shape 1, a part the scan could not read** (`checkedtables/checks/engine.py`). `_term_parts`
drops a `PlusIfPrinted` part with no value unless its cell is `Unreadable`. The page prints a
value there that no reader could read, so the part is a missing operand, as it is under `Plus`.
A blank part and an N/A part are left out as today. No signature changes, and the cash tables
alone use `PlusIfPrinted`.

**Shape 2, the two totals** (`datadesk/core/tables/qcmr_cash.py`). Each becomes a `ColumnSum`
with the id, the columns, the tolerance and the severity it has today, so an acknowledgment and
a release name it as before. No acknowledgment names either check today.

```python
ColumnSum(
    "disbursements_add_up",
    total=_key("expense", "total_disbursements"),
    terms=(
        Plus(Keys((_key("expense", "current_year_appropriation"),))),
        PlusIfPrinted(Keys(_PRIOR_YEAR_AND_PROVISION)),
    ),
    columns=(*MONTH_COLUMNS, "total"),
)
```

`_PRIOR_YEAR_AND_PROVISION` holds Prior Year Encumbrances, Prior Year Vouchers Payable and the
provision for labor obligations, which two editions print. `receipts_add_up` adds Total Current
Revenue with `Plus`, and with `PlusIfPrinted` the collection of prior year revenue, Other Fund
Balance Adj., Non-revenue receipts and Non-budget items. `Keys` selects the rows a table has,
so one declaration serves every era. A line that prints nothing in a month adds nothing to its
total, and a line the scan could not read still stops the sum (shape 1).

**Shape 3, the records.** Each of the 167 takes the place of the null `[[reading]]` of the same
id in `data/records/qcmr/qcmr_2007_09_30.toml` or `qcmr_2007_12_31.toml`, and keeps its id,
`doc_sha256`, table, page, box and `seen`. 148 are `[[reading]]` records of the number. 19 are
`[[correction]]` records with `read_by = "owner"` and `read_on = 2026-12-21`: the 17 of fact 1,
and A152 and A153. Each reason says what the crop shows, names by check and row the passing sum
that proves a correction, and quotes the question and his answer of "The owner's decision".
A009, A013, A063, A056 and A107 keep their null readings. The file of FY2008 Q1 gains 76
readings and 8 corrections, and the file of FY2008 Q2 gains 72 and 11.

**Shape 4, the acknowledgments.** `data/acks/qcmr_cash/qcmr_2007_12_31.toml` gains two, of kind
`source_arithmetic`, each with every operand of fact 7 pinned by row key, column and printed
value.

- `qcmr-cash-fy2008-q2-total-disbursements-total` expects the `disbursements_add_up` failure of
  `grid=expense|line=total_disbursements`, `total`, with residual 179.4. Its reason names the
  acknowledgment of the Prior Year Encumbrances months and the passing month sum of the row.
- `qcmr-cash-fy2008-q2-total-cash-receipts-total` expects the `receipts_add_up` failure of
  `grid=revenue|line=total_cash_receipts`, `total`, with residual 0.4. Its reason gives the
  sums of fact 8 at 3,696.3.

The Build session reviews each against a 300 dpi crop of the Total column before it writes it.

**Shape 5, the notes.** `data/catalog.toml` drops the sentence that withholds FY2008 Q1 and Q2
from `qcmr_cash`. The manifest's counted notes, `_NULL_NOTE` and `_CORRECTED_NOTE`, need no
change: they count the null rows and the corrected rows the release holds.

**Shape 6, the lines against the old release** (`docs/evidence/resolved/qcmr_cash_*.tsv`,
`tests/test_evidence.py`). The old-release test takes one explanation for each difference, a
rule or a line and never both (`tests/test_qcmr_names.py`, "differ, by"). Codex ran the
repository's comparison with the 164 valued cash cells in memory: 132 equal the old release, 11
differ only as a rule that stands says, such as `qcmr_cash_revenue-decimal-mark`, and 21 need
a line. One of the 21 is A161, the January opening balance of FY2008 Q2, `94,0` for the old
`94.0`: `qcmr_cash_lifecycle-decimal-mark` holds the same difference in FY2008 Q1 and does not
name FY2008 Q2, so the rule gains that edition and the cell takes no line. So of the 169
`null_reading` lines of the four files, 144 go, with their entries in
`docs/evidence/crops/qcmr_resolved.tsv`, which the evidence test holds equal to the lines. The
five open cells keep theirs. Each of the other 20 keeps its key, page, old text, new text,
`prints` and `read_by` as its null line holds them, and gains its value and the first kind its
facts bear out:

- `same_value`, as today: the old number is ours and the read is the old text or ours.
- `old_misread`, as today: the read holds ours and neither the old text nor its number.
- `corrected`: the line's `review_id` names a record of the cell that gives the line's value,
  a `[[correction]]` or a signed `[[reading]]`, on the line's table, page and file, with the
  line's new text as its `seen`. The read is the blind reader's and need not hold the value,
  as a null line's need not hold the seen text. Its note names the sum that proves the value,
  or says that the blind read could not tell ours from the old.

The 17 cash corrections are `corrected`. Seven of them hold another number than the old release
(A020, A024, A060, A075, A102, A109, A136), and the blind read of six of those does not hold
the signed value, as `48.8` for A020, signed 46.8. Ten hold the old release's number under the
scan's text. Three are plain readings that hold another number than the old release: A067, whose
read is ours, is an `old_misread`, and A023 and A093, whose reads `1[68].0` and `[68].0` could
not tell ours from the old, are `corrected`. Today a qcmr line of that kind is tested by its
read alone, which must hold the old text and the new, and no line has the kind. That test goes.

## The check

Each test is written first and fails at `69ad904`, unless its row says it passes with no edit.
One pull request owns every clause. `CELLS` is `docs/evidence/signed/fy2008_cash_cells.tsv`.

| Clause | What it says | The test that proves it |
| --- | --- | --- |
| G1 | A text that reads as no number is proven only by an exact pass or by its kept digits. | In `packages/datadesk/tests/core/test_check_run.py`: `test_a_text_that_reads_as_no_number_needs_an_exact_pass_or_its_digits`: `3.810.1` corrected to 3,870.1 under a `PerOperand(0.1)` sum that passes is an `unproven_correction`, and corrected to 3,810.1 it is none; `,` corrected to 0 is none under an exact sum and one under the `PerOperand` sum. `test_a_percent_sign_and_a_mark_hide_no_value_from_the_gate`: `6.1%‡` corrected to 6.7, under a `PerOperand` sum that passes with 6.1 and with 6.7, is an `unproven_correction`. |
| G2 | Two corrections that one sum reads do not prove each other, and one result must refute and stand alone. | In the same file: `test_two_corrections_in_one_sum_do_not_prove_each_other`: 63 as 53 and 10 as 20 under an exact total of 73 are two findings; with a row sum that refutes 63 the first is none and the second is still one; with a row sum for each, neither is. `test_a_proof_refutes_and_stands_alone_in_one_result`: under `PerOperand` sums with a bound of 0.15, 6.1 as 6.3 and 4.0 as 3.8 share a total of 10.1, and a second sum of 10.2 reads the first with a part of 4.0 and passes with 6.1 and with 6.3; both are findings. `test_an_exact_pass_over_two_corrections_lets_no_part_of_a_failing_warn_sum_stand`. |
| G3 | No correction on the branch loses its proof. | Pass with no edit of a record or of an expected finding: `test_the_gates_of_the_twelve_editions_pass_with_the_signed_cells` and `test_each_signed_cell_that_changes_a_digit_has_an_exact_pass` in `tests/test_signed_cells.py`, the tests of `tests/test_positions_checks.py` and `tests/test_cash_checks.py` that name an `unproven_correction`, and the correction tests of `packages/datadesk/tests/core/test_check_run.py`. |
| F1 | A part that adds if printed is left out when blank and is a missing operand when unreadable. | In `packages/checkedtables/tests/test_check_engine.py`: `test_an_unreadable_part_that_adds_if_printed_is_a_missing_operand`, a `ColumnSum` whose `PlusIfPrinted` part is `Unreadable`, once over a total its other parts add to and once not, each `MISSING_OPERAND`. `test_a_plus_if_printed_part_with_no_value_is_dropped` passes with no edit. |
| F2 | The kit's shape does not change. | Pass with no edit, in `packages/checkedtables/tests/test_library_shape.py`: `test_kit_dataclass_fields_are_pinned`, `test_closed_lists_are_pinned` and `test_no_bool_parameters_and_at_most_four`. |
| F3 | Each of the two totals adds the lines its table gives it as children, and waits for one that no reader could read. | In `tests/test_cash_checks.py`, each true at the commit of shape 2 and after the records: `test_the_parts_of_the_two_totals_are_the_table_s_own_children`, over every cash table of the fixtures: the keys shape 2 lists that the table holds are the rows whose parent is the total and whose additivity is `ADDITIVE` or `COMPONENT`. `test_a_total_waits_for_a_line_no_reader_could_read`: over the 76 editions, each result of the two checks that selects an `Unreadable` part is `MISSING_OPERAND` and none is a `FAIL`. At the commit of shape 2 the two held editions hold such results, and the engine as it was gives four of them as a `FAIL` (fact 4). |
| F4 | The two totals run 134 more times in ten published scans, each a pass, and no other result of a published edition changes. | In `tests/test_cash_checks.py`. `test_the_two_totals_run_where_a_line_prints_nothing` keeps the two `ChildrenSum` declarations of `69ad904` as literals and runs them beside the new ones over the 74 editions, instance by instance, by key: each of the 948 and 842 instances that passed is equal in outcome, severity, residual, bound, total and ordered parts; each of the 14 and 120 that were `MISSING_OPERAND` is a `PASS` whose parts are the old parts that hold a value, in order, all in the ten editions from FY2008 Q3 to FY2010 Q4; and neither side has an instance the other lacks. `test_no_part_that_adds_if_printed_is_unreadable_in_a_published_edition`: over the 74, no part that a `PlusIfPrinted` term selects is `Unreadable`, so shape 1 changes none of their results. No other declaration changes. `test_every_text_edition_misses_only_the_33_sums_of_fact_8` and `test_the_gates_of_the_50_text_editions_pass_with_the_33_acknowledgments` pass with no edit. |
| F5 | The 167 records are the owner's, each where its null reading stood, and no other line of the two files changed. | In a new `tests/test_fy2008_cash_cells.py`, which reads the records alone and runs in CI. `test_the_signed_list_is_the_one_the_plan_reviewed` pins the sha256 of `CELLS`, `d47c9661967c3ac41adb6e79518e84de8241b88fde5625bbc0333de912735969`, so the build cannot move a value or a residual it is tested against. `test_the_signed_cells_are_the_owner_s_167` requires of each row of `CELLS` but A056 and A107 its record by id, kind, `seen` and reading, with `read_by` and `read_on` on a correction. `test_each_signed_record_stands_where_its_null_reading_stood` requires the id, sha, table, page and box of the null reading at `69ad904`. `test_the_five_open_cells_keep_their_null_readings`. `test_the_rest_of_the_two_records_files_is_as_it_was` pins the sha of each file less the 167 records. `test_each_correction_says_which_sum_proves_it`. |
| F6 | Each correction is proven by the sum the list names, and none is unproven. | On the fixtures, in `tests/test_fy2008_cash_cells.py`: `test_each_correction_is_proven_by_the_sum_the_list_names` requires of each of the 19 the result `CELLS` names as a `PASS` of severity `BLOCK` with its residual and bound, a failure of that check with the value OCR read, and no other corrected cell among the cells it reads. For A030, A111 and P09, whose text reads as no number, it requires kept digits or a bound of zero in place of the failure. `test_no_correction_of_the_two_editions_is_unproven`: no `unproven_correction` on the cash tables of the two editions, on Table O-3 of FY2008 Q1 or on Table O-2 of FY2008 Q2. |
| F7 | The two failures of FY2008 Q2 are the page's, the acknowledgments cover them, and December and February add without the line that prints nothing. | In `tests/test_fy2008_cash_cells.py`: `test_the_two_totals_of_fy2008_q2_miss_their_parts_as_the_page_prints_them`: the two failures of fact 7 by check, row, column, residual, bound and operands, each covered by its acknowledgment of shape 4, and a `PASS` of `months_add_to_total` on each total row. `test_december_and_february_of_fy2008_q2_add_without_the_line_that_prints_nothing`: `disbursements_add_up` of each is a `PASS` of two parts, 278.1 + 21.5 and 226.8 + 4.8. `test_a_signed_part_put_back_as_unread_stops_its_total`: with the null reading of A148 put back in a copy of the records, the August cell of Prior Year Vouchers Payable on page 68, 46.3, `disbursements_add_up` of August is `MISSING_OPERAND`. In `tests/test_cash_checks.py`, `SCAN_ACKNOWLEDGED["2007-12-31"]` becomes 4. |
| F8 | The cash gates of FY2008 Q1 and Q2 pass, and every other gate stands as it stood. | `test_the_cash_scans_pass_with_their_acks_but_fy2008_q1_and_q2` in `tests/test_cash_checks.py` becomes `test_the_cash_scans_pass_with_their_acks`, with no edition stopped. In `tests/test_qcmr_names.py`, `BLOCKED` holds Table O-2 of FY2008 Q1 and Q2 alone. `test_every_edition_of_the_fixtures_releases_but_the_four_held_gates` in `tests/test_qcmr_release_plan.py` becomes `test_every_edition_of_the_fixtures_releases_but_the_two_held_gates`. `test_the_gate_of_table_o2_of_fy2008_q2_stops_as_before_less_one_finding` in `tests/test_fy2008_cash_cells.py`: the finding `heading_mismatch`, the three open failures of fact 6 by key and residual, and no `check_all_missing`. Two held tests, run with none skipped: `test_every_edition_of_every_dataset_releases` in `tests/test_qcmr_release_plan.py`, over the 323 pairs, with 76 cash editions passing in place of 74 and three gates left out, and `test_each_held_report_gives_table_o3` in `tests/test_held_reports.py`. |
| F9 | The release holds each signed value, marked, and each open cell as a null row. | In `tests/test_fy2008_cash_cells.py`, on the rows the plan's Parquet file and CSV file each read back: `test_the_rows_of_the_signed_cells_carry_their_value_and_their_record` requires of each of the 164 valued cash rows of the two editions, and of P42 and P44, 166 in all, its value, the text Textract read as `printed`, `reading` as reviewed or corrected, and its record's id as `review_id`. `test_the_rows_of_the_signed_cells_carry_their_proof` requires `unchecked` of A015 and A054, `acknowledged` of A112, A115 and A154, and `arithmetic` of each other. `test_the_five_open_cells_are_null_rows` names A009, A013, A056, A063 and A107 by record id. `test_table_o2_of_fy2008_q2_releases_no_row`, so P09 reaches no file. |
| F10 | Every cell of the two cash editions matches the old release, or one rule or one line says why not, and a line of a signed value names its record. | `test_every_cell_of_the_three_tables_matches_the_old_release` in `tests/test_qcmr_names.py` passes with `BLOCKED` as F8 leaves it and one rule changed, `qcmr_cash_lifecycle-decimal-mark`, by one edition. In `tests/test_evidence.py`: `assert_line_claims` gains the `corrected` case of shape 6 in place of its fall-through, and `test_a_corrected_line_stands_on_its_record` refuses A020's line with a value other than its record's, A109's line with no record, and a `corrected` line whose record is of another cell. `test_the_lines_of_the_signed_cells_keep_their_blind_reads` pins a sha256 over the key, old text, new text, `prints` and `read_by` of the 25 lines, which the build takes from the files at `69ad904` before it edits one and the pull request gives with its command. `LINE_KINDS`, `LINE_READERS` and `test_each_qcmr_line_names_one_crop_of_its_cell_in_the_city_s_file` hold the 144 lines and crops fewer. |
| F11 | The notes say what the release holds. | `CASH_HELD` goes from `tests/test_catalog_data.py`, and the notes of `qcmr_cash` there are `WITHIN_ONE_EDITION` alone. `test_the_notes_of_the_cash_tables_count_their_null_and_corrected_rows` in `tests/test_fy2008_cash_cells.py`: in the rows of the two cash editions the null readings are the five open cells and the corrected rows are the 17 cash corrections, and the counted notes of the manifest entries of `qcmr_cash` and `qcmr_personal_services` equal the counts of their rows. `tests/golden/canary_manifest.json` changes only where a test of the canary requires it. |
| F12 | Each sentence of the design, the docstrings and the notes that this changes is true. | The sentences are listed under "The design". Codex reads each against the code. |

Two clauses are proven by a run that the pull request quotes.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| F13 | The data of the datasets this does not touch is as the release before. | The dry run at the verified head prints, for the files of `qcmr_obligations`, `qcmr_positions` and `bib_obligation_history`, the shas of the release that `releases/latest.json` names. |
| F14 | The new release adds the two cash editions and changes the values of P42 and P44 alone. | A script the pull request holds in its text, run at the verified head, reads `ReleasePlanned.plan.diff` of the dry run against the release that `releases/latest.json` names: `removed`, `entity_changed` and `key_changed` are empty; the keys of `added` are the rows of `qcmr:2007-09-30:none` and `qcmr:2007-12-31:none` of `qcmr_cash` and no other, with the count of each; `value_changed` is two rows, P42 from null to 20,477,836 and P44 from null to 110,066, by key. It prints the diff's sha, which is the one `--accept-diff` is given, and the count of `qcmr_cash`'s editions, 76. |

| F15 | In the ten published scans of fact 3 the two totals change the `check_ids` of 442 rows and the proof of 40 of them, and nothing else of a row. | The same script compares each row of `qcmr_cash` of the 74 editions with the release before, by key: 442 rows differ in `check_ids`, each by one of the two ids added; 40 of them also differ in `proof`, 34 from `unchecked` to `ocr_arithmetic` and 6 to `arithmetic`; no row differs in its value, its text, its record or its acknowledgments. |

## The pull request

One pull request, `step-08/n-fy2008-cash`: `feat(datadesk): publish the owner's readings of 167
scanned cells and the cash tables of FY2008 Q1 and Q2`. It is stacked on
`step-08/m-signed-cells` with `gh stack` while pull request 119 is open, and on `main` once that
has landed. This plan and its list are its first commit. One Build session on Opus builds it,
tests first, and Codex verifies and reviews it with `codex-review pr fy2008-cash <base>`. Its
commits go in this order, each with the gates passing: the gate's rule (shape 0, G1 to G3), the
kit's rule (shape 1, F1 and F2), the two totals with every pin they move (shape 2, F3 and F4),
then the records, the acknowledgments, the notes and the lines against the old release with
every pin they move (shapes 3 to 6).

Files it may touch:

- `packages/datadesk/src/datadesk/core/checks/run.py` and
  `packages/datadesk/tests/core/test_check_run.py`.
- `tests/test_positions_checks.py`, where
  `test_a_reviewed_amount_that_no_passing_check_reads_stops_nothing` moves to another row and a
  new test holds its old setup to a stop, since shape 0 refuses the two corrected totals of that
  setup, as the hub agreed on December 21, 2026, during the build.
- `packages/checkedtables/src/checkedtables/checks/engine.py`, the docstring of `PlusIfPrinted`
  in `checks/dsl.py`, and `packages/checkedtables/tests/test_check_engine.py`.
- `packages/datadesk/src/datadesk/core/tables/qcmr_cash.py`.
- Data: `data/records/qcmr/qcmr_2007_09_30.toml` and `qcmr_2007_12_31.toml`,
  `data/acks/qcmr_cash/qcmr_2007_12_31.toml` and `data/catalog.toml`.
- Tests under `tests/`: the new `test_fy2008_cash_cells.py`, and each pin that the 167 values,
  the two totals or the notes move in `test_cash_checks.py`, `test_qcmr_cash.py`,
  `test_qcmr_names.py`, `test_qcmr_release_plan.py`, `test_signed_cells.py`,
  `test_personal_services_checks.py`, `test_qcmr_personal_services.py`,
  `test_obligations_checks.py`, `test_held_reports.py`, `test_catalog_data.py`,
  `test_evidence.py`, `test_canary.py` and `golden/canary_manifest.json`. A pin moves only by
  a signed cell, by a sum that a signed cell or shape 2 lets run, or by the note of shape 5,
  and the pull request lists each.
- Docs: `docs/design.md`, `docs/deviations/step-08.md`, `docs/progress.md`,
  `docs/followups.md` and `docs/plan-notes.md`.
- Evidence: the lines of `docs/evidence/resolved/qcmr_cash_*.tsv` and
  `docs/evidence/resolved/qcmr_personal_services.tsv` that name a signed cell, their entries
  in `docs/evidence/crops/qcmr_resolved.tsv`, and the one rule of shape 6 in
  `docs/evidence/resolved/qcmr_rules.tsv`. `docs/evidence/signed/fy2008_cash_cells.tsv` does
  not change (F5).

No word fixture changes and none is regenerated. No run calls Textract, and none writes to a
bucket before the owner's go. Nothing under `../gov-budget-data` is touched.

A worktree has no `.env`. The tests that read the held reports, `datadesk readings` and each
release run are run from the worktree's root with `--env-file
/Users/nhand/DataProjects/phillyledger/.env`, and the held tests also need `DATADESK_HELD_PDFS`.
The Build session runs one heavy run at a time. The pull request quotes pytest's summary line
of the held tests that F8 names, with none skipped. `just gates` keeps the skips of its opt-in
contract tests: the Textract contract and the object store contract that writes stay off.

## The release

The order is fixed, and each stop is the owner's.

1. Before the build, he answers the questions below, with his go.
2. The release of the 43 signed cells is his to give in the session of pull request 119. It
   does not wait for this plan, and this plan's release follows whichever release
   `releases/latest.json` names.
3. The pull request is built and verified: the gates, Codex's review, the fix round and the
   Fable read.
4. The Build session draws the sheets of the two editions with `datadesk readings` and sends
   them to him, since a reading is released only after his look at its sheet (decision 30). He
   has seen 63 of the 177 cells of the batch on its sheets and ten on the contested sheets.
5. It runs the dry run at the verified head with a release id that no release holds, and shows
   him what F13 to F15 printed.
6. It publishes only on his go typed in that session, with `--accept-diff` and the sha of the
   dry run's diff.

Each release run needs the four `DATADESK_R2_*` variables and `DATADESK_R2_RELEASE_BUCKET`. A
dry run only reads the two buckets. A `--publish` run stages the plan in the archive bucket,
writes the release bucket and moves the pointer, and his go of step 6 covers those writes of
that run and no other.

If the release of the 43 is not out when step 5 comes, the dry run of this plan would carry
those 43 values too, and a reading is released only after his look at its sheet. The Build
session then stops and asks him which he wants: the 43 first, in their own session, or one
release of both. One release of both needs his look at the sheets of the 43, in the twelve
editions of `docs/plans/signed-scan-cells.md`, and a go that names both sets. F14's diff then
changes the value of 45 rows, the two here and the 43 by the keys of that plan, and F13 names
`qcmr_positions` and `bib_obligation_history` alone.

In the ten published scans of fact 3 the two totals add their id to the `check_ids` of 442
cells and change the proof of 40 of them, 34 from `unchecked` to `ocr_arithmetic` and 6 to
`arithmetic`. 134 rows of `qcmr_cash.checks.parquet` change. The release diff compares values
and entities alone, so it lists none of these, and the three files of `qcmr_cash` get new shas.

## The design

These sentences change in the same pull request.

- `docs/design.md`, clause 4 of section 16.4 and the comment on `unproven_corrections` in
  section 3.2: the two rules of shape 0, and what a pass under a tolerance proves. The
  sentence "a text that reads as no number fails every check" goes.
- `docs/design.md`, section 8.2 item 3 and the comment on `PlusIfPrinted` in section 2.1, "a
  missing operand is dropped, never a failure": a `PlusIfPrinted` operand with no value is
  dropped unless its cell is `Unreadable`, which is a missing operand.
- `docs/design.md`, section 8.3, where it gives the kinds of a cell line of the cash tables,
  Table O-2 and Table O-3: `corrected` is a cell whose value a named reader's record gives, a
  correction or a signed reading, and its read need not hold the value (shape 6).
- `docs/design.md`, section 16. A row for decision 50 holds the questions and the answers of
  "The owner's decision" and what he was shown, and then, marked as worked out after he
  answered, which 167 are records, which two wait and why. His answer to the questions below
  goes in the same row with the hub's words. The row of decision 48 stands, and the new row
  says that three of its five gates are still held.
- The docstrings of `unproven_corrections` and `check_all`, and of `PlusIfPrinted`,
  `_term_parts`, `revenue_checks` and `expense_checks`, and the comment on `_sparse_blank` that
  names `PlusIfPrinted`.
- `docs/deviations/step-08.md`: an entry for shapes 1 and 2 with the counts of fact 3, an entry
  for the two cells that wait, and the calls below under "The calls the owner may overturn".
- `docs/followups.md`: the five open cells with what each needs, the May cell of fact 8, and
  follow-ups 2, 3 and 10 of pull request 119 as closed.
- `docs/plan-notes.md`: for the plan of the rule of question 3, the measurements of fact 5. The
  note "A correction and a sum with a tolerance" goes, since shape 0 answers it.
- `docs/progress.md`: step 8's row, the release, and the three gates decision 48 still holds.

## Questions for the owner

The hub asks these with the plan, and one go answers them all. The check table and the release
assume a yes to the first two.

1. **The two acknowledgments of FY2008 Q2 cash.** His sign-off named cells. The last message
   said it "carries" the two acknowledgments, and he has not said yes to them in his own
   words. Fact 7 gives both. Without them FY2008 Q2 cash stays held and FY2008 Q1 releases
   alone. Recommended: yes.
2. **The two cells of fact 8.** He gets a sheet of each with this plan. Total Current
   Revenue's Total needs no record: it stays 3,696.3 as the scan read it, and the second
   acknowledgment of question 1 gives the gap of 0.4 to the page. The May cell of Locally
   Generated Non-tax is not settled between 17.8 and 17.6. The evidence leans to 17.6, and no
   sum can tell the two apart, so it is a cell for the rule of question 3. Recommended: it
   publishes 17.8 in this release, as every cell does that the scan read with confidence, and
   it waits for that rule with A056 and A107. The other choice is a null reading, which
   publishes it blank and stops the two sums that read it.
3. **A reading no sum can test.** He signed A056 as 5.8 and A107 as 27.6. Both are very likely
   right: three later reports print 5.8, and a row that misses by 0.6 is not seen once in the
   editions with a text layer. No sum on either page can tell his value from the scan's, and
   fact 5 shows that taking a correction on its fit would pass a wrong value up to 9% of the
   time. Publishing them takes a new kind of record: his reading of a digit, marked in the
   release as one that no sum can test. That goes past the fourth limit of decision 36 as
   decisions 42 and 49 left it, which asks of a correction that changes a digit a sum that
   fails with the scan's value. It is a design of its own, with a closed list to change (hard
   rule 6). Recommended: yes to the rule, planned as the next small piece, with the two cells
   blank in this release.

**His answer, December 21, 2026.** The hub showed him the three questions with this plan. It
gave the two acknowledgments by their numbers: "Total Disbursements prints 3,982.7 and its parts
add to 3,803.3. The 179.4 missing is Prior Year Encumbrances, which prints a Total of 0.0 where
its months add to 179.4", and "Total Cash Receipts prints 3,787.9 and its parts add to 3,787.5,
which is 0.4 short", with "I recommend yes. Without them FY2008 Q2 cash stays held and Q1
releases alone." On the two cells it said "Total Current Revenue's Total stays 3,696.3, as the
scan read it" and, of the May cell, "I recommend it publishes 17.8, as the scan read it, and
waits for the rule of question 3. The other choice is a blank." On A056 and A107 it said "I
recommend yes to that rule as the next small piece, with the two cells blank in this release."
It listed the calls below and asked "Do you say yes to the two acknowledgments, to 17.8 for the
May cell, and to the rule for A056 and A107 as the next piece, and should I start the Opus
build session for this pull request?" It asked the same twice more under news of pull request
119, and last as "Should I start the Opus build session for the FY2008 cash pull request, with
a yes to its three questions as recommended?" He answered "Yes".

So the two acknowledgments of shape 4 go in, the May cell publishes 17.8 with no record, and
A056 and A107 keep their null readings in this release. The rule for a reading no sum can test
is the next piece, with a plan of its own, and is no part of this pull request.

## Calls the owner may overturn

- **A cash correction is his reading, and its sum proves only that the scan's value is
  wrong.** Under the rounding a cash sum allows, between 3 and 13 values pass in place of each
  of the 17 (fact 2). He was told that a check proves these cells, and not this limit. For
  seven of the 17 the blind read of December 20 holds the scan's digit and not his: A020,
  A024, A060, A102, A109, A129 and A136 (shape 6).
- **The gate asks more of a correction** (shape 0). It refuses none on the branch. In a cash
  column, a text that reads as no number can now take a correction only if it keeps its
  digits.
- **A056 and A107 keep their null readings in this release**, though he signed both. They wait
  for the rule of question 3.
- **The two totals leave out a line that prints nothing** (shape 2), and a part no reader could
  read stops its sum (shape 1). He was not asked about either. They prove A152 and A153, and
  they change the proofs and the check ids of ten published scans as "The release" says, and no
  value.
- **P42 and P44 change a published table.** Table O-3 of FY2008 Q1 is released, so two of its
  blank rows gain a value: P42 confirms 20,477,836, and P44 reads 110,066 where the scan read
  110,086. Each crop read gave its tens digit as an 8, and two exact sums give 110,066.
- **P09 is recorded though its table stays held.** It reaches no release file until Table O-2
  of FY2008 Q2 passes its gate.
- **A015 and A054 publish with the proof `unchecked`.** Each is a signed reading that confirms
  the scan, and each waits for a sum that an open cell stops.
- **The three cells he left blank differ from the old release**, which holds 11.6, 23.6 and
  3.6 for A009, A013 and A063. The new release holds no value for them.
- **Ten signed values differ from the old release** (fact 10). Each is his reading.
- **The May cell of Locally Generated Non-tax publishes 17.8**, as the scan read it, while the
  evidence leans to 17.6 (question 2).
- **Total Current Revenue's Total stays 3,696.3** with no record of its own, and the
  acknowledgment of the receipts total rests on it.

## Risks to probe

0. **A cell that shape 0 stops.** Fact 11 measured the two rules with a patch in memory, on the
   records of this branch and of this plan. If a record is refused as built, the build stops
   and reports the record and the sums around it. It does not widen the rule.
1. **The parts of the two totals in every era.** Fact 3 measured them on 152 table instances
   with a patch in memory. F3 holds them as built. If a fixture's table holds a child that
   shape 2 does not list, the list gains it, and the pull request says so.
2. **A pin that moves by more than its cell.** `SCAN_GAPS` in
   `tests/test_personal_services_checks.py` counts, for each scan, the sums of three kinds that
   miss an operand: citywide sums, differences and parent sums. For Table O-3 of FY2008 Q1 it
   holds (14, 13, 14). Codex applied P42 and P44 in memory and got (13, 12, 13): the two
   readings give three sums back, and the citywide gap that goes is overtime `ytd_actual`,
   which `SCAN_CITYWIDE_GAPS` names. If a count moves otherwise, the build stops and reports
   it.
3. **`tests/test_signed_cells.py`.** It names P09, P42 and P44 as unsigned and pins the sha of
   the FY2008 Q1 records file less its own records. The build changes those pins and no claim
   of that plan's 43.
4. **The old release on the two editions.** Fact 10 counted the differences with a helper that
   imports the comparison of `tests/test_qcmr_names.py`. The test itself has not run with the
   records in. A difference it finds beyond fact 10 is reported before any line is written.
5. **The evidence lines.** 164 `null_reading` lines of `docs/evidence/resolved/qcmr_cash_*.tsv`
   name cells that now have a value. Shape 6 says what becomes of each, from Codex's run and
   the files as they stand. If the comparison as built asks a line of another cell, or a line
   fits no kind, the build reports it before it writes one. It changes no line of another
   edition, and the two lines of P42 and P44 in `qcmr_personal_services.tsv` follow the same
   three kinds.
6. **The canary.** `tests/test_canary.py` names both checks by id and serves cash pages. Shape
   2 keeps the ids. If the golden manifest moves, the pull request says which line and why.

## Verification

The Build session runs `just gates`. Codex runs `codex-review pr fy2008-cash <base>` and reads
the fix diff. The pull request quotes: pytest's summary line of the held tests of F8 with none
skipped; the one finding of Table O-2 of FY2008 Q2's gate, `heading_mismatch`, and its three
open failures by key and residual, with no `check_all_missing`; the counts of F4; and what the
script of F13 to F15 printed, with the diff's sha.

## Codex review

Codex reviewed the plan at `41bebce` (`.codex-review/fy2008-cash-plan-41bebce3.md`) and gave
thirteen findings. The hub confirmed each, by rerunning its command or by reading the lines it
cites, and revised the plan for each. None was dropped.

1. **A test before its records.** F3 asked for a pass of December and February at the commit
   of shape 2, while both totals are null readings until the records. F3 now holds only what
   is true at both commits, and F7 owns the two months and the part put back.
2. **166 valued cash rows.** There are 164, with A056 and A107 null. F9 and risk 5 say so, and
   F9 names the five null rows.
3. **One explanation for a difference, and the crop file.** Shape 6 and F10 keep a line only
   where no rule holds the difference, and the pull request may touch
   `docs/evidence/crops/qcmr_resolved.tsv`.
4. **A correction the blind read does not bear out.** No kind fit A020, and A109 passed on its
   read alone. Shape 6 ties a `corrected` line to its record and keeps the blind read, F10
   refuses both cases, and "The design" changes the kind's sentence.
5. **The signed list as its own answer.** F5 pins the sha256 of the list.
6. **A proof in two halves.** Shape 0 asks one result to refute and to stand alone, and G2
   holds Codex's case.
7. **Every other result.** F4 compares each instance with the old declarations, and F15
   compares each published row's `check_ids` and proof with the release before.
8. **A count is not a row.** F14 reads the diff by key and value, tied to its sha.
9. **The 43 in one release.** "The release" stops for his choice, his look at their sheets and
   a go that names both.
10. **The held tests.** F8 names the test of the 323 pairs and the held test of Table O-3, and
    "The pull request" says which skips stand.
11. **What `SCAN_GAPS` counts.** Risk 2 gives the three counts and the sums that come back.
12. **Two more sentences of the design.** "The design" names section 3.2 and the comment of
    section 2.1.
13. **One finding and three failures.** "Verification" says so.
