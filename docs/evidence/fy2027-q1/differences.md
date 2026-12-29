# Where the report of September 30, 2026 differs from an earlier report

`datadesk check` compares a cell with the earliest report that prints the same fact
(`same_subject_agrees`). For this report it compares 555 cells: 189 of Table P-1 and 366 of Table
O-3. Tables O-2 and cash print no fact that an earlier report prints. 75 of the 555 differ. Each
result is a warning that stops no gate. A difference is this report's number less the earlier
report's.

## Table P-1, 64 cells that this release withholds

The report prints these cells under `FISCAL YEAR 2026 YEAR END ACTUAL`. June's report prints the
positions filled on June 30, 2026 under `MONTH END ACTUAL`, and the two should agree. In 30 of the 32
rows the `Other` count of this report is the one that June's report prints for June 30, 2025, which
the last column gives. Human Services prints its total of that day, 1,497, with a `General` count
10 higher and an `Other` count 10 lower, and the `Other` count of all funds is 10 lower with it. The
`General` counts agree with June's in all 63 rows.

| Row | Column | This report | Earlier report | Its number | Difference | June 30, 2025 in June's report |
|---|---|---:|---|---:|---:|---:|
| `dept=phl_dept_aviation` | `prior_other` | 840 | `qcmr:2026-06-30:none` | 845 | -5 | 840 |
| `dept=phl_dept_aviation` | `prior_total` | 840 | `qcmr:2026-06-30:none` | 845 | -5 | 840 |
| `dept=phl_dept_board_of_pensions` | `prior_other` | 60 | `qcmr:2026-06-30:none` | 56 | 4 | 60 |
| `dept=phl_dept_board_of_pensions` | `prior_total` | 60 | `qcmr:2026-06-30:none` | 56 | 4 | 60 |
| `dept=phl_dept_city_commissioners_election_board` | `prior_other` | 1 | `qcmr:2026-06-30:none` | 0 | 1 | 1 |
| `dept=phl_dept_city_commissioners_election_board` | `prior_total` | 174 | `qcmr:2026-06-30:none` | 173 | 1 | 173 |
| `dept=phl_dept_commerce` | `prior_other` | 18 | `qcmr:2026-06-30:none` | 14 | 4 | 18 |
| `dept=phl_dept_commerce` | `prior_total` | 98 | `qcmr:2026-06-30:none` | 94 | 4 | 84 |
| `dept=phl_dept_district_attorney` | `prior_other` | 91 | `qcmr:2026-06-30:none` | 80 | 11 | 91 |
| `dept=phl_dept_district_attorney` | `prior_total` | 669 | `qcmr:2026-06-30:none` | 658 | 11 | 670 |
| `breakdown=civilian\|dept=phl_dept_district_attorney` | `prior_other` | 87 | `qcmr:2026-06-30:none` | 76 | 11 | 87 |
| `breakdown=civilian\|dept=phl_dept_district_attorney` | `prior_total` | 633 | `qcmr:2026-06-30:none` | 622 | 11 | 631 |
| `dept=phl_dept_finance` | `prior_other` | 3 | `qcmr:2026-06-30:none` | 4 | -1 | 3 |
| `dept=phl_dept_finance` | `prior_total` | 132 | `qcmr:2026-06-30:none` | 133 | -1 | 129 |
| `dept=phl_dept_fire` | `prior_other` | 66 | `qcmr:2026-06-30:none` | 82 | -16 | 66 |
| `dept=phl_dept_fire` | `prior_total` | 2,950 | `qcmr:2026-06-30:none` | 2,966 | -16 | 2,920 |
| `breakdown=uniform\|dept=phl_dept_fire` | `prior_other` | 65 | `qcmr:2026-06-30:none` | 81 | -16 | 65 |
| `breakdown=uniform\|dept=phl_dept_fire` | `prior_total` | 2,812 | `qcmr:2026-06-30:none` | 2,828 | -16 | 2,777 |
| `dept=phl_dept_first_judicial_district` | `prior_other` | 387 | `qcmr:2026-06-30:none` | 361 | 26 | 387 |
| `dept=phl_dept_first_judicial_district` | `prior_total` | 2,161 | `qcmr:2026-06-30:none` | 2,135 | 26 | 2,111 |
| `dept=phl_dept_fleet_management` | `prior_other` | 67 | `qcmr:2026-06-30:none` | 64 | 3 | 67 |
| `dept=phl_dept_fleet_management` | `prior_total` | 337 | `qcmr:2026-06-30:none` | 334 | 3 | 340 |
| `dept=phl_dept_free_library` | `prior_other` | 9 | `qcmr:2026-06-30:none` | 12 | -3 | 9 |
| `dept=phl_dept_free_library` | `prior_total` | 927 | `qcmr:2026-06-30:none` | 930 | -3 | 868 |
| `dept=phl_dept_human_services` | `prior_other` | 1,049 | `qcmr:2026-06-30:none` | 1,045 | 4 | 1,059 |
| `dept=phl_dept_human_services` | `prior_total` | 1,497 | `qcmr:2026-06-30:none` | 1,493 | 4 | 1,497 |
| `dept=phl_dept_law` | `prior_other` | 49 | `qcmr:2026-06-30:none` | 53 | -4 | 49 |
| `dept=phl_dept_law` | `prior_total` | 285 | `qcmr:2026-06-30:none` | 289 | -4 | 277 |
| `dept=phl_dept_licenses_and_inspections` | `prior_other` | 7 | `qcmr:2026-06-30:none` | 6 | 1 | 7 |
| `dept=phl_dept_licenses_and_inspections` | `prior_total` | 390 | `qcmr:2026-06-30:none` | 389 | 1 | 377 |
| `dept=phl_dept_managing_directors_office` | `prior_other` | 58 | `qcmr:2026-06-30:none` | 57 | 1 | 58 |
| `dept=phl_dept_managing_directors_office` | `prior_total` | 498 | `qcmr:2026-06-30:none` | 497 | 1 | 634 |
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `prior_other` | 44 | `qcmr:2026-06-30:none` | 45 | -1 | 44 |
| `dept=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `prior_total` | 62 | `qcmr:2026-06-30:none` | 63 | -1 | 86 |
| `dept=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `prior_other` | 239 | `qcmr:2026-06-30:none` | 261 | -22 | 239 |
| `dept=phl_dept_office_of_behavioral_health_and_intellectual_dis` | `prior_total` | 283 | `qcmr:2026-06-30:none` | 305 | -22 | 286 |
| `dept=phl_dept_office_of_education` | `prior_other` | 12 | `qcmr:2026-06-30:none` | 15 | -3 | 12 |
| `dept=phl_dept_office_of_education` | `prior_total` | 61 | `qcmr:2026-06-30:none` | 64 | -3 | 19 |
| `dept=phl_dept_office_of_homeless_services` | `prior_other` | 23 | `qcmr:2026-06-30:none` | 18 | 5 | 23 |
| `dept=phl_dept_office_of_homeless_services` | `prior_total` | 173 | `qcmr:2026-06-30:none` | 168 | 5 | 179 |
| `dept=phl_dept_office_of_innovation_and_technology` | `prior_other` | 112 | `qcmr:2026-06-30:none` | 114 | -2 | 112 |
| `dept=phl_dept_office_of_innovation_and_technology` | `prior_total` | 508 | `qcmr:2026-06-30:none` | 510 | -2 | 488 |
| `dept=phl_dept_office_of_sustainability` | `prior_other` | 5 | `qcmr:2026-06-30:none` | 4 | 1 | 5 |
| `dept=phl_dept_office_of_sustainability` | `prior_total` | 30 | `qcmr:2026-06-30:none` | 29 | 1 | 27 |
| `dept=phl_dept_parks_and_recreation` | `prior_other` | 19 | `qcmr:2026-06-30:none` | 26 | -7 | 19 |
| `dept=phl_dept_parks_and_recreation` | `prior_total` | 800 | `qcmr:2026-06-30:none` | 807 | -7 | 732 |
| `dept=phl_dept_planning_and_development` | `prior_other` | 60 | `qcmr:2026-06-30:none` | 68 | -8 | 60 |
| `dept=phl_dept_planning_and_development` | `prior_total` | 142 | `qcmr:2026-06-30:none` | 150 | -8 | 137 |
| `dept=phl_dept_police` | `prior_other` | 90 | `qcmr:2026-06-30:none` | 72 | 18 | 90 |
| `dept=phl_dept_police` | `prior_total` | 6,322 | `qcmr:2026-06-30:none` | 6,304 | 18 | 6,309 |
| `breakdown=civilian\|dept=phl_dept_police` | `prior_other` | 6 | `qcmr:2026-06-30:none` | 7 | -1 | 6 |
| `breakdown=civilian\|dept=phl_dept_police` | `prior_total` | 913 | `qcmr:2026-06-30:none` | 914 | -1 | 890 |
| `breakdown=uniform\|dept=phl_dept_police` | `prior_other` | 84 | `qcmr:2026-06-30:none` | 65 | 19 | 84 |
| `breakdown=uniform\|dept=phl_dept_police` | `prior_total` | 5,409 | `qcmr:2026-06-30:none` | 5,390 | 19 | 5,419 |
| `dept=phl_dept_public_health` | `prior_other` | 150 | `qcmr:2026-06-30:none` | 149 | 1 | 150 |
| `dept=phl_dept_public_health` | `prior_total` | 900 | `qcmr:2026-06-30:none` | 899 | 1 | 924 |
| `dept=phl_dept_revenue` | `prior_other` | 193 | `qcmr:2026-06-30:none` | 188 | 5 | 193 |
| `dept=phl_dept_revenue` | `prior_total` | 550 | `qcmr:2026-06-30:none` | 545 | 5 | 534 |
| `dept=phl_dept_streets` | `prior_other` | 674 | `qcmr:2026-06-30:none` | 740 | -66 | 674 |
| `dept=phl_dept_streets` | `prior_total` | 674 | `qcmr:2026-06-30:none` | 740 | -66 | 674 |
| `dept=phl_dept_water` | `prior_other` | 2,118 | `qcmr:2026-06-30:none` | 2,168 | -50 | 2,118 |
| `dept=phl_dept_water` | `prior_total` | 2,118 | `qcmr:2026-06-30:none` | 2,168 | -50 | 2,118 |
| `line=total_all_funds` | `prior_other` | 6,446 | `qcmr:2026-06-30:none` | 6,549 | -103 | 6,456 |
| `line=total_all_funds` | `prior_total` | 29,158 | `qcmr:2026-06-30:none` | 29,261 | -103 | 28,253 |

## Table O-3, 11 cells that each report publishes as it prints them

These are actuals of FY2025. The report of September 30, 2025 printed them as unaudited. The
reports of March 31 and June 30, 2026 print the numbers of this report.

| Row | Column | This report | Earlier report | Its number | Difference |
|---|---|---:|---|---:|---:|
| `metric=class_100\|section=phl_dept_finance` | `actual_fy2` | 12,150,436 | `qcmr:2025-09-30:none` | 12,252,776 | -102,340 |
| `metric=class_100\|section=phl_dept_fire` | `actual_fy2` | 402,309,895 | `qcmr:2025-09-30:none` | 406,686,017 | -4,376,122 |
| `metric=class_100\|section=phl_dept_first_judicial_district` | `actual_fy2` | 112,665,985 | `qcmr:2025-09-30:none` | 112,703,858 | -37,873 |
| `metric=class_100\|section=phl_dept_human_services` | `actual_fy2` | 33,029,159 | `qcmr:2025-09-30:none` | 36,162,354 | -3,133,195 |
| `metric=class_100\|section=phl_dept_licenses_and_inspections` | `actual_fy2` | 30,019,946 | `qcmr:2025-09-30:none` | 30,039,041 | -19,095 |
| `metric=class_100\|section=phl_dept_managing_directors_office` | `actual_fy2` | 46,500,182 | `qcmr:2025-09-30:none` | 46,763,659 | -263,477 |
| `line=base\|metric=class_100\|section=phl_dept_managing_directors_office` | `actual_fy2` | 38,813,248 | `qcmr:2025-09-30:none` | 39,076,725 | -263,477 |
| `metric=class_100\|section=phl_dept_mayors_office_of_community_empowerment_and_oppo` | `actual_fy2` | 2,786,597 | `qcmr:2025-09-30:none` | 2,785,727 | 870 |
| `metric=class_100\|section=phl_dept_police` | `actual_fy2` | 797,554,363 | `qcmr:2025-09-30:none` | 798,828,124 | -1,273,761 |
| `metric=class_100\|section=phl_dept_public_health` | `actual_fy2` | 72,458,296 | `qcmr:2025-09-30:none` | 72,451,140 | 7,156 |
| `line=total_general_fund\|metric=class_100` | `actual_fy2` | 2,223,349,808 | `qcmr:2025-09-30:none` | 2,232,547,645 | -9,197,837 |
