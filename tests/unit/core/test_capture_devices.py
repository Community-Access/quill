from pathlib import Path

import pytest

from quill.core.capture_devices import (
    CaptureDevice,
    camera_monikers,
    dump_hidden_devices,
    load_hidden_devices,
    restore_selection,
    visible_devices,
)
from quill.core.quick_capture import QuickCaptureRequest, build_plan


def test_visibility_is_per_identity_and_survives_disconnect_and_reload():
    first = CaptureDevice("microphone", "windows-id-1", "Headset")
    second = CaptureDevice("microphone", "windows-id-2", "Headset")
    camera = CaptureDevice("camera", "windows-id-1", "Headset")
    hidden = load_hidden_devices(dump_hidden_devices({first.key: first}))
    assert visible_devices([], hidden, "microphone") == []
    assert visible_devices([second], hidden, "microphone") == [second]
    assert visible_devices([first, second], hidden, "microphone") == [second]
    assert visible_devices([camera], hidden, "camera") == [camera]
    assert restore_selection([second], first.key) == 0
    assert restore_selection([first, second], first.key) == 1
    assert restore_selection([first, second], None) == 0


def test_invalid_preferences_are_ignored():
    assert (
        load_hidden_devices([{}, "x", {"kind": ["camera"]}, {"kind": "camera", "identity": ""}])
        == {}
    )
    assert load_hidden_devices(None) == {}


def test_exact_directshow_selectors_distinguish_identical_names():
    cameras = camera_monikers(
        '[dshow] "USB camera" (video)\n'
        '[dshow]   Alternative name "@device_pnp_first"\n'
        '[dshow] "USB camera" (video)\n'
        '[dshow]   Alternative name "@device_pnp_second"\n'
        '[dshow] "No verified ID" (video)\n'
        '[dshow] "Microphone" (audio)\n'
        '[dshow]   Alternative name "@device_audio"\n'
    )
    assert [camera.identity for camera in cameras] == ["@device_pnp_first", "@device_pnp_second"]


def test_capture_uses_reviewed_endpoint_and_refuses_the_default(tmp_path: Path):
    with pytest.raises(ValueError, match="named microphone"):
        build_plan(
            QuickCaptureRequest("audio", tmp_path, microphone=True, require_named_microphone=True),
            recorder_pid=77,
        )
    plan = build_plan(
        QuickCaptureRequest(
            "both",
            tmp_path,
            microphone=True,
            require_named_microphone=True,
            microphone_device="Headset",
            microphone_endpoint="endpoint-22",
            camera_device="Desk Camera",
            camera_selector="@device_pnp_exact",
        ),
        recorder_pid=77,
    )
    mic = plan.source("microphone")
    assert mic.strict_endpoint and mic.endpoint_id == "endpoint-22" and mic.device == "Headset"
    assert plan.camera.device == "Desk Camera"
    assert plan.camera.selector == "@device_pnp_exact"


def test_studio_can_keep_existing_name_recovery_but_capture_cannot(monkeypatch):
    from quill.platform.windows import demo_devices

    replacement = demo_devices.Microphone(
        1, "Headset", "Windows WASAPI", 1, endpoint_id="replacement"
    )
    monkeypatch.setattr(demo_devices, "list_microphones", lambda **kwargs: [replacement])
    assert demo_devices.resolve_saved_microphone("Headset", "missing", strict=True) == (None, "")
    assert demo_devices.resolve_saved_microphone("Headset", "missing")[0] == replacement
    assert demo_devices.resolve_saved_microphone("Headset", "replacement", strict=True) == (
        replacement,
        "",
    )
