"""#3168: a bookmark jump and a Cast place start playback at the saved point.

Both used to seek straight after ``play_station``, before the engine had
loaded anything, so the seek always failed: bookmarks played from zero and
said they could not move. The place is now handed to the controller, and the
loaded callback seeks once the media can be moved.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.radio.models import RadioStation
from quill.ui.radio import bookmarks_wiring, episode_profile
from tests.unit.ui.test_radio_player_controller_volume import _make_controller

pytestmark = pytest.mark.usefixtures("wx_session_app")


def _seekable(fake: Any) -> list[int]:
    seeks: list[int] = []
    fake.seek = seeks.append
    fake.is_bounded = lambda: True
    fake.length_ms = lambda: 3_600_000
    return seeks


def test_a_bookmark_place_is_sought_once_the_recording_loads() -> None:
    controller, fake = _make_controller()
    seeks = _seekable(fake)
    station = RadioStation(name="Show", stream_url="http://example.test/show.mp3")
    said = bookmarks_wiring._play_from(controller, station, 600_000)
    assert said.startswith("Starting Show at")
    controller._on_loaded(0)
    assert seeks == [600_000]


def test_a_start_place_for_another_address_is_not_used() -> None:
    controller, fake = _make_controller()
    seeks = _seekable(fake)
    controller._start_at = ("http://example.test/other.mp3", 600_000, controller.play_token + 1)
    controller.play_station(RadioStation(name="A", stream_url="http://example.test/a.mp3"))
    controller._on_loaded(0)
    assert seeks == []
    assert controller._start_at == ("", 0, -1)


def test_the_go_there_station_is_declared_a_recording(monkeypatch: pytest.MonkeyPatch) -> None:
    played: list[RadioStation] = []
    controller = SimpleNamespace(play_station=played.append, play_token=4)
    host = SimpleNamespace(_radio_controller=controller)
    mark = SimpleNamespace(title="Show", position_ms=90_000)
    monkeypatch.setattr(bookmarks_wiring.bookmark_anchors, "body_of", lambda _a: "http://x/y.mp3")
    bookmarks_wiring._play(host, "anchor", mark, seek=True)
    assert played[0].is_recording
    assert controller._start_at == ("http://x/y.mp3", 90_000, 5)


def test_a_cast_place_becomes_the_pending_start(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.podcasts import radio_listens

    shared = SimpleNamespace(
        app="cast", position_ms=1_200_000, finished=False, is_a_place=True, saved_at=0
    )
    monkeypatch.setattr(radio_listens, "latest_place", lambda _d, _u: shared)
    announced: list[str] = []
    host = SimpleNamespace(_pending_resume_ms=0, _announce=announced.append)
    episode_profile._apply_cross_app_place(host, SimpleNamespace(stream_url="http://x/e.mp3"))
    assert host._pending_resume_ms == 1_200_000


def test_a_refused_play_leaves_no_place_for_the_next_one() -> None:
    controller, fake = _make_controller()
    seeks = _seekable(fake)
    url = "http://example.test/a.mp3"
    controller._start_at = (url, 600_000, controller.play_token + 1)
    controller._play_token += 1  # that play was started and then failed
    controller.play_station(RadioStation(name="A", stream_url=url))
    controller._on_loaded(0)
    assert seeks == []
