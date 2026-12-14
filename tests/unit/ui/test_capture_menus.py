"""Check Capture's real wx menu; its dynamic table bypasses the AST gate."""

import os
import re
import sys

import pytest


def _letter(label):
    match = re.search(r"(?<!&)&([^&\s])", label)
    return match.group(1).casefold() if match else ""


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)
def test_every_capture_menu_action_has_a_unique_native_access_letter(
    wx_session_app,
    wx_call_after,
    quill_data_dir,
    monkeypatch,
    closed_machine_doors,
):
    from quill.apps.capture import CaptureFrame

    # No hardware enumeration or deferred startup on the test device.
    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    try:
        bar = window.frame.GetMenuBar()
        assert bar.GetMenuCount() >= 4
        top = [_letter(bar.GetMenuLabel(i)) for i in range(bar.GetMenuCount())]
        assert "" not in top and len(top) == len(set(top))
        total = 0
        for index in range(bar.GetMenuCount()):
            menu = bar.GetMenu(index)
            labels = [item.GetItemLabel() for item in menu.GetMenuItems() if not item.IsSeparator()]
            access = [_letter(label) for label in labels]
            assert "" not in access, labels
            assert len(access) == len(set(access)), labels
            total += len(labels)
        assert total >= 25  # a partially represented dynamic menu is not a pass
        controls = (
            window.refresh_btn,
            # Change save folder and Save choices as preset gave their letters
            # (G, S) to Record again and Edit in Studio, used after every take.
            window.studio_btn,
            window.again_btn,
            window.camera_btn,
            window.check_btn,
            window.record_btn,
            window.mute_btn,
            window.pause_btn,
            window.hide_btn,
            window.stop_btn,
            window.discard_btn,
            window.play_btn,
        )
        access = [_letter(control.GetLabel()) for control in controls]
        assert "" not in access and len(access) == len(set(access)), access
        assert not set(access).intersection(top), access
        assert window.mode.GetName() == "Recording mode"
        assert window.mic_device.GetName() == "Microphone device"
        assert window.details.GetName() == "Recording details"
    finally:
        window.frame.Close()
