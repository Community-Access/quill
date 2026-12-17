"""The wxMSW facts GATE-CTLLABEL's order and spin rules rest on, measured.

:mod:`quill.tools.control_label_order` classifies a caption built after its
control as ``misordered`` and a spin box nobody names as ``spin-unheard``. Both
rules are claims about what Windows does, so this file asks Windows: it builds
the shapes and reads the MSAA ``accName`` of the window that takes focus -- the
name NVDA and JAWS speak. If a wx upgrade changes any answer, the rules are
wrong and this says so before a listener does.
"""

from __future__ import annotations

import ctypes
import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="reads MSAA names")

GW_HWNDPREV = 3
OBJID_CLIENT = 0xFFFFFFFC


def _acc_name(hwnd: int) -> str | None:
    comtypes_client = pytest.importorskip("comtypes.client")
    from comtypes.automation import VARIANT

    comtypes_client.GetModule("oleacc.dll")
    from comtypes.gen.Accessibility import IAccessible

    pointer = ctypes.POINTER(IAccessible)()
    ctypes.oledll.oleacc.AccessibleObjectFromWindow(
        hwnd, OBJID_CLIENT, ctypes.byref(IAccessible._iid_), ctypes.byref(pointer)
    )
    return pointer.accName(VARIANT(0))


def _edit_of(ctrl) -> int:
    """The window that takes focus: a spin box's edit, otherwise the control."""
    import wx

    if isinstance(ctrl, wx.SpinCtrlDouble):
        (edit,) = [c for c in ctrl.GetChildren() if isinstance(c, wx.TextCtrl)]
        return edit.GetHandle()
    if isinstance(ctrl, wx.SpinCtrl):
        # wx.SpinCtrl's window is its arrows; the edit is the sibling before it.
        return ctypes.windll.user32.GetWindow(ctrl.GetHandle(), GW_HWNDPREV)
    return ctrl.GetHandle()


@pytest.fixture
def panel(wx_session_app):
    import wx

    frame = wx.Frame(None)
    yield wx.Panel(frame)
    frame.Destroy()


def _makers():
    import wx

    return {
        "TextCtrl": lambda p: wx.TextCtrl(p),
        "Choice": lambda p: wx.Choice(p, choices=["a"]),
        "Slider": lambda p: wx.Slider(p, value=1, minValue=0, maxValue=2),
        "ListBox": lambda p: wx.ListBox(p, choices=["a"]),
        "SpinCtrl": lambda p: wx.SpinCtrl(p),
    }


@pytest.mark.parametrize("kind", ["TextCtrl", "Choice", "Slider", "ListBox", "SpinCtrl"])
def test_a_caption_built_after_its_control_names_nothing_but_the_next_one(panel, kind):
    import wx

    make = _makers()[kind]
    wx.StaticText(panel, label="Previous field")
    late = make(panel)
    wx.StaticText(panel, label="Its own caption")
    wx.StaticText(panel, label="Right caption")
    early = make(panel)
    assert _acc_name(_edit_of(late)) == "Previous field"
    assert _acc_name(_edit_of(early)) == "Right caption"


@pytest.mark.parametrize("kind", ["TextCtrl", "Choice", "Slider", "ListBox"])
def test_a_spoken_name_overrides_the_caption_for_a_plain_control(panel, kind):
    import wx

    from quill.ui.spoken_name import set_spoken_name

    wx.StaticText(panel, label="Previous field")
    ctrl = _makers()[kind](panel)
    set_spoken_name(ctrl, "Spoken")
    assert _acc_name(_edit_of(ctrl)) == "Spoken"


def test_a_spoken_name_never_reaches_a_spin_ctrl_edit(panel):
    import wx

    from quill.ui.spoken_name import set_spoken_name

    wx.StaticText(panel, label="Previous field")
    spin = wx.SpinCtrl(panel)
    set_spoken_name(spin, "Spoken")
    assert _acc_name(_edit_of(spin)) == "Previous field"


def test_a_spin_ctrl_after_another_window_has_no_name_at_all(panel):
    import wx

    wx.StaticText(panel, label="From")
    first = wx.SpinCtrl(panel)
    second = wx.SpinCtrl(panel)
    assert _acc_name(_edit_of(first)) == "From"
    assert _acc_name(_edit_of(second)) is None


def test_only_a_spoken_name_reaches_a_spin_ctrl_double_edit(panel):
    import wx

    from quill.ui.spoken_name import set_spoken_name

    wx.StaticText(panel, label="Caption")
    unnamed = wx.SpinCtrlDouble(panel)
    wx.StaticText(panel, label="Caption")
    named = wx.SpinCtrlDouble(panel)
    set_spoken_name(named, "Speed, times normal")
    assert _acc_name(_edit_of(unnamed)) is None
    assert _acc_name(_edit_of(named)) == "Speed, times normal"


def test_moving_a_late_caption_in_the_tab_order_does_not_rename_the_control(panel):
    import wx

    wx.StaticText(panel, label="Previous field")
    ctrl = wx.TextCtrl(panel)
    wx.StaticText(panel, label="Moved caption").MoveBeforeInTabOrder(ctrl)
    assert _acc_name(_edit_of(ctrl)) == "Previous field"
