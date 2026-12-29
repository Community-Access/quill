"""Closing a main window while one of its modal dialogs is open.

Signed Cast 2.0.1 and Radio 4.0.1 on a fresh profile: a WM_CLOSE posted to the
main window while the first-start question was up ran the app's teardown, then
wx refused to take the window down from under its own modal (or, for a close
that cannot be vetoed, took it down and left the dialog's loop running). Either
way the process lived on with no window, no taskbar button and no tray icon.
``quill.ui.close_under_modal`` ends the dialog as Cancel and asks for the close
again once ShowModal has returned; these drive a real dialog's modal loop.
"""

from __future__ import annotations

import time
from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui import close_under_modal
from quill.ui.app_shell import AppShellFrame

wx = pytest.importorskip("wx")

_FAILSAFE_MS = 3000


def _pump_until(condition: Any, *, seconds: float = 3.0) -> bool:
    """Run the event loop, timers included, until *condition* holds.

    Under an *active* ``wx.GUIEventLoop``: with none, ``YieldIfNeeded`` makes a
    temporary loop that fires no ``wx.CallLater`` (tests/unit/apps/conftest.py
    tells how leaving timers armed corrupted the heap of a later test).
    """
    app = wx.GetApp()
    previous = wx.EventLoop.GetActive()
    loop = previous
    if previous is None:
        loop = wx.GUIEventLoop()
        wx.EventLoop.SetActive(loop)
    try:
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if condition():
                return True
            app.ProcessPendingEvents()
            wx.YieldIfNeeded()
            loop.ProcessIdle()
            time.sleep(0.005)
        return bool(condition())
    finally:
        if previous is None:
            wx.EventLoop.SetActive(previous)


def _closed(window: Any) -> bool:
    """Gone, or queued for the deletion wx gives every closed top-level window."""
    return not _alive(window) or bool(wx.GetApp().IsScheduledForDestruction(window))


def _alive(window: Any) -> bool:
    try:
        return bool(window)
    except Exception:  # noqa: BLE001 - a deleted wrapper is not alive
        return False


class _Scene:
    """A main window, an app-like close handler, and its open question."""

    def __init__(self, handler: Any = None) -> None:
        self.events: list[str] = []
        self.failsafe_fired = False
        self.frame = wx.Frame(None, title="Close under modal test")
        self.frame.Show()
        self.frame.Bind(wx.EVT_CLOSE, handler or self.on_close)
        self.dialog = wx.Dialog(self.frame, title="First start question")
        wx.Button(self.dialog, wx.ID_CANCEL, "Not now")

    def on_close(self, event: Any) -> None:
        if close_under_modal.defer_close_for_modal(self.frame, event):
            self.events.append("deferred")
            return
        self.events.append("shutdown")  # the app's teardown, as Beacon does it
        self.frame.Destroy()

    def _failsafe(self) -> None:
        if _alive(self.dialog) and self.dialog.IsModal():
            self.failsafe_fired = True
            self.dialog.EndModal(wx.ID_ABORT)

    def show_and_close(self, *, force: bool = False) -> int:
        wx.CallLater(100, lambda: self.frame.Close(force))
        guard = wx.CallLater(_FAILSAFE_MS, self._failsafe)
        try:
            answer = self.dialog.ShowModal()
        finally:
            guard.Stop()
        self.events.append(f"answered {answer}")
        return answer

    def tidy(self) -> None:
        for window in (self.dialog, self.frame):
            if _alive(window):
                window.Destroy()


@pytest.fixture
def scene(wx_session_app: Any) -> Any:
    made: list[_Scene] = []

    def build(handler: Any = None) -> _Scene:
        made.append(_Scene(handler))
        return made[-1]

    yield build
    for one in made:
        one.tidy()
    wx.GetApp().Yield(True)


def test_close_under_an_open_modal_cancels_it_then_closes(scene: Any) -> None:
    s = scene()

    answer = s.show_and_close()

    assert not s.failsafe_fired, "the close left the modal loop running"
    assert answer == wx.ID_CANCEL  # as if Escape had been pressed
    # Nothing was torn down under the question: the teardown runs only after
    # ShowModal has returned and its caller has had the answer.
    assert s.events[:2] == ["deferred", f"answered {wx.ID_CANCEL}"]
    assert _pump_until(lambda: _closed(s.frame)), "the repeated close never came"
    assert s.events[-1] == "shutdown"
    assert s.events.count("shutdown") == 1


def test_a_close_that_cannot_be_vetoed_ends_the_modal_and_carries_on(scene: Any) -> None:
    s = scene()

    answer = s.show_and_close(force=True)

    assert not s.failsafe_fired, "a forced close left the modal loop running"
    assert answer == wx.ID_CANCEL
    assert s.events[0] == "shutdown"  # not deferred: Windows is ending the session
    assert "deferred" not in s.events


def test_an_ordinary_close_is_untouched(wx_session_app: Any, monkeypatch: Any) -> None:
    later: list[Any] = []
    monkeypatch.setattr(wx, "CallLater", lambda *a, **k: later.append(a))
    frame = wx.Frame(None, title="No modal")
    try:
        vetoed: list[bool] = []
        event = SimpleNamespace(CanVeto=lambda: True, Veto=lambda: vetoed.append(True))

        assert close_under_modal.defer_close_for_modal(frame, event) is False
        assert vetoed == [] and later == []
        assert close_under_modal.open_modals(frame) == []
    finally:
        frame.Destroy()


def test_a_question_that_will_not_end_keeps_the_window_rather_than_hang(
    wx_session_app: Any, monkeypatch: Any
) -> None:
    frame = wx.Frame(None, title="Stubborn modal")
    try:
        monkeypatch.setattr(close_under_modal, "end_open_modals", lambda _frame: 1)
        later: list[Any] = []
        monkeypatch.setattr(wx, "CallLater", lambda *a, **k: later.append(a))
        vetoes: list[bool] = []
        event = SimpleNamespace(CanVeto=lambda: True, Veto=lambda: vetoes.append(True))

        for _ in range(close_under_modal.MAX_DEFERRALS + 1):
            assert close_under_modal.defer_close_for_modal(frame, event) is True

        assert len(vetoes) == close_under_modal.MAX_DEFERRALS + 1
        assert len(later) == close_under_modal.MAX_DEFERRALS  # the last one gives up
    finally:
        frame.Destroy()


def test_the_shared_companion_close_waits_for_the_modal(scene: Any) -> None:
    """Radio, Cast, Studio, Weather, Player, Converter and Capture close through
    ``AppShellFrame.handle_app_close``: its teardown must not run under the
    question, and must run once the question is gone."""
    calls: list[str] = []
    holder: dict[str, Any] = {}

    def on_close(event: Any) -> None:
        AppShellFrame.handle_app_close(
            holder["host"],
            event,
            close_action="exit",
            protected=False,
            confirm=lambda: None,
            shutdown=lambda: calls.append("shutdown"),
        )

    s = scene(on_close)
    holder["host"] = SimpleNamespace(
        frame=s.frame,
        _wx=wx,
        _closing_in_progress=False,
        _exit_requested=False,
        _send_to_tray=lambda: calls.append("tray"),
        _release_app_hotkeys=lambda: calls.append("hotkeys"),
    )

    answer = s.show_and_close()

    assert not s.failsafe_fired
    assert answer == wx.ID_CANCEL
    assert calls == [], "the app was shut down underneath its own question"
    assert _pump_until(lambda: _closed(s.frame)), "the companion app never closed"
    assert calls == ["shutdown", "hotkeys"]


def test_a_close_while_the_close_question_is_up_stays_vetoed(monkeypatch: Any) -> None:
    """The close-confirm path is unchanged: re-entry is vetoed before any modal
    is looked at, so the question the user is answering is not cancelled."""
    looked: list[object] = []
    monkeypatch.setattr(
        "quill.ui.app_shell.defer_close_for_modal", lambda f, e: looked.append(f) or False
    )
    vetoed: list[bool] = []
    host = SimpleNamespace(_closing_in_progress=True, frame=object())
    event = SimpleNamespace(CanVeto=lambda: True, Veto=lambda: vetoed.append(True))

    AppShellFrame.handle_app_close(
        host,
        event,
        close_action="ask",
        protected=True,
        confirm=lambda: None,
        shutdown=lambda: None,
    )

    assert vetoed == [True]
    assert looked == []


def test_a_modal_belonging_to_another_window_is_not_ended(wx_session_app: Any) -> None:
    main = wx.Frame(None, title="Main")
    other = wx.Frame(None, title="Other top-level window")
    dialog = wx.Dialog(other, title="Other window's dialog")
    try:
        assert close_under_modal._owned_by(dialog, main, main) is False
        assert close_under_modal._owned_by(dialog, other, main) is True
        nested = wx.Dialog(dialog, title="Inner")
        assert close_under_modal._owned_by(nested, other, main) is True
        nested.Destroy()
    finally:
        for window in (dialog, other, main):
            window.Destroy()


#: Every QuillVille main window, and what puts its close behind an open modal.
_MAIN_WINDOW_CLOSES = {
    "quill/apps/radio.py": "self.handle_app_close(",
    "quill/apps/podcasts_close.py": "self.handle_app_close(",  # Cast
    "quill/apps/studio.py": "self.handle_app_close(",
    "quill/apps/weather.py": "self.handle_app_close(",
    "quill/apps/player_close.py": "app.handle_app_close(",
    "quill/apps/converter_lifecycle.py": "self.handle_app_close(",
    "quill/apps/capture.py": "self.bind_app_close(self._close)",
    "quill/apps/inkwell.py": "self.bind_app_close(self._on_close)",
    "quill/apps/quillville.py": "self.bind_app_close(self._on_close)",
    "quill/apps/transcribe.py": "self.bind_app_close(self._on_close)",
    "quill/apps/quillpress.py": "self.bind_app_close()",
    "quill/apps/quillgithub.py": "self.bind_app_close()",
    "quill/apps/beacon/app.py": "bind_close(self, self._on_close)",
    "quill/apps/scan.py": "bind_close(self, self.close)",
    "quill/apps/social/ui/app.py": "bind_close(self, self._on_close)",
    "quill/apps/lite_shell.py": "bind_close(self, self._on_close)",  # QUILL Lite
    "quill/apps/lite_window.py": "bind_close(self, self._on_close)",
    "quill/ui/main_frame.py": 'defer_close_for_modal(getattr(self, "frame", None), event)',
}


@pytest.mark.parametrize("path", sorted(_MAIN_WINDOW_CLOSES))
def test_every_main_window_closes_behind_an_open_modal(path: str) -> None:
    """A main window that binds its close directly (``Bind(wx.EVT_CLOSE, ...)``)
    would run its teardown under an open question again."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    source = (root / path).read_text(encoding="utf-8")
    assert _MAIN_WINDOW_CLOSES[path] in source


def test_the_shared_close_asks_before_anything_else() -> None:
    import inspect

    source = inspect.getsource(AppShellFrame.handle_app_close)
    assert source.index("defer_close_for_modal") < source.index("shutdown()")
