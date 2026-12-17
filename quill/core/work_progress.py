"""One progress model for the family's long background work (transcription plan 6, R-STATUS).

Every long job a QuillVille app runs in the background -- a recording being
transcribed, a speech model coming down -- is described here the same way, so
one window (the Progress window, :mod:`quill.ui.work_progress_window`), one
status-bar cell and one command (Say Progress) can show and say all of it.

Three things live here, all wx-free:

* :class:`WorkProgress`, the live facts about one job: its step, percent,
  audio heard or bytes fetched, speed, time left, engine and model, output,
  warnings and the failure reason. It is a plain mapping on disk, so the
  runner writes it into the durable queue and **every app reads the same live
  state** (a job QUILL runs is seen by Cast's status bar).
* :class:`WorkItem`, one row of the window: the job's kind, title and state,
  with its :class:`WorkProgress`.
* The sentences: :func:`item_sentence` ("Transcribing Episode 212, 42%, 6 min
  left"), :func:`summary` (the status cell), :func:`spoken_summary` (Say
  Progress) and :func:`detail_lines` (the window's detail box). Time is words,
  never a clock face, because "6 min left" is what a person says and "0:06:00"
  is what a reader spells out digit by digit.

Facts nobody has produced yet -- speakers, before diarization exists -- are
``0`` or empty and render as nothing: a line reading "Speakers: 0" would be a
claim, not an absence.

The model is generic on purpose. Cast downloads, Converter jobs and exports
can join later with a new ``kind`` and their own step words; nothing here
knows more about transcription than its step names.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass, field, fields
from typing import Any

__all__ = [
    "DONE",
    "FAILED",
    "FINISHED",
    "HISTORY_LIMIT",
    "KIND_MODEL_DOWNLOAD",
    "KIND_TRANSCRIPTION",
    "QUEUED",
    "RUNNING",
    "STATE_WORDS",
    "STEPS",
    "STOPPED",
    "ProgressThrottle",
    "WorkItem",
    "WorkProgress",
    "detail_lines",
    "duration_words",
    "estimate_remaining",
    "gauge_name",
    "item_sentence",
    "ordered",
    "spoken_summary",
    "summary",
]

KIND_TRANSCRIPTION = "transcription"
KIND_MODEL_DOWNLOAD = "model_download"

QUEUED = "queued"
RUNNING = "running"
DONE = "done"
FAILED = "failed"
STOPPED = "stopped"
FINISHED = frozenset({DONE, FAILED, STOPPED})

STATE_WORDS = {
    QUEUED: "Queued",
    RUNNING: "Running",
    DONE: "Done",
    FAILED: "Failed",
    STOPPED: "Stopped",
}

#: Finished jobs the window keeps listing (plan 6: "up to the last 50").
HISTORY_LIMIT = 50

#: Each kind's steps, in order, and the words for each. The first word is what
#: the detail box says ("Step: Finding speech"); the second is the verb the
#: one-line sentence starts with ("Finding speech in Episode 212").
STEPS: dict[str, dict[str, tuple[str, str]]] = {
    KIND_TRANSCRIPTION: {
        "queued": ("Waiting its turn", "Transcribing"),
        "decoding": ("Decoding the recording", "Decoding"),
        "finding_speech": ("Finding speech", "Finding speech in"),
        "transcribing": ("Transcribing", "Transcribing"),
        "finding_speakers": ("Finding speakers", "Finding speakers in"),
        "formatting": ("Formatting the transcript", "Formatting"),
        "saving": ("Saving the transcript", "Saving the transcript of"),
    },
    KIND_MODEL_DOWNLOAD: {
        "queued": ("Waiting its turn", "Downloading"),
        "downloading": ("Downloading", "Downloading"),
        "verifying": ("Checking the download", "Checking"),
        "installing": ("Installing", "Installing"),
    },
}

#: How each kind names itself in a count and after it ends.
_KIND_WORDS: dict[str, tuple[str, str, str, str]] = {
    # singular, plural, done verb, failed verb
    KIND_TRANSCRIPTION: ("transcription", "transcriptions", "Transcribed", "transcribe"),
    KIND_MODEL_DOWNLOAD: ("download", "downloads", "Downloaded", "download"),
}


def _float(value: Any) -> float:
    try:
        result = float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0
    return result if result == result and result not in (float("inf"), float("-inf")) else 0.0


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


@dataclass(slots=True)
class WorkProgress:
    """The live facts about one job. Every field is optional; empty says nothing."""

    step: str = ""
    #: 0 to 100, or ``None`` while nobody knows (a length that could not be read).
    percent: float | None = None
    heard_seconds: float = 0.0
    total_seconds: float = 0.0
    phrases: int = 0
    speakers: int = 0
    #: Times real time for a transcription ("4.2 times real time").
    speed: float = 0.0
    elapsed_seconds: float = 0.0
    #: ``None`` while there is no honest estimate.
    remaining_seconds: float | None = None
    engine: str = ""
    model: str = ""
    language: str = ""
    output_path: str = ""
    output_format: str = ""
    warnings: list[str] = field(default_factory=list)
    failure: str = ""
    #: What to try after a failure, in plain words.
    advice: str = ""
    # A download's own facts.
    bytes_done: int = 0
    bytes_total: int = 0
    bytes_per_second: float = 0.0
    file_name: str = ""
    file_index: int = 0
    file_count: int = 0
    #: When the runner last wrote, so a reader can tell live from abandoned.
    updated_at: float = 0.0

    @classmethod
    def from_mapping(cls, value: Any) -> WorkProgress:
        """Read what a runner wrote, keeping what it understands and no more."""
        if not isinstance(value, dict):
            return cls()
        known = {item.name for item in fields(cls)}
        made = cls()
        for key, raw in value.items():
            if key not in known:
                continue
            if key == "percent":
                made.percent = None if raw is None else max(0.0, min(100.0, _float(raw)))
            elif key == "remaining_seconds":
                made.remaining_seconds = None if raw is None else max(0.0, _float(raw))
            elif key == "warnings":
                made.warnings = (
                    [str(item) for item in raw or () if str(item).strip()]
                    if isinstance(raw, list)
                    else []
                )
            elif key in {
                "phrases",
                "speakers",
                "bytes_done",
                "bytes_total",
                "file_index",
                "file_count",
            }:
                setattr(made, key, max(0, _int(raw)))
            elif key in {
                "heard_seconds",
                "total_seconds",
                "speed",
                "elapsed_seconds",
                "bytes_per_second",
                "updated_at",
            }:
                setattr(made, key, max(0.0, _float(raw)))
            else:
                setattr(made, key, str(raw or ""))
        return made

    def to_mapping(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class WorkItem:
    """One row of the Progress window: a job of any kind, as every app sees it."""

    id: str
    kind: str
    title: str
    state: str = QUEUED
    progress: WorkProgress = field(default_factory=WorkProgress)
    message: str = ""
    created_at: float = 0.0
    started_at: float = 0.0
    finished_at: float = 0.0
    #: Which app is running or ran it ("QUILL Lite").
    app: str = ""
    #: The thing worked on: a recording, or a model's folder.
    source_path: str = ""
    #: The process running it, where the source records one (0 when unknown).
    pid: int = 0
    pause: str = ""
    can_pause: bool = True
    can_stop: bool = True
    can_retry: bool = True

    @property
    def state_words(self) -> str:
        if self.state == RUNNING and self.pause:
            return self.pause.capitalize()
        return STATE_WORDS.get(self.state, self.state.capitalize())

    @property
    def kind_word(self) -> str:
        return _KIND_WORDS.get(self.kind, (self.kind.replace("_", " "),) * 4)[0]

    @property
    def active(self) -> bool:
        return self.state in {QUEUED, RUNNING}

    def step_words(self) -> str:
        step = self.progress.step
        words = STEPS.get(self.kind, {}).get(step)
        if words is not None:
            return words[0]
        return step.replace("_", " ").capitalize()


# -- time ---------------------------------------------------------------------


def duration_words(seconds: float, *, short: bool = False) -> str:
    """``"6 minutes"`` / ``"6 min"``; ``"1 hour 5 minutes"`` / ``"1 hr 5 min"``.

    Whole minutes past a minute, whole seconds below one; never a clock face.
    """
    seconds = max(0.0, seconds)
    if seconds < 60:
        whole = max(1, round(seconds))
        if short:
            return f"{whole} sec"
        return f"{whole} second{'s' if whole != 1 else ''}"
    minutes = round(seconds / 60)
    hours, minutes = divmod(minutes, 60)
    parts = []
    if hours:
        parts.append(f"{hours} hr" if short else f"{hours} hour{'s' if hours != 1 else ''}")
    if minutes or not hours:
        parts.append(
            f"{minutes} min" if short else f"{minutes} minute{'s' if minutes != 1 else ''}"
        )
    return " ".join(parts)


def estimate_remaining(percent: float | None, elapsed_seconds: float) -> float | None:
    """Time left from the share done so far, or ``None`` when a guess would mislead.

    Nothing under 2 percent or 5 seconds in: the first moments of a job are
    model loading and decoding, and an estimate from them swings wildly.
    """
    if percent is None or percent < 2 or percent >= 100 or elapsed_seconds < 5:
        return None
    return elapsed_seconds * (100.0 - percent) / percent


def _percent_text(percent: float | None, *, short: bool) -> str:
    if percent is None:
        return ""
    whole = int(percent)
    return f"{whole}%" if short else f"{whole} percent"


def _megabytes(count: int) -> str:
    if count >= 1_000_000_000:
        return f"{count / 1_000_000_000:.1f} GB"
    return f"{max(0, round(count / 1_000_000)):,} MB"


# -- sentences ----------------------------------------------------------------


def _verb(item: WorkItem) -> str:
    words = STEPS.get(item.kind, {}).get(item.progress.step)
    if words is not None:
        return words[1]
    first = next(iter(STEPS.get(item.kind, {}).values()), ("", "Working on"))
    return first[1]


def item_sentence(item: WorkItem, *, short: bool = True) -> str:
    """One job in one line.

    *short* is the status cell's wording ("Transcribing Episode 212, 42%, 6
    minutes left"); the long form is what Say Progress speaks ("Transcribing
    Episode 212, 42 percent, about 6 minutes left"). Both use whole words for
    time -- "min" and "hr" are read letter by letter by some voices.
    """
    done_verb, failed_verb = _KIND_WORDS.get(item.kind, ("", "", "Finished", "finish"))[2:]
    if item.state == QUEUED:
        return f"{item.title} queued"
    if item.state == DONE:
        return f"{done_verb} {item.title}"
    if item.state == FAILED:
        reason = item.progress.failure or item.message
        return f"Could not {failed_verb} {item.title}" + (f": {reason}" if reason else "")
    if item.state == STOPPED:
        return f"Stopped {item.title}"
    if item.pause:
        return f"{item.state_words} {item.title}"
    parts = [f"{_verb(item)} {item.title}"]
    percent = _percent_text(item.progress.percent, short=short)
    if percent:
        parts.append(percent)
    left = item.progress.remaining_seconds
    if left is not None:
        parts.append(
            f"{duration_words(left)} left" if short else f"about {duration_words(left)} left"
        )
    return ", ".join(parts)


def _queued_phrase(items: Sequence[WorkItem]) -> str:
    waiting = [item for item in items if item.state == QUEUED]
    if not waiting:
        return ""
    kinds = {item.kind for item in waiting}
    if len(kinds) > 1:
        return f"{len(waiting)} queued"
    singular, plural = _KIND_WORDS.get(waiting[0].kind, ("job", "jobs", "", ""))[:2]
    return f"{len(waiting)} {singular if len(waiting) == 1 else plural} queued"


def summary(items: Iterable[WorkItem], *, short: bool = True) -> str:
    """Everything running and how much waits: the status cell, ``""`` when idle.

    "Downloading Parakeet Ultra, 61%, 2 min left; 1 transcription queued".
    """
    listed = list(items)
    running = [item_sentence(item, short=short) for item in listed if item.state == RUNNING]
    queued = _queued_phrase(listed)
    if queued:
        running.append(queued)
    return "; ".join(running)


def spoken_summary(items: Iterable[WorkItem]) -> str:
    """Say Progress: the cell's sentence in full words, or that nothing runs."""
    text = summary(items, short=False)
    if not text:
        return "Nothing is running in the background."
    return text[0].upper() + text[1:] + "."


def gauge_name(item: WorkItem | None) -> str:
    """The progress gauge's accessible name, with its percentage in it."""
    if item is None:
        return "Progress: nothing selected"
    if item.state == DONE:
        return "Progress: 100 percent, done"
    if item.progress.percent is None:
        return f"Progress: {item.state_words.lower()}"
    return f"Progress: {int(item.progress.percent)} percent"


def detail_lines(item: WorkItem) -> list[str]:
    """The full story of one job, a line a fact, for the read-only detail box."""
    progress = item.progress
    lines = [item.title, f"Kind: {item.kind_word.capitalize()}", f"State: {item.state_words}"]
    if item.state == RUNNING and progress.step:
        lines.append(f"Step: {item.step_words()}")
    if progress.percent is not None and item.state in {RUNNING, DONE}:
        lines.append(f"Done: {_percent_text(progress.percent, short=False)}")
    if progress.total_seconds > 0:
        lines.append(
            f"Heard: {duration_words(progress.heard_seconds)} of "
            f"{duration_words(progress.total_seconds)}"
        )
    elif progress.heard_seconds > 0:
        lines.append(f"Heard: {duration_words(progress.heard_seconds)}")
    if progress.phrases:
        lines.append(f"Phrases: {progress.phrases:,}")
    if progress.speakers:
        lines.append(f"Speakers found: {progress.speakers}")
    if progress.bytes_total:
        lines.append(
            f"Downloaded: {_megabytes(progress.bytes_done)} of {_megabytes(progress.bytes_total)}"
        )
    if progress.file_count > 1 and progress.file_index:
        name = f"{progress.file_name}, " if progress.file_name else ""
        lines.append(f"File: {name}{progress.file_index} of {progress.file_count} files")
    elif progress.file_name:
        lines.append(f"File: {progress.file_name}")
    if progress.speed > 0:
        lines.append(f"Speed: {progress.speed:.1f} times real time")
    if progress.bytes_per_second > 0:
        lines.append(f"Speed: {_megabytes(int(progress.bytes_per_second))} a second")
    if progress.elapsed_seconds > 0:
        lines.append(f"Elapsed: {duration_words(progress.elapsed_seconds)}")
    if item.state == RUNNING and not item.pause and progress.remaining_seconds is not None:
        lines.append(f"Time left: about {duration_words(progress.remaining_seconds)}")
    if progress.engine:
        lines.append(f"Engine: {progress.engine}")
    if progress.model:
        lines.append(f"Model: {progress.model}")
    if progress.language:
        lines.append(f"Language: {progress.language}")
    if item.app:
        lines.append(f"Run by: {item.app}")
    if item.source_path:
        lines.append(f"Source: {item.source_path}")
    if progress.output_path:
        kind = f" ({progress.output_format})" if progress.output_format else ""
        lines.append(f"Output: {progress.output_path}{kind}")
    lines.extend(f"Warning: {warning}" for warning in progress.warnings)
    if item.state == FAILED:
        reason = progress.failure or item.message
        if reason:
            lines.append(f"Why it failed: {reason}")
        if progress.advice:
            lines.append(f"What to try: {progress.advice}")
    elif item.message and item.message not in {"Done", "Stopped"}:
        lines.append(f"Message: {item.message}")
    return lines


def ordered(items: Iterable[WorkItem], *, history: int = HISTORY_LIMIT) -> list[WorkItem]:
    """Running first, then queued in turn order, then the newest finished few."""
    listed = list(items)
    running = sorted((item for item in listed if item.state == RUNNING), key=lambda i: i.started_at)
    queued = sorted((item for item in listed if item.state == QUEUED), key=lambda i: i.created_at)
    finished = sorted(
        (item for item in listed if item.state in FINISHED),
        key=lambda i: i.finished_at or i.created_at,
        reverse=True,
    )[: max(0, history)]
    return [*running, *queued, *finished]


class ProgressThrottle:
    """When a runner should write: on every step change, else about every 2 s.

    The queue file is shared by every app on the computer and written
    atomically, so writing on every percent would be a file write per second of
    audio for nothing -- the readers refresh about once a second anyway.
    """

    def __init__(
        self, interval: float = 2.0, *, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.interval = interval
        self._clock = clock
        self._step: str | None = None
        self._last = float("-inf")

    def due(self, step: str) -> bool:
        now = self._clock()
        if step != self._step or now - self._last >= self.interval:
            self._step = step
            self._last = now
            return True
        return False
