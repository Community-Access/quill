"""An approved command never outlives QUILL (#2562, code.md 4.6, 4.8).

Stop already has its test (``test_project_command_runner``). These cover the
other ways a task ends: the window closing (the runner's cancel), and QUILL
itself crashing or being ended by a Windows logoff, where nothing in QUILL
runs at all and only the Job Object's kill-on-close can end the tree. Each
test starts a command whose child starts a grandchild, and asserts none of
them survives two seconds.

The manual check (Windows logoff) is in the pull request notes: it cannot be
automated without logging the test machine off.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from quill.core.ai.agent_workdir import agent_folders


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


def _wait_for_pid(path: Path, timeout: float = 20) -> int:
    deadline = time.monotonic() + timeout
    while not (path.exists() and path.read_text().strip()) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert path.exists() and path.read_text().strip(), f"{path.name} was never written"
    return int(path.read_text())


def _all_gone_within(pids: list[int], seconds: float) -> list[int]:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if not any(_alive(pid) for pid in pids):
            return []
        time.sleep(0.05)
    survivors = [pid for pid in pids if _alive(pid)]
    for pid in survivors:  # never leave one running for the rest of the session
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, check=False)
    return survivors


def _tree_script(tmp_path: Path) -> tuple[Path, Path, Path]:
    """A command (child) that starts a grandchild; each writes its pid."""
    child_pid = tmp_path / "child.pid"
    grandchild_pid = tmp_path / "grandchild.pid"
    grandchild = (
        "import os, pathlib, time; "
        f"pathlib.Path(r'{grandchild_pid}').write_text(str(os.getpid())); time.sleep(60)"
    )
    script = tmp_path / "command.py"
    script.write_text(
        "import os, pathlib, subprocess, sys, time\n"
        f"pathlib.Path(r'{child_pid}').write_text(str(os.getpid()))\n"
        f"subprocess.Popen([sys.executable, '-c', {grandchild!r}])\n"
        "time.sleep(60)\n",
        encoding="utf-8",
    )
    return script, child_pid, grandchild_pid


def test_closing_the_task_kills_the_command_and_its_grandchild(tmp_path: Path) -> None:
    """Closing the window cancels the runner, which stops the command, tree and all."""
    from quill.core.ai.project import Project
    from quill.core.ai.project_task import ProjectTaskRunner

    script, child_pid, grandchild_pid = _tree_script(tmp_path)
    root = tmp_path / "proj"
    root.mkdir()
    runner = ProjectTaskRunner(
        harness=None,  # type: ignore[arg-type] - no turn runs; only the command does
        approver=None,  # type: ignore[arg-type]
        project=Project(root),
        ui=None,  # type: ignore[arg-type]
        data_dir=tmp_path / "data",
    )
    worker = threading.Thread(
        target=lambda: runner.commands.run(f'"{sys.executable}" "{script}"'), daemon=True
    )
    worker.start()
    pids = [_wait_for_pid(child_pid), _wait_for_pid(grandchild_pid)]
    runner.cancel()  # what AgentWindow._on_close reaches through stop()
    assert _all_gone_within(pids, 2.0) == []
    worker.join(5)
    assert not worker.is_alive()


_HOST = """
import os, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from quill.stability.process_tree import start_tree_process
script, out = Path(sys.argv[2]), Path(sys.argv[3])
start_tree_process([sys.executable, str(script)], cwd=str(script.parent),
                   env=dict(os.environ), output_path=out)
ready = Path(sys.argv[4])
while not ready.exists():
    time.sleep(0.05)
os._exit(1)  # a crash: no Stop, no close, no atexit -- only the OS cleans up
"""


@pytest.mark.skipif(os.name != "nt", reason="the Job Object is Windows-only")
def test_a_crash_leaves_no_command_or_grandchild_running(tmp_path: Path) -> None:
    """QUILL dies with a command running: the job closes with it, and the tree goes."""
    script, child_pid, grandchild_pid = _tree_script(tmp_path)
    ready = tmp_path / "ready"
    host = tmp_path / "host.py"
    host.write_text(_HOST, encoding="utf-8")
    repo = str(Path(__file__).resolve().parents[4])
    quill_host = subprocess.Popen(  # noqa: S603 - this interpreter, a test script
        [sys.executable, str(host), repo, str(script), str(tmp_path / "out.txt"), str(ready)]
    )
    try:
        pids = [_wait_for_pid(child_pid), _wait_for_pid(grandchild_pid)]
        ready.write_text("go")
        quill_host.wait(10)
        assert quill_host.returncode == 1
        assert _all_gone_within(pids, 2.0) == []
    finally:
        if quill_host.poll() is None:
            quill_host.kill()


def test_the_next_task_start_clears_what_a_crash_left_in_the_work_folders(
    tmp_path: Path,
) -> None:
    folders = agent_folders("codex", "QUILL", base=tmp_path / "ai").prepare()
    (folders.work / "half-written.txt").write_text("left by a crash", encoding="utf-8")
    (folders.home / "sessions").mkdir()
    (folders.home / "sessions" / "thread.jsonl").write_text("{}", encoding="utf-8")
    # QUILL crashed here: clear() never ran. The next task starts:
    again = agent_folders("codex", "QUILL", base=tmp_path / "ai").prepare()
    assert list(again.work.iterdir()) == [] and list(again.home.iterdir()) == []
