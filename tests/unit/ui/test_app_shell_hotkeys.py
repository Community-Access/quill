"""Media-key and Show/Hide tray-hotkey lifetimes in AppShellFrame (finding #3585).

Studio grabs the media keys when a book starts and releases them when it stops,
so ``_register_media_keys`` / ``_unregister_media_keys`` run many times in one
session. Each run used to add a fresh ``EVT_HOTKEY`` binding and never remove
the old one, and stopping media also released the unrelated system-wide
Show/Hide key. These tests drive the shell against a fake frame that records
RegisterHotKey / UnregisterHotKey / Bind / Unbind, so nothing here touches the
real system-wide hotkey table.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import pytest
import wx

from quill.ui.app_shell import AppShellFrame


class _FakeFrame:
    """Stands in for the wx.Frame: tracks the live hotkey table and the
    EVT_HOTKEY handlers bound per id, the two things that must not leak."""

    def __init__(self) -> None:
        self.registered: set[int] = set()
        self.handlers: dict[int, list[Callable[[Any], None]]] = {}
        self.register_calls = 0

    def RegisterHotKey(self, hotkey_id: int, _flags: int, _keycode: int) -> bool:
        self.register_calls += 1
        if hotkey_id in self.registered:
            return False  # Windows refuses a second registration of a live id
        self.registered.add(hotkey_id)
        return True

    def UnregisterHotKey(self, hotkey_id: int) -> bool:
        self.registered.discard(hotkey_id)
        return True

    def Bind(self, event: Any, handler: Callable[[Any], None], id: int = -1) -> None:  # noqa: A002
        assert event is wx.EVT_HOTKEY
        self.handlers.setdefault(id, []).append(handler)

    def Unbind(self, event: Any, source: Any = None, id: int = -1, **_kw: Any) -> bool:  # noqa: A002
        assert event is wx.EVT_HOTKEY
        return bool(self.handlers.pop(id, None))

    def fire(self, hotkey_id: int) -> None:
        for handler in list(self.handlers.get(hotkey_id, [])):
            handler(None)

    def active_handler_counts(self) -> dict[int, int]:
        return {key: len(value) for key, value in self.handlers.items() if value}


@pytest.fixture(autouse=True)
def _windows_platform(monkeypatch: pytest.MonkeyPatch) -> None:
    # The registration paths are Windows-only; the fake frame keeps them off
    # the real hotkey table on every platform.
    monkeypatch.setattr(sys, "platform", "win32")


def _shell() -> tuple[AppShellFrame, _FakeFrame, list[str]]:
    shell = AppShellFrame.__new__(AppShellFrame)
    frame = _FakeFrame()
    shell.frame = frame  # type: ignore[assignment]
    toggles: list[str] = []
    shell.toggle_window_to_tray = lambda: toggles.append("toggle")  # type: ignore[method-assign]
    return shell, frame, toggles


def _handlers(calls: list[str], tag: str) -> dict[str, Callable[[], None]]:
    return {
        action: (lambda a=action: calls.append(f"{tag}:{a}"))
        for action in ("play_pause", "stop", "next", "previous")
    }


def test_repeated_media_start_stop_leaves_one_handler_per_key() -> None:
    shell, frame, _ = _shell()
    calls: list[str] = []

    for cycle in range(5):
        shell._register_media_keys(_handlers(calls, f"c{cycle}"))
        counts = frame.active_handler_counts()
        assert len(counts) == 4 and set(counts.values()) == {1}, counts
        shell._unregister_media_keys()
        assert frame.registered == set()
        assert frame.active_handler_counts() == {}

    # One final start: a key press runs only the newest handler, once.
    shell._register_media_keys(_handlers(calls, "last"))
    calls.clear()
    for hotkey_id in sorted(frame.registered):
        frame.fire(hotkey_id)
    assert sorted(calls) == sorted(f"last:{a}" for a in ("next", "play_pause", "previous", "stop"))


def test_registering_media_keys_twice_without_stop_does_not_stack_handlers() -> None:
    shell, frame, _ = _shell()
    calls: list[str] = []

    shell._register_media_keys(_handlers(calls, "old"))
    shell._register_media_keys(_handlers(calls, "new"))

    counts = frame.active_handler_counts()
    assert len(counts) == 4 and set(counts.values()) == {1}, counts
    assert len(frame.registered) == 4
    for hotkey_id in sorted(frame.registered):
        frame.fire(hotkey_id)
    assert all(call.startswith("new:") for call in calls), calls


def test_stopping_media_keeps_the_show_hide_tray_key() -> None:
    shell, frame, toggles = _shell()
    calls: list[str] = []
    tray_id = AppShellFrame._TRAY_TOGGLE_HOTKEY_ID

    assert shell._register_tray_hotkey("Ctrl+Alt+Shift+R") is True
    for _ in range(3):
        shell._register_media_keys(_handlers(calls, "m"))
        shell._unregister_media_keys()

    assert frame.registered == {tray_id}
    assert frame.active_handler_counts() == {tray_id: 1}
    frame.fire(tray_id)
    assert toggles == ["toggle"]


def test_replacing_the_tray_key_does_not_stack_handlers() -> None:
    shell, frame, toggles = _shell()
    tray_id = AppShellFrame._TRAY_TOGGLE_HOTKEY_ID

    for chord in ("Ctrl+Alt+Shift+R", "Ctrl+Alt+Shift+Q", "Ctrl+Alt+Shift+R"):
        shell._release_tray_hotkey()
        assert tray_id not in frame.registered
        assert frame.active_handler_counts() == {}
        assert shell._register_tray_hotkey(chord) is True

    assert frame.active_handler_counts() == {tray_id: 1}
    frame.fire(tray_id)
    assert toggles == ["toggle"]


def test_app_shutdown_releases_media_and_tray_keys() -> None:
    shell, frame, _ = _shell()
    calls: list[str] = []
    shell._register_tray_hotkey("Ctrl+Alt+Shift+R")
    shell._register_media_keys(_handlers(calls, "m"))
    shell._closing_in_progress = False
    shell._exit_requested = False
    event = SimpleNamespace(CanVeto=lambda: True, Skip=lambda: None, Veto=lambda: None)

    shell.handle_app_close(
        event,
        close_action="exit",
        protected=False,
        confirm=lambda: "exit",
        shutdown=lambda: None,
    )

    assert frame.registered == set()
    assert frame.active_handler_counts() == {}


def test_forced_shutdown_releases_media_and_tray_keys() -> None:
    shell, frame, _ = _shell()
    calls: list[str] = []
    shell._register_tray_hotkey("Ctrl+Alt+Shift+R")
    shell._register_media_keys(_handlers(calls, "m"))
    event = SimpleNamespace(CanVeto=lambda: False, Skip=lambda: None, Veto=lambda: None)

    shell.handle_app_close(
        event,
        close_action="minimize",
        protected=True,
        confirm=lambda: "exit",
        shutdown=lambda: None,
    )

    assert frame.registered == set()
    assert frame.active_handler_counts() == {}


def test_deferred_shutdown_keeps_keys_until_the_close_completes() -> None:
    shell, frame, _ = _shell()
    calls: list[str] = []
    shell._register_tray_hotkey("Ctrl+Alt+Shift+R")
    shell._register_media_keys(_handlers(calls, "m"))
    shell._closing_in_progress = False
    shell._exit_requested = False
    event = SimpleNamespace(CanVeto=lambda: True, Skip=lambda: None, Veto=lambda: None)

    shell.handle_app_close(
        event,
        close_action="exit",
        protected=False,
        confirm=lambda: "exit",
        shutdown=lambda: False,  # background writes still finishing
    )

    assert len(frame.registered) == 5
