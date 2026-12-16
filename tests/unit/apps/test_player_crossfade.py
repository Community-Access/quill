"""Overlap with two synthetic engines. Exercise real promotion and queue timing."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest
import wx

from quill.apps import player_mix, player_transitions
from quill.core.media.player_playlist import track_item
from quill.core.media.player_transitions import crossfade_seconds, overlap_levels
from quill.core.media.up_next_entry import UpNextEntry
from quill.core.speech.chapters import Chapter
from quill.ui.audio.mpv_engine import MpvAudioEngine
from quill.ui.media.player_preload import PreparedMusic
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import press, queue
from tests.unit.apps.test_player_effects import music as music
from tests.unit.apps.test_player_resume_policy import _book
from tests.unit.apps.test_player_resume_policy import listener as listener
from tests.unit.apps.test_player_sound import listening as listening


@pytest.fixture
def mix(music, quill_data_dir, monkeypatch):
    host = music
    paths = [_book(quill_data_dir, letter + ".mp3") for letter in "ABC"]
    host._replace_playlist([track_item(path) for path in paths], whole_book=False)
    host._mix_options = {n: Mock() for n in range(11)}
    host._gapless_row = Mock()
    old = host._player._engine
    old.is_playing.return_value = True
    old.position_ms.return_value = 14_000
    old.length_ms.return_value = 20_000
    old._parent = Mock()
    now = [100.0]
    later, posted = [], []
    monkeypatch.setattr(player_mix, "monotonic", lambda: now[0])
    monkeypatch.setattr(player_transitions, "monotonic", lambda: now[0])

    def create(engine, parent, *, on_loaded, on_finished, on_error, audio_device):
        engine._parent = parent
        engine._audio_device = audio_device
        engine._timer = Mock()
        engine._terminated = False
        engine._on_loaded = on_loaded
        engine._on_error = on_error
        engine._on_finished = on_finished
        engine._mpv = Mock()
        state = {"pause": "yes", "volume": "0"}

        def set_str(k, v):
            state[k] = v
            return 0

        engine._mpv.set_str.side_effect = set_str
        engine._mpv.get_flag.side_effect = lambda name: state.get(name) == "yes"
        engine._mpv.get_double.side_effect = lambda name: 45.0 if name == "duration" else 0.0
        engine.props = state

    monkeypatch.setattr(MpvAudioEngine, "__init__", create)
    host._player.Unbind = Mock()

    def defer(fn, *args):
        posted.append(lambda: fn(*args))

    def schedule(ms, fn, *args):
        assert ms == 40
        later.append(lambda: fn(*args))
        return Mock()

    monkeypatch.setattr(wx, "CallAfter", defer)
    monkeypatch.setattr(wx, "CallLater", schedule)
    host._change_mix(4)
    return SimpleNamespace(host=host, old=old, now=now, posted=posted, later=later, paths=paths)


def prepare(mix):
    mix.host._playback_clock()
    incoming = mix.host._primed
    assert isinstance(incoming, PreparedMusic)
    incoming._on_poll(None)
    assert incoming.duration == 45_000 and not incoming.is_playing()
    assert incoming.props["volume"] == "0"
    return incoming


def promote(mix):
    incoming = prepare(mix)
    mix.old.position_ms.return_value = 16_000
    mix.host._playback_clock()
    assert mix.host._player._engine is incoming
    assert mix.host._player.awaiting_audio
    assert not incoming.is_playing()
    return incoming


def test_up_next_holds_until_loaded_and_advances_once_even_if_old_engine_reaches_eof(mix):
    host = mix.host
    queue(host, 2)
    incoming = promote(mix)
    assert incoming.path == str(mix.paths[2])
    assert len(host._up_next.entries) == 1
    assert host._playlist_index == 0
    for callback in mix.posted[:]:
        callback()
    assert not host._up_next.entries and incoming.is_playing()
    assert host._list_library.recent[0].path == incoming.path
    mix.old._on_finished()
    assert host._player._engine is incoming and host._playlist_index == 0
    assert int(incoming.props["volume"]) == 0
    mix.now[0] += 2
    mix.later[-1]()
    assert int(incoming.props["volume"]) == 44
    mix.old.set_volume.assert_called_with(44)
    mix.now[0] += 2
    mix.later[-1]()
    assert int(incoming.props["volume"]) == 62
    assert host._leaving is None
    mix.old.terminate.assert_called_once()
    assert mix.old._parent.Unbind.call_count == 2
    incoming._mpv.command.assert_called_once_with("loadfile", incoming.path, "replace")


def test_stop_during_overlap_stops_both_and_late_tick_is_inert(mix):
    host = mix.host
    incoming = promote(mix)
    assert incoming.path == str(mix.paths[1])
    for cb in mix.posted[:]:
        cb()
    assert host._playlist_index == 1
    press(host, "V")
    mix.old.terminate.assert_called_once()
    assert not incoming.is_playing()
    incoming._mpv.set_str.reset_mock()
    mix.later[-1]()
    incoming._mpv.set_str.assert_not_called()


@pytest.mark.parametrize(
    "kind",
    ["book", "cue", "folder", "chapter", "stop", "sleep", "url", "repeat", "progress", "missing"],
)
def test_no_preload_for_books_web_sleep_invalid_or_stop_conditions(mix, kind):
    host = mix.host
    if kind == "book":
        mix.old.length_ms.return_value = 740_000
        mix.old.position_ms.return_value = 736_000
    elif kind == "cue":
        host._cue_chapters = {str(mix.paths[1]): [(0, "One")]}
    elif kind == "folder":
        host._whole_book = True
    elif kind == "chapter":
        host._read_chapters.return_value = [Chapter(1, "One", 0, 10_000)]
    elif kind == "stop":
        host._queue.stop_after_current = True
    elif kind == "sleep":
        host._sleep_deadline = 103
    elif kind == "url":
        host._up_next.restore((UpNextEntry("https://example.org/t.mp3", "Online"),))
    elif kind == "repeat":
        host._queue.repeat = "one"
    elif kind == "progress":
        host._up_next.restore((UpNextEntry(str(mix.paths[1]), "Story", position_ms=500),))
    elif kind == "missing":
        host._playlist[1] = track_item(mix.paths[1].with_name("missing.mp3"))
    host._make_preload = Mock()
    host._playback_clock()
    host._make_preload.assert_not_called()
    assert host._queue.stop_after_current == (kind == "stop")


@pytest.mark.parametrize("failure", ["error", "long", "short", "device", "disable", "changed"])
def test_abandoned_decoder_released_and_playlist_and_history_left_alone(mix, failure):
    host = mix.host
    incoming = prepare(mix)
    previous = host._heard[:]
    if failure == "error":
        incoming._on_error("Could not load.")
    elif failure == "long":
        incoming.duration = 700_000
    elif failure == "short":
        incoming.duration = 2_000
    elif failure == "device":
        incoming._audio_device = "different device"
    elif failure == "disable":
        host._change_mix(0)
    else:
        queue(host, 2)
    mix.old.position_ms.return_value = 16_000
    host._playback_clock()
    assert incoming._terminated
    assert host._player._engine is mix.old and host._playlist_index == 0
    assert host._heard == previous
    if failure == "changed":
        assert host._primed.path == str(mix.paths[2])
        assert len(host._up_next.entries) == 1
    else:
        assert host._primed is None


def test_mute_is_immediate_and_gain_modes_follow_promotion(mix):
    host = mix.host
    host._replay_gain = "album"
    incoming = promote(mix)
    for cb in mix.posted[:]:
        cb()
    assert incoming.props["replaygain"] == "album" and incoming.props["gapless-audio"] == "yes"
    host._player._on_mute_cb = None
    host._player.toggle_mute()
    assert host._player._muted and incoming.props["volume"] == "0"
    mix.old.terminate.assert_called_once()


def test_music_settings_survive_a_restart_and_invalid_numbers_fail_closed(mix):
    host = mix.host
    host._read_mix()
    assert host._gapless and host._crossfade == 4
    host._change_gapless()
    host._read_mix()
    assert not host._gapless
    mix.old._mpv.set_str.assert_has_calls([call("gapless-audio", "no")])
    for raw in (None, True, "-1", "11", "1.5", []):
        assert crossfade_seconds(raw) == 0
    for n in range(11):
        assert crossfade_seconds(str(n)) == n
        a, b = overlap_levels(n / 10)
        assert a * a + b * b == pytest.approx(1)


def test_new_load_before_promotion_callback_keeps_the_chosen_item_and_pending_queue(mix):
    host = mix.host
    queue(host, 2)
    incoming = promote(mix)
    assert incoming.path == str(mix.paths[2])
    assert host._open_launch_arguments([str(mix.paths[1])])
    assert host._leaving is None
    for cb in mix.posted[:]:
        cb()
    assert host._player.awaiting_audio
    assert host._player.item.path == str(mix.paths[1])
    assert [e.path for e in host._up_next.entries] == [str(mix.paths[2])]
    incoming._on_poll(None)
    assert host._list_library.recent[0].path == str(mix.paths[1])
    assert len(host._up_next.entries) == 1
    assert incoming.props["volume"] == "62"


def test_repeat_one_and_shuffle_do_not_override_an_explicit_queue(mix):
    host = mix.host
    host._queue.repeat = "one"
    host._queue.order = [0, 2, 1]
    assert host._mix_candidate() == ""
    host._queue.repeat = "all"
    assert host._mix_candidate() == str(mix.paths[2])
    queue(host, 1)
    assert host._mix_candidate() == str(mix.paths[1])
    host._queue.stop_after_current = True
    assert host._mix_candidate() == ""
    assert host._queue.stop_after_current
