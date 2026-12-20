"""Connect to Spotify runs its sign-in through QuillTaskManager's real signature.

The 2026-11-04 report ("it says it is opening my browser, then nothing
happens") was this call: ``submit(work, on_success=..., name=...)`` against a
``submit(name, func, ...)`` signature, which raised before the browser could
open. These tests use the real task manager, so a signature drift fails here.
"""

from __future__ import annotations

import threading

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")


class _Done(Exception):
    pass


def test_connect_submits_to_the_real_task_manager(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    shared_wx_app()
    from quill.stability.task_manager import TaskManager
    from quill.ui.spotify import connect_dialog as cd

    ran = threading.Event()

    def fake_sign_in(client_id, *, safe_mode=False, cancelled=None):
        ran.set()
        raise _Done("stop here")

    monkeypatch.setattr(cd, "perform_sign_in", fake_sign_in)
    said: list[str] = []
    manager = TaskManager()
    frame = wx.Frame(None)
    try:
        dialog = cd.SpotifyConnectDialog(frame, announce=said.append, task_runner=manager)
        dialog._client_id.SetValue("clientid1234")
        dialog._on_connect(None)  # must not raise
        assert ran.wait(10), "the sign-in never started"
        for _ in range(200):
            wx.Yield()
            if said and "Could not connect" in said[-1]:
                break
            threading.Event().wait(0.02)
        assert said[0].startswith("Opening your browser")
        assert said[-1].startswith("Could not connect to Spotify: stop here")
        assert dialog._connect.IsEnabled()
        dialog.Destroy()
    finally:
        frame.Destroy()
        manager.shutdown(wait=False, cancel_pending=True)


class _HeldRunner:
    """A task runner that holds the work so a test decides when it finishes."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def submit(self, name, func, *, on_success=None, on_failure=None, **_kw):
        self.calls.append((name, func, on_success, on_failure))


def _start_held_sign_in(monkeypatch, tmp_path, said):
    """Click Connect with a fake sign-in; nothing real is reached."""
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    shared_wx_app()
    from quill.ui.spotify import connect_dialog as cd

    seen: dict[str, object] = {}

    def fake_sign_in(client_id, *, safe_mode=False, cancelled=None):
        seen["cancelled"] = cancelled
        return "user-read"

    monkeypatch.setattr(cd, "perform_sign_in", fake_sign_in)
    runner = _HeldRunner()
    frame = wx.Frame(None)
    dialog = cd.SpotifyConnectDialog(frame, announce=said.append, task_runner=runner)
    ended: list[int] = []
    monkeypatch.setattr(dialog, "EndModal", ended.append)
    dialog._client_id.SetValue("clientid1234")
    dialog._on_connect(None)
    (_name, work, on_success, on_failure) = runner.calls[-1]
    return frame, dialog, work, on_success, on_failure, seen, ended


def test_close_during_sign_in_cancels_it_and_ignores_its_late_result(monkeypatch, tmp_path) -> None:
    """#4703 Row 19: Close ends the attempt; a result arriving afterwards is dropped."""
    said: list[str] = []
    frame, dialog, work, on_success, on_failure, seen, ended = _start_held_sign_in(
        monkeypatch, tmp_path, said
    )
    try:
        assert work() == "user-read"
        cancelled = seen["cancelled"]
        assert callable(cancelled) and cancelled() is False
        close = dialog.FindWindowById(wx.ID_CANCEL, dialog)
        close.ProcessWindowEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_CANCEL))
        assert cancelled() is True  # the worker's listener stops polling here
        spoken = list(said)
        on_success("op", "user-read")
        on_failure("op", RuntimeError("late"))
        assert said == spoken  # nothing announced after Close
        assert wx.ID_OK not in ended  # a late success does not report Connected
        dialog.Destroy()
    finally:
        frame.Destroy()


def test_destroying_the_dialog_mid_sign_in_makes_late_results_harmless(
    monkeypatch, tmp_path
) -> None:
    said: list[str] = []
    frame, dialog, work, on_success, on_failure, seen, ended = _start_held_sign_in(
        monkeypatch, tmp_path, said
    )
    try:
        work()
        cancelled = seen["cancelled"]
        dialog.Destroy()
        wx.Yield()
        assert cancelled() is True
        spoken = list(said)
        on_success("op", "user-read")  # would touch destroyed controls on main
        on_failure("op", RuntimeError("late"))
        assert said == spoken
    finally:
        frame.Destroy()


def test_the_dialog_shows_the_exact_redirect_address(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    shared_wx_app()
    from quill.core.spotify.auth import DEFAULT_REDIRECT_URI
    from quill.ui.app_context_help import ensure_help_provider
    from quill.ui.spotify.connect_dialog import SpotifyConnectDialog

    ensure_help_provider(wx)  # SetHelpText stores nothing without a provider

    frame = wx.Frame(None)
    try:
        dialog = SpotifyConnectDialog(frame, announce=lambda _t: None)
        assert dialog._redirect.GetValue() == DEFAULT_REDIRECT_URI
        assert "127.0.0.1" in dialog._redirect.GetHelpText()
        dialog.Destroy()
    finally:
        frame.Destroy()
