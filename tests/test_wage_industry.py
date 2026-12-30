from tests.test_collections_common import kept, word


def test_a_piece_of_a_label_is_dropped_and_a_mark_under_a_joined_one_stays() -> None:
    # WAGE-Q43: page 3 of January 2016 prints Nursing&Personal so, and its amounts without commas.
    joined, first = word("Nursing&Personal", 40, 0), word("Nursing", 40, 1)
    mark, last = word("&", 75, 2), word("Personal", 80, 3)
    assert kept(joined, first, mark, last) == ["Nursing", "&", "Personal"]
    assert kept(word("20885659", 270, 0), word("20,885,659", 270, 1)) == ["20,885,659"]
    assert kept(word("Taxpayer", 65, 0), word("p", 80, 1), word("y", 90, 2)) == ["Taxpayer"]
