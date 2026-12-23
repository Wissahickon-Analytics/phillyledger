### 16.6 The panel reading (decision 52)

Decision 52 takes the owner out of the reading of a scanned cell. A panel of readers reads the
cell, code picks the value, and the release says how sure the reading is. The owner saw the five
lines that the decision's row quotes, and not these clauses. The clauses are the hub's write-up of
December 22, 2026, and no run has tested one of them. The plan of the panel piece,
`docs/plans/panel-readings.md`, turns them into types, checks and release columns.

He saw "every cell publishes with a grade". Clause 10 says less. The rule gives a cell its value
and changes no gate, so an edition whose gate fails for another reason stays held.

1. The cells. The rule reads the number of every cell of a scanned page that needs a record
   before its edition's gate passes, and of every cell that a null reading leaves blank. A heading
   or a row label that OCR misread is not its subject. A cell that the owner signed keeps his
   record (clause 9), and a cell that the catalog withholds stays withheld.
2. The readers. At least three models of at least two vendors read the crop of the cell, each more
   than once: `gpt-6.3-astra`, `claude-opus-5-6` and a third that the plan names. A read is blind:
   the reader sees the crop and is told no sum, no other read, no other report and no candidate.
   The digit classifier, as a `datadesk` command, scores each glyph from the ink alone. What OCR
   read counts as one more read.
3. The read files. Each read is one row of a data file in the repository: the cell, the reader,
   the run, the text it read, and each glyph it left open. A test pins the sha256 of each file, as
   one pins each list under `docs/evidence/signed/`. No read is kept in a cache alone.
4. The candidates. A value is a candidate when a read gave it, or when it fits a read at every
   glyph but the ones that read left open. A sum adds no candidate and opens no glyph (hard rule
   4). So where no read leaves a glyph open, no sum changes it. The second open question below
   asks whether the classifier's score is a read that can leave one open.
5. The checks. Code evaluates every result that reads the cell with each candidate in its place,
   and looks for another report that prints the same figure. The plan says which reports count:
   one that prints the same period's figure from a text layer, or from a scanned cell that the
   rule settled without this one.
6. The grade. Code gives each cell with a candidate one grade, the first of these three that
   holds, and no model and no person writes one. In the first two, no result that reads the cell
   fails with the value.
   - `proven`: one passing sum reads the cell and stands alone, as section 16.4 asks of a
     correction's proof: it reads no untested cell and no other cell whose own grade needs a
     sum. Its bound is zero, or the cell has another candidate and the sum fails with each other
     candidate in the cell's place.
   - `agreed`: one candidate alone has this support: another report prints it for the same
     figure, or every blind read gave it with no glyph left open.
   - `uncertain`: any other cell. Its value is the candidate that the rule ranks first: by the sums
     that pass with it, then by another report, then by the blind reads, then by the classifier's
     score. The plan fixes the order that breaks a tie on all four, so the same read files always
     give the same value. The release lists the other candidates beside it.

   In the words of hard rule 4, the rule settles a cell that is `proven` or `agreed`, and it does
   not settle one that is `uncertain`. A cell with no candidate stays blank.
7. The reason. Code writes the reason of each record that the rule writes, from the read files and
   the check results, and a test rebuilds every such reason and compares it. A plan, a pull
   request and this design cite the files and do not restate what a reader read or what a sum
   showed. Four sentences that the hub gave the owner on December 22, 2026 about what a reader or
   a sum read were false, and each was written by hand (entry 132 of
   `docs/deviations/step-08.md`).
8. The scores. Before the rule decides a cell, the panel reads the scanned cells whose digits an
   exact sum already proves, with those sums kept from the rule. The plan splits those cells in
   two before any read. It sets the thresholds of clause 6 on one half: how many reads there are,
   and what `agreed` asks. The score page gives, for each reader and for the rule, the share it
   got right on the other half, by grade and by pair of digits. The release's note on its
   uncertain cells gives the measured share.
9. The owner's part. He approves the rule and its thresholds once, on the score page of the first
   batch. That page is stop 7 of the standing go, and no reading that the rule decides is released
   before he approves it. After it no cell waits for him. A record of his own on a cell wins over
   the panel's, so he may overturn any cell. A cell he has signed keeps its record and its
   value, and takes no grade. Its proof follows the sums, as it does today, and a sentence of its
   reason that a later reading makes false is corrected as `docs/plans/README.md` says.
10. The release. Each cell with a candidate takes a value in its table, with its grade, with what
    OCR read in `printed`, and for an uncertain cell with the other candidates. An edition is still
    released only when its gate passes. So a `BLOCK` sum that fails with every candidate, a row that
    does not bind or a heading that OCR misread holds its edition as before. The dataset's notes
    count each grade. The plan maps the grades onto the `reading` and `proof` columns and changes
    each pinned list that it must, with this design (hard rule 6).

The clauses leave four things open. The plan settles each from a run, and each goes on the page
that he approves.

- The third reader, and how many reads each reader gives.
- What leaves a glyph open: a reader's own mark alone, or also a classifier score for another
  digit above a threshold that the score page sets. Only an open glyph can take a digit that no
  read gave. P44 of `docs/plans/fy2008-cash.md` is a cell that turns on this.
- Whether a sum of a scanned page that fails with every candidate takes an acknowledgment that
  the rule writes. Until one does, such a sum at `BLOCK` holds its edition.
- Whether the panel reads again the cells he signed, and what a difference does.

