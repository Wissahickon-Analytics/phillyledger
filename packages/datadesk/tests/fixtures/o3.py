from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class O3Run:
    edition: str
    pages: tuple[int, ...]
    rows: int
    era: str


# Shape 2 of docs/plans/step-08.md: the six editions of fact 21, then FY2023 Q3 for the first
# sub-blocks of the Managing Director, FY2025 Q4 for the modern year-end form and the names of
# FY2025, and FY2026 Q3 for a note line with no mark and the sub-blocks of Public Safety.
RUNS_TO_FY2026 = (
    O3Run("qcmr:2014-06-30:none", tuple(range(28, 43)), 280, "year_end"),
    O3Run("qcmr:2014-09-30:none", tuple(range(28, 40)), 280, "in_year"),
    O3Run("qcmr:2016-09-30:none", tuple(range(26, 38)), 284, "in_year"),
    O3Run("qcmr:2016-12-31:none", tuple(range(28, 40)), 284, "in_year"),
    O3Run("qcmr:2018-03-31:none", tuple(range(26, 36)), 236, "in_year"),
    O3Run("qcmr:2021-09-30:none", tuple(range(25, 33)), 208, "in_year"),
    O3Run("qcmr:2023-03-31:none", tuple(range(23, 31)), 216, "in_year"),
    O3Run("qcmr:2025-06-30:none", tuple(range(22, 28)), 220, "year_end"),
    O3Run("qcmr:2026-03-31:none", tuple(range(24, 33)), 244, "in_year"),
)
RUNS = (
    *RUNS_TO_FY2026,
    O3Run("qcmr:2026-09-30:none", tuple(range(23, 32)), 244, "in_year"),
)
# S8-J: the canary's second edition, FY2026 Q4, so that it serves Table O-3 of both. Its pages
# stay out of RUNS, whose counts the suites of S8-C pin.
CANARY_RUN = O3Run("qcmr:2026-06-30:none", tuple(range(23, 30)), 244, "year_end")


@dataclass(frozen=True, slots=True)
class O3ScanRun:
    edition: str
    pages: tuple[int, ...]
    turn: int
    era: str
    rows: int | None


# S8-H: four of the 26 scans, read from their archived Textract envelopes. FY2008 Q1 stands
# upright (turn 0), prints "Full-Time Positions (1)", OCR reads "Hlth." as "Hith." on page 32 and
# the comma of its title's date as a point on pages 25, 27 and 33. FY2011 Q3 is the in-year form
# on its side, and FY2012 Q4 the year-end form, with Chronic Disease Control. The three print
# Streets' five divisions in italics, "(See footnote above)" under three of them, and Sanitation
# apart (fact 21). FY2013 Q1 prints the Non-Rep/Exempt Compensation Package as a block of its
# heading and Class 100 Total alone, on page 36. `rows` is None for an edition whose words build
# no table.
SCAN_RUNS = (
    O3ScanRun("qcmr:2007-09-30:none", tuple(range(25, 36)), 0, "in_year", 292),
    O3ScanRun("qcmr:2011-03-31:none", tuple(range(20, 32)), 90, "in_year_qualified", 316),
    O3ScanRun("qcmr:2012-06-30:none", tuple(range(20, 37)), 90, "year_end", 320),
    O3ScanRun("qcmr:2012-09-30:none", tuple(range(23, 37)), 90, "in_year_qualified", 318),
)
# Table O-3 of FY2008 Q2 (docs/plans/panel-fy2008.md). It is held until the panel's records are in,
# so it stays out of SCAN_RUNS, whose editions release.
HELD_SCAN_RUN = O3ScanRun("qcmr:2007-12-31:none", tuple(range(22, 33)), 0, "in_year", 296)
