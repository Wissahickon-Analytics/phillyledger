# What the release of step 10 adds

The dry run of `datadesk release 2026.12.31.2` on top of release `2026.12.31`, on December 31, 2026,
at `9d3b25d7`. The commits after it change no file under `packages/`. The diff's sha is
`4c741a46472a4f6b8dfb548742acca89a7502455a69c60a8f6fc224aff89f5ee`.

| Dataset | Editions | Added rows |
| --- | --- | --- |
| `birt_sector` | 6 | 7,140 |
| `rtt` | 60 | 24,118 |
| `sales_sector` | 7 | 1,936 |
| `wage_industry` | 108 | 145,800 |
| `wage_residency` | 4 | 5,989 |
| All five | 185 | 184,983 |

No row is removed, and no value, entity or key changes. The files of the seven released datasets,
`bib_obligation_history`, `collections_city`, `collections_school`, `qcmr_cash`, `qcmr_obligations`,
`qcmr_personal_services` and `qcmr_positions`, come out with the bytes of release `2026.12.31`, so no
label, period, proof or reading of their rows changes either.

## Added rows by edition

`test_every_edition_of_every_dataset_releases` in `tests/test_qcmr_release_plan.py` holds these lines
to the planned rows. An edition ends on the last day of its period. Of the rows of
`wage_industry:2023-12-31:none`, 95 are readings of the panel, each graded uncertain, and 14 have no
value (WAGE-Q15).

| Edition | Added rows |
| --- | --- |
| `birt_sector:2017-12-31:none` | 1,960 |
| `birt_sector:2018-12-31:none` | 1,540 |
| `birt_sector:2019-12-31:none` | 1,540 |
| `birt_sector:2021-12-31:none` | 560 |
| `birt_sector:2022-12-31:none` | 700 |
| `birt_sector:2023-12-31:none` | 840 |
| `rtt:2013-03-31:none` | 294 |
| `rtt:2013-06-30:none` | 462 |
| `rtt:2013-09-30:none` | 294 |
| `rtt:2013-12-31:none` | 462 |
| `rtt:2014-03-31:none` | 294 |
| `rtt:2014-06-30:none` | 462 |
| `rtt:2014-09-30:none` | 294 |
| `rtt:2014-12-31:none` | 462 |
| `rtt:2015-03-31:none` | 294 |
| `rtt:2015-06-30:none` | 462 |
| `rtt:2015-09-30:none` | 294 |
| `rtt:2015-12-31:none` | 462 |
| `rtt:2016-03-31:none` | 294 |
| `rtt:2016-06-30:none` | 462 |
| `rtt:2016-09-30:none` | 294 |
| `rtt:2016-12-31:none` | 462 |
| `rtt:2017-03-31:none` | 462 |
| `rtt:2017-06-30:none` | 462 |
| `rtt:2017-09-30:none` | 294 |
| `rtt:2017-12-31:none` | 630 |
| `rtt:2018-03-31:none` | 462 |
| `rtt:2018-06-30:none` | 462 |
| `rtt:2018-09-30:none` | 294 |
| `rtt:2018-12-31:none` | 630 |
| `rtt:2019-03-31:none` | 462 |
| `rtt:2019-06-30:none` | 462 |
| `rtt:2019-09-30:none` | 294 |
| `rtt:2019-12-31:none` | 630 |
| `rtt:2020-01-31:none` | 550 |
| `rtt:2020-02-29:none` | 550 |
| `rtt:2020-03-31:none` | 550 |
| `rtt:2020-04-30:none` | 550 |
| `rtt:2020-05-31:none` | 550 |
| `rtt:2020-06-30:none` | 550 |
| `rtt:2020-07-31:none` | 350 |
| `rtt:2020-08-31:none` | 550 |
| `rtt:2020-09-30:none` | 550 |
| `rtt:2020-10-31:none` | 550 |
| `rtt:2020-11-30:none` | 550 |
| `rtt:2020-12-31:none` | 550 |
| `rtt:2021-01-31:none` | 550 |
| `rtt:2021-03-31:none` | 400 |
| `rtt:2021-06-30:none` | 400 |
| `rtt:2021-09-30:none` | 200 |
| `rtt:2021-12-31:none` | 400 |
| `rtt:2022-03-31:none` | 400 |
| `rtt:2022-06-30:none` | 400 |
| `rtt:2022-09-30:none` | 200 |
| `rtt:2022-12-31:none` | 200 |
| `rtt:2023-03-31:none` | 200 |
| `rtt:2023-06-30:none` | 200 |
| `rtt:2023-09-30:none` | 200 |
| `rtt:2023-12-31:none` | 200 |
| `rtt:2024-03-31:none` | 200 |
| `rtt:2024-06-30:none` | 200 |
| `rtt:2024-09-30:none` | 296 |
| `rtt:2024-12-31:none` | 296 |
| `rtt:2025-03-31:none` | 592 |
| `rtt:2025-06-30:none` | 296 |
| `rtt:2025-09-30:none` | 296 |
| `sales_sector:2009-06-30:none` | 348 |
| `sales_sector:2014-06-30:none` | 435 |
| `sales_sector:2015-06-30:none` | 87 |
| `sales_sector:2016-06-30:none` | 87 |
| `sales_sector:2017-06-30:none` | 319 |
| `sales_sector:2018-06-30:none` | 319 |
| `sales_sector:2020-06-30:none` | 341 |
| `wage_industry:2014-01-31:none` | 972 |
| `wage_industry:2014-02-28:none` | 1,458 |
| `wage_industry:2014-03-31:none` | 1,458 |
| `wage_industry:2014-04-30:none` | 1,458 |
| `wage_industry:2014-05-31:none` | 1,458 |
| `wage_industry:2014-06-30:none` | 1,944 |
| `wage_industry:2014-07-31:none` | 972 |
| `wage_industry:2014-08-31:none` | 1,458 |
| `wage_industry:2014-09-30:none` | 1,458 |
| `wage_industry:2014-10-31:none` | 1,458 |
| `wage_industry:2014-11-30:none` | 1,458 |
| `wage_industry:2014-12-31:none` | 1,944 |
| `wage_industry:2015-01-31:none` | 972 |
| `wage_industry:2015-02-28:none` | 1,458 |
| `wage_industry:2015-03-31:none` | 1,458 |
| `wage_industry:2015-04-30:none` | 1,458 |
| `wage_industry:2015-05-31:none` | 1,458 |
| `wage_industry:2015-06-30:none` | 1,944 |
| `wage_industry:2015-07-31:none` | 972 |
| `wage_industry:2015-08-31:none` | 1,458 |
| `wage_industry:2015-09-30:none` | 1,458 |
| `wage_industry:2015-10-31:none` | 1,458 |
| `wage_industry:2015-11-30:none` | 1,458 |
| `wage_industry:2015-12-31:none` | 1,944 |
| `wage_industry:2016-01-31:none` | 972 |
| `wage_industry:2016-02-29:none` | 1,458 |
| `wage_industry:2016-03-31:none` | 1,458 |
| `wage_industry:2016-04-30:none` | 1,458 |
| `wage_industry:2016-05-31:none` | 1,458 |
| `wage_industry:2016-06-30:none` | 1,944 |
| `wage_industry:2016-07-31:none` | 972 |
| `wage_industry:2016-08-31:none` | 1,458 |
| `wage_industry:2016-09-30:none` | 1,458 |
| `wage_industry:2016-10-31:none` | 1,458 |
| `wage_industry:2016-11-30:none` | 1,458 |
| `wage_industry:2016-12-31:none` | 1,944 |
| `wage_industry:2017-01-31:none` | 972 |
| `wage_industry:2017-02-28:none` | 1,458 |
| `wage_industry:2017-03-31:none` | 1,458 |
| `wage_industry:2017-04-30:none` | 1,458 |
| `wage_industry:2017-05-31:none` | 1,458 |
| `wage_industry:2017-06-30:none` | 1,944 |
| `wage_industry:2017-07-31:none` | 972 |
| `wage_industry:2017-08-31:none` | 1,458 |
| `wage_industry:2017-09-30:none` | 1,458 |
| `wage_industry:2017-10-31:none` | 1,458 |
| `wage_industry:2017-11-30:none` | 1,458 |
| `wage_industry:2017-12-31:none` | 1,944 |
| `wage_industry:2018-01-31:none` | 972 |
| `wage_industry:2018-02-28:none` | 1,458 |
| `wage_industry:2018-03-31:none` | 1,458 |
| `wage_industry:2018-04-30:none` | 1,458 |
| `wage_industry:2018-05-31:none` | 1,458 |
| `wage_industry:2018-06-30:none` | 1,944 |
| `wage_industry:2018-07-31:none` | 972 |
| `wage_industry:2018-08-31:none` | 1,458 |
| `wage_industry:2018-09-30:none` | 1,458 |
| `wage_industry:2018-10-31:none` | 1,458 |
| `wage_industry:2018-11-30:none` | 1,458 |
| `wage_industry:2018-12-31:none` | 1,944 |
| `wage_industry:2019-01-31:none` | 972 |
| `wage_industry:2019-02-28:none` | 1,458 |
| `wage_industry:2019-03-31:none` | 1,458 |
| `wage_industry:2019-04-30:none` | 1,458 |
| `wage_industry:2019-05-31:none` | 1,458 |
| `wage_industry:2019-06-30:none` | 1,944 |
| `wage_industry:2019-07-31:none` | 972 |
| `wage_industry:2019-08-31:none` | 1,458 |
| `wage_industry:2019-09-30:none` | 1,458 |
| `wage_industry:2019-10-31:none` | 1,458 |
| `wage_industry:2019-11-30:none` | 1,458 |
| `wage_industry:2019-12-31:none` | 1,944 |
| `wage_industry:2020-01-31:none` | 972 |
| `wage_industry:2020-02-29:none` | 1,458 |
| `wage_industry:2020-03-31:none` | 1,458 |
| `wage_industry:2020-04-30:none` | 1,458 |
| `wage_industry:2020-05-31:none` | 1,458 |
| `wage_industry:2020-06-30:none` | 1,944 |
| `wage_industry:2020-07-31:none` | 972 |
| `wage_industry:2020-08-31:none` | 1,458 |
| `wage_industry:2020-09-30:none` | 1,458 |
| `wage_industry:2020-10-31:none` | 1,458 |
| `wage_industry:2020-11-30:none` | 1,458 |
| `wage_industry:2020-12-31:none` | 1,944 |
| `wage_industry:2021-01-31:none` | 972 |
| `wage_industry:2021-02-28:none` | 1,458 |
| `wage_industry:2021-03-31:none` | 1,458 |
| `wage_industry:2021-06-30:none` | 1,944 |
| `wage_industry:2021-09-30:none` | 972 |
| `wage_industry:2021-12-31:none` | 972 |
| `wage_industry:2022-03-31:none` | 972 |
| `wage_industry:2022-06-30:none` | 972 |
| `wage_industry:2022-09-30:none` | 486 |
| `wage_industry:2022-12-31:none` | 972 |
| `wage_industry:2023-03-31:none` | 972 |
| `wage_industry:2023-06-30:none` | 972 |
| `wage_industry:2023-09-30:none` | 486 |
| `wage_industry:2023-12-31:none` | 972 |
| `wage_industry:2024-03-31:none` | 972 |
| `wage_industry:2024-06-30:none` | 972 |
| `wage_industry:2024-09-30:none` | 486 |
| `wage_industry:2024-12-31:none` | 972 |
| `wage_industry:2025-03-31:none` | 972 |
| `wage_industry:2025-06-30:none` | 972 |
| `wage_industry:2025-09-30:none` | 486 |
| `wage_industry:2025-12-31:none` | 972 |
| `wage_industry:2026-03-31:none` | 972 |
| `wage_industry:2026-06-30:none` | 972 |
| `wage_residency:2020-12-31:none` | 1,378 |
| `wage_residency:2021-12-31:none` | 1,855 |
| `wage_residency:2022-12-31:none` | 1,855 |
| `wage_residency:2023-12-31:none` | 901 |
