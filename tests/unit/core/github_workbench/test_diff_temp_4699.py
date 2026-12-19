"""Open Diff in Default App's temporary file lifecycle (#4699 D129)."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from quill.core.github import diff_temp


@pytest.fixture(autouse=True)
def _empty_session():
    diff_temp.remove_session_diffs()
    yield
    diff_temp.remove_session_diffs()


def test_each_diff_is_private_new_and_removed_when_the_session_ends(tmp_path: Path) -> None:
    first = diff_temp.write_diff_file(12, "--- a\n+++ b\n", base=tmp_path)
    second = diff_temp.write_diff_file(12, "--- c\n", base=tmp_path)
    assert first != second
    assert first.parent == diff_temp.diff_folder(tmp_path)
    assert first.read_text(encoding="utf-8") == "--- a\n+++ b\n"
    assert diff_temp.remove_session_diffs() == 2
    assert not first.exists() and not second.exists()


def test_a_failed_write_leaves_no_partial_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_fdopen = os.fdopen

    class _Full:
        def __init__(self, handle: int, mode: str) -> None:
            self._stream = real_fdopen(handle, mode)

        def __enter__(self):
            return self

        def __exit__(self, *exc: object) -> None:
            self._stream.close()

        def write(self, _data: bytes) -> int:
            raise OSError(28, "No space left on device")

    monkeypatch.setattr(diff_temp.os, "fdopen", _Full)
    with pytest.raises(OSError):
        diff_temp.write_diff_file(5, "x" * 10, base=tmp_path)
    assert list(diff_temp.diff_folder(tmp_path).iterdir()) == []


def test_sweep_removes_only_our_stale_diffs(tmp_path: Path) -> None:
    folder = diff_temp.diff_folder(tmp_path)
    folder.mkdir(parents=True)
    old = folder / "pr-7-abc.diff"
    old.write_text("old")
    fresh = folder / "pr-8-def.diff"
    fresh.write_text("fresh")
    unrelated = folder / "notes.txt"
    unrelated.write_text("keep")
    unrelated_diff_name = folder / "mine.diff"
    unrelated_diff_name.write_text("keep")
    long_ago = time.time() - diff_temp.STALE_AFTER_SECONDS - 60
    for path in (old, unrelated, unrelated_diff_name):
        os.utime(path, (long_ago, long_ago))
    assert diff_temp.sweep_stale(folder) == 1
    assert not old.exists()
    assert fresh.exists() and unrelated.exists() and unrelated_diff_name.exists()


def test_hostile_pull_number_cannot_steer_the_name(tmp_path: Path) -> None:
    path = diff_temp.write_diff_file("../../evil", "x", base=tmp_path)
    assert path.parent == diff_temp.diff_folder(tmp_path)
    assert ".." not in path.name and "/" not in path.name
