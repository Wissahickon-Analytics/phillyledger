import tomllib
from pathlib import Path
from typing import Any

from checkedtables.table import RowKey
from datadesk.shell.gather import ROWS_PATH

REPO = Path(__file__).parents[1]
POSITIONS = REPO / ROWS_PATH / "qcmr_positions.toml"
GROUP_KEYS = [
    "group=city_representative_with_commerce",
    "group=commerce_with_aviation",
    "group=streets_with_sanitation",
]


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


def test_the_positions_file_names_its_key_part_and_its_three_group_keys() -> None:
    file = tomllib.loads(POSITIONS.read_text(encoding="utf-8"))
    assert file["key_part"] == "dept"
    keyed = sorted(row["key"] for row in file["row"] if "key" in row and "entity" in row)
    assert keyed == GROUP_KEYS
