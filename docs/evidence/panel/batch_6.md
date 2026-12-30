# Batch 6 of the panel

3 models and a digit classifier each read an image of every cell of the batch, and the panel rule picked its value from those reads and graded it. It holds 2886 cells. 379 of them are its second pass, and all were decided together. `datadesk panel page` counted every number here from the files of `docs/evidence/panel/`, the records and the checks.

| Table | Edition | Proven | Agreed | Uncertain | No value | As the scan gave it | Rows the release adds |
|---|---|---|---|---|---|---|---|
| `qcmr_cash` | `qcmr:2007-03-31:none` | 28 | 95 | 123 | 0 | 15 | 683 |
| `qcmr_cash` | `qcmr:2007-06-30:none` | 22 | 52 | 46 | 0 | 3 | 683 |
| `qcmr_obligations` | `qcmr:2007-03-31:none` | 48 | 58 | 57 | 0 | 115 | 918 |
| `qcmr_obligations` | `qcmr:2007-06-30:none` | 38 | 213 | 374 | 0 | 195 | 918 |
| `qcmr_personal_services` | `qcmr:2007-03-31:none` | 123 | 267 | 40 | 1 | 64 | 2,574 |
| `qcmr_personal_services` | `qcmr:2007-06-30:none` | 147 | 470 | 64 | 0 | 77 | 2,574 |
| `qcmr_positions` | `qcmr:2007-03-31:none` | 49 | 7 | 0 | 0 | 1 | 600 |
| `qcmr_positions` | `qcmr:2007-06-30:none` | 71 | 12 | 1 | 0 | 10 | 600 |

A cell counted as the scan gave it is a number that a failing sum or another report put in question, or that such a number proved, and that the rule did not take.

## `qcmr_cash` of `qcmr:2007-03-31:none`

Its gate passes, so the release adds its 683 rows.

### The uncertain cells

| Row | Column | Page | Value | Other candidates, in the rule's order |
|---|---|---|---|---|
| `grid=balances, line=other_funds` | `m10` | 72 | -11.0 | none |
| `grid=expense, line=payroll` | `m05` | 71 | 110.1 | none |
| `grid=expense, line=payroll` | `m06` | 71 | 100.2 | 100.7, 100.3, 109.7, 109.2, 109.3 |
| `grid=expense, line=payroll` | `m07` | 71 | 151.9 | 151.0 |
| `grid=expense, line=payroll` | `m08` | 71 | 98.4 | none |
| `grid=expense, line=payroll` | `m10` | 71 | 92.1 | none |
| `grid=expense, line=payroll` | `m11` | 71 | 108.4 | 109.4 |
| `grid=expense, line=employee_benefits` | `m09` | 71 | 42.0 | 32.0, 37.0 |
| `grid=expense, line=employee_benefits` | `m11` | 71 | 32.2 | 32.7, 12.7, 37.7, 12.2, 17.7, 37.2, 17.2 |
| `grid=expense, line=employee_benefits` | `encumbrances` | 71 | 4.5 | 4.3, 4.6 |
| `grid=expense, line=employee_benefits` | `budget` | 71 | 445.4 | 412.4, 415.4, 432.4, 435.4 |
| `grid=expense, line=pension` | `m01` | 71 | 360.2 | none |
| `grid=expense, line=pension` | `m04` | 71 | 17.3 | 11.3, 11.1, 17.1 |
| `grid=expense, line=pension` | `m06` | 71 | -1.8 | -1.5, -1.9 |
| `grid=expense, line=pension` | `m09` | 71 | -1.8 | none |
| `grid=expense, line=pension` | `m11` | 71 | -4.1 | none |
| `grid=expense, line=pension` | `m12` | 71 | -2.1 | none |
| `grid=expense, line=pension` | `mergers` | 71 | 0.0 | none |
| `grid=expense, line=pension` | `budget` | 71 | 419.1 | none |
| `grid=expense, line=purchase_of_services` | `m07` | 71 | 96.5 | none |
| `grid=expense, line=purchase_of_services` | `m08` | 71 | 65.0 | 53.0, 63.0, 73.0, 55.0, 75.0 |
| `grid=expense, line=purchase_of_services` | `m10` | 71 | 92.4 | 97.4, 92.1, 97.1 |
| `grid=expense, line=purchase_of_services` | `m11` | 71 | 106.0 | 113.0, 112.0, 119.0 |
| `grid=expense, line=purchase_of_services` | `m12` | 71 | 80.1 | 50.1, 53.1 |
| `grid=expense, line=purchase_of_services` | `budget` | 71 | 1,148.1 | none |
| `grid=expense, line=materials_equipment` | `m04` | 71 | 4.6 | 4.0 |
| `grid=expense, line=materials_equipment` | `m08` | 71 | 6.0 | 0.0 |
| `grid=expense, line=materials_equipment` | `m10` | 71 | 6.3 | none |
| `grid=expense, line=materials_equipment` | `m11` | 71 | 7.6 | 1.0, 7.0, 3.0, 1.3, 7.3, 3.3 |
| `grid=expense, line=materials_equipment` | `encumbrances` | 71 | 14.1 | none |
| `grid=expense, line=materials_equipment` | `budget` | 71 | 82.8 | 77.7, 72.7, 73.7 |
| `grid=expense, line=contributions_indemnities` | `m04` | 71 | 1.3 | 1.1 |
| `grid=expense, line=contributions_indemnities` | `m11` | 71 | 26.3 | 70.3, 70.1, 73.3, 20.3, 73.1, 20.1, 23.3, 23.1 |
| `grid=expense, line=contributions_indemnities` | `m12` | 71 | 29.1 | 22.1, 23.1, 25.1, 72.1, 73.1, 75.1 |
| `grid=expense, line=contributions_indemnities` | `total` | 71 | 108.8 | 101.0, 105.0, 161.0, 101.9, 165.0, 105.9, 161.9, 165.9 |
| `grid=expense, line=contributions_indemnities` | `mergers` | 71 | -2.1 | none |
| `grid=expense, line=contributions_indemnities` | `budget` | 71 | 110.8 | 101.0, 101.3 |
| `grid=expense, line=debt_service_short_term` | `m10` | 71 | 0.0 | none |
| `grid=expense, line=debt_service_long_term` | `m06` | 71 | 0.8 | 0.0 |
| `grid=expense, line=debt_service_long_term` | `m10` | 71 | 0.8 | none |
| `grid=expense, line=debt_service_long_term` | `total` | 71 | 84.6 | none |
| `grid=expense, line=debt_service_long_term` | `budget` | 71 | 87.7 | none |
| `grid=expense, line=interfund_charges` | `m10` | 71 | 0.0 | none |
| `grid=expense, line=interfund_charges` | `total` | 71 | 61.6 | 81.6 |
| `grid=expense, line=interfund_charges` | `budget` | 71 | 29.3 | 70.3, 79.3, 20.3, 30.3, 70.0, 39.3, 79.0, 20.0, 30.0, 29.0, 39.0 |
| `grid=expense, line=current_year_appropriation` | `m08` | 71 | 211.3 | 211.0 |
| `grid=expense, line=current_year_appropriation` | `m11` | 71 | 291.8 | none |
| `grid=expense, line=current_year_appropriation` | `total` | 71 | 3,493.6 | none |
| `grid=expense, line=current_year_appropriation` | `budget` | 71 | 3,679.1 | 3072.1, 3073.1, 3022.1, 7072.1, 3023.1, 7073.1, 3.6791, 7022.1, 7023.1 |
| `grid=expense, line=prior_year_encumbrances` | `m08` | 71 | 4.5 | 0.5, 3.5, 0.3, 3.3, 4.3 |
| `grid=expense, line=prior_year_encumbrances` | `m11` | 71 | 1.8 | none |
| `grid=expense, line=prior_year_encumbrances` | `total` | 71 | 131.0 | none |
| `grid=expense, line=prior_year_encumbrances` | `mergers` | 71 | 20.0 | 22.3, 22.0, 32.3, 72.3, 27.3, 32.0, 72.0, 27.0, 37.3, 77.3, 37.0, 77.0 |
| `grid=expense, line=prior_year_encumbrances` | `budget` | 71 | 195.7 | none |
| `grid=expense, line=prior_year_vouchers_payable` | `total` | 71 | 84.9 | none |
| `grid=expense, line=total_disbursements` | `m08` | 71 | 215.8 | 215.6, 215.0, 210.0 |
| `grid=expense, line=total_disbursements` | `m11` | 71 | 293.6 | none |
| `grid=expense, line=total_disbursements` | `total` | 71 | 3,709.4 | none |
| `grid=lifecycle, line=excess_of_receipts_over_disbursements` | `m08` | 71 | 256.9 | none |
| `grid=lifecycle, line=excess_of_receipts_over_disbursements` | `m12` | 71 | -125.8 | -125.9, -125.5, -125.3, -123.9, -123.5, -175.9, -123.3, -175.5, -175.3, -173.9, -173.5, -173.3 |
| `grid=lifecycle, line=opening_balance` | `m09` | 71 | 516.9 | 510.0, 310.0, 516.0, 316.0 |
| `grid=lifecycle, line=opening_balance` | `m10` | 71 | 609.5 | none |
| `grid=lifecycle, line=opening_balance` | `m11` | 71 | 720.8 | 720.2, 720.3, 770.2, 770.3 |
| `grid=lifecycle, line=tran` | `total` | 71 | 0.0 | none |
| `grid=lifecycle, line=closing_balance` | `m08` | 71 | 516.9 | none |
| `grid=revenue, line=real_estate_tax` | `m08` | 71 | 205.8 | 205.3, 205.5, 203.3, 203.5 |
| `grid=revenue, line=real_estate_tax` | `m09` | 71 | 81.3 | none |
| `grid=revenue, line=real_estate_tax` | `total` | 71 | 407.8 | 407.0 |
| `grid=revenue, line=real_estate_tax` | `under_over` | 71 | 1.8 | 1.5, 1.3 |
| `grid=revenue, line=wage_earnings_net_profits` | `m04` | 71 | 93.5 | none |
| `grid=revenue, line=wage_earnings_net_profits` | `m08` | 71 | 79.1 | 70.1 |
| `grid=revenue, line=wage_earnings_net_profits` | `m09` | 71 | 109.9 | 100.0, 100.9 |
| `grid=revenue, line=wage_earnings_net_profits` | `m10` | 71 | 98.9 | none |
| `grid=revenue, line=wage_earnings_net_profits` | `m11` | 71 | 110.4 | 113.4, 115.4 |
| `grid=revenue, line=wage_earnings_net_profits` | `budget` | 71 | 1,133.8 | none |
| `grid=revenue, line=realty_transfer_tax` | `m04` | 71 | 16.9 | none |
| `grid=revenue, line=realty_transfer_tax` | `m09` | 71 | 15.4 | 15.1, 13.1 |
| `grid=revenue, line=realty_transfer_tax` | `m10` | 71 | 14.6 | 14.0 |
| `grid=revenue, line=realty_transfer_tax` | `m11` | 71 | 18.2 | 10.2, 10.7, 16.2, 16.7 |
| `grid=revenue, line=sales_tax` | `m04` | 71 | 10.7 | none |
| `grid=revenue, line=sales_tax` | `m10` | 71 | 10.6 | 10.0, 10.3 |
| `grid=revenue, line=business_income_receipts_tax` | `m04` | 71 | 20.9 | 20.3, 70.3, 23.3, 70.9, 23.9, 73.3, 73.9 |
| `grid=revenue, line=business_income_receipts_tax` | `m10` | 71 | 184.7 | 104.7, 154.7 |
| `grid=revenue, line=business_income_receipts_tax` | `m11` | 71 | 108.0 | 122.0, 123.0, 125.0, 132.0, 133.0, 135.0, 122.6, 123.6, 125.6, 132.6, 133.6, 135.6 |
| `grid=revenue, line=business_income_receipts_tax` | `m12` | 71 | 18.8 | 11.5, 13.5, 11.0, 11.3, 13.0, 13.3 |
| `grid=revenue, line=business_income_receipts_tax` | `total` | 71 | 408.0 | 409.0, 402.0, 405.0, 409.3, 402.3, 405.3 |
| `grid=revenue, line=business_income_receipts_tax` | `under_over` | 71 | -29.1 | none |
| `grid=revenue, line=business_income_receipts_tax` | `budget` | 71 | 378.9 | 270.0, 370.0, 770.0, 275.0, 276.0, 375.0, 376.0, 775.0, 776.0, 210.0, 310.0, 710.0, 215.0, 216.0, 315.0, 316.0, 715.0, 716.0 |
| `grid=revenue, line=other_taxes` | `m04` | 71 | 4.0 | none |
| `grid=revenue, line=other_taxes` | `m06` | 71 | 4.3 | 4.1, 1.1, 1.3 |
| `grid=revenue, line=other_taxes` | `m10` | 71 | 8.2 | none |
| `grid=revenue, line=other_taxes` | `m11` | 71 | 8.7 | none |
| `grid=revenue, line=other_taxes` | `m12` | 71 | 8.0 | 5.0, 2.0 |
| `grid=revenue, line=other_taxes` | `total` | 71 | 70.5 | 70.3, 70.0, 20.3, 20.5, 20.0 |
| `grid=revenue, line=other_taxes` | `under_over` | 71 | -3.2 | none |
| `grid=revenue, line=other_taxes` | `budget` | 71 | 67.3 | none |
| `grid=revenue, line=locally_generated_non_tax` | `m08` | 71 | 17.8 | 17.9, 17.7, 12.7, 12.9 |
| `grid=revenue, line=locally_generated_non_tax` | `m10` | 71 | 15.9 | 15.0, 15.7 |
| `grid=revenue, line=locally_generated_non_tax` | `m12` | 71 | 21.8 | 21.0, 31.0 |
| `grid=revenue, line=locally_generated_non_tax` | `total` | 71 | 240.3 | none |
| `grid=revenue, line=locally_generated_non_tax` | `budget` | 71 | 245.0 | none |
| `grid=revenue, line=other_governments` | `m04` | 71 | 88.4 | none |
| `grid=revenue, line=other_governments` | `m08` | 71 | 97.2 | 97.7, 37.2, 57.2, 37.7, 57.7 |
| `grid=revenue, line=other_governments` | `m09` | 71 | 103.2 | 100.2, 102.2 |
| `grid=revenue, line=other_governments` | `m11` | 71 | 4.6 | 4.0, 4.5 |
| `grid=revenue, line=other_governments` | `m12` | 71 | 9.8 | none |
| `grid=revenue, line=other_governments` | `under_over` | 71 | 28.8 | 20.3, 23.3, 20.2, 23.2, 70.3, 73.3, 70.2, 73.2 |
| `grid=revenue, line=other_governments` | `budget` | 71 | 789.6 | none |
| `grid=revenue, line=pica_other_governments` | `m04` | 71 | 22.4 | 22.1, 27.1, 23.1, 27.4, 23.4 |
| `grid=revenue, line=pica_other_governments` | `m05` | 71 | 24.5 | 74.5, 74.3, 24.3 |
| `grid=revenue, line=pica_other_governments` | `m08` | 71 | 40.6 | 40.0, 43.0, 43.6 |
| `grid=revenue, line=pica_other_governments` | `m09` | 71 | 24.9 | 24.5, 24.3 |
| `grid=revenue, line=pica_other_governments` | `m12` | 71 | 13.6 | none |
| `grid=revenue, line=total_current_revenue` | `m04` | 71 | 281.6 | 201.0, 201.6 |
| `grid=revenue, line=total_current_revenue` | `m10` | 71 | 405.7 | none |
| `grid=revenue, line=total_current_revenue` | `total` | 71 | 3,528.4 | 1520.4, 3520.4, 1020.4, 1320.4, 1570.4, 3020.4, 3320.4, 3570.4, 1070.4, 1370.4, 3070.4, 3370.4 |
| `grid=revenue, line=collection_of_prior_year_revenue` | `m08` | 71 | 0.0 | none |
| `grid=revenue, line=collection_of_prior_year_revenue` | `accrued` | 71 | 0.0 | none |
| `grid=revenue, line=non_budget_items` | `total` | 71 | 0.0 | none |
| `grid=revenue, line=total_cash_receipts` | `m04` | 71 | 281.6 | 751.7, 251.7, 351.7, 761.7, 261.7, 361.7 |
| `grid=revenue, line=total_cash_receipts` | `m09` | 71 | 402.5 | none |
| `grid=revenue, line=total_cash_receipts` | `m10` | 71 | 405.7 | none |
| `grid=revenue, line=total_cash_receipts` | `total` | 71 | 3,664.0 | 2004.0, 2074.0, 2001.0, 3004.0, 7004.0, 2071.0, 3074.0, 7074.0, 3001.0, 7001.0, 3604.0, 3071.0, 7071.0 |

### The sums that failed once the batch had its records

The residual is the printed result of the sum less what its parts give now. No model checked these sums beside the values that they held. `datadesk panel sums` takes one as the City's own only when it reads no cell with a panel record and both blind reads of `gpt-6.3-astra` gave each of its numbers as held, or both of each of the other two models and OCR did.

| Check | Row | Column | Page | Residual | What the check read | What was done |
|---|---|---|---|---|---|---|
| `funds_add_up` | `grid=balances, line=total_operating_funds` | `m10` | 72 | 22.0 | none of its 6 numbers | named in the release as `qcmr-cash-fy2007-q3-funds-add-up-balances-total-operating-funds-m10`, since it reads an uncertain cell |

### The figures that another report prints otherwise

| Row | Column | Page | Value | Other reports |
|---|---|---|---|---|
| `grid=balances, line=total_capital_funds` | `m06` | 72 | 191.2 | `qcmr:2006-12-31:none` 191.2, `qcmr:2007-06-30:none` 341.2 |
| `grid=balances, line=total_fund_equity` | `m06` | 72 | 545.7 | `qcmr:2006-12-31:none` 545.7, `qcmr:2007-06-30:none` 695.7 |

## `qcmr_cash` of `qcmr:2007-06-30:none`

Its gate passes, so the release adds its 683 rows.

### The uncertain cells

| Row | Column | Page | Value | Other candidates, in the rule's order |
|---|---|---|---|---|
| `grid=balances, line=general` | `m08` | 72 | 516.9 | none |
| `grid=expense, line=payroll` | `total` | 71 | 1,267.3 | none |
| `grid=expense, line=employee_benefits` | `m06` | 71 | 41.7 | none |
| `grid=expense, line=employee_benefits` | `m07` | 71 | 46.6 | 46.8, 48.8, 48.6 |
| `grid=expense, line=employee_benefits` | `m11` | 71 | 36.0 | 35.0 |
| `grid=expense, line=pension` | `m01` | 71 | 360.2 | 350.2, 380.2 |
| `grid=expense, line=pension` | `m06` | 71 | -1.8 | none |
| `grid=expense, line=pension` | `m08` | 71 | -1.6 | none |
| `grid=expense, line=pension` | `m12` | 71 | -4.6 | -49.6, -48.6, -47.6, -46.6, -45.6, -44.6, -43.6, -42.6, -41.6, -40.6 |
| `grid=expense, line=purchase_of_services` | `budget` | 71 | 1,148.1 | none |
| `grid=expense, line=materials_equipment` | `m04` | 71 | 4.6 | 4.8 |
| `grid=expense, line=materials_equipment` | `budget` | 71 | 82.8 | 82.6 |
| `grid=expense, line=contributions_indemnities` | `m11` | 71 | 39.8 | 30.8, 38.8 |
| `grid=expense, line=debt_service_long_term` | `m12` | 71 | 8.6 | 6.6 |
| `grid=expense, line=current_year_appropriation` | `m12` | 71 | 256.3 | 155.3 |
| `grid=expense, line=current_year_appropriation` | `mergers` | 71 | -44.8 | -44.6, -44.4, -44.1 |
| `grid=expense, line=prior_year_encumbrances` | `m06` | 71 | 3.4 | none |
| `grid=expense, line=prior_year_encumbrances` | `m08` | 71 | 4.5 | none |
| `grid=expense, line=prior_year_encumbrances` | `m12` | 71 | 1.9 | 1.8 |
| `grid=expense, line=prior_year_encumbrances` | `total` | 71 | 134.0 | none |
| `grid=expense, line=prior_year_encumbrances` | `encumbrances` | 71 | 44.5 | none |
| `grid=expense, line=prior_year_encumbrances` | `budget` | 71 | 198.8 | 198.6, 195.8, 185.8, 195.6, 188.8 |
| `grid=expense, memo=appropriation_and_prior_year_encumbrances` | `encumbrances` | 71 | 219.0 | none |
| `grid=expense, line=total_disbursements` | `m12` | 71 | 258.2 | 259.2 |
| `grid=expense, line=total_disbursements` | `total` | 71 | 3,663.1 | 3683.1 |
| `grid=lifecycle, line=opening_balance` | `m09` | 71 | 516.9 | 516.8 |
| `grid=lifecycle, line=closing_balance` | `m05` | 71 | 331.4 | none |
| `grid=lifecycle, line=closing_balance` | `m12` | 71 | 525.7 | none |
| `grid=revenue, line=wage_earnings_net_profits` | `m04` | 71 | 93.5 | 83.5 |
| `grid=revenue, line=wage_earnings_net_profits` | `m06` | 71 | 85.8 | 65.8 |
| `grid=revenue, line=wage_earnings_net_profits` | `m10` | 71 | 98.9 | 98.8, 88.9, 88.8 |
| `grid=revenue, line=wage_earnings_net_profits` | `m11` | 71 | 109.7 | 108.7 |
| `grid=revenue, line=wage_earnings_net_profits` | `total` | 71 | 1,165.9 | 1165.0, 1185.9 |
| `grid=revenue, line=wage_earnings_net_profits` | `budget` | 71 | 1,133.8 | 1133.6 |
| `grid=revenue, line=realty_transfer_tax` | `m04` | 71 | 16.9 | 16.8 |
| `grid=revenue, line=business_income_receipts_tax` | `m04` | 71 | 20.8 | 20.9 |
| `grid=revenue, line=business_income_receipts_tax` | `m11` | 71 | 153.0 | none |
| `grid=revenue, line=other_governments` | `m04` | 71 | 88.4 | 68.4 |
| `grid=revenue, line=pica_other_governments` | `m08` | 71 | 40.6 | 40.8, 40.0 |
| `grid=revenue, line=pica_other_governments` | `m10` | 71 | 9.8 | 9.6, 0.8, 0.6 |
| `grid=revenue, line=interfund_transfers` | `under_over` | 71 | 1.9 | 1.8 |
| `grid=revenue, line=interfund_transfers` | `budget` | 71 | 27.6 | 27.8, 27.0 |
| `grid=revenue, line=collection_of_prior_year_revenue` | `m11` | 71 | 0.0 | none |
| `grid=revenue, line=collection_of_prior_year_revenue` | `total` | 71 | 131.6 | 131.8 |
| `grid=revenue, line=other_fund_balance_adjustments` | `total` | 71 | -0.6 | -0.8 |
| `grid=revenue, line=non_budget_items` | `total` | 71 | 0.0 | none |

### The sums that failed once the batch had its records

There is none.

### The figures that another report prints otherwise

| Row | Column | Page | Value | Other reports |
|---|---|---|---|---|
| `grid=balances, line=capital_improvement` | `m06` | 72 | 337.3 | `qcmr:2007-03-31:none` 187.3 |
| `grid=balances, line=total_capital_funds` | `m06` | 72 | 341.2 | `qcmr:2006-12-31:none` 191.2 |
| `grid=balances, line=total_fund_equity` | `m06` | 72 | 695.7 | `qcmr:2006-12-31:none` 545.7, `qcmr:2007-03-31:none` 545.7 |

## `qcmr_obligations` of `qcmr:2007-03-31:none`

Its gate passes, so the release adds its 918 rows.

### The uncertain cells

| Row | Column | Page | Value | Other candidates, in the rule's order |
|---|---|---|---|---|
| `dept=phl_dept_l_and_i_board_of_building_standards` | `target` | 22 | 108,456 | 108458 |
| `dept=phl_dept_l_and_i_board_of_building_standards` | `projection` | 22 | 108,456 | 108458 |
| `dept=phl_dept_l_and_i_board_of_building_standards` | `projection_vs_adopted` | 22 | 1,096 | 1086, 1098 |
| `dept=phl_dept_camp_william_penn` | `ytd_target` | 22 | 224,562 | 224582 |
| `dept=phl_dept_city_council` | `ytd_target` | 22 | 41,017,685 | 41017665, 41017885 |
| `dept=phl_dept_city_council` | `ytd_actual` | 22 | 39,637,712 | 39837712 |
| `dept=phl_dept_civic_center` | `ytd_target` | 22 | 0 | none |
| `dept=phl_dept_civic_center` | `ytd_variance` | 22 | 0 | none |
| `dept=phl_dept_civic_center` | `target` | 22 | 0 | none |
| `dept=phl_dept_finance_school_district_contribution` | `ytd_target` | 22 | 0 | none |
| `dept=phl_dept_finance_school_district_contribution` | `ytd_variance` | 22 | 0 | none |
| `dept=phl_dept_finance_employee_benefits, line=pension` | `ytd_target` | 22 | 347,794,396 | 347794336 |
| `dept=phl_finance_pgw_rental_reimbursement` | `ytd_target` | 22 | 0 | none |
| `dept=phl_finance_pgw_rental_reimbursement` | `ytd_variance` | 22 | 0 | none |
| `dept=phl_dept_fire` | `ytd_variance` | 22 | -7,796,276 | -7798276, -7786276, -7788276 |
| `dept=phl_finance_indemnities` | `ytd_target` | 23 | 19,582,019 | 19562019, 19682019, 19502019, 16682019, 18502019, 18682019 |
| `dept=phl_finance_indemnities` | `ytd_variance` | 23 | 1,524,086 | 1524088, 1524066, 1524068 |
| `dept=phl_dept_office_of_innovation_and_technology` | `ytd_target` | 23 | 9,541,138 | 9541136, 9841138, 9641138, 9841136, 9641130, 9641136 |
| `dept=phl_dept_office_of_innovation_and_technology` | `ytd_actual` | 23 | 10,155,819 | 10155619, 10165819 |
| `dept=phl_dept_labor_mayors_office_of` | `target` | 23 | 586,265 | 566265, 686265, 666265, 688265, 686285, 688285 |
| `dept=phl_dept_labor_mayors_office_of` | `projection` | 23 | 586,265 | 566265, 588265, 568265, 569265, 588285, 568285, 569285 |
| `dept=phl_dept_labor_mayors_office_of` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_law` | `ytd_target` | 23 | 11,650,537 | 11650637, 11659637 |
| `dept=phl_dept_law` | `ytd_actual` | 23 | 11,832,698 | 11032698, 11832693, 11032693, 11032699, 11032898 |
| `dept=phl_dept_licenses_and_inspections_demolition` | `ytd_actual` | 23 | 6,331,926 | 6331928, 6331828 |
| `dept=phl_dept_licenses_and_inspections_demolition` | `ytd_variance` | 23 | -26,926 | -28928, -28926 |
| `dept=phl_dept_managing_directors_office` | `ytd_target` | 23 | 11,555,915 | 11556915, 11855915, 11556916, 11856915, 11656915, 11566916, 11656916 |
| `dept=phl_dept_mayors_office` | `ytd_variance` | 23 | -261,576 | -261578, -281576, -281578 |
| `dept=phl_dept_mayors_office` | `target` | 23 | 5,229,813 | 6229813, 5229613, 6229613, 6228813, 6228013 |
| `dept=phl_dept_mayors_office` | `projection_vs_target` | 23 | 0 | none |
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `ytd_target` | 23 | 0 | none |
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `ytd_variance` | 23 | 0 | none |
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `target` | 23 | 0 | none |
| `dept=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `ytd_target` | 23 | 13,587,656 | 13507656, 13587856, 13597656, 13587858, 13597856, 13597858 |
| `dept=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `ytd_actual` | 23 | 13,766,656 | 13768656, 13766658, 13766659, 13786656, 13768658, 13768659, 13788656, 13786659, 13786658, 13788659, 13788658, 13788859 |
| `dept=phl_dept_office_of_homeless_services` | `ytd_variance` | 23 | -2,740,158 | -2740168 |
| `dept=phl_dept_office_of_human_resources` | `target` | 23 | 4,960,040 | 4980040, 4950040, 4860040, 4880040 |
| `dept=phl_dept_office_of_human_resources` | `projection_vs_target` | 23 | 0 | none |
| `dept=phl_dept_procurement` | `ytd_target` | 23 | 3,469,736 | 3469738, 3489738, 3468736 |
| `dept=phl_dept_procurement` | `ytd_variance` | 23 | 251,069 | 251089, 251059 |
| `dept=phl_dept_public_health` | `ytd_target` | 23 | 97,132,870 | 97132670, 87132870, 87132670 |
| `dept=phl_dept_public_property_septa_subsidy` | `ytd_target` | 23 | 45,197,250 | 45107250, 45187250 |
| `dept=phl_dept_public_property_septa_subsidy` | `ytd_actual` | 23 | 20,041,958 | 20041959 |
| `dept=phl_dept_public_property_space_rentals` | `ytd_target` | 23 | 15,329,160 | 16329160, 16328160 |
| `dept=phl_dept_public_property_space_rentals` | `ytd_variance` | 23 | 409,126 | 409128 |
| `dept=phl_dept_records` | `ytd_target` | 23 | 6,591,598 | 6591698, 8591698 |
| `dept=phl_dept_recreation` | `target` | 23 | 37,390,255 | 37380255, 37380256 |
| `dept=phl_dept_register_of_wills` | `ytd_target` | 23 | 2,463,123 | 2483123 |
| `dept=phl_dept_register_of_wills` | `ytd_variance` | 23 | -8,189 | -6189 |
| `dept=phl_dept_revenue` | `ytd_variance` | 23 | 902,326 | 902328 |
| `dept=phl_dept_sinking_fund_commission` | `target` | 23 | 191,806,367 | 191806387, 191806397, 191606367, 191606387, 181806387 |
| `dept=phl_dept_streets` | `ytd_target` | 23 | 28,664,893 | 28664693, 26664893, 28864893, 26664693, 28684693, 28864693 |
| `dept=phl_dept_streets_sanitation` | `ytd_actual` | 23 | 83,253,897 | 83253697, 63253897, 63253697, 93253897 |
| `dept=phl_dept_streets_sanitation` | `ytd_variance` | 23 | -867,176 | -867178, -667176, -887178 |
| `dept=phl_dept_streets_sanitation` | `adopted` | 23 | 95,727,906 | 95727908, 95727808 |
| `dept=phl_dept_streets_sanitation` | `projection_vs_adopted` | 23 | 904,796 | 904798, 804796, 604796, 604798, 804798 |
| `dept=phl_dept_finance_witness_fees` | `ytd_target` | 23 | 128,639 | 126639, 128839, 126839 |

### The sums that failed once the batch had its records

The residual is the printed result of the sum less what its parts give now. No model checked these sums beside the values that they held. `datadesk panel sums` takes one as the City's own only when it reads no cell with a panel record and both blind reads of `gpt-6.3-astra` gave each of its numbers as held, or both of each of the other two models and OCR did.

| Check | Row | Column | Page | Residual | What the check read | What was done |
|---|---|---|---|---|---|---|
| `departments_add_up` | `line=total_general_fund` | `ytd_target` | 23 | -2 | none of its 71 numbers | named in the release as `qcmr-obligations-fy2007-q3-departments-add-up-total-general-fund-ytd-target`, since it reads an uncertain cell |
| `departments_add_up` | `line=total_general_fund` | `ytd_variance` | 23 | -2 | none of its 71 numbers | named in the release as `qcmr-obligations-fy2007-q3-departments-add-up-total-general-fund-ytd-variance`, since it reads an uncertain cell |

### The figures that another report prints otherwise

There is none.

## `qcmr_obligations` of `qcmr:2007-06-30:none`

Its gate passes, so the release adds its 918 rows.

### The uncertain cells

| Row | Column | Page | Value | Other candidates, in the rule's order |
|---|---|---|---|---|
| `dept=phl_dept_art_museum` | `ytd_target` | 23 | 2,250,000 | 2280000, 2260000 |
| `dept=phl_dept_art_museum` | `ytd_actual` | 23 | 2,250,000 | 2260000, 2280000 |
| `dept=phl_dept_art_museum` | `adopted` | 23 | 2,250,000 | 2260000 |
| `dept=phl_dept_art_museum` | `target` | 23 | 2,250,000 | 2250008, 2250080, 2250088, 2260000 |
| `dept=phl_dept_art_museum` | `projection` | 23 | 2,250,000 | none |
| `dept=phl_dept_art_museum` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_atwater_kent_museum` | `ytd_actual` | 23 | 270,000 | none |
| `dept=phl_dept_atwater_kent_museum` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_auditing_city_controllers_office` | `ytd_target` | 23 | 8,150,345 | 8160345, 8180345, 8150346, 8150348, 8160346, 8160348 |
| `dept=phl_dept_auditing_city_controllers_office` | `ytd_actual` | 23 | 8,150,345 | 8150346, 8160345, 8160346 |
| `dept=phl_dept_auditing_city_controllers_office` | `adopted` | 23 | 8,150,345 | 8160345, 8150346, 8160348, 8160346, 9160346 |
| `dept=phl_dept_auditing_city_controllers_office` | `projection` | 23 | 8,150,345 | 8180345, 8160345 |
| `dept=phl_dept_auditing_city_controllers_office` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_l_and_i_board_of_building_standards` | `prior_actual` | 23 | 100,892 | 100692, 100982 |
| `dept=phl_dept_l_and_i_board_of_building_standards` | `ytd_target` | 23 | 108,456 | 100456, 100458, 108458, 105456, 100466, 108466, 105466 |
| `dept=phl_dept_l_and_i_board_of_building_standards` | `ytd_actual` | 23 | 108,456 | 108458, 108488, 108486, 108468, 106458, 106456, 106466 |
| `dept=phl_dept_l_and_i_board_of_building_standards` | `adopted` | 23 | 109,552 | 108552, 108582, 108562, 108652, 108882, 108862 |
| `dept=phl_dept_l_and_i_board_of_building_standards` | `target` | 23 | 108,456 | 108458, 100456, 106456, 100458 |
| `dept=phl_dept_l_and_i_board_of_building_standards` | `projection` | 23 | 108,456 | 108455, 106456, 108496, 106455, 108495, 106496, 106495 |
| `dept=phl_dept_l_and_i_board_of_building_standards` | `projection_vs_adopted` | 23 | 1,096 | 1098, 1095 |
| `dept=phl_dept_l_and_i_board_of_l_and_i_review` | `prior_actual` | 23 | 178,288 | 178268 |
| `dept=phl_dept_l_and_i_board_of_l_and_i_review` | `ytd_actual` | 23 | 217,085 | 217035, 217086 |
| `dept=phl_dept_l_and_i_board_of_l_and_i_review` | `projection` | 23 | 217,085 | 217095, 217086, 217096 |
| `dept=phl_dept_l_and_i_board_of_l_and_i_review` | `projection_vs_adopted` | 23 | 2,193 | none |
| `dept=phl_dept_board_of_revision_of_taxes` | `prior_actual` | 23 | 8,132,879 | 6132879, 8132679, 6132679 |
| `dept=phl_dept_board_of_revision_of_taxes` | `ytd_target` | 23 | 9,594,239 | 9694239 |
| `dept=phl_dept_board_of_revision_of_taxes` | `adopted` | 23 | 9,594,239 | 9694239 |
| `dept=phl_dept_board_of_revision_of_taxes` | `target` | 23 | 9,594,239 | 9894239, 9694239 |
| `dept=phl_dept_board_of_revision_of_taxes` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_camp_william_penn` | `adopted` | 23 | 283,040 | 263040, 283640 |
| `dept=phl_dept_camp_william_penn` | `projection` | 23 | 316,097 | 318097 |
| `dept=phl_dept_camp_william_penn` | `projection_vs_target` | 23 | 0 | none |
| `dept=phl_dept_capital_program_office` | `prior_actual` | 23 | 1,708,135 | 1708138, 1709135 |
| `dept=phl_dept_capital_program_office` | `ytd_target` | 23 | 1,898,619 | 1898819, 1898019, 1898818, 1698819, 1896819, 1898810, 1696819 |
| `dept=phl_dept_capital_program_office` | `target` | 23 | 1,898,619 | 1898819, 1698619, 1893619, 1698819, 1893819, 1896819, 1693619, 1696819, 1690819, 1693819 |
| `dept=phl_dept_capital_program_office` | `projection` | 23 | 1,898,619 | 1898610, 1898618, 1598610, 1698610, 1893610, 1895610, 1698619, 1898818, 1698618, 1598618, 1893618, 1895618, 1593610, 1693610, 1595610, 1695610, 1693618, 1593618, 1595618, 1695618 |
| `dept=phl_dept_city_commissioners_election_board` | `prior_actual` | 23 | 8,254,405 | 8264405 |
| `dept=phl_dept_city_commissioners_election_board` | `ytd_target` | 23 | 8,748,098 | 8746098, 8748096, 8746096 |
| `dept=phl_dept_city_commissioners_election_board` | `ytd_actual` | 23 | 8,748,098 | 8748090, 8748008, 8748000, 8748088, 8748099, 6748098, 6748090, 8740098, 8746098, 8740090, 8748089, 6748088, 6748099, 8746088, 8740080, 6740098, 6746098, 6740090, 6748089, 6746088, 6740080 |
| `dept=phl_dept_city_commissioners_election_board` | `target` | 23 | 8,748,098 | 8748090, 8748096, 8748099, 8746098, 8748088, 8746096, 8748089, 8740088 |
| `dept=phl_dept_city_commissioners_election_board` | `projection` | 23 | 8,748,098 | 8746098, 8748093, 8748095, 8746093, 8746095, 8748089, 8748083 |
| `dept=phl_dept_city_commissioners_election_board` | `projection_vs_adopted` | 23 | -621,983 | -621963 |
| `dept=phl_dept_city_council` | `prior_actual` | 23 | 12,454,575 | 12454576 |
| `dept=phl_dept_city_council` | `ytd_target` | 23 | 14,690,248 | 14690246, 14680248, 14680246 |
| `dept=phl_dept_city_council` | `ytd_actual` | 23 | 14,690,248 | 14690240, 14090248, 14090240, 14090249 |
| `dept=phl_dept_city_council` | `adopted` | 23 | 14,790,246 | 14780246, 14700246, 14790248, 14700248 |
| `dept=phl_dept_city_council` | `target` | 23 | 14,690,246 | 14890246, 14890248 |
| `dept=phl_dept_city_council` | `projection` | 23 | 14,690,246 | 14690240, 14600246, 14600240, 14680246 |
| `dept=phl_dept_city_planning_commission` | `prior_actual` | 23 | 3,137,488 | 3137486, 3137468, 3137408, 3137466 |
| `dept=phl_dept_city_planning_commission` | `projection_vs_adopted` | 23 | 35,537 | 35637 |
| `dept=phl_group_city_representative_commerce` | `ytd_target` | 23 | 10,089,042 | 10088042, 10009042, 10008042, 10000042 |
| `dept=phl_group_city_representative_commerce` | `ytd_actual` | 23 | 10,089,042 | 10069042, 10088042, 10068042 |
| `dept=phl_group_city_representative_commerce` | `target` | 23 | 10,089,042 | 10088042 |
| `dept=phl_dept_commerce_economic_stimulus` | `adopted` | 23 | 6,000,000 | 8000000 |
| `dept=phl_dept_commerce_economic_stimulus` | `projection` | 23 | 6,000,000 | none |
| `dept=phl_dept_commerce_economic_stimulus` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_city_treasurer` | `ytd_actual` | 23 | 760,551 | 700551, 780551, 790551, 780581 |
| `dept=phl_dept_city_treasurer` | `adopted` | 23 | 816,651 | 816851, 818851, 818651, 616851, 616651 |
| `dept=phl_dept_city_treasurer` | `projection_vs_adopted` | 23 | 56,100 | 66100, 55100, 65100 |
| `dept=phl_dept_civic_center` | `prior_actual` | 23 | 0 | none |
| `dept=phl_dept_civic_center` | `ytd_target` | 23 | 0 | none |
| `dept=phl_dept_civic_center` | `ytd_actual` | 23 | 0 | none |
| `dept=phl_dept_civic_center` | `adopted` | 23 | 0 | none |
| `dept=phl_dept_civic_center` | `target` | 23 | 0 | none |
| `dept=phl_dept_civic_center` | `projection` | 23 | 0 | none |
| `dept=phl_dept_civic_center` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_civil_service_commission` | `ytd_target` | 23 | 163,723 | 183723, 153723 |
| `dept=phl_dept_civil_service_commission` | `target` | 23 | 163,723 | none |
| `dept=phl_dept_civil_service_commission` | `projection` | 23 | 163,723 | 183723 |
| `dept=phl_dept_civil_service_commission` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_clerk_of_quarter_sessions` | `prior_actual` | 23 | 4,297,228 | 4297223 |
| `dept=phl_dept_clerk_of_quarter_sessions` | `ytd_target` | 23 | 4,605,293 | 4805293, 4808293, 4608293 |
| `dept=phl_dept_clerk_of_quarter_sessions` | `ytd_actual` | 23 | 4,605,293 | 4805293 |
| `dept=phl_dept_clerk_of_quarter_sessions` | `adopted` | 23 | 4,805,293 | 4808293, 4806293, 4005293, 4006293 |
| `dept=phl_dept_clerk_of_quarter_sessions` | `target` | 23 | 4,805,293 | 4806293, 4505293, 4605293, 4506293, 4606293 |
| `dept=phl_dept_clerk_of_quarter_sessions` | `projection` | 23 | 4,805,293 | 4605293, 4805283, 4605283 |
| `dept=phl_dept_clerk_of_quarter_sessions` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_finance_community_college_subsidy` | `prior_actual` | 23 | 22,467,924 | 22487924 |
| `dept=phl_dept_finance_community_college_subsidy` | `ytd_actual` | 23 | 23,467,924 | 23487924, 23497924, 23407924, 23487024, 23467024 |
| `dept=phl_dept_finance_community_college_subsidy` | `adopted` | 23 | 23,407,924 | 23467924 |
| `dept=phl_dept_finance_community_college_subsidy` | `projection` | 23 | 23,407,924 | 23467924, 23407824 |
| `dept=phl_dept_finance_community_college_subsidy` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_commerce_convention_center_subsidy` | `prior_actual` | 23 | 38,604,007 | 38804007, 35604007, 30604007, 30804007 |
| `dept=phl_dept_commerce_convention_center_subsidy` | `ytd_target` | 23 | 31,199,538 | 31199638 |
| `dept=phl_dept_commerce_convention_center_subsidy` | `ytd_actual` | 23 | 31,199,538 | 31199638, 31198538, 31199535, 31198638, 31199635 |
| `dept=phl_dept_commerce_convention_center_subsidy` | `adopted` | 23 | 31,199,538 | 31169538, 31199838, 31199638, 31189538, 31109538, 31199530, 31199539, 31169838, 31189638, 31199630, 31189530, 31199639, 31189630, 31189639 |
| `dept=phl_dept_commerce_convention_center_subsidy` | `target` | 23 | 31,199,538 | 31199530, 31199638, 31199630 |
| `dept=phl_dept_commerce_convention_center_subsidy` | `projection` | 23 | 31,199,538 | 31199539, 31189538, 31199530, 31189539 |
| `dept=phl_dept_commerce_convention_center_subsidy` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_district_attorney` | `prior_actual` | 23 | 28,648,458 | 28848458, 28648450, 20648458, 28645458, 20648450, 28645450, 20645458, 20848450, 20645450, 20646450, 20848490 |
| `dept=phl_dept_district_attorney` | `ytd_target` | 23 | 30,679,437 | 30579437, 30879437 |
| `dept=phl_dept_district_attorney` | `ytd_actual` | 23 | 30,679,437 | 30579437, 30670437 |
| `dept=phl_dept_district_attorney` | `adopted` | 23 | 30,646,035 | 30649035, 30640035, 30648035, 30848035 |
| `dept=phl_dept_district_attorney` | `target` | 23 | 30,579,437 | 30578437, 30576437, 30679437, 30678437, 30878437 |
| `dept=phl_dept_district_attorney` | `projection` | 23 | 30,579,437 | 30578437 |
| `dept=phl_dept_district_attorney` | `projection_vs_adopted` | 23 | 66,598 | 68598, 68698, 68590, 68596, 66590 |
| `dept=phl_dept_fairmount_park` | `prior_actual` | 23 | 12,621,712 | 12821712 |
| `dept=phl_dept_fairmount_park` | `ytd_target` | 23 | 13,901,166 | 13901169, 13901168, 13901180, 13901188 |
| `dept=phl_dept_fairmount_park` | `ytd_actual` | 23 | 13,901,166 | 13901106, 13901186, 13001106, 13801106, 13001166, 13801166, 13801186, 13801108, 13891106 |
| `dept=phl_dept_fairmount_park` | `adopted` | 23 | 12,882,232 | 12082232, 12682232, 12802232, 12002232, 12092232, 12602232 |
| `dept=phl_dept_fairmount_park` | `target` | 23 | 13,901,166 | 13901168, 13901188, 13901160, 13801188, 13801166, 13801160 |
| `dept=phl_dept_fairmount_park` | `projection` | 23 | 13,901,166 | 13901168, 13961168 |
| `dept=phl_dept_fairmount_park` | `projection_vs_adopted` | 23 | -1,018,934 | -1016934 |
| `dept=phl_dept_finance` | `ytd_target` | 23 | 19,637,737 | 19037737, 19837737 |
| `dept=phl_dept_finance` | `adopted` | 23 | 19,634,220 | 19834220, 19034220 |
| `dept=phl_dept_finance` | `target` | 23 | 19,637,737 | 19837737, 19037737, 18037737 |
| `dept=phl_dept_finance` | `projection_vs_adopted` | 23 | -3,517 | -3617 |
| `dept=phl_dept_finance_school_district_contribution` | `ytd_target` | 23 | 35,000,000 | none |
| `dept=phl_dept_finance_school_district_contribution` | `target` | 23 | 35,000,000 | 36000000 |
| `dept=phl_dept_finance_school_district_contribution` | `projection` | 23 | 35,000,000 | 36000000 |
| `dept=phl_dept_finance_school_district_contribution` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_finance_employee_benefits` | `prior_actual` | 23 | 760,221,000 | 780221000 |
| `dept=phl_dept_finance_employee_benefits` | `ytd_target` | 23 | 879,979,338 | 879979336, 679979338, 679979336, 879978336 |
| `dept=phl_dept_finance_employee_benefits` | `ytd_actual` | 23 | 879,979,338 | 879979330, 879979336, 679979338, 679979336 |
| `dept=phl_dept_finance_employee_benefits` | `adopted` | 23 | 864,479,338 | 884479338, 684479338, 664479338 |
| `dept=phl_dept_finance_employee_benefits` | `target` | 23 | 879,979,338 | 879979336, 679979338, 579979338, 679979336 |
| `dept=phl_dept_finance_employee_benefits` | `projection` | 23 | 879,979,338 | 870979338, 878979338, 878979339, 678979338, 878978338, 678979339, 678978338 |
| `dept=phl_dept_finance_employee_benefits, line=employee_disability` | `target` | 23 | 52,447,710 | none |
| `dept=phl_dept_finance_employee_benefits, line=employee_disability` | `projection` | 23 | 52,447,710 | none |
| `dept=phl_dept_finance_employee_benefits, line=employee_disability` | `projection_vs_adopted` | 23 | -8,500,000 | -6500000 |
| `dept=phl_dept_finance_employee_benefits, line=fica` | `ytd_target` | 23 | 64,288,940 | 64288040, 64208940 |
| `dept=phl_dept_finance_employee_benefits, line=fica` | `ytd_actual` | 23 | 64,288,940 | 64288040, 64280943 |
| `dept=phl_dept_finance_employee_benefits, line=fica` | `target` | 23 | 64,288,940 | 64289940 |
| `dept=phl_dept_finance_employee_benefits, line=flex_cash_payments` | `target` | 23 | 1,000,000 | none |
| `dept=phl_finance_pgw_rental_reimbursement` | `prior_actual` | 23 | 18,000,000 | 16000000, 10000000, 15000000, 18030000, 18080000 |
| `dept=phl_finance_pgw_rental_reimbursement` | `ytd_target` | 23 | 18,000,000 | 10000000, 16000000, 15000000 |
| `dept=phl_finance_pgw_rental_reimbursement` | `target` | 23 | 18,000,000 | 10000000, 16000000 |
| `dept=phl_dept_fire` | `prior_actual` | 23 | 171,785,276 | 171785278, 171765276, 171705276, 171765278 |
| `dept=phl_dept_fire` | `ytd_target` | 23 | 188,690,342 | 188890342, 186690342, 168690342, 180890342, 166690342 |
| `dept=phl_dept_fire` | `ytd_actual` | 23 | 188,690,342 | 185690342, 180690342, 186690342, 188680342, 108690342, 168690342, 180680342, 186680342, 100690342, 166690342, 108680342, 168680342, 100680342, 166680342 |
| `dept=phl_dept_fire` | `adopted` | 23 | 180,461,146 | 180461148, 180461145, 160461148, 180481148, 160461146, 160461145, 189481148 |
| `dept=phl_dept_fire` | `target` | 23 | 188,690,342 | 188890342, 188680342 |
| `dept=phl_dept_fire` | `projection` | 23 | 188,690,342 | 189690342, 189680342, 169690342, 169680342 |
| `dept=phl_dept_fire` | `projection_vs_adopted` | 23 | -8,229,196 | -8229198, -8229188, -8229108, -6229198, -8229186, -8229106, -6229196, -6229188, -6229108, -6229186, -6229106 |
| `dept=phl_dept_first_judicial_district` | `prior_actual` | 23 | 114,117,658 | 114117858 |
| `dept=phl_dept_first_judicial_district` | `ytd_target` | 23 | 112,954,881 | 112954681, 112954831, 112954851, 112954631, 112954651, 112964081, 112964681 |
| `dept=phl_dept_first_judicial_district` | `ytd_actual` | 23 | 112,954,881 | 112954581, 112954681, 112954861, 112954801, 112964881, 112954661, 112964681, 112964861, 112964081, 112964661 |
| `dept=phl_dept_first_judicial_district` | `adopted` | 23 | 111,142,641 | 111142841 |
| `dept=phl_dept_first_judicial_district` | `target` | 23 | 112,954,881 | 112954661, 112954061, 112954681, 112954861, 112984661, 112984681, 112984861, 112984881, 112864001, 112884001, 112964001 |
| `dept=phl_dept_first_judicial_district` | `projection` | 23 | 112,954,881 | 112984881, 112984861, 112984681, 112984001, 112954861, 112984661, 112954681, 112954661 |
| `dept=phl_dept_first_judicial_district` | `projection_vs_adopted` | 23 | -1,812,240 | -1612240 |
| `dept=phl_dept_first_judicial_district, line=municipal_court` | `target` | 23 | 7,995,340 | 7895340 |
| `dept=phl_dept_fleet_management` | `ytd_actual` | 23 | 46,073,836 | 46073838, 46073835, 46073538, 46073536, 46073535, 46073036 |
| `dept=phl_dept_fleet_management` | `target` | 23 | 46,073,836 | 46073036, 45073036, 46073636, 45073836, 46073038, 46073838, 48073836, 46073835, 45073038, 45073838, 48073636, 48073838, 46073635, 48073835, 48073635 |
| `dept=phl_dept_fleet_management` | `projection` | 23 | 46,073,836 | 48073836, 46073636, 48073636, 48073838 |
| `dept=phl_dept_fleet_vehicle_lease_purchase` | `ytd_target` | 23 | 12,600,000 | 12800000 |
| `dept=phl_dept_fleet_vehicle_lease_purchase` | `ytd_actual` | 23 | 12,600,000 | 12800000 |
| `dept=phl_dept_fleet_vehicle_lease_purchase` | `target` | 23 | 12,600,000 | 12000000, 12000003 |
| `dept=phl_dept_fleet_vehicle_lease_purchase` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_free_library` | `prior_actual` | 23 | 37,283,098 | 37283099 |
| `dept=phl_dept_free_library` | `ytd_target` | 23 | 39,383,559 | 39353559, 39353569, 39353659, 39383569, 39383659, 39303659, 39353669, 39383669 |
| `dept=phl_dept_free_library` | `ytd_actual` | 23 | 39,383,559 | 39383659, 39383569, 39383650, 39383669 |
| `dept=phl_dept_free_library` | `adopted` | 23 | 39,448,568 | 39448588, 39448558, 39446568, 39448563, 39445568, 39446588, 39448583, 39445588, 39448580, 39446563, 39445563, 39446583, 39445583, 39446586 |
| `dept=phl_dept_free_library` | `target` | 23 | 39,383,559 | 39363559, 39383659, 39383569, 39383589, 39363659, 39363569, 39363589, 39383689, 39383669, 39363669, 39363689, 39303669, 39303689, 39303889 |
| `dept=phl_dept_free_library` | `projection` | 23 | 39,383,559 | 39383659, 39363559, 39363659, 39383669, 38383659, 38383669 |
| `dept=phl_dept_free_library` | `projection_vs_adopted` | 23 | 65,009 | 85009, 85008 |
| `dept=phl_dept_historical_commission` | `adopted` | 23 | 321,743 | none |
| `dept=phl_dept_historical_commission` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_finance_hero_scholarship_awards` | `ytd_actual` | 23 | 25,000 | 26000, 28000 |
| `dept=phl_dept_human_relations_commission` | `ytd_target` | 23 | 2,156,825 | 2156625, 2166825, 2156025, 2158825, 2166625, 2158625, 2166025, 2168825, 2158025, 2168625, 2168025, 2168826 |
| `dept=phl_dept_human_relations_commission` | `ytd_actual` | 23 | 2,156,825 | 2158825, 2156625, 2158525, 2158625, 2158925 |
| `dept=phl_dept_human_relations_commission` | `adopted` | 23 | 2,156,625 | 2156825, 2158825, 2158625, 2168825, 2166825, 2166625, 2168826, 2166826 |
| `dept=phl_dept_human_relations_commission` | `target` | 23 | 2,156,625 | 2150825, 2158825, 2159825, 2156825, 2150625, 2158625, 2159625, 2158826, 2158626, 2158026, 2168826, 2168026, 2168626 |
| `dept=phl_dept_human_relations_commission` | `projection` | 23 | 2,156,625 | 2156628, 2156828, 2156825, 2166628, 2166828, 2156626, 2156826, 2166625, 2166825, 2166826, 2166626, 2155626, 2155826, 2165826, 2165626 |
| `dept=phl_dept_human_relations_commission` | `projection_vs_adopted` | 23 | 0 | none |
| `dept=phl_dept_human_services` | `prior_actual` | 23 | 556,565,273 | 556585273, 558585273, 558565273, 559565273, 566565273, 568565273 |
| `dept=phl_dept_human_services` | `ytd_target` | 23 | 592,480,187 | 692480187, 592450187, 592480167, 892480187, 692480167, 592450167, 692450187, 892450187, 892480167, 692460187, 692480107, 692450167, 892450167, 692460167, 692460107, 692400107 |
| `dept=phl_dept_human_services` | `ytd_actual` | 23 | 592,460,167 | 892450107, 892460107, 592450107, 592460107, 892450187, 892460187, 592460187, 592450187, 592450167, 992460187, 992450187, 992450167, 992460167 |
| `dept=phl_dept_human_services` | `ytd_variance` | 23 | 0 | none |
| `dept=phl_dept_human_services` | `adopted` | 23 | 609,479,164 | 600479164, 606479164, 608479164, 600479184, 606479184, 609479184, 609479154, 609478164, 608479154, 608478164, 808479164, 609478154, 608478154 |
| `dept=phl_dept_human_services` | `target` | 23 | 592,460,167 | 582460167, 882460167, 892460167, 582460187, 592460187, 882460187, 892460187, 592480187 |
| `dept=phl_dept_human_services` | `projection` | 23 | 592,460,167 | 592460187, 592480187, 692460187, 592480167, 692480187, 692460167, 692480167 |
| `dept=phl_dept_human_services` | `projection_vs_adopted` | 23 | 17,018,997 | 17018907, 17018007, 17018097, 17018987, 17016997, 17016987, 17016897 |
| `dept=phl_dept_human_services, line=administration_and_management` | `ytd_target` | 23 | 13,469,475 | 13489475, 13489478, 13489476, 13469478, 13469476 |
| `dept=phl_dept_human_services, line=contract_admin_and_program_evaluation` | `ytd_target` | 23 | 2,781,688 | 2781868, 2781888, 2781668, 2781889 |
| `dept=phl_dept_human_services, line=contract_admin_and_program_evaluation` | `ytd_actual` | 23 | 2,781,688 | 2791688 |
| `dept=phl_dept_human_services, line=juvenile_justice_services` | `ytd_target` | 23 | 114,102,403 | 114109403 |
| `dept=phl_dept_human_services, line=children_and_youth_child_welfare` | `ytd_target` | 23 | 338,937,774 | 336937774, 330937774 |
| `dept=phl_dept_human_services, line=community_based_prevention_services` | `ytd_target` | 23 | 123,168,827 | 123160827, 123150827, 123166827, 123180827, 123156827, 123186827 |
| `dept=phl_dept_human_services, line=community_based_prevention_services` | `ytd_actual` | 23 | 123,168,827 | 123165627, 123165827, 123166827, 123168627 |
| `dept=phl_finance_indemnities` | `prior_actual` | 24 | 22,984,601 | 22904601, 22984801, 22904801, 22984001, 22954801, 22964801, 22954001, 22964001, 22054001 |
| `dept=phl_finance_indemnities` | `ytd_target` | 24 | 26,109,368 | 28109358, 28109388, 26109358, 28109368, 26109388, 26109386, 26109366 |
| `dept=phl_finance_indemnities` | `ytd_actual` | 24 | 26,109,368 | 26109358, 26109388, 26109356, 26109366, 28109388, 28109368, 26100366, 28100368 |
| `dept=phl_finance_indemnities` | `adopted` | 24 | 25,113,915 | 25113918, 25113916, 26113918 |
| `dept=phl_finance_indemnities` | `target` | 24 | 26,109,358 | 20109358, 28109358, 20109388, 26109388, 26109368, 28109368, 26109356, 28109356, 26109366, 28109366 |
| `dept=phl_finance_indemnities` | `projection` | 24 | 26,109,358 | 28109358, 28109356, 26109356, 28109368, 26109368, 28109366, 26109366, 28100368, 28100363 |
| `dept=phl_finance_indemnities` | `projection_vs_adopted` | 24 | -995,443 | -996443 |
| `dept=phl_dept_office_of_innovation_and_technology` | `ytd_target` | 24 | 14,115,328 | 14118328 |
| `dept=phl_dept_office_of_innovation_and_technology` | `ytd_actual` | 24 | 14,115,328 | 14118328, 14116328, 14115326, 14116326 |
| `dept=phl_dept_office_of_innovation_and_technology` | `adopted` | 24 | 13,076,658 | 13076058, 13076858, 13078658, 13076656, 13078058, 13076856, 13078868, 13078866 |
| `dept=phl_dept_office_of_innovation_and_technology` | `projection` | 24 | 14,115,328 | 14115320, 14116328, 14116326 |
| `dept=phl_dept_office_of_innovation_and_technology` | `projection_vs_adopted` | 24 | -1,038,670 | -1039670, -1038870 |
| `dept=phl_dept_labor_mayors_office_of` | `prior_actual` | 24 | 585,316 | 565316, 586316, 585318, 566316, 586318, 566318 |
| `dept=phl_dept_labor_mayors_office_of` | `ytd_target` | 24 | 586,265 | 588265, 586268, 588268, 586285, 588285, 566265, 568265, 588288, 586288, 588286, 566268, 568268, 508288, 508286 |
| `dept=phl_dept_labor_mayors_office_of` | `ytd_actual` | 24 | 586,265 | 556265, 586268, 586285, 588265, 556268, 556285, 558265, 588285, 558285, 658285, 668285, 658286, 668286 |
| `dept=phl_dept_labor_mayors_office_of` | `adopted` | 24 | 586,265 | 586285, 566265, 568265, 588265, 588285, 686285 |
| `dept=phl_dept_labor_mayors_office_of` | `target` | 24 | 586,265 | 585265, 556265, 586285, 566265, 555265, 585285, 556285, 566285, 555285, 538285, 638285 |
| `dept=phl_dept_labor_mayors_office_of` | `projection_vs_adopted` | 24 | 0 | none |
| `dept=phl_dept_law` | `prior_actual` | 24 | 14,648,857 | 14848857, 14849857, 14649857, 14848657, 14648957, 14649867, 14649957 |
| `dept=phl_dept_law` | `ytd_target` | 24 | 15,021,011 | 18021011, 16021011 |
| `dept=phl_dept_law` | `ytd_actual` | 24 | 15,021,011 | 16021011 |
| `dept=phl_dept_law` | `adopted` | 24 | 15,155,824 | 15158824, 16158824, 16155824, 15188824, 15185824, 16188824, 15168824, 16185824, 15165824, 16168824, 16165824, 16158924 |
| `dept=phl_dept_law` | `target` | 24 | 15,021,011 | 16021011 |
| `dept=phl_dept_law` | `projection` | 24 | 15,021,011 | 16021011 |
| `dept=phl_dept_managing_director_legal_services` | `ytd_target` | 24 | 35,401,003 | none |
| `dept=phl_dept_managing_director_legal_services` | `ytd_actual` | 24 | 35,401,003 | none |
| `dept=phl_dept_managing_director_legal_services` | `adopted` | 24 | 34,268,833 | 34288833, 34286833, 34288633, 34266833, 34268633, 34206833, 34286633, 34286033, 34266633, 34206033 |
| `dept=phl_dept_managing_director_legal_services` | `target` | 24 | 35,401,003 | 38401003, 36401003 |
| `dept=phl_dept_licenses_and_inspections` | `prior_actual` | 24 | 20,242,250 | none |
| `dept=phl_dept_licenses_and_inspections` | `ytd_actual` | 24 | 20,604,923 | 20804923 |
| `dept=phl_dept_licenses_and_inspections` | `adopted` | 24 | 20,787,801 | 20787601, 20767801, 20767601, 20707001 |
| `dept=phl_dept_licenses_and_inspections` | `projection_vs_adopted` | 24 | 182,878 | 182978, 102878, 102978, 182873, 182876, 182879, 182973, 182979 |
| `dept=phl_dept_licenses_and_inspections_demolition` | `prior_actual` | 24 | 8,250,000 | none |
| `dept=phl_dept_licenses_and_inspections_demolition` | `ytd_actual` | 24 | 8,000,000 | 5000000, 6000000 |
| `dept=phl_dept_licenses_and_inspections_demolition` | `adopted` | 24 | 8,000,000 | 6000000, 8000003, 8003000, 8003003 |
| `dept=phl_dept_licenses_and_inspections_demolition` | `target` | 24 | 8,000,000 | 6000000 |
| `dept=phl_dept_licenses_and_inspections_demolition` | `projection` | 24 | 8,000,000 | 5000000, 6000000 |
| `dept=phl_dept_licenses_and_inspections_demolition` | `projection_vs_adopted` | 24 | 0 | none |
| `dept=phl_dept_managing_directors_office` | `prior_actual` | 24 | 13,503,609 | 13603609, 13603809, 13503809 |
| `dept=phl_dept_managing_directors_office` | `ytd_target` | 24 | 13,873,602 | 13873002, 13873802, 13673602, 13673802 |
| `dept=phl_dept_managing_directors_office` | `adopted` | 24 | 13,003,638 | 13003030, 13003038, 13003630, 13003830, 13003838 |
| `dept=phl_dept_managing_directors_office` | `target` | 24 | 13,873,602 | 13073602, 13673602, 13873802 |
| `dept=phl_dept_managing_directors_office` | `projection_vs_adopted` | 24 | -869,964 | -809984, -809964, -869984, -609984 |
| `dept=phl_dept_mayors_office` | `ytd_target` | 24 | 5,229,813 | 5229013, 5229613, 6229013 |
| `dept=phl_dept_mayors_office` | `ytd_actual` | 24 | 5,229,813 | 5229013, 5229513, 5229613, 6229813, 6229513, 6229613 |
| `dept=phl_dept_mayors_office` | `target` | 24 | 5,229,813 | 5229013, 5229613, 6229813, 6229013, 6229613 |
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `ytd_target` | 24 | 0 | none |
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `ytd_actual` | 24 | 0 | none |
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `adopted` | 24 | 0 | none |
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `target` | 24 | 0 | none |
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `projection` | 24 | 0 | none |
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `projection_vs_adopted` | 24 | 0 | none |
| `dept=phl_dept_mayors_office_scholarships` | `prior_actual` | 24 | 199,375 | 199378, 199376, 109376 |
| `dept=phl_dept_mayors_office_scholarships` | `projection_vs_adopted` | 24 | 0 | none |
| `dept=phl_dept_mural_arts_program` | `prior_actual` | 24 | 831,504 | none |
| `dept=phl_dept_mural_arts_program` | `ytd_target` | 24 | 856,748 | 856746, 858746, 859746, 855746, 858748, 656746, 859748, 658746, 659746, 656748, 868746, 655746, 658748, 659748, 868748, 668746, 668748 |
| `dept=phl_dept_mural_arts_program` | `ytd_actual` | 24 | 856,748 | 858748, 868748, 869748, 868746, 668748, 668746 |
| `dept=phl_dept_mural_arts_program` | `adopted` | 24 | 856,746 | 858746, 855746, 856748, 866746, 956746, 955746, 866748 |
| `dept=phl_dept_mural_arts_program` | `target` | 24 | 856,746 | 858746, 858748, 856748, 868746, 866746 |
| `dept=phl_dept_mural_arts_program` | `projection` | 24 | 856,746 | 856740, 856748, 656740, 855740, 656748, 866740, 855748, 656746, 866748, 855746, 655740, 866746, 666740, 655748, 865740, 666748, 655746, 666746 |
| `dept=phl_dept_mural_arts_program` | `projection_vs_adopted` | 24 | 0 | none |
| `dept=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `prior_actual` | 24 | 14,445,163 | 14445183, 14446183 |
| `dept=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `ytd_target` | 24 | 14,229,861 | 14229881, 14229661, 14229681 |
| `dept=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `ytd_actual` | 24 | 14,229,861 | 14229661, 14229681, 14220661, 14220681 |
| `dept=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `projection` | 24 | 14,229,661 | 14229881, 14229681, 14229861 |
| `dept=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `projection_vs_adopted` | 24 | 245,075 | 248075, 246075, 245076, 246076 |
| `dept=phl_dept_office_of_housing_and_community_development` | `projection` | 24 | 5,702,471 | 6702471 |
| `dept=phl_dept_office_of_housing_and_community_development` | `projection_vs_adopted` | 24 | -4,315,215 | -4315218, -4315216, -4316215, -4316218, -4316216 |
| `dept=phl_dept_office_of_homeless_services` | `prior_actual` | 24 | 35,563,004 | 35583004, 36583004, 36563004, 36683004 |
| `dept=phl_dept_office_of_homeless_services` | `ytd_target` | 24 | 33,763,135 | 33783135, 33763138, 33783138, 33783136 |
| `dept=phl_dept_office_of_homeless_services` | `ytd_actual` | 24 | 33,763,135 | 33783135 |
| `dept=phl_dept_office_of_homeless_services` | `target` | 24 | 33,763,135 | 33783135 |
| `dept=phl_dept_office_of_human_resources` | `ytd_target` | 24 | 4,980,040 | 4960040, 4950040, 4969040 |
| `dept=phl_dept_office_of_human_resources` | `ytd_actual` | 24 | 4,980,040 | 4930040, 4989040 |
| `dept=phl_dept_office_of_human_resources` | `target` | 24 | 4,960,040 | 4980040, 4880040 |
| `dept=phl_dept_office_of_human_resources` | `projection` | 24 | 4,960,040 | 4980040 |
| `dept=phl_dept_office_of_human_resources` | `projection_vs_adopted` | 24 | 50,101 | 60101 |
| `dept=phl_dept_police` | `ytd_target` | 24 | 495,894,428 | 405894428, 405894425, 495894425, 495894426, 405894426, 495694428, 495694426 |
| `dept=phl_dept_police` | `ytd_actual` | 24 | 495,894,428 | 495894420, 495094428, 495694428 |
| `dept=phl_dept_police` | `adopted` | 24 | 493,497,141 | 483497141, 483407141, 493407141 |
| `dept=phl_dept_police` | `target` | 24 | 495,894,428 | 495894425, 495894420, 495884428, 495894426, 495994428, 485894428, 495884425, 485894420, 495994420, 495994426, 485094428, 485394428, 485994428, 486894428, 485994420, 485394420, 486094428, 488394428, 488994428, 488394420, 488994420 |
| `dept=phl_dept_police` | `projection` | 24 | 495,894,428 | 498894428, 496894428, 495694428, 496694428, 486694428, 496694426, 486694426 |
| `dept=phl_dept_police` | `projection_vs_adopted` | 24 | -2,397,287 | -2397267, -2387287, -2387267 |
| `dept=phl_dept_prisons` | `prior_actual` | 24 | 194,345,897 | 194346897, 194345097, 194348897 |
| `dept=phl_dept_prisons` | `ytd_target` | 24 | 205,733,620 | 208733820, 206733820, 205733820, 208733620, 206733620 |
| `dept=phl_dept_prisons` | `ytd_actual` | 24 | 205,733,620 | 208733820, 208733620, 205733820 |
| `dept=phl_dept_prisons` | `adopted` | 24 | 194,237,652 | 194237852, 194237052, 194237952, 194237862 |
| `dept=phl_dept_prisons` | `target` | 24 | 206,733,820 | 205733820, 208733820, 208733920, 208733620, 206733020, 206733620 |
| `dept=phl_dept_prisons` | `projection` | 24 | 206,733,820 | 200733820, 208733820, 206733620, 208733620, 208733020 |
| `dept=phl_dept_prisons` | `projection_vs_adopted` | 24 | -12,498,100 | -12490100, -12498160, -12498108, -12490160, -12490108, -12498168, -12490168, -12498169, -12400100, -12488168, -12488188, -12488166, -12488186, -12486168, -12486188, -12486166, -12486186 |
| `dept=phl_dept_procurement` | `prior_actual` | 24 | 4,598,560 | 4598580, 4698580, 4593580, 4698560, 4593560, 4698680, 4893580, 4693580, 4693560 |
| `dept=phl_dept_procurement` | `ytd_target` | 24 | 5,288,409 | 8288409, 6288409, 5268409, 5283409, 6283409, 6268409, 6289409, 6280409, 5263409, 6263409 |
| `dept=phl_dept_procurement` | `ytd_actual` | 24 | 5,288,409 | 8288409, 6288409, 5268409, 5286409, 6208409, 6286409, 5266409, 6206409 |
| `dept=phl_dept_procurement` | `adopted` | 24 | 5,341,827 | 6341827, 5341627, 5341527, 6341627, 6341527 |
| `dept=phl_dept_procurement` | `target` | 24 | 6,268,409 | 6288409, 6266409, 6286409 |
| `dept=phl_dept_procurement` | `projection` | 24 | 5,288,409 | 5280409, 6288409, 5208409, 6280409, 5200409, 6208409, 6200409 |
| `dept=phl_dept_procurement` | `projection_vs_adopted` | 24 | 53,418 | 83418, 63418 |
| `dept=phl_dept_procurement` | `projection_vs_target` | 24 | 0 | none |
| `dept=phl_dept_public_health` | `prior_actual` | 24 | 105,051,406 | 105051408, 105051405, 106051406, 108051405, 108051406, 108051408 |
| `dept=phl_dept_public_health` | `ytd_target` | 24 | 114,352,744 | 114382744, 114362744 |
| `dept=phl_dept_public_health` | `ytd_actual` | 24 | 114,352,744 | 114362744 |
| `dept=phl_dept_public_health` | `adopted` | 24 | 114,339,379 | 114339370, 114339378, 114330378 |
| `dept=phl_dept_public_health, line=environmental_protection_services` | `ytd_target` | 24 | 8,948,905 | 8946905, 6946905, 6948905, 8940905 |
| `dept=phl_dept_public_health, line=environmental_protection_services` | `ytd_actual` | 24 | 8,948,905 | 6948905, 6945905, 8946905, 8945905 |
| `dept=phl_dept_public_health, line=administration_and_support_svcs` | `target` | 24 | 8,369,698 | none |
| `dept=phl_dept_public_health, line=medical_examiners_office` | `ytd_target` | 24 | 3,740,096 | 3740098, 7740096, 7740098 |
| `dept=phl_dept_public_health, line=medical_examiners_office` | `ytd_actual` | 24 | 3,740,096 | 2740095, 2740098, 3740095, 3740098, 3743096, 3743098 |
| `dept=phl_dept_public_health, line=medical_examiners_office` | `target` | 24 | 3,740,096 | 3740098 |
| `dept=phl_dept_public_property` | `prior_actual` | 24 | 54,516,781 | 64516781, 64616781, 64618781 |
| `dept=phl_dept_public_property` | `ytd_actual` | 24 | 60,124,993 | 60124893, 80124893, 86124893 |
| `dept=phl_dept_public_property` | `adopted` | 24 | 62,585,080 | 52585080, 62585085, 52585085, 82585080, 82585085, 62588080, 52588080, 62588085, 52588085, 82588080, 82588085, 52555088, 62688088, 62686088, 62888088, 62886088, 62808080, 62688068, 62686068, 62888068, 62886068, 62608000, 62606000, 62808000, 62806000 |
| `dept=phl_dept_public_property` | `target` | 24 | 60,124,993 | 80124993 |
| `dept=phl_dept_public_property` | `projection_vs_adopted` | 24 | -7,539,905 | -7639905 |
| `dept=phl_dept_public_property_septa_subsidy` | `prior_actual` | 24 | 56,650,700 | 50650700, 56850700, 58650700, 50850700, 58850700, 66650700, 68650700, 68650709 |
| `dept=phl_dept_public_property_septa_subsidy` | `ytd_actual` | 24 | 60,263,000 | 60253000, 60203000, 60283000, 80253000, 80283000, 80263000 |
| `dept=phl_dept_public_property_septa_subsidy` | `adopted` | 24 | 60,263,000 | 80253000, 60253000, 69263000 |
| `dept=phl_dept_public_property_septa_subsidy` | `target` | 24 | 60,263,000 | 80263000, 60283000 |
| `dept=phl_dept_public_property_septa_subsidy` | `projection` | 24 | 60,263,000 | 60283000, 80283000 |
| `dept=phl_dept_public_property_space_rentals` | `prior_actual` | 24 | 14,402,336 | 14402338, 14402339, 14602338 |
| `dept=phl_dept_public_property_space_rentals` | `ytd_target` | 24 | 15,329,160 | 15329180, 18329180, 18329160, 16329180, 15329100, 16329160, 16329100 |
| `dept=phl_dept_public_property_space_rentals` | `ytd_actual` | 24 | 15,329,160 | 15329180, 18329160, 16329160, 18329180, 16329180, 16329100, 16328160, 16328180 |
| `dept=phl_dept_public_property_space_rentals` | `adopted` | 24 | 15,484,000 | 15404000, 15464000, 18404000, 16404000, 18484000, 16484000 |
| `dept=phl_dept_public_property_space_rentals` | `target` | 24 | 15,329,160 | 15329180, 18329160, 16329160, 18329180, 16329180, 16329169, 16329189 |
| `dept=phl_dept_public_property_space_rentals` | `projection` | 24 | 15,329,160 | 15329180, 16329180, 16329160, 16328180 |
| `dept=phl_dept_public_property_space_rentals` | `projection_vs_adopted` | 24 | 154,840 | 164840, 184840, 154640, 164040, 164640, 164940 |
| `dept=phl_dept_public_property_telecommunications` | `prior_actual` | 24 | 9,945,876 | 9845876, 9945576, 9845576, 9845676 |
| `dept=phl_dept_public_property_telecommunications` | `ytd_target` | 24 | 13,663,000 | 13563000, 13583000, 13863000, 13883000, 13683000, 13653000 |
| `dept=phl_dept_public_property_telecommunications` | `ytd_actual` | 24 | 13,663,000 | 13583000, 13563000, 13683000, 13583009, 13683003, 13883003 |
| `dept=phl_dept_public_property_telecommunications` | `target` | 24 | 13,563,000 | 13583000, 13663000, 13683000 |
| `dept=phl_dept_public_property_utilities` | `prior_actual` | 24 | 33,299,186 | 33299188, 33289188, 33290188, 33289186, 33209186, 33290186, 33200188, 33280186, 33200186 |
| `dept=phl_dept_records` | `prior_actual` | 24 | 8,740,305 | 6740305 |
| `dept=phl_dept_records` | `ytd_target` | 24 | 6,054,853 | 8054853, 8054883, 8054863, 8054653, 8054063, 6054863, 8054663, 6054653, 6054063, 6054663, 8064063, 6084063 |
| `dept=phl_dept_records` | `ytd_actual` | 24 | 6,054,853 | 8054853, 8054653, 6054653, 6064653, 6064663 |
| `dept=phl_dept_records` | `adopted` | 24 | 8,136,215 | 8138215, 8135215, 8138216, 6138215, 6135215, 6138216 |
| `dept=phl_dept_records` | `target` | 24 | 8,054,853 | 8054863, 5054853, 5054863, 8064863, 5054653, 5054663, 8054653, 8054663, 8084863 |
| `dept=phl_dept_records` | `projection` | 24 | 8,054,853 | 8054883, 8054863, 8054083, 8054063 |
| `dept=phl_dept_records` | `projection_vs_adopted` | 24 | 81,362 | 81382, 81352, 61362, 61382 |
| `dept=phl_dept_recreation` | `prior_actual` | 24 | 33,546,390 | 33548390, 33546380, 33548380, 33548389 |
| `dept=phl_dept_recreation` | `ytd_target` | 24 | 37,390,255 | 37390256, 37390285, 37390286 |
| `dept=phl_dept_recreation` | `ytd_actual` | 24 | 37,390,255 | 37380255 |
| `dept=phl_dept_recreation` | `adopted` | 24 | 36,318,738 | 38318738, 38310738, 38316738, 36316738 |
| `dept=phl_dept_recreation` | `projection` | 24 | 37,390,255 | 37390258, 37390256, 37390268, 37390265, 37390285, 37390266, 37390286, 37399268 |
| `dept=phl_dept_finance_refunds` | `prior_actual` | 24 | 19,711 | 18711 |
| `dept=phl_dept_finance_refunds` | `ytd_target` | 24 | 480,000 | 450000, 490000 |
| `dept=phl_dept_finance_refunds` | `ytd_actual` | 24 | 480,000 | 450000, 460000 |
| `dept=phl_dept_finance_refunds` | `adopted` | 24 | 500,000 | 600000 |
| `dept=phl_dept_finance_refunds` | `projection_vs_adopted` | 24 | 50,000 | 60000, 80000 |
| `dept=phl_dept_register_of_wills` | `prior_actual` | 24 | 3,172,384 | 3172354, 3172304, 3172364 |
| `dept=phl_dept_register_of_wills` | `ytd_target` | 24 | 3,456,663 | 3450663, 3456683, 3458663, 3450683, 3458683, 3486663, 3466663, 3486683, 3466683, 3488663, 3468663, 3488683, 3468683, 3468883 |
| `dept=phl_dept_register_of_wills` | `ytd_actual` | 24 | 3,456,663 | 3486663, 3466663, 3486683, 3488663, 3456683, 3458663, 3466683, 3468663, 3488683, 3458683, 3468683, 3460683, 3466883, 3468883, 3460883 |
| `dept=phl_dept_register_of_wills` | `adopted` | 24 | 3,456,663 | 3486663, 3466663, 3486863, 3466863, 3468663, 3458663, 3468683 |
| `dept=phl_dept_register_of_wills` | `target` | 24 | 3,455,683 | 3458683, 3456683, 3455693, 3456693, 3458693, 3468683 |
| `dept=phl_dept_register_of_wills` | `projection` | 24 | 3,456,663 | 3455683, 3456883, 3456863, 3456683, 3456083, 3455883, 3458883, 3455863, 3455663 |
| `dept=phl_dept_register_of_wills` | `projection_vs_target` | 24 | 0 | none |
| `dept=phl_dept_revenue` | `prior_actual` | 24 | 16,600,251 | 10000251, 16000251, 16800251, 10800251, 10000281, 16000281, 10800281, 16800281, 16800261, 16600261, 16890261 |
| `dept=phl_dept_revenue` | `ytd_target` | 24 | 17,625,215 | 17528215, 17525215, 17526215, 17528216, 17828215, 17525216, 17628215, 17825215, 17526216, 17826215, 17626215, 17828216, 17628216, 17825216, 17625216, 17826216, 17626216, 17628316 |
| `dept=phl_dept_revenue` | `ytd_actual` | 24 | 17,625,215 | 17835215, 17635215, 17825215, 17838215, 17638215, 17525215, 17828215, 17628215, 17626215, 17625216, 17526215, 17525216, 17626216, 17526216 |
| `dept=phl_dept_revenue` | `target` | 24 | 17,525,215 | 17626216, 17625215, 17625216, 17626215, 17525216, 17526215, 17526216 |
| `dept=phl_dept_revenue` | `projection` | 24 | 17,525,215 | 17525216, 17535216, 17526215, 17526216, 17535215 |
| `dept=phl_dept_revenue` | `projection_vs_adopted` | 24 | 177,022 | none |
| `dept=phl_dept_sheriff` | `ytd_target` | 24 | 14,715,071 | 14718071, 14716071 |
| `dept=phl_dept_sheriff` | `ytd_actual` | 24 | 14,715,071 | 14718071, 14716071 |
| `dept=phl_dept_sheriff` | `projection` | 24 | 14,715,071 | 14718071, 14716071 |
| `dept=phl_dept_sheriff` | `projection_vs_adopted` | 24 | -982,261 | -982281, -982201, -992281, -992261 |
| `dept=phl_dept_sinking_fund_commission` | `prior_actual` | 24 | 159,922,326 | 159922328, 159322328, 159822328 |
| `dept=phl_dept_sinking_fund_commission` | `ytd_target` | 24 | 191,806,367 | 191808307, 191808367, 191806307, 191608367, 191805367, 191608387, 191605367 |
| `dept=phl_dept_sinking_fund_commission` | `ytd_actual` | 24 | 191,806,367 | 191800387, 191806387, 191800367, 191808387, 191808367, 191500387, 191506387, 191500367, 191506367, 191006387, 191606367, 191608367, 181808387 |
| `dept=phl_dept_sinking_fund_commission` | `adopted` | 24 | 199,321,367 | 199321387, 198321387, 199321357, 198321357, 198321367 |
| `dept=phl_dept_sinking_fund_commission` | `target` | 24 | 191,808,367 | 191808387, 191805387, 191800387, 191806387, 181808387, 191605387, 191608387, 191805367, 191806367, 191606387, 191806307, 181808307, 181806307, 191605367, 191608367, 191606367, 191906307, 181906307 |
| `dept=phl_dept_sinking_fund_commission` | `projection` | 24 | 191,808,367 | 191808387, 191805367, 191805387, 191809367 |
| `dept=phl_dept_sinking_fund_commission` | `projection_vs_adopted` | 24 | 7,815,000 | 7515000, 7915000, 7816000, 7818000, 7516000, 7518000, 7616000, 7916000 |
| `dept=phl_dept_streets` | `prior_actual` | 24 | 29,666,317 | 29688317, 29088317, 29668317, 29068317, 29888317, 29686317, 29868317, 29886317, 29866317 |
| `dept=phl_dept_streets` | `adopted` | 24 | 32,614,132 | 32814132, 32014132 |
| `dept=phl_dept_streets` | `projection_vs_adopted` | 24 | -1,810,638 | -1810038, -1810838, -1810630, -1810030, -1810636, -1810836 |
| `dept=phl_dept_streets, line=engineering_design_and_surveying` | `target` | 24 | 5,581,101 | 5591101, 5501101, 6581101, 6591101, 6501101, 8581101, 5681101 |
| `dept=phl_dept_streets, line=engineering_design_and_surveying` | `projection` | 24 | 5,581,101 | 5561101, 5661101, 5591101, 5681101, 5691101, 6561101, 6581101, 6661101, 6591101, 6681101, 6691101 |
| `dept=phl_dept_streets, line=engineering_design_and_surveying` | `projection_vs_adopted` | 24 | 189,805 | 180805, 169805, 189605, 169605 |
| `dept=phl_dept_streets, line=traffic_engineering` | `target` | 24 | 2,738,908 | 2730908, 2738909 |
| `dept=phl_dept_streets, line=traffic_engineering` | `projection` | 24 | 2,738,908 | 2736908, 2730908, 2739908 |
| `dept=phl_dept_streets, line=traffic_engineering` | `projection_vs_adopted` | 24 | 311,256 | 311255, 311258 |
| `dept=phl_dept_streets_sanitation` | `adopted` | 24 | 95,727,908 | 95727906, 98727908, 96727908, 93727908, 96727906 |
| `dept=phl_dept_finance_witness_fees` | `ytd_target` | 24 | 171,518 | 171516, 171618, 171818, 171616, 171816 |
| `dept=phl_dept_finance_witness_fees` | `ytd_actual` | 24 | 171,518 | 171818, 171618, 171515, 171516, 171615, 171616 |
| `dept=phl_dept_finance_witness_fees` | `adopted` | 24 | 173,250 | 173280, 173260 |
| `dept=phl_dept_finance_witness_fees` | `target` | 24 | 171,518 | 171618, 171516, 171616 |
| `dept=phl_dept_finance_witness_fees` | `projection` | 24 | 171,518 | 171516 |
| `dept=phl_dept_l_and_i_zoning_board_of_adjustment` | `prior_actual` | 24 | 413,687 | 413667, 413867, 413067, 413657, 413607, 413887, 413057, 413087, 413857, 413007, 413807 |
| `dept=phl_dept_l_and_i_zoning_board_of_adjustment` | `ytd_target` | 24 | 444,759 | 444789, 414759, 444769, 414789 |
| `dept=phl_dept_l_and_i_zoning_board_of_adjustment` | `ytd_actual` | 24 | 444,759 | 444789, 444769 |
| `dept=phl_dept_l_and_i_zoning_board_of_adjustment` | `target` | 24 | 444,759 | 444789, 444709, 444769, 444700, 444780, 444750 |
| `dept=phl_dept_l_and_i_zoning_board_of_adjustment` | `projection` | 24 | 444,759 | 444789, 444769 |
| `line=total_general_fund` | `prior_actual` | 24 | 3,426,046,949 | 1418046149, 1418046649, 1418046849, 1418046949, 1118046149, 1118046649, 1118046849, 1118046949, 1428046149, 1428046649, 1428046849, 1428046949, 1128046149, 1128046649, 1128046849, 1128046949, 3428046949 |
| `line=total_general_fund` | `ytd_actual` | 24 | 3,723,912,853 | 3723912653, 3723912863, 3723912063, 3723912663, 3723012063 |
| `line=total_general_fund` | `target` | 24 | 3,723,912,853 | 3723912053, 3723912863, 3723912063 |

### The sums that failed once the batch had its records

The residual is the printed result of the sum less what its parts give now. No model checked these sums beside the values that they held. `datadesk panel sums` takes one as the City's own only when it reads no cell with a panel record and both blind reads of `gpt-6.3-astra` gave each of its numbers as held, or both of each of the other two models and OCR did.

| Check | Row | Column | Page | Residual | What the check read | What was done |
|---|---|---|---|---|---|---|
| `components_add_up` | `dept=phl_dept_human_services` | `ytd_target` | 23 | 20,020 | none of its 6 numbers | named in the release as `qcmr-obligations-fy2007-q4-components-add-up-phl-dept-human-services-ytd-target`, since it reads an uncertain cell |
| `departments_add_up` | `line=total_general_fund` | `adopted` | 24 | -9,939,794 | none of its 71 numbers | named in the release as `qcmr-obligations-fy2007-q4-departments-add-up-total-general-fund-adopted`, since it reads an uncertain cell |
| `departments_add_up` | `line=total_general_fund` | `prior_actual` | 24 | -30,000 | none of its 71 numbers | named in the release as `qcmr-obligations-fy2007-q4-departments-add-up-total-general-fund-prior-actual`, since it reads an uncertain cell |
| `departments_add_up` | `line=total_general_fund` | `projection` | 24 | 58,200 | none of its 71 numbers | named in the release as `qcmr-obligations-fy2007-q4-departments-add-up-total-general-fund-projection`, since it reads an uncertain cell |
| `departments_add_up` | `line=total_general_fund` | `projection_vs_adopted` | 24 | -300,070 | none of its 71 numbers | named in the release as `qcmr-obligations-fy2007-q4-departments-add-up-total-general-fund-projection-vs-adopted`, since it reads an uncertain cell |
| `departments_add_up` | `line=total_general_fund` | `target` | 24 | -914,820 | none of its 71 numbers | named in the release as `qcmr-obligations-fy2007-q4-departments-add-up-total-general-fund-target`, since it reads an uncertain cell |
| `departments_add_up` | `line=total_general_fund` | `ytd_actual` | 24 | 2,849,986 | none of its 71 numbers | named in the release as `qcmr-obligations-fy2007-q4-departments-add-up-total-general-fund-ytd-actual`, since it reads an uncertain cell |
| `departments_add_up` | `line=total_general_fund` | `ytd_target` | 24 | 2,829,966 | none of its 71 numbers | named in the release as `qcmr-obligations-fy2007-q4-departments-add-up-total-general-fund-ytd-target`, since it reads an uncertain cell |
| `projection_vs_adopted` | `dept=phl_dept_city_planning_commission` | `projection_vs_adopted` | 23 | 2,000 | none of its 3 numbers | named in the release as `qcmr-obligations-fy2007-q4-projection-vs-adopted-phl-dept-city-planning-commission-projection-vs-adopted`, since it reads an uncertain cell |
| `projection_vs_adopted` | `dept=phl_dept_prisons` | `projection_vs_adopted` | 24 | -1,932 | none of its 3 numbers | named in the release as `qcmr-obligations-fy2007-q4-projection-vs-adopted-phl-dept-prisons-projection-vs-adopted`, since it reads an uncertain cell |
| `projection_vs_adopted` | `dept=phl_dept_public_property` | `projection_vs_adopted` | 24 | -9,999,992 | none of its 3 numbers | named in the release as `qcmr-obligations-fy2007-q4-projection-vs-adopted-phl-dept-public-property-projection-vs-adopted`, since it reads an uncertain cell |
| `projection_vs_adopted` | `dept=phl_dept_sinking_fund_commission` | `projection_vs_adopted` | 24 | 302,000 | none of its 3 numbers | named in the release as `qcmr-obligations-fy2007-q4-projection-vs-adopted-phl-dept-sinking-fund-commission-projection-vs-adopted`, since it reads an uncertain cell |
| `projection_vs_target` | `dept=phl_dept_camp_william_penn` | `projection_vs_target` | 23 | 6,000 | none of its 3 numbers | named in the release as `qcmr-obligations-fy2007-q4-projection-vs-target-phl-dept-camp-william-penn-projection-vs-target`, since it reads an uncertain cell |
| `projection_vs_target` | `dept=phl_dept_procurement` | `projection_vs_target` | 24 | -980,000 | none of its 3 numbers | named in the release as `qcmr-obligations-fy2007-q4-projection-vs-target-phl-dept-procurement-projection-vs-target`, since it reads an uncertain cell |
| `projection_vs_target` | `dept=phl_dept_register_of_wills` | `projection_vs_target` | 24 | 980 | none of its 3 numbers | named in the release as `qcmr-obligations-fy2007-q4-projection-vs-target-phl-dept-register-of-wills-projection-vs-target`, since it reads an uncertain cell |
| `ytd_variance` | `dept=phl_dept_human_services` | `ytd_variance` | 23 | -20,020 | none of its 3 numbers | named in the release as `qcmr-obligations-fy2007-q4-ytd-variance-phl-dept-human-services-ytd-variance`, since it reads an uncertain cell |

### The figures that another report prints otherwise

| Row | Column | Page | Value | Other reports |
|---|---|---|---|---|
| `dept=phl_dept_atwater_kent_museum` | `ytd_actual` | 23 | 270,000 | `qcmr:2008-03-31:none` 256,433, `qcmr:2008-06-30:none` 256,433 |
| `dept=phl_dept_auditing_city_controllers_office` | `ytd_actual` | 23 | 8,150,345 | `qcmr:2007-12-31:none` 7,785,547, `qcmr:2008-03-31:none` 7,785,547, `qcmr:2008-06-30:none` 7,785,547 |
| `dept=phl_dept_board_of_revision_of_taxes` | `ytd_actual` | 23 | 9,594,239 | `qcmr:2007-09-30:none` 9,559,038, `qcmr:2008-03-31:none` 9,559,038, `qcmr:2008-06-30:none` 9,559,038 |
| `dept=phl_dept_camp_william_penn` | `ytd_actual` | 23 | 316,097 | `qcmr:2007-09-30:none` 308,952, `qcmr:2008-03-31:none` 308,952, `qcmr:2008-06-30:none` 308,952 |
| `dept=phl_dept_capital_program_office` | `ytd_actual` | 23 | 1,898,619 | `qcmr:2007-09-30:none` 1,762,107, `qcmr:2007-12-31:none` 1,762,107, `qcmr:2008-03-31:none` 1,762,107, `qcmr:2008-06-30:none` 1,762,107 |
| `dept=phl_dept_city_commissioners_election_board` | `ytd_actual` | 23 | 8,748,098 | `qcmr:2008-03-31:none` 8,440,615, `qcmr:2008-06-30:none` 8,440,615 |
| `dept=phl_dept_city_council` | `ytd_actual` | 23 | 14,690,248 | `qcmr:2007-12-31:none` 13,624,688, `qcmr:2008-03-31:none` 13,624,688, `qcmr:2008-06-30:none` 13,624,688 |
| `dept=phl_dept_city_planning_commission` | `ytd_actual` | 23 | 3,320,171 | `qcmr:2007-12-31:none` 3,214,335, `qcmr:2008-03-31:none` 3,214,335, `qcmr:2008-06-30:none` 3,214,335 |
| `dept=phl_dept_city_treasurer` | `ytd_actual` | 23 | 760,551 | `qcmr:2007-12-31:none` 641,583, `qcmr:2008-03-31:none` 641,583, `qcmr:2008-06-30:none` 641,583 |
| `dept=phl_dept_civil_service_commission` | `ytd_actual` | 23 | 163,723 | `qcmr:2007-09-30:none` 145,931, `qcmr:2007-12-31:none` 145,931, `qcmr:2008-03-31:none` 145,931, `qcmr:2008-06-30:none` 145,931 |
| `dept=phl_dept_clerk_of_quarter_sessions` | `ytd_actual` | 23 | 4,605,293 | `qcmr:2007-12-31:none` 4,792,426, `qcmr:2008-03-31:none` 4,792,426, `qcmr:2008-06-30:none` 4,792,426 |
| `dept=phl_dept_district_attorney` | `ytd_actual` | 23 | 30,679,437 | `qcmr:2007-12-31:none` 30,318,568, `qcmr:2008-03-31:none` 30,318,568, `qcmr:2008-06-30:none` 30,318,568 |
| `dept=phl_dept_fairmount_park` | `ytd_actual` | 23 | 13,901,166 | `qcmr:2007-09-30:none` 13,795,645, `qcmr:2007-12-31:none` 13,795,645, `qcmr:2008-03-31:none` 13,795,645, `qcmr:2008-06-30:none` 13,795,645 |
| `dept=phl_dept_finance` | `ytd_actual` | 23 | 19,637,737 | `qcmr:2008-03-31:none` 24,978,108, `qcmr:2008-06-30:none` 24,978,108 |
| `dept=phl_dept_finance_community_college_subsidy` | `adopted` | 23 | 23,407,924 | `qcmr:2006-09-30:none` 23,467,924, `qcmr:2006-12-31:none` 23,467,924 |
| `dept=phl_dept_finance_employee_benefits` | `ytd_actual` | 23 | 879,979,338 | `qcmr:2008-03-31:none` 890,330,539, `qcmr:2008-06-30:none` 890,330,539 |
| `dept=phl_dept_finance_employee_benefits, line=employee_disability` | `ytd_actual` | 23 | 52,447,710 | `qcmr:2007-12-31:none` 43,389,752, `qcmr:2008-03-31:none` 43,389,752, `qcmr:2008-06-30:none` 43,389,752 |
| `dept=phl_dept_finance_employee_benefits, line=fica` | `ytd_actual` | 23 | 64,288,940 | `qcmr:2007-09-30:none` 64,105,425, `qcmr:2007-12-31:none` 64,105,425, `qcmr:2008-03-31:none` 64,105,425, `qcmr:2008-06-30:none` 64,105,425 |
| `dept=phl_dept_finance_employee_benefits, line=flex_cash_payments` | `ytd_actual` | 23 | 1,000,000 | `qcmr:2007-09-30:none` 742,341, `qcmr:2007-12-31:none` 742,341, `qcmr:2008-03-31:none` 742,341, `qcmr:2008-06-30:none` 742,341 |
| `dept=phl_dept_finance_employee_benefits, line=group_legal` | `ytd_actual` | 23 | 4,373,564 | `qcmr:2008-03-31:none` 4,045,801, `qcmr:2008-06-30:none` 4,045,801 |
| `dept=phl_dept_finance_employee_benefits, line=group_life_insurance` | `ytd_actual` | 23 | 7,193,105 | `qcmr:2007-12-31:none` 7,470,160, `qcmr:2008-03-31:none` 7,470,160, `qcmr:2008-06-30:none` 7,470,160 |
| `dept=phl_dept_finance_employee_benefits, line=health_medical` | `ytd_actual` | 23 | 328,921,410 | `qcmr:2008-03-31:none` 331,479,880, `qcmr:2008-06-30:none` 331,479,880 |
| `dept=phl_dept_finance_employee_benefits, line=pension` | `ytd_actual` | 23 | 344,459,000 | `qcmr:2008-03-31:none` 362,173,228, `qcmr:2008-06-30:none` 362,173,228 |
| `dept=phl_dept_finance_employee_benefits, line=pension_obligation_bonds` | `ytd_actual` | 23 | 74,670,321 | `qcmr:2007-09-30:none` 74,648,939, `qcmr:2008-03-31:none` 74,648,939, `qcmr:2008-06-30:none` 74,648,939 |
| `dept=phl_dept_finance_employee_benefits, line=tool_allowance` | `ytd_actual` | 23 | 100,000 | `qcmr:2007-09-30:none` 64,200, `qcmr:2007-12-31:none` 64,200, `qcmr:2008-03-31:none` 64,200, `qcmr:2008-06-30:none` 64,200 |
| `dept=phl_dept_finance_employee_benefits, line=unemployment_compensation` | `ytd_actual` | 23 | 2,525,288 | `qcmr:2007-09-30:none` 2,210,813, `qcmr:2008-03-31:none` 2,210,813, `qcmr:2008-06-30:none` 2,210,813 |
| `dept=phl_dept_finance_hero_scholarship_awards` | `ytd_actual` | 23 | 25,000 | `qcmr:2007-09-30:none` 28,000, `qcmr:2008-03-31:none` 26,000, `qcmr:2008-06-30:none` 26,000 |
| `dept=phl_dept_finance_refunds` | `ytd_actual` | 24 | 480,000 | `qcmr:2007-09-30:none` 10,411, `qcmr:2007-12-31:none` 10,411, `qcmr:2008-03-31:none` 10,411, `qcmr:2008-06-30:none` 10,411 |
| `dept=phl_dept_finance_witness_fees` | `ytd_actual` | 24 | 171,518 | `qcmr:2007-09-30:none` 135,024, `qcmr:2007-12-31:none` 135,024, `qcmr:2008-03-31:none` 135,024, `qcmr:2008-06-30:none` 135,024 |
| `dept=phl_dept_fire` | `ytd_actual` | 23 | 188,690,342 | `qcmr:2008-03-31:none` 195,554,507, `qcmr:2008-06-30:none` 195,554,507 |
| `dept=phl_dept_first_judicial_district` | `ytd_actual` | 23 | 112,954,881 | `qcmr:2008-03-31:none` 116,333,908, `qcmr:2008-06-30:none` 116,333,908 |
| `dept=phl_dept_first_judicial_district, line=common_pleas_court` | `ytd_actual` | 23 | 77,641,640 | `qcmr:2007-12-31:none` 79,528,338, `qcmr:2008-03-31:none` 79,528,338, `qcmr:2008-06-30:none` 79,528,338 |
| `dept=phl_dept_first_judicial_district, line=municipal_court` | `ytd_actual` | 23 | 7,995,340 | `qcmr:2007-09-30:none` 8,004,323, `qcmr:2007-12-31:none` 8,004,323, `qcmr:2008-03-31:none` 8,004,323, `qcmr:2008-06-30:none` 8,004,323 |
| `dept=phl_dept_first_judicial_district, line=office_of_the_exec_administrator` | `ytd_actual` | 23 | 21,770,520 | `qcmr:2008-03-31:none` 23,738,571, `qcmr:2008-06-30:none` 23,738,571 |
| `dept=phl_dept_first_judicial_district, line=traffic_court` | `ytd_actual` | 23 | 5,547,381 | `qcmr:2007-12-31:none` 5,062,676, `qcmr:2008-03-31:none` 5,062,676, `qcmr:2008-06-30:none` 5,062,676 |
| `dept=phl_dept_fleet_management` | `ytd_actual` | 23 | 46,073,836 | `qcmr:2008-03-31:none` 47,088,002, `qcmr:2008-06-30:none` 47,088,002 |
| `dept=phl_dept_fleet_vehicle_lease_purchase` | `ytd_actual` | 23 | 12,600,000 | `qcmr:2008-03-31:none` 12,598,757, `qcmr:2008-06-30:none` 12,598,757 |
| `dept=phl_dept_free_library` | `ytd_actual` | 23 | 39,383,559 | `qcmr:2007-12-31:none` 39,190,684, `qcmr:2008-03-31:none` 39,190,684, `qcmr:2008-06-30:none` 39,190,684 |
| `dept=phl_dept_historical_commission` | `ytd_actual` | 23 | 321,743 | `qcmr:2008-03-31:none` 314,628, `qcmr:2008-06-30:none` 314,628 |
| `dept=phl_dept_human_relations_commission` | `adopted` | 23 | 2,156,625 | `qcmr:2006-09-30:none` 2,156,825, `qcmr:2006-12-31:none` 2,156,825, `qcmr:2007-03-31:none` 2,156,825 |
| `dept=phl_dept_human_relations_commission` | `ytd_actual` | 23 | 2,156,825 | `qcmr:2008-03-31:none` 2,174,703, `qcmr:2008-06-30:none` 2,174,703 |
| `dept=phl_dept_human_services` | `ytd_actual` | 23 | 592,460,167 | `qcmr:2008-03-31:none` 590,369,117, `qcmr:2008-06-30:none` 590,369,117 |
| `dept=phl_dept_human_services, line=administration_and_management` | `ytd_actual` | 23 | 13,469,475 | `qcmr:2008-03-31:none` 13,040,567, `qcmr:2008-06-30:none` 13,040,567 |
| `dept=phl_dept_human_services, line=children_and_youth_child_welfare` | `ytd_actual` | 23 | 338,937,774 | `qcmr:2008-03-31:none` 338,229,861, `qcmr:2008-06-30:none` 338,229,861 |
| `dept=phl_dept_human_services, line=community_based_prevention_services` | `ytd_actual` | 23 | 123,168,827 | `qcmr:2007-09-30:none` 117,399,512, `qcmr:2007-12-31:none` 117,399,512, `qcmr:2008-03-31:none` 117,399,512, `qcmr:2008-06-30:none` 117,399,512 |
| `dept=phl_dept_human_services, line=contract_admin_and_program_evaluation` | `ytd_actual` | 23 | 2,781,688 | `qcmr:2007-09-30:none` 2,702,123, `qcmr:2008-03-31:none` 2,702,123, `qcmr:2008-06-30:none` 2,702,123 |
| `dept=phl_dept_human_services, line=juvenile_justice_services` | `ytd_actual` | 23 | 114,102,403 | `qcmr:2007-12-31:none` 118,997,054, `qcmr:2008-03-31:none` 118,997,054, `qcmr:2008-06-30:none` 118,997,054 |
| `dept=phl_dept_l_and_i_board_of_building_standards` | `ytd_actual` | 23 | 108,456 | `qcmr:2008-03-31:none` 91,478, `qcmr:2008-06-30:none` 91,478 |
| `dept=phl_dept_l_and_i_board_of_l_and_i_review` | `ytd_actual` | 23 | 217,085 | `qcmr:2008-03-31:none` 184,230, `qcmr:2008-06-30:none` 184,230 |
| `dept=phl_dept_l_and_i_zoning_board_of_adjustment` | `ytd_actual` | 24 | 444,759 | `qcmr:2008-03-31:none` 398,026, `qcmr:2008-06-30:none` 398,026 |
| `dept=phl_dept_labor_mayors_office_of` | `ytd_actual` | 24 | 586,265 | `qcmr:2007-12-31:none` 547,044, `qcmr:2008-03-31:none` 547,044, `qcmr:2008-06-30:none` 547,044 |
| `dept=phl_dept_law` | `ytd_actual` | 24 | 15,021,011 | `qcmr:2008-03-31:none` 16,191,921, `qcmr:2008-06-30:none` 16,191,921 |
| `dept=phl_dept_licenses_and_inspections` | `ytd_actual` | 24 | 20,604,923 | `qcmr:2007-09-30:none` 20,426,549, `qcmr:2008-03-31:none` 20,426,549, `qcmr:2008-06-30:none` 20,426,549 |
| `dept=phl_dept_licenses_and_inspections_demolition` | `ytd_actual` | 24 | 8,000,000 | `qcmr:2007-12-31:none` 8,049,417, `qcmr:2008-03-31:none` 8,049,417, `qcmr:2008-06-30:none` 8,049,417 |
| `dept=phl_dept_managing_director_legal_services` | `ytd_actual` | 24 | 35,401,003 | `qcmr:2007-09-30:none` 35,403,767, `qcmr:2007-12-31:none` 35,403,767, `qcmr:2008-03-31:none` 35,403,767, `qcmr:2008-06-30:none` 35,403,767 |
| `dept=phl_dept_managing_directors_office` | `ytd_actual` | 24 | 13,873,602 | `qcmr:2007-12-31:none` 13,279,325, `qcmr:2008-03-31:none` 13,279,325, `qcmr:2008-06-30:none` 13,279,325 |
| `dept=phl_dept_mayors_office` | `ytd_actual` | 24 | 5,229,813 | `qcmr:2007-12-31:none` 5,059,120, `qcmr:2008-03-31:none` 5,059,120, `qcmr:2008-06-30:none` 5,059,120 |
| `dept=phl_dept_mayors_office_scholarships` | `ytd_actual` | 24 | 200,000 | `qcmr:2008-03-31:none` 199,855, `qcmr:2008-06-30:none` 199,855 |
| `dept=phl_dept_mural_arts_program` | `ytd_actual` | 24 | 856,748 | `qcmr:2007-09-30:none` 723,787, `qcmr:2008-03-31:none` 723,787, `qcmr:2008-06-30:none` 723,787 |
| `dept=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `ytd_actual` | 24 | 14,229,861 | `qcmr:2008-03-31:none` 14,351,805, `qcmr:2008-06-30:none` 14,351,805 |
| `dept=phl_dept_office_of_homeless_services` | `ytd_actual` | 24 | 33,763,135 | `qcmr:2007-12-31:none` 38,608,597, `qcmr:2008-03-31:none` 38,608,597, `qcmr:2008-06-30:none` 38,608,597 |
| `dept=phl_dept_office_of_housing_and_community_development` | `ytd_actual` | 24 | 5,702,471 | `qcmr:2007-09-30:none` 6,317,287, `qcmr:2007-12-31:none` 6,317,287, `qcmr:2008-03-31:none` 6,317,287, `qcmr:2008-06-30:none` 6,317,287 |
| `dept=phl_dept_office_of_human_resources` | `ytd_actual` | 24 | 4,980,040 | `qcmr:2007-12-31:none` 4,792,508, `qcmr:2008-03-31:none` 4,792,508, `qcmr:2008-06-30:none` 4,792,508 |
| `dept=phl_dept_office_of_innovation_and_technology` | `ytd_actual` | 24 | 14,115,328 | `qcmr:2007-12-31:none` 13,654,014, `qcmr:2008-03-31:none` 13,654,014, `qcmr:2008-06-30:none` 13,654,014 |
| `dept=phl_dept_police` | `ytd_actual` | 24 | 495,894,428 | `qcmr:2008-03-31:none` 493,612,964, `qcmr:2008-06-30:none` 493,612,964 |
| `dept=phl_dept_prisons` | `ytd_actual` | 24 | 205,733,620 | `qcmr:2007-12-31:none` 208,401,291, `qcmr:2008-03-31:none` 208,401,291, `qcmr:2008-06-30:none` 208,401,291 |
| `dept=phl_dept_procurement` | `ytd_actual` | 24 | 5,288,409 | `qcmr:2007-09-30:none` 4,932,821, `qcmr:2007-12-31:none` 4,932,621, `qcmr:2008-03-31:none` 4,932,621, `qcmr:2008-06-30:none` 4,932,621 |
| `dept=phl_dept_public_health` | `ytd_actual` | 24 | 114,352,744 | `qcmr:2007-12-31:none` 112,764,487, `qcmr:2008-03-31:none` 112,764,487, `qcmr:2008-06-30:none` 112,764,487 |
| `dept=phl_dept_public_health, line=administration_and_support_svcs` | `ytd_actual` | 24 | 8,369,698 | `qcmr:2007-09-30:none` 10,474,980, `qcmr:2007-12-31:none` 10,474,980, `qcmr:2008-03-31:none` 10,474,980, `qcmr:2008-06-30:none` 10,474,980 |
| `dept=phl_dept_public_health, line=ambulatory_health_services` | `ytd_actual` | 24 | 44,716,872 | `qcmr:2008-03-31:none` 45,221,229, `qcmr:2008-06-30:none` 45,221,229 |
| `dept=phl_dept_public_health, line=early_childhood_youth_and_womens_health` | `ytd_actual` | 24 | 2,620,844 | `qcmr:2007-09-30:none` 2,746,002, `qcmr:2007-12-31:none` 2,746,002, `qcmr:2008-03-31:none` 2,746,002, `qcmr:2008-06-30:none` 2,746,002 |
| `dept=phl_dept_public_health, line=environmental_protection_services` | `ytd_actual` | 24 | 8,948,905 | `qcmr:2008-03-31:none` 8,662,877, `qcmr:2008-06-30:none` 8,662,877 |
| `dept=phl_dept_public_health, line=infectious_disease_control` | `ytd_actual` | 24 | 5,976,297 | `qcmr:2007-09-30:none` 5,680,932, `qcmr:2007-12-31:none` 5,680,932, `qcmr:2008-03-31:none` 5,680,932, `qcmr:2008-06-30:none` 5,680,932 |
| `dept=phl_dept_public_health, line=medical_examiners_office` | `ytd_actual` | 24 | 3,740,096 | `qcmr:2007-09-30:none` 3,689,461, `qcmr:2007-12-31:none` 3,689,461, `qcmr:2008-03-31:none` 3,689,461, `qcmr:2008-06-30:none` 3,689,461 |
| `dept=phl_dept_public_health, line=phila_nursing_home` | `ytd_actual` | 24 | 39,980,032 | `qcmr:2008-03-31:none` 36,289,006, `qcmr:2008-06-30:none` 36,289,006 |
| `dept=phl_dept_public_property` | `adopted` | 24 | 62,585,080 | `qcmr:2006-09-30:none` 52,585,088, `qcmr:2006-12-31:none` 52,585,088 |
| `dept=phl_dept_public_property` | `ytd_actual` | 24 | 60,124,993 | `qcmr:2008-03-31:none` 64,817,098, `qcmr:2008-06-30:none` 64,817,098 |
| `dept=phl_dept_public_property_septa_subsidy` | `ytd_actual` | 24 | 60,263,000 | `qcmr:2008-03-31:none` 58,040,145, `qcmr:2008-06-30:none` 58,040,145 |
| `dept=phl_dept_public_property_space_rentals` | `ytd_actual` | 24 | 15,329,160 | `qcmr:2007-12-31:none` 15,922,591, `qcmr:2008-03-31:none` 15,922,591, `qcmr:2008-06-30:none` 15,922,591 |
| `dept=phl_dept_public_property_telecommunications` | `ytd_actual` | 24 | 13,663,000 | `qcmr:2008-03-31:none` 21,145,268, `qcmr:2008-06-30:none` 21,145,268 |
| `dept=phl_dept_public_property_utilities` | `ytd_actual` | 24 | 32,633,904 | `qcmr:2007-12-31:none` 32,070,658, `qcmr:2008-03-31:none` 32,070,658, `qcmr:2008-06-30:none` 32,070,658 |
| `dept=phl_dept_records` | `ytd_actual` | 24 | 6,054,853 | `qcmr:2007-09-30:none` 8,017,178, `qcmr:2007-12-31:none` 8,017,178, `qcmr:2008-03-31:none` 8,017,178, `qcmr:2008-06-30:none` 8,017,178 |
| `dept=phl_dept_recreation` | `ytd_actual` | 24 | 37,390,255 | `qcmr:2007-12-31:none` 35,594,137, `qcmr:2008-03-31:none` 35,594,137, `qcmr:2008-06-30:none` 35,594,137 |
| `dept=phl_dept_register_of_wills` | `ytd_actual` | 24 | 3,456,663 | `qcmr:2007-09-30:none` 3,443,391, `qcmr:2008-03-31:none` 3,443,391, `qcmr:2008-06-30:none` 3,443,391 |
| `dept=phl_dept_revenue` | `ytd_actual` | 24 | 17,625,215 | `qcmr:2008-03-31:none` 16,686,793, `qcmr:2008-06-30:none` 16,686,793 |
| `dept=phl_dept_sheriff` | `ytd_actual` | 24 | 14,715,071 | `qcmr:2007-12-31:none` 14,620,519, `qcmr:2008-03-31:none` 14,620,519, `qcmr:2008-06-30:none` 14,620,519 |
| `dept=phl_dept_sinking_fund_commission` | `ytd_actual` | 24 | 191,806,367 | `qcmr:2007-09-30:none` 173,419,509, `qcmr:2008-03-31:none` 173,419,509, `qcmr:2008-06-30:none` 173,419,509 |
| `dept=phl_dept_streets` | `ytd_actual` | 24 | 34,424,770 | `qcmr:2007-09-30:none` 35,310,901, `qcmr:2008-03-31:none` 35,310,901, `qcmr:2008-06-30:none` 35,310,901 |
| `dept=phl_dept_streets_sanitation` | `adopted` | 24 | 95,727,908 | `qcmr:2006-09-30:none` 95,727,906, `qcmr:2006-12-31:none` 95,727,906 |
| `dept=phl_dept_streets_sanitation` | `ytd_actual` | 24 | 94,823,110 | `qcmr:2008-03-31:none` 93,521,244, `qcmr:2008-06-30:none` 93,521,244 |
| `dept=phl_dept_streets, line=engineering_design_and_surveying` | `ytd_actual` | 24 | 5,581,101 | `qcmr:2007-12-31:none` 5,509,319, `qcmr:2008-03-31:none` 5,509,319, `qcmr:2008-06-30:none` 5,509,319 |
| `dept=phl_dept_streets, line=general_support` | `ytd_actual` | 24 | 5,107,091 | `qcmr:2007-09-30:none` 5,058,460, `qcmr:2007-12-31:none` 5,058,460, `qcmr:2008-03-31:none` 5,058,460, `qcmr:2008-06-30:none` 5,058,460 |
| `dept=phl_dept_streets, line=highways` | `ytd_actual` | 24 | 11,355,321 | `qcmr:2007-12-31:none` 11,742,006, `qcmr:2008-03-31:none` 11,742,006, `qcmr:2008-06-30:none` 11,742,006 |
| `dept=phl_dept_streets, line=street_lighting` | `ytd_actual` | 24 | 9,642,349 | `qcmr:2007-09-30:none` 9,879,157, `qcmr:2007-12-31:none` 9,879,157, `qcmr:2008-03-31:none` 9,879,157, `qcmr:2008-06-30:none` 9,879,157 |
| `dept=phl_dept_streets, line=traffic_engineering` | `ytd_actual` | 24 | 2,738,908 | `qcmr:2007-09-30:none` 3,121,959, `qcmr:2007-12-31:none` 3,121,959, `qcmr:2008-03-31:none` 3,121,959, `qcmr:2008-06-30:none` 3,121,959 |
| `dept=phl_finance_indemnities` | `prior_actual` | 24 | 22,984,601 | `qcmr:2006-09-30:none` 22,954,601, `qcmr:2006-12-31:none` 22,954,601, `qcmr:2007-03-31:none` 22,954,601 |
| `dept=phl_finance_indemnities` | `ytd_actual` | 24 | 26,109,368 | `qcmr:2008-03-31:none` 26,632,868, `qcmr:2008-06-30:none` 26,632,868 |
| `dept=phl_group_city_representative_commerce` | `ytd_actual` | 23 | 10,089,042 | `qcmr:2007-09-30:none` 9,757,231, `qcmr:2007-12-31:none` 9,757,231, `qcmr:2008-03-31:none` 9,757,231, `qcmr:2008-06-30:none` 9,757,231 |
| `line=total_general_fund` | `ytd_actual` | 24 | 3,723,912,853 | `qcmr:2008-03-31:none` 3,736,657,342, `qcmr:2008-06-30:none` 3,736,657,342 |

## `qcmr_personal_services` of `qcmr:2007-03-31:none`

Its gate passes, so the release adds its 2,574 rows.

### The cells with no value

| Row | Column | Page |
|---|---|---|
| `metric=class_100, section=phl_dept_l_and_i_zoning_board_of_adjustment` | `projection_vs_target` | 35 |

### The uncertain cells

| Row | Column | Page | Value | Other candidates, in the rule's order |
|---|---|---|---|---|
| `metric=class_100, section=phl_dept_auditing_city_controllers_office` | `actual_fy1` | 24 | 6,780,793 | 6780783 |
| `metric=class_100, section=phl_dept_l_and_i_board_of_l_and_i_review` | `actual_fy1` | 24 | 159,089 | 159069 |
| `metric=class_100, section=phl_dept_board_of_revision_of_taxes` | `ytd_actual` | 24 | 5,656,864 | 5556864 |
| `metric=class_100, section=phl_dept_board_of_revision_of_taxes` | `ytd_variance` | 24 | 32,797 | 32787 |
| `metric=overtime, section=phl_dept_camp_william_penn` | `ytd_variance` | 24 | -90 | -80 |
| `metric=class_100, section=phl_dept_city_council` | `ytd_target` | 25 | 8,656,418 | 8656416, 8658418, 8858418 |
| `metric=class_100, section=phl_dept_city_council` | `ytd_actual` | 25 | 7,668,788 | 7668768, 7666788, 7665788, 7668708, 7666768, 7665768 |
| `metric=overtime, section=phl_dept_city_planning_commission` | `ytd_target` | 25 | 0 | none |
| `metric=class_100, section=phl_group_city_representative_commerce` | `actual_fy1` | 25 | 1,103,496 | 1103498 |
| `metric=class_100, section=phl_dept_civic_center` | `actual_fy1` | 25 | 0 | none |
| `metric=overtime, section=phl_dept_civic_center` | `ytd_variance` | 25 | 0 | none |
| `metric=class_100, section=phl_dept_first_judicial_district` | `actual_fy1` | 26 | 87,149,961 | 87149981 |
| `metric=class_100, section=phl_dept_first_judicial_district` | `ytd_actual` | 26 | 61,981,410 | 61961410, 81981410 |
| `metric=overtime, section=phl_dept_human_services` | `ytd_target` | 28 | 4,693,958 | 4693956 |
| `metric=overtime, section=phl_dept_human_services` | `ytd_variance` | 28 | -1,087,502 | -1067502 |
| `line=riverview_home, metric=overtime, section=phl_dept_human_services` | `ytd_variance` | 28 | 0 | none |
| `metric=class_100, section=phl_dept_managing_directors_office` | `ytd_target` | 29 | 5,946,167 | 5948167 |
| `metric=class_100, section=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `ytd_actual` | 29 | 0 | none |
| `metric=class_100, section=phl_dept_office_of_human_resources` | `ytd_actual` | 30 | 2,888,627 | 2688627 |
| `metric=class_100, section=phl_dept_office_of_human_resources` | `ytd_variance` | 30 | 101,698 | 101696 |
| `metric=overtime, section=phl_dept_public_health` | `ytd_variance` | 31 | -605,748 | -805748, -605749, -805749 |
| `metric=overtime, section=phl_dept_public_health` | `projection_vs_target` | 31 | -827,575 | none |
| `line=ambulatory_health_services, metric=overtime, section=phl_dept_public_health` | `projection` | 31 | 986,047 | 988047, 966047, 888047 |
| `line=ambulatory_health_services, metric=overtime, section=phl_dept_public_health` | `projection_vs_adopted` | 31 | -4,691 | none |
| `line=ambulatory_health_services, metric=overtime, section=phl_dept_public_health` | `projection_vs_target` | 31 | -153,353 | none |
| `line=behavioral_health_and_mental_retardation, metric=overtime, section=phl_dept_public_health` | `projection` | 32 | 0 | none |
| `metric=overtime, section=phl_dept_recreation` | `ytd_variance` | 32 | -17,266 | -17268, -17286, -17288 |
| `metric=overtime, section=phl_dept_recreation` | `projection_vs_target` | 32 | -320,556 | -320558 |
| `line=stadium_complex, metric=class_100, section=phl_dept_recreation` | `projection_vs_adopted` | 33 | 0 | none |
| `line=stadium_complex, metric=overtime, section=phl_dept_recreation` | `projection_vs_target` | 33 | 0 | none |
| `line=all_but_stadium, metric=class_100, section=phl_dept_recreation` | `adopted` | 33 | 30,216,869 | none |
| `line=all_but_stadium, metric=class_100, section=phl_dept_recreation` | `projection_vs_adopted` | 33 | -894,988 | -894986, -694988, -894998, -894888, -894996, -894886 |
| `metric=overtime, section=phl_dept_register_of_wills` | `ytd_variance` | 33 | 0 | none |
| `metric=overtime, section=phl_dept_revenue` | `ytd_target` | 33 | 441,156 | 441158 |
| `metric=overtime, section=phl_dept_revenue` | `ytd_variance` | 33 | -137,877 | -137677 |
| `line=general_support, metric=overtime, section=phl_dept_streets` | `target` | 34 | 55,000 | 55090 |
| `metric=class_100, section=phl_dept_tax_reform_commission` | `actual_fy1` | 34 | 0 | none |
| `metric=class_100, section=phl_dept_tax_reform_commission` | `ytd_actual` | 34 | 0 | none |
| `metric=overtime, section=phl_dept_tax_reform_commission` | `ytd_variance` | 34 | 0 | none |
| `metric=class_100, section=phl_dept_l_and_i_zoning_board_of_adjustment` | `actual_fy1` | 35 | 363,138 | 363136 |

### The sums that failed once the batch had its records

The residual is the printed result of the sum less what its parts give now. No model checked these sums beside the values that they held. `datadesk panel sums` takes one as the City's own only when it reads no cell with a panel record and both blind reads of `gpt-6.3-astra` gave each of its numbers as held, or both of each of the other two models and OCR did.

| Check | Row | Column | Page | Residual | What the check read | What was done |
|---|---|---|---|---|---|---|
| `departments_add_up` | `line=total_general_fund, metric=overtime` | `ytd_variance` | 35 | -149 | none of its 52 numbers | named in the release as `qcmr-personal-services-fy2007-q3-departments-add-up-total-general-fund-overtime-ytd-variance`, since it reads an uncertain cell |
| `projection_vs_target` | `line=general_support, metric=overtime, section=phl_dept_streets` | `projection_vs_target` | 34 | 207,252 | none of its 3 numbers | named in the release as `qcmr-personal-services-fy2007-q3-projection-vs-target-general-support-overtime-phl-dept-streets-projection-vs-target`, since it reads an uncertain cell |
| `ytd_variance` | `line=total_general_fund, metric=class_100` | `ytd_variance` | 35 | -1 | none of its 3 numbers | acknowledged as `qcmr-personal-services-fy2007-q3-ytd-variance-total-general-fund-class-100-ytd-variance` |
| `ytd_variance` | `metric=class_100, section=phl_dept_managing_directors_office` | `ytd_variance` | 29 | -1 | none of its 3 numbers | named in the release as `qcmr-personal-services-fy2007-q3-ytd-variance-class-100-phl-dept-managing-directors-office-ytd-variance`, since it reads an uncertain cell |
| `ytd_variance` | `metric=overtime, section=phl_dept_city_planning_commission` | `ytd_variance` | 25 | 149 | none of its 3 numbers | named in the release as `qcmr-personal-services-fy2007-q3-ytd-variance-overtime-phl-dept-city-planning-commission-ytd-variance`, since it reads an uncertain cell |

### The figures that another report prints otherwise

| Row | Column | Page | Value | Other reports |
|---|---|---|---|---|
| `line=ambulatory_health_services, metric=positions, section=phl_dept_public_health` | `adopted` | 31 | 395 | `qcmr:2006-09-30:none` 404, `qcmr:2006-12-31:none` 395, `qcmr:2007-06-30:none` 395 |
| `line=street_lighting, metric=positions, section=phl_dept_streets` | `adopted` | 34 | 21 | `qcmr:2006-09-30:none` 20, `qcmr:2007-06-30:none` 21 |
| `line=total_general_fund, metric=positions` | `actual_fy1` | 35 | 22,832 | `qcmr:2006-09-30:none` 22,819, `qcmr:2006-12-31:none` 22,832, `qcmr:2007-06-30:none` 22,832, `qcmr:2007-09-30:none` 22,832, `qcmr:2007-12-31:none` 22,832, `qcmr:2008-03-31:none` 22,832, `qcmr:2008-06-30:none` 22,832, `qcmr:2008-09-30:none` 22,832, `qcmr:2008-12-31:none` 22,832, `qcmr:2009-03-31:none` 22,832, `qcmr:2009-06-30:none` 22,832 |
| `line=total_general_fund, metric=positions` | `adopted` | 35 | 23,768 | `qcmr:2006-09-30:none` 23,776, `qcmr:2006-12-31:none` 23,768, `qcmr:2007-06-30:none` 23,768 |
| `metric=positions, section=phl_dept_auditing_city_controllers_office` | `adopted` | 24 | 139 | `qcmr:2006-09-30:none` 135, `qcmr:2006-12-31:none` 139, `qcmr:2007-06-30:none` 139 |
| `metric=positions, section=phl_dept_finance` | `adopted` | 26 | 175 | `qcmr:2006-09-30:none` 177, `qcmr:2006-12-31:none` 175, `qcmr:2007-06-30:none` 175 |
| `metric=positions, section=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `actual_fy1` | 29 | 21 | `qcmr:2006-09-30:none` 0, `qcmr:2007-06-30:none` 21, `qcmr:2007-09-30:none` 21, `qcmr:2007-12-31:none` 21, `qcmr:2008-03-31:none` 21, `qcmr:2008-06-30:none` 21, `qcmr:2008-09-30:none` 21, `qcmr:2009-03-31:none` 21 |
| `metric=positions, section=phl_dept_public_health` | `adopted` | 31 | 748 | `qcmr:2006-09-30:none` 757, `qcmr:2006-12-31:none` 748, `qcmr:2007-06-30:none` 748 |
| `metric=positions, section=phl_dept_streets` | `adopted` | 33 | 648 | `qcmr:2006-09-30:none` 647, `qcmr:2006-12-31:none` 648, `qcmr:2007-06-30:none` 648 |
| `metric=positions, section=phl_dept_streets_sanitation` | `actual_fy1` | 34 | 1,263 | `qcmr:2006-09-30:none` 1,272, `qcmr:2007-06-30:none` 1,263, `qcmr:2007-09-30:none` 1,263, `qcmr:2007-12-31:none` 1,263, `qcmr:2008-03-31:none` 1,263, `qcmr:2008-06-30:none` 1,263, `qcmr:2008-09-30:none` 1,263, `qcmr:2008-12-31:none` 1,263, `qcmr:2009-03-31:none` 1,263, `qcmr:2009-06-30:none` 1,263 |

## `qcmr_personal_services` of `qcmr:2007-06-30:none`

Its gate passes, so the release adds its 2,574 rows.

### The uncertain cells

| Row | Column | Page | Value | Other candidates, in the rule's order |
|---|---|---|---|---|
| `metric=class_100, section=phl_dept_l_and_i_board_of_l_and_i_review` | `ytd_target` | 25 | 190,488 | 100488, 180488, 190438, 190483, 190486, 180438, 180468, 180483, 180486, 180498, 190433, 180433, 180466 |
| `metric=class_100, section=phl_dept_l_and_i_board_of_l_and_i_review` | `ytd_actual` | 25 | 190,488 | 190486 |
| `metric=class_100, section=phl_dept_camp_william_penn` | `ytd_target` | 25 | 175,563 | 175583, 179583 |
| `metric=class_100, section=phl_dept_capital_program_office` | `ytd_target` | 25 | 887,873 | 687873, 887073, 887673, 887973, 687073, 687673, 697873, 697073 |
| `metric=class_100, section=phl_dept_capital_program_office` | `ytd_actual` | 25 | 887,873 | 687873, 887673, 887073, 687673 |
| `metric=class_100, section=phl_dept_capital_program_office` | `ytd_variance` | 25 | 0 | none |
| `metric=class_100, section=phl_dept_capital_program_office` | `target` | 25 | 887,873 | 887573, 587873, 687873, 857873, 867873, 557873 |
| `metric=overtime, section=phl_group_city_representative_commerce` | `ytd_actual` | 26 | 18,729 | 18720, 16728 |
| `metric=overtime, section=phl_group_city_representative_commerce` | `ytd_variance` | 26 | -7,729 | -7728 |
| `metric=class_100, section=phl_dept_city_treasurer` | `ytd_target` | 26 | 663,239 | 653239 |
| `metric=class_100, section=phl_dept_civic_center` | `target` | 26 | 0 | none |
| `metric=overtime, section=phl_dept_civic_center` | `target` | 26 | 0 | none |
| `metric=class_100, section=phl_dept_civil_service_commission` | `ytd_target` | 26 | 137,161 | 137181 |
| `metric=class_100, section=phl_dept_clerk_of_quarter_sessions` | `ytd_actual` | 27 | 4,669,217 | 4869217, 4868217 |
| `metric=overtime, section=phl_dept_district_attorney` | `ytd_target` | 27 | 184,484 | 164484 |
| `metric=overtime, section=phl_dept_district_attorney` | `ytd_variance` | 27 | 84,064 | 84084, 84094 |
| `metric=class_100, section=phl_dept_fairmount_park` | `ytd_target` | 27 | 8,800,858 | 6800858, 8800658, 6800658 |
| `metric=class_100, section=phl_dept_fairmount_park` | `ytd_actual` | 27 | 8,800,858 | 8600858, 6800858, 6600858, 8800658, 8800856, 6800658, 6800856, 8800656, 6800656 |
| `metric=class_100, section=phl_dept_fairmount_park` | `ytd_variance` | 27 | 0 | none |
| `metric=class_100, section=phl_dept_fairmount_park` | `target` | 27 | 8,800,858 | 8800658, 8600658, 8600858, 8800850 |
| `metric=overtime, section=phl_dept_fairmount_park` | `ytd_target` | 27 | 1,432,085 | 1432065, 1432005, 1432086, 1432006 |
| `metric=overtime, section=phl_dept_fairmount_park` | `ytd_variance` | 27 | -145,132 | -146132, -148132 |
| `metric=class_100, section=phl_dept_finance` | `target` | 27 | 9,357,520 | 8357520 |
| `metric=class_100, section=phl_dept_fire` | `ytd_target` | 27 | 169,177,648 | 169177640, 168177640 |
| `metric=class_100, section=phl_dept_first_judicial_district` | `ytd_actual` | 27 | 86,839,061 | 86830061, 86830081, 88830061, 88839061, 88830081 |
| `metric=class_100, section=phl_dept_first_judicial_district` | `target` | 27 | 86,839,061 | 66839061, 86639061, 86539061, 86839081, 88839061, 66639061, 66839081, 86639081, 66539061, 86539081, 88539061, 66639081, 66539081 |
| `metric=overtime, section=phl_dept_first_judicial_district` | `target` | 27 | 302,820 | 302620 |
| `metric=overtime, section=phl_dept_first_judicial_district` | `projection` | 27 | 391,185 | none |
| `line=traffic_court, metric=overtime, section=phl_dept_first_judicial_district` | `target` | 27 | 0 | none |
| `line=common_pleas_court, metric=overtime, section=phl_dept_first_judicial_district` | `ytd_target` | 28 | 267,800 | 287800 |
| `metric=class_100, section=phl_dept_fleet_management` | `ytd_actual` | 28 | 17,166,856 | 17166858, 17166058, 17166056, 17166656, 17166658 |
| `metric=class_100, section=phl_dept_fleet_management` | `target` | 28 | 17,166,856 | 17156856, 17165856 |
| `metric=overtime, section=phl_dept_fleet_management` | `projection_vs_adopted` | 28 | -582,363 | -582383, -562363, -562383 |
| `metric=class_100, section=phl_dept_historical_commission` | `target` | 28 | 294,618 | 294616 |
| `metric=class_100, section=phl_dept_historical_commission` | `projection` | 28 | 294,618 | 294616 |
| `metric=class_100, section=phl_dept_historical_commission` | `projection_vs_target` | 28 | 0 | none |
| `metric=class_100, section=phl_dept_human_relations_commission` | `ytd_target` | 28 | 2,090,420 | 2080420 |
| `metric=class_100, section=phl_dept_human_relations_commission` | `ytd_actual` | 28 | 2,090,420 | 2080420 |
| `line=children_and_youth_child_welfare, metric=class_100, section=phl_dept_human_services` | `ytd_target` | 29 | 56,006,110 | 50000110, 50008110, 50006110, 56000110, 56008110 |
| `metric=overtime, section=phl_dept_licenses_and_inspections` | `ytd_target` | 30 | 964,865 | 964885, 954865, 954885 |
| `metric=overtime, section=phl_dept_licenses_and_inspections` | `ytd_actual` | 30 | 781,772 | 761772 |
| `metric=overtime, section=phl_dept_licenses_and_inspections` | `ytd_variance` | 30 | 183,093 | 163093, 183085 |
| `metric=class_100, section=phl_dept_mayors_office` | `ytd_target` | 30 | 4,320,838 | 4320835, 4320836, 4320638, 4320635, 4320636 |
| `metric=class_100, section=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `ytd_target` | 30 | 0 | none |
| `metric=class_100, section=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `ytd_actual` | 30 | 0 | none |
| `metric=class_100, section=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `target` | 30 | 0 | none |
| `metric=class_100, section=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `projection_vs_adopted` | 31 | 39,433 | 38433 |
| `metric=overtime, section=phl_dept_office_of_homeless_services` | `target` | 31 | 790,265 | 700265, 780265 |
| `metric=overtime, section=phl_dept_office_of_homeless_services` | `projection_vs_target` | 31 | 84,272 | 64272 |
| `metric=class_100, section=phl_dept_office_of_housing_and_community_development` | `target` | 31 | 49,969 | none |
| `metric=overtime, section=phl_dept_office_of_human_resources` | `target` | 31 | 36,136 | 36138 |
| `metric=overtime, section=phl_dept_office_of_human_resources` | `projection_vs_target` | 31 | -68,123 | -66123 |
| `metric=class_100, section=phl_dept_prisons` | `projection_vs_adopted` | 31 | -6,790,168 | -6780168, -6760168, -6790188, -6780188, -6790165, -6780165, -6790185, -9790188, -6780185, -9780188, -9780186 |
| `metric=overtime, section=phl_dept_prisons` | `projection_vs_adopted` | 31 | -9,849,753 | -9649753, -9840753, -9640753 |
| `metric=class_100, section=phl_dept_procurement` | `ytd_target` | 32 | 2,898,075 | none |
| `metric=class_100, section=phl_dept_records` | `ytd_target` | 33 | 3,667,831 | 3867831, 3867631, 3867031 |
| `metric=class_100, section=phl_dept_revenue` | `ytd_actual` | 34 | 12,822,937 | 12622937 |
| `metric=class_100, section=phl_dept_streets` | `target` | 34 | 20,007,949 | 20007849 |
| `line=street_lighting, metric=overtime, section=phl_dept_streets` | `projection_vs_target` | 35 | -44,885 | -44685, -44883, -44683, -44865, -44665, -44863, -44663 |
| `metric=class_100, section=phl_dept_tax_reform_commission` | `ytd_target` | 35 | 0 | none |
| `metric=class_100, section=phl_dept_l_and_i_zoning_board_of_adjustment` | `ytd_target` | 36 | 396,718 | 386718, 396713, 396719, 386710, 386716, 386719 |
| `metric=class_100, section=phl_dept_l_and_i_zoning_board_of_adjustment` | `ytd_actual` | 36 | 396,718 | 396716 |
| `metric=class_100, section=phl_dept_l_and_i_zoning_board_of_adjustment` | `ytd_variance` | 36 | 0 | none |
| `metric=class_100, section=phl_dept_l_and_i_zoning_board_of_adjustment` | `target` | 36 | 396,718 | 398718, 386718 |

### The sums that failed once the batch had its records

The residual is the printed result of the sum less what its parts give now. No model checked these sums beside the values that they held. `datadesk panel sums` takes one as the City's own only when it reads no cell with a panel record and both blind reads of `gpt-6.3-astra` gave each of its numbers as held, or both of each of the other two models and OCR did.

| Check | Row | Column | Page | Residual | What the check read | What was done |
|---|---|---|---|---|---|---|
| `projection_vs_target` | `line=general_support, metric=overtime, section=phl_dept_streets` | `projection_vs_target` | 35 | 210,826 | none of its 3 numbers | acknowledged as `qcmr-personal-services-fy2007-q4-projection-vs-target-general-support-overtime-phl-dept-streets-projection-vs-target` |

### The figures that another report prints otherwise

| Row | Column | Page | Value | Other reports |
|---|---|---|---|---|
| `line=administration_and_management, metric=class_100, section=phl_dept_human_services` | `ytd_actual` | 29 | 9,407,653 | `qcmr:2007-09-30:none` 8,899,065, `qcmr:2008-03-31:none` 8,899,065, `qcmr:2008-06-30:none` 8,899,065, `qcmr:2008-09-30:none` 8,899,065, `qcmr:2008-12-31:none` 8,899,065, `qcmr:2009-03-31:none` 8,899,065, `qcmr:2009-06-30:none` 8,899,065, `qcmr:2009-09-30:none` 8,899,065, `qcmr:2009-12-31:none` 8,899,065, `qcmr:2010-03-31:none` 8,899,065, `qcmr:2010-06-30:none` 8,899,065 |
| `line=administration_and_management, metric=overtime, section=phl_dept_human_services` | `ytd_actual` | 29 | 427,255 | `qcmr:2007-09-30:none` 453,363, `qcmr:2007-12-31:none` 453,363, `qcmr:2008-03-31:none` 453,363, `qcmr:2008-06-30:none` 453,363, `qcmr:2008-09-30:none` 453,363, `qcmr:2008-12-31:none` 453,363, `qcmr:2009-03-31:none` 453,363, `qcmr:2009-06-30:none` 453,363, `qcmr:2009-09-30:none` 453,363, `qcmr:2009-12-31:none` 453,363, `qcmr:2010-03-31:none` 453,363, `qcmr:2010-06-30:none` 453,363 |
| `line=administration_and_support_svcs, metric=class_100, section=phl_dept_public_health` | `ytd_actual` | 32 | 6,026,361 | `qcmr:2007-09-30:none` 6,174,842, `qcmr:2007-12-31:none` 6,174,842, `qcmr:2008-03-31:none` 6,174,842, `qcmr:2008-06-30:none` 6,174,842, `qcmr:2008-09-30:none` 6,174,842, `qcmr:2008-12-31:none` 6,174,842, `qcmr:2009-03-31:none` 6,174,842, `qcmr:2009-06-30:none` 6,174,842, `qcmr:2009-09-30:none` 6,174,842, `qcmr:2009-12-31:none` 6,174,842, `qcmr:2010-03-31:none` 6,174,842, `qcmr:2010-06-30:none` 6,174,842 |
| `line=administration_and_support_svcs, metric=overtime, section=phl_dept_public_health` | `ytd_actual` | 32 | 568,363 | `qcmr:2007-09-30:none` 585,671, `qcmr:2008-03-31:none` 585,671, `qcmr:2008-06-30:none` 585,671, `qcmr:2008-09-30:none` 585,671, `qcmr:2008-12-31:none` 585,671, `qcmr:2009-03-31:none` 585,671, `qcmr:2009-06-30:none` 585,671, `qcmr:2009-09-30:none` 585,671, `qcmr:2009-12-31:none` 585,671, `qcmr:2010-03-31:none` 585,671, `qcmr:2010-06-30:none` 585,671 |
| `line=ambulatory_health_services, metric=class_100, section=phl_dept_public_health` | `ytd_actual` | 32 | 22,125,807 | `qcmr:2007-12-31:none` 20,477,836, `qcmr:2008-03-31:none` 20,477,836, `qcmr:2008-06-30:none` 20,477,836, `qcmr:2008-09-30:none` 20,477,836, `qcmr:2008-12-31:none` 20,477,836, `qcmr:2009-03-31:none` 20,477,836, `qcmr:2009-06-30:none` 20,477,836, `qcmr:2009-09-30:none` 20,477,836, `qcmr:2009-12-31:none` 20,477,836, `qcmr:2010-03-31:none` 20,477,836, `qcmr:2010-06-30:none` 20,477,836 |
| `line=ambulatory_health_services, metric=overtime, section=phl_dept_public_health` | `ytd_actual` | 32 | 983,690 | `qcmr:2007-09-30:none` 1,016,884, `qcmr:2007-12-31:none` 1,016,884, `qcmr:2008-03-31:none` 1,016,884, `qcmr:2008-06-30:none` 1,016,884, `qcmr:2008-09-30:none` 1,016,884, `qcmr:2008-12-31:none` 1,016,884, `qcmr:2009-03-31:none` 1,016,884, `qcmr:2009-06-30:none` 1,016,884, `qcmr:2009-09-30:none` 1,016,884, `qcmr:2009-12-31:none` 1,016,884, `qcmr:2010-03-31:none` 1,016,884, `qcmr:2010-06-30:none` 1,016,884 |
| `line=ambulatory_health_services, metric=positions, section=phl_dept_public_health` | `adopted` | 32 | 395 | `qcmr:2006-09-30:none` 404, `qcmr:2006-12-31:none` 395, `qcmr:2007-03-31:none` 395 |
| `line=children_and_youth_child_welfare, metric=class_100, section=phl_dept_human_services` | `ytd_actual` | 29 | 56,006,110 | `qcmr:2007-09-30:none` 56,778,160, `qcmr:2007-12-31:none` 56,778,160, `qcmr:2008-03-31:none` 56,778,160, `qcmr:2008-06-30:none` 56,778,160, `qcmr:2008-09-30:none` 56,778,160, `qcmr:2008-12-31:none` 56,778,160, `qcmr:2009-03-31:none` 56,778,160, `qcmr:2009-06-30:none` 56,778,160, `qcmr:2009-09-30:none` 56,778,160, `qcmr:2009-12-31:none` 56,778,160, `qcmr:2010-03-31:none` 56,778,160, `qcmr:2010-06-30:none` 56,778,160 |
| `line=children_and_youth_child_welfare, metric=overtime, section=phl_dept_human_services` | `ytd_actual` | 29 | 3,567,864 | `qcmr:2007-09-30:none` 3,753,830, `qcmr:2007-12-31:none` 3,753,830, `qcmr:2008-03-31:none` 3,753,830, `qcmr:2008-06-30:none` 3,753,830, `qcmr:2008-09-30:none` 3,753,830, `qcmr:2008-12-31:none` 3,753,830, `qcmr:2009-03-31:none` 3,753,830, `qcmr:2009-06-30:none` 3,753,830, `qcmr:2009-09-30:none` 3,753,830, `qcmr:2009-12-31:none` 3,753,830, `qcmr:2010-03-31:none` 3,753,830, `qcmr:2010-06-30:none` 3,753,830 |
| `line=common_pleas_court, metric=class_100, section=phl_dept_first_judicial_district` | `ytd_actual` | 28 | 62,243,873 | `qcmr:2007-09-30:none` 64,197,873, `qcmr:2007-12-31:none` 64,197,873, `qcmr:2008-03-31:none` 64,197,873, `qcmr:2008-06-30:none` 64,197,873, `qcmr:2008-09-30:none` 64,197,873, `qcmr:2008-12-31:none` 64,197,873, `qcmr:2009-03-31:none` 64,197,873, `qcmr:2009-06-30:none` 64,197,873, `qcmr:2009-09-30:none` 64,197,873, `qcmr:2009-12-31:none` 64,197,873, `qcmr:2010-03-31:none` 64,197,873, `qcmr:2010-06-30:none` 64,197,873 |
| `line=common_pleas_court, metric=overtime, section=phl_dept_first_judicial_district` | `ytd_actual` | 28 | 356,854 | `qcmr:2007-12-31:none` 357,860, `qcmr:2008-03-31:none` 357,860, `qcmr:2008-06-30:none` 357,860, `qcmr:2008-09-30:none` 357,860, `qcmr:2008-12-31:none` 357,860, `qcmr:2009-03-31:none` 357,860, `qcmr:2009-06-30:none` 357,860, `qcmr:2009-09-30:none` 357,860, `qcmr:2009-12-31:none` 357,860, `qcmr:2010-03-31:none` 357,860, `qcmr:2010-06-30:none` 357,860 |
| `line=community_based_prevention_services, metric=class_100, section=phl_dept_human_services` | `ytd_actual` | 29 | 4,803,325 | `qcmr:2007-09-30:none` 4,801,803, `qcmr:2008-03-31:none` 4,801,803, `qcmr:2008-06-30:none` 4,801,803, `qcmr:2008-09-30:none` 4,801,803, `qcmr:2008-12-31:none` 4,801,803, `qcmr:2009-03-31:none` 4,801,803, `qcmr:2009-06-30:none` 4,801,803, `qcmr:2009-09-30:none` 4,801,803, `qcmr:2009-12-31:none` 4,801,803, `qcmr:2010-03-31:none` 4,801,803, `qcmr:2010-06-30:none` 4,801,803 |
| `line=community_based_prevention_services, metric=overtime, section=phl_dept_human_services` | `ytd_actual` | 29 | 374,286 | `qcmr:2007-12-31:none` 395,209, `qcmr:2008-03-31:none` 395,209, `qcmr:2008-06-30:none` 395,209, `qcmr:2008-09-30:none` 395,209, `qcmr:2008-12-31:none` 395,209, `qcmr:2009-03-31:none` 395,209, `qcmr:2009-06-30:none` 395,209, `qcmr:2009-09-30:none` 395,209, `qcmr:2009-12-31:none` 395,209, `qcmr:2010-03-31:none` 395,209, `qcmr:2010-06-30:none` 395,209 |
| `line=contract_admin_and_program_evaluation, metric=class_100, section=phl_dept_human_services` | `ytd_actual` | 29 | 2,719,668 | `qcmr:2007-09-30:none` 2,645,400, `qcmr:2007-12-31:none` 2,645,400, `qcmr:2008-03-31:none` 2,645,400, `qcmr:2008-06-30:none` 2,645,400, `qcmr:2008-09-30:none` 2,645,400, `qcmr:2008-12-31:none` 2,645,400, `qcmr:2009-03-31:none` 2,645,400, `qcmr:2009-06-30:none` 2,645,400 |
| `line=contract_admin_and_program_evaluation, metric=overtime, section=phl_dept_human_services` | `ytd_actual` | 29 | 67,075 | `qcmr:2007-09-30:none` 73,988, `qcmr:2008-03-31:none` 73,988, `qcmr:2008-06-30:none` 73,988, `qcmr:2008-09-30:none` 73,988, `qcmr:2008-12-31:none` 73,988, `qcmr:2009-03-31:none` 73,988, `qcmr:2009-06-30:none` 73,988 |
| `line=early_childhood_youth_and_womens_health, metric=class_100, section=phl_dept_public_health` | `ytd_actual` | 32 | 1,860,251 | `qcmr:2007-12-31:none` 1,973,308, `qcmr:2008-03-31:none` 1,973,308, `qcmr:2008-06-30:none` 1,973,308, `qcmr:2008-09-30:none` 1,973,308, `qcmr:2008-12-31:none` 1,973,308, `qcmr:2009-03-31:none` 1,973,308, `qcmr:2009-06-30:none` 1,973,308, `qcmr:2009-09-30:none` 1,973,308, `qcmr:2009-12-31:none` 1,973,308, `qcmr:2010-03-31:none` 1,973,308, `qcmr:2010-06-30:none` 1,973,308 |
| `line=early_childhood_youth_and_womens_health, metric=overtime, section=phl_dept_public_health` | `ytd_actual` | 32 | 99,079 | `qcmr:2007-09-30:none` 168,606, `qcmr:2007-12-31:none` 168,606, `qcmr:2008-03-31:none` 168,606, `qcmr:2008-06-30:none` 168,606, `qcmr:2008-09-30:none` 168,606, `qcmr:2008-12-31:none` 168,606, `qcmr:2009-03-31:none` 168,606, `qcmr:2009-06-30:none` 168,606, `qcmr:2009-09-30:none` 168,606, `qcmr:2009-12-31:none` 168,606, `qcmr:2010-03-31:none` 168,606, `qcmr:2010-06-30:none` 168,606 |
| `line=engineering_design_and_surveying, metric=class_100, section=phl_dept_streets` | `ytd_actual` | 34 | 5,400,612 | `qcmr:2007-09-30:none` 5,351,637, `qcmr:2007-12-31:none` 5,351,637, `qcmr:2008-03-31:none` 5,351,637, `qcmr:2008-06-30:none` 5,351,637, `qcmr:2008-09-30:none` 5,351,637, `qcmr:2008-12-31:none` 5,351,637, `qcmr:2009-03-31:none` 5,351,637, `qcmr:2009-06-30:none` 5,351,637, `qcmr:2009-09-30:none` 5,351,637, `qcmr:2009-12-31:none` 5,351,637, `qcmr:2010-03-31:none` 5,351,637, `qcmr:2010-06-30:none` 5,351,637 |
| `line=environmental_protection_services, metric=class_100, section=phl_dept_public_health` | `ytd_actual` | 32 | 5,501,393 | `qcmr:2007-09-30:none` 5,229,789, `qcmr:2007-12-31:none` 5,229,789, `qcmr:2008-03-31:none` 5,229,789, `qcmr:2008-06-30:none` 5,229,789, `qcmr:2008-09-30:none` 5,229,789, `qcmr:2008-12-31:none` 5,229,789, `qcmr:2009-03-31:none` 5,229,789, `qcmr:2009-06-30:none` 5,229,789, `qcmr:2009-09-30:none` 5,229,789, `qcmr:2009-12-31:none` 5,229,789, `qcmr:2010-03-31:none` 5,229,789, `qcmr:2010-06-30:none` 5,229,789 |
| `line=environmental_protection_services, metric=overtime, section=phl_dept_public_health` | `ytd_actual` | 32 | 320,886 | `qcmr:2007-09-30:none` 339,792, `qcmr:2007-12-31:none` 339,792, `qcmr:2008-03-31:none` 339,792, `qcmr:2008-06-30:none` 339,792, `qcmr:2008-09-30:none` 339,792, `qcmr:2008-12-31:none` 339,792, `qcmr:2009-03-31:none` 339,792, `qcmr:2009-06-30:none` 339,792, `qcmr:2009-09-30:none` 339,792, `qcmr:2009-12-31:none` 339,792, `qcmr:2010-03-31:none` 339,792, `qcmr:2010-06-30:none` 339,792 |
| `line=general_support, metric=class_100, section=phl_dept_streets` | `ytd_actual` | 35 | 3,992,621 | `qcmr:2007-09-30:none` 4,139,103, `qcmr:2007-12-31:none` 4,139,103, `qcmr:2008-03-31:none` 4,139,103, `qcmr:2008-06-30:none` 4,139,103, `qcmr:2008-09-30:none` 4,139,103, `qcmr:2008-12-31:none` 4,139,103, `qcmr:2009-03-31:none` 4,139,103, `qcmr:2009-06-30:none` 4,139,103, `qcmr:2009-09-30:none` 4,139,103, `qcmr:2009-12-31:none` 4,139,103, `qcmr:2010-03-31:none` 4,139,103, `qcmr:2010-06-30:none` 4,139,103 |
| `line=highways, metric=class_100, section=phl_dept_streets` | `ytd_actual` | 35 | 7,772,202 | `qcmr:2007-09-30:none` 7,652,469, `qcmr:2007-12-31:none` 7,652,469, `qcmr:2008-03-31:none` 7,652,469, `qcmr:2008-06-30:none` 7,652,469, `qcmr:2008-09-30:none` 7,652,469, `qcmr:2008-12-31:none` 7,652,469, `qcmr:2009-03-31:none` 7,652,469, `qcmr:2009-06-30:none` 7,652,469, `qcmr:2009-09-30:none` 7,652,469, `qcmr:2009-12-31:none` 7,652,469, `qcmr:2010-03-31:none` 7,652,469, `qcmr:2010-06-30:none` 7,652,469 |
| `line=highways, metric=overtime, section=phl_dept_streets` | `ytd_actual` | 35 | 2,212,231 | `qcmr:2007-12-31:none` 728,224, `qcmr:2008-03-31:none` 728,224, `qcmr:2008-06-30:none` 728,224, `qcmr:2008-09-30:none` 728,224, `qcmr:2008-12-31:none` 728,224, `qcmr:2009-03-31:none` 728,224, `qcmr:2009-06-30:none` 728,224, `qcmr:2009-09-30:none` 728,224, `qcmr:2009-12-31:none` 728,224, `qcmr:2010-03-31:none` 728,224, `qcmr:2010-06-30:none` 728,224 |
| `line=infectious_disease_control, metric=class_100, section=phl_dept_public_health` | `ytd_actual` | 33 | 2,834,637 | `qcmr:2007-09-30:none` 2,841,583, `qcmr:2007-12-31:none` 2,841,583, `qcmr:2008-03-31:none` 2,841,583, `qcmr:2008-06-30:none` 2,841,583, `qcmr:2008-09-30:none` 2,841,583, `qcmr:2008-12-31:none` 2,841,583, `qcmr:2009-03-31:none` 2,841,583, `qcmr:2009-06-30:none` 2,841,583, `qcmr:2009-09-30:none` 2,841,583, `qcmr:2009-12-31:none` 2,841,583, `qcmr:2010-03-31:none` 2,841,583, `qcmr:2010-06-30:none` 2,841,583 |
| `line=infectious_disease_control, metric=overtime, section=phl_dept_public_health` | `ytd_actual` | 33 | 258,022 | `qcmr:2007-09-30:none` 280,837, `qcmr:2007-12-31:none` 280,837, `qcmr:2008-03-31:none` 280,837, `qcmr:2008-06-30:none` 280,837, `qcmr:2008-09-30:none` 280,837, `qcmr:2008-12-31:none` 280,837, `qcmr:2009-03-31:none` 280,837, `qcmr:2009-06-30:none` 280,837, `qcmr:2009-09-30:none` 280,837, `qcmr:2009-12-31:none` 280,837, `qcmr:2010-03-31:none` 280,837, `qcmr:2010-06-30:none` 280,837 |
| `line=juvenile_justice_services, metric=class_100, section=phl_dept_human_services` | `ytd_actual` | 29 | 17,529,029 | `qcmr:2007-09-30:none` 17,437,236, `qcmr:2008-03-31:none` 17,437,236, `qcmr:2008-06-30:none` 17,437,236, `qcmr:2008-09-30:none` 17,437,236, `qcmr:2008-12-31:none` 17,437,236, `qcmr:2009-03-31:none` 17,437,236, `qcmr:2009-06-30:none` 17,437,236, `qcmr:2009-09-30:none` 17,437,236, `qcmr:2009-12-31:none` 17,437,236, `qcmr:2010-03-31:none` 17,437,236, `qcmr:2010-06-30:none` 17,437,236 |
| `line=juvenile_justice_services, metric=overtime, section=phl_dept_human_services` | `ytd_actual` | 29 | 3,486,081 | `qcmr:2007-09-30:none` 3,633,275, `qcmr:2007-12-31:none` 3,633,275, `qcmr:2008-03-31:none` 3,633,275, `qcmr:2008-06-30:none` 3,633,275, `qcmr:2008-09-30:none` 3,633,275, `qcmr:2008-12-31:none` 3,633,275, `qcmr:2009-03-31:none` 3,633,275, `qcmr:2009-06-30:none` 3,633,275, `qcmr:2009-09-30:none` 3,633,275, `qcmr:2009-12-31:none` 3,633,275, `qcmr:2010-03-31:none` 3,633,275, `qcmr:2010-06-30:none` 3,633,275 |
| `line=medical_examiners_office, metric=class_100, section=phl_dept_public_health` | `ytd_actual` | 33 | 3,022,295 | `qcmr:2007-09-30:none` 3,045,395, `qcmr:2008-03-31:none` 3,045,395, `qcmr:2008-06-30:none` 3,045,395, `qcmr:2008-09-30:none` 3,045,395, `qcmr:2008-12-31:none` 3,045,395, `qcmr:2009-03-31:none` 3,045,395, `qcmr:2009-06-30:none` 3,045,395, `qcmr:2009-09-30:none` 3,045,395, `qcmr:2009-12-31:none` 3,045,395, `qcmr:2010-03-31:none` 3,045,395, `qcmr:2010-06-30:none` 3,045,395 |
| `line=medical_examiners_office, metric=overtime, section=phl_dept_public_health` | `ytd_actual` | 33 | 474,681 | `qcmr:2007-09-30:none` 488,999, `qcmr:2008-03-31:none` 488,999, `qcmr:2008-06-30:none` 488,999, `qcmr:2008-09-30:none` 488,999, `qcmr:2008-12-31:none` 488,999, `qcmr:2009-03-31:none` 488,999, `qcmr:2009-06-30:none` 488,999, `qcmr:2009-09-30:none` 488,999, `qcmr:2009-12-31:none` 488,999, `qcmr:2010-03-31:none` 488,999, `qcmr:2010-06-30:none` 488,999 |
| `line=municipal_court, metric=class_100, section=phl_dept_first_judicial_district` | `ytd_actual` | 28 | 7,502,101 | `qcmr:2007-09-30:none` 7,510,649, `qcmr:2007-12-31:none` 7,510,649, `qcmr:2008-03-31:none` 7,510,649, `qcmr:2008-06-30:none` 7,510,649, `qcmr:2008-09-30:none` 7,510,649, `qcmr:2008-12-31:none` 7,510,649, `qcmr:2009-03-31:none` 7,510,649, `qcmr:2009-06-30:none` 7,510,649, `qcmr:2009-09-30:none` 7,510,649, `qcmr:2009-12-31:none` 7,510,649, `qcmr:2010-03-31:none` 7,510,649, `qcmr:2010-06-30:none` 7,510,649 |
| `line=office_of_court_administrator, metric=class_100, section=phl_dept_first_judicial_district` | `ytd_actual` | 28 | 12,585,696 | `qcmr:2007-09-30:none` 12,852,171, `qcmr:2007-12-31:none` 12,852,171, `qcmr:2008-03-31:none` 12,852,171, `qcmr:2008-06-30:none` 12,852,171, `qcmr:2008-09-30:none` 12,852,171, `qcmr:2008-12-31:none` 12,852,171, `qcmr:2009-03-31:none` 12,852,171, `qcmr:2009-06-30:none` 12,852,171, `qcmr:2009-09-30:none` 12,852,171, `qcmr:2009-12-31:none` 12,852,171, `qcmr:2010-03-31:none` 12,852,171, `qcmr:2010-06-30:none` 12,852,171 |
| `line=phila_nursing_home, metric=class_100, section=phl_dept_public_health` | `ytd_actual` | 32 | 190,851 | `qcmr:2007-09-30:none` 157,491, `qcmr:2007-12-31:none` 157,491, `qcmr:2008-03-31:none` 157,491, `qcmr:2008-06-30:none` 157,491, `qcmr:2008-09-30:none` 157,491, `qcmr:2008-12-31:none` 157,491, `qcmr:2009-03-31:none` 157,491, `qcmr:2009-06-30:none` 157,491, `qcmr:2009-09-30:none` 157,491, `qcmr:2009-12-31:none` 157,491, `qcmr:2010-03-31:none` 157,491, `qcmr:2010-06-30:none` 157,491 |
| `line=phila_nursing_home, metric=overtime, section=phl_dept_public_health` | `ytd_actual` | 32 | 289 | `qcmr:2007-09-30:none` 460, `qcmr:2007-12-31:none` 460, `qcmr:2008-03-31:none` 460, `qcmr:2008-06-30:none` 460, `qcmr:2008-09-30:none` 460, `qcmr:2008-12-31:none` 460, `qcmr:2009-03-31:none` 460, `qcmr:2009-06-30:none` 460, `qcmr:2009-09-30:none` 460, `qcmr:2009-12-31:none` 460, `qcmr:2010-03-31:none` 460, `qcmr:2010-06-30:none` 460 |
| `line=street_lighting, metric=class_100, section=phl_dept_streets` | `ytd_actual` | 35 | 679,068 | `qcmr:2007-09-30:none` 600,014, `qcmr:2007-12-31:none` 600,014, `qcmr:2008-03-31:none` 600,014, `qcmr:2008-06-30:none` 600,014, `qcmr:2008-09-30:none` 600,014, `qcmr:2008-12-31:none` 600,014, `qcmr:2009-03-31:none` 600,014, `qcmr:2009-06-30:none` 600,014, `qcmr:2009-09-30:none` 600,014, `qcmr:2009-12-31:none` 600,014, `qcmr:2010-03-31:none` 600,014, `qcmr:2010-06-30:none` 600,014 |
| `line=street_lighting, metric=overtime, section=phl_dept_streets` | `ytd_actual` | 35 | 149,885 | `qcmr:2007-09-30:none` 54,712, `qcmr:2007-12-31:none` 54,712, `qcmr:2008-03-31:none` 54,712, `qcmr:2008-06-30:none` 54,712, `qcmr:2008-09-30:none` 54,712, `qcmr:2008-12-31:none` 54,712, `qcmr:2009-03-31:none` 54,712, `qcmr:2009-06-30:none` 54,712, `qcmr:2009-09-30:none` 54,712, `qcmr:2009-12-31:none` 54,712, `qcmr:2010-03-31:none` 54,712, `qcmr:2010-06-30:none` 54,712 |
| `line=street_lighting, metric=positions, section=phl_dept_streets` | `adopted` | 35 | 21 | `qcmr:2006-09-30:none` 20, `qcmr:2007-03-31:none` 21 |
| `line=total_general_fund, metric=class_100` | `ytd_actual` | 36 | 1,328,535,320 | `qcmr:2007-09-30:none` 1,327,588,620, `qcmr:2008-03-31:none` 1,327,588,620, `qcmr:2008-06-30:none` 1,327,588,620, `qcmr:2008-09-30:none` 1,327,588,620, `qcmr:2008-12-31:none` 1,327,588,620, `qcmr:2009-03-31:none` 1,327,588,620, `qcmr:2009-06-30:none` 1,327,588,620, `qcmr:2009-09-30:none` 1,327,588,620, `qcmr:2009-12-31:none` 1,327,588,620, `qcmr:2010-03-31:none` 1,327,588,620, `qcmr:2010-06-30:none` 1,327,588,620 |
| `line=total_general_fund, metric=overtime` | `ytd_actual` | 36 | 152,006,547 | `qcmr:2007-12-31:none` 149,371,996, `qcmr:2008-03-31:none` 149,371,996, `qcmr:2008-06-30:none` 149,371,996, `qcmr:2008-09-30:none` 149,371,996, `qcmr:2008-12-31:none` 149,371,996, `qcmr:2009-03-31:none` 149,371,996, `qcmr:2009-06-30:none` 149,371,996, `qcmr:2009-09-30:none` 149,371,996, `qcmr:2009-12-31:none` 149,371,996, `qcmr:2010-03-31:none` 149,371,996, `qcmr:2010-06-30:none` 149,371,996 |
| `line=total_general_fund, metric=positions` | `actual_fy1` | 36 | 22,832 | `qcmr:2006-09-30:none` 22,819, `qcmr:2006-12-31:none` 22,832, `qcmr:2007-03-31:none` 22,832, `qcmr:2007-09-30:none` 22,832, `qcmr:2007-12-31:none` 22,832, `qcmr:2008-03-31:none` 22,832, `qcmr:2008-06-30:none` 22,832, `qcmr:2008-09-30:none` 22,832, `qcmr:2008-12-31:none` 22,832, `qcmr:2009-03-31:none` 22,832, `qcmr:2009-06-30:none` 22,832 |
| `line=total_general_fund, metric=positions` | `adopted` | 36 | 23,768 | `qcmr:2006-09-30:none` 23,776, `qcmr:2006-12-31:none` 23,768, `qcmr:2007-03-31:none` 23,768 |
| `line=traffic_court, metric=class_100, section=phl_dept_first_judicial_district` | `ytd_actual` | 27 | 4,507,391 | `qcmr:2007-12-31:none` 4,265,777, `qcmr:2008-03-31:none` 4,265,777, `qcmr:2008-06-30:none` 4,265,777, `qcmr:2008-09-30:none` 4,265,777, `qcmr:2008-12-31:none` 4,265,777, `qcmr:2009-03-31:none` 4,265,777, `qcmr:2009-06-30:none` 4,265,777, `qcmr:2009-09-30:none` 4,265,777, `qcmr:2009-12-31:none` 4,265,777, `qcmr:2010-03-31:none` 4,265,777, `qcmr:2010-06-30:none` 4,265,777 |
| `line=traffic_engineering, metric=class_100, section=phl_dept_streets` | `ytd_actual` | 35 | 2,163,446 | `qcmr:2008-03-31:none` 2,620,818, `qcmr:2008-06-30:none` 2,620,818, `qcmr:2008-09-30:none` 2,620,818, `qcmr:2008-12-31:none` 2,620,818, `qcmr:2009-03-31:none` 2,620,818, `qcmr:2009-06-30:none` 2,620,818, `qcmr:2009-09-30:none` 2,620,818, `qcmr:2009-12-31:none` 2,620,818, `qcmr:2010-03-31:none` 2,620,818, `qcmr:2010-06-30:none` 2,620,818 |
| `line=traffic_engineering, metric=overtime, section=phl_dept_streets` | `ytd_actual` | 35 | 392,301 | `qcmr:2007-09-30:none` 188,800, `qcmr:2007-12-31:none` 188,800, `qcmr:2008-03-31:none` 188,800, `qcmr:2008-06-30:none` 188,800, `qcmr:2008-09-30:none` 188,800, `qcmr:2008-12-31:none` 188,800, `qcmr:2009-03-31:none` 188,800, `qcmr:2009-06-30:none` 188,800, `qcmr:2009-09-30:none` 188,800, `qcmr:2009-12-31:none` 188,800, `qcmr:2010-03-31:none` 188,800, `qcmr:2010-06-30:none` 188,800 |
| `metric=class_100, section=phl_dept_atwater_kent_museum` | `ytd_actual` | 25 | 264,000 | `qcmr:2007-09-30:none` 250,997, `qcmr:2007-12-31:none` 250,997, `qcmr:2008-03-31:none` 250,997, `qcmr:2008-06-30:none` 250,997, `qcmr:2008-09-30:none` 250,997, `qcmr:2008-12-31:none` 250,997, `qcmr:2009-03-31:none` 250,997, `qcmr:2009-06-30:none` 250,997, `qcmr:2009-09-30:none` 250,997, `qcmr:2009-12-31:none` 250,997, `qcmr:2010-03-31:none` 250,997, `qcmr:2010-06-30:none` 250,997 |
| `metric=class_100, section=phl_dept_auditing_city_controllers_office` | `ytd_actual` | 25 | 7,311,898 | `qcmr:2007-09-30:none` 7,039,481, `qcmr:2007-12-31:none` 7,039,481, `qcmr:2008-03-31:none` 7,039,481, `qcmr:2008-06-30:none` 7,039,481, `qcmr:2008-09-30:none` 7,039,481, `qcmr:2008-12-31:none` 7,039,481, `qcmr:2009-03-31:none` 7,039,481, `qcmr:2009-06-30:none` 7,039,481, `qcmr:2009-09-30:none` 7,039,481, `qcmr:2009-12-31:none` 7,039,481, `qcmr:2010-03-31:none` 7,039,481, `qcmr:2010-06-30:none` 7,039,481 |
| `metric=class_100, section=phl_dept_board_of_revision_of_taxes` | `ytd_actual` | 25 | 7,785,852 | `qcmr:2007-09-30:none` 7,772,791, `qcmr:2007-12-31:none` 7,772,791, `qcmr:2008-03-31:none` 7,772,791, `qcmr:2008-06-30:none` 7,772,791, `qcmr:2008-09-30:none` 7,772,791, `qcmr:2008-12-31:none` 7,772,791, `qcmr:2009-03-31:none` 7,772,791, `qcmr:2009-06-30:none` 7,772,791, `qcmr:2009-09-30:none` 7,772,791, `qcmr:2009-12-31:none` 7,772,791, `qcmr:2010-03-31:none` 7,772,791, `qcmr:2010-06-30:none` 7,772,791 |
| `metric=class_100, section=phl_dept_camp_william_penn` | `ytd_actual` | 25 | 175,563 | `qcmr:2007-09-30:none` 164,382, `qcmr:2008-03-31:none` 164,382, `qcmr:2008-06-30:none` 164,382, `qcmr:2008-09-30:none` 164,382, `qcmr:2008-12-31:none` 164,382, `qcmr:2009-03-31:none` 164,382, `qcmr:2009-06-30:none` 164,382, `qcmr:2009-09-30:none` 164,382, `qcmr:2009-12-31:none` 164,382, `qcmr:2010-03-31:none` 164,382, `qcmr:2010-06-30:none` 164,382 |
| `metric=class_100, section=phl_dept_capital_program_office` | `ytd_actual` | 25 | 887,873 | `qcmr:2007-09-30:none` 753,799, `qcmr:2007-12-31:none` 753,799, `qcmr:2008-03-31:none` 753,799, `qcmr:2008-06-30:none` 753,799, `qcmr:2008-09-30:none` 753,799, `qcmr:2008-12-31:none` 753,799, `qcmr:2009-03-31:none` 753,799, `qcmr:2009-06-30:none` 753,799, `qcmr:2009-09-30:none` 753,799, `qcmr:2009-12-31:none` 753,799, `qcmr:2010-03-31:none` 753,799, `qcmr:2010-06-30:none` 753,799 |
| `metric=class_100, section=phl_dept_city_commissioners_election_board` | `ytd_actual` | 26 | 5,059,337 | `qcmr:2008-03-31:none` 4,858,835, `qcmr:2008-06-30:none` 4,858,835, `qcmr:2008-09-30:none` 4,858,835, `qcmr:2008-12-31:none` 4,858,835, `qcmr:2009-03-31:none` 4,858,835, `qcmr:2009-06-30:none` 4,858,835, `qcmr:2009-09-30:none` 4,858,835, `qcmr:2009-12-31:none` 4,858,835, `qcmr:2010-03-31:none` 4,858,835, `qcmr:2010-06-30:none` 4,858,835 |
| `metric=class_100, section=phl_dept_city_council` | `ytd_actual` | 26 | 11,541,891 | `qcmr:2007-09-30:none` 10,591,117, `qcmr:2007-12-31:none` 10,591,117, `qcmr:2008-03-31:none` 10,591,117, `qcmr:2008-06-30:none` 10,591,117, `qcmr:2008-09-30:none` 10,591,117, `qcmr:2008-12-31:none` 10,591,117, `qcmr:2009-03-31:none` 10,591,117, `qcmr:2009-06-30:none` 10,591,117, `qcmr:2009-09-30:none` 10,591,117, `qcmr:2009-12-31:none` 10,591,117, `qcmr:2010-03-31:none` 10,591,117, `qcmr:2010-06-30:none` 10,591,117 |
| `metric=class_100, section=phl_dept_city_planning_commission` | `ytd_actual` | 26 | 3,144,620 | `qcmr:2007-09-30:none` 3,042,704, `qcmr:2007-12-31:none` 3,042,704, `qcmr:2008-03-31:none` 3,042,704, `qcmr:2008-06-30:none` 3,042,704, `qcmr:2008-09-30:none` 3,042,704, `qcmr:2008-12-31:none` 3,042,704, `qcmr:2009-03-31:none` 3,042,704, `qcmr:2009-06-30:none` 3,042,704, `qcmr:2009-09-30:none` 3,042,704, `qcmr:2009-12-31:none` 3,042,704, `qcmr:2010-03-31:none` 3,042,704, `qcmr:2010-06-30:none` 3,042,704 |
| `metric=class_100, section=phl_dept_city_treasurer` | `ytd_actual` | 26 | 663,239 | `qcmr:2007-12-31:none` 555,419, `qcmr:2008-03-31:none` 555,419, `qcmr:2008-06-30:none` 555,419, `qcmr:2008-09-30:none` 555,419, `qcmr:2008-12-31:none` 555,419, `qcmr:2009-03-31:none` 555,419, `qcmr:2009-06-30:none` 555,419, `qcmr:2009-09-30:none` 555,419, `qcmr:2009-12-31:none` 555,419, `qcmr:2010-03-31:none` 555,419, `qcmr:2010-06-30:none` 555,419 |
| `metric=class_100, section=phl_dept_civil_service_commission` | `ytd_actual` | 26 | 137,161 | `qcmr:2007-09-30:none` 119,559, `qcmr:2007-12-31:none` 119,559, `qcmr:2008-03-31:none` 119,559, `qcmr:2008-06-30:none` 119,559, `qcmr:2008-09-30:none` 119,559, `qcmr:2008-12-31:none` 119,559, `qcmr:2009-03-31:none` 119,559, `qcmr:2009-06-30:none` 119,559, `qcmr:2009-09-30:none` 119,559, `qcmr:2009-12-31:none` 119,559, `qcmr:2010-03-31:none` 119,559, `qcmr:2010-06-30:none` 119,559 |
| `metric=class_100, section=phl_dept_clerk_of_quarter_sessions` | `ytd_actual` | 27 | 4,669,217 | `qcmr:2007-12-31:none` 4,642,061, `qcmr:2008-03-31:none` 4,642,061, `qcmr:2008-06-30:none` 4,642,061, `qcmr:2008-09-30:none` 4,642,061, `qcmr:2008-12-31:none` 4,642,061, `qcmr:2009-03-31:none` 4,642,061, `qcmr:2009-06-30:none` 4,642,061, `qcmr:2009-09-30:none` 4,642,061, `qcmr:2009-12-31:none` 4,642,061, `qcmr:2010-03-31:none` 4,642,061, `qcmr:2010-06-30:none` 4,642,061 |
| `metric=class_100, section=phl_dept_district_attorney` | `ytd_actual` | 27 | 27,764,122 | `qcmr:2007-09-30:none` 27,643,334, `qcmr:2007-12-31:none` 27,643,334, `qcmr:2008-03-31:none` 27,643,334, `qcmr:2008-06-30:none` 27,643,334, `qcmr:2008-09-30:none` 27,643,334, `qcmr:2008-12-31:none` 27,643,334, `qcmr:2009-03-31:none` 27,643,334, `qcmr:2009-06-30:none` 27,643,334, `qcmr:2009-09-30:none` 27,643,334, `qcmr:2009-12-31:none` 27,643,334, `qcmr:2010-03-31:none` 27,643,334, `qcmr:2010-06-30:none` 27,643,334 |
| `metric=class_100, section=phl_dept_fairmount_park` | `ytd_actual` | 27 | 8,800,858 | `qcmr:2007-09-30:none` 8,641,840, `qcmr:2008-03-31:none` 8,641,840, `qcmr:2008-06-30:none` 8,641,840, `qcmr:2008-09-30:none` 8,641,840, `qcmr:2008-12-31:none` 8,641,840, `qcmr:2009-03-31:none` 8,641,840, `qcmr:2009-06-30:none` 8,641,840, `qcmr:2009-09-30:none` 8,641,840, `qcmr:2009-12-31:none` 8,641,840, `qcmr:2010-03-31:none` 8,641,840, `qcmr:2010-06-30:none` 8,641,840 |
| `metric=class_100, section=phl_dept_finance` | `ytd_actual` | 27 | 9,357,520 | `qcmr:2007-09-30:none` 9,455,980, `qcmr:2008-03-31:none` 9,455,980, `qcmr:2008-06-30:none` 9,455,980, `qcmr:2008-09-30:none` 9,455,980, `qcmr:2008-12-31:none` 9,455,980, `qcmr:2009-03-31:none` 9,455,980, `qcmr:2009-06-30:none` 9,455,980, `qcmr:2009-09-30:none` 9,455,980, `qcmr:2009-12-31:none` 9,455,980, `qcmr:2010-03-31:none` 9,455,980, `qcmr:2010-06-30:none` 9,455,980 |
| `metric=class_100, section=phl_dept_fire` | `ytd_actual` | 27 | 169,177,648 | `qcmr:2007-09-30:none` 175,768,344, `qcmr:2008-03-31:none` 175,768,344, `qcmr:2008-06-30:none` 175,768,344, `qcmr:2008-09-30:none` 175,768,344, `qcmr:2008-12-31:none` 175,768,344, `qcmr:2009-03-31:none` 175,768,344, `qcmr:2009-06-30:none` 175,768,344, `qcmr:2009-09-30:none` 175,768,344, `qcmr:2009-12-31:none` 175,768,344, `qcmr:2010-03-31:none` 175,768,344, `qcmr:2010-06-30:none` 175,768,344 |
| `metric=class_100, section=phl_dept_first_judicial_district` | `ytd_actual` | 27 | 86,839,061 | `qcmr:2007-09-30:none` 88,826,470, `qcmr:2008-03-31:none` 88,826,470, `qcmr:2008-06-30:none` 88,826,470, `qcmr:2008-09-30:none` 88,826,470, `qcmr:2008-12-31:none` 88,826,470, `qcmr:2009-03-31:none` 88,826,470, `qcmr:2009-06-30:none` 88,826,470, `qcmr:2009-09-30:none` 88,826,470, `qcmr:2009-12-31:none` 88,826,470, `qcmr:2010-03-31:none` 88,826,470, `qcmr:2010-06-30:none` 88,826,470 |
| `metric=class_100, section=phl_dept_fleet_management` | `ytd_actual` | 28 | 17,166,856 | `qcmr:2007-09-30:none` 17,158,282, `qcmr:2008-03-31:none` 17,158,282, `qcmr:2008-06-30:none` 17,158,282, `qcmr:2008-09-30:none` 17,158,282, `qcmr:2008-12-31:none` 17,158,282, `qcmr:2009-03-31:none` 17,158,282, `qcmr:2009-06-30:none` 17,158,282, `qcmr:2009-09-30:none` 17,158,282, `qcmr:2009-12-31:none` 17,158,282, `qcmr:2010-03-31:none` 17,158,282, `qcmr:2010-06-30:none` 17,158,282 |
| `metric=class_100, section=phl_dept_free_library` | `ytd_actual` | 28 | 34,099,714 | `qcmr:2007-12-31:none` 33,995,130, `qcmr:2008-03-31:none` 33,995,130, `qcmr:2008-06-30:none` 33,995,130, `qcmr:2008-09-30:none` 33,995,130, `qcmr:2008-12-31:none` 33,995,130, `qcmr:2009-03-31:none` 33,995,130, `qcmr:2009-06-30:none` 33,995,130, `qcmr:2009-09-30:none` 33,995,130, `qcmr:2009-12-31:none` 33,995,130, `qcmr:2010-03-31:none` 33,995,130, `qcmr:2010-06-30:none` 33,995,130 |
| `metric=class_100, section=phl_dept_historical_commission` | `ytd_actual` | 28 | 294,618 | `qcmr:2007-09-30:none` 290,833, `qcmr:2007-12-31:none` 290,833, `qcmr:2008-03-31:none` 290,833, `qcmr:2008-06-30:none` 290,833, `qcmr:2008-09-30:none` 290,833, `qcmr:2008-12-31:none` 290,833, `qcmr:2009-03-31:none` 290,833, `qcmr:2009-06-30:none` 290,833, `qcmr:2009-09-30:none` 290,833, `qcmr:2009-12-31:none` 290,833, `qcmr:2010-03-31:none` 290,833, `qcmr:2010-06-30:none` 290,833 |
| `metric=class_100, section=phl_dept_human_relations_commission` | `ytd_actual` | 28 | 2,090,420 | `qcmr:2007-09-30:none` 2,111,219, `qcmr:2007-12-31:none` 2,111,219, `qcmr:2008-03-31:none` 2,111,219, `qcmr:2008-06-30:none` 2,111,219, `qcmr:2008-09-30:none` 2,111,219, `qcmr:2008-12-31:none` 2,111,219, `qcmr:2009-03-31:none` 2,111,219, `qcmr:2009-06-30:none` 2,111,219, `qcmr:2009-09-30:none` 2,111,219, `qcmr:2009-12-31:none` 2,111,219, `qcmr:2010-03-31:none` 2,111,219, `qcmr:2010-06-30:none` 2,111,219 |
| `metric=class_100, section=phl_dept_human_services` | `ytd_actual` | 29 | 90,465,785 | `qcmr:2007-09-30:none` 90,561,664, `qcmr:2008-03-31:none` 90,561,664, `qcmr:2008-06-30:none` 90,561,664, `qcmr:2008-09-30:none` 90,561,664, `qcmr:2008-12-31:none` 90,561,664, `qcmr:2009-03-31:none` 90,561,664, `qcmr:2009-06-30:none` 90,561,664, `qcmr:2009-09-30:none` 90,561,664, `qcmr:2009-12-31:none` 90,561,664, `qcmr:2010-03-31:none` 90,561,664, `qcmr:2010-06-30:none` 90,561,664 |
| `metric=class_100, section=phl_dept_l_and_i_board_of_building_standards` | `ytd_actual` | 25 | 108,397 | `qcmr:2007-09-30:none` 91,419, `qcmr:2007-12-31:none` 91,419, `qcmr:2008-03-31:none` 91,419, `qcmr:2008-06-30:none` 91,419, `qcmr:2008-09-30:none` 91,419, `qcmr:2008-12-31:none` 91,419, `qcmr:2009-03-31:none` 91,419, `qcmr:2009-06-30:none` 91,419, `qcmr:2009-09-30:none` 91,419, `qcmr:2009-12-31:none` 91,419, `qcmr:2010-03-31:none` 91,419, `qcmr:2010-06-30:none` 91,419 |
| `metric=class_100, section=phl_dept_l_and_i_board_of_l_and_i_review` | `ytd_actual` | 25 | 190,488 | `qcmr:2007-09-30:none` 179,400, `qcmr:2007-12-31:none` 179,400, `qcmr:2008-03-31:none` 179,400, `qcmr:2008-06-30:none` 179,400, `qcmr:2008-09-30:none` 179,400, `qcmr:2008-12-31:none` 179,400, `qcmr:2009-03-31:none` 179,400, `qcmr:2009-06-30:none` 179,400, `qcmr:2009-09-30:none` 179,400, `qcmr:2009-12-31:none` 179,400, `qcmr:2010-03-31:none` 179,400, `qcmr:2010-06-30:none` 179,400 |
| `metric=class_100, section=phl_dept_l_and_i_zoning_board_of_adjustment` | `ytd_actual` | 36 | 396,718 | `qcmr:2007-09-30:none` 350,156, `qcmr:2008-03-31:none` 350,156, `qcmr:2008-06-30:none` 350,156, `qcmr:2008-09-30:none` 350,156, `qcmr:2008-12-31:none` 350,156, `qcmr:2009-03-31:none` 350,156, `qcmr:2009-06-30:none` 350,156, `qcmr:2009-09-30:none` 350,156, `qcmr:2009-12-31:none` 350,156, `qcmr:2010-03-31:none` 350,156, `qcmr:2010-06-30:none` 350,156 |
| `metric=class_100, section=phl_dept_labor_mayors_office_of` | `ytd_actual` | 30 | 513,351 | `qcmr:2007-09-30:none` 495,014, `qcmr:2007-12-31:none` 495,014, `qcmr:2008-03-31:none` 495,014, `qcmr:2008-06-30:none` 495,014, `qcmr:2008-09-30:none` 495,014, `qcmr:2008-12-31:none` 495,014, `qcmr:2009-03-31:none` 495,014, `qcmr:2009-06-30:none` 495,014, `qcmr:2009-09-30:none` 495,014, `qcmr:2009-12-31:none` 495,014, `qcmr:2010-03-31:none` 495,014, `qcmr:2010-06-30:none` 495,014 |
| `metric=class_100, section=phl_dept_law` | `ytd_actual` | 30 | 10,391,393 | `qcmr:2007-09-30:none` 10,091,089, `qcmr:2007-12-31:none` 10,091,089, `qcmr:2008-03-31:none` 10,091,089, `qcmr:2008-06-30:none` 10,091,089, `qcmr:2008-09-30:none` 10,091,089, `qcmr:2008-12-31:none` 10,091,089, `qcmr:2009-03-31:none` 10,091,089, `qcmr:2009-06-30:none` 10,091,089, `qcmr:2009-09-30:none` 10,091,089, `qcmr:2009-12-31:none` 10,091,089, `qcmr:2010-03-31:none` 10,091,089, `qcmr:2010-06-30:none` 10,091,089 |
| `metric=class_100, section=phl_dept_licenses_and_inspections` | `ytd_actual` | 30 | 16,658,569 | `qcmr:2007-09-30:none` 16,511,531, `qcmr:2008-03-31:none` 16,511,531, `qcmr:2008-06-30:none` 16,511,531, `qcmr:2008-09-30:none` 16,511,531, `qcmr:2008-12-31:none` 16,511,531, `qcmr:2009-03-31:none` 16,511,531, `qcmr:2009-06-30:none` 16,511,531, `qcmr:2009-09-30:none` 16,511,531, `qcmr:2009-12-31:none` 16,511,531, `qcmr:2010-03-31:none` 16,511,531, `qcmr:2010-06-30:none` 16,511,531 |
| `metric=class_100, section=phl_dept_managing_directors_office` | `ytd_actual` | 30 | 7,928,222 | `qcmr:2007-09-30:none` 8,117,286, `qcmr:2008-03-31:none` 8,117,286, `qcmr:2008-06-30:none` 8,117,286, `qcmr:2008-09-30:none` 8,117,286, `qcmr:2008-12-31:none` 8,117,286, `qcmr:2009-03-31:none` 8,117,286, `qcmr:2009-06-30:none` 8,117,286, `qcmr:2009-09-30:none` 8,117,286, `qcmr:2009-12-31:none` 8,117,286, `qcmr:2010-03-31:none` 8,117,286, `qcmr:2010-06-30:none` 8,117,286 |
| `metric=class_100, section=phl_dept_mayors_office` | `ytd_actual` | 30 | 4,320,838 | `qcmr:2007-09-30:none` 4,277,032, `qcmr:2007-12-31:none` 4,277,032, `qcmr:2008-03-31:none` 4,277,032, `qcmr:2008-06-30:none` 4,277,032, `qcmr:2008-09-30:none` 4,277,032, `qcmr:2008-12-31:none` 4,277,032, `qcmr:2009-03-31:none` 4,277,032, `qcmr:2009-06-30:none` 4,277,032, `qcmr:2009-09-30:none` 4,277,032, `qcmr:2009-12-31:none` 4,277,032, `qcmr:2010-03-31:none` 4,277,032, `qcmr:2010-06-30:none` 4,277,032 |
| `metric=class_100, section=phl_dept_mural_arts_program` | `ytd_actual` | 31 | 584,253 | `qcmr:2007-09-30:none` 453,526, `qcmr:2007-12-31:none` 453,526, `qcmr:2008-03-31:none` 453,526, `qcmr:2008-06-30:none` 453,526, `qcmr:2008-09-30:none` 453,526, `qcmr:2008-12-31:none` 453,526, `qcmr:2009-03-31:none` 453,526, `qcmr:2009-06-30:none` 453,526, `qcmr:2009-09-30:none` 453,526, `qcmr:2009-12-31:none` 453,526, `qcmr:2010-03-31:none` 453,526, `qcmr:2010-06-30:none` 453,526 |
| `metric=class_100, section=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `ytd_actual` | 31 | 2,306,469 | `qcmr:2007-09-30:none` 2,222,971, `qcmr:2007-12-31:none` 2,222,971, `qcmr:2008-03-31:none` 2,222,971, `qcmr:2008-06-30:none` 2,222,971, `qcmr:2008-09-30:none` 2,222,971, `qcmr:2008-12-31:none` 2,222,971, `qcmr:2009-03-31:none` 2,222,971, `qcmr:2009-06-30:none` 2,222,971, `qcmr:2009-09-30:none` 2,222,971, `qcmr:2009-12-31:none` 2,222,971, `qcmr:2010-03-31:none` 2,222,971, `qcmr:2010-06-30:none` 2,222,971 |
| `metric=class_100, section=phl_dept_office_of_homeless_services` | `ytd_actual` | 31 | 6,851,267 | `qcmr:2008-03-31:none` 6,828,986, `qcmr:2008-06-30:none` 6,828,986, `qcmr:2008-09-30:none` 6,828,986, `qcmr:2008-12-31:none` 6,828,986, `qcmr:2009-03-31:none` 6,828,986, `qcmr:2009-06-30:none` 6,828,986, `qcmr:2009-09-30:none` 6,828,986, `qcmr:2009-12-31:none` 6,828,986, `qcmr:2010-03-31:none` 6,828,986, `qcmr:2010-06-30:none` 6,828,986 |
| `metric=class_100, section=phl_dept_office_of_housing_and_community_development` | `ytd_actual` | 31 | 49,969 | `qcmr:2007-09-30:none` 46,341, `qcmr:2007-12-31:none` 46,341, `qcmr:2008-03-31:none` 46,341, `qcmr:2008-06-30:none` 46,341, `qcmr:2008-09-30:none` 46,341, `qcmr:2008-12-31:none` 46,341, `qcmr:2009-03-31:none` 46,341, `qcmr:2009-06-30:none` 46,341, `qcmr:2009-09-30:none` 46,341, `qcmr:2009-12-31:none` 46,341, `qcmr:2010-03-31:none` 46,341, `qcmr:2010-06-30:none` 46,341 |
| `metric=class_100, section=phl_dept_office_of_human_resources` | `ytd_actual` | 31 | 4,041,901 | `qcmr:2008-03-31:none` 3,956,530, `qcmr:2008-06-30:none` 3,956,530, `qcmr:2008-09-30:none` 3,956,530, `qcmr:2008-12-31:none` 3,956,530, `qcmr:2009-03-31:none` 3,956,530, `qcmr:2009-06-30:none` 3,956,530, `qcmr:2009-09-30:none` 3,956,530, `qcmr:2009-12-31:none` 3,956,530, `qcmr:2010-03-31:none` 3,956,530, `qcmr:2010-06-30:none` 3,956,530 |
| `metric=class_100, section=phl_dept_office_of_innovation_and_technology` | `ytd_actual` | 30 | 7,132,223 | `qcmr:2007-09-30:none` 6,699,907, `qcmr:2007-12-31:none` 6,699,907, `qcmr:2008-03-31:none` 6,699,907, `qcmr:2008-06-30:none` 6,699,907, `qcmr:2008-09-30:none` 6,699,907, `qcmr:2008-12-31:none` 6,699,907, `qcmr:2009-03-31:none` 6,699,907, `qcmr:2009-06-30:none` 6,699,907, `qcmr:2009-09-30:none` 6,699,907, `qcmr:2009-12-31:none` 6,699,907, `qcmr:2010-03-31:none` 6,699,907, `qcmr:2010-06-30:none` 6,699,907 |
| `metric=class_100, section=phl_dept_police` | `ytd_actual` | 31 | 480,464,085 | `qcmr:2007-09-30:none` 478,231,611, `qcmr:2007-12-31:none` 478,231,611, `qcmr:2008-03-31:none` 478,231,611, `qcmr:2008-06-30:none` 478,231,611, `qcmr:2008-09-30:none` 478,231,611, `qcmr:2008-12-31:none` 478,231,611, `qcmr:2009-03-31:none` 478,231,611, `qcmr:2009-06-30:none` 478,231,611, `qcmr:2009-09-30:none` 478,231,611, `qcmr:2009-12-31:none` 478,231,611, `qcmr:2010-03-31:none` 478,231,611, `qcmr:2010-06-30:none` 478,231,611 |
| `metric=class_100, section=phl_dept_prisons` | `ytd_actual` | 31 | 113,506,728 | `qcmr:2007-09-30:none` 115,246,659, `qcmr:2007-12-31:none` 115,246,659, `qcmr:2008-03-31:none` 115,246,659, `qcmr:2008-06-30:none` 115,246,659, `qcmr:2008-09-30:none` 115,246,659, `qcmr:2008-12-31:none` 115,246,659, `qcmr:2009-03-31:none` 115,246,659, `qcmr:2009-06-30:none` 115,246,659, `qcmr:2009-09-30:none` 115,246,659, `qcmr:2009-12-31:none` 115,246,659, `qcmr:2010-03-31:none` 115,246,659, `qcmr:2010-06-30:none` 115,246,659 |
| `metric=class_100, section=phl_dept_procurement` | `ytd_actual` | 32 | 2,898,075 | `qcmr:2007-09-30:none` 2,488,146, `qcmr:2008-03-31:none` 2,488,146, `qcmr:2008-06-30:none` 2,488,146, `qcmr:2008-09-30:none` 2,488,146, `qcmr:2008-12-31:none` 2,488,146, `qcmr:2009-03-31:none` 2,488,146, `qcmr:2009-06-30:none` 2,488,146, `qcmr:2009-09-30:none` 2,488,146, `qcmr:2009-12-31:none` 2,488,146, `qcmr:2010-03-31:none` 2,488,146, `qcmr:2010-06-30:none` 2,488,146 |
| `metric=class_100, section=phl_dept_public_health` | `ytd_actual` | 32 | 41,561,595 | `qcmr:2007-09-30:none` 39,900,244, `qcmr:2007-12-31:none` 39,900,244, `qcmr:2008-03-31:none` 39,900,244, `qcmr:2008-06-30:none` 39,900,244, `qcmr:2008-09-30:none` 39,900,244, `qcmr:2008-12-31:none` 39,900,244, `qcmr:2009-03-31:none` 39,900,244, `qcmr:2009-06-30:none` 39,900,244, `qcmr:2009-09-30:none` 39,900,244, `qcmr:2009-12-31:none` 39,900,244, `qcmr:2010-03-31:none` 39,900,244, `qcmr:2010-06-30:none` 39,900,244 |
| `metric=class_100, section=phl_dept_public_property` | `ytd_actual` | 33 | 9,389,699 | `qcmr:2007-09-30:none` 9,032,956, `qcmr:2008-03-31:none` 9,032,956, `qcmr:2008-06-30:none` 9,032,956, `qcmr:2008-09-30:none` 9,032,956, `qcmr:2008-12-31:none` 9,032,956, `qcmr:2009-03-31:none` 9,032,956, `qcmr:2009-06-30:none` 9,032,956, `qcmr:2009-09-30:none` 9,032,956, `qcmr:2009-12-31:none` 9,032,956, `qcmr:2010-03-31:none` 9,032,956, `qcmr:2010-06-30:none` 9,032,956 |
| `metric=class_100, section=phl_dept_records` | `ytd_actual` | 33 | 3,667,831 | `qcmr:2007-09-30:none` 3,550,181, `qcmr:2007-12-31:none` 3,550,181, `qcmr:2008-03-31:none` 3,550,181, `qcmr:2008-06-30:none` 3,550,181, `qcmr:2008-09-30:none` 3,550,181, `qcmr:2008-12-31:none` 3,550,181, `qcmr:2009-03-31:none` 3,550,181, `qcmr:2009-06-30:none` 3,550,181, `qcmr:2009-09-30:none` 3,550,181, `qcmr:2009-12-31:none` 3,550,181, `qcmr:2010-03-31:none` 3,550,181, `qcmr:2010-06-30:none` 3,550,181 |
| `metric=class_100, section=phl_dept_recreation` | `ytd_actual` | 33 | 31,111,857 | `qcmr:2007-09-30:none` 29,330,231, `qcmr:2007-12-31:none` 29,330,231, `qcmr:2008-03-31:none` 29,330,231, `qcmr:2008-06-30:none` 29,330,231, `qcmr:2008-09-30:none` 29,330,231, `qcmr:2008-12-31:none` 29,330,231, `qcmr:2009-03-31:none` 29,330,231, `qcmr:2009-06-30:none` 29,330,231, `qcmr:2009-09-30:none` 29,330,231, `qcmr:2009-12-31:none` 29,330,231, `qcmr:2010-03-31:none` 29,330,231, `qcmr:2010-06-30:none` 29,330,231 |
| `metric=class_100, section=phl_dept_register_of_wills` | `ytd_actual` | 34 | 3,319,726 | `qcmr:2007-09-30:none` 3,315,520, `qcmr:2007-12-31:none` 3,315,520, `qcmr:2008-03-31:none` 3,315,520, `qcmr:2008-06-30:none` 3,315,520, `qcmr:2008-09-30:none` 3,315,520, `qcmr:2008-12-31:none` 3,315,520, `qcmr:2009-03-31:none` 3,315,520, `qcmr:2009-06-30:none` 3,315,520, `qcmr:2009-09-30:none` 3,315,520, `qcmr:2009-12-31:none` 3,315,520, `qcmr:2010-03-31:none` 3,315,520, `qcmr:2010-06-30:none` 3,315,520 |
| `metric=class_100, section=phl_dept_revenue` | `ytd_actual` | 34 | 12,822,937 | `qcmr:2007-12-31:none` 12,073,257, `qcmr:2008-03-31:none` 12,073,257, `qcmr:2008-06-30:none` 12,073,257, `qcmr:2008-09-30:none` 12,073,257, `qcmr:2008-12-31:none` 12,073,257, `qcmr:2009-03-31:none` 12,073,257, `qcmr:2009-06-30:none` 12,073,257, `qcmr:2009-09-30:none` 12,073,257, `qcmr:2009-12-31:none` 12,073,257, `qcmr:2010-03-31:none` 12,073,257, `qcmr:2010-06-30:none` 12,073,257 |
| `metric=class_100, section=phl_dept_sheriff` | `ytd_actual` | 34 | 13,939,700 | `qcmr:2007-09-30:none` 13,856,672, `qcmr:2008-03-31:none` 13,856,672, `qcmr:2008-06-30:none` 13,856,672, `qcmr:2008-09-30:none` 13,856,672, `qcmr:2008-12-31:none` 13,856,672, `qcmr:2009-03-31:none` 13,856,672, `qcmr:2009-06-30:none` 13,856,672, `qcmr:2009-09-30:none` 13,856,672, `qcmr:2009-12-31:none` 13,856,672, `qcmr:2010-03-31:none` 13,856,672, `qcmr:2010-06-30:none` 13,856,672 |
| `metric=class_100, section=phl_dept_streets` | `ytd_actual` | 34 | 20,007,949 | `qcmr:2007-12-31:none` 20,364,041, `qcmr:2008-03-31:none` 20,364,041, `qcmr:2008-06-30:none` 20,364,041, `qcmr:2008-09-30:none` 20,364,041, `qcmr:2008-12-31:none` 20,364,041, `qcmr:2009-03-31:none` 20,364,041, `qcmr:2009-06-30:none` 20,364,041, `qcmr:2009-09-30:none` 20,364,041, `qcmr:2009-12-31:none` 20,364,041, `qcmr:2010-03-31:none` 20,364,041, `qcmr:2010-06-30:none` 20,364,041 |
| `metric=class_100, section=phl_dept_streets_sanitation` | `ytd_actual` | 35 | 45,176,872 | `qcmr:2007-12-31:none` 44,468,301, `qcmr:2008-03-31:none` 44,468,301, `qcmr:2008-06-30:none` 44,468,301, `qcmr:2008-09-30:none` 44,468,301, `qcmr:2008-12-31:none` 44,468,301, `qcmr:2009-03-31:none` 44,468,301, `qcmr:2009-06-30:none` 44,468,301, `qcmr:2009-09-30:none` 44,468,301, `qcmr:2009-12-31:none` 44,468,301, `qcmr:2010-03-31:none` 44,468,301, `qcmr:2010-06-30:none` 44,468,301 |
| `metric=class_100, section=phl_group_city_representative_commerce` | `ytd_actual` | 26 | 1,496,955 | `qcmr:2007-09-30:none` 1,165,372, `qcmr:2007-12-31:none` 1,165,372, `qcmr:2008-03-31:none` 1,165,372, `qcmr:2008-06-30:none` 1,165,372 |
| `metric=overtime, section=phl_dept_city_commissioners_election_board` | `ytd_actual` | 26 | 1,086,965 | `qcmr:2008-03-31:none` 1,062,483, `qcmr:2008-06-30:none` 1,062,483, `qcmr:2008-09-30:none` 1,062,483, `qcmr:2008-12-31:none` 1,062,483, `qcmr:2009-03-31:none` 1,062,483, `qcmr:2009-06-30:none` 1,062,483, `qcmr:2009-09-30:none` 1,062,483, `qcmr:2009-12-31:none` 1,062,483, `qcmr:2010-03-31:none` 1,062,483, `qcmr:2010-06-30:none` 1,062,483 |
| `metric=overtime, section=phl_dept_district_attorney` | `ytd_actual` | 27 | 100,420 | `qcmr:2007-09-30:none` 75,652, `qcmr:2007-12-31:none` 75,652, `qcmr:2008-03-31:none` 75,652, `qcmr:2008-06-30:none` 75,652, `qcmr:2008-09-30:none` 75,652, `qcmr:2008-12-31:none` 75,652, `qcmr:2009-03-31:none` 75,652, `qcmr:2009-06-30:none` 75,652, `qcmr:2009-09-30:none` 75,652, `qcmr:2009-12-31:none` 75,652, `qcmr:2010-03-31:none` 75,652, `qcmr:2010-06-30:none` 75,652 |
| `metric=overtime, section=phl_dept_fairmount_park` | `ytd_actual` | 27 | 1,577,217 | `qcmr:2007-09-30:none` 1,545,224, `qcmr:2007-12-31:none` 1,545,224, `qcmr:2008-03-31:none` 1,545,224, `qcmr:2008-06-30:none` 1,545,224, `qcmr:2008-09-30:none` 1,545,224, `qcmr:2008-12-31:none` 1,545,224, `qcmr:2009-03-31:none` 1,545,224, `qcmr:2009-06-30:none` 1,545,224, `qcmr:2009-09-30:none` 1,545,224, `qcmr:2009-12-31:none` 1,545,224, `qcmr:2010-03-31:none` 1,545,224, `qcmr:2010-06-30:none` 1,545,224 |
| `metric=overtime, section=phl_dept_finance` | `ytd_actual` | 27 | 16,639 | `qcmr:2007-09-30:none` 16,457, `qcmr:2007-12-31:none` 16,457, `qcmr:2008-03-31:none` 16,457, `qcmr:2008-06-30:none` 16,457, `qcmr:2008-09-30:none` 16,457, `qcmr:2008-12-31:none` 16,457, `qcmr:2009-03-31:none` 16,457, `qcmr:2009-06-30:none` 16,457, `qcmr:2009-09-30:none` 16,457, `qcmr:2009-12-31:none` 16,457, `qcmr:2010-03-31:none` 16,457, `qcmr:2010-06-30:none` 16,457 |
| `metric=overtime, section=phl_dept_fire` | `ytd_actual` | 27 | 30,966,264 | `qcmr:2007-09-30:none` 30,894,895, `qcmr:2008-03-31:none` 30,894,895, `qcmr:2008-06-30:none` 30,894,895, `qcmr:2008-09-30:none` 30,894,895, `qcmr:2008-12-31:none` 30,894,895, `qcmr:2009-03-31:none` 30,894,895, `qcmr:2009-06-30:none` 30,894,895, `qcmr:2009-09-30:none` 30,894,895, `qcmr:2009-12-31:none` 30,894,895, `qcmr:2010-03-31:none` 30,894,895, `qcmr:2010-06-30:none` 30,894,895 |
| `metric=overtime, section=phl_dept_first_judicial_district` | `ytd_actual` | 27 | 391,185 | `qcmr:2007-09-30:none` 392,191, `qcmr:2007-12-31:none` 392,191, `qcmr:2008-03-31:none` 392,191, `qcmr:2008-06-30:none` 392,191, `qcmr:2008-09-30:none` 392,191, `qcmr:2008-12-31:none` 392,191, `qcmr:2009-03-31:none` 392,191, `qcmr:2009-06-30:none` 392,191, `qcmr:2009-09-30:none` 392,191, `qcmr:2009-12-31:none` 392,191, `qcmr:2010-03-31:none` 392,191, `qcmr:2010-06-30:none` 392,191 |
| `metric=overtime, section=phl_dept_fleet_management` | `ytd_actual` | 28 | 2,856,248 | `qcmr:2007-09-30:none` 2,593,241, `qcmr:2007-12-31:none` 2,593,241, `qcmr:2008-03-31:none` 2,593,241, `qcmr:2008-06-30:none` 2,593,241, `qcmr:2008-09-30:none` 2,593,241, `qcmr:2008-12-31:none` 2,593,241, `qcmr:2009-03-31:none` 2,593,241, `qcmr:2009-06-30:none` 2,593,241, `qcmr:2009-09-30:none` 2,593,241, `qcmr:2009-12-31:none` 2,593,241, `qcmr:2010-03-31:none` 2,593,241, `qcmr:2010-06-30:none` 2,593,241 |
| `metric=overtime, section=phl_dept_free_library` | `ytd_actual` | 28 | 1,034,156 | `qcmr:2007-09-30:none` 1,037,731, `qcmr:2007-12-31:none` 1,037,731, `qcmr:2008-03-31:none` 1,037,731, `qcmr:2008-06-30:none` 1,037,731, `qcmr:2008-09-30:none` 1,037,731, `qcmr:2008-12-31:none` 1,037,731, `qcmr:2009-03-31:none` 1,037,731, `qcmr:2009-06-30:none` 1,037,731, `qcmr:2009-09-30:none` 1,037,731, `qcmr:2009-12-31:none` 1,037,731, `qcmr:2010-03-31:none` 1,037,731, `qcmr:2010-06-30:none` 1,037,731 |
| `metric=overtime, section=phl_dept_human_services` | `ytd_actual` | 29 | 7,922,561 | `qcmr:2007-09-30:none` 8,309,665, `qcmr:2008-03-31:none` 8,309,665, `qcmr:2008-06-30:none` 8,309,665, `qcmr:2008-09-30:none` 8,309,665, `qcmr:2008-12-31:none` 8,309,665, `qcmr:2009-03-31:none` 8,309,665, `qcmr:2009-06-30:none` 8,309,665, `qcmr:2009-09-30:none` 8,309,665, `qcmr:2009-12-31:none` 8,309,665, `qcmr:2010-03-31:none` 8,309,665, `qcmr:2010-06-30:none` 8,309,665 |
| `metric=overtime, section=phl_dept_labor_mayors_office_of` | `ytd_actual` | 30 | 6,813 | `qcmr:2007-09-30:none` 7,020, `qcmr:2007-12-31:none` 7,020, `qcmr:2008-03-31:none` 7,020, `qcmr:2008-06-30:none` 7,020, `qcmr:2008-09-30:none` 7,020, `qcmr:2008-12-31:none` 7,020, `qcmr:2009-03-31:none` 7,020, `qcmr:2009-06-30:none` 7,020, `qcmr:2009-09-30:none` 7,020, `qcmr:2009-12-31:none` 7,020, `qcmr:2010-03-31:none` 7,020, `qcmr:2010-06-30:none` 7,020 |
| `metric=overtime, section=phl_dept_licenses_and_inspections` | `ytd_actual` | 30 | 781,772 | `qcmr:2007-09-30:none` 767,225, `qcmr:2007-12-31:none` 767,225, `qcmr:2008-03-31:none` 767,225, `qcmr:2008-06-30:none` 767,225, `qcmr:2008-09-30:none` 767,225, `qcmr:2008-12-31:none` 767,225, `qcmr:2009-03-31:none` 767,225, `qcmr:2009-06-30:none` 767,225, `qcmr:2009-09-30:none` 767,225, `qcmr:2009-12-31:none` 767,225, `qcmr:2010-03-31:none` 767,225, `qcmr:2010-06-30:none` 767,225 |
| `metric=overtime, section=phl_dept_managing_directors_office` | `ytd_actual` | 30 | 487,737 | `qcmr:2007-12-31:none` 473,765, `qcmr:2008-03-31:none` 473,765, `qcmr:2008-06-30:none` 473,765, `qcmr:2008-09-30:none` 473,765, `qcmr:2008-12-31:none` 473,765, `qcmr:2009-03-31:none` 473,765, `qcmr:2009-06-30:none` 473,765, `qcmr:2009-09-30:none` 473,765, `qcmr:2009-12-31:none` 473,765, `qcmr:2010-03-31:none` 473,765, `qcmr:2010-06-30:none` 473,765 |
| `metric=overtime, section=phl_dept_mayors_office` | `ytd_actual` | 30 | 5,339 | `qcmr:2007-09-30:none` 5,639, `qcmr:2007-12-31:none` 5,639, `qcmr:2008-03-31:none` 5,639, `qcmr:2008-06-30:none` 5,639, `qcmr:2008-09-30:none` 5,639, `qcmr:2008-12-31:none` 5,639, `qcmr:2009-03-31:none` 5,639, `qcmr:2009-06-30:none` 5,639, `qcmr:2009-09-30:none` 5,639, `qcmr:2009-12-31:none` 5,639, `qcmr:2010-03-31:none` 5,639, `qcmr:2010-06-30:none` 5,639 |
| `metric=overtime, section=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `ytd_actual` | 31 | 32,013 | `qcmr:2007-09-30:none` 32,541, `qcmr:2007-12-31:none` 32,541, `qcmr:2008-03-31:none` 32,541, `qcmr:2008-06-30:none` 32,541, `qcmr:2008-09-30:none` 32,541, `qcmr:2008-12-31:none` 32,541, `qcmr:2009-03-31:none` 32,541, `qcmr:2009-06-30:none` 32,541, `qcmr:2009-09-30:none` 32,541, `qcmr:2009-12-31:none` 32,541, `qcmr:2010-03-31:none` 32,541, `qcmr:2010-06-30:none` 32,541 |
| `metric=overtime, section=phl_dept_office_of_homeless_services` | `ytd_actual` | 31 | 705,993 | `qcmr:2008-03-31:none` 743,878, `qcmr:2008-06-30:none` 743,878, `qcmr:2008-09-30:none` 743,878, `qcmr:2008-12-31:none` 743,878, `qcmr:2009-03-31:none` 743,878, `qcmr:2009-06-30:none` 743,878, `qcmr:2009-09-30:none` 743,878, `qcmr:2009-12-31:none` 743,878, `qcmr:2010-03-31:none` 743,878, `qcmr:2010-06-30:none` 743,878 |
| `metric=overtime, section=phl_dept_police` | `ytd_actual` | 31 | 60,759,896 | `qcmr:2007-09-30:none` 59,231,067, `qcmr:2007-12-31:none` 59,231,067, `qcmr:2008-03-31:none` 59,231,067, `qcmr:2008-06-30:none` 59,231,067, `qcmr:2008-09-30:none` 59,231,067, `qcmr:2008-12-31:none` 59,231,067, `qcmr:2009-03-31:none` 59,231,067, `qcmr:2009-06-30:none` 59,231,067, `qcmr:2009-09-30:none` 59,231,067, `qcmr:2009-12-31:none` 59,231,067, `qcmr:2010-03-31:none` 59,231,067, `qcmr:2010-06-30:none` 59,231,067 |
| `metric=overtime, section=phl_dept_prisons` | `ytd_actual` | 31 | 23,506,657 | `qcmr:2008-03-31:none` 24,600,109, `qcmr:2008-06-30:none` 24,600,109, `qcmr:2008-09-30:none` 24,600,109, `qcmr:2008-12-31:none` 24,600,109, `qcmr:2009-03-31:none` 24,600,109, `qcmr:2009-06-30:none` 24,600,109, `qcmr:2009-09-30:none` 24,600,109, `qcmr:2009-12-31:none` 24,600,109, `qcmr:2010-03-31:none` 24,600,109, `qcmr:2010-06-30:none` 24,600,109 |
| `metric=overtime, section=phl_dept_public_health` | `ytd_actual` | 32 | 2,705,010 | `qcmr:2007-09-30:none` 2,881,249, `qcmr:2008-03-31:none` 2,881,249, `qcmr:2008-06-30:none` 2,881,249, `qcmr:2008-09-30:none` 2,881,249, `qcmr:2008-12-31:none` 2,881,249, `qcmr:2009-03-31:none` 2,881,249, `qcmr:2009-06-30:none` 2,881,249, `qcmr:2009-09-30:none` 2,881,249, `qcmr:2009-12-31:none` 2,881,249, `qcmr:2010-03-31:none` 2,881,249, `qcmr:2010-06-30:none` 2,881,249 |
| `metric=overtime, section=phl_dept_public_property` | `ytd_actual` | 33 | 1,475,176 | `qcmr:2007-12-31:none` 1,464,320, `qcmr:2008-03-31:none` 1,464,320, `qcmr:2008-06-30:none` 1,464,320, `qcmr:2008-09-30:none` 1,464,320, `qcmr:2008-12-31:none` 1,464,320, `qcmr:2009-03-31:none` 1,464,320, `qcmr:2009-06-30:none` 1,464,320, `qcmr:2009-09-30:none` 1,464,320, `qcmr:2009-12-31:none` 1,464,320, `qcmr:2010-03-31:none` 1,464,320, `qcmr:2010-06-30:none` 1,464,320 |
| `metric=overtime, section=phl_dept_recreation` | `ytd_actual` | 33 | 1,311,014 | `qcmr:2007-09-30:none` 1,310,697, `qcmr:2007-12-31:none` 1,310,697, `qcmr:2008-03-31:none` 1,310,697, `qcmr:2008-06-30:none` 1,310,697, `qcmr:2008-09-30:none` 1,310,697, `qcmr:2008-12-31:none` 1,310,697, `qcmr:2009-03-31:none` 1,310,697, `qcmr:2009-06-30:none` 1,310,697, `qcmr:2009-09-30:none` 1,310,697, `qcmr:2009-12-31:none` 1,310,697, `qcmr:2010-03-31:none` 1,310,697, `qcmr:2010-06-30:none` 1,310,697 |
| `metric=overtime, section=phl_dept_streets` | `ytd_actual` | 34 | 3,195,956 | `qcmr:2007-09-30:none` 1,413,275, `qcmr:2007-12-31:none` 1,413,275, `qcmr:2008-03-31:none` 1,413,275, `qcmr:2008-06-30:none` 1,413,275, `qcmr:2008-09-30:none` 1,413,275, `qcmr:2008-12-31:none` 1,413,275, `qcmr:2009-03-31:none` 1,413,275, `qcmr:2009-06-30:none` 1,413,275, `qcmr:2009-09-30:none` 1,413,275, `qcmr:2009-12-31:none` 1,413,275, `qcmr:2010-03-31:none` 1,413,275, `qcmr:2010-06-30:none` 1,413,275 |
| `metric=overtime, section=phl_dept_streets_sanitation` | `ytd_actual` | 35 | 6,290,106 | `qcmr:2007-12-31:none` 5,722,009, `qcmr:2008-03-31:none` 5,722,009, `qcmr:2008-06-30:none` 5,722,009, `qcmr:2008-09-30:none` 5,722,009, `qcmr:2008-12-31:none` 5,722,009, `qcmr:2009-03-31:none` 5,722,009, `qcmr:2009-06-30:none` 5,722,009, `qcmr:2009-09-30:none` 5,722,009, `qcmr:2009-12-31:none` 5,722,009, `qcmr:2010-03-31:none` 5,722,009, `qcmr:2010-06-30:none` 5,722,009 |
| `metric=overtime, section=phl_group_city_representative_commerce` | `ytd_actual` | 26 | 18,729 | `qcmr:2007-09-30:none` 18,982, `qcmr:2008-03-31:none` 18,982, `qcmr:2008-06-30:none` 18,982 |
| `metric=positions, section=phl_dept_auditing_city_controllers_office` | `adopted` | 25 | 139 | `qcmr:2006-09-30:none` 135, `qcmr:2006-12-31:none` 139, `qcmr:2007-03-31:none` 139 |
| `metric=positions, section=phl_dept_finance` | `adopted` | 27 | 175 | `qcmr:2006-09-30:none` 177, `qcmr:2006-12-31:none` 175, `qcmr:2007-03-31:none` 175 |
| `metric=positions, section=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `actual_fy1` | 30 | 21 | `qcmr:2006-09-30:none` 0, `qcmr:2007-03-31:none` 21, `qcmr:2007-09-30:none` 21, `qcmr:2007-12-31:none` 21, `qcmr:2008-03-31:none` 21, `qcmr:2008-06-30:none` 21, `qcmr:2008-09-30:none` 21, `qcmr:2009-03-31:none` 21 |
| `metric=positions, section=phl_dept_public_health` | `adopted` | 32 | 748 | `qcmr:2006-09-30:none` 757, `qcmr:2006-12-31:none` 748, `qcmr:2007-03-31:none` 748 |
| `metric=positions, section=phl_dept_streets` | `adopted` | 34 | 648 | `qcmr:2006-09-30:none` 647, `qcmr:2006-12-31:none` 648 |
| `metric=positions, section=phl_dept_streets_sanitation` | `actual_fy1` | 35 | 1,263 | `qcmr:2006-09-30:none` 1,272, `qcmr:2007-03-31:none` 1,263, `qcmr:2007-09-30:none` 1,263, `qcmr:2007-12-31:none` 1,263, `qcmr:2008-03-31:none` 1,263, `qcmr:2008-06-30:none` 1,263, `qcmr:2008-09-30:none` 1,263, `qcmr:2008-12-31:none` 1,263, `qcmr:2009-03-31:none` 1,263, `qcmr:2009-06-30:none` 1,263 |

## `qcmr_positions` of `qcmr:2007-03-31:none`

Its gate passes, so the release adds its 600 rows.

### The uncertain cells

There is none.

### The sums that failed once the batch had its records

There is none.

### The figures that another report prints otherwise

There is none.

## `qcmr_positions` of `qcmr:2007-06-30:none`

Its gate passes, so the release adds its 600 rows.

### The uncertain cells

| Row | Column | Page | Value | Other candidates, in the rule's order |
|---|---|---|---|---|
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `adopted_other` | 44 | 105 | 106 |

### The sums that failed once the batch had its records

There is none.

### The figures that another report prints otherwise

| Row | Column | Page | Value | Other reports |
|---|---|---|---|---|
| `breakdown=civilian, dept=phl_dept_police` | `actual_general` | 44 | 6,612 | `qcmr:2007-09-30:none` 812, `qcmr:2007-12-31:none` 812, `qcmr:2008-03-31:none` 812, `qcmr:2008-06-30:none` 812 |
| `breakdown=civilian, dept=phl_dept_police` | `actual_total` | 44 | 6,623 | `qcmr:2007-09-30:none` 823, `qcmr:2007-12-31:none` 823, `qcmr:2008-03-31:none` 823, `qcmr:2008-06-30:none` 823 |
| `breakdown=uniform, dept=phl_dept_police` | `actual_general` | 44 | 812 | `qcmr:2007-09-30:none` 6,612, `qcmr:2007-12-31:none` 6,612, `qcmr:2008-03-31:none` 6,612, `qcmr:2008-06-30:none` 6,612 |
| `breakdown=uniform, dept=phl_dept_police` | `actual_total` | 44 | 962 | `qcmr:2007-09-30:none` 6,762, `qcmr:2007-12-31:none` 6,762, `qcmr:2008-03-31:none` 6,762, `qcmr:2008-06-30:none` 6,762 |
