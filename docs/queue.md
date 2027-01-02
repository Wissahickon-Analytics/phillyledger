# The queue

The pieces that a run under the standing go takes, in the owner's order (`CLAUDE.md`, "The
standing go"). A piece is a build step of `docs/design.md` section 15 or a named plan under
`docs/plans/`. A run takes the first piece that is not landed. The pull request that lands a piece
sets its state here. The owner changes the order by editing this file, or by telling a session to.

The order below is the hub's proposal of December 22, 2026. He lands it with the pull request
that adds this file, and he has not been asked about it piece by piece.

Pieces 3 and 4 were first cut by the kind of work, the numbers that the panel reads and then the
rest, across all three tables that were held. The plan of piece 3 cuts them by report
(`docs/plans/panel-fy2008.md`, "The cut").

The plan of piece 5 cuts it in two by the print of the scans, so that the two clean reports of
2006 are released before the two worn reports of 2007 are read (`docs/plans/fy2007.md`, "The
cut"). Piece 5b is the second half.

On December 28, 2026 the owner chose to go on with all four FY2007 reports. If a table of the reports of
2007 cannot be read, its quarters of 2006 stay out of the public release (decision 60).

The owner added piece 5a on December 27, 2026, right after the reports of 2006. His yes covers saving
the report to the archive bucket, its private release and its merge once it passes.

| # | Piece | Plan | State |
|---|---|---|---|
| 1 | Table O-3 of FY2008 Q1: the 45 blank cells he signed | `docs/plans/fy2008-q1-o3-cells.md` | landed, release `2026.12.25` |
| 2 | The panel reading of design section 16.6: the readers, the read files, the classifier as a `datadesk` command, the rule, the grades in the release and the scores | `docs/plans/panel-readings.md` | landed, release `2026.12.26` |
| 3 | Tables O-2 and O-3 of FY2008 Q2: the headings that OCR misread and every number that the panel reads | `docs/plans/panel-fy2008.md` | landed, release `2026.12.27`, pull requests 128, 129 and 131 |
| 4 | Table O-2 of FY2008 Q1, the last gate that decision 48 holds: the six shaded rows that do not bind, the 50 shaded cells that OCR read no word in, eight of them in `Information Mayors Office`, and the 351 cells for the panel | `docs/plans/fy2008-q1-o2.md` | landed with no release, pull request 132. The table stays unpublished (decision 59) |
| 5 | The FY2007 reports (decision 43): the four files, the forms, and the tables of the two reports of 2006 | `docs/plans/fy2007.md` | landed, release `2026.12.28`, pull requests 133 and 134 |
| 5a | The report for September 30, 2026 (FY2027 Q1), 8 of whose 29 fonts do not say which characters they draw (QPOS-Q38): the names of their glyphs, its four tables and the rows of Table O-2 that changed | `docs/plans/fy2027-q1.md` | landed, release `2026.12.29`, pull requests 136 and 137 |
| 5b | The tables of the two reports of 2007, the end of the comparison of two word sources (decision 65), and the 240 counts of FY2013 that decision 64 takes out of Table P-1 | `docs/plans/fy2007.md` | landed, release `2026.12.30`, pull requests 139, 140, 143 and 144 |
| 6 | Step 9, monthly City and School collections | `docs/plans/step-09.md` | landed, release `2026.12.31`, pull requests 145, 146, 147 and 148 |
| 7 | Step 10, the five tax families | `docs/plans/step-10.md` | landed, release `2026.12.31.2`, pull requests 150, 151, 152 and 153 |
| 8 | Step 11 | `docs/plans/step-11.md` | landed, release `2027.01.01`, pull requests 155, 156 and 157 |
| 9 | Step 12, in two pieces: 9a, the six operating tables, and 9b, the three capital tables | `docs/plans/step-12.md` | 9a is built and waits for its review and its release. 9b starts from `main` after it |

Pull request 121, the untested readings of decision 51, is not in the queue. It was built before
the standing go, and it landed on December 22, 2026 with release `2026.12.24`, each on his word.
Piece 1 builds on it.

Step 13 is not in the queue. It holds the first public release, which is his.
