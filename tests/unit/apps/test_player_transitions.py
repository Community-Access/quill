"""No device or wall-clock sleeps. Exercise the key map, timer and transport callbacks."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest
import wx

from quill.apps import player_navigation, player_transitions
from quill.core.media.player_transitions import GAIN_MODES, Fade
from quill.core.speech.chapters import Chapter
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import press
from tests.unit.apps.test_player_effects import music as music
from tests.unit.apps.test_player_resume_policy import _book, _loaded
from tests.unit.apps.test_player_resume_policy import listener as listener
from tests.unit.apps.test_player_sound import listening as listening


@pytest.fixture
def fading(music, monkeypatch):
    host = music
    now = [100.0]
    monkeypatch.setattr(player_navigation, "time", SimpleNamespace(monotonic=lambda: now[0]))
    monkeypatch.setattr(player_transitions, "monotonic", lambda: now[0])
    host._sleep_timer = Mock()
    host._save_resume = Mock()
    host._player._engine.is_playing.return_value = True
    host._player._engine.reset_mock()
    callbacks = []

    def later(ms, cb, fade):
        assert ms == 40
        handle = Mock()
        callbacks.append((handle, lambda: cb(fade)))
        return handle

    monkeypatch.setattr(wx, "CallLater", later)
    return host, now, callbacks


def test_shift_v_fades_over_two_seconds_then_stops_and_restores_volume(fading):
    host, now, callbacks = fading
    engine = host._player._engine
    press(host, "V", shift=True)
    engine.stop.assert_not_called()
    for second in (100.5, 101, 101.5, 102):
        now[0] = second
        callbacks[-1][1]()
    assert engine.set_volume.call_args_list == [
        call(62),
        call(46),
        call(31),
        call(16),
        call(0),
        call(62),
    ]
    assert engine.method_calls.index(call.stop()) > engine.method_calls.index(call.set_volume(0))
    assert engine.method_calls.index(call.stop()) < len(engine.method_calls) - 1
    assert host._player.volume() == 62 and host._fade is None
    assert host.said[-1] == "Stopped"
    press(host, "V")
    assert engine.stop.call_count == 2


def test_late_tick_or_next_song_cannot_stretch_or_reuse_a_fade(fading, quill_data_dir):
    host, now, callbacks = fading
    press(host, "V", shift=True)
    delayed = callbacks[-1]
    assert host._open_launch_arguments([str(_book(quill_data_dir, "B.mp3"))])
    delayed[0].Stop.assert_called_once()
    _loaded(host, 150_000)
    engine = host._player._engine
    engine.reset_mock()
    now[0] += 5
    delayed[1]()
    engine.stop.assert_not_called()
    engine.set_volume.assert_not_called()
    assert Fade("stop", 1, 3).level(70, 8) == 0


def test_sleep_starts_in_last_two_seconds_and_pauses_exactly_once(fading):
    host, now, callbacks = fading
    engine = host._player._engine
    host.voice_set_sleep(15)
    now[0] = 997
    host._playback_clock()
    assert not callbacks
    now[0] = 998
    host._playback_clock()
    now[0] = 999
    callbacks[-1][1]()
    engine.set_volume.assert_called_with(31)
    now[0] = 1000
    callbacks[-1][1]()
    host._on_sleep_fired()
    engine.pause.assert_called_once()
    host._save_resume.assert_called_once()
    engine.set_volume.assert_called_with(62)
    assert host.said[-1].endswith("Goodnight.")


def test_cancelled_sleep_and_manual_stop_never_unmute(fading):
    host, now, callbacks = fading
    host._player._muted = True
    engine = host._player._engine
    host.voice_set_sleep(1)
    now[0] = 159
    host._playback_clock()
    host.voice_set_sleep(0)
    now[0] = 161
    callbacks[-1][1]()
    host._on_sleep_fired()
    engine.pause.assert_not_called()
    press(host, "V", shift=True)
    press(host, "V")
    assert all(value == call(0) for value in engine.set_volume.call_args_list)
    assert host._fade is None


def test_chapter_fade_tracks_speed_and_backward_seek_and_blocks_auto_advance(fading):
    host, _now, callbacks = fading
    player = host._player
    engine = player._engine
    player._chapters = [Chapter(1, "First", 0, 10_000), Chapter(2, "Second", 10_000, 20_000)]
    player.play_at(2)
    engine.position_ms.return_value = 6_000
    host.voice_sleep_eoc()
    host._playback_clock()
    engine.position_ms.return_value = 8_000
    callbacks[-1][1]()
    engine.set_volume.assert_called_with(31)
    engine.position_ms.return_value = 1_000
    callbacks[-1][1]()
    engine.set_volume.assert_called_with(62)
    assert host._fade is None and host._sleep_eoc
    engine.position_ms.return_value = 9_000
    host._playback_clock()
    engine.position_ms.return_value = 10_000
    callbacks[-1][1]()
    engine.pause.assert_called_once()
    assert not host._sleep_eoc and "End of chapter." in host.said[-1]
    host.voice_sleep_eoc()
    host._after_track_finished = Mock()
    host._on_finished()
    host._after_track_finished.assert_not_called()


def test_gain_setting_and_gapless_go_to_engine_and_failure_keeps_old_choice(music):
    host = music
    host._gain_rows = {mode: Mock() for mode in GAIN_MODES}
    host._start_music()
    mpv = host._player._engine._mpv
    mpv.set_str.assert_any_call("gapless-audio", "yes")
    host._choose_gain("album")
    mpv.set_str.assert_called_with("replaygain", "album")
    host._start_music()
    assert host._replay_gain == "album"
    mpv.set_str.return_value = -4
    host._choose_gain("track")
    assert host._replay_gain == "album"
    assert "Kept" in host.said[-1]


def test_an_event_from_a_previous_countdown_cannot_pause_a_new_one(fading):
    host, now, _ = fading
    host.voice_set_sleep(15)
    now[0] += 60
    host.voice_set_sleep(30)
    now[0] += 840
    host._on_sleep_fired()
    host._player._engine.pause.assert_not_called()
    host._sleep_timer.StartOnce.assert_called_with(960_000)
