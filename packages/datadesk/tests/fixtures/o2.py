from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class O2Run:
    edition: str
    pages: tuple[int, ...]
    rows: int
    era: str


RUNS_TO_FY2026 = (
    O2Run("qcmr:2014-03-31:none", (26, 27), 95, "nine"),
    O2Run("qcmr:2014-06-30:none", (26, 27), 95, "year_end"),
    O2Run("qcmr:2014-09-30:none", (26, 27), 96, "nine"),
    O2Run("qcmr:2014-12-31:none", (24, 25), 96, "nine"),
    O2Run("qcmr:2015-03-31:none", (26, 27), 96, "nine"),
    O2Run("qcmr:2015-06-30:none", (26, 27), 96, "year_end"),
    O2Run("qcmr:2015-09-30:none", (20, 21), 98, "nine"),
    O2Run("qcmr:2015-12-31:none", (19, 20), 98, "nine"),
    O2Run("qcmr:2016-03-31:none", (19, 20), 98, "nine"),
    O2Run("qcmr:2016-06-30:none", (24, 25), 98, "year_end"),
    O2Run("qcmr:2016-09-30:none", (24, 25), 96, "nine"),
    O2Run("qcmr:2016-12-31:none", (26, 27), 98, "nine"),
    O2Run("qcmr:2017-03-31:none", (26, 27), 98, "nine"),
    O2Run("qcmr:2017-06-30:none", (26, 27), 98, "year_end"),
    O2Run("qcmr:2017-09-30:none", (26, 27), 89, "nine"),
    O2Run("qcmr:2017-12-31:none", (26, 27), 87, "nine"),
    O2Run("qcmr:2018-03-31:none", (24, 25), 87, "nine"),
    O2Run("qcmr:2018-06-30:none", (24, 25), 87, "year_end"),
    O2Run("qcmr:2018-09-30:none", (26, 27), 88, "nine"),
    O2Run("qcmr:2018-12-31:none", (24, 25), 88, "nine"),
    O2Run("qcmr:2019-03-31:none", (24, 25), 88, "nine"),
    O2Run("qcmr:2019-06-30:none", (26, 27), 88, "year_end"),
    O2Run("qcmr:2019-09-30:none", (28, 29), 84, "nine"),
    O2Run("qcmr:2019-12-31:none", (26, 27), 84, "nine"),
    O2Run("qcmr:2020-03-31:none", (20, 21), 84, "nine"),
    O2Run("qcmr:2020-06-30:none", (21, 22), 84, "year_end"),
    O2Run("qcmr:2020-09-30:none", (22, 23), 83, "nine"),
    O2Run("qcmr:2020-12-31:none", (24, 25), 83, "nine"),
    O2Run("qcmr:2021-03-31:none", (24, 25), 83, "nine"),
    O2Run("qcmr:2021-06-30:none", (23, 24), 83, "year_end"),
    O2Run("qcmr:2021-09-30:none", (23, 24), 81, "nine"),
    O2Run("qcmr:2021-12-31:none", (22, 23), 81, "nine"),
    O2Run("qcmr:2022-03-31:none", (23, 24), 81, "nine"),
    O2Run("qcmr:2022-06-30:none", (24, 25), 81, "year_end"),
    O2Run("qcmr:2022-09-30:none", (22, 23), 84, "nine"),
    O2Run("qcmr:2022-12-31:none", (22, 23), 84, "nine"),
    O2Run("qcmr:2023-03-31:none", (21, 22), 84, "nine"),
    O2Run("qcmr:2023-06-30:none", (21, 22), 84, "year_end"),
    O2Run("qcmr:2023-09-30:none", (21, 22), 84, "nine"),
    O2Run("qcmr:2023-12-31:none", (21, 22), 84, "nine"),
    O2Run("qcmr:2024-03-31:none", (20, 21), 84, "nine"),
    O2Run("qcmr:2024-06-30:none", (21, 22), 84, "year_end"),
    O2Run("qcmr:2024-09-30:none", (20, 21), 86, "nine"),
    O2Run("qcmr:2024-12-31:none", (21, 22), 86, "nine"),
    O2Run("qcmr:2025-03-31:none", (20, 21), 86, "nine"),
    O2Run("qcmr:2025-06-30:none", (20, 21), 86, "year_end"),
    O2Run("qcmr:2025-09-30:none", (20, 21, 22), 92, "nine"),
    O2Run("qcmr:2025-12-31:none", (21, 22, 23), 92, "nine"),
    O2Run("qcmr:2026-03-31:none", (21, 22, 23), 91, "nine"),
    O2Run("qcmr:2026-06-30:none", (21, 22), 91, "year_end"),
)
RUNS = (*RUNS_TO_FY2026, O2Run("qcmr:2026-09-30:none", (20, 21, 22), 88, "nine"))
