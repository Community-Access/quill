"""Stores converted to a strict read refuse to overwrite what they could not read (#2799)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.podcasts.subscriptions import PodcastLibraryReadError, library_path
from quill.core.radio import podcast_follow


def test_following_a_feed_never_replaces_an_unreadable_library(tmp_path: Path) -> None:
    path = library_path(tmp_path)
    path.write_bytes(b'{"shows": [{"id": "a", "title": "Kept"')  # torn write
    before = path.read_bytes()
    with pytest.raises(PodcastLibraryReadError):
        podcast_follow.follow_feed(tmp_path, feed_url="https://x.example/f.xml", title="New")
    assert path.read_bytes() == before


def test_following_a_feed_still_works_on_a_fresh_data_folder(tmp_path: Path) -> None:
    result = podcast_follow.follow_feed(tmp_path, feed_url="https://x.example/f.xml", title="New")
    assert result.added


def test_a_locked_positions_file_keeps_every_saved_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.media import positions as pos

    store = pos.PositionStore(tmp_path)
    book = tmp_path / "book.mp3"
    book.write_bytes(b"x" * 2048)
    store.remember(book, 120_000, duration_ms=3_600_000)
    saved = store._path.read_bytes()
    real = Path.read_text

    def locked(self: Path, *args: object, **kwargs: object) -> str:
        if self == store._path:
            raise PermissionError(13, "sharing violation")
        return real(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "read_text", locked)
    other = tmp_path / "other.mp3"
    other.write_bytes(b"y" * 2048)
    store.remember(other, 90_000, duration_ms=3_600_000)  # skipped, not a wipe
    store.delete_record("anything")
    monkeypatch.undo()
    assert store._path.read_bytes() == saved
