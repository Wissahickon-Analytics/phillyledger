# What the report of September 30, 2026 adds to a release

Piece 5a releases four tables of the report of September 30, 2026 (`docs/plans/fy2027-q1.md`, "The
release"). This is what `datadesk release 2026.12.29` without `--publish` plans on top of release
`2026.12.28`.

## The rows it adds

| Dataset | Edition | Rows added |
|---|---|---:|
| `qcmr_cash` | `qcmr:2026-09-30:none` | 664 |
| `qcmr_obligations` | `qcmr:2026-09-30:none` | 792 |
| `qcmr_personal_services` | `qcmr:2026-09-30:none` | 2,013 |
| `qcmr_positions` | `qcmr:2026-09-30:none` | 566 |

- **It adds 4,035 rows. It removes no row, and changes no value, no key and no entity.** The sha
  of the diff is `534c3fa194e03054bf30ca4607f50c18a9a4db308dcf2e47c2101b0dda26b74b`.
- **Each added row has `word_source` `text_layer` and `reading` `direct`.** A sum proves 3,992
  of them. The other 43 are cash rows with no value, since the page prints the cell blank.
- **64 cells of Table P-1 are withheld.** The page prints 630 cells, and the release has a row for
  566. `differences.md` lists the 64 with the number that each report prints.

## The rows of each column

| Dataset | Table | Column | Rows |
|---|---|---|---:|
| `qcmr_cash` | `qcmr_cash_balances` | `m01` | 14 |
| `qcmr_cash` | `qcmr_cash_balances` | `m02` | 14 |
| `qcmr_cash` | `qcmr_cash_balances` | `m03` | 14 |
| `qcmr_cash` | `qcmr_cash_balances` | `m04` | 14 |
| `qcmr_cash` | `qcmr_cash_balances` | `m05` | 14 |
| `qcmr_cash` | `qcmr_cash_balances` | `m06` | 14 |
| `qcmr_cash` | `qcmr_cash_balances` | `m07` | 14 |
| `qcmr_cash` | `qcmr_cash_balances` | `m08` | 14 |
| `qcmr_cash` | `qcmr_cash_balances` | `m09` | 14 |
| `qcmr_cash` | `qcmr_cash_balances` | `m10` | 14 |
| `qcmr_cash` | `qcmr_cash_balances` | `m11` | 14 |
| `qcmr_cash` | `qcmr_cash_balances` | `m12` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m01` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m02` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m03` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m04` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m05` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m06` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m07` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m08` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m09` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m10` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m11` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `m12` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `total` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `vouchers_payable` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `encumbrances` | 14 |
| `qcmr_cash` | `qcmr_cash_expense` | `estimate` | 14 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m01` | 4 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m02` | 4 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m03` | 4 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m04` | 4 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m05` | 4 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m06` | 4 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m07` | 4 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m08` | 4 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m09` | 4 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m10` | 4 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m11` | 4 |
| `qcmr_cash` | `qcmr_cash_lifecycle` | `m12` | 4 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m01` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m02` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m03` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m04` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m05` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m06` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m07` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m08` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m09` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m10` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m11` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `m12` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `total` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `accrued` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `not_accrued` | 14 |
| `qcmr_cash` | `qcmr_cash_revenue` | `estimate` | 14 |
| `qcmr_obligations` | `qcmr_obligations` | `prior_actual` | 88 |
| `qcmr_obligations` | `qcmr_obligations` | `ytd_target` | 88 |
| `qcmr_obligations` | `qcmr_obligations` | `ytd_actual` | 88 |
| `qcmr_obligations` | `qcmr_obligations` | `ytd_variance` | 88 |
| `qcmr_obligations` | `qcmr_obligations` | `adopted` | 88 |
| `qcmr_obligations` | `qcmr_obligations` | `target` | 88 |
| `qcmr_obligations` | `qcmr_obligations` | `projection` | 88 |
| `qcmr_obligations` | `qcmr_obligations` | `projection_vs_adopted` | 88 |
| `qcmr_obligations` | `qcmr_obligations` | `projection_vs_target` | 88 |
| `qcmr_personal_services` | `qcmr_personal_services` | `actual_fy3` | 183 |
| `qcmr_personal_services` | `qcmr_personal_services` | `actual_fy2` | 183 |
| `qcmr_personal_services` | `qcmr_personal_services` | `actual_fy1` | 183 |
| `qcmr_personal_services` | `qcmr_personal_services` | `ytd_target` | 183 |
| `qcmr_personal_services` | `qcmr_personal_services` | `ytd_actual` | 183 |
| `qcmr_personal_services` | `qcmr_personal_services` | `ytd_variance` | 183 |
| `qcmr_personal_services` | `qcmr_personal_services` | `adopted` | 183 |
| `qcmr_personal_services` | `qcmr_personal_services` | `target` | 183 |
| `qcmr_personal_services` | `qcmr_personal_services` | `projection` | 183 |
| `qcmr_personal_services` | `qcmr_personal_services` | `projection_vs_adopted` | 183 |
| `qcmr_personal_services` | `qcmr_personal_services` | `projection_vs_target` | 183 |
| `qcmr_positions` | `qcmr_positions` | `prior_general` | 63 |
| `qcmr_positions` | `qcmr_positions` | `prior_other` | 31 |
| `qcmr_positions` | `qcmr_positions` | `prior_total` | 31 |
| `qcmr_positions` | `qcmr_positions` | `adopted_general` | 63 |
| `qcmr_positions` | `qcmr_positions` | `adopted_other` | 63 |
| `qcmr_positions` | `qcmr_positions` | `adopted_total` | 63 |
| `qcmr_positions` | `qcmr_positions` | `actual_general` | 63 |
| `qcmr_positions` | `qcmr_positions` | `actual_other` | 63 |
| `qcmr_positions` | `qcmr_positions` | `actual_total` | 63 |
| `qcmr_positions` | `qcmr_positions` | `over_under` | 63 |

## The rows that lose the mark

`is_canonical` marks the row of the latest report that states a fact. This report prints the
actuals of FY2024 and FY2025 again in Table O-3, so 366 released rows of June's report lose
the mark. The diff does not show it. No other field of any row that release `2026.12.28` holds
changes.

| Dataset | Edition | Column | Rows |
|---|---|---|---:|
| `qcmr_personal_services` | `qcmr:2026-06-30:none` | `actual_fy1` | 183 |
| `qcmr_personal_services` | `qcmr:2026-06-30:none` | `actual_fy2` | 183 |
