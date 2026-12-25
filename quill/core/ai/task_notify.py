"""What an AI task tells you when it ends or needs you while you are elsewhere (#2559).

Every QuillVille app has AI: Ask, the app's own AI features, and the agent,
document, project and app tasks (:mod:`quill.core.ai.ai_menu_layout`). A task
can take minutes, and the person often goes to another program meanwhile. This
module is the family's one answer to "what do we tell them"; the UI half that
spends the answer is :mod:`quill.ui.ai_task_notify`. It is shaped like
:mod:`quill.core.transcription_notify`, for the same reasons.

Rules, each a test:

* **Opt in.** :data:`SETTING` is ``off`` by default. ``needs_you`` tells only
  when a task is waiting for an answer or stopped; ``every_turn`` tells every
  finished turn too.
* **Only in the background.** In front, the window's own announcement already
  said it, so nothing is recorded and nothing pops up -- and outside the app
  nothing is ever *spoken* (code.md 5.3): the notification is the telling.
* **The record first, the toast on top.** A notice that passes the level is
  written to the family's Notifications list whatever happens to the toast, so
  Focus Assist, quiet hours or the app's toast switch never lose it.
* **Quiet hours hold back a finished turn, never a task that needs you.** A
  failed or stopped turn is "needs you": the person started it and it is
  blocked until they look.
* **No content.** The title is the outcome and the body only the task's or
  project's name. A question, a command or document text can hold paths and
  private words, and a toast shows on the lock screen.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from quill.core.quiet_hours import Kind

__all__ = [
    "DEFAULT_LEVEL",
    "EVENTS",
    "EVENT_FAILED",
    "EVENT_FINISHED",
    "EVENT_NEEDS_YOU",
    "LEVELS",
    "LEVEL_EVERY_TURN",
    "LEVEL_LABELS",
    "LEVEL_NEEDS_YOU",
    "LEVEL_OFF",
    "SETTING",
    "STORE_FILE",
    "TaskNotice",
    "load_level",
    "normalize_level",
    "notice",
    "quiet_kind",
    "request_name",
    "save_level",
    "should_record",
    "should_toast",
    "wants",
]

#: The one key every app reads: QUILL and QUILL Lite in their settings, every
#: other app in :data:`STORE_FILE` under its own name.
SETTING = "notify_ai_task"

LEVEL_OFF = "off"
LEVEL_NEEDS_YOU = "needs_you"
LEVEL_EVERY_TURN = "every_turn"
LEVELS: tuple[str, ...] = (LEVEL_OFF, LEVEL_NEEDS_YOU, LEVEL_EVERY_TURN)
DEFAULT_LEVEL = LEVEL_OFF

#: What every chooser in the family calls the three levels, never retyped.
LEVEL_LABELS: dict[str, str] = {
    LEVEL_OFF: "Off",
    LEVEL_NEEDS_YOU: "Only when a task needs me",
    LEVEL_EVERY_TURN: "Every finished turn",
}

EVENT_NEEDS_YOU = "needs_you"
EVENT_FINISHED = "finished"
EVENT_FAILED = "failed"
EVENTS: tuple[str, ...] = (EVENT_NEEDS_YOU, EVENT_FINISHED, EVENT_FAILED)

#: Where the apps without a settings field keep their level, one row per app.
STORE_FILE = "ai-task-notify.json"

_OUTCOMES = {
    EVENT_NEEDS_YOU: "needs you",
    EVENT_FINISHED: "finished",
    EVENT_FAILED: "stopped",
}


def normalize_level(value: object) -> str:
    """A stored level, or :data:`DEFAULT_LEVEL` for anything unknown."""
    text = str(value or "").strip().lower()
    return text if text in LEVELS else DEFAULT_LEVEL


@dataclass(frozen=True, slots=True)
class TaskNotice:
    """One notice: the outcome as the title, the task's name as the body."""

    title: str
    body: str
    event: str
    target: str = ""

    @property
    def failed(self) -> bool:
        return self.event == EVENT_FAILED

    @property
    def sentence(self) -> str:
        return f"{self.title}: {self.body}" if self.body else self.title


def notice(event: str, name: str, *, project: bool = False, target: str = "") -> TaskNotice:
    """``Project task needs you`` / ``proj``, or ``AI task finished`` / ``Ask``.

    *name* is the task's or project's name and nothing else; it is trimmed to
    one short line so that nothing longer can ride along in it.
    """
    if event not in EVENTS:
        raise ValueError(f"unknown AI task event {event!r}")
    subject = "Project task" if project else "AI task"
    body = " ".join(str(name or "").split())[:80]
    return TaskNotice(title=f"{subject} {_OUTCOMES[event]}", body=body, event=event, target=target)


def request_name(feature: str) -> str:
    """A one-shot request's name from its feature id: ``describe_image`` -> ``Describe image``."""
    words = " ".join(str(feature or "").replace("_", " ").replace("-", " ").split())
    return (words[:1].upper() + words[1:]) if words else "AI request"


def wants(event: str, level: str) -> bool:
    """Whether *level* asks to hear about *event* at all."""
    level = normalize_level(level)
    if level == LEVEL_OFF:
        return False
    if level == LEVEL_NEEDS_YOU:
        return event in (EVENT_NEEDS_YOU, EVENT_FAILED)
    return event in EVENTS


def quiet_kind(event: str) -> str:
    """A finished turn can be held back by quiet hours; needing you never is."""
    return Kind.AI_TASK_FINISHED if event == EVENT_FINISHED else Kind.AI_TASK_NEEDS_YOU


def should_record(event: str, *, level: str, in_front: bool) -> bool:
    """Whether a notice goes in the Notifications list. Not held back by anything else."""
    return not in_front and wants(event, level)


def should_toast(
    event: str,
    *,
    level: str,
    in_front: bool,
    toasts_on: bool,
    held_back: bool,
    accepts: bool,
) -> bool:
    """Whether a Windows notification is raised for *event*.

    *held_back* is quiet hours' answer for :func:`quiet_kind` -- ignored for an
    event that needs you, so a caller that asked the wrong question still
    cannot hide one. *accepts* is Focus Assist's answer: a toast raised under
    Do Not Disturb is never seen, so it is not raised (and its sound not played).
    """
    if not should_record(event, level=level, in_front=in_front):
        return False
    if not toasts_on or not accepts:
        return False
    return not (event == EVENT_FINISHED and held_back)


# -- the store for apps without a settings field ------------------------------- #


def _read(data_dir: Path) -> dict[str, object]:
    from quill.core.storage import read_json

    raw = read_json(data_dir / STORE_FILE, default={})
    return raw if isinstance(raw, dict) else {}


def load_level(data_dir: Path, app: str) -> str:
    """*app*'s level, from :data:`STORE_FILE`. Off when nothing is stored."""
    return normalize_level(_read(data_dir).get(str(app or "").strip()))


def save_level(data_dir: Path, app: str, level: str) -> None:
    """Store *app*'s level, leaving every other app's row as it was."""
    from quill.core.storage import write_json_atomic

    rows = _read(data_dir)
    rows[str(app or "").strip()] = normalize_level(level)
    write_json_atomic(data_dir / STORE_FILE, rows)
