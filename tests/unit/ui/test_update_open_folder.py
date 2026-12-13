"""Open folder after an update download (finding #3822, tracker #3842; #4370).

Choosing Open folder in the "Update downloaded" dialog used to run
``subprocess.Popen(reveal_command(target))`` on the UI thread, unguarded and
silent: a launch that could not start raised out of the handler and nothing
was said. It now goes through the shared Open Folder action, so the dialog's
caller gets control back at once, Explorer starts on a worker, a failure is
announced once and success is left to Explorer's own window (GATE-13).

Every shell call here is a fake: nothing starts File Explorer.
"""

from __future__ import annotations

import subprocess
import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

pytest.importorskip("wx")

from quill.core import file_manager  # noqa: E402
from quill.ui import off_thread  # noqa: E402


class _HeldManager:
    """A task manager that records submissions and runs them only when told."""

    def __init__(self) -> None:
        self.pending: list[Any] = []

    def submit(self, name: str, func: Any, *, on_success: Any = None, on_failure: Any = None):
        def body() -> None:
            try:
                result = func(cancellation_token=None, operation_id=name, progress_callback=None)
            except BaseException as error:  # noqa: BLE001 - handed to on_failure
                if on_failure is not None:
                    on_failure(name, error)
            else:
                if on_success is not None:
                    on_success(name, result)

        self.pending.append(body)

    def run_on_worker(self) -> None:
        while self.pending:
            worker = threading.Thread(target=self.pending.pop(0), daemon=True)
            worker.start()
            worker.join(5)
            assert not worker.is_alive(), "worker did not finish"


@pytest.fixture
def manager(monkeypatch: pytest.MonkeyPatch) -> _HeldManager:
    fake = _HeldManager()
    monkeypatch.setattr(off_thread, "_manager", fake)
    return fake


@pytest.fixture
def ui_queue(wx_call_after) -> list[Any]:
    queue: list[Any] = []
    wx_call_after(lambda fn, *a, **k: queue.append(lambda: fn(*a, **k)))
    return queue


def _drain(queue: list[Any]) -> None:
    while queue:
        queue.pop(0)()


@pytest.fixture
def popen_calls(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """The pre-fix route: a raw Popen on the calling thread. Must stay empty."""
    calls: list[Any] = []

    def popen(argv: Any, *_a: Any, **_k: Any) -> None:
        calls.append(argv)

    monkeypatch.setattr(subprocess, "Popen", popen)
    return calls


def _choose_open_folder(target: Path, said: list[str]) -> None:
    import wx

    from quill.ui import update_download

    frame = wx.Frame(None)
    try:
        update_download.offer_install(
            frame,
            release=SimpleNamespace(version="9.9.9", download_digest="a" * 64),
            target=target,
            portable=False,
            announce=said.append,
            show_message_box=lambda *_a, **_k: 0,
            show_modal_dialog=lambda _dialog, _title: wx.ID_OPEN,
            close_app=lambda: pytest.fail("Open folder must not close the app"),
        )
    finally:
        frame.Destroy()


def test_open_folder_returns_at_once_and_reveals_on_a_worker(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    manager: _HeldManager,
    ui_queue: list[Any],
    popen_calls: list[Any],
    wx_session_app: Any,
) -> None:
    target = tmp_path / "QUILL-Setup.exe"
    target.write_bytes(b"fake installer")
    revealed: list[tuple[str, int]] = []
    monkeypatch.setattr(
        file_manager,
        "reveal_in_file_manager",
        lambda path, **_k: revealed.append((str(path), threading.get_ident())),
    )
    said: list[str] = []
    _choose_open_folder(target, said)

    # offer_install has returned: nothing was launched on the UI thread.
    assert revealed == [] and popen_calls == []
    assert manager.pending, "the reveal was not handed to a worker"
    manager.run_on_worker()
    _drain(ui_queue)
    assert [p for p, _ in revealed] == [str(target)]
    assert revealed[0][1] != threading.get_ident(), "Explorer launched on the UI thread"
    assert popen_calls == []
    # Only the download itself was said; Explorer's window is the success.
    assert said == ["Update 9.9.9 downloaded"]


def test_open_folder_failure_is_announced_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    manager: _HeldManager,
    ui_queue: list[Any],
    popen_calls: list[Any],
    wx_session_app: Any,
) -> None:
    target = tmp_path / "QUILL-Setup.exe"
    target.write_bytes(b"fake installer")

    def broken(_path: Any, **_k: Any) -> None:
        raise OSError("Could not run 'explorer': access is denied")

    monkeypatch.setattr(file_manager, "reveal_in_file_manager", broken)
    said: list[str] = []
    _choose_open_folder(target, said)
    manager.run_on_worker()
    _drain(ui_queue)
    assert popen_calls == []
    failures = [m for m in said if m != "Update 9.9.9 downloaded"]
    assert len(failures) == 1
    assert failures[0].startswith("Could not open the folder holding QUILL-Setup.exe")
    assert "access is denied" in failures[0]
