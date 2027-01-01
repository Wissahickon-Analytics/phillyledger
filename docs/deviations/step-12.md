# Step 12: deviations from the design

What step 12 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact numbers refer to
`docs/plans/step-12.md`.

- **No supplemental report is indexed by hand** (January 1, 2027, S12-B). The design had FY2003 to
  FY2006 come from held copies and the City's old `/reports/pdfs/` address, and had FY2007 to FY2009
  not found. Feed `151831` lists all 23 reports, FY2003 to FY2025 (fact 1), so the source
  `supplemental` is one catalog entry like that of the Budget in Brief. The quirks SUPCAP-Q02 and
  SUPOP-Q38, years that the old repo lacks, are facts of that repo and lose their lines in
  `coverage.tsv`. `test_supplemental_title_reads_the_23_titles` reads the feed's titles. Design
  sections 6.3, 13, 15, 16, 16.1, 17.3 and 18.
- **A supplemental title in a new form warns** (January 1, 2027, S12-B). A title that opens with the
  report's name and does not end in one `FY<YYYY>` is `NAMES_NO_PERIOD`, whose skip `plan_watch`
  reports, and not `UNRELATED`, which is silent. The reason was of tax pages alone. No member is
  added. `supplemental_period` reads the cover, and shares with `bib_period` the rule that all the
  years of page 1 must be one. Design section 3.2.
- **Capital statements print a fund banner** (January 1, 2027, S12-B). SUPCAP-Q12 said that they
  print none. A banner stands over every title of the 11 held copies (fact 4), and the list of
  statements reads the fund of each capital activity and prior year statement from it. No section of the design names
  the quirk.
- **The list of statements is written by a module of the tests** (January 1, 2027, S12-B). Step 11
  kept no script for its `pages.tsv`, and this list is made twice: on the held copies, and again on
  the City's files. So `tests/supp_reports.py` writes `files.tsv` and `pages.tsv`, and
  `test_the_list_is_what_the_contents_page_says` reads the archived reports with the same functions.
  It uses no table parser, since the later layers hold their parsers to the list. A run on the 11
  held copies gives the 512 published statements of fact 3, and 126 encumbrance statements. Three
  differences from the contents pages stand, all as printed: FY2015 pages 36 and 82, and FY2025
  page 81 (SUPOP-Q48 to Q50). No design section changes.
- **The City's files are archived, and the 11 held copies are theirs** (January 1, 2027, S12-B). The
  plan was written from held copies and left open whether they were the City's files.
  `docs/evidence/step-12/files.tsv` gives both shas of each, and `test_the_index_holds_the_23_reports`
  holds the index to it. Design section 16.1.
- **The list of statements holds 1,069 published ones, and five reports are pinned** (January 1,
  2027, S12-B). The 12 new reports add 557. The list gains one fund, the Parks &
  Recreation Program Facilities Fund of FY2012, and files a page that prints no captions when its
  schedule and its title are those of the page before (FY2019 page 82, SUPOP-Q72). What the City
  prints otherwise in FY2006, FY2013, FY2015, FY2019 and FY2025 is pinned in `PRINTED_SO`.
  `test_the_list_is_what_the_contents_page_says` now runs once for each report, since the whole takes
  about four minutes. No design section changes.
- **Five facts of the plan do not hold for the 12 new reports** (January 1, 2027, S12-B). The capital
  subtotal leaves out the reporting year in FY2006 and FY2016 too. Merged is subtracted in the prior
  years' activity of FY2019, and not added as from FY2015. The Grants agency statement of FY2018 has
  six columns. U+2010 is a minus in four amounts, and not in percents alone. More captions name a
  wrong year than those of FY2022. `docs/evidence/step-12/eras.md` has the pages, and the layer that
  reads each table takes it from there. The eras of design section 6.1 change with that layer.
