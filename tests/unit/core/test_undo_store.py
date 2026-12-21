"""Undo history retention (#4713 Row 30): in memory only, newest 200 steps."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.retention_limits import MAX_UNDO_STEPS
from quill.core.undo_store import (
    MAX_SNAPSHOTS,
    bound_history,
    purge_legacy_undo_file,
    reanchor,
)


def test_the_limit_is_two_hundred_steps() -> None:
    assert MAX_UNDO_STEPS == 200
    assert MAX_SNAPSHOTS == 201  # 200 steps back needs the current text plus 200 before it


def test_bound_history_keeps_the_newest_steps() -> None:
    history = [str(n) for n in range(250)]
    bounded = bound_history(history)
    assert len(bounded) == MAX_SNAPSHOTS
    assert bounded[-1] == "249" and bounded[0] == "49"


def test_bound_history_leaves_a_short_history_alone() -> None:
    assert bound_history(["a", "b"]) == ["a", "b"]
    assert bound_history([]) == []


def test_bound_history_keeps_one_oversized_snapshot() -> None:
    assert bound_history(["old", "x" * 50], limit=10, max_chars=5) == ["x" * 50]


def test_bound_history_char_ceiling_degrades_to_fewer_steps() -> None:
    assert bound_history(["aaaa", "bbbb", "cccc"], max_chars=8) == ["bbbb", "cccc"]


def test_reanchor_moves_the_cursor_by_what_was_dropped() -> None:
    history = [str(n) for n in range(300)]
    bounded, index = reanchor(history, 299)
    assert bounded[index] == "299"
    bounded, index = reanchor(history, 150)  # still inside the kept window
    assert bounded[index] == "150"
    bounded, index = reanchor(history, 10)  # pointed into the dropped front
    assert index == 0


def test_undo_store_exposes_no_way_to_write_text_to_disk() -> None:
    import quill.core.undo_store as store

    assert not hasattr(store, "save_undo_history")
    assert not hasattr(store, "save_and_reanchor")


def test_purge_removes_a_legacy_history_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from quill.core.undo_store import _legacy_undo_path

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    target = tmp_path / "note.md"
    target.write_text("x", encoding="utf-8")
    legacy = _legacy_undo_path(target)
    legacy.parent.mkdir(parents=True)
    legacy.write_text('["secret text from an older build"]', encoding="utf-8")
    purge_legacy_undo_file(target)
    assert not legacy.exists()
    purge_legacy_undo_file(target)  # nothing left: still fine
