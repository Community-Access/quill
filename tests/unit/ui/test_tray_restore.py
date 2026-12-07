"""Restoring from the tray: shown, un-minimised, in front, then focused (2026-12-01)."""

from __future__ import annotations

from tests.wx_session import patch_call_after


class _Frame:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def Show(self) -> None:
        self.calls.append("show")

    def Iconize(self, flag: bool) -> None:
        self.calls.append(f"iconize:{flag}")

    def Raise(self) -> None:
        self.calls.append("raise")

    def GetHandle(self) -> int:
        return 1234


def test_restore_takes_the_foreground_and_focuses(monkeypatch) -> None:
    from quill.ui import tray_restore

    taken: list[int] = []
    monkeypatch.setattr(tray_restore.sys, "platform", "win32")
    monkeypatch.setattr("quill.platform.windows.foreground.force_foreground_window", taken.append)
    patch_call_after(monkeypatch)
    focused: list[bool] = []
    frame = _Frame()
    tray_restore.restore_window(frame, lambda: focused.append(True))
    assert frame.calls == ["show", "iconize:False", "raise"]
    assert taken == [1234]
    assert focused == [True]


def test_a_failed_foreground_switch_still_restores(monkeypatch) -> None:
    from quill.ui import tray_restore

    def _refused(_hwnd: int) -> None:
        raise OSError("refused")

    monkeypatch.setattr(tray_restore.sys, "platform", "win32")
    monkeypatch.setattr("quill.platform.windows.foreground.force_foreground_window", _refused)
    patch_call_after(monkeypatch)
    frame = _Frame()
    tray_restore.restore_window(frame, None)
    assert frame.calls == ["show", "iconize:False", "raise"]
