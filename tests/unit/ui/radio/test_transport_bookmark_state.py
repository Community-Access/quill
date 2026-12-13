"""Walk Radio's Stop, Play, Bookmark This Moment and Go There routes offline."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

import pytest

from quill.core import bookmark_anchors
from quill.core.radio import transport_commands as tc
from quill.core.radio.models import RadioStation
from quill.ui.radio import bookmarks_wiring, transport_keys
from quill.ui.radio.playback_state import RadioPlaybackState, RadioPlayerState
from quill.ui.radio.player_panel import PlayerPanel


def _state(station: RadioStation, phase: RadioPlayerState) -> RadioPlaybackState:
    return RadioPlaybackState(state=phase, station=station, muted=False, volume_percent=50)


def test_stop_retires_transport_and_panel_but_play_can_restart() -> None:
    pytest.importorskip("wx")
    from quill.ui.radio.player_controller import RadioPlayerController

    station = RadioStation(name="News", stream_url="https://example.invalid/radio")
    controller: Any = object.__new__(RadioPlayerController)
    controller._state = _state(station, RadioPlayerState.PLAYING)
    controller._engine = Mock()
    controller._enhance_relay = Mock()
    controller._remember_resume_point = Mock()
    controller._play_token = 3
    controller._on_state_changed = None
    controller.dial_quiet = True
    controller.play_station = Mock()
    host = SimpleNamespace(_radio_controller=controller, _announce=Mock())
    panel: Any = object.__new__(PlayerPanel)
    panel._host = host
    panel._fav_btn = Mock()
    panel._status = Mock()
    panel._status.HasFocus.return_value = False

    panel._run(tc.STOP)
    assert controller.state.station is station
    panel._status.ChangeValue.assert_called_once_with("Nothing is playing.")
    panel._fav_btn.Enable.assert_called_once_with(False)
    for command in (tc.STOP, tc.SPEED_UP):
        assert not transport_keys.perform(host, command)
        host._announce.assert_called_with("Nothing is playing.")
    controller._engine.close.assert_called_once_with()
    controller.play_station.assert_not_called()
    # The original Stop button is now Play. The command follows the label.
    panel._run(tc.STOP)
    controller.play_station.assert_called_once_with(station)


@pytest.mark.parametrize("phase", list(RadioPlayerState))
def test_retained_recording_only_has_a_position_while_loaded(phase: RadioPlayerState) -> None:
    recording = RadioStation(name="Talk", stream_url="talk.wav", is_recording=True)
    controller = SimpleNamespace(state=_state(recording, phase), position_ms=Mock(return_value=500))
    host = SimpleNamespace(_radio_controller=controller)
    if phase in {RadioPlayerState.STOPPED, RadioPlayerState.ERROR}:
        assert bookmarks_wiring.target_for(host) == ("", 0, "")
        controller.position_ms.assert_not_called()
        assert transport_keys._state(host) == (False, False)
    else:
        assert bookmarks_wiring.target_for(host) == ("recording:talk.wav", 500, "Talk")
        assert transport_keys._state(host) == (True, True)


def _bookmark_and_return(station: RadioStation, kind: str) -> Any:
    controller = SimpleNamespace(
        state=_state(station, RadioPlayerState.PLAYING),
        play_token=4,
        position_ms=lambda: 90_000,
        play_station=Mock(),
    )
    jumps: dict[str, Any] = {}
    host: Any = SimpleNamespace(_radio_controller=controller, _register_bookmark_jumps=jumps.update)
    bookmarks_wiring.register(host)
    anchor, position, title = host._bookmark_target()
    assert bookmark_anchors.kind_of(anchor) == kind
    assert (position, title) == (90_000, station.name)
    jumps[kind](anchor, SimpleNamespace(position_ms=position, title=title))
    controller.play_station.assert_called_once()
    returned = controller.play_station.call_args.args[0]
    assert returned.stream_url == station.stream_url
    assert returned.is_recording == station.is_recording
    return controller


@pytest.mark.parametrize("suffix", [".mp3", ".ogg", ".opus", ".m4a", ".flac", ".MP3"])
def test_live_station_with_audio_suffix_tunes_in_without_seeking(suffix: str) -> None:
    station = RadioStation(
        name="News",
        stream_url=f"https://example.invalid/live{suffix}",
        source="Live Recordings FM" if suffix == ".MP3" else "",
    )
    controller = _bookmark_and_return(station, bookmark_anchors.STATION)
    assert not hasattr(controller, "_start_at")


def test_declared_remote_recording_can_seek_without_a_file_suffix() -> None:
    url = "https://example.invalid/archive/42"
    station = RadioStation(name="Talk", stream_url=url, is_recording=True)
    controller = _bookmark_and_return(station, bookmark_anchors.RECORDING)
    assert controller._start_at == (url, 90_000, 5)


@pytest.mark.parametrize("from_queue", [False, True])
def test_recordings_play_and_queue_both_support_go_there(from_queue: bool) -> None:
    from quill.ui.radio.recordings_manager_dialog import RecordingsManagerDialog
    from quill.ui.radio.recordings_queue import RecordingsQueueMixin

    entry = SimpleNamespace(name="Talk", path=Path("recordings") / "talk.wav", status="finished")
    dialog: Any = SimpleNamespace(
        _selected=lambda: entry,
        _entries=[entry],
        _is_entry_playing=lambda entry: False,
        _controller=SimpleNamespace(play_station=Mock(), play_token=2),
        _list=Mock(),
        _announce=Mock(),
        _on_selection_changed=Mock(),
    )
    dialog._list.GetFirstSelected.return_value = 0
    if from_queue:
        RecordingsQueueMixin._play_row(dialog, 0)
    else:
        RecordingsManagerDialog._on_play(dialog)
    assert (dialog._queue_row, dialog._queue_token) == (0, 2)
    station = dialog._controller.play_station.call_args.args[0]
    assert station.is_recording
    controller = _bookmark_and_return(station, bookmark_anchors.RECORDING)
    assert controller._start_at == (str(entry.path), 90_000, 5)
