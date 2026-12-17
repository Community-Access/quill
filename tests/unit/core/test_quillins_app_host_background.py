"""#3274: companion-app Quillin handler commands run off the UI thread.

``QuillinAppHost.run_command`` used to start the worker interpreter, handshake,
invoke and wait up to 5 s to close it on the calling (UI) thread. With a
``background`` runner it hands the whole run to that runner and returns at
once; a second press of the same command while it runs is refused and says so
once, rather than queueing another worker.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.quillins import app_host as app_host_module
from quill.core.quillins.app_host import QuillinAppHost
from quill.core.quillins.loader import InstalledExtension
from quill.core.quillins.validation import parse_manifest


class _Features:
    def is_enabled(self, feature_id: str) -> bool:
        return feature_id == "core.bundled_quillins"


class _Adapter:
    def __init__(self) -> None:
        self.announced: list[str] = []

    def register_command(self, *_args: object) -> None:
        pass

    def add_menu_command(self, *_args: object) -> None:
        pass

    def announce(self, message: str) -> None:
        self.announced.append(message)


class _FakeExtensionHost:
    """Records the worker lifecycle instead of spawning a process."""

    def __init__(self, log: list[str], *, fail: Exception | None = None) -> None:
        self.log = log
        self.fail = fail

    def start(self) -> None:
        self.log.append("start")

    def load(self) -> None:
        self.log.append("load")

    def invoke(self, command_id: str, _context: dict) -> None:
        self.log.append(f"invoke:{command_id}")
        if self.fail is not None:
            raise self.fail

    def close(self) -> None:
        self.log.append("close")


def _handler_manifest():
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


@pytest.fixture
def setup(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    manifest = _handler_manifest()
    installed = InstalledExtension(
        id=manifest.id, directory=tmp_path, manifest=manifest, enabled=True
    )
    monkeypatch.setattr(
        app_host_module, "load_enabled_bundled_manifests", lambda *a, **k: [manifest]
    )
    monkeypatch.setattr(app_host_module, "load_enabled_manifests", lambda *a, **k: [])
    monkeypatch.setattr(app_host_module, "discover_bundled_extensions", lambda *a, **k: [installed])
    monkeypatch.setattr(app_host_module, "discover_extensions", lambda *a, **k: [])

    pending: list[tuple[str, object]] = []
    adapter = _Adapter()
    log: list[str] = []
    state: dict[str, Exception | None] = {"fail": None}
    host = QuillinAppHost(
        app_id="cast",
        services=object(),  # type: ignore[arg-type]
        consent=lambda _c, _d: False,
        frame_adapter=adapter,
        features=_Features(),
        background=lambda name, work: pending.append((name, work)),
    )
    monkeypatch.setattr(
        host, "_make_host", lambda *_a, **_k: _FakeExtensionHost(log, fail=state["fail"])
    )
    host.load()
    return host, adapter, pending, log, state


def test_run_command_returns_before_the_worker_starts(setup) -> None:
    host, adapter, pending, log, _state = setup
    host.run_command("ext.slow.go")
    # Nothing ran on the calling (UI) thread: no spawn, no handshake, no close.
    assert log == []
    assert [name for name, _ in pending] == ["quillin-command:ext.slow.go"]
    pending.pop()[1]()  # type: ignore[operator]
    assert log == ["start", "load", "invoke:ext.slow.go", "close"]
    assert adapter.announced == []


def test_second_press_while_running_is_refused_and_said_once(setup) -> None:
    host, adapter, pending, log, _state = setup
    host.run_command("ext.slow.go")
    host.run_command("ext.slow.go")
    host.run_command("ext.slow.go")
    assert len(pending) == 1, "a busy command must not queue another worker"
    assert adapter.announced == ["Go Slow is still running."]
    pending.pop()[1]()  # type: ignore[operator]
    # Once it finished the command runs again.
    host.run_command("ext.slow.go")
    assert len(pending) == 1
    assert adapter.announced == ["Go Slow is still running."]


def test_handler_error_is_reported_once_and_frees_the_command(setup) -> None:
    host, adapter, pending, log, state = setup
    state["fail"] = RuntimeError("boom")
    host.run_command("ext.slow.go")
    pending.pop()[1]()  # type: ignore[operator]
    assert adapter.announced == ["Quillin error: boom"]
    assert log[-1] == "close", "the worker is closed even when the handler fails"
    host.run_command("ext.slow.go")
    assert len(pending) == 1


def test_refused_submission_is_reported_and_frees_the_command(setup) -> None:
    host, adapter, pending, _log, _state = setup

    def refuse(_name: str, _work: object) -> None:
        raise RuntimeError("pool shut down")

    host._background = refuse
    host.run_command("ext.slow.go")
    assert adapter.announced == ["Quillin error: pool shut down"]
    host._background = lambda name, work: pending.append((name, work))
    host.run_command("ext.slow.go")
    assert len(pending) == 1


def test_without_a_runner_the_command_still_runs_inline(setup) -> None:
    host, _adapter, _pending, log, _state = setup
    host._background = None
    host.run_command("ext.slow.go")
    assert log == ["start", "load", "invoke:ext.slow.go", "close"]
    host.run_command("ext.slow.go")  # not left marked as running
    assert log.count("start") == 2
