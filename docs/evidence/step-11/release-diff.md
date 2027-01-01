# What the release of step 11 adds

The dry run of `datadesk release 2027.01.01` on top of release `2026.12.31.2`, on January 1, 2027,
at `6c9cb0bc`. The diff's sha is
`46decdd5050975629e5c7e6ea7169fad626f45a6c7f201cfd1586df8127d70fe`.

It adds one dataset, `bib_fund_statements`: 103,062 rows of 19 adopted books, 52,224 of the fund
summaries and 50,838 of the revenue schedules. The plan's probe had 30 more, 24 in FY2016
and 6 in FY2027. `docs/deviations/step-11.md` says which lines they were.

No row is removed, and no value, entity or key changes. Each file of the twelve released datasets
comes out with the bytes of release `2026.12.31.2`, so no label, period, proof or reading of their
669,199 rows changes either. Their notes in `manifest.json` change in two sentences: the count that
the uncertain note gives of the panel's own batches, which batch 9 moves from 266 of 316 to 271 of
321, and the wording of the note on a cell with no value.

## Added rows by edition

| Edition | Fund summaries | Revenue schedules | Added rows |
| --- | --- | --- | --- |
| `bib:2009-06-30:adopted` | 2,880 | 2,802 | 5,682 |
| `bib:2010-06-30:adopted` | 2,880 | 2,796 | 5,676 |
| `bib:2011-06-30:adopted` | 2,880 | 2,772 | 5,652 |
| `bib:2012-06-30:adopted` | 2,880 | 2,826 | 5,706 |
| `bib:2013-06-30:adopted` | 2,790 | 2,808 | 5,598 |
| `bib:2014-06-30:adopted` | 2,604 | 2,730 | 5,334 |
| `bib:2015-06-30:adopted` | 2,772 | 2,658 | 5,430 |
| `bib:2016-06-30:adopted` | 2,772 | 2,640 | 5,412 |
| `bib:2017-06-30:adopted` | 2,520 | 2,604 | 5,124 |
| `bib:2018-06-30:adopted` | 2,436 | 2,706 | 5,142 |
| `bib:2019-06-30:adopted` | 2,352 | 2,616 | 4,968 |
| `bib:2020-06-30:adopted` | 2,610 | 2,586 | 5,196 |
| `bib:2021-06-30:adopted` | 2,610 | 2,568 | 5,178 |
| `bib:2022-06-30:adopted` | 2,610 | 2,550 | 5,160 |
| `bib:2023-06-30:adopted` | 2,784 | 2,580 | 5,364 |
| `bib:2024-06-30:adopted` | 2,868 | 2,670 | 5,538 |
| `bib:2025-06-30:adopted` | 2,958 | 2,628 | 5,586 |
| `bib:2026-06-30:adopted` | 2,958 | 2,622 | 5,580 |
| `bib:2027-06-30:adopted` | 3,060 | 2,676 | 5,736 |
| All 19 | 52,224 | 50,838 | 103,062 |

## Added rows by reading and by proof

| Reading | Rows |
| --- | --- |
| `direct` | 103,043 |
| `reviewed` | 8 |
| `panel_proven` | 6 |
| `panel_agreed` | 3 |
| `panel_uncertain` | 2 |

| Proof | Rows |
| --- | --- |
| `arithmetic` | 61,844 |
| `ocr_arithmetic` | 22,769 |
| `unchecked` | 17,984 |
| `acknowledged` | 465 |
