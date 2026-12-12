"""release_readiness.py runs every gate with the interpreter that builds the release.

Bare ``ruff`` / ``pytest`` resolve through PATH, which on 2026-08-25 reached a
second, stale Python install (see ``_require_module``). These tests capture the
argv of every step through a fake runner and run nothing real.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "release_readiness.py"
_spec = importlib.util.spec_from_file_location("release_readiness", _SCRIPT)
assert _spec is not None and _spec.loader is not None
readiness = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(readiness)


@pytest.fixture
def captured(monkeypatch: pytest.MonkeyPatch) -> dict[str, list[str]]:
    steps: dict[str, list[str]] = {}

    def fake_run_step(title: str, command: list[str], **_kwargs: object) -> None:
        steps[title] = list(command)

    monkeypatch.setattr(readiness, "_run_step", fake_run_step)
    monkeypatch.setattr(readiness, "_require_module", lambda *_a, **_k: None)
    monkeypatch.setattr(readiness, "_build_docs", lambda _root: None)

    def no_subprocess(*_a: object, **_k: object) -> None:
        raise AssertionError("release_readiness must not run anything in this test")

    monkeypatch.setattr(readiness.subprocess, "run", no_subprocess)
    assert readiness.main() == 0
    return steps


def test_lint_runs_ruff_under_this_interpreter(captured: dict[str, list[str]]) -> None:
    assert captured["Running lint"][:3] == [sys.executable, "-m", "ruff"]
    assert captured["Running lint"][3:] == ["check", "."]


def test_tests_run_pytest_under_this_interpreter(captured: dict[str, list[str]]) -> None:
    command = captured["Running tests"]
    assert command[:3] == [sys.executable, "-m", "pytest"]
    assert "tests/unit/" in command and "tests/stability/" in command


def test_no_step_resolves_a_python_tool_through_path(captured: dict[str, list[str]]) -> None:
    for title, command in captured.items():
        assert command[0] == sys.executable, f"{title!r} starts with {command[0]!r}"
