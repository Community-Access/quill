"""A temporary output retry must not decide the device for another play."""

from types import SimpleNamespace

import pytest

from quill.core.radio.models import RadioStation
from quill.ui.radio import output_device_guard as guard
from quill.ui.radio.playback_state import RadioPlayerState
from quill.ui.radio.player_controller import RadioPlayerController


@pytest.mark.parametrize("action", ["stop", "play", "choose", "accept-retry", "rechoose"])
def test_device_retry_cannot_persist_after_another_command(monkeypatch, action):
    monkeypatch.setattr(guard, "list_audio_devices", lambda: [])
    saved, routed = [], []
    station = RadioStation(name="First", stream_url="https://example.test/live")
    controller = object.__new__(RadioPlayerController)
    controller._state = SimpleNamespace(station=station, state=RadioPlayerState.CONNECTING)
    controller._output_device = "headphones"
    controller._previous_output_device = "speakers"
    controller._device_rescued = False
    controller._play_token = 1
    controller._engine = SimpleNamespace(
        set_audio_device=routed.append, close=lambda: None, load=lambda url: True
    )
    controller._enhance_relay = SimpleNamespace(stop=lambda: None)
    controller._set_state = lambda *a, **kw: None
    controller._resolve_playback_url = lambda station: station.stream_url
    controller._remember_resume_point = lambda: None
    controller._play_resolved_station = lambda station: routed.append(controller.output_device)
    controller.on_output_device_reverted = saved.append
    controller._on_output_device_error = lambda message: None

    assert guard.rescue_on_load_error(controller)
    assert routed == ["speakers"]
    target = "headphones"
    if action == "stop":
        controller.stop()
    elif action == "play":
        controller.play_station(RadioStation(name="Next", stream_url="https://example.test/next"))
    else:
        target = {"choose": "usb", "accept-retry": "speakers", "rechoose": "headphones"}[action]
        controller.set_output_device(target)
    guard.rescue_settled(controller, loaded=True)
    assert saved == []
    assert controller.output_device == target
    if action != "stop":
        assert routed[-1] == target
