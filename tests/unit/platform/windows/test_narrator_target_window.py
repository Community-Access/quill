"""Which window the Narrator notification is raised on (#2433, part a).

The user32/kernel32 calls are faked: each fake window has an owning process,
visibility, extended style and owner, listed in z-order for ``EnumWindows``.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Any

import pytest

from quill.platform.windows import narrator_announce

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="WINFUNCTYPE is Windows-only")

_US = 4242
_TOOL = narrator_announce._WS_EX_TOOLWINDOW  # noqa: SLF001


@dataclass
class _Win:
    hwnd: int
    pid: int = _US
    visible: bool = True
    ex_style: int = 0
    owner: int = 0


@pytest.fixture(autouse=True)
def _real_selection(monkeypatch: pytest.MonkeyPatch) -> None:
    """Undo the suite-wide guard's "no window" stand-in for this function only.

    Safe: every user32/kernel32 call below is a fake, so nothing reaches a real
    window or a running screen reader (tests/real_output_guard.py).
    """
    from tests import real_output_guard

    for module, name, original, _replacement in real_output_guard._INSTALLED:  # noqa: SLF001
        if module is narrator_announce and name == "_own_top_level_hwnd":
            monkeypatch.setattr(narrator_announce, name, original)


class _Fn:
    """A callable that tolerates ``restype`` being set on it, like a ctypes function."""

    def __init__(self, fn: Any) -> None:
        self._fn = fn
        self.restype: Any = None

    def __call__(self, *args: Any) -> Any:
        return self._fn(*args)


class _User32:
    def __init__(self, windows: list[_Win], foreground: int) -> None:
        by_hwnd = {w.hwnd: w for w in windows}

        def thread_process(hwnd: int, pid_ref: Any) -> int:
            pid_ref._obj.value = by_hwnd[hwnd].pid
            return 1

        def enum(callback: Any, _lparam: int) -> int:
            for window in windows:
                if not callback(window.hwnd, 0):
                    break
            return 1

        self.GetForegroundWindow = _Fn(lambda: foreground)
        self.GetWindowThreadProcessId = _Fn(thread_process)
        self.IsWindowVisible = _Fn(lambda hwnd: by_hwnd[hwnd].visible)
        self.GetWindowLongW = _Fn(lambda hwnd, _index: by_hwnd[hwnd].ex_style)
        self.GetWindow = _Fn(lambda hwnd, _cmd: by_hwnd[hwnd].owner)
        self.EnumWindows = _Fn(enum)


class _Kernel32:
    GetCurrentProcessId = _Fn(lambda: _US)


def _pick(monkeypatch: pytest.MonkeyPatch, windows: list[_Win], foreground: int = 0) -> int:
    user32 = _User32(windows, foreground)

    def windll(name: str, **_kwargs: Any) -> Any:
        return user32 if name == "user32" else _Kernel32()

    monkeypatch.setattr(narrator_announce.ctypes, "WinDLL", windll)
    return narrator_announce._own_top_level_hwnd()  # noqa: SLF001


def test_our_foreground_window_wins(monkeypatch: pytest.MonkeyPatch) -> None:
    windows = [_Win(10, ex_style=_TOOL), _Win(20), _Win(30)]
    assert _pick(monkeypatch, windows, foreground=30) == 30


def test_a_tooltip_on_top_of_z_order_is_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    # Before: the first visible window of ours in z-order, the tooltip (10).
    windows = [_Win(10, ex_style=_TOOL), _Win(20, owner=99), _Win(30)]
    assert _pick(monkeypatch, windows, foreground=0) == 30


def test_someone_elses_foreground_window_falls_back_to_our_main_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    windows = [_Win(5, pid=1), _Win(10, ex_style=_TOOL), _Win(30)]
    assert _pick(monkeypatch, windows, foreground=5) == 30


def test_hidden_and_foreign_windows_are_never_chosen(monkeypatch: pytest.MonkeyPatch) -> None:
    windows = [_Win(5, pid=1), _Win(10, visible=False), _Win(20, ex_style=_TOOL)]
    assert _pick(monkeypatch, windows, foreground=0) == 0


def test_a_fault_reads_as_no_window(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*_args: Any, **_kwargs: Any) -> Any:
        raise OSError("no user32")

    monkeypatch.setattr(narrator_announce.ctypes, "WinDLL", broken)
    assert narrator_announce._own_top_level_hwnd() == 0  # noqa: SLF001
