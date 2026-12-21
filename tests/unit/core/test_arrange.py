"""One-based moves and directional drops share one boundary contract."""

from __future__ import annotations

from itertools import permutations

import pytest

from quill.core.arrange import arrange, drop, ordered, replace_visible


def test_every_drop_is_adjacent_and_never_duplicates_or_deletes_a_row():
    for rows in permutations("abcd"):
        for source in rows:
            for anchor in rows:
                for before in (True, False):
                    move = drop(rows, source, anchor, before=before)
                    assert sorted(move.order) == sorted(rows)
                    assert move.order[move.position - 1] == source
                    assert move.changed == (move.order != rows)
                    if source == anchor:
                        assert move.order == rows
                    else:
                        assert move.order.index(anchor) == move.position - (0 if before else 2)
                    assert arrange(rows, source, move.position) == move


def test_hidden_slots_and_new_or_stale_rows():
    assert replace_visible(("a", "hidden", "c", "off", "b"), ("c", "b", "a")) == (
        "c",
        "hidden",
        "b",
        "off",
        "a",
    )
    assert ordered("abc", ["gone", "c", {}, "c", None, "b"]) == ("c", "b", "a")
    assert ordered("abc", {"old": 1}) == ("a", "b", "c")


def test_missing_source_duplicate_destination_and_bad_indices_are_refused():
    with pytest.raises(ValueError):
        arrange(["b", "c"], "a", 1)
    with pytest.raises(ValueError):
        drop(["a", "b"], "a", "b", before=False, insert=True)
    with pytest.raises(ValueError):
        drop(["a", "b"], "a", "missing", before=False)
    for position in (0, 3):
        with pytest.raises(ValueError):
            arrange(["a", "b"], "a", position)
    assert drop(["b", "c"], "a", "b", before=False, insert=True).order == ("b", "a", "c")
