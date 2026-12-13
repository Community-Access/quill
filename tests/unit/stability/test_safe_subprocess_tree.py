"""A timeout returns promptly even when a grandchild holds the pipes (review #2497)."""

from __future__ import annotations

import subprocess
import sys
import time

import pytest

from quill.stability.safe_subprocess import run_subprocess_safely

_PARENT = (
    "import subprocess, sys, time\n"
    "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
    "time.sleep(60)\n"
)


def test_timeout_returns_even_when_a_grandchild_holds_the_pipes() -> None:
    started = time.monotonic()
    with pytest.raises(subprocess.TimeoutExpired):
        run_subprocess_safely([sys.executable, "-c", _PARENT], timeout_seconds=1.5)
    assert time.monotonic() - started < 20


def test_normal_run_still_captures_output_and_input() -> None:
    result = run_subprocess_safely(
        [sys.executable, "-c", "import sys; print(sys.stdin.read().upper())"],
        input="abc",
        timeout_seconds=30,
    )
    assert result.returncode == 0
    assert result.stdout.strip() == "ABC"


def test_the_fault_handler_does_not_dump_every_thirty_seconds(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    import faulthandler

    from quill.stability import diagnostics

    calls: list[tuple] = []
    monkeypatch.setattr(diagnostics, "_diagnostics_dir", lambda: tmp_path)
    monkeypatch.setattr(faulthandler, "enable", lambda **kw: None)
    monkeypatch.setattr(faulthandler, "dump_traceback_later", lambda *a, **kw: calls.append(a))
    try:
        diagnostics.setup_fault_handler()
    finally:
        diagnostics.close_diagnostic_handles()
    assert calls == []


# The child hands the pipes to a grandchild (std-handle redirection, as Pandoc
# does to pdflatex), records the grandchild's pid, and exits at once. The tree
# kill then has no live parent to walk from: ``taskkill /T`` on a dead pid finds
# nothing, so the orphan kept the pipes and the "timeout" waited for it.
_ORPHANING_PARENT = (
    "import subprocess, sys\n"
    "child = subprocess.Popen(\n"
    "    [sys.executable, '-c', 'import time; time.sleep(40)'],\n"
    "    stdout=sys.stdout, stderr=sys.stderr,\n"
    ")\n"
    "open(sys.argv[1], 'w').write(str(child.pid))\n"
)


def _pid_alive(pid: int) -> bool:
    import os

    if os.name == "nt":
        import ctypes

        kernel32 = ctypes.WinDLL("kernel32")  # type: ignore[attr-defined]
        query_and_wait = 0x1000 | 0x00100000  # QUERY_LIMITED_INFORMATION | SYNCHRONIZE
        handle = kernel32.OpenProcess(query_and_wait, False, pid)
        if not handle:
            return False
        try:
            return kernel32.WaitForSingleObject(handle, 0) == 0x102  # WAIT_TIMEOUT: still running
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def test_timeout_kills_an_orphaned_grandchild_and_does_not_wait_for_its_pipes(tmp_path) -> None:
    pid_file = tmp_path / "grandchild.pid"
    started = time.monotonic()
    with pytest.raises(subprocess.TimeoutExpired):
        run_subprocess_safely(
            [sys.executable, "-c", _ORPHANING_PARENT, str(pid_file)], timeout_seconds=3
        )
    elapsed = time.monotonic() - started
    grandchild = int(pid_file.read_text())
    deadline = time.monotonic() + 5
    while _pid_alive(grandchild) and time.monotonic() < deadline:
        time.sleep(0.1)
    alive = _pid_alive(grandchild)
    if alive:  # do not leave it running for the rest of the session
        import os
        import signal

        os.kill(grandchild, signal.SIGTERM)
    assert elapsed < 20, f"timeout took {elapsed:.1f}s: it waited on the grandchild's pipes"
    assert not alive, "the grandchild outlived the timeout"


def test_a_pipe_nobody_releases_is_not_waited_on(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Even when the tree kill misses a grandchild, the timeout still returns."""
    import os
    import signal

    from quill.stability import safe_subprocess

    monkeypatch.setattr(safe_subprocess, "_job_for", lambda process: None)
    monkeypatch.setattr(safe_subprocess.os, "killpg", lambda *a: None, raising=False)
    pid_file = tmp_path / "grandchild.pid"
    started = time.monotonic()
    try:
        with pytest.raises(subprocess.TimeoutExpired):
            run_subprocess_safely(
                [sys.executable, "-c", _ORPHANING_PARENT, str(pid_file)], timeout_seconds=3
            )
        assert time.monotonic() - started < 20
    finally:
        if pid_file.exists() and _pid_alive(int(pid_file.read_text())):
            os.kill(int(pid_file.read_text()), signal.SIGTERM)


def test_old_fault_and_thread_dump_logs_are_pruned(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    """One fault log per launch and a dump per stall used to pile up for ever."""
    import faulthandler
    import os

    from quill.stability import diagnostics

    for index in range(30):
        empty = tmp_path / f"quill-faulthandler-{1000 + index}.log"
        empty.write_text("")
        crashed = tmp_path / f"quill-faulthandler-{2000 + index}.log"
        crashed.write_text("Fatal Python error")
        dump = tmp_path / f"quill-thread-dump-{3000 + index}.log"
        dump.write_text("QUILL thread dump")
        for age, path in enumerate((empty, crashed, dump)):
            os.utime(path, (1_000_000 + index * 10 + age, 1_000_000 + index * 10 + age))
    keep_me = tmp_path / "unrelated.txt"
    keep_me.write_text("x")
    monkeypatch.setattr(diagnostics, "_diagnostics_dir", lambda: tmp_path)
    monkeypatch.setattr(faulthandler, "enable", lambda **kw: None)
    try:
        current = diagnostics.setup_fault_handler()
    finally:
        diagnostics.close_diagnostic_handles()
    faults = sorted(p.name for p in tmp_path.glob("quill-faulthandler-*.log"))
    dumps = sorted(p.name for p in tmp_path.glob("quill-thread-dump-*.log"))
    assert current.exists()
    assert not any(tmp_path.glob("quill-faulthandler-1???.log")), "empty logs are not kept"
    assert len(faults) <= diagnostics.KEEP_DIAGNOSTIC_LOGS + 1
    assert "quill-faulthandler-2029.log" in faults  # the newest crash is kept
    assert len(dumps) == diagnostics.KEEP_DIAGNOSTIC_LOGS
    assert "quill-thread-dump-3029.log" in dumps
    assert keep_me.exists()
