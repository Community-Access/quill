"""Native Radio controller routes explicit followed rows to an ephemeral capability."""

from __future__ import annotations

import pytest

from quill.core.radio.favorites import RadioFavoritesStore
from quill.core.radio.models import RadioStation
from quill.core.radio.public_audio_session import is_guarded_session
from quill.core.radio.recording_commands import is_recording_address
from quill.io import public_radio_audio
from quill.ui.radio.playback_state import RadioPlayerState
from quill.ui.radio.player_controller import RadioPlayerController

URL = "https://radio.example.org/live"
HLS = "https://radio.example.org/live/index.m3u8"
CAPABILITY = "http://127.0.0.1:43211/" + "a" * 43 + "/stream"


class Relay:
    instances = []

    def __init__(self, address):
        assert address in (URL, HLS)
        self.stopped = False
        self.instances.append(self)

    def start(self):
        return CAPABILITY

    def stop(self):
        self.stopped = True


class Engine:
    def __init__(self):
        self.loaded = []

    def load(self, source):
        self.loaded.append(source)
        return True

    def close(self):
        pass

    def play(self):
        pass

    def set_volume(self, _volume):
        pass


@pytest.fixture
def player(monkeypatch):
    monkeypatch.setattr(public_radio_audio, "GuardedPublicAudioRelay", Relay)
    Relay.instances.clear()
    from quill.ui.radio import engine_selection, player_controller

    engine = Engine()
    monkeypatch.setattr(player_controller, "create_windows_engine", lambda *_a, **_kw: engine)
    monkeypatch.setattr(player_controller, "install_spotify_poll", lambda *_a: None)
    monkeypatch.setattr(player_controller, "post_cue", lambda *_a: None)
    monkeypatch.setattr(engine_selection, "mpv_output_device_available", lambda: False)
    controller = RadioPlayerController(object(), playback_engine="wx")
    yield controller, engine
    controller.shutdown()


def _row(address=URL):
    return RadioStation(
        name="Public station",
        stream_url=address,
        source="Followed playlist",
        playlist_source_url="https://lists.example.org/public.m3u",
    )


@pytest.mark.parametrize("address", [URL, HLS])
def test_native_controller_loads_capability_never_origin_and_stop_releases(player, address):
    controller, engine = player
    controller.play_station(_row(address))
    assert engine.loaded == [CAPABILITY]
    assert controller.state.state is RadioPlayerState.CONNECTING
    station = controller.state.station
    assert is_guarded_session(station)
    assert station.to_dict()["stream_url"] == ""
    assert RadioStation.from_dict(station.to_dict()) is None
    assert not RadioFavoritesStore().add(station)
    assert not RadioFavoritesStore().add(_row())
    assert not is_recording_address(CAPABILITY)
    assert controller.current_playback_url() == ""
    controller._on_loaded(0)
    assert controller.state.state is RadioPlayerState.PLAYING
    relay = Relay.instances[0]
    controller.stop()
    assert relay.stopped
    controller.play_station(station)
    assert engine.loaded == [CAPABILITY]  # a stale capability fails closed
    assert controller.state.state is RadioPlayerState.ERROR


@pytest.mark.parametrize("address", [URL, HLS])
def test_native_error_does_not_call_ordinary_fallback(player, monkeypatch, address):
    controller, engine = player
    controller.play_station(_row(address))
    relay = Relay.instances[0]
    monkeypatch.setattr(
        controller, "_attempt_engine_fallback", lambda: pytest.fail("ordinary fallback reached")
    )
    relay.last_problem = "Unsupported unencrypted HLS format."
    controller._on_error("synthetic failure")
    assert relay.stopped
    assert controller.state.state is RadioPlayerState.ERROR
    assert controller.state.message == relay.last_problem
    assert engine.loaded == [CAPABILITY]


def test_normal_switch_releases_capability(player):
    controller, engine = player
    controller.play_station(_row())
    relay = Relay.instances[0]
    ordinary = "https://other.example.org/ordinary"
    controller.play_station(RadioStation("Ordinary", ordinary))
    assert relay.stopped
    assert engine.loaded == [CAPABILITY, ordinary]


def test_safe_mode_and_invalid_marker_do_not_open(player, monkeypatch):
    controller, engine = player
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    controller.play_station(_row())
    assert not Relay.instances and not engine.loaded
    assert controller.state.state is RadioPlayerState.ERROR


def test_guarded_completion_releases_and_never_reconnects(player, monkeypatch):
    from quill.ui.radio import track_end

    controller, engine = player
    controller.play_station(_row())
    relay = Relay.instances[0]
    monkeypatch.setattr(track_end, "handle", lambda *_a: pytest.fail("automatic retry reached"))
    controller._on_finished()
    assert relay.stopped
    assert controller.state.state is RadioPlayerState.ERROR
    assert engine.loaded == [CAPABILITY]


def test_guarded_row_cannot_warm_in_dial_and_ordinary_loopback_recording_unchanged():
    from quill.core.radio import dial_tuning as dial

    row = _row()
    assert not dial.row_tunes(dial.DialRow(row.stream_url, row, dial.FAVORITES, row.source))
    assert is_recording_address("http://127.0.0.1:8000/stream")
