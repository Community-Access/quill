"""Selection keys in Get Help from Support's multi-line fields (#3983).

A tester reported that Shift+Down, Shift+End and Ctrl+Shift+End did not
select in the report form's multi-line fields. The QUILL frame binds Shift+End
and Ctrl+Shift+End as editor commands, so an accelerator, a char hook or
dialog navigation that reached into this dialog would eat exactly those keys.

The keys are posted to the field's window, so they pass through the real wx
message loop (accelerator translation, IsDialogMessage, EVT_CHAR_HOOK) on the
way, and the native control does the selecting. The thread's keyboard state is
set for the modifiers, which is what the Edit control reads. Nothing is sent to
the desktop, so the test cannot type into another window.
"""

from __future__ import annotations

import sys
from typing import Any

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Win32 Edit control")

_WM_KEYDOWN = 0x0100
_WM_KEYUP = 0x0101
_VK_SHIFT, _VK_LSHIFT, _VK_CONTROL, _VK_LCONTROL = 0x10, 0xA0, 0x11, 0xA2
_VK_END, _VK_DOWN = 0x23, 0x28

_TEXT = "line one\nline two\nline three\nline four"


def _set_modifiers(*, shift: bool = False, ctrl: bool = False) -> None:
    import ctypes

    user32 = ctypes.windll.user32
    state = (ctypes.c_ubyte * 256)()
    user32.GetKeyboardState(state)
    for vk, down in ((_VK_SHIFT, shift), (_VK_LSHIFT, shift), (_VK_CONTROL, ctrl)):
        state[vk] = 0x80 if down else 0
    state[_VK_LCONTROL] = 0x80 if ctrl else 0
    user32.SetKeyboardState(state)


def _post_key(hwnd: int, vk: int) -> None:
    import ctypes

    ctypes.windll.user32.PostMessageW(hwnd, _WM_KEYDOWN, vk, 1)
    ctypes.windll.user32.PostMessageW(hwnd, _WM_KEYUP, vk, 0xC0000001)


def _selections_in_the_real_dialog(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    import wx

    from quill.ui import support_dialog

    cases = [
        ("shift_down", _VK_DOWN, True, False),
        ("shift_end", _VK_END, True, False),
        ("ctrl_shift_end", _VK_END, True, True),
    ]
    results: dict[str, Any] = {}
    fields: list[str] = []

    def show(_host: object, dialog: Any, _label: str) -> int:
        multiline = [
            child
            for child in dialog.GetChildren()
            if isinstance(child, wx.TextCtrl) and child.IsMultiLine()
        ]
        fields.extend(child.GetName() for child in multiline)

        def step(index: int = 0) -> None:
            if index == len(cases) * len(multiline):
                _set_modifiers()
                dialog.EndModal(wx.ID_CANCEL)
                return
            field = multiline[index // len(cases)]
            name, vk, shift, ctrl = cases[index % len(cases)]
            field.SetValue(_TEXT)
            field.SetFocus()
            field.SetSelection(0, 0)
            _set_modifiers(shift=shift, ctrl=ctrl)
            _post_key(field.GetHandle(), vk)

            def record() -> None:
                results[f"{field.GetName()}:{name}"] = field.GetSelection()
                _set_modifiers()
                step(index + 1)

            wx.CallLater(100, record)

        wx.CallLater(200, step)
        wx.CallLater(15000, lambda: dialog.IsModal() and dialog.EndModal(wx.ID_CANCEL))
        return dialog.ShowModal()

    monkeypatch.setattr(support_dialog, "_show_modal_dialog", show)
    frame = wx.Frame(None, title="host")
    try:
        support_dialog._SupportDialog(frame, wx, product="QUILL").show()
    finally:
        _set_modifiers()
        frame.Destroy()
    results["_fields"] = fields
    return results


def test_selection_keys_select_in_every_multiline_field(
    wx_session_app: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    results = _selections_in_the_real_dialog(monkeypatch)
    fields = results.pop("_fields")
    assert fields == ["What happened", "What you expected", "Steps to reproduce"]
    first_line = len("line one")
    whole = len(_TEXT.replace("\n", "\r\n"))
    for field in fields:
        start, end = results[f"{field}:shift_down"]
        assert start == 0 and end > first_line, (field, "Shift+Down", start, end)
        assert results[f"{field}:shift_end"] == (0, first_line), (field, "Shift+End")
        assert results[f"{field}:ctrl_shift_end"] == (0, whole), (field, "Ctrl+Shift+End")


def test_multiline_fields_stay_plain_edit_controls(
    wx_session_app: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RichEdit boxes show as blank lines on a JAWS braille display (#3983)."""
    import ctypes

    import wx

    from quill.ui import support_dialog

    classes: list[str] = []

    def show(_host: object, dialog: Any, _label: str) -> int:
        for child in dialog.GetChildren():
            if isinstance(child, wx.TextCtrl) and child.IsMultiLine():
                buffer = ctypes.create_unicode_buffer(64)
                ctypes.windll.user32.GetClassNameW(child.GetHandle(), buffer, 64)
                classes.append(buffer.value)
        return wx.ID_CANCEL

    monkeypatch.setattr(support_dialog, "_show_modal_dialog", show)
    frame = wx.Frame(None, title="host")
    try:
        support_dialog._SupportDialog(frame, wx, product="QUILL").show()
    finally:
        frame.Destroy()
    assert classes and set(classes) == {"Edit"}
