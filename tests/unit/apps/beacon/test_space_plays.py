"""#3212: the Beacon player says "Press Space to play" with focus on the
chapter list, so Space has to play there -- without taking Space from the
buttons it presses or a field it types into."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.apps.beacon import player as beacon_player  # noqa: E402
from quill.apps.beacon.player import PlayerFrame, space_plays  # noqa: E402


class _Key:
    def __init__(self, code: int, *, ctrl: bool = False) -> None:
        self.code = code
        self.ctrl = ctrl
        self.skipped = False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx's name
        return self.code

    def ControlDown(self) -> bool:  # noqa: N802 - wx's name
        return self.ctrl

    def ShiftDown(self) -> bool:  # noqa: N802 - wx's name
        return False

    def AltDown(self) -> bool:  # noqa: N802 - wx's name
        return False

    def Skip(self) -> None:  # noqa: N802 - wx's name
        self.skipped = True


def _press(monkeypatch: pytest.MonkeyPatch, focus: object, key: _Key) -> list[str]:
    plays: list[str] = []
    fake = SimpleNamespace(
        _on_play=lambda *_a: plays.append("play"),
        _step_chapter=lambda _d: plays.append("chapter"),
    )
    monkeypatch.setattr(beacon_player.wx.Window, "FindFocus", staticmethod(lambda: focus))
    PlayerFrame._on_char_hook(fake, key)
    return plays


def test_space_in_the_chapter_list_plays(wx_session_app: Any, monkeypatch) -> None:
    frame = wx.Frame(None)
    try:
        chapters = wx.ListBox(frame)
        key = _Key(wx.WXK_SPACE)
        assert _press(monkeypatch, chapters, key) == ["play"]
        assert not key.skipped
    finally:
        frame.Destroy()


def test_space_keeps_its_own_meaning_on_buttons_and_fields(wx_session_app: Any) -> None:
    frame = wx.Frame(None)
    try:
        button = wx.Button(frame, label="Play")
        field = wx.TextCtrl(frame)
        transcript = wx.TextCtrl(frame, style=wx.TE_MULTILINE | wx.TE_READONLY)
        flags = {"ctrl": False, "shift": False, "alt": False}
        assert not space_plays(wx.WXK_SPACE, focus=button, **flags)
        assert not space_plays(wx.WXK_SPACE, focus=field, **flags)
        assert space_plays(wx.WXK_SPACE, focus=transcript, **flags)
        assert not space_plays(wx.WXK_SPACE, focus=None, ctrl=True, shift=False, alt=False)
        assert not space_plays(ord("a"), focus=None, **flags)
    finally:
        frame.Destroy()


def test_other_keys_still_pass_through(wx_session_app: Any, monkeypatch) -> None:
    key = _Key(ord("a"))
    assert _press(monkeypatch, None, key) == []
    assert key.skipped
