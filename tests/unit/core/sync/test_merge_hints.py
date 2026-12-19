"""three_way_note never writes difflib's '?' hint lines into the note (review #2233)."""

from __future__ import annotations

from quill.core.sync.merge import three_way_note


def test_hint_lines_are_not_part_of_the_merged_text() -> None:
    kept, conflict = three_way_note("the quick brown fox", "the quick brown cat", entity_id="n1")
    assert conflict is not None
    for text in (kept, conflict.merged):
        assert not any(line.lstrip().startswith("?") for line in text.splitlines())
    assert "the quick brown cat" in conflict.merged
