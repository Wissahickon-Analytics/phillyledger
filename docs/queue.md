# The queue

The pieces that a run under the standing go takes, in the owner's order (`CLAUDE.md`, "The
standing go"). A piece is a build step of `docs/design.md` section 15 or a named plan under
`docs/plans/`. A run takes the first piece that is not landed. The pull request that lands a piece
sets its state here. The owner changes the order by editing this file, or by telling a session to.

The order below is the hub's proposal of December 22, 2026. He lands it with the pull request
that adds this file, and he has not been asked about it piece by piece.

| # | Piece | Plan | State |
|---|---|---|---|
| 1 | Table O-3 of FY2008 Q1: the 45 blank cells he signed | `docs/plans/fy2008-q1-o3-cells.md`, written and reviewed by Codex, on the branch `step-08/p-o3-fy2008-q1`, which is not on GitHub | not built |
| 2 | The panel reading of design section 16.6: the readers, the read files, the classifier as a `datadesk` command, the rule, the grades in the release and the scores | `docs/plans/panel-readings.md`, not written | not planned. It stops once, on the page he approves (stop 7) |
| 3 | What the panel can settle in the FY2008 scans: A009, A013 and A063 of the cash tables, and the numbers behind the sums that fail in the three gates decision 48 still holds | not written | not planned |
| 4 | What else holds those three gates, which the panel does not read: the rows of Table O-2 of FY2008 Q1 that do not bind, its eight blank cells of `Information Mayors Office`, and the headings of FY2008 Q2 that OCR misread (`docs/plan-notes.md`) | not written | not planned |
| 5 | The FY2007 reports (decision 43) | not written | not planned |
| 6 | Step 9, monthly City and School collections | `docs/plans/step-09.md`, not written | not started |
| 7 | Step 10 | `docs/plans/step-10.md`, not written | not started |
| 8 | Step 11 | `docs/plans/step-11.md`, not written | one of its four tables is released |
| 9 | Step 12 | `docs/plans/step-12.md`, not written | not started |

The plan of piece 1 was written before decisions 52 and 53. It keeps each stop with the owner,
it gives the number 52 to the row of his sign-off of the 45, which now takes the next free
number, and its list of files lacks this one. A run revises the plan for the three before the
build, and Codex reads the revision.

Pull request 121, the untested readings of decision 51, is not in the queue. It was built before
the standing go, and it landed on December 22, 2026 with release `2026.12.24`, each on his word.
Piece 1 builds on it.

Step 13 is not in the queue. It holds the first public release, which is his.
