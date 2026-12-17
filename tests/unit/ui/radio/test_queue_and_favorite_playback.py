"""Radio transport and recording choices, with neither a device nor a live stream."""

from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from quill.core.radio import transport_commands
from quill.core.radio.favorites import RadioFavoritesStore, place_station
from quill.core.radio.models import RadioStation
from quill.ui.radio import (
    quick_play,
    record_station_dialog,
    schedule_recording_dialog,
    track_end,
    transport_keys,
)
from quill.ui.radio.playback_state import RadioPlaybackState, RadioPlayerState
from quill.ui.radio.player_controller import RadioPlayerController
from quill.ui.radio.recordings_manager_dialog import RecordingsManagerDialog


@pytest.mark.parametrize("queue", [False, True])
@pytest.mark.parametrize("action", ["stop", "replace_and_stop", "natural_end"])
@pytest.mark.parametrize("repeat", ["off", "one"])
def test_recordings_queue_respects_controller_stop(queue, action, repeat):
    player = RadioPlayerController.__new__(RadioPlayerController)
    player._play_token = 0
    player.dial_quiet = True
    player._on_state_changed = None
    player._engine = Mock()
    player._enhance_relay = Mock()
    player._remember_resume_point = Mock()
    played = []

    def play(station):
        played.append(station.name)
        player._state = RadioPlaybackState(
            state=RadioPlayerState.PLAYING, station=station, muted=False, volume_percent=50
        )

    player._play_resolved_station = play
    dialog = RecordingsManagerDialog.__new__(RecordingsManagerDialog)
    dialog._entries = [
        SimpleNamespace(name=name, path=f"{name}.mp3", status="finished") for name in ["A", "B"]
    ]
    dialog._controller = player
    dialog._history = SimpleNamespace(recordings_repeat=repeat)
    dialog._announce = Mock()
    dialog._list = Mock()
    dialog._list.GetFirstSelected.return_value = 0
    dialog._selected = lambda: dialog._entries[0]
    dialog._on_selection_changed = Mock()
    dialog._is_entry_playing = lambda _entry: False
    dialog._playable_rows = lambda: [0, 1]
    if queue:
        dialog._play_row(0)
    else:
        dialog._on_play()
    assert player.play_token == dialog._queue_token == 1
    if action == "natural_end":
        track_end.handle(player)
    else:
        if action == "replace_and_stop":
            player.play_station(RadioStation(name="Other", stream_url="https://example.invalid/x"))
        host = SimpleNamespace(_radio_controller=player, _announce=Mock())
        assert transport_keys.perform(host, transport_commands.STOP)
    assert player.state.state is RadioPlayerState.STOPPED
    dialog._advance_queue_if_finished()
    dialog._advance_queue_if_finished()
    expected = {
        "stop": ["A"],
        "replace_and_stop": ["A", "Other"],
        "natural_end": ["A", "A" if repeat == "one" else "B"],
    }
    assert played == expected[action]


def _favorites():
    store = RadioFavoritesStore()
    place = place_station("genre:jazz", "A Jazz folder")
    station = RadioStation(name="B Station", stream_url="https://example.invalid/b")
    store.add(place)
    store.add(station)
    return store, place, station


def test_quick_play_preserves_slot_numbers_and_explains_a_browse_place():
    store, _, station = _favorites()
    played, said = [], []
    for slot in (1, 2):
        quick_play.play_favorite_slot(
            slot,
            favorites=store,
            history=SimpleNamespace(favorites_sort="az", folder_sort_orders={}),
            controller=SimpleNamespace(play_station=played.append),
            announce=said.append,
        )
    assert played == [station]
    assert "A Jazz folder" in said[0] and "browse" in said[0].lower()
    assert said[1] == "Playing favorite 2: B Station."


def test_record_station_never_offers_a_place_even_as_now_playing(monkeypatch):
    store, place, station = _favorites()
    wx = MagicMock()
    monkeypatch.setitem(sys.modules, "wx", wx)
    monkeypatch.setattr(record_station_dialog, "spin_value", lambda _box: 60)
    dialog = record_station_dialog.RecordStationDialog(None, favorites=store, now_playing=place)
    assert wx.Choice.call_args.kwargs["choices"] == [station.name]
    dialog._station_choice.GetSelection.return_value = 0
    dialog._on_start(None)
    assert dialog._result == (station, 60)


def test_schedule_station_choices_still_fill_the_matching_stream(monkeypatch):
    store, _, station = _favorites()
    wx = MagicMock()
    wx.Choice.side_effect = lambda *_a, **_kw: Mock()
    wx.TextCtrl.side_effect = lambda *_a, **_kw: Mock()
    monkeypatch.setitem(sys.modules, "wx", wx)
    monkeypatch.setattr(schedule_recording_dialog, "dip_size", lambda _w, x, y: (x, y))
    monkeypatch.setattr(schedule_recording_dialog, "apply_modal_ids", Mock())
    monkeypatch.setattr(schedule_recording_dialog, "bind_close_button", Mock())
    cls = schedule_recording_dialog.ScheduleRecordingDialog
    monkeypatch.setattr(cls, "_refresh_list", Mock())
    dialog = cls(None, entries=[], favorites=store, on_add=Mock(), on_remove=Mock())
    assert wx.Choice.call_args_list[0].kwargs["choices"] == [
        "(type the details below)",
        station.name,
    ]
    dialog._favorite_choice.GetSelection.return_value = 1
    dialog._favorite_choice.Bind.call_args.args[1](None)
    dialog._name_ctrl.SetValue.assert_called_with(station.name)
    dialog._url_ctrl.SetValue.assert_called_with(station.stream_url)
