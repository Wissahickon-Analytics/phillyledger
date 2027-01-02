# What the release of the operating tables adds

The dry run of `datadesk release 2027.01.02` on top of release `2027.01.01`, on January 2, 2027, at
`b106e6c3`. The diff's sha is
`8e16e91c556fbc72dc4afd888d937e483231cf8a5a511560085ca80753af79d1`. Nothing was published.

It adds one dataset, `supplemental_operating`: 178,995 rows of 22 reports and six tables. 926 of the
rows have no value and no printed text, since the page prints the cell blank. The dataset's Parquet
file has the sha256 `e381488b2858d1930d85a2d218d180f59fb86e1cc1866214b853865bee2c6ae2`.

The diff covers keys, values and entities and no caption. So its sha is also that of the plan made
at `f535912f`, before each caption held every word that its column prints. The sha256 of the Parquet
file tells the two plans apart. That of the first is
`33c123e408f7e5f9e113c5b2f2a6b4f2a214dacb1247e7b9d437133c1f030cbf`.

No row is removed, and no value, entity or key changes. Each of the 39 files of the 13 released
datasets comes out with the bytes of release `2027.01.01`, so no label, period, proof or reading of
their 772,261 rows changes either.

## The report of FY2012 is left out

The gate of `supplemental:2012-06-30:none` does not pass. Nothing was spent in the Parks & Recreation
programs fund, so every percent of its statements on pages 77 and 78 is a dash, and
`check_all_missing` stops the report. The plan does not refuse. It leaves the report out, and the
manifest lists it as blocked. If the owner lets the two pages pass, a later plan adds the rows of
FY2012, and this page changes.

Three more gates are blocked, and none of them is new: Table O-2 of September 30, 2007, and Table P-1
of September 30 and December 31, 2006.

## Added rows by report

| Report | `supplemental_revenues` | `supplemental_revenues_by_source` | `supplemental_summary_revenues` | `supplemental_summary_activity` | `supplemental_fund_by_class` | `supplemental_agency_by_class` | Added rows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `supplemental:2003-06-30:none` | 2,670 | 198 | 84 | 70 | 581 | 4,214 | 7,817 |
| `supplemental:2004-06-30:none` | 2,700 | 198 | 84 | 70 | 574 | 4,151 | 7,777 |
| `supplemental:2005-06-30:none` | 2,556 | 198 | 84 | 70 | 539 | 4,347 | 7,794 |
| `supplemental:2006-06-30:none` | 2,544 | 198 | 90 | 75 | 546 | 4,298 | 7,751 |
| `supplemental:2007-06-30:none` | 2,568 | 198 | 90 | 75 | 553 | 4,214 | 7,698 |
| `supplemental:2008-06-30:none` | 2,970 | 198 | 90 | 105 | 553 | 4,284 | 8,200 |
| `supplemental:2009-06-30:none` | 2,946 | 198 | 102 | 119 | 602 | 4,326 | 8,293 |
| `supplemental:2010-06-30:none` | 3,012 | 198 | 102 | 119 | 595 | 4,389 | 8,415 |
| `supplemental:2011-06-30:none` | 2,988 | 204 | 96 | 112 | 581 | 4,270 | 8,251 |
| `supplemental:2013-06-30:none` | 3,216 | 204 | 96 | 112 | 595 | 4,305 | 8,528 |
| `supplemental:2014-06-30:none` | 3,048 | 204 | 96 | 112 | 609 | 4,221 | 8,290 |
| `supplemental:2015-06-30:none` | 2,856 | 204 | 96 | 112 | 609 | 4,116 | 7,993 |
| `supplemental:2016-06-30:none` | 2,814 | 204 | 96 | 112 | 609 | 4,277 | 8,112 |
| `supplemental:2017-06-30:none` | 2,880 | 210 | 96 | 112 | 602 | 4,347 | 8,247 |
| `supplemental:2018-06-30:none` | 3,072 | 210 | 96 | 112 | 602 | 4,015 | 8,107 |
| `supplemental:2019-06-30:none` | 3,072 | 210 | 96 | 112 | 602 | 4,207 | 8,299 |
| `supplemental:2020-06-30:none` | 2,982 | 222 | 108 | 112 | 602 | 4,200 | 8,226 |
| `supplemental:2021-06-30:none` | 2,982 | 210 | 96 | 112 | 623 | 4,137 | 8,160 |
| `supplemental:2022-06-30:none` | 2,952 | 210 | 96 | 112 | 623 | 4,074 | 8,067 |
| `supplemental:2023-06-30:none` | 2,982 | 222 | 102 | 119 | 630 | 4,116 | 8,171 |
| `supplemental:2024-06-30:none` | 3,018 | 222 | 108 | 126 | 658 | 4,235 | 8,367 |
| `supplemental:2025-06-30:none` | 3,048 | 222 | 108 | 126 | 658 | 4,270 | 8,432 |
| All 22 | 63,876 | 4,542 | 2,112 | 2,306 | 13,146 | 93,013 | 178,995 |

## The captions that differ from the first plan

Of the 39 fields of the 178,995 rows, `caption_printed` alone differs between the two plans, in
16,313 rows (SUPOP-Q57).

| Table | Column | First plan | This plan | Pages | Rows |
| --- | --- | --- | --- | --- | --- |
| `supplemental_agency_by_class` | `expenditures` | Adjs Expenditures (1) | Expenditures (1) | FY2021 75, 76 | 55 |
| `supplemental_agency_by_class` | `unencumbered` | Unencumbered Balance Appropriations | Unencumbered Balance of Appropriations | FY2018 47 | 2 |
| `supplemental_agency_by_class` | `percent` | Percent of Total of Obligations to Appropriations | Percent of Total Obligations to Appropriations | FY2018 47 | 2 |
| `supplemental_fund_by_class` | `unencumbered` | Unencumbered Balance Appropriations | Unencumbered Balance of Appropriations | FY2018 46 | 2 |
| `supplemental_fund_by_class` | `percent` | Percent of Total of Obligations to Appropriations | Percent of Total Obligations to Appropriations | FY2018 46 | 2 |
| `supplemental_fund_by_class` | `percent` | Percent Total Obligations Appropriations | Percent of Total Obligations to Appropriations | FY2021 79, FY2023 85, FY2024 88, FY2025 88 | 40 |
| `supplemental_fund_by_class` | `percent` | Percent of Total Obligations Appropriations | Percent of Total Obligations to Appropriations | FY2022 79 | 10 |
| `supplemental_revenues` | `percent` | Percent Final Budget Collected | Percent of Final Budget Collected | FY2005 60, FY2006 62, FY2007 59, FY2011 34 and 85, FY2013 35 and 87, FY2014 87, FY2015 81, FY2016 81, FY2017 81, FY2018 79 | 229 |
| `supplemental_revenues_by_source` | `percent` | Percent Final Budget Collected | Percent of Final Budget Collected | FY2003 11, FY2005 10, FY2006 10, FY2007 10, FY2008 11, FY2009 to FY2011 15, FY2013 to FY2016 15, FY2018 15 | 436 |
| `supplemental_agency_by_class` | `obligations` | Obligations | Total Obligations | every page | 13,307 |
| `supplemental_fund_by_class` | `obligations` | Obligations | Total Obligations | every page | 1,878 |
| `supplemental_summary_activity` | `obligations` | Obligations | Total Obligations | FY2008 to FY2025, every page | 278 |
| `supplemental_summary_activity` | `obligations` | Obligations | Fiscal YYYY Total Obligations | FY2003 to FY2007, every page | 72 |

## Added rows by reading and by proof

| Reading | Rows |
| --- | --- |
| `direct` | 178,995 |

| Proof | Rows |
| --- | --- |
| `arithmetic` | 172,796 |
| `unchecked` | 4,654 |
| `acknowledged` | 1,545 |
