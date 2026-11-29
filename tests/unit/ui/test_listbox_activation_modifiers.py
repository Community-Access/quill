"""Ctrl/Shift+Space marks rows in a multi-select list; it must not activate one."""

from __future__ import annotations

import wx

from quill.ui.dialog_contract import apply_listbox_activation


class _Listbox:
    def __init__(self) -> None:
        self.bound: dict[object, object] = {}

    def Bind(self, event_type: object, handler: object) -> None:  # noqa: N802
        self.bound[event_type] = handler

    def GetSelection(self) -> int:  # noqa: N802
        return 0


class _Key:
    def __init__(self, code: int, modifiers: bool) -> None:
        self._code, self._modifiers, self.skipped = code, modifiers, False

    def GetKeyCode(self) -> int:  # noqa: N802
        return self._code

    def HasAnyModifiers(self) -> bool:  # noqa: N802
        return self._modifiers

    def Skip(self) -> None:  # noqa: N802
        self.skipped = True


def _press(code: int, modifiers: bool) -> tuple[list[object], _Key]:
    called: list[object] = []
    box = _Listbox()
    apply_listbox_activation(box, called.append)
    event = _Key(code, modifiers)
    box.bound[wx.EVT_KEY_DOWN](event)
    return called, event


def test_ctrl_space_is_left_to_the_list_so_it_can_mark_a_row() -> None:
    called, event = _press(wx.WXK_SPACE, True)
    assert called == []
    assert event.skipped


def test_plain_space_and_enter_still_activate() -> None:
    assert len(_press(wx.WXK_SPACE, False)[0]) == 1
    assert len(_press(wx.WXK_RETURN, False)[0]) == 1
