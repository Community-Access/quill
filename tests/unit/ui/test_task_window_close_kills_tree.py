"""Closing the window, or the app under it, ends an approved command's whole tree (#2562).

``tests/unit/core/ai/test_command_tree_on_close.py`` proves the runner's cancel
and the Job Object's kill-on-close (a crash). These prove the two ways the
*window* goes: the person closes it, and the application closes with it still
open -- which destroys a child frame without ever sending it a close event, so
nothing that hangs off ``EVT_CLOSE`` runs. Both editors open this same window
(``quill/ui/project_task_commands.py``), so one test covers QUILL and QUILL Lite.

Each test starts a real command whose child starts a grandchild, and asserts
neither survives two seconds.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")


def _alive(pid: int) -> bool:
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32")
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel32.OpenProcess(0x1000 | 0x00100000, False, pid)
        if not handle:
            return False
        try:
            return kernel32.WaitForSingleObject(handle, 0) != 0
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _wait_for_pid(path: Path, timeout: float = 60) -> int:
    deadline = time.monotonic() + timeout
    while not (path.exists() and path.read_text().strip()) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert path.exists() and path.read_text().strip(), f"{path.name} was never written"
    return int(path.read_text())


def _survivors_after(pids: list[int], seconds: float) -> list[int]:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if not any(_alive(pid) for pid in pids):
            return []
        time.sleep(0.05)
    survivors = [pid for pid in pids if _alive(pid)]
    for pid in survivors:  # never leave one running for the rest of the session
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, check=False)
    return survivors


def _let_wx_delete(app: Any) -> None:
    """wx deletes a destroyed frame, and its children, when the app is next idle."""
    app.ProcessPendingEvents()
    wx.Yield()


class _RunningTask:
    """A project task window with a real command, and its grandchild, running."""

    def __init__(self, tmp_path: Path, parent: Any) -> None:
        from quill.core.ai.project import Project
        from quill.core.ai.project_task import ProjectTaskRunner
        from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

        child_pid = tmp_path / "child.pid"
        grandchild_pid = tmp_path / "grandchild.pid"
        grandchild = (
            "import os, pathlib, time; "
            f"pathlib.Path(r'{grandchild_pid}').write_text(str(os.getpid())); time.sleep(120)"
        )
        script = tmp_path / "command.py"
        script.write_text(
            "import os, pathlib, subprocess, sys, time\n"
            f"pathlib.Path(r'{child_pid}').write_text(str(os.getpid()))\n"
            f"subprocess.Popen([sys.executable, '-c', {grandchild!r}])\n"
            "time.sleep(120)\n",
            encoding="utf-8",
        )
        root = tmp_path / "proj"
        root.mkdir()
        hooks = ProjectTaskHooks(
            announce=lambda _m: None,
            connection="copilot",
            make_runner=lambda _a, _u: None,
            make_host=lambda _b, _n: None,
            project="proj",
        )
        self.window = ProjectTaskWindow(parent, hooks)
        runner = ProjectTaskRunner(
            harness=None,  # type: ignore[arg-type] - no turn runs; only the command does
            approver=None,  # type: ignore[arg-type]
            project=Project(root),
            ui=self.window.ui,
            data_dir=tmp_path / "data",
        )
        # The state a turn is in while its approved command runs.
        self.window._runner = runner
        self.window._running = True
        self.worker = threading.Thread(
            target=lambda: runner.commands.run(f'"{sys.executable}" "{script}"'), daemon=True
        )
        self.worker.start()
        self.pids = [_wait_for_pid(child_pid), _wait_for_pid(grandchild_pid)]

    def assert_tree_gone(self) -> None:
        assert _survivors_after(self.pids, 2.0) == []
        self.worker.join(10)
        assert not self.worker.is_alive()


def test_closing_the_window_kills_the_command_and_its_grandchild(
    wx_session_app: Any, tmp_path: Path
) -> None:
    task = _RunningTask(tmp_path, None)
    try:
        task.window.Close()
        task.assert_tree_gone()
    finally:
        if task.window:
            task.window._running = False
            task.window.Destroy()


def test_the_app_closing_under_the_window_kills_the_tree_too(
    wx_session_app: Any, tmp_path: Path
) -> None:
    """The editor's frame goes: its child is destroyed with no close event at all."""
    editor = wx.Frame(None, title="editor")
    task = _RunningTask(tmp_path, editor)
    closes: list[str] = []
    task.window.Bind(wx.EVT_CLOSE, lambda e: (closes.append("close"), e.Skip()))
    try:
        editor.Destroy()
        _let_wx_delete(wx_session_app)
        assert closes == []  # nothing was hanging off the close event
        task.assert_tree_gone()
    finally:
        if editor:
            editor.Destroy()


def test_a_window_destroyed_mid_task_stops_the_session_and_releases_every_question(
    wx_session_app: Any,
) -> None:
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow, _Waiting

    class _Runner:
        cancelled = 0

        def cancel(self) -> None:
            self.cancelled += 1

    hooks = ProjectTaskHooks(
        announce=lambda _m: None,
        connection="codex",
        make_runner=lambda _a, _u: None,
        make_host=lambda _b, _n: None,
        project="proj",
    )
    editor = wx.Frame(None, title="editor")
    window = ProjectTaskWindow(editor, hooks)
    runner = _Runner()
    window._runner = runner
    window._running = True
    waiting = _Waiting(lambda: "allow", "deny")
    window._present_next.append(waiting)
    approval = window._approval
    try:
        editor.Destroy()
        _let_wx_delete(wx_session_app)
        assert runner.cancelled == 1
        assert waiting.future.result(1) == "deny"  # never left waiting, never allowed
        assert approval.thread_bridge.cancelled is True
    finally:
        if editor:
            editor.Destroy()
