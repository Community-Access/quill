"""#3808: Radio's background podcast refresh never saves a stale library.

The worker read the shared library, spent tens of seconds fetching feeds, then
saved the copy it read first -- undoing anything Radio or Cast saved in the
meantime. The fetched episodes are now merged into a fresh read.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.podcasts.models import PodcastEpisode
from quill.core.podcasts.subscriptions import (
    PodcastLibrary,
    PodcastShow,
    load_library,
    save_library,
)
from quill.ui.radio import podcast_refresh


class _Info:
    def __init__(self, episodes: list[PodcastEpisode]) -> None:
        self.episodes = episodes
        self.tags = type("T", (), {"is_empty": True})()


def test_a_change_saved_during_the_fetch_survives(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    old = PodcastEpisode(guid="g1", title="Old", audio_url="https://x/1.mp3")
    show = PodcastShow(id="s1", title="Show", feed_url="https://x/feed.xml", episodes=[old])
    save_library(tmp_path, PodcastLibrary(shows=[show]))

    def fetch(_url: str, **_kwargs: Any) -> _Info:
        # Cast subscribes to another show while this feed is being read.
        other = load_library(tmp_path)
        other.shows.append(PodcastShow(id="s2", title="New", feed_url="https://y/feed.xml"))
        save_library(tmp_path, other)
        new = PodcastEpisode(guid="g2", title="New one", audio_url="https://x/2.mp3")
        return _Info([new, old])

    monkeypatch.setattr("quill.core.podcasts.feed_reader.fetch_and_parse_feed", fetch)
    monkeypatch.setattr("quill.core.podcasts.feed_auth.auth_for_url", lambda *_a, **_k: ("", ""))

    found = podcast_refresh.refresh_subscribed_feeds(force=True)

    saved = load_library(tmp_path)
    assert [s.id for s in saved.shows] == ["s1", "s2"]
    assert {e.guid for e in saved.find_show("s1").episodes} == {"g1", "g2"}  # type: ignore[union-attr]
    assert [row.new_count for row in found or []] == [1]
