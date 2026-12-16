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
RUNS = (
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
