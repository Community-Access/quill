"""Moving through the Copy Tray list must never copy one slot over the next."""

from __future__ import annotations

import pytest
import wx

from quill.core.copy_tray import CopyTray
from quill.ui.copy_tray_dialog import CopyTrayDialog
from tests.wx_session import shared_wx_app


@pytest.fixture
def tray_dialog(tmp_path, monkeypatch):
    shared_wx_app()
    # Moving between slots enables the Paste Clipboard button from the real
    # clipboard; on a CI runner that read can hang for minutes. These tests are
    # about the slots, so the clipboard is empty and never touched.
    monkeypatch.setattr(CopyTrayDialog, "_clipboard_text", lambda _self: "")
    tray = CopyTray(tmp_path)
    tray.copy_to(1, "A")
    tray.set_label(1, "first")
    tray.copy_to(2, "B")
    tray.set_label(2, "second")
    dialog = CopyTrayDialog(None, tray)
    yield tray, dialog
    dialog.dialog.Destroy()


def _move_to(dialog: CopyTrayDialog, n: int) -> None:
    dialog._listbox.SetSelection(n - 1)  # the list is already on the new row...
    dialog._on_slot_changed(None)  # ...when EVT_LISTBOX arrives


def test_arrowing_to_another_slot_leaves_both_slots_alone(tray_dialog) -> None:
    tray, dialog = tray_dialog

    _move_to(dialog, 2)

    assert tray.slot(1).text == "A" and tray.slot(1).label == "first"
    assert tray.slot(2).text == "B" and tray.slot(2).label == "second"
    assert dialog._content_ctrl.GetValue() == "B"
    assert dialog._label_ctrl.GetValue() == "second"


def test_an_edit_in_flight_is_saved_to_the_slot_it_was_made_in(tray_dialog) -> None:
    tray, dialog = tray_dialog
    dialog._content_ctrl.SetValue("A edited")

    _move_to(dialog, 2)

    assert tray.slot(1).text == "A edited"
    assert tray.slot(2).text == "B"
    assert wx.GetApp() is not None


def test_paste_and_pin_keep_distinct_keys_after_toggling_and_changing_slots(tray_dialog):
    tray, dialog = tray_dialog
    pin = dialog._btn_pin

    def click_pin():
        event = wx.CommandEvent(wx.EVT_BUTTON.typeId, pin.GetId())
        event.SetEventObject(pin)
        pin.GetEventHandler().ProcessEvent(event)

    assert dialog._btn_paste.GetLabel() == "&Paste"
    assert pin.GetLabel() == "P&in"
    click_pin()
    assert tray.slot(1).pinned
    assert pin.GetLabel() == "Unp&in"
    assert dialog._btn_paste.GetLabel() == "&Paste"

    _move_to(dialog, 2)
    assert pin.GetLabel() == "P&in"
    _move_to(dialog, 1)
    assert pin.GetLabel() == "Unp&in"
    click_pin()
    assert not tray.slot(1).pinned
    assert pin.GetLabel() == "P&in"
    assert dialog._btn_paste.IsEnabled()
    assert tray.slot(1).text == "A" and tray.slot(2).text == "B"
