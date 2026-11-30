"""Cast's Go There must not say "Playing" when nothing started."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui.podcasts import bookmarks_wiring


def _host() -> Any:
    episode = SimpleNamespace(title="Ep One", guid="g1")
    show = SimpleNamespace(find_episode=lambda guid: episode)
    library = SimpleNamespace(find_show=lambda show_id: show)
    return SimpleNamespace(_podcast_library=library, _podcast_controller=object())


@pytest.mark.parametrize(
    ("started", "expected"), [(True, "Playing Ep One"), (False, "nothing to play")]
)
def test_go_there_reports_what_really_happened(
    monkeypatch: pytest.MonkeyPatch, started: bool, expected: str
) -> None:
    monkeypatch.setattr(bookmarks_wiring.bookmark_anchors, "episode_parts", lambda _a: ("s", "g1"))
    monkeypatch.setattr(
        "quill.ui.podcasts.show_actions.start_episode_playback", lambda *_a, **_k: started
    )
    mark = SimpleNamespace(position_ms=5000)
    message = bookmarks_wiring._play_episode(_host(), "anchor", mark)
    assert expected in message
