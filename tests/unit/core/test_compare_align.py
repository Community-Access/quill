"""quill.core.compare_align: hunks by content, not by line index (#4540)."""

from __future__ import annotations

from quill.core.compare_align import align_line_hunks

BASE = ["one", "two", "three", "four"]


def test_identical_documents_have_no_hunks() -> None:
    assert align_line_hunks([BASE, list(BASE)]) == []


def test_a_line_inserted_at_the_top_is_its_own_hunk() -> None:
    assert align_line_hunks([BASE, ["new", *BASE]]) == [[(0, 0), (0, 1)]]


def test_a_removed_line_is_its_own_hunk() -> None:
    assert align_line_hunks([BASE, ["one", "three", "four"]]) == [[(1, 2), (1, 1)]]


def test_a_changed_line_between_unchanged_ones() -> None:
    assert align_line_hunks([BASE, ["one", "TWO", "three", "four"]]) == [[(1, 2), (1, 2)]]


def test_three_documents_share_one_alignment() -> None:
    hunks = align_line_hunks([BASE, ["zero", *BASE], [*BASE, "five"]])
    assert hunks == [[(0, 0), (0, 1), (0, 0)], [(4, 4), (5, 5), (4, 5)]]


def test_fewer_than_two_documents() -> None:
    assert align_line_hunks([BASE]) == []
