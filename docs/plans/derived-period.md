# The period of a derived column, and the corrected release

This plan takes a Plan run and Codex's review of the plan (`docs/plans/README.md`, "Which track
a step runs on"). Its diff changes the period a value is published under, so the light track
does not fit. Design section 15 has no entry for it, so the plan holds its own check table. Its
design changes are recorded in `docs/deviations/step-06.md`.

Codex's review of the design after step 6 (`docs/reviews/codex-2026-12-03.md`, pull request 76)
found that release `2026.12.02` dates Table P-1's variance column, `over_under`, by the fiscal
year of the adopted budget. The page prints it under MONTH END ACTUAL, for the period ending at
the quarter end. The cause is one sentence of design section 2.2: a derived column "takes
`window`, `value_year` and the period from its first operand". Finding 10 of the same review
has the same cause: the rule refuses a column whose first operand is itself derived.

## The owner's decision

On December 3, 2026 the owner was shown the planning hub's count from the published CSV:
`over_under` has 1,174 rows, all `window=fiscal_year`, and in 880 of them, in 15 editions,
`period_end` is June 30 of the fiscal year where the page prints a quarter end. The example was
`TOTAL ALL FUNDS` of FY2026 Q1: adopted 34,408 (fiscal year, to 2026-06-30), month-end actual
28,651 (quarter, to 2025-09-30), variance 5,757 published to 2026-06-30. He was told that the
values, labels and edition ids are right, that the bucket is private, and that a fix changes the
CSV and the rows Parquet and means a corrected release and a change to the design's rule.

He was asked first "Which period does a budget-less-actual variance take, in every table: 'The
actual's quarter' or 'Keep fiscal year'?", and then, with the recommendation to fix it now in
its own small pull request with a corrected release before step 7's plan, "The variance's
period: 'Quarter end, fix now', 'Quarter end, fix in step 7' or 'Keep as published'?" He
answered "Quarter end, fix now".

Three readings are the hub's and not his words:

- that the answer covers every budget-less-actual variance in every table;
- that "fix now" is the go for this Plan run;
- that the review's false sentences and its notes for later plans ride in this pull request,
  which he was shown as a recommendation and did not change.

The pull request records the decision as decision 27 of design section 16, in these words and
with the three readings marked as the hub's.

## The owner's go (December 3, 2026)

On December 3, 2026, in the planning hub, the owner was shown one message that covered this
plan, the short-forms plan and pull request 76. For this plan it said: one pull request, then
the corrected release, then a docs record; only the 1,174 variance rows change, in window and
period; a derived column names the operand that dates it; publishing still needs his go typed in
the build session. It put the plan's two questions and its call to him in these words:

- "The other columns of two periods (71 in later tables, none built): date a change at its
  later period, and a percent of budget by its actual. This is what the old rule already gave
  for 65 of them."
- "One `CLAUDE.md` sentence is false for a usage error. Proposed: "Keep typer's own traceback
  printing off, so that once a command has loaded its settings every line it prints passes
  through `hide_keys` (hard rule 8).""
- "Its call: no line in the manifest about `2026.12.02`, since the bucket is private."

The hub wrote "I recommend going ahead with both as written", and asked "Do you give the go to
build both plans as recommended and to merge pull request 76: 'Go on all three' or 'I have
changes'?" He answered "Go on all three".

Three readings are the hub's and not his words:

- that "as recommended" answers question 1 as this plan recommends, so decision 28 is written;
- that it takes the `CLAUDE.md` sentence as proposed, so this pull request changes that one
  sentence;
- that the call on the manifest stands, so no note is added.

## What a run found

Every count here comes from a run of this Plan session at `main` `9c9b203`, on the plan of the
20 fixture tables, with the fix sketched in place and then removed. The scripts are in
`derived-period-scripts/` of the hub's notes folder.

1. **Only the variance's rows change, and only in window and period.** The plan holds 11,704
   rows, and 1,174 are `over_under`, in all 20 editions. All 1,174 change `window` from
   `fiscal_year` to `quarter`. `period_end` changes in 880, the rows of the 15 editions that end
   on September 30 (294), December 31 (294) and March 31 (292). `period_start` changes in 880,
   the rows of the December (294), March (292) and June (294) editions. No row changes
   `value_year`, since the fiscal year of a quarter's end is the fiscal year it was dated by. No
   other field of any of the 11,704 rows changes, and the other 10,530 rows are equal field for
   field.
2. **Every `over_under` row then carries its `actual_total` row's window and period.** All
   1,174 have an `actual_total` row of the same edition and row key, and equal it in `window`,
   `value_year`, `period_start` and `period_end`.
3. **The period is then the day the page prints.** The 40 grid pages of the 20 editions each
   print `FOR THE PERIOD ENDING` and a day. The 4,696 rows of the four columns under MONTH END
   ACTUAL (`actual_general`, `actual_other`, `actual_total` and `over_under`, 1,174 each) all
   end on the day their own page prints. At `9c9b203`, 880 of them do not.
4. **`is_canonical` and `subject_key` do not change.** Every derived row has no `subject_key`
   and is canonical, before and after (shape 10 of `docs/plans/step-06.md`). The new period
   makes that rule say less than it did: the 1,174 rows held 296 distinct pairs of row key and
   `period_end`, and now hold 1,174, so no two editions print a variance of one row for one
   day.
5. **Two files change and one does not.** The rows Parquet becomes
   `5d72955b409441884c47dec51fa487dde0a20ccfa7f3a134a8dfb92614c86d48` and the CSV
   `1a439c59ba0da5c71d2d7454ab98db08b6347431494d48deca226c504b5eb425`, the CSV sha that Codex
   reported. The checks Parquet stays
   `b157155f22e15517fab51bad204911d5cd4ad812b8572cffa367086dd7ee3293`.
6. **Set back, the new rows are release `2026.12.02` byte for byte.** With each `over_under`
   row's `window`, `period_start` and `period_end` replaced by those of its `adopted_total`
   row, `encode_parquet` and `encode_csv` give the two rows files of `2026.12.02`, by sha. With
   `value_year` of each variance changed first, they do not. So one test can hold every other
   field to the published release with no bucket and no new fixture.
7. **The corrected release plans with an empty diff.** `plan_release` of the 20 checked
   editions on top of the old rows gives `ReleasePlanned`. Its diff is
   `c61e0fc20821a5e1c31af555d1fe4727b886c93479f3b8c1f66be349700078de`, the sha of a diff with
   five empty lists, since the diff covers keys, values and entities and no period (follow-up
   20 of pull request 73).
8. **Seven tests fail on the fix, and `ty check` passes.** `uv run pytest` gave 13 failed, 1,436
   passed and 12 skipped: the pin, the canary's golden manifest (it holds the two rows files'
   shas), `test_every_over_under_row_is_derived_and_canonical`,
   `test_every_release_row_carries_its_columns_description`,
   `test_every_release_row_publishes_the_fiscal_year_of_its_period_end` (2,352 rows now have a
   `value_year` that is not their calendar year, 588 in each of the four MONTH END columns,
   where 1,764 did), the seven cases of
   `test_a_release_file_with_a_value_outside_the_vocabulary_fails_validation`, which look for
   `,derived,none,fiscal_year,,,difference,`, and
   `test_each_positions_column_means_what_the_page_prints_over_it`.

## The rule, for every derived column

The prototype `docs/prototype/vocab/tables.py` declares 121 derived columns in 19 tables, Table
P-1's among them. The counts below describe those declarations and their sample scopes. Only
P-1's is built and read against its pages. The rest are provisional until their step reads a
page (design section 17.3). Sorted by how the periods of their operands relate:

| Class | Columns | The old rule gives | The new rule gives |
| --- | ---: | --- | --- |
| Every operand covers one window and period | 41 | that window and period | the same, with no operand named |
| A budget less an actual inside the budget's own year | 8 | the budget's fiscal year | the actual's window and period: P-1 by the owner's decision, the other 7 by the hub's reading of it |
| An actual as a percent of the budget of its year | 5 | the actual's window and period | the same, with the actual named (question 1) |
| A change from an earlier period to a later one, the later first | 60 | the later period | the later period, with that operand named (question 1) |
| An operand is itself derived | 7 | refused with `ValueError` | dated: 6 as a change, 1 as one period |

The columns, by table and era of the prototype:

- **One window and period, 41.** `qcmr_obligations` `ytd_variance`, `projection_vs_adopted` and
  `projection_vs_target` (5 over its two eras), `qcmr_personal_services` the same (5),
  `qcmr_cash_revenue/legacy` `under_over`, `bib_history` `estimate_increase` in the eras `six`
  and `seven`, `sales` `share` (2), `supp_activity` `unencumbered` and `percent`,
  `supp_revenues` `percent`, `supp_capital_activity` `net_adjustments` and `net_available`,
  `wage_residency_detail` the resident and nonresident percents (10), `wage_residency_summary`
  the shares (10), and `qsmr_operating/of_2023` `over_under`.
- **A budget less an actual of its year, 8.** `qcmr_positions` `over_under` (fiscal year to
  `quarter`), `collections_city` and `collections_school` `remaining` in both eras (4, fiscal
  year to `fiscal_ytd`), and `qsmr_positions` `variance_operating`, `variance_categorical` and
  `variance_total` (fiscal year to `quarter`). The three QSMR columns are the prototype's
  declaration, adopted less actual. The dossier says of the District's P-1 "Difference is
  filled minus projected", and that the FY2016 Q2 table "extracts scrambled"
  (`docs/evidence/dossiers/QSMR.md`). Step 14 reads a rendered heading and row before it
  chooses the operands or the one that dates them.
- **A percent of budget, 5.** `collections_city` and `collections_school` `pct` in both eras
  (4), and `qsmr_operating/of_2016` `pct_of_budget`.
- **A change, 60.** `collections_city` `increase` (2), `collections_school` `increase` and
  `month_increase` (4), `rtt` the changes and percents of its five comparison eras (24),
  `sales/eleven` (5), `wage_industry` (5), `wage_residency_detail/first` the four changes,
  `wage_residency_summary` `combined_change` and `combined_pct` (6), `supp_revenues`
  `increase`, and Budget in Brief: `bib_history` `budget_increase` (3), `estimate_increase` in
  the era `five` and `prior_increase`, and `increase` and `percent` of `bib_fund_summary` and
  `bib_revenue_schedule` (4).
- **Derived from a derived column, 7.** `wage_residency_summary` the six changes between two
  years' shares, and `supp_capital_activity` `ending_net_available`, whose operands cover one
  fiscal year.

He was asked about a budget-less-actual variance and shown P-1's. So three kinds stay apart
wherever this plan, the design or a note names them:

- **A variance against the actual of the budget's own year.** P-1's `over_under` is his
  decision. That it covers the other seven columns of the second row is the hub's reading.
- **A percent of budget.** The five columns of the third row are an actual as a percent of its
  budget, not a difference. They come out the same under the old rule and the new. Question 1
  asks him.
- **A change across periods.** The 60 columns of the fourth row and six of the fifth. One of
  them is a budget less an actual: `bib_history/seven` `prior_increase`, which the FY2027
  books print as the FY2026 adopted obligations less the FY2025 actual obligations
  (`docs/evidence/dossiers/BIB.md`, the seven-column era). The prototype's sample scope puts
  it a year earlier. It is a budget and an actual of two years, so it is a change, and this
  Plan session reads it as outside his decision. Question 1 asks him.

### The mechanism

The column names the operand that dates it. The alternatives were a rule by `How`, and a window
and year of the derived column's own. A rule by `How` cannot tell `over_under` from
`bib_history` `budget_increase`: both are a difference whose first operand is a budget, and one
takes its second operand's period and the other its first's. A window and year of its own would
repeat what an operand already says, and the two could drift apart. A name can not.

```python
# datadesk/core/measures.py
@dataclass(frozen=True, slots=True)
class Derived:
    how: How
    of: tuple[str, ...]
    dims: Dims = ()
    dated_by: str | None = None   # the operand whose window and period the column is published
                                  # under; None when every operand covers one window and period
    # __post_init__ also: ValueError for a dated_by that is not one of `of`


def dated_as(measures: MeasureSet, row: RowKey, column: str) -> Stated: ...
    # the stated column whose window and period a column is published under. A stated column:
    # itself. A derived column with dated_by: dated_as of that operand, so an operand that is
    # itself derived is followed to a stated one. A derived column with none: every operand's
    # dated_as has one window, year and month, and it returns the first. ValueError when they
    # differ, when a column on the way is NotPublished, and when a column dates itself
```

`_described` in `core/release/rows.py` takes `dated_as(measures, row, spec.column)` where it
took the first operand's meaning, and its `ValueError` for a derived first operand goes.
`Derived.dims`, `how`, `derived_from`, `kind` and `version` are as before. `description` is
unchanged, so `dated_by` is not part of what makes two columns one description. Table P-1
declares `Derived(How.DIFFERENCE, of=("adopted_total", "actual_total"),
dated_by="actual_total")`.

A column whose operands cover two periods and that names none is refused, so the next table
cannot repeat this defect by leaving a field out. That is why `dated_by` has no default operand.
No pinned list gains a member: `How` and `Window` are unchanged (hard rule 6). The choice is
reversible. Only `over_under` uses it today, and a later step that finds the name wrong for a
table changes that table's declaration.

## The check

Each test is written first and fails at `9c9b203`, or on the mutant its row names. Each run is
recorded in the pull request.

| Clause | What it says | The test, and the run that proves it |
| --- | --- | --- |
| V1 | Each `over_under` row is published under the window and period of its `actual_total` row. | `test_every_over_under_row_is_dated_as_its_actual_total_row` in `tests/test_positions_release.py`: each of the 1,174 rows equals the `actual_total` row of its edition and row key in `window`, `value_year`, `period_start` and `period_end`. It fails at `9c9b203` on all 1,174. `test_every_over_under_row_is_derived_and_canonical` now requires `(Window.QUARTER, 2026)` of the four FY2026 totals, and 1,174 distinct pairs of row key and `period_end`. |
| V2 | A row under MONTH END ACTUAL ends on the day its page prints. | `test_a_month_end_row_ends_on_the_day_its_page_prints` in `tests/test_positions_release.py`: for the 40 grid pages of the 20 fixtures, the day after `FOR THE PERIOD ENDING` is the `period_end` of each of the 4,696 rows of `actual_general`, `actual_other`, `actual_total` and `over_under` on that page. It fails at `9c9b203` on 880 rows in 15 editions. |
| V3 | No other field of any row differs from release `2026.12.02`. | `test_only_the_variance_s_window_and_period_differ_from_release_2026_12_02` in `tests/test_positions_release_plan.py`: the rows of the plan, with each `over_under` row's `window`, `period_start` and `period_end` set to those of its `adopted_total` row, encode to the Parquet and CSV shas of `RELEASE_2026_12_02`, and the plan's checks file has that release's sha as it stands. It fails when the fix changes any other field of any row, such as `value_year`, `is_canonical` or `dims`. |
| V4 | The plan of the 20 tables gives the three pinned data files. | `test_the_plan_of_the_20_tables_gives_the_pinned_data_files` in `tests/test_positions_release_plan.py`, which requires the three shas of fact 5 under the name `PINNED_DATA_FILES`. It replaces `test_the_plan_of_the_20_tables_gives_the_data_files_of_release_2026_12_02`. |
| V5 | A derived column is dated by the operand it names, through a derived operand to a stated one, and a column of two periods that names none is refused. | In `packages/datadesk/tests/core/test_measures.py`, on measure sets built in the test: `test_a_derived_column_is_dated_as_the_operand_it_names`, `test_a_dating_operand_that_is_derived_is_followed_to_a_stated_column` (a change between two shares), `test_operands_of_one_window_and_period_date_a_column_that_names_none` (stated operands, and `ending_net_available`'s shape), `test_operands_of_two_periods_with_no_dating_operand_are_refused` (P-1's variance without the name, two fiscal years, and two month columns of one year with `month=1` and `month=2`, which also give the month of the one that is named), `test_a_column_dated_by_an_unpublished_column_or_by_itself_is_refused`, `test_derived_refuses_a_dating_operand_it_does_not_read`, and one case where a `RowMeasure` replaces the dating operand's spec on a row. |
| V6 | The catalog rules refuse a published derived column that `dated_as` refuses on a row the overrides can meet. | `measure_problems` in `tests/test_table_catalog.py` calls `dated_as` for each published derived column under the empty row key and under the union of each set of the overrides' `match` parts that names no part with two values, since `measure_for` applies every override whose parts a row carries. It gives a problem that names the column and the row key when `dated_as` raises. `test_a_variance_that_names_no_dating_operand_fails_the_catalog_rules` plants P-1's `over_under` without `dated_by`. `test_two_overrides_that_meet_on_one_row_fail_the_catalog_rules` plants one override of the variance's operands on `dept=phl_dept_fire` and one of an operand's window on `breakdown=civilian`, which each pass alone, and requires the problem for the row that carries both. `test_each_positions_column_means_what_the_page_prints_over_it` expects the declaration with `dated_by="actual_total"`. |
| V7 | Each sentence of the design, the docstrings and the rules that states the old rule is gone or true. | The sentences are listed under "The design". Codex reads each against the code. |
| V8 | The canary's golden manifest is the canary's manifest. | `tests/golden/canary_manifest.json` is rebuilt with the command of `docs/progress.md`. Its diff is four lines, the sha and the size of the two rows files, as this Plan session's run of that command gave, and the pull request shows the diff. |
| V9 | The release writer publishes a derived column under the period `dated_as` gives, whatever it is. | `test_a_column_dated_through_a_derived_operand_publishes_the_stated_column_s_period` in `tests/test_positions_release.py`: `to_release_rows` of one P-1 table, with a planted measure set in which `adopted_other` is the difference of `adopted_total` and `adopted_general`, and `over_under` is derived from `adopted_other` and `actual_total` and dated by `adopted_other`. Each `over_under` row has `window` `fiscal_year` and the `value_year`, `period_start` and `period_end` of its `adopted_total` row. It fails at `9c9b203`, where the writer raises for a derived first operand, and on a writer that gives every derived column `Window.QUARTER`, which passes V1 to V4. |

V10 is the one clause that the pull request cannot prove. The docs pull request that records
the corrected release owns it, and "The pin, and the corrected release" gives its evidence.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| V10 | The corrected release holds the pinned files and follows `2026.12.02`. | The plan that the `--publish` run printed, which is the `ReleasePlanned` it passed to `run_release`, names `previous 2026.12.02`, the three shas of `PINNED_DATA_FILES` and the diff of fact 7. The run ended with `released <id>: the pointer names it`. A later run with the next id and no `--publish` prints `previous <id>` and an empty diff. The docs pull request quotes the three outputs. |

Three tests of fact 8 change what they expect. The helper of
`test_every_release_row_carries_its_columns_description` takes a derived column's window from
the operand that `dated_by` names, which it requires to be stated, and never from `dated_as`,
which would test the code with itself.
`test_every_release_row_publishes_the_fiscal_year_of_its_period_end` expects 2,352 rows and the
four MONTH END columns. The vocabulary test looks for `,derived,none,quarter,,,difference,`.

## The pull request

One pull request, `fix(datadesk): date a derived column by the operand it names`, on the branch
`fix/derived-period`, with `main` as its base. It is not part of a stack. It makes no call to
R2, no request to the City and no release, so `just gates` runs with the four
`DATADESK_CONTRACT_S3_*` variables unset, and the pull request says the S3 cases skipped.

It may touch:

- `packages/datadesk/src/datadesk/core/measures.py`, `core/release/rows.py` and
  `core/tables/qcmr_positions.py`;
- `packages/datadesk/tests/core/test_measures.py`, `tests/test_positions_release.py`,
  `tests/test_positions_release_plan.py`, `tests/test_table_catalog.py` and
  `tests/golden/canary_manifest.json`;
- `docs/design.md`, `docs/deviations/step-06.md`, `docs/progress.md`, `docs/plan-notes.md` and
  `docs/followups.md`.

It does not touch `docs/prototype/vocab/`, a word fixture, an encoder or `core/vintage.py`. Two
of the owner's choices add files, and only on his word. With his yes to question 2 it changes
the one sentence of `CLAUDE.md`. If he overturns the call on the manifest's note, it adds the
line to `packages/datadesk/src/datadesk/data/catalog.toml` and to the `DatasetSpec` that
`tests/test_catalog_data.py` expects, and V8's diff of the golden manifest then also holds the
note and the manifest's own sha. The code and the design are one commit and the notes of "What rides
along" a second, so a reader can take them apart. They are one pull request because the notes
add nine short entries to two files and change no code. A second pull request would cost the
owner a second landing.

The notes cite `docs/reviews/codex-2026-12-03.md`, which pull request 76 adds. The pull request
says so in its text when 76 has not landed.

## The pin, and the corrected release

`tests/test_positions_release_plan.py` holds two sets of shas after this pull request:

- `RELEASE_2026_12_02`, unchanged: the three data files of the published release. V3 requires
  them of the rows set back.
- `PINNED_DATA_FILES`: the three data files that the plan of the 20 tables gives at the head.
  V4 requires them. The name gives no release id, because no release holds these bytes when the
  pull request lands.

In order:

1. The pull request lands on the owner's word.
2. In the Build session, at the landed commit of `main`,
   `uv run --env-file /Users/nhand/DataProjects/phillyledger/.env datadesk release <id>` plans
   the release and prints the plan. It only reads the two buckets. The id is the day of the
   publish as `YYYY.MM.DD`, which is `2026.12.03` on December 3. The session checks that the
   plan prints `previous 2026.12.02`, the three shas of `PINNED_DATA_FILES`, `20 editions,
   11704 rows, 6 checks`, the two withheld records, and the diff line of fact 7 with five zero
   counts.
3. The owner types his go for that release id in the Build session. The session runs the
   command again with `--publish`. No `--accept-diff` is needed, since the diff has no key or
   entity change. The executor stages the files, publishes them, reads each back and moves the
   pointer from `2026.12.02`. The folder `releases/2026.12.02/` stays in the bucket.
4. The session checks the release it published, which is V10. The `--publish` run plans again
   and prints that plan before its first write, so the printed plan is the one it published.
   It must name `previous 2026.12.02`, the three shas of `PINNED_DATA_FILES` and the diff of
   fact 7, and the run must end with `released <id>: the pointer names it`, which follows the
   read-back of each published file. A second run of `datadesk release` with the next id and
   no `--publish` then prints `previous <id>` and an empty diff.
5. A docs pull request records the release in `docs/progress.md` and
   `docs/deviations/step-06.md`: its id, the commit, the owner's words, the manifest's
   `previous`, the three shas and the three outputs of V10.

The command plans and publishes in one run, so nothing stops between the plan it prints and its
first write. A stop there would change the release protocol, which this fix does not. The plan
of step 2 and the plan of step 3 differ only if the pointer moved between them, and the
pointer moves only on the owner's go. The pointer's precondition holds the published plan to
the pointer it read. If step 4 finds another predecessor, the session reports it to the owner
and publishes nothing more.

What the owner sees in step 2 does not show the change, because the diff has no period. Two
things show it: the Parquet and CSV shas differ from those of `2026.12.02` and the checks sha
does not, and V1 to V3 passed at the commit the release is planned from. The pull request's
text gives the four `TOTAL ALL FUNDS` rows of FY2026 as they will publish: 5,757 to
2025-09-30, 5,266 to 2025-12-31, 5,335 to 2026-03-31 and 5,147 to 2026-06-30, each `quarter`
and `value_year` 2026.

## The design

Hard rule 7: the design changes in the same pull request, and `docs/deviations/step-06.md` gets
one entry, "A derived column is dated by the operand it names", with the rule, the reason, the
runs of facts 1 to 6 and the sections below. It also records the new pin and the call of
"Calls the owner may overturn".

| Where in `docs/design.md` | What changes |
| --- | --- |
| Section 2.2, the `Derived` sketch (line 1435) | It gains `dated_by`, with its comment. |
| Section 2.2, "What these make impossible" (line 1497) | It gains: a derived column whose operands cover two periods and that names none to date it. |
| Section 2.2, after `ReleaseRow` (line 1836) | "It takes `window`, `value_year` and the period from its first operand" becomes the rule: the column is published under the window and period of the stated column that `dated_as` gives, and Table P-1's `over_under`, the adopted budget less the month-end actual of the same fiscal year, takes the quarter of `actual_total` (decision 27). A sentence on a percent of budget or on a change across periods is written only with the owner's answer to question 1. |
| Section 3.2, the signatures of `measures.py` (line 2619) | `dated_as` joins them, with its comment. |
| Section 3.2, the comment on `to_release_rows` (line 2808) | "for a derived column whose first operand is not stated" becomes "for a derived column that `dated_as` refuses". |
| Section 5.1, the P-1 sketch (line 3728) | The variance carries `dated_by="actual_total"`. |
| Section 5.2, the supplemental sketch (line 3978) | `increase` is a change between two fiscal years, so under the new rule its sketch names an operand. It carries `dated_by="actual"` with the owner's answer to question 1, and a comment that step 12 sets it without one. |
| Section 6.4 (line 4687) | The sentence on the four `over_under` cells of FY2026 gains that each is dated at its own quarter end. |
| Section 11.2, the catalog test (line 5202) | It gains: every published derived column is dated, so `dated_as` raises for none. |
| Section 12.3, the row of `core/measures.py` (line 5473) | `dated_as` joins the names. |
| Section 16 | Decision 27, as "The owner's decision" gives it. Decision 28 with his answer to question 1. |
| Section 17.2 (line 6387) | "`ReleaseRow` with 33 fields" becomes 39, the count of `len(dataclasses.fields(ReleaseRow))` (finding 15). |

The docstrings that state the old rule change with the code: `ReleaseRow.window` ("A derived
column takes its first operand's"), `to_release_rows` and `_described` in `rows.py`, and
`Derived` in `measures.py`. `docs/progress.md` gains one note for every session: a derived
column of two periods names `dated_by`, the two sets of shas, and the size of `measures.py`
against its estimate of 230.

## What rides along

From Codex's review, as pull request 76's table sorts it. Each note restates its row of that
table with the evidence the review session reran, cites the finding by number, and adds no
claim.

- **Design sentence.** Finding 15, the count in section 17.2, above.
- **`docs/plan-notes.md`, one entry for each plan.**
  - Step 7: findings 2 (a check set that names no table gives no result, and every gate
    passes), 3 (an indexed edition that is never parsed is neither released nor listed as
    withheld) and 4 (a grid's own `PERIOD ENDING` line and fiscal-year heading are never
    checked). The entry adds that V2 is a test over the 20 fixtures and no check of the gate,
    and that the older editions of `p1_ten_columns` take the variance's period from this rule.
  - Step 8: finding 9 (the July and year columns of the cash opening and closing balances
    share a subject, and `select_canonical` raises).
  - Step 9: the collections tables declare three kinds. `remaining` (4) is a budget less the
    actual of its year, and names `fytd` by the hub's reading of decision 27, which the step's
    plan confirms on the page. `pct` (4) is a percent of budget, and `increase` and
    `month_increase` (6) are changes across periods.
  - Steps 10 and 12: what is left of finding 10. The writer no longer refuses a column derived
    from a derived column. The six residency share changes of step 10 each name an operand,
    and `ending_net_available` of step 12 needs none. The changes across periods of the tax
    families (44) and of `supp_revenues` (1) name an operand too.
  - Step 11: Budget in Brief's nine changes across periods, with `prior_increase` of the
    seven-column books and the prototype's sample scope, as "The rule" gives them.
  Each of these entries says, for a percent of budget and for a change across periods, what
  the owner answered to question 1, in his words. If he has not answered when the pull request
  is built, the entry says that the question is open and that the step's plan asks it.
  - Step 13: findings 6 (the manifest is published first in the release bucket), 11 (sections
    3.2 and 4.1 disagree on whether `watch` downloads a PDF), 12 (the reader sketch checks no
    pinned sha) and 13 (`ArticleFigure.cells` and `Withdrawal.archive_bytes` name too little).
    Also whether `releases/2026.12.02/` stays when the bucket opens to the public.
  - Step 14: finding 14 (the release drops `line_no`, and three design sentences disagree on
    whether it is published), and the four QSMR columns of the rule's second and third rows,
    with the dossier's "filled minus projected" against the prototype's adopted less actual.
  Findings 11 and 14 are conflicts between design sentences that their own steps' plans
  settle, so they are notes and no sentence changes here.
- **`docs/followups.md`.** Finding 7 (`bound_of` computes in the caller's decimal context) and
  finding 8 (a typer usage error prints its arguments without `hide_keys`), each with the
  review session's reading that it breaks no hard rule as written.

### A rules sentence, for the owner to read

Finding 8 also shows that one sentence of `CLAUDE.md`, under Code, is false of a usage error:
"Keep typer's own traceback printing off, so every line `datadesk` prints passes through
`hide_keys` (hard rule 8)." typer prints a usage error before a command runs, and that line
does not pass through `hide_keys`. A secret reaches it only when it is typed as an argument.
A command also prints its `MissingSettings` message directly, before it has settings to hide.

The proposed words, which follow design section 4.2's "Once `Settings` is loaded": "Keep typer's
own traceback printing off, so that once a command has loaded its settings every line it prints
passes through `hide_keys` (hard rule 8)."

`CLAUDE.md` is the rules, so this pull request changes it only on the owner's word (question
2). Without it the sentence stays and follow-up 8 says it is false.

## Questions for the owner

1. **The period of the other derived columns of two periods.** Recommended: a change from an
   earlier period to a later one is dated at the later period, and an actual as a percent of
   its budget is dated by the actual, as the variance is. It covers 71 columns of steps 9 to 12
   and 14, none built or published yet: 60 changes, the six changes between two derived shares,
   and five percents of budget. Examples: School collections' "FYTD Increase (Decrease)", July
   to the month this year less last year, is dated July to the month this year. Budget in
   Brief's "Increase (Decrease)", the FY2026 budget less the FY2025 estimate, is dated FY2026.
   City collections' "Pct. of Budget Collected" is dated July to the month, not the fiscal
   year. The old rule gave the same periods for 65 of the 71 and refused the six. The answer
   changes no row of this pull request. It decides one sentence of section 2.2, decision 28
   and the notes for steps 9 to 12 and 14. Without an answer the design says only that such a
   column names its operand, no decision 28 is written, and each step's plan asks.
2. **The `CLAUDE.md` sentence**, as proposed above, or left alone.

## Calls the owner may overturn

- **No line in the manifest about `2026.12.02`.** The dataset's `notes` stay the one line they
  are. The correction is recorded in `docs/deviations/step-06.md` and `docs/progress.md`, and
  the manifest of the corrected release names `2026.12.02` as `previous`. The reason: the
  bucket is private until step 13, so no reader outside holds `2026.12.02`, and a dataset note
  is printed in every later manifest. The other choice is one more line in `notes` of
  `packages/datadesk/src/datadesk/data/catalog.toml`, "Release 2026.12.02 dated each over_under
  row by the fiscal year of the adopted budget. Later releases date it at the quarter end, as
  its actual_total row.", which changes the manifest and the canary's golden file and no data
  file. A later release can add or drop the line. The step 13 note above asks what happens to
  the old folder when the bucket opens.

## Risks to probe

- **The pinned bytes hold for any correct fix.** A release row's bytes depend on its fields
  alone, so a build that passes V1 and V3 gives the shas of fact 5. A build that gets other
  shas has changed another field, or a version of pyarrow, and stops there.
- **`dated_as` on a row override.** O-3 replaces every column's spec on its positions rows
  (`RowMeasure`). No P-1 input has an override, so V5's case is built in the test.
- **The agreement of operands is by window, year and month, not by dates.** A fiscal year and
  a fiscal year to date that both end on June 30 are two periods, as in the June era of the
  collections tables, so `remaining` names its operand in every era.
- **A cycle.** The catalog rule that every operand is a published column does not stop
  `a` dated by `b` and `b` by `a`. `dated_as` raises, and V5 holds it.
- **Mutants that no P-1 input tells apart.** Plan note 69-12 lists a constant derived window.
  P-1 has one derived column, so a writer that gives every derived column `Window.QUARTER`
  passes V1 to V4 and gives the pinned shas. V9 is the test that fails on it, and on a writer
  that still refuses a derived operand. V5 holds `dated_as` alone.

## For the short-forms plan

That plan changes no published byte and leans on the pin. After this pull request the pin is
`PINNED_DATA_FILES` in `tests/test_positions_release_plan.py`, required by
`test_the_plan_of_the_20_tables_gives_the_pinned_data_files`:

- `qcmr_positions.parquet`: `5d72955b409441884c47dec51fa487dde0a20ccfa7f3a134a8dfb92614c86d48`
- `qcmr_positions.csv`: `1a439c59ba0da5c71d2d7454ab98db08b6347431494d48deca226c504b5eb425`
- `qcmr_positions.checks.parquet`:
  `b157155f22e15517fab51bad204911d5cd4ad812b8572cffa367086dd7ee3293`

`RELEASE_2026_12_02` and V3's test stay beside it. This pull request lands first, by the hub's
sequencing. The short-forms plan, `docs/plans/rows-short-forms.md` on
`claude/rows-short-forms-32302c` at `4da70b7`, was written against the old pin: its clause R7
requires `test_the_plan_of_the_20_tables_gives_the_data_files_of_release_2026_12_02` to pass
"unedited, with the three shas of release `2026.12.02`", G4 repeats R7, and its first risk
stops the build on other shas. Before that build starts, its Plan session changes R7, G4 and
the stop condition to the landed pin: `PINNED_DATA_FILES` and V3's test both pass unedited. Both
pull requests edit `docs/design.md`, `docs/progress.md` and `docs/deviations/step-06.md`, so
the short-forms branch is cut from `main` after this one lands.

## Verification

The Build session runs `just gates` at the head with the four `DATADESK_CONTRACT_S3_*`
variables unset. Codex verifies and reviews the pull request in one pass
(`codex-review pr derived-period main`), with this plan's check table as the check, and reads
the fix diff (`codex-review fix derived-period <reviewed-head>`). A fresh Fable delegate reads
the whole diff once. Steps 2 to 4 of "The pin, and the corrected release" need the buckets, so
the Build session runs them after the landing and records each printed plan.

## Codex review

Codex reviewed this plan at `52fa327` on December 3, 2026
(`.codex-review/derived-period-plan-52fa3274.md`). It reproduced the fixture counts and both
corrected row-file shas, and raised 11 findings. Each was confirmed by a run or by the quoted
lines, and all 11 are kept. Finding 4 is kept in part.

| # | Finding | How it was confirmed | What changed |
| --- | --- | --- | --- |
| 1 | A writer that still refuses a derived operand, or gives every derived column `quarter`, passes V1 to V5 | P-1 has one derived column, and its new window is `quarter` in all 1,174 rows | V9, a `to_release_rows` test dated through a derived operand to a fiscal-year column. The risk that said V1 and V2 kill the constant window is corrected |
| 2 | V6 checked each override alone, and two overrides can meet on one row | `measure_for` in `core/measures.py` applies every override whose parts a row carries, one column at a time | V6 checks the union of each set of match parts that can hold on one row, with a planted pair |
| 3 | V5 never told two fiscal months of one year apart | `Stated.month`, and `period_of` for `Window.MONTH` | V5's refusal case gains two month columns, and the named month |
| 4 | The release checks could pass with another predecessor, and the docs pull request had no clause | `release` in `shell/cli.py` plans again under `--publish`, and prints that plan before `run_release` | V10, and steps 4 and 5 check `previous` on the plan the publish run printed. Not taken: a check before the first write, which needs a stop inside the command and so a change to the release protocol. The reason is under the steps |
| 5 | The dossier gives the District's P-1 difference as "filled minus projected", and the prototype as adopted less actual | `docs/evidence/dossiers/QSMR.md`, lines 21 and 77 | The three columns are labeled as the prototype's declaration, and step 14's note carries the discrepancy |
| 6 | The notes and the design sentence gave decision 27 more than he was asked, and step 11 had no note | This plan's own lines: the step 9 note put four percents under decision 27, and one note assumed decision 28 | "The rule" keeps three kinds apart. The design sentence names P-1 alone. Each step's note, step 11's among them, records his answer to question 1 or that it is open |
| 7 | The seven-column Budget in Brief example had the wrong fiscal years | `docs/evidence/dossiers/BIB.md`: the seven-column era is the FY2027 books | The example is the FY2026 adopted less the FY2025 actual, and says the prototype's scope is a year earlier |
| 8 | V3 reset `value_year`, which the fix must not change | A run: with `value_year` changed first, the three-field set-back no longer gives the old CSV sha | V3 and fact 6 set back three fields |
| 9 | The short-forms plan requires the old test and shas unedited | `git show 4da70b7:docs/plans/rows-short-forms.md`, R7, G4 and risk 1 | "For the short-forms plan" names the order and what that plan changes before its build |
| 10 | The owner's two choices needed files the list forbade, and the proposed rules sentence was false of the `MissingSettings` message | `tests/test_catalog_data.py` compares the whole `DatasetSpec`, and `release` prints `MissingSettings` directly | The file list is conditional on his choices, and the proposed words start at the settings load |
| 11 | The `watch` note named section 4.2 | "`watch` downloads no PDF" is at line 3288, under 4.1 | The step 13 note cites 3.2 and 4.1 |
