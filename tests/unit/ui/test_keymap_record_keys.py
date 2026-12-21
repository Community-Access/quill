"""Record Keys in the Keymap Manager ignores a key that is merely held down."""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.ui.keymap_editor import KeymapEditorMixin  # noqa: E402


class _Key(wx.KeyEvent):
    def __init__(self, code: int, *, repeat: bool) -> None:
        super().__init__(wx.wxEVT_CHAR_HOOK)
        self._code = code
        self._repeat = repeat

    def GetKeyCode(self) -> int:  # noqa: N802 - wx shape
        return self._code

    def IsAutoRepeat(self) -> bool:  # noqa: N802 - wx shape
        return self._repeat


class _Host(KeymapEditorMixin):
    def __init__(self, presses: list[tuple[int, bool]]) -> None:
        self._wx = wx
        self.presses = presses
        self.ended: list[int] = []

    def _is_bare_modifier_key(self, code: int) -> bool:
        return code in (wx.WXK_CONTROL, wx.WXK_ALT, wx.WXK_SHIFT)

    def _show_modal_dialog(self, dialog: Any, _title: str) -> int:
        ended = self.ended
        dialog.EndModal = lambda code: ended.append(code)  # type: ignore[method-assign]
        for code, repeat in self.presses:
            dialog.ProcessEvent(_Key(code, repeat=repeat))
            if ended:
                break
        return ended[0] if ended else wx.ID_CANCEL


def test_a_held_access_key_is_not_recorded_as_the_binding(wx_session_app: Any) -> None:
    """Alt+R opens this window; its repeats must wait for a real press."""
    held = [(ord("R"), True), (ord("R"), True)]
    host = _Host(held)
    assert host._capture_keybinding(None) is None  # only repeats arrived: nothing recorded
    assert host.ended == []


def test_a_real_press_after_the_repeats_is_recorded(wx_session_app: Any) -> None:
    host = _Host([(ord("R"), True), (ord("K"), False)])
    assert host._capture_keybinding(None) == "K"
    assert host.ended == [wx.ID_OK]
