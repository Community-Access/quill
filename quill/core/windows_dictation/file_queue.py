"""Durable queue for file transcription, shared by QUILL's three hosts.

The queue contains recording paths and transcription choices, never the
transcript, API key or document text. One JSON file is written atomically and
guarded by a short cross-process lock; a separate stale-checked runner lock
lets QUILL and QUILL Transcribe view the same jobs without both transcribing.
QUILL Lite uses its own data root, so its queue remains portable and private to
Lite.
"""

from __future__ import annotations

import os
import threading
import time
import uuid
from collections.abc import Callable, Collection, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

from quill.core import file_lock, work_pause
from quill.core.storage import (
    StoreUnreadableError,
    quarantine_damaged,
    read_json,
    read_json_strict,
    write_json_atomic,
)
from quill.core.transcription.recording_output import output_for

QUEUED = "queued"
TRANSCRIBING = "transcribing"
DONE = "done"
FAILED = "failed"
STOPPED = "stopped"

ACTIVE = frozenset({QUEUED, TRANSCRIBING})
FINISHED = frozenset({DONE, FAILED, STOPPED})
STATE_WORDS = {
    QUEUED: "Queued",
    TRANSCRIBING: "Transcribing",
    DONE: "Done",
    FAILED: "Failed",
    STOPPED: "Stopped",
}

SCHEMA_VERSION = 1
#: The key each job's live progress is kept under (quill.core.work_progress_store).
#: Unknown to older builds, which keep it through ``_extra`` and never read it.
PROGRESS_KEY = "work"
_EDIT_STALE_SECONDS = 10.0
_RUNNER_STALE_SECONDS = 20.0


@dataclass(slots=True)
class TranscriptionJob:
    """One recording and the non-secret choices needed to run it again."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    app: str = ""
    source_path: str = ""
    model: str = ""
    language: str = "en"
    timestamps: bool = False
    obey_commands: bool = False
    remove_fillers: bool = False
    dash: str = "em"
    translate: bool = False
    keywords: list[str] = field(default_factory=list)
    #: Words to listen for, for Whisper with names (hinted_engine.py).
    hint: str = ""
    #: Find Speakers: who said what, as a stage after transcribing. Kept so a
    #: job resumed after a restart still does it; older entries read False.
    find_speakers: bool = False
    speaker_count: int = 0
    cloud_approved: bool = False
    cloud_scope: str = ""
    batch: str = ""
    state: str = QUEUED
    progress: float = 0.0
    message: str = ""
    output_id: str = ""
    output_path: str = ""
    attempts: int = 0
    created_at: float = field(default_factory=time.time)
    started_at: float = 0.0
    finished_at: float = 0.0
    destination: str = "new"
    output: dict[str, Any] = field(default_factory=dict)
    _extra: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @property
    def name(self) -> str:
        return Path(self.source_path).name or "Recording"

    @property
    def state_words(self) -> str:
        return STATE_WORDS.get(self.state, self.state)

    @classmethod
    def from_mapping(cls, value: Any) -> TranscriptionJob | None:
        """The job in *value*, or ``None`` for a row that cannot be one.

        Total: a hand-edited or damaged row is skipped, never raised out of
        every queue operation (#3581).
        """
        if not isinstance(value, dict) or not value.get("id"):
            return None
        try:
            return cls._from_dict(value)
        except (TypeError, ValueError, AttributeError):
            return None

    @classmethod
    def _from_dict(cls, value: dict[str, Any]) -> TranscriptionJob | None:
        known_fields = {item.name for item in fields(cls)} - {"_extra"}
        values = {key: item for key, item in value.items() if key in known_fields}
        values["_extra"] = {key: item for key, item in value.items() if key not in known_fields}
        state = str(values.get("state", QUEUED))
        values["state"] = state
        try:
            output = output_for(values.get("destination", "new"), values.get("output", {}))
            if output is not None:
                values["output"] = output.to_mapping()
        except ValueError as error:
            # Keep the row visible but never resume it as an unrestricted recording.
            values.update(state=FAILED, message=str(error), cloud_scope="")
        values["cloud_approved"] = values.get("cloud_approved") is True
        if not isinstance(values.get("cloud_scope"), str):
            values["cloud_scope"] = ""
        words = values.get("keywords")
        values["keywords"] = [
            str(word)
            for word in (words if isinstance(words, (list, tuple)) else ())
            if str(word).strip()
        ]
        values["hint"] = " ".join(str(values.get("hint") or "").split())
        count = _int(values.get("speaker_count"))
        values["speaker_count"] = count if 2 <= count <= 8 else 0
        values["progress"] = max(0.0, min(1.0, _float(values.get("progress"))))
        for key in ("attempts",):
            values[key] = max(0, _int(values.get(key)))
        for key in ("created_at", "started_at", "finished_at"):
            values[key] = max(0.0, _float(values.get(key)))
        try:
            return cls(**values)
        except TypeError:
            return None

    def to_mapping(self) -> dict[str, Any]:
        data = asdict(self)
        extra = data.pop("_extra")
        data.update(extra)
        return data

    def file_job(self) -> Any:
        from quill.core.windows_dictation.file_transcribe import FileJob

        return FileJob(
            path=Path(self.source_path),
            destination=self.destination,
            output=output_for(self.destination, self.output),
            model=self.model,
            language=self.language,
            timestamps=self.timestamps,
            obey_commands=self.obey_commands,
            remove_fillers=self.remove_fillers,
            dash=self.dash,
            keywords=tuple(self.keywords),
            hint=self.hint,
            translate=self.translate,
            find_speakers=self.find_speakers,
            speaker_count=self.speaker_count if self.find_speakers else 0,
        )


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _float(value: Any) -> float:
    try:
        result = float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0
    return result if result == result and result not in (float("inf"), float("-inf")) else 0.0


class TranscriptionQueue:
    """Atomic, process-safe file-transcription queue."""

    def __init__(
        self,
        data_dir: Path,
        *,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.folder = Path(data_dir) / "dictation"
        self.path = self.folder / "transcription-queue.json"
        self._edit_lock = self.folder / "transcription-queue.lock"
        self._runner = self.folder / "transcription-runner.json"
        self._clock = clock
        self._local = threading.RLock()
        self.token = f"{os.getpid()}-{uuid.uuid4().hex[:8]}"

    @contextmanager
    def _editing(self) -> Iterator[None]:
        with self._local:
            with file_lock.guarded_write(
                self.path,
                timeout_s=5.0,
                lock_path=self._edit_lock,
                stale_after_s=_EDIT_STALE_SECONDS,
                clock=self._clock,
                require_lock=True,
            ):
                yield

    def _read(self) -> dict[str, Any]:
        data = read_json(self.path, {"version": SCHEMA_VERSION, "jobs": []})
        return data if isinstance(data, dict) else {"version": SCHEMA_VERSION, "jobs": []}

    def _jobs_unlocked(self) -> list[TranscriptionJob]:
        values = self._read().get("jobs")
        if not isinstance(values, list):
            return []
        parsed = [TranscriptionJob.from_mapping(item) for item in values]
        return [item for item in parsed if item is not None]

    def _write(self, jobs: list[TranscriptionJob]) -> None:
        """Save *jobs*, keeping what this build could not read (#3581).

        A file that cannot be parsed, or whose ``jobs`` is not a list, is moved
        aside to ``.bad-<n>`` rather than overwritten; one that cannot be read
        right now raises :class:`StoreUnreadableError` and is left alone. Rows
        that are not jobs are written back after the jobs, never dropped.
        """
        fresh: dict[str, Any] = {"version": SCHEMA_VERSION, "jobs": []}
        try:
            data = read_json_strict(self.path, fresh, expected_type=dict)
        except StoreUnreadableError as error:
            if not error.damaged:
                raise
            quarantine_damaged(self.path)
            data = fresh
        rows = data.get("jobs", [])
        if not isinstance(rows, list):
            quarantine_damaged(self.path)
            data, rows = fresh, []
        unreadable = [row for row in rows if TranscriptionJob.from_mapping(row) is None]
        body = dict(data)
        if type(body.get("version")) is not int:
            body["version"] = SCHEMA_VERSION
        body["jobs"] = [job.to_mapping() for job in jobs] + unreadable
        write_json_atomic(self.path, body)

    def jobs(self) -> list[TranscriptionJob]:
        with self._local:
            return self._jobs_unlocked()

    def get(self, job_id: str) -> TranscriptionJob | None:
        return next((job for job in self.jobs() if job.id == job_id), None)

    def add(self, jobs: list[TranscriptionJob]) -> list[TranscriptionJob]:
        if not jobs:
            return []
        with self._editing():
            stored = self._jobs_unlocked()
            stored.extend(jobs)
            self._write(stored)
        return jobs

    def update(self, job_id: str, **changes: Any) -> TranscriptionJob | None:
        with self._editing():
            jobs = self._jobs_unlocked()
            found = next((job for job in jobs if job.id == job_id), None)
            if found is None:
                return None
            for name, value in changes.items():
                if hasattr(found, name):
                    setattr(found, name, value)
            if found.state != TRANSCRIBING:
                found._extra.pop(work_pause.KEY, None)
            self._write(jobs)
            return found

    def claim_next(self, *, eligible: Collection[str] | None = None) -> TranscriptionJob | None:
        """Claim in disk order, under the write lock. Never revive a stopped job.

        A runner can offer only jobs for which it has consent and a local entry.
        Another app may have reordered or stopped any of them since startup.
        """
        with self._editing():
            jobs = self._jobs_unlocked()
            found = next(
                (
                    job
                    for job in sorted(jobs, key=lambda item: item.created_at)
                    if job.state == QUEUED and (eligible is None or job.id in eligible)
                ),
                None,
            )
            if found is None:
                return None
            found.state = TRANSCRIBING
            found._extra["runner_pid"] = os.getpid()
            found._extra.pop(work_pause.KEY, None)
            found.started_at = self._clock()
            found.finished_at = 0.0
            found.attempts += 1
            found.progress = 0.0
            found.message = "Preparing recording"
            self._write(jobs)
            return found

    def recover_interrupted(self, *, excluding: Collection[str] = ()) -> list[TranscriptionJob]:
        with self._editing():
            jobs = self._jobs_unlocked()
            recovered = [
                job for job in jobs if job.state == TRANSCRIBING and job.id not in excluding
            ]
            for job in recovered:
                job.state = QUEUED
                job._extra.pop(PROGRESS_KEY, None)
                job._extra.pop(work_pause.KEY, None)
                job.progress = 0.0
                job.message = "Ready to carry on"
                job.started_at = 0.0
                job.finished_at = 0.0
            if recovered:
                self._write(jobs)
            return recovered

    def requeue(self, job_id: str, message: str = "Ready to carry on") -> bool:
        job = self.update(
            job_id,
            state=QUEUED,
            progress=0.0,
            message=message,
            started_at=0.0,
            finished_at=0.0,
        )
        return job is not None

    def retry(self, job_id: str, *, cloud_scope: str = "") -> bool:
        with self._editing():
            jobs = self._jobs_unlocked()
            found = next((job for job in jobs if job.id == job_id), None)
            if found is None or found.state not in {FAILED, STOPPED}:
                return False
            found.state = QUEUED
            found.cloud_scope = cloud_scope
            found.cloud_approved = bool(cloud_scope)
            found.progress = 0.0
            found.message = "Queued to try again"
            found._extra.pop(PROGRESS_KEY, None)
            found._extra.pop(work_pause.KEY, None)
            found.output_id = ""
            found.output_path = ""
            found.started_at = 0.0
            found.finished_at = 0.0
            self._write(jobs)
            return True

    def stop(self, job_id: str, message: str = "Stopped") -> bool:
        with self._editing():
            jobs = self._jobs_unlocked()
            found = next((job for job in jobs if job.id == job_id), None)
            if found is None or found.state in FINISHED:
                return False
            found.state = STOPPED
            found._extra.pop(work_pause.KEY, None)
            found.message = message
            found.finished_at = self._clock()
            self._write(jobs)
            return True

    def remove(self, job_id: str) -> bool:
        with self._editing():
            jobs = self._jobs_unlocked()
            found = next((job for job in jobs if job.id == job_id), None)
            if found is None or found.state not in FINISHED:
                return False
            self._write([job for job in jobs if job.id != job_id])
            return True

    def set_paused(self, job_id: str, pause: bool, *, acknowledge: bool = False) -> bool:
        """Leave the runner lock and the transcription in place until Resume or Stop."""
        with self._editing():
            jobs = self._jobs_unlocked()
            found = next((job for job in jobs if job.id == job_id), None)
            if found is None or found.state != TRANSCRIBING:
                return False
            if not work_pause.change_pause(found._extra, pause, acknowledge=acknowledge):
                return False
            self._write(jobs)
            return True

    def set_progress(
        self,
        job_id: str,
        progress: dict[str, Any],
        *,
        fraction: float | None = None,
        message: str | None = None,
    ) -> bool:
        """Keep a running job's live progress where every app reads it.

        *fraction* and *message* also update the job's own ``progress`` and
        ``message``, which builds older than the progress model read.
        """
        with self._editing():
            jobs = self._jobs_unlocked()
            found = next((job for job in jobs if job.id == job_id), None)
            if found is None:
                return False
            if found.state != TRANSCRIBING and not (
                found.state == FAILED and progress.get("failure")
            ):
                return False
            found._extra[PROGRESS_KEY] = dict(progress)
            if found.state == TRANSCRIBING:
                found._extra["runner_pid"] = os.getpid()
            if fraction is not None:
                found.progress = max(0.0, min(1.0, fraction))
            if message is not None:
                found.message = message
            self._write(jobs)
            return True

    def move(self, job_id: str, offset: int) -> bool:
        """Move a queued job *offset* places in its turn (-1 is sooner).

        Turn order is ``created_at`` order (:meth:`claim_next`), so the job
        trades its time with the queued neighbour it passes; the file is then
        written in turn order, which is the order :func:`resume` reads it in.
        """
        with self._editing():
            jobs = self._jobs_unlocked()
            waiting = sorted(
                (job for job in jobs if job.state == QUEUED), key=lambda job: job.created_at
            )
            index = next((at for at, job in enumerate(waiting) if job.id == job_id), -1)
            target = index + offset
            if index < 0 or offset == 0 or not 0 <= target < len(waiting):
                return False
            moved, other = waiting[index], waiting[target]
            if moved.created_at == other.created_at:
                other.created_at += -0.001 if offset < 0 else 0.001
            moved.created_at, other.created_at = other.created_at, moved.created_at
            jobs.sort(key=lambda job: job.created_at)
            self._write(jobs)
            return True

    def waiting_count(self) -> int:
        return sum(1 for job in self.jobs() if job.state in ACTIVE)

    def describe(self) -> str:
        jobs = self.jobs()
        current = next((job for job in jobs if job.state == TRANSCRIBING), None)
        if current is None:
            return ""
        waiting = sum(1 for job in jobs if job.state == QUEUED)
        text = f"{current.name}, {round(current.progress * 100)} percent done."
        if waiting:
            noun = "recording" if waiting == 1 else "recordings"
            text += f" {waiting} more {noun} waiting."
        return text

    # -- runner lock ---------------------------------------------------------

    def holder(self) -> dict[str, Any] | None:
        data = read_json(self._runner, None)
        if not isinstance(data, dict):
            return None
        if self._clock() - _float(data.get("beat")) > _RUNNER_STALE_SECONDS:
            return None
        return data

    def try_acquire(self, app_name: str) -> bool:
        with self._editing():
            current = self.holder()
            if current and current.get("token") != self.token:
                return False
            write_json_atomic(
                self._runner,
                {"token": self.token, "app": app_name, "beat": self._clock()},
            )
            return True

    def is_holder(self) -> bool:
        current = self.holder()
        return bool(current and current.get("token") == self.token)

    def heartbeat(self, app_name: str) -> bool:
        return self.try_acquire(app_name)

    def release(self) -> None:
        with self._editing():
            current = read_json(self._runner, None)
            if isinstance(current, dict) and current.get("token") == self.token:
                self._runner.unlink(missing_ok=True)


__all__ = [
    "ACTIVE",
    "DONE",
    "FAILED",
    "FINISHED",
    "PROGRESS_KEY",
    "QUEUED",
    "SCHEMA_VERSION",
    "STATE_WORDS",
    "STOPPED",
    "TRANSCRIBING",
    "TranscriptionJob",
    "TranscriptionQueue",
]
