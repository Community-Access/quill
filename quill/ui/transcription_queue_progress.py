"""The transcription runner's live progress, written where every app reads it.

Split out of :mod:`quill.ui.transcription_queue_runtime`, which is at its size
cap (GATE-11). The runner tells a :class:`QueueProgress` what it knows -- the
step, the share done, the audio heard -- and this writes a
:class:`~quill.core.work_progress.WorkProgress` into the job's entry in the
durable queue, **throttled** to about once every 2 seconds and on every change
of step (:class:`~quill.core.work_progress.ProgressThrottle`). QUILL, QUILL
Lite, Transcribe, Cast and Radio all read that one entry, so a job one app runs
is seen, live, in the others' status bars and Progress windows.

It also keeps the in-process runtime's waiting list in the durable order when
the Progress window moves a job up or down (:func:`move`).

A failed write is swallowed: progress is a courtesy, and the transcription
must not stop because the queue file was busy for a moment.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from quill.core.work_progress import ProgressThrottle, WorkProgress, estimate_remaining

__all__ = ["QueueProgress", "engine_words", "move"]


def engine_words(model_id: str) -> tuple[str, str]:
    """``(engine, model)`` in words for a queue job's model id."""
    model_id = str(model_id or "")
    if model_id.startswith("openai:"):
        return "OpenAI, over the internet", model_id.split(":", 1)[1]
    try:
        from quill.core.windows_dictation.file_models import describe

        name = describe(model_id) if model_id else ""
    except Exception:  # noqa: BLE001 - a name is a nicety; the id will do
        name = model_id
    return "On this computer", name or "The default model"


class QueueProgress:
    """One running job's progress, kept current in the durable queue."""

    def __init__(
        self,
        repository: Any,
        job_id: str,
        *,
        model_id: str = "",
        language: str = "",
        clock: Callable[[], float] = time.time,
        throttle: ProgressThrottle | None = None,
    ) -> None:
        self._repository = repository
        self._job_id = job_id
        self._clock = clock
        self._started = clock()
        self._throttle = throttle or ProgressThrottle()
        engine, model = engine_words(model_id)
        self.progress = WorkProgress(engine=engine, model=model, language=language)
        self.writes = 0

    def report(self, *, step: str | None = None, **facts: Any) -> bool:
        """Change what is known; write when due. Returns whether it wrote."""
        if step is not None:
            self.progress.step = step
        for name, value in facts.items():
            if hasattr(self.progress, name):
                setattr(self.progress, name, value)
        self.progress.elapsed_seconds = max(0.0, self._clock() - self._started)
        if not self._throttle.due(self.progress.step):
            return False
        self.progress.updated_at = self._clock()
        try:
            percent = self.progress.percent
            written = bool(
                self._repository.set_progress(
                    self._job_id,
                    self.progress.to_mapping(),
                    fraction=None if percent is None else percent / 100,
                    message=f"Transcribing, {int(percent)} percent"
                    if percent is not None and self.progress.step == "transcribing"
                    else None,
                )
            )
        except OSError:
            return False
        self.writes += int(written)
        return written

    def heard(self, fraction: float | None, seconds: float) -> bool:
        """The recognizer's own report: the share done and the audio heard so far."""
        elapsed = max(0.0, self._clock() - self._started)
        facts: dict[str, Any] = {"heard_seconds": max(0.0, seconds)}
        if fraction is not None:
            percent = max(0.0, min(100.0, fraction * 100))
            facts["percent"] = percent
            if fraction > 0.01:
                facts["total_seconds"] = seconds / fraction
            facts["remaining_seconds"] = estimate_remaining(percent, elapsed)
        if elapsed > 1 and seconds > 0:
            facts["speed"] = seconds / elapsed
        return self.report(step="transcribing", **facts)


def move(job_id: str, offset: int, host: Any) -> bool:
    """Move a queued job in its turn, on disk and in this process's waiting list."""
    from quill.ui.transcription_queue_repository import repository_for
    from quill.ui.transcription_queue_state import runtime_queue

    repository = repository_for(host)
    if not repository.move(job_id, offset):
        return False
    order = {job.id: job.created_at for job in repository.jobs()}
    runtime = runtime_queue()
    runtime.waiting.sort(
        key=lambda entry: order.get(
            entry.queue_job.id if entry.queue_job is not None else "", float("inf")
        )
    )
    return True
