# What the 23 supplemental reports print

Measured on January 1, 2027 for S12-B, on the City's files that `files.tsv` lists. `pages.tsv` has
each page's statements. This file is for the layers that read the tables: it holds what the 12
reports that the plan had not seen, FY2006 to FY2009, FY2011 to FY2014 and FY2016 to FY2019, add to
the facts of `docs/plans/step-12.md`. Its values come from throwaway probes, and a later layer
measures them again with the parser. Pages are PDF pages.

## The published statements

A statement is one schedule of one fund, however many pages it takes. The 1,069 fill 2,227 lines of
`pages.tsv`, one for each page they stand on. The 269 encumbrance statements are in the file and not in
this table. They are Exhibit I-C, the General Fund's Schedule I-D-5 and the `-4` schedule of each
other operating fund. The schedules I-D-4, II-A-2 and II-A-4 are published tables.

| Report | I-A | by source | net revenue | I-B | fund by class | agency by class | II-A | capital activity | prior years | all |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FY2003 | 1 | 1 | 11 | 1 | 11 | 11 | 1 | 2 | 2 | 41 |
| FY2004 | 1 | 1 | 11 | 1 | 11 | 11 | 1 | 2 | 2 | 41 |
| FY2005 | 1 | 1 | 11 | 1 | 11 | 11 | 1 | 2 | 2 | 41 |
| FY2006 | 1 | 1 | 12 | 1 | 12 | 12 | 1 | 2 | 2 | 44 |
| FY2007 | 1 | 1 | 12 | 1 | 12 | 12 | 1 | 2 | 2 | 44 |
| FY2008 | 1 | 1 | 12 | 1 | 12 | 12 | 1 | 2 | 2 | 44 |
| FY2009 | 1 | 1 | 14 | 1 | 14 | 14 | 1 | 2 | 2 | 50 |
| FY2010 | 1 | 1 | 14 | 1 | 13 | 13 | 1 | 2 | 2 | 48 |
| FY2011 | 1 | 1 | 13 | 1 | 13 | 13 | 1 | 2 | 2 | 47 |
| FY2012 | 1 | 1 | 14 | 1 | 14 | 14 | 1 | 2 | 2 | 50 |
| FY2013 | 1 | 1 | 13 | 1 | 13 | 13 | 1 | 2 | 2 | 47 |
| FY2014 | 1 | 1 | 13 | 1 | 13 | 13 | 1 | 2 | 2 | 47 |
| FY2015 | 1 | 1 | 13 | 1 | 13 | 13 | 1 | 2 | 1 | 46 |
| FY2016 | 1 | 1 | 13 | 1 | 13 | 13 | 1 | 2 | 1 | 46 |
| FY2017 | 1 | 1 | 13 | 1 | 13 | 13 | 1 | 2 | 1 | 46 |
| FY2018 | 1 | 1 | 13 | 1 | 13 | 13 | 1 | 2 | 1 | 46 |
| FY2019 | 1 | 1 | 13 | 1 | 13 | 13 | 1 | 2 | 1 | 46 |
| FY2020 | 1 | 2 | 13 | 1 | 13 | 13 | 1 | 2 | 1 | 47 |
| FY2021 | 1 | 1 | 13 | 1 | 13 | 13 | 1 | 2 | 1 | 46 |
| FY2022 | 1 | 1 | 13 | 1 | 13 | 13 | 1 | 2 | 1 | 46 |
| FY2023 | 1 | 2 | 14 | 1 | 14 | 14 | 1 | 2 | 1 | 50 |
| FY2024 | 1 | 2 | 15 | 1 | 15 | 15 | 1 | 2 | 1 | 53 |
| FY2025 | 1 | 2 | 15 | 1 | 15 | 15 | 1 | 2 | 1 | 53 |
| All | 23 | 27 | 298 | 23 | 297 | 297 | 23 | 46 | 35 | 1,069 |

The Parks & Recreation Program Facilities Fund prints in FY2012 alone (I-N-1 to I-N-3, pages 76 to
78). Its registry id is `phl_fund_parks_recreation_programs`.

## The files

All 23 have a text layer, and no word is `(cid:`. The 11 held copies are the City's files, byte for
byte. FY2005 to FY2019 and FY2021 turn 6 to 22 of their pages. No page needs OCR: the 55 pages with
no word print the City's seal, but for page 9 of FY2009 and FY2010, the director's letter.

## What moves between the reports

| Fact | Where | Quirk |
| --- | --- | --- |
| The activity summary has five columns to FY2007 and seven from FY2008. | page 7 of FY2006 and FY2007, page 8 of FY2008 | |
| An agency statement of six columns, with no expenditures. | Grants, FY2018 pages 53 to 56 | SUPOP-Q75 |
| FAMIS and the adjustments print once. | FY2021 pages 75 and 76 | SUPOP-Q15 |
| Two or three statements share a page. | FY2003 to FY2007 | SUPOP-Q03 |
| A page goes on with no captions. | FY2019 page 82 | SUPOP-Q72 |
| Capital activity has the project number between the label and the nine money columns. | FY2011 to FY2016, every page of the Capital Projects Funds | SUPCAP-Q14 |
| The capital summary's subtotal leaves out the reporting year. | FY2006 and FY2016, beside FY2020 to FY2024. FY2006 alone has a merged amount in its year, and leaves it out too | SUPCAP-Q29 |
| Merged is obligations less available in the capital summary. | from FY2015; available less obligations before | SUPCAP-Q48 |
| Merged is added in prior years' activity. | FY2015 to FY2018 and from FY2020. It is subtracted to FY2014 **and in FY2019**, where 642 rows hold so | SUPCAP-Q48 |
| The rows of the Industrial and Commercial Development Fund in the capital summary have budget years. | to FY2014; `N/A*` in FY2016, FY2017 and FY2019; FY2018 prints none | |
| A percent prints with `%`. | from FY2015, and bare beside it in the same reports | |

## Captions

The plan's rule for a revenue column, a year over it or its words, holds on 306 of the 308 revenue
pages of the 12 reports. FY2007 page 52 and FY2014 page 47 print a wrong year or none (SUPOP-Q73).
`FISCAL` is in capitals on five pages. FY2008 page 76 and FY2009 page 84 print neither `Original`
nor `Final`, as FY2010 page 82 does (SUPOP-Q74). FY2006 page 42 and FY2007 page 40 print `Actual
(1)`.

More captions name the year before than the plan lists, in held reports too: SUPOP-Q78 for activity,
SUPCAP-Q46 for capital.

## Glyphs and marks

- A lone U+2010 is a dash in eight reports, not two: FY2013 (548 words), FY2014 (693), FY2015
  (1,609), FY2016 (1,543), FY2017 (1,567), FY2018 (1,974), FY2019 (5,572) and FY2021 (5,928), labels
  and schedule ids included.
- It touches a number in eleven value cells, and four of those are amounts (SUPOP-Q77). So call 5 of
  the plan decides three signs that the row's difference confirms, and not two percents alone.
- A letter is glued to an adjustment in FY2006 (11, `(193,800.00)(B)`) and FY2007 (16), as in
  FY2003 to FY2005, and never later. After a positive adjustment it is a word of its own,
  `35,000.00 (B)`.
- No amount of the 12 reports is split into pieces. One of a held report is, beside the six of FY2025
  page 11: FY2020 page 12 prints `1 ,737,957,000.00` as two words (SUPOP-Q80).
- FY2014 pages 103 and 109 each print one line twice in the same place (SUPCAP-Q50). FY2014 page 93
  prints stray commas. Six activity rows print stray dashes (SUPOP-Q76), and so does one subtotal of
  prior years' activity in each report of FY2007 to FY2012 (SUPCAP-Q47).
- The folio's digits stand on the baseline of the last one or two rows of a landscape capital page
  in FY2008, FY2009 and FY2011, as in FY2010.
- A money cell can be blank with no dash, mostly on revenue pages 20, 21, 49 and 50 of FY2016 to
  FY2019.

## Rows that do not give their own relation

Printed so, by the probe, in the 12 reports. Each needs an acknowledgment or a cause at its own
layer.

| Table | Report and pages |
| --- | --- |
| Net revenue, increase | FY2006 62 (2 rows, off by 21,200.00); FY2009 19 to 22 and 24 (8); FY2011 19; FY2013 62 (3, 921,146.90); FY2016 17, 20, 59 (2) and 66; FY2017 21 and 51 (2, 30,000.00); FY2018 49, 50 and 51; FY2019 49, 50 and 51 |
| Activity summary, unencumbered | FY2012 12 (3, off by 136,000.00, the Parks fund's whole budget) |
| Fund by class, unencumbered | FY2016 34 (2, 10,000.00 each way) |
| Agency by class | FY2009 89 and 90 (40,000.00); FY2011 63 (3,726,402.30 of obligations); FY2016 83 and 84 (1,194,613.81); FY2017 28 and 30 |
| Capital activity | FY2007 103 (2, 8,000,000.00 of final authorizations); FY2013 106 and 107 (1,580,000.00 of net available) |
| Prior years' activity | the totals and rows of SUPCAP-Q49 |

Two more need a reading. FY2018 page 43 prints the encumbrances of HealthChoices as its
appropriations (SUPOP-Q79). FY2008 page 76 prints 82,455,878.08 as the Water Residual fund's actual,
and Exhibit I-A prints 81,878,150.08. FY2009 prints the first as its prior actual.
