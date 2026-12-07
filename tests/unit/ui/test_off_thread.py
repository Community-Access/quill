"""run_off_thread: work off the UI thread, result applied through CallAfter, guarded."""

from __future__ import annotations

import threading
from typing import Any

from quill.stability.task_manager import TaskManager
from quill.ui.off_thread import LatestOnly, run_off_thread


class _Rig:
    """A submit that records, and a call_after that queues until flushed."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []
        self.ui_queue: list[Any] = []
        self.spoken: list[str] = []

    def submit(self, name: str, func: Any, *, on_success: Any, on_failure: Any) -> None:
        self.jobs.append((name, func, on_success, on_failure))

    def call_after(self, fn: Any, *a: Any) -> None:
        self.ui_queue.append((fn, a))

    def run_worker(self, index: int = 0) -> None:
        name, func, ok, bad = self.jobs[index]
        try:
            result = func(cancellation_token=None, operation_id="x", progress_callback=None)
        except BaseException as exc:  # noqa: BLE001
            bad(name, exc)
            return
        ok(name, result)

    def flush(self) -> None:
        queue, self.ui_queue = self.ui_queue, []
        for fn, a in queue:
            fn(*a)


def test_work_is_not_run_at_call_time_and_result_lands_on_ui_queue() -> None:
    rig = _Rig()
    seen: list[Any] = []
    ran: list[str] = []
    run_off_thread(
        lambda: ran.append("w") or 41,
        seen.append,
        submit=rig.submit,
        call_after=rig.call_after,
        announce=rig.spoken.append,
        busy="Working...",
    )
    assert ran == [] and rig.spoken == ["Working..."]
    rig.run_worker()
    assert seen == [] and ran == ["w"]  # applied only when the UI thread drains
    rig.flush()
    assert seen == [41]


def test_failure_goes_to_failed_callback_or_is_announced() -> None:
    rig = _Rig()
    errors: list[BaseException] = []

    def boom() -> None:
        raise OSError("link down")

    run_off_thread(
        boom, lambda _r: None, failed=errors.append, submit=rig.submit, call_after=rig.call_after
    )
    run_off_thread(
        boom,
        lambda _r: None,
        submit=rig.submit,
        call_after=rig.call_after,
        announce=rig.spoken.append,
    )
    rig.run_worker(0)
    rig.run_worker(1)
    rig.flush()
    assert [str(e) for e in errors] == ["link down"]
    assert rig.spoken == ["That did not work: link down"]


def test_closed_dialog_and_superseded_request_drop_the_result() -> None:
    rig = _Rig()
    seen: list[Any] = []
    open_ = {"v": True}
    run_off_thread(
        lambda: 1,
        seen.append,
        submit=rig.submit,
        call_after=rig.call_after,
        alive=lambda: open_["v"],
    )
    latest = LatestOnly()
    first = latest.issue()
    run_off_thread(
        lambda: 2, seen.append, submit=rig.submit, call_after=rig.call_after, current=first
    )
    latest.issue()  # a newer request supersedes the second
    rig.run_worker(0)
    rig.run_worker(1)
    open_["v"] = False
    rig.flush()
    assert seen == []


def test_default_runner_is_the_task_manager_not_the_caller_thread() -> None:
    from quill.ui import off_thread

    manager = off_thread.shared_task_manager()
    assert isinstance(manager, TaskManager)
    assert off_thread.shared_task_manager() is manager
    done = threading.Event()
    where: list[int] = []
    task = manager.submit("probe", lambda **_kw: (where.append(threading.get_ident()), done.set()))
    assert done.wait(5) and where[0] != threading.get_ident()
    assert task is not None
