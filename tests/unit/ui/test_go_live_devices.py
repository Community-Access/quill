"""The Go Live window's microphone and Hear the broadcast choices, and the live window's
two new buttons (drop.md B3, G3 and G10, 2026-12-11). Shared by Studio and Capture.
"""

from __future__ import annotations

import pytest
import wx

from quill.core.streaming import StreamSettings
from quill.ui.studio_go_live import GoLiveDialog
from quill.ui.studio_live_status import LiveStatusFrame


@pytest.fixture
def parent(wx_session_app):
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


def _dialog(parent, settings, *, microphones=(), outputs=()):
    return GoLiveDialog(
        parent,
        settings,
        "pw",
        check=lambda s, p, done: None,
        test=lambda s, p: None,
        confirm=lambda text, title: True,
        microphones=list(microphones),
        outputs=list(outputs),
    )


MICS = [("Laptop mic", "id-1"), ("Headset", "id-2")]


def test_the_chosen_microphone_and_its_identity_reach_the_settings(parent):
    dialog = _dialog(
        parent, StreamSettings(host="a.example", microphone="Headset"), microphones=MICS
    )
    try:
        assert dialog.microphone.GetStringSelection() == "Headset"
        built = dialog.build()
        assert (built.microphone, built.microphone_id) == ("Headset", "id-2")
        dialog.microphone.SetSelection(0)
        assert dialog.build().microphone_id == "id-1"
    finally:
        dialog.Destroy()


def test_a_remembered_microphone_that_is_missing_stays_chosen_by_name(parent):
    settings = StreamSettings(host="a.example", microphone="USB mic", microphone_id="id-9")
    dialog = _dialog(parent, settings, microphones=MICS)
    try:
        assert dialog.microphone.GetStringSelection() == "USB mic (not connected)"
        built = dialog.build()
        assert (built.microphone, built.microphone_id) == ("USB mic", "id-9")
    finally:
        dialog.Destroy()


def test_hear_the_broadcast_starts_off_and_keeps_the_chosen_output(parent):
    outputs = ["Speakers", "Headphones"]
    dialog = _dialog(parent, StreamSettings(host="a.example"), outputs=outputs)
    try:
        assert dialog.monitor.GetStringSelection() == "Off"
        assert dialog.build().monitor_device == ""
        dialog.monitor.SetSelection(2)
        assert dialog.build().monitor_device == "Headphones"
    finally:
        dialog.Destroy()
    again = _dialog(parent, StreamSettings(monitor_device="Headphones"), outputs=outputs)
    try:
        assert again.monitor.GetStringSelection() == "Headphones"
    finally:
        again.Destroy()


def test_changing_the_microphone_asks_for_a_new_check(parent):
    dialog = _dialog(parent, StreamSettings(host="a.example"), microphones=MICS)
    try:
        dialog.checked = (StreamSettings(), "pw")
        event = wx.CommandEvent(wx.wxEVT_CHOICE, dialog.microphone.GetId())
        event.SetEventObject(dialog.microphone)
        dialog.microphone.GetEventHandler().ProcessEvent(event)
        assert dialog.checked is None
    finally:
        dialog.Destroy()


def test_the_new_choices_carry_help(parent):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # SetHelpText stores nothing without one
    dialog = _dialog(parent, StreamSettings(), microphones=MICS, outputs=["Headphones"])
    try:
        assert "rather than using a different microphone" in dialog.microphone.GetHelpText()
        assert "Choose headphones" in dialog.monitor.GetHelpText()
    finally:
        dialog.Destroy()


def test_the_live_window_hears_and_asks(wx_session_app):
    calls = []
    frame = LiveStatusFrame(
        status=lambda: "On air.",
        update_title=lambda _t: None,
        mute=lambda: None,
        stop=lambda: None,
        hear=lambda **kwargs: calls.append(("hear", kwargs)),
        listeners=lambda: calls.append("who"),
    )
    try:
        assert frame.hear is not None
        assert frame.hear.GetLabel() == "&Hear the broadcast"
        frame.set_hearing(True)
        assert frame.hear.GetLabel() == "Stop &hearing the broadcast"
        for button in [c for c in frame.GetChildren()[0].GetChildren() if isinstance(c, wx.Button)]:
            if button.GetLabel() in ("Stop &hearing the broadcast", "&Who is listening"):
                event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
                event.SetEventObject(button)
                button.GetEventHandler().ProcessEvent(event)
        # From the button, the button's new label is what is heard (no second sentence).
        assert calls == [("hear", {"from_button": True}), "who"]
        buttons = [c for c in frame.GetChildren()[0].GetChildren() if isinstance(c, wx.Button)]
        assert buttons[-1].GetId() == wx.ID_CLOSE  # Close last in Tab order
    finally:
        frame.finish()
