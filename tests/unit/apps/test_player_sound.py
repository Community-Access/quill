"""Use Player's actual commands, ready callback and disk format without a device."""

from __future__ import annotations

import json
from unittest.mock import Mock

import pytest

from quill.core.media.dsp import DspSettings
from quill.core.media.player_library import PlayerLibrary
from quill.core.media.player_navigation import time_at_speed
from quill.core.media.player_sound import (
    AppliedSound,
    ListeningChoices,
    SoundChoice,
    pitch_filter,
    supported_speed,
)
from quill.core.media.speed_scale import QUICK_SPEEDS, list_speeds
from quill.core.media.up_next import UpNextEntry
from quill.ui import speed_prefs
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import queue
from tests.unit.apps.test_player_resume_policy import _book, _loaded
from tests.unit.apps.test_player_resume_policy import listener as listener


@pytest.fixture
def listening(listener, monkeypatch):
    monkeypatch.setattr(speed_prefs, "fastest", lambda: 5.0)
    panel = listener._player
    panel._engine.max_speed = None
    panel._engine._mpv.set_str.return_value = 0
    panel._rate = Mock()
    panel._rates = list_speeds()
    panel._rate.GetSelection.return_value = 3
    panel._rate.SetSelection.side_effect = lambda idx: setattr(
        panel._rate.GetSelection, "return_value", idx
    )
    panel._volume, panel._mute_btn = Mock(), Mock()
    panel._volume.GetValue.return_value = 62
    panel._volume.SetValue.side_effect = lambda n: setattr(
        panel._volume.GetValue, "return_value", n
    )
    panel._labels = {}
    panel._muted = False
    listener._now_playing.GetValue.return_value = "One"
    listener._dsp_panel = Mock()
    listener._dsp_panel.settings.return_value = DspSettings()
    listener._start_sound()
    return listener


def test_choices_precedence_no_address_in_sound_file_and_legacy_can_be_forgotten(tmp_path):
    choices = ListeningChoices()
    path = str(tmp_path / "story.mp3")
    url = "https://example.org/voice?a=private"
    choices.put(path, "everything", SoundChoice(1.25))
    choices.put(path, "folder", SoundChoice(1.5))
    choices.put(path, "item", SoundChoice(1.75))
    choices.set_volume(url, 80)
    assert choices.resolve(path, SoundChoice(2), legacy=47) == AppliedSound(1.75, "item", 47)
    choices.put(path, "item", SoundChoice())
    assert choices.resolve(path, SoundChoice(2)).source == "playlist"
    assert choices.resolve(path) == AppliedSound(1.5, "folder")
    choices.set_volume(path, None)
    saved = json.dumps(choices.data())
    assert "private" not in saved and "story.mp3" not in saved
    restored = ListeningChoices(json.loads(saved))
    assert restored.resolve(path, legacy=47).volume is None
    assert restored.resolve(url) == AppliedSound(1.25, "everything", 80)
    with pytest.raises(ValueError):
        restored.put(url, "folder", SoundChoice(2))


@pytest.mark.parametrize(
    "bad", [True, False, None, float("nan"), float("inf"), 101, -1, "1", {}, []]
)
def test_malformed_choice(bad):
    assert SoundChoice.read({"speed": bad, "volume": bad}) == SoundChoice()


def test_override_applies_only_after_ready_and_carries_neither_level_nor_speed_to_next(
    listening, quill_data_dir
):
    host = listening
    panel = host._player
    path = _book(quill_data_dir, "A.mp3")
    second = _book(quill_data_dir, "B.mp3")
    host._sound_state.put(str(path), "item", SoundChoice(1.35, 80))
    assert host._open_launch_arguments([str(path)])
    assert panel.current_speed() == 1.0 and panel.volume() == 62
    _loaded(host, 50_000)
    assert panel.current_speed() == 1.35 and panel.volume() == 80
    panel._engine.set_rate.assert_called_with(1.35)
    assert "1.35x (item), volume 80" in host._file_info_text()
    assert "1.35x (item), volume 80" in host._row_status(0, str(path))
    panel._muted = True
    assert host._open_launch_arguments([str(second)])
    _loaded(host, 50_000)
    assert panel.current_speed() == 1 and panel.volume() == 62
    panel._engine.set_volume.assert_called_with(0)
    assert panel._muted


def test_list_menu_speed_before_play_and_item_commands_survive_playlist_rename(
    listening, quill_data_dir, monkeypatch
):
    host = listening
    path = _book(quill_data_dir, "A.mp3")
    queue(host, 0)
    pick = Mock(return_value=1.55)
    monkeypatch.setattr(speed_prefs, "ask_speed", pick)
    host._set_row_speed("up_next", 0)
    assert not host._player.has_media()
    assert "1.55x" in host._up_next_view.rows[0][-1]
    host._play_row(0)
    _loaded(host, 90_000)
    assert host._player.current_speed() == 1.55
    host._list_library.create("Desk", host._playlist_record())
    host._quick_speed(2.5)
    host._remember_rate("playlist")
    host._remember_volume(True)
    host._remember_rate("item", False)
    host._list_library.rename("Desk", "Weekend")
    saved = PlayerLibrary(quill_data_dir)
    assert saved.active == "Weekend"
    assert saved.sound.resolve(str(path), saved.current.sound) == AppliedSound(2.5, "playlist", 62)
    assert saved.sound.resolve(str(quill_data_dir / "B.mp3"), saved.current.sound).speed == 2.5
    assert host._row_sound(str(quill_data_dir / "other.mp3")).speed is None
    host._remember_volume(False)
    host._remember_rate("playlist", False)
    assert host._player.current_speed() == 1.0
    assert PlayerLibrary(quill_data_dir).sound.resolve(str(path), legacy=68).volume is None
    pick.return_value = None
    host._set_row_speed("playlist", 0)
    assert host._row_sound(str(path)) == AppliedSound()


def test_menu_keys_reach_actual_player_and_command_palette_labels(
    listening, monkeypatch, quill_data_dir
):
    import wx

    host = listening
    path = _book(quill_data_dir, "A.mp3")
    assert host._open_launch_arguments([str(path)])
    _loaded(host, 80_000)
    labels, actions = {}, {}

    def append(key, label):
        labels[label.replace("&", "")] = key
        return Mock()

    monkeypatch.setattr(wx, "NewIdRef", iter(range(1, 100)).__next__)
    monkeypatch.setattr(wx, "Menu", lambda: Mock(Append=append))
    host.frame = Mock()
    host.frame.Bind.side_effect = lambda _, fn, id: actions.update({id: fn})
    host._keep_menu_ids = Mock()
    host._sound_menu(wx.Menu())
    for number, speed in enumerate(QUICK_SPEEDS, 1):
        label = next(s for s in labels if s.endswith(f"\tCtrl+Alt+Shift+{number}"))
        actions[labels[label]](None)
        assert host._player.current_speed() == speed
    for name, key in [
        ("Remember Volume for This Item", "V"),
        ("Remember Speed for This Item", "E"),
        ("Forget Its Speed", "K"),
        ("Forget Its Volume", "M"),
    ]:
        actions[labels[f"{name}\tCtrl+Alt+Shift+{key}"]](None)
        assert host.said[-1].startswith(("Remembered", "Forgot"))
    assert not host._row_sound(str(path)).status()


def test_fallback_limit_shows_applied_speed_and_disables_quick_choice(listening, quill_data_dir):
    host = listening
    assert host._open_launch_arguments([str(_book(quill_data_dir, "A.mp3"))])
    _loaded(host, 50_000)
    host._player._engine.max_speed = lambda: 4.0
    host._quick_rows = {4: Mock(), 5: Mock()}
    host._sync_sound_rows()
    assert host._player._rates[-1] == 4
    host._quick_rows[5].Enable.assert_called_once_with(False)
    host._quick_speed(5)
    assert host._player.current_speed() == 4
    assert "up to 4 times" in host.said[-1]
    assert supported_speed(None, 55) == 55
    assert "10 seconds at 10 times" in time_at_speed(0, 100_000, 10)
    assert UpNextEntry.from_dict({"path": "a.mp3", "speed": 10}).speed == 10


def test_pitch_composes_with_gain_and_high_tempo_and_refusal_keeps_previous_chain(
    listening, quill_data_dir, monkeypatch
):
    host = listening
    assert host._open_launch_arguments([str(_book(quill_data_dir, "A.mp3"))])
    _loaded(host, 50_000)
    monkeypatch.setattr(speed_prefs, "fastest", lambda: 14.0)
    host._quick_speed(10)
    host._dsp_panel.settings.return_value = DspSettings(boost_db=3)
    engine = host._player._engine
    host._step_pitch(1)
    assert "volume" in engine._af_chain
    assert "rubberband=pitch=1.05946309" in engine._af_chain
    assert engine._mpv.set_str.call_args.args[1].endswith("scaletempo2=max-speed=14")
    assert host._player.current_speed() == 10
    last = engine._af_chain
    engine._mpv.set_str.side_effect = [-8, 0, 0]
    host._step_pitch(1)
    assert engine._af_chain == last and host._pitch == 1
    assert "Rubber Band" in host.said[-1]
    host._step_pitch(0)
    assert "rubberband" not in engine._af_chain
    assert "volume" in engine._af_chain and host._pitch == 0
    assert pitch_filter(-12).endswith("=0.50000000]")
    with pytest.raises(ValueError):
        pitch_filter(13)


def test_remember_after_a_manual_change_does_not_make_it_the_next_song_default(
    listening, quill_data_dir
):
    host = listening
    first, second = (_book(quill_data_dir, name) for name in ("A.mp3", "B.mp3"))
    assert host._open_launch_arguments([str(first)])
    _loaded(host, 20_000)
    host._player._volume.SetValue(85)
    host._quick_speed(2.5)
    host._remember_rate("item")
    host._remember_volume(True)
    for path, rate, volume in [(second, 1, 62), (first, 2.5, 85)]:
        assert host._open_launch_arguments([str(path)])
        _loaded(host, 20_000)
        assert host._player.current_speed() == rate
        assert host._player.volume() == volume
