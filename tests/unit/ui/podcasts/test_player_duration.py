"""Real Cast play and enhancement commands with a blocked synthetic duration lookup."""

from __future__ import annotations

from threading import Event, get_ident
from unittest.mock import Mock

import pytest

from quill.ui.podcasts import player_controller as player


@pytest.fixture
def rig(monkeypatch):
    ui = get_ident()
    engine = Mock()
    engine.load.return_value = True
    engine.position_ms.return_value = 0
    engine.length_ms.return_value = 0
    relay = Mock()
    relay.start.return_value = "fixture-relay"
    monkeypatch.setattr(player, "create_engine", lambda *args, **kwargs: engine)
    monkeypatch.setattr(player, "EnhanceRelay", lambda: relay)
    monkeypatch.setattr(player.wx, "Timer", lambda parent: Mock())
    started = Event()
    release = Event()
    calls = []

    def probe(source):
        calls.append((source, get_ident()))
        if get_ident() == ui:
            return 91_000  # The old synchronous path must fail without hanging the test.
        if len(calls) == 1:
            started.set()
            if not release.wait(5):
                raise TimeoutError
            return 91_000
        return 128_000

    monkeypatch.setattr(player, "probe_source_duration_ms", probe)
    controller = player.PodcastPlayerController(Mock())
    try:
        yield controller, engine, started, release, calls
    finally:
        release.set()
        controller.shutdown()


def _play(controller, episode="one", **options):
    controller.play_episode(
        show_id="show",
        episode_guid=episode,
        title="Example",
        source="https://example.invalid/sample.mp3",
        **options,
    )
    controller._on_loaded(0)


@pytest.mark.parametrize("setting", ["equalizer", "compressor", "skip", "mono"])
def test_play_and_live_controls_never_wait_for_duration(rig, setting):
    controller, engine, started, release, calls = rig
    if setting == "equalizer":
        _play(controller, bass_db=3.0)
    elif setting == "compressor":
        _play(controller, compressor_enabled=True)
    else:
        _play(controller)
        assert not calls
        engine.position_ms.return_value = 24_000
        controller.toggle_play_pause()
        if setting == "skip":
            controller.set_smart_speed(True)
        else:
            controller.set_channel_mode("mono")
        engine.position_ms.return_value = 0
        controller._on_loaded(0)
        assert controller.state.state is player.PodcastPlayerState.PAUSED
        assert controller.position_ms() == 24_000
    assert all(thread != get_ident() for _, thread in calls)
    assert started.wait(2)
    assert engine.load.call_args.args == ("fixture-relay",)
    assert controller.length_ms() == 0
    release.set()
    controller._duration.task.future.result(timeout=2)
    assert controller.length_ms() == 91_000
    assert len(calls) == 1


def test_repeated_toggles_and_seek_share_one_probe_for_the_episode(rig):
    controller, _, started, release, calls = rig
    _play(controller, bass_db=3.0)
    assert started.wait(2)
    task = controller._duration.task
    controller.set_smart_speed(True)
    controller.set_channel_mode("mono")
    controller.seek(20_000)
    assert controller._duration.task is task
    release.set()
    task.future.result(timeout=2)
    assert controller.length_ms() == 91_000
    assert len(calls) == 1


def test_replaying_the_same_address_rejects_the_previous_duration(rig):
    controller, _, started, release, _ = rig
    _play(controller, bass_db=3.0)
    assert started.wait(2)
    stale = controller._duration.task
    _play(controller, episode="two")
    controller._duration.task.future.result(timeout=2)
    assert controller.length_ms() == 128_000
    release.set()
    stale.future.result(timeout=2)
    assert controller.length_ms() == 128_000


@pytest.mark.parametrize("action", ["stop", "shutdown", "_on_finished", "disable", "error"])
def test_late_probe_cannot_restore_retired_duration(rig, action):
    controller, engine, started, release, _ = rig
    _play(controller, smart_speed_enabled=True)
    assert started.wait(2)
    stale = controller._duration.task
    if action == "disable":
        controller.set_smart_speed(False)
    elif action == "error":
        controller._on_error("simulated error")
    else:
        getattr(controller, action)()
    assert stale.cancellation_token.is_cancelled()
    assert not stale.future.done()
    loads = engine.load.call_count
    release.set()
    stale.future.result(timeout=2)
    assert controller._duration.task is None
    assert controller.length_ms() == 0
    assert engine.load.call_count == loads


def test_slow_duration_cannot_mark_an_episode_finished_from_an_old_engine_length(rig):
    controller, engine, started, release, _ = rig
    controller._on_left_finished = Mock()
    controller._on_position_checkpoint = Mock()
    _play(controller, channel_mode="mono", finished_within_s=30)
    assert started.wait(2)
    engine.position_ms.return_value = 58_000
    engine.length_ms.return_value = 60_000
    controller.stop()
    controller._on_position_checkpoint.assert_called_once_with("show", "one", 58_000)
    controller._on_left_finished.assert_not_called()
    release.set()


def test_duration_timeout_keeps_playback_and_engine_fallback(rig, monkeypatch):
    controller, engine, _, _, _ = rig
    monkeypatch.setattr(player, "probe_source_duration_ms", Mock(side_effect=TimeoutError))
    _play(controller, channel_mode="mono")
    controller._duration.task.future.result(timeout=2)
    engine.length_ms.return_value = 67_000
    assert controller.length_ms() == 67_000
    assert controller.state.state is player.PodcastPlayerState.PLAYING


def test_local_recovery_keeps_full_episode_duration_without_probing_partial_cache(rig):
    controller, _, started, release, calls = rig
    controller._local_fallback = lambda _position: "fixture.part"
    _play(controller, bass_db=3.0)
    assert started.wait(2)
    release.set()
    controller._duration.task.future.result(timeout=2)
    controller._on_error("simulated stream loss")
    controller._on_loaded(0)
    assert controller.length_ms() == 91_000
    assert len(calls) == 1


def test_spotify_uri_never_goes_to_probe_even_with_saved_enhancements(rig):
    controller, _, _, _, calls = rig
    controller._select_spotify_engine = Mock(return_value=Mock())
    controller.play_episode(
        show_id="s", episode_guid="e", title="Example", source="spotify:episode:abc", bass_db=1.0
    )
    assert controller._duration.task is None
    assert not calls
