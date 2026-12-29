from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class P1Run:
    edition: str
    commentary: int | None
    grid: tuple[int, int]
    rows: int


OLDER_RUNS = (
    P1Run("qcmr:2014-03-31:none", None, (43, 44), 61),
    P1Run("qcmr:2014-06-30:none", None, (47, 48), 61),
    P1Run("qcmr:2014-09-30:none", None, (43, 44), 61),
    P1Run("qcmr:2014-12-31:none", None, (41, 42), 61),
    P1Run("qcmr:2015-03-31:none", None, (43, 44), 61),
    P1Run("qcmr:2015-06-30:none", None, (39, 40), 61),
    P1Run("qcmr:2015-09-30:none", None, (36, 37), 62),
    P1Run("qcmr:2015-12-31:none", None, (35, 36), 62),
    P1Run("qcmr:2016-03-31:none", None, (35, 36), 62),
    P1Run("qcmr:2016-06-30:none", None, (37, 38), 62),
    P1Run("qcmr:2016-09-30:none", None, (41, 42), 65),
    P1Run("qcmr:2016-12-31:none", None, (43, 44), 65),
    P1Run("qcmr:2017-03-31:none", None, (43, 44), 65),
    P1Run("qcmr:2017-06-30:none", None, (39, 40), 65),
    P1Run("qcmr:2017-09-30:none", None, (41, 42), 66),
    P1Run("qcmr:2017-12-31:none", None, (41, 42), 66),
    P1Run("qcmr:2018-03-31:none", None, (39, 40), 66),
    P1Run("qcmr:2018-06-30:none", None, (37, 38), 66),
    P1Run("qcmr:2018-09-30:none", None, (41, 42), 60),
    P1Run("qcmr:2018-12-31:none", None, (39, 40), 60),
    P1Run("qcmr:2019-03-31:none", None, (39, 40), 60),
    P1Run("qcmr:2019-06-30:none", None, (39, 40), 60),
    P1Run("qcmr:2019-09-30:none", None, (43, 44), 59),
    P1Run("qcmr:2019-12-31:none", None, (41, 42), 59),
    P1Run("qcmr:2020-03-31:none", None, (34, 35), 59),
    P1Run("qcmr:2020-06-30:none", None, (32, 33), 59),
    P1Run("qcmr:2020-09-30:none", None, (34, 35), 58),
    P1Run("qcmr:2020-12-31:none", None, (36, 37), 58),
    P1Run("qcmr:2021-03-31:none", None, (36, 37), 58),
    P1Run("qcmr:2021-06-30:none", None, (33, 34), 58),
)
RUNS_TO_FY2026 = (
    P1Run("qcmr:2021-09-30:none", None, (35, 36), 58),
    P1Run("qcmr:2021-12-31:none", None, (34, 35), 58),
    P1Run("qcmr:2022-03-31:none", None, (35, 36), 56),
    P1Run("qcmr:2022-06-30:none", 34, (35, 36), 56),
    P1Run("qcmr:2022-09-30:none", 34, (35, 36), 58),
    P1Run("qcmr:2022-12-31:none", 34, (35, 36), 58),
    P1Run("qcmr:2023-03-31:none", 33, (34, 35), 58),
    P1Run("qcmr:2023-06-30:none", 31, (32, 33), 58),
    P1Run("qcmr:2023-09-30:none", 32, (33, 34), 57),
    P1Run("qcmr:2023-12-31:none", None, (32, 33), 57),
    P1Run("qcmr:2024-03-31:none", 31, (32, 33), 57),
    P1Run("qcmr:2024-06-30:none", 31, (32, 33), 59),
    P1Run("qcmr:2024-09-30:none", 32, (33, 34), 58),
    P1Run("qcmr:2024-12-31:none", 33, (34, 35), 58),
    P1Run("qcmr:2025-03-31:none", 32, (33, 34), 58),
    P1Run("qcmr:2025-06-30:none", 30, (31, 32), 58),
    P1Run("qcmr:2025-09-30:none", 34, (35, 36), 63),
    P1Run("qcmr:2025-12-31:none", 35, (36, 37), 63),
    P1Run("qcmr:2026-03-31:none", 35, (36, 37), 63),
    P1Run("qcmr:2026-06-30:none", 32, (33, 34), 63),
)
RUNS = (*RUNS_TO_FY2026, P1Run("qcmr:2026-09-30:none", 34, (35, 36), 63))
TEXT_RUNS = (*OLDER_RUNS, *RUNS)


FY2007_RUNS = (
    P1Run("qcmr:2007-03-31:none", None, (42, 43), 60),
    P1Run("qcmr:2007-06-30:none", None, (43, 44), 60),
)
SCAN_RUNS = (
    P1Run("qcmr:2007-09-30:none", None, (40, 41), 59),
    P1Run("qcmr:2007-12-31:none", None, (39, 40), 60),
    P1Run("qcmr:2008-03-31:none", None, (39, 40), 60),
    P1Run("qcmr:2008-06-30:none", None, (40, 41), 60),
    P1Run("qcmr:2008-09-30:none", None, (34, 35), 63),
    P1Run("qcmr:2008-12-31:none", None, (34, 35), 63),
    P1Run("qcmr:2009-03-31:none", None, (33, 34), 63),
    P1Run("qcmr:2009-06-30:none", None, (34, 35), 63),
    P1Run("qcmr:2009-09-30:none", None, (38, 39), 65),
    P1Run("qcmr:2009-12-31:none", None, (36, 37), 65),
    P1Run("qcmr:2010-03-31:none", None, (36, 37), 65),
    P1Run("qcmr:2010-06-30:none", None, (36, 37), 65),
    P1Run("qcmr:2010-09-30:none", None, (38, 39), 64),
    P1Run("qcmr:2010-12-31:none", None, (34, 35), 65),
    P1Run("qcmr:2011-03-31:none", None, (34, 35), 65),
    P1Run("qcmr:2011-06-30:none", None, (34, 35), 65),
    P1Run("qcmr:2011-09-30:none", None, (34, 35), 62),
    P1Run("qcmr:2011-12-31:none", None, (38, 39), 62),
    P1Run("qcmr:2012-03-31:none", None, (38, 39), 62),
    P1Run("qcmr:2012-06-30:none", None, (39, 40), 62),
    P1Run("qcmr:2012-09-30:none", None, (40, 41), 62),
    P1Run("qcmr:2012-12-31:none", None, (37, 38), 62),
    P1Run("qcmr:2013-03-31:none", None, (37, 38), 62),
    P1Run("qcmr:2013-06-30:none", None, (44, 45), 62),
    P1Run("qcmr:2013-09-30:none", None, (35, 36), 61),
    P1Run("qcmr:2013-12-31:none", None, (42, 43), 61),
)
ALL_RUNS = (*SCAN_RUNS, *TEXT_RUNS)
ALL_RUNS_TO_FY2026 = (*SCAN_RUNS, *OLDER_RUNS, *RUNS_TO_FY2026)
