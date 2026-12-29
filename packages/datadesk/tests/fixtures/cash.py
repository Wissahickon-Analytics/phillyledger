from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CashRun:
    edition: str
    pages: tuple[int, int]


RUNS_TO_FY2026 = (
    CashRun("qcmr:2014-03-31:none", (87, 88)),
    CashRun("qcmr:2014-06-30:none", (92, 93)),
    CashRun("qcmr:2014-09-30:none", (81, 82)),
    CashRun("qcmr:2014-12-31:none", (83, 84)),
    CashRun("qcmr:2015-03-31:none", (85, 86)),
    CashRun("qcmr:2015-06-30:none", (81, 82)),
    CashRun("qcmr:2015-09-30:none", (66, 67)),
    CashRun("qcmr:2015-12-31:none", (64, 65)),
    CashRun("qcmr:2016-03-31:none", (65, 66)),
    CashRun("qcmr:2016-06-30:none", (76, 77)),
    CashRun("qcmr:2016-09-30:none", (77, 78)),
    CashRun("qcmr:2016-12-31:none", (85, 86)),
    CashRun("qcmr:2017-03-31:none", (81, 82)),
    CashRun("qcmr:2017-06-30:none", (81, 82)),
    CashRun("qcmr:2017-09-30:none", (83, 84)),
    CashRun("qcmr:2017-12-31:none", (83, 84)),
    CashRun("qcmr:2018-03-31:none", (85, 86)),
    CashRun("qcmr:2018-06-30:none", (81, 82)),
    CashRun("qcmr:2018-09-30:none", (85, 86)),
    CashRun("qcmr:2018-12-31:none", (85, 86)),
    CashRun("qcmr:2019-03-31:none", (87, 88)),
    CashRun("qcmr:2019-06-30:none", (81, 82)),
    CashRun("qcmr:2019-09-30:none", (85, 86)),
    CashRun("qcmr:2019-12-31:none", (85, 86)),
    CashRun("qcmr:2020-03-31:none", (51, 52)),
    CashRun("qcmr:2020-06-30:none", (68, 69)),
    CashRun("qcmr:2020-09-30:none", (71, 72)),
    CashRun("qcmr:2020-12-31:none", (74, 75)),
    CashRun("qcmr:2021-03-31:none", (74, 75)),
    CashRun("qcmr:2021-06-30:none", (71, 72)),
    CashRun("qcmr:2021-09-30:none", (72, 73)),
    CashRun("qcmr:2021-12-31:none", (72, 73)),
    CashRun("qcmr:2022-03-31:none", (73, 74)),
    CashRun("qcmr:2022-06-30:none", (73, 74)),
    CashRun("qcmr:2022-09-30:none", (72, 73)),
    CashRun("qcmr:2022-12-31:none", (71, 72)),
    CashRun("qcmr:2023-03-31:none", (68, 69)),
    CashRun("qcmr:2023-06-30:none", (67, 68)),
    CashRun("qcmr:2023-09-30:none", (68, 69)),
    CashRun("qcmr:2023-12-31:none", (68, 69)),
    CashRun("qcmr:2024-03-31:none", (68, 69)),
    CashRun("qcmr:2024-06-30:none", (68, 69)),
    CashRun("qcmr:2024-09-30:none", (92, 93)),
    CashRun("qcmr:2024-12-31:none", (90, 91)),
    CashRun("qcmr:2025-03-31:none", (84, 85)),
    CashRun("qcmr:2025-06-30:none", (82, 83)),
    CashRun("qcmr:2025-09-30:none", (86, 87)),
    CashRun("qcmr:2025-12-31:none", (89, 90)),
    CashRun("qcmr:2026-03-31:none", (88, 89)),
    CashRun("qcmr:2026-06-30:none", (86, 87)),
)
RUNS = (*RUNS_TO_FY2026, CashRun("qcmr:2026-09-30:none", (86, 87)))
