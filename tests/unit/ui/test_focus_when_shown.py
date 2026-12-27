"""A focus move asked for before the window is shown waits for the show.

Quill Cast printed ``'SetFocus' failed with error 0x00000057`` twice at launch
(2026-12-26): its content was focused while the main window was being built,
and a dialog's first control was focused before ``ShowModal``. The move was
lost as well as noisy; ``focus_when_shown`` keeps it.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.ui import focus_when_shown as fws
from tests.wx_session import patch_call_after


class _Ready:
    def __init__(self) -> None:
        self.focused = 0

    def IsShownOnScreen(self) -> bool:  # noqa: N802 - the wx spelling
        return True

    def IsEnabled(self) -> bool:  # noqa: N802
        return True

    def SetFocus(self) -> None:  # noqa: N802
        self.focused += 1


def test_a_window_on_screen_is_focused_at_once() -> None:
    pytest.importorskip("wx")
    window = _Ready()
    assert fws.focus_when_shown(window) is True
    assert window.focused == 1


def test_a_hidden_window_is_focused_once_it_is_shown(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    captured = patch_call_after(monkeypatch, replacement=lambda fn, *a, **k: None)
    frame = wx.Frame(None, title="focus probe")
    try:
        panel = wx.Panel(frame)
        first = wx.TextCtrl(panel)
        second = wx.TextCtrl(panel)
        calls: list[Any] = []
        monkeypatch.setattr(wx.TextCtrl, "SetFocus", lambda self: calls.append(self))

        assert fws.focus_when_shown(first) is False
        assert fws.focus_when_shown(second) is False  # the latest request wins
        assert calls == []  # nothing tried on a window that is not up

        frame.Show()
        assert [(fn, args) for fn, args, _kw in captured.calls] == [(fws._focus_if_able, (second,))]
        fws._focus_if_able(second)
        assert calls == [second]
    finally:
        frame.Destroy()
