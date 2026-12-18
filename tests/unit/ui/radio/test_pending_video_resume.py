"""Switch recordings through the Radio player with a controlled offline resolver."""

from queue import Queue
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio.models import RadioStation
from quill.core.radio.resume import ResumeStore
from quill.ui.radio import player_controller, resume_playback, youtube_playback
from quill.ui.radio.playback_state import RadioPlayerState


@pytest.fixture
def player(monkeypatch, tmp_path):
    store = ResumeStore(tmp_path)
    monkeypatch.setattr(resume_playback, "_STORE", store)
    pending = Queue()
    wx = SimpleNamespace(
        IsMainThread=lambda: True,
        CallAfter=lambda fn, *args: pending.put((fn, args)),
    )
    monkeypatch.setattr(youtube_playback, "wx", wx)
    # A closed engine can retain its last position until the next load.
    engine = Mock()
    engine.position_ms.return_value = 1_200_000
    engine.length_ms.return_value = 3_600_000
    engine.is_bounded.return_value = True
    engine.load.return_value = True
    monkeypatch.setattr(player_controller, "create_windows_engine", lambda *a, **k: engine)
    monkeypatch.setattr(player_controller, "post_cue", Mock())
    host = player_controller.RadioPlayerController(
        None, playback_engine="wx", resolve_youtube=lambda url: "https://example.org/play"
    )
    assert host._spotify_poll_timer is None
    host._enhance_relay = Mock()
    old = RadioStation(name="Book", stream_url="https://example.org/book", is_recording=True)
    video = RadioStation(
        name="Video",
        stream_url="https://www.youtube.com/watch?v=abcdefghijk",
        source="YouTube",
        is_recording=True,
    )
    store.remember(video.stream_url, 70_000, duration_ms=1_800_000)
    host.state.station = old
    host.state.state = RadioPlayerState.PLAYING

    def deliver():
        callback, args = pending.get(timeout=3)
        callback(*args)

    return host, old, video, engine, deliver


@pytest.mark.parametrize("outcome", ["success", "failed", "stopped", "missing"])
def test_resolving_video_keeps_distinct_positions(player, outcome):
    host, old, video, engine, deliver = player
    if outcome == "missing":
        host._resolve_youtube = None
    elif outcome == "failed":
        host._resolve_youtube = lambda url: ""
    host.play_station(video)
    assert host.play_token == 1
    assert resume_playback.saved_position_ms(old) == 1_200_000
    engine.close.assert_called_once()
    host._enhance_relay.stop.assert_called_once()
    if outcome == "stopped":
        host.stop()
    if outcome != "missing":
        deliver()
    assert resume_playback.saved_position_ms(video) == 70_000
    if outcome == "success":
        engine.load.assert_called_once_with("https://example.org/play")
        host._on_loaded(1_800_000)
        engine.seek.assert_called_once_with(70_000)
        assert host.take_pending_resume_ms() == 0
        engine.position_ms.return_value = 110_000
        host.stop()
        assert resume_playback.saved_position_ms(video) == 110_000
    else:
        engine.load.assert_not_called()
        host.stop()
        assert resume_playback.saved_position_ms(video) == 70_000


def test_declining_keeps_the_current_recording_playing(player):
    host, old, video, engine, _deliver = player
    host._youtube_consent = lambda: False
    host.play_station(video)
    assert host.play_token == 0
    assert host.state.station is old
    engine.close.assert_not_called()
    assert resume_playback.saved_position_ms(video) == 70_000


def test_stopping_during_load_cannot_save_the_previous_engine_position(player):
    host, old, video, engine, deliver = player
    host.play_station(video)
    host._on_loaded(3_600_000)  # previous engine, before a new source is available
    engine.play.assert_not_called()
    deliver()
    host.stop()
    host._on_loaded(1_800_000)  # load notification delivered after Stop
    engine.play.assert_not_called()
    assert resume_playback.saved_position_ms(old) == 1_200_000
    assert resume_playback.saved_position_ms(video) == 70_000
