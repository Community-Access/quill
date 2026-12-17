"""Task manager, cancellation tokens, and the ``QuillTask`` dataclass.

Implements: ROADMAP STAB-7 (the wx-free background task surface:
``TaskManager`` runs a thread pool, ``CancellationToken`` propagates
cancels, and ``QuillTask`` carries the result back to the UI thread
through :mod:`quill.stability.wx_dispatch`). The contract is
intentionally platform-neutral so headless tests and the live UI share
one scheduler.
"""

from __future__ import annotations

import concurrent.futures
import logging
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

from quill.core.error_codes import CodedError
from quill.stability.wx_dispatch import call_ui_safely

logger = logging.getLogger(__name__)


# L-13: a tiny vocabulary of terminal states for ``QuillTask.result_summary``.
# The dataclass is shown in the diagnostic bundle, so the values stay short
# and human-readable. Anything that has not yet reached a terminal state
# remains ``"pending"``.
TaskResult = Literal["ok", "cancelled", "failed", "pending"]
RESULT_PENDING: TaskResult = "pending"
RESULT_OK: TaskResult = "ok"
RESULT_CANCELLED: TaskResult = "cancelled"
RESULT_FAILED: TaskResult = "failed"


class CancelledError(CodedError):
    code = "QUILL-STABILITY-TASK-CANCELLED"


@dataclass(slots=True)
class CancellationToken:
    event: threading.Event = field(default_factory=threading.Event)

    def cancel(self) -> None:
        self.event.set()

    def is_cancelled(self) -> bool:
        return self.event.is_set()

    def raise_if_cancelled(self) -> None:
        if self.is_cancelled():
            raise CancelledError("Operation cancelled")


@dataclass(slots=True)
class UiLifetimeToken:
    """Invalidate on the UI thread before destroying the owning surface.

    This suppresses UI delivery, not worker execution or result retention.
    A replacement surface must use a new token, never revive the old one.
    """

    _invalidated: threading.Event = field(default_factory=threading.Event)

    def invalidate(self) -> None:
        self._invalidated.set()

    @property
    def is_alive(self) -> bool:
        return not self._invalidated.is_set()


@dataclass(slots=True)
class QuillTask:
    operation_id: str
    name: str
    future: concurrent.futures.Future[Any]
    cancellation_token: CancellationToken
    started_at: float
    timeout_seconds: float | None
    safe_to_cancel: bool = True
    safe_to_kill: bool = False
    # L-13: ``submitted_at`` is the wall-clock moment the task entered the
    # manager; ``result_summary`` is the latest terminal state observed by
    # ``wrapped`` and is included in the diagnostic bundle.
    submitted_at: float = 0.0
    result_summary: TaskResult = RESULT_PENDING


class TaskManager:
    def __init__(self, max_workers: int = 4) -> None:
        self._executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="quill-worker",
        )
        self._tasks: dict[str, QuillTask] = {}
        self._lock = threading.Lock()
        self._ui_lifetime = UiLifetimeToken()

    def submit(
        self,
        name: str,
        func: Callable[..., Any],
        *,
        timeout_seconds: float | None = None,
        on_success: Callable[[str, Any], None] | None = None,
        on_failure: Callable[[str, BaseException], None] | None = None,
        on_progress: Callable[[str, Any], None] | None = None,
        safe_to_cancel: bool = True,
        safe_to_kill: bool = False,
        ui_lifetime: UiLifetimeToken | None = None,
        **kwargs: Any,
    ) -> QuillTask:
        operation_id = str(uuid.uuid4())
        token = CancellationToken()

        def deliver(callback: Callable[..., Any], payload: Any) -> None:
            if not self._ui_lifetime.is_alive or (
                ui_lifetime is not None and not ui_lifetime.is_alive
            ):
                return

            def guarded() -> None:
                if self._ui_lifetime.is_alive and (ui_lifetime is None or ui_lifetime.is_alive):
                    callback(operation_id, payload)

            call_ui_safely(guarded)

        def report_progress(payload: Any) -> None:
            if on_progress is None:
                return
            deliver(on_progress, payload)

        def time_out() -> None:
            logger.warning(
                "Task timed out operation_id=%s name=%s timeout=%s; cancelling",
                operation_id,
                name,
                timeout_seconds,
            )
            token.cancel()

        def wrapped() -> Any:
            started = time.monotonic()
            logger.info("Task started operation_id=%s name=%s", operation_id, name)
            # Enforced cooperatively (review #2497: it was stored and never used).
            # A thread cannot be killed, so the deadline cancels the token the
            # task already polls; the timer starts when the work does, not when
            # it was queued behind other tasks.
            deadline = None
            if timeout_seconds is not None and timeout_seconds > 0:
                deadline = threading.Timer(timeout_seconds, time_out)
                deadline.daemon = True
                deadline.start()
            try:
                result = func(
                    cancellation_token=token,
                    operation_id=operation_id,
                    progress_callback=report_progress,
                    **kwargs,
                )
                duration_ms = (time.monotonic() - started) * 1000
                logger.info(
                    "Task finished operation_id=%s name=%s duration_ms=%.1f",
                    operation_id,
                    name,
                    duration_ms,
                )
                if on_success is not None:
                    deliver(on_success, result)
                return result
            except BaseException as exc:
                duration_ms = (time.monotonic() - started) * 1000
                if isinstance(exc, CancelledError):
                    logger.info(
                        "Task cancelled operation_id=%s name=%s duration_ms=%.1f",
                        operation_id,
                        name,
                        duration_ms,
                    )
                else:
                    logger.exception(
                        "Task failed operation_id=%s name=%s duration_ms=%.1f",
                        operation_id,
                        name,
                        duration_ms,
                    )
                if on_failure is not None:
                    deliver(on_failure, exc)
                # L-13: pre-tag the in-flight task with its terminal state so
                # the done-callback does not have to re-derive it from the
                # future (which can race with ``future.cancelled()`` and
                # surface as ``failed`` for a cooperative cancel).
                if isinstance(exc, CancelledError):
                    task.result_summary = RESULT_CANCELLED
                else:
                    task.result_summary = RESULT_FAILED
                raise
            finally:
                if deadline is not None:
                    deadline.cancel()

        # Bind ``task`` *before* submitting so ``wrapped``'s except block (which
        # pre-tags ``task.result_summary``) never runs against an unbound name:
        # a fast-failing func could reach the closure before the assignment,
        # turning the real exception into a ``NameError``. The future is a
        # throwaway placeholder replaced the instant ``submit`` returns.
        task = QuillTask(
            operation_id=operation_id,
            name=name,
            future=concurrent.futures.Future(),
            cancellation_token=token,
            started_at=time.monotonic(),
            timeout_seconds=timeout_seconds,
            safe_to_cancel=safe_to_cancel,
            safe_to_kill=safe_to_kill,
            submitted_at=time.time(),
            result_summary=RESULT_PENDING,
        )
        future = self._executor.submit(wrapped)
        task.future = future
        with self._lock:
            self._tasks[operation_id] = task
        future.add_done_callback(self._make_done_callback(task, operation_id))
        return task

    def _make_done_callback(
        self, task: QuillTask, operation_id: str
    ) -> Callable[[concurrent.futures.Future[Any]], None]:
        def _done(future: concurrent.futures.Future[Any]) -> None:
            # L-13: collapse the future's terminal state into one of the
            # ``TaskResult`` literals for the bundle / UI snapshot. We only
            # fall back to the future when the worker never reached its
            # exception path (e.g. a future.cancel() race after success).
            if task.result_summary == RESULT_PENDING:
                if future.cancelled():
                    task.result_summary = RESULT_CANCELLED
                else:
                    exc = future.exception()
                    task.result_summary = RESULT_OK if exc is None else RESULT_FAILED
            self._remove_task(operation_id)

        return _done

    def cancel(self, operation_id: str) -> bool:
        """Ask a task to stop. True when it will not run to completion normally.

        * A task that has **not started** is cancelled outright, whatever its
          ``safe_to_cancel``: it never runs, so nothing is half done. True.
        * A **running** task with ``safe_to_cancel=True`` has its cancellation
          token set; a cooperative worker stops at its next check. True.
        * A **running** task with ``safe_to_cancel=False`` -- a document or
          settings write that must finish or not start -- is **not signalled**
          and runs to completion. False, and that is the truth: nothing was
          cancelled.
        * An unknown or already finished task: False.

        Until 2026-11 the token was set *before* this was decided, so an
        "unsafe" task was told to stop -- and a worker that checked its token
        raised ``CancelledError`` mid-write -- while the call returned False
        as if it had been left alone (plan.md, "Shared diagnostics and
        background-runtime review").
        """
        with self._lock:
            task = self._tasks.get(operation_id)
        if task is None or task.future.done():
            return False
        if task.future.cancel():
            # Never started; set the token too, for anything holding it.
            task.cancellation_token.cancel()
            return True
        if not task.safe_to_cancel:
            return False
        task.cancellation_token.cancel()
        return True

    def snapshot(self) -> list[QuillTask]:
        with self._lock:
            return list(self._tasks.values())

    def shutdown(self, wait: bool = True, cancel_pending: bool = False) -> None:
        self._ui_lifetime.invalidate()
        self._executor.shutdown(wait=wait, cancel_futures=cancel_pending)

    def _remove_task(self, operation_id: str) -> None:
        with self._lock:
            self._tasks.pop(operation_id, None)
