"""#3274: a Cast/Radio Quillin command no longer freezes the window.

The companion-app mixin gives its ``QuillinAppHost`` the app's task manager, so
a handler command (spawn, handshake, invoke, a 5 s close wait) runs on a worker
thread. Everything it does to the window -- an announcement, a prompt, the
consent dialog -- comes back to the UI thread through ``wx.CallAfter``.
"""

from __future__ import annotations

import queue
import threading
import time
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

import pytest

from quill.core.quillins import app_host as app_host_module
from quill.core.quillins.loader import InstalledExtension
from quill.core.quillins.validation import parse_manifest
from quill.stability.task_manager import TaskManager
from quill.ui.app_quillins import QuillinsAppMixin
from quill.ui.app_quillins_host import _AppHostServices

_WAIT = 10.0


class _Features:
    def is_enabled(self, feature_id: str) -> bool:
        return feature_id == "core.bundled_quillins"


def _manifest():
    return parse_manifest({
        "schema": "quill.extension/1",
        "id": "com.example.slow",
        "name": "Slow",
        "version": "1.0.0",
        "targets": ["cast"],
        "capabilities": ["ui.command"],
        "main": "extension.py",
        "contributes": {
            "commands": [{"id": "ext.slow.go", "title": "Go Slow", "run": {"handler": "go"}}]
        },
    })


def _pump(pending: queue.Queue, until: Any) -> None:
    """Act as the UI thread's event loop: run queued CallAfters until *until()*."""
    deadline = time.monotonic() + _WAIT
    while not until():
        assert time.monotonic() < deadline, "the UI thread waited too long"
        try:
            fn, args, kwargs = pending.get(timeout=0.01)
        except queue.Empty:
            continue
        fn(*args, **kwargs)


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch, tmp_path, wx_session_app, wx_call_after):
    import wx

    manifest = _manifest()
    installed = InstalledExtension(
        id=manifest.id, directory=tmp_path, manifest=manifest, enabled=True
    )
    monkeypatch.setattr(
        app_host_module, "load_enabled_bundled_manifests", lambda *a, **k: [manifest]
    )
    monkeypatch.setattr(app_host_module, "load_enabled_manifests", lambda *a, **k: [])
    monkeypatch.setattr(app_host_module, "discover_bundled_extensions", lambda *a, **k: [installed])
    monkeypatch.setattr(app_host_module, "discover_extensions", lambda *a, **k: [])

    pending: queue.Queue = queue.Queue()
    wx_call_after(lambda fn, *a, **k: pending.put((fn, a, k)))

    mixin = QuillinsAppMixin()
    mixin._wx = wx
    mixin.frame = None
    mixin.features = _Features()
    mixin.keymap = {}
    mixin._safe_mode = False
    mixin._quillin_app_id = "cast"
    mixin._app_host = None
    mixin._quillin_menu_items = []
    mixin._quillin_command_ids = []  # as _init_app_quillins sets it (#3263)
    mixin.commands = Mock()
    mixin.announced = []
    mixin._announce = lambda message: mixin.announced.append((
        message,
        threading.current_thread() is threading.main_thread(),
    ))
    mixin.dialogs = []

    def show_modal(dialog: Any, title: str) -> int:
        mixin.dialogs.append((title, threading.current_thread() is threading.main_thread()))
        return wx.ID_YES

    mixin._show_modal_dialog = show_modal
    manager = TaskManager(max_workers=2)
    mixin._task_manager = manager
    host = mixin._ensure_app_quillins_host()
    host.load()
    yield mixin, host, pending
    manager.shutdown(wait=False)


class _FakeWorker:
    """Stands in for ExtensionHost: blocks until released, then uses the host."""

    def __init__(self, host: Any, gate: threading.Event, done: threading.Event, seen: dict):
        self._host = host
        self._gate = gate
        self._done = done
        self._seen = seen

    def start(self) -> None:
        self._seen["thread_is_main"] = threading.current_thread() is threading.main_thread()

    def load(self) -> None:
        pass

    def invoke(self, _command_id: str, _context: dict) -> None:
        assert self._gate.wait(_WAIT)
        self._seen["consent"] = self._host._consent("ui.command", "Do the slow thing")
        self._host._services.announce("Slow thing done.")

    def close(self) -> None:
        self._done.set()


def test_command_returns_at_once_and_its_effects_land_on_the_ui_thread(app, monkeypatch):
    mixin, host, pending = app
    gate, done, seen = threading.Event(), threading.Event(), {}
    monkeypatch.setattr(host, "_make_host", lambda *_a, **_k: _FakeWorker(host, gate, done, seen))

    started = time.monotonic()
    host.run_command("ext.slow.go")
    # The UI thread got control back while the handler is still blocked.
    assert time.monotonic() - started < 1.0
    assert not done.is_set()

    gate.set()
    _pump(pending, lambda: done.is_set() and mixin.announced)

    assert seen["thread_is_main"] is False, "the worker ran on the UI thread"
    # The consent dialog was still shown -- on the UI thread -- and answered.
    assert mixin.dialogs == [("Quillin Permission Request", True)]
    assert seen["consent"] is True
    # The announcement went through CallAfter, not straight from the worker.
    assert mixin.announced == [("Slow thing done.", True)]


def test_second_press_while_running_says_still_running_once(app, monkeypatch):
    mixin, host, pending = app
    gate, done, seen = threading.Event(), threading.Event(), {}
    monkeypatch.setattr(host, "_make_host", lambda *_a, **_k: _FakeWorker(host, gate, done, seen))

    host.run_command("ext.slow.go")
    host.run_command("ext.slow.go")
    host.run_command("ext.slow.go")
    while not pending.empty():
        fn, args, kwargs = pending.get()
        fn(*args, **kwargs)
    assert mixin.announced == [("Go Slow is still running.", True)]

    gate.set()
    _pump(pending, done.is_set)


def test_handler_failure_is_announced_once_on_the_ui_thread(app, monkeypatch):
    mixin, host, pending = app
    done = threading.Event()

    class _Broken:
        def start(self) -> None:
            raise RuntimeError("worker would not start")

        def load(self) -> None:
            pass

        def invoke(self, *_a: Any) -> None:
            pass

        def close(self) -> None:
            done.set()

    monkeypatch.setattr(host, "_make_host", lambda *_a, **_k: _Broken())
    host.run_command("ext.slow.go")
    _pump(pending, lambda: done.is_set() and mixin.announced)
    time.sleep(0.05)
    while not pending.empty():
        fn, args, kwargs = pending.get()
        fn(*args, **kwargs)
    assert mixin.announced == [("Quillin error: worker would not start", True)]


# -- the app-neutral services marshal off-thread calls -----------------------


def _services(on_ui: bool, dispatch: Any) -> tuple[_AppHostServices, SimpleNamespace]:
    frame = SimpleNamespace(
        _wx=SimpleNamespace(IsMainThread=lambda: on_ui, CallAfter=dispatch),
        _announce=Mock(),
        _set_status=Mock(),
    )
    return _AppHostServices(frame), frame


def test_off_thread_announce_and_status_are_posted_not_called() -> None:
    posted: list[tuple] = []
    services, frame = _services(False, lambda fn, *a: posted.append((fn, a)))
    services.announce("hello")
    services.set_status("busy")
    frame._announce.assert_not_called()
    frame._set_status.assert_not_called()
    assert posted == [(frame._announce, ("hello",)), (frame._set_status, ("busy",))]


def test_on_thread_announce_calls_straight_through() -> None:
    services, frame = _services(True, Mock())
    services.announce("hello")
    frame._announce.assert_called_once_with("hello")
    frame._wx.CallAfter.assert_not_called()


def test_off_thread_prompt_is_shown_on_the_ui_thread() -> None:
    def dispatch(callback: Any) -> None:
        frame._wx.IsMainThread = lambda: True
        callback()

    services, frame = _services(False, dispatch)
    dialog = Mock()
    dialog.GetValue.return_value = "typed"
    frame._wx.TextEntryDialog = Mock(return_value=dialog)
    frame._wx.ID_OK = 5
    frame.frame = object()
    frame._show_modal_dialog = Mock(return_value=5)
    assert services.prompt("Title", "Label", "") == "typed"
    frame._wx.TextEntryDialog.assert_called_once()
    dialog.Destroy.assert_called_once()
