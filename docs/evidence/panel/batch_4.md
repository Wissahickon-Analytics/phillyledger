# Batch 4 of the panel

3 models and a digit classifier each read an image of every cell of the batch, and the panel rule picked its value from those reads and graded it. It holds 865 cells. 3 of them are its second pass, and all were decided together. `datadesk panel page` counted every number here from the files of `docs/evidence/panel/`, the records and the checks.

| Table | Edition | Proven | Agreed | Uncertain | No value | As the scan gave it | Rows the release adds |
|---|---|---|---|---|---|---|---|
| `qcmr_cash` | `qcmr:2006-09-30:none` | 10 | 149 | 34 | 0 | 0 | 683 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | 11 | 109 | 33 | 0 | 0 | 683 |
| `qcmr_obligations` | `qcmr:2006-09-30:none` | 2 | 8 | 0 | 0 | 75 | 918 |
| `qcmr_personal_services` | `qcmr:2006-09-30:none` | 57 | 94 | 0 | 0 | 66 | 2,574 |
| `qcmr_personal_services` | `qcmr:2006-12-31:none` | 61 | 43 | 0 | 0 | 113 | 2,574 |

A cell counted as the scan gave it is a number that a failing sum or another report put in question, or that such a number proved, and that the rule did not take.

## `qcmr_cash` of `qcmr:2006-09-30:none`

Its gate passes, so the release adds its 683 rows.

### The uncertain cells

| Row | Column | Page | Value | Other candidates, in the rule's order |
|---|---|---|---|---|
| `grid=expense, line=employee_benefits` | `m06` | 70 | 35.1 | none |
| `grid=expense, line=pension` | `m10` | 70 | 53.4 | none |
| `grid=expense, line=pension` | `mergers` | 70 | 0.0 | none |
| `grid=expense, line=purchase_of_services` | `m06` | 70 | 59.7 | none |
| `grid=expense, line=purchase_of_services` | `m07` | 70 | 102.1 | none |
| `grid=expense, line=purchase_of_services` | `m08` | 70 | 88.8 | 88.5, 68.5, 68.8 |
| `grid=expense, line=purchase_of_services` | `m09` | 70 | 102.5 | none |
| `grid=expense, line=purchase_of_services` | `m12` | 70 | 52.5 | none |
| `grid=expense, line=contributions_indemnities` | `m05` | 70 | 5.5 | 6.5 |
| `grid=expense, line=contributions_indemnities` | `m06` | 70 | 8.6 | 6.6 |
| `grid=expense, line=interfund_charges` | `m09` | 70 | 0.0 | none |
| `grid=expense, line=current_year_appropriation` | `m07` | 70 | 256.2 | 250.2, 260.2, 266.2 |
| `grid=expense, line=current_year_appropriation` | `m11` | 70 | 271.9 | none |
| `grid=expense, line=current_year_appropriation` | `encumbrances` | 70 | 157.9 | none |
| `grid=expense, line=current_year_appropriation` | `mergers` | 70 | 4.6 | none |
| `grid=expense, line=prior_year_encumbrances` | `m01` | 70 | 54.5 | none |
| `grid=expense, line=prior_year_vouchers_payable` | `m05` | 70 | 0.6 | none |
| `grid=expense, line=total_disbursements` | `m04` | 70 | 261.8 | none |
| `grid=expense, line=total_disbursements` | `m06` | 70 | 211.1 | none |
| `grid=expense, line=total_disbursements` | `m07` | 70 | 269.9 | none |
| `grid=expense, line=total_disbursements` | `m09` | 70 | 315.7 | none |
| `grid=lifecycle, line=excess_of_receipts_over_disbursements` | `m11` | 70 | 73.8 | none |
| `grid=lifecycle, line=opening_balance` | `m06` | 70 | 338.0 | none |
| `grid=lifecycle, line=opening_balance` | `m07` | 70 | 292.8 | none |
| `grid=lifecycle, line=opening_balance` | `m08` | 70 | 302.0 | none |
| `grid=lifecycle, line=opening_balance` | `m10` | 70 | 473.7 | none |
| `grid=lifecycle, line=closing_balance` | `m04` | 70 | 359.9 | none |
| `grid=revenue, line=realty_transfer_tax` | `m04` | 70 | 14.0 | none |
| `grid=revenue, line=business_income_receipts_tax` | `m01` | 70 | 5.0 | none |
| `grid=revenue, line=other_taxes` | `m04` | 70 | 5.6 | 5.5 |
| `grid=revenue, line=other_governments` | `m07` | 70 | 74.9 | none |
| `grid=revenue, line=interfund_transfers` | `m07` | 70 | 0.5 | none |
| `grid=revenue, line=interfund_transfers` | `m10` | 70 | 0.5 | none |
| `grid=revenue, line=total_current_revenue` | `m01` | 70 | 175.6 | 175.5, 176.6 |

### The sums that failed once the batch had its records

There is none.

### The figures that another report prints otherwise

There is none.

## `qcmr_cash` of `qcmr:2006-12-31:none`

Its gate passes, so the release adds its 683 rows.

### The uncertain cells

| Row | Column | Page | Value | Other candidates, in the rule's order |
|---|---|---|---|---|
| `grid=expense, line=payroll` | `vouchers_payable` | 86 | 52.1 | none |
| `grid=expense, line=employee_benefits` | `m08` | 86 | 32.3 | none |
| `grid=expense, line=pension` | `mergers` | 86 | 0.0 | none |
| `grid=expense, line=purchase_of_services` | `m07` | 86 | 98.8 | 93.8 |
| `grid=expense, line=purchase_of_services` | `m09` | 86 | 106.6 | 106.8, 106.3, 100.6, 100.8, 100.3 |
| `grid=expense, line=purchase_of_services` | `m10` | 86 | 106.5 | 105.5 |
| `grid=expense, line=purchase_of_services` | `m11` | 86 | 101.0 | none |
| `grid=expense, line=purchase_of_services` | `m12` | 86 | 56.8 | none |
| `grid=expense, line=purchase_of_services` | `total` | 86 | 994.1 | none |
| `grid=expense, line=contributions_indemnities` | `m08` | 86 | 2.7 | none |
| `grid=expense, line=contributions_indemnities` | `m09` | 86 | 7.8 | none |
| `grid=expense, line=contributions_indemnities` | `m11` | 86 | 19.3 | none |
| `grid=expense, line=contributions_indemnities` | `m12` | 86 | 22.7 | none |
| `grid=expense, line=contributions_indemnities` | `total` | 86 | 108.8 | none |
| `grid=expense, line=debt_service_short_term` | `m04` | 86 | 0.0 | none |
| `grid=expense, line=debt_service_short_term` | `m10` | 86 | 0.0 | none |
| `grid=expense, line=interfund_charges` | `vouchers_payable` | 86 | 0.0 | none |
| `grid=expense, line=current_year_appropriation` | `m08` | 86 | 235.6 | 235.5 |
| `grid=lifecycle, line=excess_of_receipts_over_disbursements` | `m03` | 86 | -15.1 | none |
| `grid=lifecycle, line=opening_balance` | `m08` | 86 | 257.6 | 257.5 |
| `grid=lifecycle, line=closing_balance` | `m02` | 86 | 366.7 | none |
| `grid=lifecycle, line=closing_balance` | `m09` | 86 | 413.7 | none |
| `grid=revenue, line=real_estate_tax` | `m12` | 86 | 5.8 | none |
| `grid=revenue, line=real_estate_tax` | `total` | 86 | 407.8 | none |
| `grid=revenue, line=real_estate_tax` | `under_over` | 86 | 1.8 | none |
| `grid=revenue, line=sales_tax` | `m10` | 86 | 10.8 | 10.5, 10.6, 10.3 |
| `grid=revenue, line=business_income_receipts_tax` | `m08` | 86 | 15.8 | 15.6 |
| `grid=revenue, line=other_taxes` | `m12` | 86 | 6.6 | 6.0, 5.6, 5.0 |
| `grid=revenue, line=other_taxes` | `budget` | 86 | 67.3 | none |
| `grid=revenue, line=other_governments` | `under_over` | 86 | 28.8 | none |
| `grid=revenue, line=pica_other_governments` | `m10` | 86 | 15.9 | 15.0 |
| `grid=revenue, line=pica_other_governments` | `m11` | 86 | 29.6 | 29.5, 20.5, 20.6 |
| `grid=revenue, line=interfund_transfers` | `m02` | 86 | 0.5 | none |

### The sums that failed once the batch had its records

There is none.

### The figures that another report prints otherwise

There is none.

## `qcmr_obligations` of `qcmr:2006-09-30:none`

Its gate passes, so the release adds its 918 rows.

### The uncertain cells

There is none.

### The sums that failed once the batch had its records

The residual is the printed result of the sum less what its parts give now. No model checked these sums beside the values that they held. `datadesk panel sums` takes one as the City's own only when it reads no cell with a panel record and both blind reads of `gpt-6.3-astra` gave each of its numbers as held, or both of each of the other two models and OCR did.

| Check | Row | Column | Page | Residual | What the check read | What was done |
|---|---|---|---|---|---|---|
| `departments_add_up` | `line=total_general_fund` | `ytd_target` | 22 | -2 | none of its 71 numbers | acknowledged as `qcmr-obligations-fy2007-q1-departments-add-up-total-general-fund-ytd-target` |
| `ytd_variance` | `dept=phl_dept_managing_directors_office` | `ytd_variance` | 22 | -1 | none of its 3 numbers | acknowledged as `qcmr-obligations-fy2007-q1-ytd-variance-phl-dept-managing-directors-office-ytd-variance` |
| `ytd_variance` | `dept=phl_finance_indemnities` | `ytd_variance` | 22 | -1 | none of its 3 numbers | acknowledged as `qcmr-obligations-fy2007-q1-ytd-variance-phl-finance-indemnities-ytd-variance` |

### The figures that another report prints otherwise

There is none.

## `qcmr_personal_services` of `qcmr:2006-09-30:none`

Its gate passes, so the release adds its 2,574 rows.

### The uncertain cells

There is none.

### The sums that failed once the batch had its records

The residual is the printed result of the sum less what its parts give now. No model checked these sums beside the values that they held. `datadesk panel sums` takes one as the City's own only when it reads no cell with a panel record and both blind reads of `gpt-6.3-astra` gave each of its numbers as held, or both of each of the other two models and OCR did.

| Check | Row | Column | Page | Residual | What the check read | What was done |
|---|---|---|---|---|---|---|
| `departments_add_up` | `line=total_general_fund, metric=class_100` | `ytd_variance` | 34 | 1 | none of its 52 numbers | acknowledged as `qcmr-personal-services-fy2007-q1-departments-add-up-total-general-fund-class-100-ytd-variance` |
| `projection_vs_target` | `line=general_support, metric=overtime, section=phl_dept_streets` | `projection_vs_target` | 33 | 148,272 | none of its 3 numbers | acknowledged as `qcmr-personal-services-fy2007-q1-projection-vs-target-general-support-overtime-phl-dept-streets-projection-vs-target` |
| `ytd_variance` | `metric=class_100, section=phl_dept_managing_directors_office` | `ytd_variance` | 28 | -1 | none of its 3 numbers | acknowledged as `qcmr-personal-services-fy2007-q1-ytd-variance-class-100-phl-dept-managing-directors-office-ytd-variance` |

### The figures that another report prints otherwise

| Row | Column | Page | Value | Other reports |
|---|---|---|---|---|
| `line=ambulatory_health_services, metric=positions, section=phl_dept_public_health` | `adopted` | 30 | 404 | `qcmr:2006-12-31:none` 395 |
| `line=total_general_fund, metric=positions` | `actual_fy1` | 34 | 22,819 | `qcmr:2006-12-31:none` 22,832, `qcmr:2007-09-30:none` 22,832, `qcmr:2007-12-31:none` 22,832, `qcmr:2008-03-31:none` 22,832, `qcmr:2008-06-30:none` 22,832, `qcmr:2008-09-30:none` 22,832, `qcmr:2008-12-31:none` 22,832, `qcmr:2009-03-31:none` 22,832, `qcmr:2009-06-30:none` 22,832 |
| `line=total_general_fund, metric=positions` | `adopted` | 34 | 23,776 | `qcmr:2006-12-31:none` 23,768 |
| `metric=positions, section=phl_dept_auditing_city_controllers_office` | `adopted` | 23 | 135 | `qcmr:2006-12-31:none` 139 |
| `metric=positions, section=phl_dept_capital_program_office` | `actual_fy1` | 23 | 13 | `qcmr:2006-12-31:none` 14, `qcmr:2007-12-31:none` 14, `qcmr:2008-03-31:none` 14, `qcmr:2008-06-30:none` 14, `qcmr:2008-09-30:none` 14 |
| `metric=positions, section=phl_dept_finance` | `adopted` | 25 | 177 | `qcmr:2006-12-31:none` 175 |
| `metric=positions, section=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `actual_fy1` | 28 | 0 | `qcmr:2007-09-30:none` 21, `qcmr:2007-12-31:none` 21, `qcmr:2008-03-31:none` 21, `qcmr:2008-06-30:none` 21, `qcmr:2008-09-30:none` 21, `qcmr:2009-03-31:none` 21 |
| `metric=positions, section=phl_dept_public_health` | `adopted` | 30 | 757 | `qcmr:2006-12-31:none` 748 |
| `metric=positions, section=phl_dept_public_property` | `adopted` | 31 | 195 | `qcmr:2006-12-31:none` 193 |
| `metric=positions, section=phl_dept_streets` | `adopted` | 32 | 647 | `qcmr:2006-12-31:none` 648 |
| `metric=positions, section=phl_dept_streets_sanitation` | `actual_fy1` | 33 | 1,272 | `qcmr:2007-09-30:none` 1,263, `qcmr:2007-12-31:none` 1,263, `qcmr:2008-03-31:none` 1,263, `qcmr:2008-06-30:none` 1,263, `qcmr:2008-09-30:none` 1,263, `qcmr:2008-12-31:none` 1,263, `qcmr:2009-03-31:none` 1,263, `qcmr:2009-06-30:none` 1,263 |

## `qcmr_personal_services` of `qcmr:2006-12-31:none`

Its gate passes, so the release adds its 2,574 rows.

### The uncertain cells

There is none.

### The sums that failed once the batch had its records

The residual is the printed result of the sum less what its parts give now. No model checked these sums beside the values that they held. `datadesk panel sums` takes one as the City's own only when it reads no cell with a panel record and both blind reads of `gpt-6.3-astra` gave each of its numbers as held, or both of each of the other two models and OCR did.

| Check | Row | Column | Page | Residual | What the check read | What was done |
|---|---|---|---|---|---|---|
| `departments_add_up` | `line=total_general_fund, metric=class_100` | `ytd_target` | 38 | -1 | none of its 52 numbers | acknowledged as `qcmr-personal-services-fy2007-q2-departments-add-up-total-general-fund-class-100-ytd-target` |
| `departments_add_up` | `line=total_general_fund, metric=class_100` | `ytd_variance` | 38 | -1 | none of its 52 numbers | acknowledged as `qcmr-personal-services-fy2007-q2-departments-add-up-total-general-fund-class-100-ytd-variance` |
| `projection_vs_target` | `line=general_support, metric=overtime, section=phl_dept_streets` | `projection_vs_target` | 37 | 148,202 | none of its 3 numbers | acknowledged as `qcmr-personal-services-fy2007-q2-projection-vs-target-general-support-overtime-phl-dept-streets-projection-vs-target` |

### The figures that another report prints otherwise

| Row | Column | Page | Value | Other reports |
|---|---|---|---|---|
| `line=ambulatory_health_services, metric=positions, section=phl_dept_public_health` | `adopted` | 34 | 395 | `qcmr:2006-09-30:none` 404 |
| `line=street_lighting, metric=positions, section=phl_dept_streets` | `adopted` | 37 | 21 | `qcmr:2006-09-30:none` 20 |
| `line=total_general_fund, metric=positions` | `actual_fy1` | 38 | 22,832 | `qcmr:2006-09-30:none` 22,819, `qcmr:2007-09-30:none` 22,832, `qcmr:2007-12-31:none` 22,832, `qcmr:2008-03-31:none` 22,832, `qcmr:2008-06-30:none` 22,832, `qcmr:2008-09-30:none` 22,832, `qcmr:2008-12-31:none` 22,832, `qcmr:2009-03-31:none` 22,832, `qcmr:2009-06-30:none` 22,832 |
| `line=total_general_fund, metric=positions` | `adopted` | 38 | 23,768 | `qcmr:2006-09-30:none` 23,776 |
| `metric=positions, section=phl_dept_auditing_city_controllers_office` | `adopted` | 27 | 139 | `qcmr:2006-09-30:none` 135 |
| `metric=positions, section=phl_dept_finance` | `adopted` | 29 | 175 | `qcmr:2006-09-30:none` 177 |
| `metric=positions, section=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `actual_fy1` | 32 | 21 | `qcmr:2006-09-30:none` 0, `qcmr:2007-09-30:none` 21, `qcmr:2007-12-31:none` 21, `qcmr:2008-03-31:none` 21, `qcmr:2008-06-30:none` 21, `qcmr:2008-09-30:none` 21, `qcmr:2009-03-31:none` 21 |
| `metric=positions, section=phl_dept_public_health` | `adopted` | 34 | 748 | `qcmr:2006-09-30:none` 757 |
| `metric=positions, section=phl_dept_streets` | `adopted` | 36 | 648 | `qcmr:2006-09-30:none` 647 |
| `metric=positions, section=phl_dept_streets_sanitation` | `actual_fy1` | 37 | 1,263 | `qcmr:2006-09-30:none` 1,272, `qcmr:2007-09-30:none` 1,263, `qcmr:2007-12-31:none` 1,263, `qcmr:2008-03-31:none` 1,263, `qcmr:2008-06-30:none` 1,263, `qcmr:2008-09-30:none` 1,263, `qcmr:2008-12-31:none` 1,263, `qcmr:2009-03-31:none` 1,263, `qcmr:2009-06-30:none` 1,263 |
