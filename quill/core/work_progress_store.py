"""Where the family's background work is read from and reported to (transcription plan 6).

Two durable sources feed the Progress window, both under the app's data root
so every app on that root sees the same live state:

* **Transcriptions** stay in their own queue,
  :class:`quill.core.windows_dictation.file_queue.TranscriptionQueue`. The
  runner writes each job's :class:`~quill.core.work_progress.WorkProgress`
  into the job's ``work`` key (kept by the queue's ``_extra``, so files from
  older builds read unchanged and older builds keep the key they do not know).
  :func:`from_transcription_job` turns a queue job into a window row.
* **Everything else** -- speech-model downloads first -- goes in
  :class:`WorkStore`, ``<data_dir>/activity/background-work.json``: one small
  JSON file, written atomically under a cross-process lock, holding running
  jobs and the last :data:`~quill.core.work_progress.HISTORY_LIMIT` finished.

**The provider interface** is :class:`WorkReporter`. Anything that does long
work asks a :class:`WorkStore` to :meth:`~WorkStore.begin` a job and reports
through the reporter it gets back: ``report(step=..., percent=..., ...)``
(throttled to about once every 2 s and every step change), ``should_stop()``
(the Progress window's Stop, possibly pressed in another app), and
``finish(state, ...)``. Notifications for the finished state are someone
else's job; this only records the state.

wx-free.
"""

from __future__ import annotations

import math
import os
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from quill.core import file_lock, work_pause
from quill.core.storage import read_json, write_json_atomic
from quill.core.work_progress import (
    DONE,
    FAILED,
    FINISHED,
    HISTORY_LIMIT,
    KIND_TRANSCRIPTION,
    QUEUED,
    RUNNING,
    STOPPED,
    ProgressThrottle,
    WorkItem,
    WorkProgress,
    estimate_remaining,
)

__all__ = [
    "PROGRESS_KEY",
    "SCHEMA_VERSION",
    "WorkReporter",
    "WorkStore",
    "collect",
    "from_transcription_job",
]

SCHEMA_VERSION = 1
#: The key a transcription job's live progress is kept under in the queue file.
PROGRESS_KEY = "work"
#: A running job nobody has written for this long belonged to an app that died.
_ABANDONED_SECONDS = 120.0
_EDIT_STALE_SECONDS = 10.0

_QUEUE_STATES = {
    "queued": QUEUED,
    "transcribing": RUNNING,
    "done": DONE,
    "failed": FAILED,
    "stopped": STOPPED,
}


def from_transcription_job(job: Any) -> WorkItem:
    """A durable transcription job as a Progress window row."""
    state = _QUEUE_STATES.get(str(getattr(job, "state", "")), QUEUED)
    extra = getattr(job, "_extra", {}) or {}
    progress = WorkProgress.from_mapping(extra.get(PROGRESS_KEY))
    fraction = _number(getattr(job, "progress", 0.0))
    if progress.percent is None and state == RUNNING and fraction:
        progress.percent = max(0.0, min(100.0, fraction * 100))
    if state == DONE:
        progress.percent = 100.0
        progress.remaining_seconds = None
        progress.output_path = progress.output_path or str(getattr(job, "output_path", "") or "")
    if state == RUNNING and not progress.step:
        progress.step = "decoding"
    if state == FAILED and not progress.failure:
        progress.failure = str(getattr(job, "message", "") or "")
    if not progress.language:
        progress.language = str(getattr(job, "language", "") or "")
    if not progress.model:
        progress.model = str(getattr(job, "model", "") or "")
    source = str(getattr(job, "source_path", "") or "")
    return WorkItem(
        id=str(job.id),
        kind=KIND_TRANSCRIPTION,
        title=Path(source).stem or "Recording",
        state=state,
        pause=work_pause.pause_state(extra) if state == RUNNING else "",
        pid=int(_number(extra.get("runner_pid"))),
        progress=progress,
        message=str(getattr(job, "message", "") or ""),
        created_at=float(getattr(job, "created_at", 0.0) or 0.0),
        started_at=float(getattr(job, "started_at", 0.0) or 0.0),
        finished_at=float(getattr(job, "finished_at", 0.0) or 0.0),
        app=str(getattr(job, "app", "") or ""),
        source_path=source,
    )


def _item_from_mapping(value: Any) -> tuple[WorkItem, dict[str, Any]] | None:
    if not isinstance(value, dict) or not value.get("id") or not value.get("kind"):
        return None
    item = WorkItem(
        id=str(value["id"]),
        kind=str(value["kind"]),
        title=str(value.get("title") or "Background work"),
        state=str(value.get("state") or QUEUED),
        progress=WorkProgress.from_mapping(value.get("progress")),
        message=str(value.get("message") or ""),
        created_at=_number(value.get("created_at")),
        started_at=_number(value.get("started_at")),
        finished_at=_number(value.get("finished_at")),
        app=str(value.get("app") or ""),
        source_path=str(value.get("source_path") or ""),
        pid=int(_number(value.get("pid"))),
        pause=work_pause.pause_state(value) if value.get("state") == RUNNING else "",
        can_pause=bool(value.get("can_pause", True)),
        can_stop=bool(value.get("can_stop", True)),
        can_retry=bool(value.get("can_retry", True)),
    )
    return item, value


def _number(value: Any) -> float:
    try:
        result = float(value or 0.0)
        return max(0.0, result) if math.isfinite(result) else 0.0
    except (OverflowError, TypeError, ValueError):
        return 0.0


class WorkStore:
    """The durable list of non-transcription background work for one data root."""

    def __init__(self, data_dir: Path, *, clock: Callable[[], float] = time.time) -> None:
        self.folder = Path(data_dir) / "activity"
        self.path = self.folder / "background-work.json"
        self._lock_path = self.folder / "background-work.lock"
        self._clock = clock
        self._local = threading.RLock()

    @contextmanager
    def _editing(self) -> Iterator[None]:
        with self._local:
            with file_lock.guarded_write(
                self.path,
                timeout_s=5.0,
                lock_path=self._lock_path,
                stale_after_s=_EDIT_STALE_SECONDS,
                clock=self._clock,
                require_lock=True,
            ):
                yield

    def _raw(self) -> list[dict[str, Any]]:
        data = read_json(self.path, {"version": SCHEMA_VERSION, "jobs": []})
        jobs = data.get("jobs") if isinstance(data, dict) else None
        if not isinstance(jobs, list):
            return []
        return [dict(job) for job in jobs if isinstance(job, dict)]

    def _write(self, jobs: list[dict[str, Any]]) -> None:
        finished = [job for job in jobs if job.get("state") in FINISHED]
        finished.sort(key=lambda job: _number(job.get("finished_at")), reverse=True)
        keep = {id(job) for job in finished[:HISTORY_LIMIT]}
        kept = [job for job in jobs if job.get("state") not in FINISHED or id(job) in keep]
        write_json_atomic(self.path, {"version": SCHEMA_VERSION, "jobs": kept})

    def items(self) -> list[WorkItem]:
        """Every job, a running one whose app died reading as stopped."""
        with self._local:
            raw = self._raw()
        now = self._clock()
        made: list[WorkItem] = []
        for value in raw:
            parsed = _item_from_mapping(value)
            if parsed is None:
                continue
            item, _ = parsed
            beat = item.progress.updated_at or item.started_at
            if item.state == RUNNING and beat and now - beat > _ABANDONED_SECONDS:
                item.state = STOPPED
                item.message = "Interrupted: the app running it closed."
            made.append(item)
        return made

    def get(self, item_id: str) -> WorkItem | None:
        return next((item for item in self.items() if item.id == item_id), None)

    def extra(self, item_id: str) -> dict[str, Any]:
        """The provider's own notes about a job (a model id to retry with)."""
        with self._local:
            for value in self._raw():
                if value.get("id") == item_id:
                    found = value.get("extra")
                    return dict(found) if isinstance(found, dict) else {}
        return {}

    def begin(
        self,
        kind: str,
        title: str,
        *,
        app: str = "",
        source_path: str = "",
        extra: dict[str, Any] | None = None,
        progress: WorkProgress | None = None,
        can_pause: bool = True,
        can_stop: bool = True,
        can_retry: bool = True,
    ) -> WorkReporter:
        """Record a running job and return the reporter that keeps it current."""
        now = self._clock()
        live = progress or WorkProgress()
        live.updated_at = now
        record = {
            "id": uuid.uuid4().hex,
            "kind": kind,
            "title": title,
            "state": RUNNING,
            "progress": live.to_mapping(),
            "message": "",
            "created_at": now,
            "started_at": now,
            "finished_at": 0.0,
            "app": app,
            "source_path": source_path,
            "pid": os.getpid(),
            "stop_requested": False,
            "can_pause": can_pause,
            "can_stop": can_stop,
            "can_retry": can_retry,
            "extra": dict(extra or {}),
        }
        with self._editing():
            jobs = self._raw()
            jobs.append(record)
            self._write(jobs)
        reporter = WorkReporter(self, str(record["id"]), started=now, clock=self._clock)
        reporter.progress = live
        return reporter

    def _change(self, item_id: str, change: Callable[[dict[str, Any]], bool]) -> bool:
        with self._editing():
            jobs = self._raw()
            found = next((job for job in jobs if job.get("id") == item_id), None)
            if found is None or not change(found):
                return False
            self._write(jobs)
            return True

    def write_progress(
        self,
        item_id: str,
        progress: WorkProgress,
        *,
        state: str | None = None,
        message: str | None = None,
    ) -> bool:
        def change(job: dict[str, Any]) -> bool:
            progress.updated_at = self._clock()
            job["progress"] = progress.to_mapping()
            if state is not None:
                job["state"] = state
                if state in FINISHED:
                    job.pop(work_pause.KEY, None)
                    job["finished_at"] = self._clock()
            if message is not None:
                job["message"] = message
            return True

        return self._change(item_id, change)

    def set_paused(self, item_id: str, pause: bool, *, acknowledge: bool = False) -> bool:
        def change(job: dict[str, Any]) -> bool:
            if (
                job.get("state") != RUNNING
                or job.get("stop_requested")
                or not job.get("can_pause", True)
            ):
                return False
            return work_pause.change_pause(job, pause, acknowledge=acknowledge)

        return self._change(item_id, change)

    def control(self, item_id: str) -> tuple[bool, str]:
        """Read Stop and Pause from the same snapshot, across processes."""
        with self._local:
            for job in self._raw():
                if job.get("id") == item_id:
                    return bool(job.get("stop_requested")), work_pause.pause_state(job)
        return False, ""

    def request_stop(self, item_id: str) -> bool:
        """Ask the job's runner, in whichever app it is, to stop."""

        def change(job: dict[str, Any]) -> bool:
            if job.get("state") in FINISHED or not job.get("can_stop", True):
                return False
            job["stop_requested"] = True
            return True

        return self._change(item_id, change)

    def stop_requested(self, item_id: str) -> bool:
        with self._local:
            return any(
                job.get("id") == item_id and bool(job.get("stop_requested")) for job in self._raw()
            )

    def remove(self, item_id: str) -> bool:
        """Forget a finished job. A running one cannot be forgotten."""
        with self._editing():
            jobs = self._raw()
            found = next((job for job in jobs if job.get("id") == item_id), None)
            if found is None or found.get("state") not in FINISHED:
                return False
            write_json_atomic(
                self.path,
                {"version": SCHEMA_VERSION, "jobs": [job for job in jobs if job is not found]},
            )
            return True


class WorkReporter:
    """A long job's one way to say where it is; see the module docstring."""

    def __init__(
        self,
        store: WorkStore,
        item_id: str,
        *,
        started: float,
        clock: Callable[[], float] = time.time,
        throttle: ProgressThrottle | None = None,
    ) -> None:
        self.store = store
        self.item_id = item_id
        self.progress = WorkProgress()
        self._started = started
        self._clock = clock
        self._throttle = throttle or ProgressThrottle()
        self._stop_checked = float("-inf")
        self._stop = False
        self.finished = False

    def report(self, *, step: str | None = None, **facts: Any) -> bool:
        """Update the live facts; write when the throttle says. Returns whether it wrote."""
        if step is not None:
            self.progress.step = step
        for name, value in facts.items():
            if hasattr(self.progress, name):
                setattr(self.progress, name, value)
        self.progress.elapsed_seconds = max(0.0, self._clock() - self._started)
        if "remaining_seconds" not in facts:
            self.progress.remaining_seconds = estimate_remaining(
                self.progress.percent, self.progress.elapsed_seconds
            )
        if not self._throttle.due(self.progress.step):
            return False
        try:
            return self.store.write_progress(self.item_id, self.progress)
        except OSError:
            return False  # progress is a courtesy; the work goes on

    def should_stop(self, cancel: Callable[[], bool] = lambda: False) -> bool:
        """Whether Stop was pressed, read from disk at most once a second."""
        now = time.monotonic()
        if not self._stop and now - self._stop_checked >= 1.0:
            self._stop_checked = now
            try:
                self._stop = work_pause.checkpoint(
                    lambda: self.store.control(self.item_id),
                    lambda: self.store.set_paused(self.item_id, True, acknowledge=True),
                    cancel,
                    heartbeat=lambda: self.store.write_progress(self.item_id, self.progress),
                )
                held = time.monotonic() - now
                if held >= 0.2:
                    self._started += held
            except OSError:
                self._stop = False
        return self._stop

    def finish(
        self,
        state: str,
        *,
        message: str = "",
        failure: str = "",
        advice: str = "",
        **facts: Any,
    ) -> None:
        """Record how the job ended. Called once; a second call changes nothing."""
        if self.finished:
            return
        self.finished = True
        for name, value in facts.items():
            if hasattr(self.progress, name):
                setattr(self.progress, name, value)
        self.progress.elapsed_seconds = max(0.0, self._clock() - self._started)
        self.progress.remaining_seconds = None
        if state == DONE:
            self.progress.percent = 100.0
        self.progress.failure = failure
        self.progress.advice = advice
        try:
            self.store.write_progress(self.item_id, self.progress, state=state, message=message)
        except OSError:
            pass


def collect(data_dir: Path, *, queue: Any = None) -> list[WorkItem]:
    """Every job on *data_dir*: transcriptions from their queue, the rest from the store.

    Never raises for a file that cannot be read: an unreadable source lists
    nothing rather than taking a status bar down.
    """
    items: list[WorkItem] = []
    try:
        if queue is None:
            from quill.core.windows_dictation.file_queue import TranscriptionQueue

            queue = TranscriptionQueue(Path(data_dir))
        items.extend(from_transcription_job(job) for job in queue.jobs())
    except (OSError, ValueError):
        pass
    try:
        items.extend(WorkStore(Path(data_dir)).items())
    except (OSError, ValueError):
        pass
    return items
