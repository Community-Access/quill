"""Existing runner completion envelope for the application-owned AgentHost.

A native controller has already prepared the actual runner, broker and model
turn; this envelope never creates a turn, interprets tool decisions or logs
raw provider exceptions on a worker thread.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from quill.stability.task_manager import CancellationToken, CancelledError, QuillTask


@dataclass(frozen=True, slots=True)
class PreparedCompletion:
    outcome: Any = None
    error: BaseException | None = None


@dataclass(frozen=True, slots=True)
class PreparedCallbacks:
    success: Callable[[Any], None]
    failure: Callable[[BaseException], None]


def run_prepared(
    work: Callable[[], Any], cancellation_token: CancellationToken
) -> PreparedCompletion:
    try:
        cancellation_token.raise_if_cancelled()
        return PreparedCompletion(outcome=work())
    except BaseException as error:
        return PreparedCompletion(error=error)


def deliver_prepared(operation: QuillTask, callbacks: PreparedCallbacks) -> None:
    """One real runner completion on the owner thread, not an invented outcome."""
    if operation.future.cancelled():
        callbacks.failure(CancelledError("Operation cancelled"))
        return
    try:
        result = operation.future.result()
    except BaseException as error:
        callbacks.failure(error)
        return
    if not isinstance(result, PreparedCompletion):
        callbacks.failure(RuntimeError("Invalid task result."))
    elif result.error is not None:
        callbacks.failure(result.error)
    else:
        callbacks.success(result.outcome)
