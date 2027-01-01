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
