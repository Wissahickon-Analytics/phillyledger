from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from checkedtables.cells import Reading
from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256
from checkedtables.table import RowKind, TableId
from datadesk.core.measures import Basis
from datadesk.core.release.proof import Proof
from datadesk.core.release.rows import DERIVED, BoundBy, EntityStatus, ReleaseRow
from datadesk.core.vintage import VintagePolicy, select_canonical
from datadesk.core.vocab import How, Quantity, Version, Window

FY = {year: (date(year - 1, 7, 1), date(year, 6, 30)) for year in range(2008, 2021)}


def a_row(edition: str, table: str, line: str, column: str, year: int) -> ReleaseRow:
    name, _, instance = table.partition("|")
    start, end = FY[year]
    return ReleaseRow(
        dataset="taxes",
        edition_id=f"taxes:{edition}:none",
        doc_sha256=Sha256("a" * 64),
        table=name,
        table_instance=instance,
        row_key=f"line={line}",
        row_kind=RowKind.ITEM,
        label_printed=line,
        marks="",
        entity_id=None,
        entity_status=EntityStatus.NONE,
        column=column,
        caption_printed=column,
        kind="actual",
        version=Version.NONE,
        window=Window.FISCAL_YEAR,
        quantity=Quantity.ACCOUNTS,
        dims="",
        how=None,
        derived_from=None,
        value=Decimal(1),
        printed="1",
        mark_meaning=None,
        unit="accounts",
        scale=Decimal(1),
        value_year=year,
        period_start=start,
        period_end=end,
        basis=Basis.FLOW,
        reading=Reading.DIRECT,
        review_id=None,
        page=1,
        box="1.00,2.00,3.00,4.00",
        word_source=SourceKind.TEXT_LAYER,
        proof=Proof.UNCHECKED,
        bound_by=BoundBy.CAPTION,
        check_ids="",
        ack_ids="",
        is_canonical=False,
    )


def without_year(table: TableId) -> TableId:
    return TableId(table.name, tuple(part for part in table.instance if part[0] != "year"))


def marked(
    policy: VintagePolicy,
    rows: Sequence[ReleaseRow],
    listed_at: Mapping[str, str],
    series_of: Callable[[TableId], TableId] = without_year,
) -> list[tuple[str, str, int]]:
    chosen = select_canonical(policy, rows, {}, listed_at, series_of)
    assert [(row.edition_id, row.column) for row in chosen] == [
        (row.edition_id, row.column) for row in rows
    ]
    return [
        (row.edition_id.split(":")[1], row.row_key.removeprefix("line="), row.value_year)
        for row in chosen
        if row.is_canonical
    ]


EARLY, LATE = "2020-06-30", "2019-06-30"
STAMPS = {f"taxes:{EARLY}:none": "20210101000000", f"taxes:{LATE}:none": "20220101000000"}


def test_newest_covering_marks_the_newest_upload_that_prints_the_year() -> None:
    rows = [
        a_row(EARLY, "t|year=2020", "banks", "first", 2020),
        a_row(EARLY, "t|year=2020", "banks", "second", 2019),
        a_row(EARLY, "t|year=2020", "hotels", "second", 2019),
        a_row(EARLY, "t|year=2018", "banks", "first", 2018),
        a_row(LATE, "t|year=2019", "banks", "first", 2019),
        a_row(LATE, "t|year=2019", "banks", "second", 2018),
        a_row(LATE, "t|year=2019", "hotels", "second", 2018),
    ]
    for given in (rows, rows[::-1]):
        assert set(marked(VintagePolicy.NEWEST_COVERING, given, STAMPS)) == {
            (EARLY, "banks", 2020),
            (LATE, "banks", 2019),
            (LATE, "banks", 2018),
            (LATE, "hotels", 2018),
        }
    apart = marked(VintagePolicy.NEWEST_COVERING, rows, STAMPS, lambda table: table)
    assert len(apart) == len(rows)


def test_newest_covering_refuses_an_edition_with_no_stamp_and_two_of_one_stamp() -> None:
    rows = [
        a_row(edition, "t|year=2019", "banks", "first", 2019)
        for edition in ("2019-06-30", "2020-06-30")
    ]
    with pytest.raises(KeyError, match="taxes:2019-06-30:none"):
        marked(VintagePolicy.NEWEST_COVERING, rows, {})
    with pytest.raises(ValueError, match="taxes:2019-06-30:none, taxes:2020-06-30:none"):
        marked(VintagePolicy.NEWEST_COVERING, rows, dict.fromkeys(STAMPS, "20210101000000"))


def test_current_column_prefers_the_report_of_the_period() -> None:
    rows = [
        a_row("2014-06-30", "t|year=2010", "banks", "tax", 2010),
        a_row("2014-06-30", "t|year=2014", "banks", "tax", 2014),
        a_row("2017-06-30", "t|year=2017", "banks", "tax", 2017),
        a_row("2017-06-30", "t|year=2017", "banks", "tax_prior", 2016),
        a_row("2018-06-30", "t|year=2018", "banks", "tax", 2018),
        a_row("2018-06-30", "t|year=2018", "banks", "tax_prior", 2017),
        a_row("2018-06-30", "t|year=2018", "online", "tax_prior", 2017),
        a_row("2018-06-30", "t|year=2018", "banks", "tax_prior2", 2016),
        a_row("2018-06-30", "t|year=2018", "online", "tax_prior2", 2016),
    ]
    for given in (rows, rows[::-1]):
        assert set(marked(VintagePolicy.CURRENT_COLUMN, given, {})) == {
            ("2014-06-30", "banks", 2010),
            ("2014-06-30", "banks", 2014),
            ("2017-06-30", "banks", 2017),
            ("2018-06-30", "banks", 2018),
            ("2018-06-30", "banks", 2016),
            ("2018-06-30", "online", 2016),
        }


@pytest.mark.parametrize("policy", [VintagePolicy.NEWEST_COVERING, VintagePolicy.CURRENT_COLUMN])
def test_a_derived_row_is_canonical_under_each_policy_and_joins_no_choice(
    policy: VintagePolicy,
) -> None:
    rows = [
        a_row(LATE, "t|year=2019", "banks", "tax", 2019),
        replace(
            a_row(LATE, "t|year=2019", "banks", "growth", 2020),
            kind=DERIVED,
            quantity=None,
            how=How.PERCENT_CHANGE,
            derived_from="tax",
        ),
    ]
    assert len(marked(policy, rows, STAMPS)) == 2


@pytest.mark.parametrize("policy", [VintagePolicy.NEWEST_COVERING, VintagePolicy.CURRENT_COLUMN])
def test_an_edition_that_prints_one_subject_twice_is_refused(policy: VintagePolicy) -> None:
    rows = [
        a_row(LATE, "t|year=2019", "banks", "tax", 2019),
        a_row(LATE, "t|year=2019", "banks", "tax_again", 2019),
    ]
    with pytest.raises(ValueError, match="prints one subject twice"):
        marked(policy, rows, STAMPS)
