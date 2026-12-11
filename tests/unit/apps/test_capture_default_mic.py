"""The Windows default microphone, chosen on purpose (missing.md, 2026-12-11).

Capture still never falls back to the default on its own; the person may now
choose "Windows default microphone", which Check resolves to a real device and
the request pins, so a recording never switches mid-take.
"""

from __future__ import annotations

import os
import sys

import pytest

from quill.core.capture_devices import (
    WINDOWS_DEFAULT,
    CaptureDevice,
    resolve_windows_default,
    windows_default_row,
)

HEADSET = CaptureDevice("microphone", "{0.0.1.00000000}.{headset}", "Logi USB Headset")
LAPTOP = CaptureDevice("microphone", "{0.0.1.00000000}.{laptop}", "Microphone Array")


def test_the_row_names_the_device_it_stands_for_now():
    assert windows_default_row([HEADSET, LAPTOP], HEADSET.identity).label == (
        "Windows default microphone (now: Logi USB Headset)"
    )
    assert windows_default_row([HEADSET], "").label == (
        "Windows default microphone (none connected now)"
    )
    assert resolve_windows_default([HEADSET, LAPTOP], LAPTOP.identity) == LAPTOP
    assert resolve_windows_default([HEADSET], "{gone}") is None


needs_wx = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)


@pytest.fixture
def capture(wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors):
    from quill.apps.capture import CaptureFrame
    from quill.platform.windows import capture_devices

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    window.windows_default = HEADSET.identity
    monkeypatch.setattr(capture_devices, "default_microphone_id", lambda: window.windows_default)
    window._device_inventory = [HEADSET, LAPTOP]
    window._default_mic_id = HEADSET.identity
    window._apply_device_visibility()
    yield window
    window.frame.Close()


@needs_wx
def test_it_is_offered_first_and_pins_the_device_check_found(capture):
    choices = [capture.mic_device.GetString(i) for i in range(capture.mic_device.GetCount())]
    assert choices[:2] == [
        "Choose a microphone",
        "Windows default microphone (now: Logi USB Headset)",
    ]
    capture.mic.SetValue(True)
    capture.mic_device.SetSelection(1)
    request = capture._request()
    assert (request.microphone_device, request.microphone_endpoint) == (
        "Logi USB Headset",
        HEADSET.identity,
    )
    # Windows changes its default after the request is made: it keeps its device.
    capture.windows_default = LAPTOP.identity
    assert request.microphone_device == "Logi USB Headset"
    assert capture._request().microphone_device == "Microphone Array"  # the next Check


@needs_wx
def test_with_no_default_connected_nothing_is_substituted(capture):
    capture.mic.SetValue(True)
    capture.mic_device.SetSelection(1)
    capture.windows_default = ""
    capture._default_mic_id = ""
    request = capture._request()
    assert request.microphone_device == "" and request.require_named_microphone


@needs_wx
def test_a_named_choice_is_never_replaced_by_the_default(capture):
    capture.mic.SetValue(True)
    capture.mic_device.SetSelection(3)  # Microphone Array, by name
    capture.windows_default = HEADSET.identity
    assert capture._request().microphone_device == "Microphone Array"
    assert (
        capture._selected_device(capture.mic_device, capture._microphones).identity
        != WINDOWS_DEFAULT
    )
