"""F1 has one answer: the family help window, never wx's own help popup too.

wx answers the help event Windows sends for F1 by showing the control's (or
its window's) help text in an HTML Help popup, which takes the focus. The
nightly UIA run found it in Progress Settings: the family help window opened
and focus sat in a popup holding the chooser's help text. The provider keeps
the text for the family help window and shows nothing itself.
"""

from __future__ import annotations

import ctypes
import os
import sys
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.ui import app_context_help  # noqa: E402
from tests.wx_session import set_help_provider  # noqa: E402


def _visible_popups() -> list[str]:
    """Visible HTML Help popups owned by this process (Windows class hh_popup)."""
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    found: list[str] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd: int, _lparam: int) -> bool:
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == os.getpid() and user32.IsWindowVisible(hwnd):
            name = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(hwnd, name, 64)
            if name.value == "hh_popup":
                found.append(name.value)
        return True

    user32.EnumWindows(visit, 0)
    return found


@pytest.mark.skipif(sys.platform != "win32", reason="the popup is wxMSW's")
def test_a_help_event_keeps_the_text_and_pops_nothing_up(wx_session_app: Any) -> None:
    previous = set_help_provider(app_context_help._quiet_provider(wx))
    frame = wx.Frame(None)
    try:
        dialog = wx.SingleChoiceDialog(frame, "Which?", "Progress Settings", ["A", "B"])
        dialog.SetHelpText("Choose App settings for this app's preferences.")
        assert dialog.GetHelpText() == "Choose App settings for this app's preferences."
        listbox = next(c for c in dialog.GetChildren() if isinstance(c, wx.ListBox))
        event = wx.HelpEvent(
            wx.wxEVT_HELP, listbox.GetId(), wx.DefaultPosition, wx.HelpEvent.Origin_Keyboard
        )
        event.SetEventObject(listbox)
        listbox.GetEventHandler().ProcessEvent(event)
        wx_session_app.Yield()
        assert _visible_popups() == []
        dialog.Destroy()
    finally:
        frame.Destroy()
        set_help_provider(previous)
