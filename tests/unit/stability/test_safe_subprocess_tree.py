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
