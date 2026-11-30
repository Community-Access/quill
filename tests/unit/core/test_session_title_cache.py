"""The recent-snapshots menu must not re-parse unchanged snapshots (#2652)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from quill.core import sessions


def _write(path: Path, title: str) -> None:
    path.write_text(json.dumps({"title": title, "documents": []}), encoding="utf-8")


def test_unchanged_snapshot_is_read_once(tmp_path: Path, monkeypatch) -> None:
    sessions._TITLE_CACHE.clear()
    snap = tmp_path / "a.json"
    _write(snap, "Draft")
    reads: list[Path] = []
    real = sessions.load_session
    monkeypatch.setattr(sessions, "load_session", lambda p: (reads.append(p), real(p))[1])

    for _ in range(5):
        assert sessions.cached_session_title(snap, "fallback") == "Draft"
    assert len(reads) == 1


def test_changed_snapshot_is_re_read(tmp_path: Path) -> None:
    sessions._TITLE_CACHE.clear()
    snap = tmp_path / "a.json"
    _write(snap, "Draft")
    assert sessions.cached_session_title(snap, "x") == "Draft"
    _write(snap, "Final version")
    stat = snap.stat()
    os.utime(snap, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000))
    assert sessions.cached_session_title(snap, "x") == "Final version"


def test_missing_or_untitled_uses_fallback(tmp_path: Path) -> None:
    sessions._TITLE_CACHE.clear()
    assert sessions.cached_session_title(tmp_path / "gone.json", "fb") == "fb"
    snap = tmp_path / "b.json"
    snap.write_text(json.dumps({"documents": []}), encoding="utf-8")
    assert sessions.cached_session_title(snap, "fb") == "fb"
