"""The cash pages and Table O-2 of the 26 scanned QCMR editions, FY2008 Q1 to FY2014 Q2.

Each run holds the PDF pages of Table O-2 and of cash pages 1 and 2, the form of Table O-2 and
the eras of the four cash tables that the captions print, and the cutoff that cash page 1 prints
under its title, with the last day of actual figures it gives. The S8-G build read each cutoff
on the page drawn at 200 dpi on December 17, 2026 (docs/plans/step-08.md, fact 4).
"""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class ScanRun:
    edition: str
    o2_pages: tuple[int, int]
    cash_pages: tuple[int, int]
    o2_form: str
    cash_eras: tuple[str, str, str]
    printed_cutoff: str
    actual_through: date


RUNS = (
    ScanRun(
        "qcmr:2007-09-30:none",
        (23, 24),
        (71, 72),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual as of September 2007",
        date(2007, 9, 30),
    ),
    ScanRun(
        "qcmr:2007-12-31:none",
        (20, 21),
        (68, 69),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual as of December 2007",
        date(2007, 12, 31),
    ),
    ScanRun(
        "qcmr:2008-03-31:none",
        (20, 21),
        (68, 69),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual as of March 2008",
        date(2008, 3, 31),
    ),
    ScanRun(
        "qcmr:2008-06-30:none",
        (21, 22),
        (69, 70),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual as of May 2008",
        date(2008, 5, 31),
    ),
    ScanRun(
        "qcmr:2008-09-30:none",
        (18, 19),
        (59, 60),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual thru October",
        date(2008, 10, 31),
    ),
    ScanRun(
        "qcmr:2008-12-31:none",
        (18, 19),
        (61, 62),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual thru December",
        date(2008, 12, 31),
    ),
    ScanRun(
        "qcmr:2009-03-31:none",
        (17, 18),
        (58, 59),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual thru April",
        date(2009, 4, 30),
    ),
    ScanRun(
        "qcmr:2009-06-30:none",
        (18, 19),
        (58, 59),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual thru May",
        date(2009, 5, 31),
    ),
    ScanRun(
        "qcmr:2009-09-30:none",
        (21, 22),
        (69, 70),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual through October",
        date(2009, 10, 31),
    ),
    ScanRun(
        "qcmr:2009-12-31:none",
        (19, 20),
        (68, 69),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual through January",
        date(2010, 1, 31),
    ),
    ScanRun(
        "qcmr:2010-03-31:none",
        (19, 20),
        (68, 69),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual through April",
        date(2010, 4, 30),
    ),
    ScanRun(
        "qcmr:2010-06-30:none",
        (19, 20),
        (70, 71),
        "nine",
        ("legacy", "with_mergers", "with_year"),
        "Actual through June",
        date(2010, 6, 30),
    ),
    ScanRun(
        "qcmr:2010-09-30:none",
        (21, 22),
        (72, 73),
        "nine",
        ("middle", "no_mergers", "monthly"),
        "Actual through September 30",
        date(2010, 9, 30),
    ),
    ScanRun(
        "qcmr:2010-12-31:none",
        (18, 19),
        (60, 61),
        "nine",
        ("middle", "no_mergers", "monthly"),
        "Actual through December 31",
        date(2010, 12, 31),
    ),
    ScanRun(
        "qcmr:2011-03-31:none",
        (18, 19),
        (59, 60),
        "nine",
        ("middle", "no_mergers", "monthly"),
        "Actual through March 31",
        date(2011, 3, 31),
    ),
    ScanRun(
        "qcmr:2011-06-30:none",
        (18, 19),
        (58, 59),
        "year_end",
        ("middle", "no_mergers", "monthly"),
        "Actual through June 30",
        date(2011, 6, 30),
    ),
    ScanRun(
        "qcmr:2011-09-30:none",
        (18, 19),
        (58, 59),
        "nine",
        ("middle", "no_mergers", "monthly"),
        "Actuals through October 31, 2011",
        date(2011, 10, 31),
    ),
    ScanRun(
        "qcmr:2011-12-31:none",
        (21, 22),
        (72, 73),
        "nine",
        ("middle", "no_mergers", "monthly"),
        "Projections through December 31, 2011",
        date(2011, 12, 31),
    ),
    ScanRun(
        "qcmr:2012-03-31:none",
        (21, 22),
        (72, 73),
        "nine",
        ("middle", "no_mergers", "monthly"),
        "Projections through March 31, 2012",
        date(2012, 3, 31),
    ),
    ScanRun(
        "qcmr:2012-06-30:none",
        (18, 19),
        (62, 63),
        "year_end",
        ("middle", "no_mergers", "monthly"),
        "Projections through June 30, 2012",
        date(2012, 6, 30),
    ),
    ScanRun(
        "qcmr:2012-09-30:none",
        (21, 22),
        (74, 75),
        "nine",
        ("middle", "no_mergers", "monthly"),
        "Projection as of September 30, 2012",
        date(2012, 9, 30),
    ),
    ScanRun(
        "qcmr:2012-12-31:none",
        (19, 20),
        (66, 67),
        "nine",
        ("middle", "no_mergers", "monthly"),
        "Projection as of December 31, 2012",
        date(2012, 12, 31),
    ),
    ScanRun(
        "qcmr:2013-03-31:none",
        (19, 20),
        (65, 66),
        "nine",
        ("middle", "no_mergers", "monthly"),
        "Projection as of March 31, 2013",
        date(2013, 3, 31),
    ),
    ScanRun(
        "qcmr:2013-06-30:none",
        (23, 24),
        (80, 81),
        "year_end",
        ("middle", "no_mergers", "monthly"),
        "Projection as of June 30, 2013",
        date(2013, 6, 30),
    ),
    ScanRun(
        "qcmr:2013-09-30:none",
        (19, 20),
        (59, 60),
        "nine",
        ("middle", "no_mergers", "monthly"),
        "Projection as of September 30, 2013",
        date(2013, 9, 30),
    ),
    ScanRun(
        "qcmr:2013-12-31:none",
        (25, 26),
        (78, 79),
        "nine",
        ("middle", "no_mergers", "monthly"),
        "Projection as of December 31, 2013",
        date(2013, 12, 31),
    ),
)
