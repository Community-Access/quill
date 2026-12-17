"""#3270: the Quillin worker starts without a console window on Windows.

The frozen GUI has no console, so a console-subsystem ``python`` child flashes
a window for every Quillin run unless it is started with ``CREATE_NO_WINDOW``.
Captured with a fake ``Popen``: no worker process is started.
"""

from __future__ import annotations

import io
import subprocess
from pathlib import Path
from typing import Any

import pytest

from quill.core.quillins import host as host_module
from quill.core.quillins import protocol
from quill.core.quillins.host import ExtensionHost
from quill.core.quillins.model import API_VERSION, ExtensionManifest


class _FakeProcess:
    def __init__(self) -> None:
        self.stdin = io.StringIO()
        self.stdout = io.StringIO(protocol.encode_message(protocol.hello(API_VERSION)))


def _start(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, platform: str) -> dict[str, Any]:
    captured: dict[str, Any] = {}

    def _fake_popen(args: list[str], **kwargs: Any) -> _FakeProcess:
        captured["args"] = args
        captured.update(kwargs)
        return _FakeProcess()

    monkeypatch.setattr(host_module.subprocess, "Popen", _fake_popen)
    monkeypatch.setattr(host_module.sys, "platform", platform)
    manifest = ExtensionManifest(id="com.example.w", name="W", version="1.0.0", main="main.py")
    ExtensionHost(manifest, tmp_path, services=object()).start()  # type: ignore[arg-type]
    return captured


def test_worker_gets_create_no_window_on_windows(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = _start(monkeypatch, tmp_path, "win32")

    assert captured["creationflags"] == 0x08000000
    if hasattr(subprocess, "CREATE_NO_WINDOW"):
        assert captured["creationflags"] == subprocess.CREATE_NO_WINDOW


def test_worker_gets_no_creation_flags_elsewhere(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert _start(monkeypatch, tmp_path, "linux")["creationflags"] == 0


def test_stdio_handling_is_unchanged(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """stderr stays discarded, never an unread pipe that a chatty print() fills."""
    captured = _start(monkeypatch, tmp_path, "win32")

    assert captured["stdin"] is subprocess.PIPE
    assert captured["stdout"] is subprocess.PIPE
    assert captured["stderr"] is subprocess.DEVNULL
    assert captured["args"][1:3] == ["-m", "quill.core.quillins.host_worker"]
