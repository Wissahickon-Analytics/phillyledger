# Step 7: deviations from the design

What step 7 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact, shape and answer numbers refer
to `docs/plans/step-07.md`.

- **Four decisions on the older editions** (December 5, 2026, the Plan run). The check of
  step 7 counted 75 editions before FY2026 Q4 and a whole report for FY2009 Q4 were known. The
  City's feed lists no report for June 30, 2009, and the Wayback Machine holds the City's file
  (fact 2). The owner chose "Index it: 76 and 75 (Recommended)" (answer 3, decision 29), so
  the check now reads "76 editions parse and 75 release". In the old repo's Textract responses,
  322 of 16,532 number words are under the confidence floor (fact 12), and design section 9
  has the owner write each reading. He chose "Agent reads, you check (Recommended)" (answer 4,
  decision 30). Decision 13 lets no reading change a digit (fact 20), and for a cell whose
  crop shows other digits than Textract read he chose "No value for that cell (Recommended)"
  (answer 5, decision 31). FY2021 Q1 prints Office of Education's June 30, 2020 counts as the
  prior year of Office of Children and Families (fact 22). Asked about every such cell from
  FY2008 to FY2021, he answered "Leave them out" (answer 6, decision 32), as decision 23 did
  for 36 cells. This pull request changes design sections 15 and 16. The pull requests that
  build these, S7-A, S7-C, S7-E and S7-F, change sections 2.2, 3.2, 4.2, 6.3 and 9.
