"""``TaskManager.submit(timeout_seconds=...)`` is enforced, not only stored (review #2497)."""

from __future__ import annotations

import time

import pytest

from quill.stability.task_manager import CancelledError, TaskManager


def _wait_for_cancel(*, cancellation_token, **_kwargs) -> str:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        cancellation_token.raise_if_cancelled()
        time.sleep(0.01)
    return "ran to the end"


def test_a_task_past_its_timeout_is_cancelled() -> None:
    manager = TaskManager(max_workers=1)
    try:
        task = manager.submit("slow", _wait_for_cancel, timeout_seconds=0.2)
        with pytest.raises(CancelledError):
            task.future.result(timeout=5)
        assert task.cancellation_token.is_cancelled()
    finally:
        manager.shutdown(wait=False, cancel_pending=True)


def test_a_task_within_its_timeout_is_left_alone() -> None:
    manager = TaskManager(max_workers=1)
    try:
        task = manager.submit("quick", lambda **kw: 42, timeout_seconds=5)
        assert task.future.result(timeout=5) == 42
        time.sleep(0.05)
        assert not task.cancellation_token.is_cancelled()
    finally:
        manager.shutdown(wait=False, cancel_pending=True)
