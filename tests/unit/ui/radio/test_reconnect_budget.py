"""Drive engine load and finish notifications without connecting to a station."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio.models import RadioStation
from quill.ui.radio import live_reconnect, player_controller
from quill.ui.radio.playback_state import RadioPlayerState


@pytest.fixture
def playback(monkeypatch):
    clock = [10.0]
    monkeypatch.setattr(live_reconnect, "monotonic", lambda: clock[0], raising=False)
    threads = Mock()
    monkeypatch.setattr(player_controller, "threading", threads)
    station = RadioStation(name="Test", stream_url="https://fixture.invalid", station_uuid="chosen")
    pending = []
    state = SimpleNamespace(station=station, state=RadioPlayerState.CONNECTING)

    def change(value, *, message=""):
        state.state = value
        state.message = message

    host = SimpleNamespace(
        _state=state,
        _engine=Mock(),
        _effective_volume=lambda: 50,
        take_pending_resume_ms=lambda: 0,
        _on_register_click=Mock(),
        _set_state=change,
        _play_token=5,
        _schedule_later=lambda delay, callback: pending.append((delay, callback)),
        _resolve_playback_url=lambda source: source.stream_url,
        is_seekable=lambda: False,
    )
    return host, pending, clock, threads


def loaded(host):
    player_controller.RadioPlayerController._on_loaded(host, 0)
    assert host._state.state is RadioPlayerState.PLAYING


def test_rapid_losses_cannot_restart_the_retry_budget(playback, monkeypatch):
    from quill.ui.radio import book_playback, lineups_playback, local_media_playback

    for module in (book_playback, lineups_playback, local_media_playback):
        monkeypatch.setattr(module, "handle_finished", lambda controller: False)
    host, pending, clock, _ = playback
    loaded(host)
    for delay in live_reconnect.BACKOFF_MS:
        clock[0] += 3
        assert live_reconnect.handle_finished(host)
        actual, retry = pending.pop()
        assert actual == delay
        retry()
        loaded(host)
        assert "Reconnected" in host._state.message
    host._remember_resume_point = Mock()
    player_controller.RadioPlayerController._on_finished(host)
    assert host._state.state is RadioPlayerState.STOPPED
    assert "disconnected" in host._state.message
    assert not pending
    assert host._engine.load.call_count == live_reconnect.MAX_ATTEMPTS


def test_load_notifications_and_reconnects_count_only_one_deliberate_play(playback):
    host, pending, _, threads = playback
    loaded(host)
    loaded(host)
    assert live_reconnect.handle_finished(host)
    pending.pop()[1]()
    loaded(host)
    threads.Thread.assert_called_once_with(
        target=host._on_register_click, args=("chosen",), daemon=True
    )
    threads.Thread.return_value.start.assert_called_once()
    host._play_token += 1
    live_reconnect.reset(host)
    loaded(host)
    assert threads.Thread.call_count == 2
    host._play_token += 1
    host.dial_quiet = True
    loaded(host)
    assert threads.Thread.call_count == 2


def test_stable_playback_earns_short_backoff_but_total_attempts_are_bounded(playback):
    host, pending, clock, _ = playback
    loaded(host)
    for _ in range(live_reconnect.MAX_ATTEMPTS_PER_PLAY):
        clock[0] += 61
        assert live_reconnect.handle_finished(host)
        delay, retry = pending.pop()
        assert delay == live_reconnect.BACKOFF_MS[0]
        retry()
        loaded(host)
    clock[0] += 61
    assert not live_reconnect.handle_finished(host)
    assert not live_reconnect.handle_finished(host)
    host._play_token += 1
    live_reconnect.reset(host)
    loaded(host)
    assert live_reconnect.handle_finished(host)
