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

__all__ = [
    "QueueProgress",
    "StageReport",
    "engine_words",
    "move",
    "run_transcriber",
    "said_stage",
    "show_stage",
    "step_for_stage",
]

#: Steps a transcription can be on that come after "transcribing": the
#: recognizer's late progress reports do not take the step back from them.
_LATE_STEPS = frozenset({"finding_speakers", "formatting", "saving"})


def step_for_stage(text: str) -> str:
    """The step key for a transcriber's stage name: "Finding speakers" -> "finding_speakers"."""
    return "_".join(str(text or "").strip().lower().split())


def run_transcriber(
    transcriber: Any,
    progress: Callable[[float | None, float], None] | None = None,
    cancelled: Callable[[], bool] = lambda: False,
    stage: Callable[[str], None] | None = None,
) -> Any:
    """``transcriber.run(progress, cancelled, stage=stage)``, where *run* takes a stage.

    ``FileTranscriber.run`` gained ``stage`` with speaker finding; a build
    without it is asked the old way, and simply never reports a stage.
    """
    if stage is not None:
        import inspect

        try:
            takes_stage = "stage" in inspect.signature(transcriber.run).parameters
        except (TypeError, ValueError):
            takes_stage = False
        if takes_stage:
            return transcriber.run(progress, cancelled, stage=stage)
    return transcriber.run(progress, cancelled)


class StageReport:
    """A running job's stage ("Finding speakers"), from the worker thread on.

    Calling it (on the worker thread) records the step in the durable queue --
    so every app's Progress window and cell show it -- sets the job's message,
    updates the job's notice through *notice* (the runner's ``queue_notice``),
    and hands the sentence to *forward*, the task manager's progress callback,
    which delivers it on the UI thread to :func:`show_stage`.
    """

    def __init__(self, repository: Any, entry: Any, name: str, forward: Any, notice: Any) -> None:
        self._repository = repository
        self._entry = entry
        self._name = name
        self._forward = forward
        self._notice = notice

    def __call__(self, text: str) -> None:
        sentence = f"{str(text).strip()} in {self._name}"
        try:
            if self._entry.tracker is not None:
                self._entry.tracker.report(step=step_for_stage(text))
            self._repository.update(self._entry.queue_job.id, message=sentence)
            if callable(self._notice):
                title = f"Transcribing: {self._name}"
                self._notice(self._entry, title=title, body=f"{sentence}.", category="progress")
        except Exception:  # noqa: BLE001 - progress is a courtesy (see the module)
            pass
        if callable(self._forward):
            self._forward(("stage", sentence))


def show_stage(entry: Any, host: Any, payload: Any) -> bool:
    """On the UI thread: show and say a stage once; whether *payload* was one.

    The status bar and the activity log take the sentence; it is said once, on
    the quiet path -- the person is somewhere else, so this is news, and Quiet
    Mode and Meeting Mode may hold it back.
    """
    if not (isinstance(payload, tuple) and len(payload) == 2 and payload[0] == "stage"):
        return False
    sentence = said_stage(entry, payload)
    if not sentence:
        return True
    try:
        from quill.core import activity

        update = activity.Progress(
            entry.operation, "transcribing", sentence, entry.percent, 100, can_cancel=True
        )
        activity.LOG.update(update)
    except Exception:  # noqa: BLE001 - the log is a courtesy
        pass
    host._dictation_status(f"{sentence}...")
    host._dictation_say_quietly(f"{sentence}.")
    return True


def said_stage(entry: Any, payload: Any) -> str:
    """The UI half: a stage's sentence, the first time it arrives; else "".

    *payload* is what reached the runner's ``on_progress``; a stage is
    ``("stage", sentence)``. Each stage of a job is said once.
    """
    if not (isinstance(payload, tuple) and len(payload) == 2 and payload[0] == "stage"):
        return ""
    sentence = str(payload[1])
    told = entry.__dict__.setdefault("stages_said", set()) if hasattr(entry, "__dict__") else set()
    if sentence in told:
        return ""
    told.add(sentence)
    return sentence


def worker_cancelled(entry: Any, repository: Any, token: Any) -> bool:
    """A pause blocks only the worker. Closing, cancelling and cross-app Stop wake it."""
    from quill.core import work_pause
    from quill.core.windows_dictation.file_queue import STOPPED

    def cancelled() -> bool:
        return bool(entry.cancel.is_set() or (token is not None and token.is_cancelled()))

    def control() -> tuple[bool, str]:
        stored = repository.get(entry.queue_job.id)
        if stored is None:
            return False, ""
        return stored.state == STOPPED, work_pause.pause_state(stored._extra)

    start = time.monotonic()
    stopped = work_pause.checkpoint(
        control,
        lambda: repository.set_paused(entry.queue_job.id, True, acknowledge=True),
        cancelled,
        wait=entry.cancel.wait,
    )
    elapsed = time.monotonic() - start
    if elapsed >= 0.2 and entry.tracker is not None:
        entry.tracker.exclude_pause(elapsed)
    return stopped


def engine_words(model_id: str) -> tuple[str, str]:
    """``(engine, model)`` in words for a queue job's model id."""
    model_id = str(model_id or "")
    from quill.core.windows_dictation.cloud_files import service_for_model

    provider = service_for_model(model_id)
    if provider is not None:
        return f"{provider.name}, over the internet", model_id.split(":", 1)[1]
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
        find_speakers: bool = False,
        clock: Callable[[], float] = time.time,
        throttle: ProgressThrottle | None = None,
    ) -> None:
        self._repository = repository
        self._job_id = job_id
        self._find_speakers = find_speakers
        self._clock = clock
        self._started = clock()
        self._throttle = throttle or ProgressThrottle()
        engine, model = engine_words(model_id)
        self.progress = WorkProgress(engine=engine, model=model, language=language)
        self.writes = 0

    def exclude_pause(self, elapsed: float) -> None:
        self._started += elapsed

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
        from quill.core.windows_dictation.file_speakers import SPEAKERS_FROM

        elapsed = max(0.0, self._clock() - self._started)
        in_speakers = self.progress.step == "finding_speakers"
        if in_speakers and (
            fraction is None
            or fraction < SPEAKERS_FROM
            or fraction * 100 < (self.progress.percent or 0.0)
        ):
            return False  # a trailing decoder callback, not the speaker pass
        facts: dict[str, Any] = {"heard_seconds": max(0.0, seconds)}
        if fraction is not None:
            percent = max(0.0, min(100.0, fraction * 100))
            facts["percent"] = percent
            if in_speakers:
                # The whole recording has already been decoded.
                facts["total_seconds"] = seconds
            elif fraction > 0.01:
                share = SPEAKERS_FROM if self._find_speakers else 1.0
                facts["total_seconds"] = seconds * share / fraction
            facts["remaining_seconds"] = estimate_remaining(percent, elapsed)
        if elapsed > 1 and seconds > 0:
            facts["speed"] = seconds / elapsed
        late = self.progress.step in _LATE_STEPS  # e.g. still finding speakers
        return self.report(step=None if late else "transcribing", **facts)


def claim_waiting(runtime: Any, repository: Any) -> Any:
    """Choose by the shared queue order, even after another app moved or stopped a row."""
    from quill.ui.transcription_queue_repository import repository_for

    eligible = {
        entry.queue_job.id: entry
        for entry in runtime.waiting
        if entry.queue_job is not None and repository_for(entry.host).path == repository.path
    }
    claimed = repository.claim_next(eligible=eligible.keys())
    if claimed is None:
        runtime.waiting[:] = [
            entry
            for entry in runtime.waiting
            if entry.queue_job is None or entry.queue_job.id not in eligible
        ]
        return None
    current = eligible[claimed.id]
    runtime.waiting.remove(current)
    current.queue_job = claimed
    return current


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
