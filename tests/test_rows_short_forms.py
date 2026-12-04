import tomllib
from hashlib import sha256
from pathlib import Path
from typing import Any

from checkedtables.table import RowKey
from datadesk.core.rowschemas import RowSchemaSource
from datadesk.shell.gather import ROWS_PATH
from datadesk.shell.loaders.rows import load_row_schema

REPO = Path(__file__).parents[1]
POSITIONS = REPO / ROWS_PATH / "qcmr_positions.toml"
LONG_COPY = REPO / "tests/golden/qcmr_positions_rows_at_9c9b203.toml"
LONG_COPY_SHA256 = "df5d8069ac1f4c436cdaed40d732bf871e65ce653e64c20909159286e23f0cae"
GROUP_KEYS = ["group=commerce_with_aviation", "group=streets_with_sanitation"]


def loaded(path: Path) -> RowSchemaSource:
    source = load_row_schema("qcmr_positions", path.read_text(encoding="utf-8"))
    assert isinstance(source, RowSchemaSource), source
    return source


def written_out(row: dict[str, Any]) -> list[str]:
    found = []
    if row.get("kind") == "item":
        found.append('kind = "item"')
    if "key" in row and "entity" in row:
        parts = RowKey.parse(row["key"]).parts
        if len(parts) == 1 and parts[0][1] == row["entity"]:
            found.append(f"the key {row['key']} of its entity")
    if "parent" in row and row.get("within") == row["parent"]:
        found.append("a within that is its parent")
    if len(row.get("periods", ())) == 1:
        found.append("periods of one span")
    return found


def test_the_short_rows_file_equals_the_long_file_it_replaces() -> None:
    assert sha256(LONG_COPY.read_bytes()).hexdigest() == LONG_COPY_SHA256
    assert loaded(POSITIONS) == loaded(LONG_COPY)


def test_no_row_writes_out_what_a_short_form_says() -> None:
    paths = sorted((REPO / ROWS_PATH).glob("*.toml"))
    assert POSITIONS in paths
    found = [
        f"{path.name} row {number}: {each}"
        for path in paths
        for number, row in enumerate(tomllib.loads(path.read_text(encoding="utf-8"))["row"], 1)
        for each in written_out(row)
    ]
    assert found == []


def test_the_positions_file_names_its_key_part_and_its_two_group_keys() -> None:
    file = tomllib.loads(POSITIONS.read_text(encoding="utf-8"))
    assert file["key_part"] == "dept"
    keyed = sorted(row["key"] for row in file["row"] if "key" in row and "entity" in row)
    assert keyed == GROUP_KEYS
