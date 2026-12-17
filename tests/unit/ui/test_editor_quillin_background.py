"""#3274 for the editor: a Quillin handler command no longer freezes QUILL.

The companion apps moved their handler commands to the task manager in #4379;
the editor's ``run_quillin_command`` still spawned the worker, handshook,
invoked and waited up to 5 s for it to close on the UI thread. These drive the
editor mixin's real command path with a fake worker standing in for
``ExtensionHost``, a real :class:`TaskManager`, and a queue standing in for the
UI thread's ``wx.CallAfter`` loop.
"""

from __future__ import annotations

import queue
import threading
import time
from typing import Any

import pytest

from quill.core.quillins.validation import parse_manifest
from quill.stability.task_manager import TaskManager
from quill.ui import quillin_event_runner
from quill.ui.main_frame_quillins import QuillinsMenuMixin

_WAIT = 10.0
_GATE_WAIT = 2.0  # how long the fake worker blocks; short so the pre-fix inline run ends
_COMMAND = "ext.slow.go"


def _manifest() -> Any:
    return parse_manifest({
        "schema": "quill.extension/1",
        "id": "com.example.slow",
        "name": "Slow",
        "version": "1.0.0",
        "capabilities": ["ui.command", "editor.write"],
        "main": "extension.py",
        "contributes": {
            "commands": [{"id": _COMMAND, "title": "Go Slow", "run": {"handler": "go"}}]
        },
    })


def _on_main() -> bool:
    return threading.current_thread() is threading.main_thread()


class _Editor:
    def __init__(self) -> None:
        self.writes: list[tuple[str, bool]] = []

    def WriteText(self, text: str) -> None:  # noqa: N802 - wx name
        self.writes.append((text, _on_main()))


class _Frame(QuillinsMenuMixin):
    def __init__(self, wx: Any, tmp_path: Any) -> None:
        self._wx = wx
        self.frame = None
        self.editor = _Editor()
        manifest = _manifest()
        self._quillin_index = {_COMMAND: (manifest, tmp_path)}
        self._bundled_command_ids = {_COMMAND}
        self._quillin_grants = {manifest.id: ("ui.command", "editor.write")}
        self.announced: list[tuple[str, bool]] = []
        self.dialogs: list[tuple[str, bool]] = []

    def _announce(self, message: str) -> None:
        self.announced.append((message, _on_main()))

    def _show_modal_dialog(self, dialog: Any, title: str) -> int:
        self.dialogs.append((title, _on_main()))
        return int(self._wx.ID_YES)


class _FakeWorker:
    """Stands in for ExtensionHost: blocks until released, then uses the services."""

    def __init__(self, services: Any, consent: Any, gate: threading.Event, seen: dict) -> None:
        self._services = services
        self._consent = consent
        self._gate = gate
        self._seen = seen

    def start(self) -> None:
        self._seen["worker_on_main"] = _on_main()

    def load(self) -> None:
        pass

    def invoke(self, _command_id: str, _context: dict) -> None:
        if not self._gate.wait(_GATE_WAIT):
            raise RuntimeError("the gate was never opened")
        self._seen["consent"] = self._consent("editor.write", "Insert text")
        self._services.insert_text("hello")
        self._services.announce("Slow thing done.")

    def close(self) -> None:
        self._seen["closed"] = True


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


def _drain(pending: queue.Queue) -> None:
    time.sleep(0.05)
    while not pending.empty():
        fn, args, kwargs = pending.get()
        fn(*args, **kwargs)


@pytest.fixture
def editor(tmp_path, wx_session_app, wx_call_after):
    import wx

    pending: queue.Queue = queue.Queue()
    wx_call_after(lambda fn, *a, **k: pending.put((fn, a, k)))
    frame = _Frame(wx, tmp_path)
    manager = TaskManager(max_workers=2)
    frame._task_manager = manager
    yield frame, pending
    manager.shutdown(wait=False)


def _use_worker(monkeypatch, gate: threading.Event, seen: dict) -> None:
    def build(_manifest: Any, _directory: Any, services: Any, **kwargs: Any) -> _FakeWorker:
        return _FakeWorker(services, kwargs["consent"], gate, seen)

    monkeypatch.setattr(quillin_event_runner, "ExtensionHost", build)


def test_command_returns_at_once_and_its_effects_land_on_the_ui_thread(editor, monkeypatch):
    frame, pending = editor
    gate, seen = threading.Event(), {}
    _use_worker(monkeypatch, gate, seen)

    started = time.monotonic()
    frame.run_quillin_command(_COMMAND)
    # The UI thread got control back while the handler is still blocked.
    assert time.monotonic() - started < 1.0
    assert "closed" not in seen

    gate.set()
    _pump(pending, lambda: seen.get("closed") and frame.announced)

    assert seen["worker_on_main"] is False, "the worker ran on the UI thread"
    assert frame.dialogs == [("Quillin Permission Request", True)]
    assert seen["consent"] is True
    assert frame.editor.writes == [("hello", True)]
    assert frame.announced == [("Slow thing done.", True)]


def test_second_press_while_running_says_still_running_once(editor, monkeypatch):
    frame, pending = editor
    gate, seen = threading.Event(), {}
    _use_worker(monkeypatch, gate, seen)

    frame.run_quillin_command(_COMMAND)
    frame.run_quillin_command(_COMMAND)
    frame.run_quillin_command(_COMMAND)
    _drain(pending)
    assert frame.announced == [("Go Slow is still running.", True)]

    gate.set()
    _pump(pending, lambda: seen.get("closed") and len(frame.announced) == 2)
    # Finished: the next press runs again rather than being refused.
    assert not frame._quillin_command_runs.is_running(_COMMAND)


def test_handler_failure_is_announced_once_on_the_ui_thread(editor, monkeypatch):
    frame, pending = editor
    closed = threading.Event()

    class _Broken:
        def start(self) -> None:
            raise RuntimeError("worker would not start")

        def load(self) -> None:
            pass

        def invoke(self, *_a: Any) -> None:
            pass

        def close(self) -> None:
            closed.set()

    monkeypatch.setattr(quillin_event_runner, "ExtensionHost", lambda *_a, **_k: _Broken())
    frame.run_quillin_command(_COMMAND)
    _pump(pending, lambda: closed.is_set() and frame.announced)
    _drain(pending)
    assert frame.announced == [("Quillin error: worker would not start", True)]
