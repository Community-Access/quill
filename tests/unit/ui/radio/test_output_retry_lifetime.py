"""A temporary output retry must not decide the device for another play."""

from types import SimpleNamespace

import pytest

from quill.core.radio.models import RadioStation
from quill.ui.radio import output_device_guard as guard
from quill.ui.radio.playback_state import RadioPlayerState
from quill.ui.radio.player_controller import RadioPlayerController


@pytest.mark.parametrize("action", ["stop", "play", "choose", "accept-retry", "rechoose"])
def test_device_retry_cannot_persist_after_another_command(monkeypatch, action):
    monkeypatch.setattr(guard, "cached_output_devices", lambda: [])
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


@pytest.mark.parametrize("cached", [False, True])
def test_change_and_rescue_use_only_cached_labels_even_for_disconnected_devices(
    monkeypatch, cached
):
    from unittest.mock import Mock

    from quill.ui.audio import output_routing
    from quill.ui.radio import mpv_radio_engine

    monkeypatch.setattr(output_routing, "_cached", None)
    if cached:
        output_routing.cache_output_devices([("usb", "USB Headphones"), ("old", "Old Speakers")])
    # Probe only the already-imported engine boundary, never a real device.
    probe = Mock(return_value=None)
    monkeypatch.setattr(mpv_radio_engine, "find_libmpv", probe)
    spoken = []
    station = RadioStation(name="Radio", stream_url="https://example.test/audio")
    host = SimpleNamespace(
        _engine=SimpleNamespace(set_audio_device=lambda _: None, load=lambda _: True),
        _state=SimpleNamespace(station=station, state=RadioPlayerState.PLAYING),
        _output_device="old",
        _device_rescued=False,
        _resolve_playback_url=lambda picked: picked.stream_url,
        _set_state=lambda *a, **kw: None,
        _on_output_device_error=spoken.append,
    )
    guard.change_device(host, "usb")
    assert guard.rescue_on_load_error(host)
    guard.rescue_settled(host, loaded=True)
    assert host._output_device == "old"
    label, old = ("USB Headphones", "Old Speakers") if cached else ("usb", "old")
    assert spoken == [f"{label} could not be opened, so the output device is back to {old}."]
    assert guard.device_label("removed") == "removed" and guard.device_label("") == "System default"
    probe.assert_not_called()
