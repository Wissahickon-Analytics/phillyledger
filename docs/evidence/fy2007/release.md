# What the FY2007 pieces add to a release

Piece 5 releases the tables of the two reports of 2006, and piece 5b those of the two reports of 2007
(`docs/plans/fy2007.md`, "The release").

## The rows of the reports of 2006

This is what `datadesk release 2026.12.28` without `--publish` plans on top of release `2026.12.27`,
in a run of December 28, 2026.

| Dataset | Edition | Rows added |
|---|---|---|
| `qcmr_cash` | `qcmr:2006-09-30:none` | 683 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | 683 |
| `qcmr_obligations` | `qcmr:2006-09-30:none` | 918 |
| `qcmr_obligations` | `qcmr:2006-12-31:none` | 918 |
| `qcmr_personal_services` | `qcmr:2006-09-30:none` | 2,574 |
| `qcmr_personal_services` | `qcmr:2006-12-31:none` | 2,574 |

- **It adds 8,350 rows. It changes and removes no row, and changes no key and no entity.** The sha
  of the diff is `c946e9e85577197cc608537acfb9be82a6451f5cd16fc656130a1f050e9924de`. No field of the
  337,765 rows of the release before changes, `is_canonical` among them. The files of the two other
  datasets keep their bytes.
- **The panel graded 611 of the added rows**: 141 `panel_proven`, 403 `panel_agreed` and 67
  `panel_uncertain`, all 67 of them cash. The other 7,739 have the reading `direct`.
  Decision 67 later moved 13 of the 67 to `panel_agreed`: `regraded.tsv` beside this page lists them,
  and `docs/evidence/panel/batch_4.md` has the counts by edition after it.
- **The registry gains two entities**, `phl_dept_civic_center` and `phl_dept_tax_reform_commission`.
  Tables O-2 and O-3 of both reports print the first, and Table O-3 of both the second.
- **The notes change.** Each of the four datasets names the FY2007 editions that it leaves out, with
  the reason. Tables O-2 and O-3 name the sums of the two reports that fail, with their residuals.
  Cash, O-2 and O-3 count the new rows of each grade and the new blank rows. The note of O-2 on the
  held edition of FY2008 Q1 takes the text that decision 59 gave it.
- **The ten other gates of FY2007 stop**, and the plan names each as `blocked`: Table P-1 of the two
  reports of 2006, which has no era, and the four datasets of the two reports of 2007, which declared
  no page on that day.

## The rows of the reports of 2007

This is what `datadesk release 2026.12.30` without `--publish` plans on top of release `2026.12.29`,
in a run of December 29, 2026.

| Dataset | Edition | Rows added |
|---|---|---:|
| `qcmr_cash` | `qcmr:2007-03-31:none` | 683 |
| `qcmr_cash` | `qcmr:2007-06-30:none` | 683 |
| `qcmr_obligations` | `qcmr:2007-03-31:none` | 918 |
| `qcmr_obligations` | `qcmr:2007-06-30:none` | 918 |
| `qcmr_personal_services` | `qcmr:2007-03-31:none` | 2,574 |
| `qcmr_personal_services` | `qcmr:2007-06-30:none` | 2,574 |
| `qcmr_positions` | `qcmr:2007-03-31:none` | 600 |
| `qcmr_positions` | `qcmr:2007-06-30:none` | 600 |

- **It adds 9,550 rows. It changes no value and no entity, and `removed` is empty.** The sha of the
  diff is `a24dfd58b666eaf59e92eb75f71242a701fdae11040271ea4a841481e26a4898`.
- **The diff lists 240 rows under `key_changed`.** They are the counts of FY2013 that decision 64
  takes out of Table P-1, and `docs/evidence/fy2013-counts/removed.tsv` holds each with its value
  before and none after. The release waits for `--accept-diff` with the sha because of them.
- **The panel graded 2,404 of the added rows**: 526 `panel_proven`, 1,174 `panel_agreed` and 704
  `panel_uncertain`. One more cell that it read has no value, the class 100 projection less target of
  the Zoning Board in Table O-3 of March 31, 2007, where the readers read `.0` or `,0`. One
  is `corrected`, Other Funds at April 30 in the cash table of March 31, which the owner reads as 11.0
  (decision 69). The other 7,144 rows have the reading `direct`, and 213 of those are cash cells that
  the page prints blank.
  `docs/evidence/panel/batch_6.md` has the grades of each table, with the other candidates of each
  uncertain cell.
- **26 sums of the two reports fail.** 24 are `BLOCK` checks with an acknowledgment, and two are at
  `WARN`: the overtime of Streets in Table O-3 of each report is not the sum of its parts. 2 are in
  Table O-2 of March 31, 16 in Table O-2 of June 30, 6 in Table O-3 of March 31 and 2 in Table O-3 of
  June 30. The notes of the datasets name each with its residual.
- **340 of the 343 gates pass.** The three that stop are Table P-1 of the two reports of 2006, which
  has no era, and Table O-2 of FY2008 Q1 (decision 59).

## The rows of 2006 that lose the mark

A report of 2007 prints the subject of each of these 1,910 rows again, so the later row takes
`is_canonical`. All 1,910 are of the report for December 31, 2006, and `superseded.tsv` beside this
page names each one. No other field of an earlier row changes, apart from the grades of the next
section.

In 279 of the 1,910 the row that takes the mark is `panel_uncertain`: 199 in Table O-2, 62 in cash and
18 in Table O-3. `select_canonical` gives the mark to the newest report and does not look at the
grade.

| Dataset | Edition | Column | Rows |
|---|---|---|---:|
| `qcmr_cash` | `qcmr:2006-12-31:none` | `accrued` | 16 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `budget` | 31 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `encumbrances` | 15 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `m01` | 45 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `m02` | 45 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `m03` | 45 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `m04` | 45 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `m05` | 45 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `m06` | 45 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `m07` | 1 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `m10` | 44 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `m11` | 45 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `m12` | 45 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `mergers` | 15 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `total` | 33 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | `vouchers_payable` | 15 |
| `qcmr_obligations` | `qcmr:2006-12-31:none` | `adopted` | 102 |
| `qcmr_obligations` | `qcmr:2006-12-31:none` | `prior_actual` | 102 |
| `qcmr_obligations` | `qcmr:2006-12-31:none` | `projection` | 102 |
| `qcmr_obligations` | `qcmr:2006-12-31:none` | `target` | 102 |
| `qcmr_personal_services` | `qcmr:2006-12-31:none` | `actual_fy1` | 18 |
| `qcmr_personal_services` | `qcmr:2006-12-31:none` | `actual_fy2` | 18 |
| `qcmr_personal_services` | `qcmr:2006-12-31:none` | `actual_fy3` | 234 |
| `qcmr_personal_services` | `qcmr:2006-12-31:none` | `adopted` | 234 |
| `qcmr_personal_services` | `qcmr:2006-12-31:none` | `projection` | 234 |
| `qcmr_personal_services` | `qcmr:2006-12-31:none` | `target` | 234 |

## The records of earlier reports that change

No value of an earlier record changes, and neither does its id, its box or its other candidates.

- 13 cells of the cash of December 31, 2006 move from `panel_uncertain` to `panel_agreed` (decision
  67), and their `proof` from `unchecked` to `arithmetic`. `regraded.tsv` beside this page lists
  them. Their reasons change with the grade.
- 44 more cash records of 2006 have a new reason, 26 of September 30 and 18 of December 31. A reason
  says how each sum that reads the cell came out. In 28 of them the budget check of the cash tables is
  new (entry 262 of `docs/deviations/step-08.md`). The other 16 follow from decision 67.
- Four records of Public Health in Table O-3 of December 31, 2007 have a new reason. Under
  decision 67 a cell that the rounds leave starts from its six reads, so a sum that missed an operand
  there now has one.

A release row holds no reason, so the 48 records that change in their reason alone change no row.

## Five figures of Table O-2 of June 30, 2007 that the three reports before it print otherwise

Each of the four FY2007 reports should print one adopted budget and one actual of FY2006. In these
five cells the panel's value for June is not the figure of the others. Each is `panel_uncertain`, and
the release holds what the panel rule gave.

| Row | Column | June 30, 2007 | The three reports before it |
|---|---|---:|---:|
| `dept=phl_dept_public_property` | `adopted` | 62,585,080 | 52,585,088 |
| `dept=phl_dept_finance_community_college_subsidy` | `adopted` | 23,407,924 | 23,467,924 |
| `dept=phl_dept_human_relations_commission` | `adopted` | 2,156,625 | 2,156,825 |
| `dept=phl_dept_streets_sanitation` | `adopted` | 95,727,908 | 95,727,906 |
| `dept=phl_finance_indemnities` | `prior_actual` | 22,984,601 | 22,954,601 |
