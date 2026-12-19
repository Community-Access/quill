"""#3207: the Beacon player never fetches chapters on the UI thread.

The constructor used to call ``feeds.fetch_chapters`` (an HTTP exchange)
inline, freezing the window before it was shown and swallowing failures. Now
saved chapters show at once, a fetch goes to a worker, and the result or the
failure comes back through ``wx.CallAfter`` and is announced.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.apps.beacon import feeds
from quill.apps.beacon import player as player_module
from quill.apps.beacon.player import PlayerFrame


class _Store:
    def __init__(self, saved=None) -> None:
        self.saved = list(saved or [])
        self.put: list[object] = []

    def chapters_for(self, _resource_id):
        return list(self.saved)

    def put_chapter(self, chapter) -> None:
        self.put.append(chapter)


def _player(store: _Store, url: str = "https://example.org/chapters.json") -> SimpleNamespace:
    said: list[str] = []
    frame = SimpleNamespace(
        resource=SimpleNamespace(resource_id="r1", metadata={"chapters_url": url}),
        store=store,
        chapters=[],
        announcer=SimpleNamespace(said=said, say=lambda message, *a, **k: said.append(message)),
        refreshed=0,
    )
    frame._refresh_chapter_list = lambda: setattr(frame, "refreshed", frame.refreshed + 1)
    frame._chapters_arrived = lambda found: PlayerFrame._chapters_arrived(frame, found)
    frame._chapters_failed = lambda error: PlayerFrame._chapters_failed(frame, error)
    return frame


@pytest.fixture
def jobs(monkeypatch):
    """Capture the background job instead of starting a thread."""
    submitted: list[tuple] = []
    monkeypatch.setattr(
        "quill.ui.update_download.thread_submit",
        lambda name, work, *, on_success, on_failure: submitted.append((
            work,
            on_success,
            on_failure,
        )),
    )
    monkeypatch.setattr(player_module.wx, "CallAfter", lambda fn, *a: fn(*a))
    return submitted


def test_opening_the_player_does_not_fetch_on_the_ui_thread(jobs, monkeypatch) -> None:
    fetched: list[str] = []
    monkeypatch.setattr(feeds, "fetch_chapters", lambda url, rid: fetched.append(url) or [])
    frame = _player(_Store())
    PlayerFrame._load_chapters(frame)
    assert fetched == [], "the network call must not run inside the constructor"
    assert len(jobs) == 1


def test_fetched_chapters_fill_the_list_are_saved_and_announced(jobs, monkeypatch) -> None:
    chapter = SimpleNamespace(start_ms=0, title="Intro")
    monkeypatch.setattr(feeds, "fetch_chapters", lambda url, rid: [chapter])
    store = _Store()
    frame = _player(store)
    PlayerFrame._load_chapters(frame)
    work, on_success, _on_failure = jobs[0]
    on_success("beacon-chapters", work())
    assert frame.chapters == [chapter]
    assert store.put == [chapter]
    assert frame.refreshed == 1
    assert frame.announcer.said == ["1 chapter loaded."]


def test_a_failed_fetch_is_said_not_swallowed(jobs) -> None:
    frame = _player(_Store())
    PlayerFrame._load_chapters(frame)
    _work, _on_success, on_failure = jobs[0]
    on_failure("beacon-chapters", OSError("timed out"))
    assert frame.chapters == []
    assert frame.announcer.said == ["Could not load this episode's chapters."]


def test_saved_chapters_are_shown_without_any_fetch(jobs) -> None:
    saved = SimpleNamespace(start_ms=0, title="Saved")
    frame = _player(_Store([saved]))
    PlayerFrame._load_chapters(frame)
    assert frame.chapters == [saved]
    assert jobs == []
