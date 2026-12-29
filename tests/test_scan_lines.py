import hashlib
import json
from pathlib import Path

from packages.datadesk.tests.fixtures.cash import RUNS as CASH_RUNS
from packages.datadesk.tests.fixtures.o2 import RUNS as O2_RUNS
from packages.datadesk.tests.fixtures.o3 import CANARY_RUN as O3_CANARY_RUN
from packages.datadesk.tests.fixtures.o3 import HELD_SCAN_RUN as O3_HELD_SCAN_RUN
from packages.datadesk.tests.fixtures.o3 import RUNS as O3_RUNS
from packages.datadesk.tests.fixtures.o3 import SCAN_RUNS as O3_SCAN_RUNS
from packages.datadesk.tests.fixtures.p1 import ALL_RUNS_TO_FY2026
from packages.datadesk.tests.fixtures.scans import RUNS as SCAN_RUNS
from tests.test_fy2007_pages import WORD_FIXTURES
from tests.test_p1_pages import fixture_page, stem

from checkedtables.kinds import SourceKind
from checkedtables.lines import Line, group_lines
from datadesk.shell.cli import FIXTURE_FOLDER

TEXT_LINES_AT_FDC5604 = "c3235f9d1b6f65632263b5d5fac1120e104cdfe38a52c11f8d33cd820089879d"


def fixture_names() -> list[str]:
    runs = (*O2_RUNS, *O3_RUNS, O3_CANARY_RUN, *O3_SCAN_RUNS, O3_HELD_SCAN_RUN, *CASH_RUNS)
    tables = {stem(run.edition, page) for run in runs for page in run.pages}
    tables |= {
        stem(run.edition, page) for run in SCAN_RUNS for page in (*run.o2_pages, *run.cash_pages)
    }
    tables |= WORD_FIXTURES
    held = {path.stem for path in Path(FIXTURE_FOLDER).glob("qcmr_*.py")}
    assert tables <= held
    return sorted(held - tables)


def test_every_text_fixture_keeps_the_lines_it_had_at_fdc5604() -> None:
    kept = {
        stem(run.edition, page)
        for run in ALL_RUNS_TO_FY2026
        for page in (run.commentary, *run.grid)
        if page is not None
    }
    assert set(fixture_names()) - kept == {f"qcmr_2026_09_30_p{page}" for page in (34, 35, 36)}
    pages = [(name, fixture_page(name)) for name in fixture_names() if name in kept]
    text = [
        [
            name,
            [
                [*([word.ref.index, word.ref.child] for word in line.words), list(_box(line))]
                for line in group_lines(page)
            ],
        ]
        for name, page in pages
        if page.source.kind is SourceKind.TEXT_LAYER
    ]
    assert len(text) == 116
    assert len(pages) - len(text) == 52
    assert hashlib.sha256(json.dumps(text).encode()).hexdigest() == TEXT_LINES_AT_FDC5604


def _box(line: Line) -> tuple[float, float, float, float]:
    return line.box.x0, line.box.top, line.box.x1, line.box.bottom
