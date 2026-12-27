"""The agent activity stream and the queue of what is waiting for you (#2576).

A long agent turn is many small events, and the question a person actually
has is one of four: is it working, waiting, done or failed? This module keeps
the two records that answer it, for the window in
:mod:`quill.ui.agent_activity_window`.

* :class:`ActivityStream` -- every turn of one task as an outline: the
  message, the plan's items, each action, each permission decision, each
  question, the files changed, the answer and the outcome. It renders as a
  **document with headings** (:meth:`ActivityStream.render_markdown`), one
  heading a turn and one a part, so heading keys move through it; and as rows
  (:meth:`ActivityStream.rows`), one sentence each, for a list.
* :class:`PendingQueue` -- every approval and question the task is waiting
  on. **The queue never reorders.** A request is appended and keeps its place
  for the life of the task; when it is answered its row changes its words and
  stays where it is, so nothing moves under the cursor of somebody reading
  the list (:meth:`PendingQueue.rows`).

Nothing here speaks. The task window says outcomes once
(:mod:`quill.core.ai.event_bridge`); these records are what a person reads
when they go looking.

**No content beyond the task's own.** An entry holds what the transcript
already shows -- a step's summary sentence, a question, a file's name -- and
nothing is written to disk from here; the window writes the document only when
asked to open it.

The outline and the pending-decisions queue come from the parked agent
workbench plan (point 2) and ``code.md`` 5.5.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from itertools import count

__all__ = [
    "ACTION",
    "ANSWER",
    "ANSWERED",
    "CHANGED_FILE",
    "DECISION",
    "KIND_HEADINGS",
    "KIND_WORDS",
    "MESSAGE",
    "NOTE",
    "NOTHING_WAITING",
    "OUTCOME",
    "PLAN_ITEM",
    "PROBLEM",
    "QUESTION",
    "WAITING",
    "WITHDRAWN",
    "ActivityStream",
    "PendingItem",
    "PendingQueue",
    "oldest_waiting_queue",
    "StreamEntry",
    "turn_status",
]

MESSAGE = "message"
PLAN_ITEM = "plan"
ACTION = "action"
DECISION = "decision"
QUESTION = "question"
CHANGED_FILE = "changed"
ANSWER = "answer"
OUTCOME = "outcome"
PROBLEM = "problem"
NOTE = "note"

#: What a row calls each kind, before its text.
KIND_WORDS: dict[str, str] = {
    MESSAGE: "You asked",
    PLAN_ITEM: "Plan",
    ACTION: "Action",
    DECISION: "Decision",
    QUESTION: "Question",
    CHANGED_FILE: "Changed",
    ANSWER: "Answer",
    OUTCOME: "Outcome",
    PROBLEM: "Problem",
    NOTE: "Note",
}

#: The heading each kind is gathered under in the document, in this order.
KIND_HEADINGS: tuple[tuple[str, str], ...] = (
    (MESSAGE, "What you asked"),
    (PLAN_ITEM, "Plan"),
    (ACTION, "Actions"),
    (DECISION, "Permission decisions"),
    (QUESTION, "Questions"),
    (PROBLEM, "Problems"),
    (NOTE, "Notes"),
    (CHANGED_FILE, "Changed files"),
    (ANSWER, "Answer"),
    (OUTCOME, "Outcome"),
)

WAITING = "waiting"
ANSWERED = "answered"
WITHDRAWN = "withdrawn"

#: Said once, through speech and braille, when Answer Waiting Request finds nothing.
NOTHING_WAITING = "Nothing is waiting for you."


def _one_line(text: str) -> str:
    return " ".join(str(text or "").split())


@dataclass(frozen=True, slots=True)
class StreamEntry:
    """One thing that happened in a turn."""

    turn: int
    kind: str
    text: str
    when: datetime

    @property
    def row(self) -> str:
        """The entry as one sentence for a list: "Turn 2. Action: Reading cli.py"."""
        return f"Turn {self.turn}. {KIND_WORDS.get(self.kind, 'Note')}: {_one_line(self.text)}"


@dataclass
class ActivityStream:
    """Every turn of one task, in the order things happened."""

    clock: Callable[[], datetime] = datetime.now
    entries: list[StreamEntry] = field(default_factory=list)
    turn: int = 0

    def begin_turn(self, instruction: str) -> None:
        """A new turn starts with what the person asked."""
        self.turn += 1
        self.add(MESSAGE, instruction)

    def add(self, kind: str, text: str) -> StreamEntry | None:
        """Record one entry in the current turn. Blank text records nothing."""
        if not _one_line(text):
            return None
        if not self.turn:
            self.turn = 1  # an entry before any instruction still has a turn
        entry = StreamEntry(
            self.turn, kind if kind in KIND_WORDS else NOTE, text.strip(), self.clock()
        )
        self.entries.append(entry)
        return entry

    def add_plan(self, steps: list[str]) -> None:
        for number, step in enumerate(steps, 1):
            self.add(PLAN_ITEM, f"{number}. {step}")

    # -- reading ------------------------------------------------------------------ #

    def rows(self) -> list[str]:
        """One sentence an entry, oldest first; rows are only ever appended."""
        return [entry.row for entry in self.entries]

    def latest_index(self, kind: str) -> int:
        """Where the newest entry of *kind* is in :meth:`rows`, or -1."""
        for index in range(len(self.entries) - 1, -1, -1):
            if self.entries[index].kind == kind:
                return index
        return -1

    def latest(self, kind: str) -> StreamEntry | None:
        index = self.latest_index(kind)
        return self.entries[index] if index >= 0 else None

    def turn_entries(self, turn: int) -> list[StreamEntry]:
        return [entry for entry in self.entries if entry.turn == turn]

    def render_markdown(self, title: str) -> str:
        """The stream as a document: a heading a turn, and one for each part of it."""
        lines = [f"# {title}", ""]
        if not self.entries:
            lines.append("Nothing has happened in this task yet.")
            return "\n".join(lines) + "\n"
        for turn in range(1, self.turn + 1):
            entries = self.turn_entries(turn)
            if not entries:
                continue
            started = entries[0].when
            lines += [f"## Turn {turn}", "", f"Started at {started:%H:%M}.", ""]
            for kind, heading in KIND_HEADINGS:
                of_kind = [entry for entry in entries if entry.kind == kind]
                if not of_kind:
                    continue
                lines += [f"### {heading}", ""]
                if kind in (MESSAGE, ANSWER, OUTCOME):
                    for entry in of_kind:
                        lines += [entry.text, ""]
                else:
                    lines += [f"- {_one_line(entry.text)}" for entry in of_kind]
                    lines.append("")
        return "\n".join(lines).rstrip() + "\n"


_REQUEST_SEQUENCE = count()


@dataclass
class PendingItem:
    """One approval or question the task is waiting on."""

    id: int
    sentence: str
    state: str = WAITING
    outcome: str = ""
    # Across live queues, independent of per-task row IDs and wall clock changes.
    sequence: int = field(default_factory=lambda: next(_REQUEST_SEQUENCE), compare=False)

    @property
    def waiting(self) -> bool:
        return self.state == WAITING

    @property
    def row(self) -> str:
        """The request as a sentence; an answered one keeps its place and says so."""
        if self.state == WAITING:
            return f"Waiting for you: {self.sentence}"
        word = "Answered" if self.state == ANSWERED else "No longer waiting"
        tail = f" {self.outcome}" if self.outcome else ""
        return f"{word}: {self.sentence}{tail}"


class PendingQueue:
    """The requests of one task, in the order they were asked. Never reordered."""

    def __init__(self) -> None:
        self._items: list[PendingItem] = []
        self._next = 1

    def add(self, sentence: str) -> PendingItem:
        """A new request joins the end of the queue."""
        item = PendingItem(self._next, _one_line(sentence) or "The task has a question for you.")
        self._next += 1
        self._items.append(item)
        return item

    def resolve(
        self, item: PendingItem | None, outcome: str = "", *, withdrawn: bool = False
    ) -> None:
        """Mark *item* answered (or withdrawn by Stop) where it stands."""
        if item is None or not item.waiting:
            return
        item.state = WITHDRAWN if withdrawn else ANSWERED
        item.outcome = _one_line(outcome)

    def withdraw_all(self) -> None:
        """Stop: nothing is waiting any more; every row stays where it was."""
        for item in self._items:
            self.resolve(item, withdrawn=True)

    def items(self) -> list[PendingItem]:
        return list(self._items)

    def rows(self) -> list[str]:
        return [item.row for item in self._items]

    def waiting(self) -> list[PendingItem]:
        """What is still waiting, in queue order."""
        return [item for item in self._items if item.waiting]

    def first_waiting_index(self) -> int:
        """The row of the oldest request still waiting, or -1."""
        for index, item in enumerate(self._items):
            if item.waiting:
                return index
        return -1

    def __len__(self) -> int:
        return len(self._items)


def oldest_waiting_queue(queues: list[PendingQueue]) -> PendingQueue | None:
    """Find the oldest current real request, never opening or answering it.

    A reopened deferred broker request keeps its original queue item. The
    order is process-local and monotonic, not a persisted grant or clock time.
    """
    candidates = [(items[0].sequence, queue) for queue in queues if (items := queue.waiting())]
    return min(candidates, key=lambda candidate: candidate[0])[1] if candidates else None


# -- where the turn stands, in one sentence ------------------------------------- #


def _elapsed_words(seconds: float) -> str:
    seconds = int(max(0, seconds))
    if seconds < 60:
        return f"{seconds} seconds" if seconds != 1 else "1 second"
    minutes, rest = divmod(seconds, 60)
    words = f"{minutes} minutes" if minutes != 1 else "1 minute"
    if rest and minutes < 10:
        words += f" {rest} seconds" if rest != 1 else " 1 second"
    return words


def turn_status(
    stream: ActivityStream,
    pending: PendingQueue,
    *,
    running: bool,
    held: bool = False,
    elapsed: float | None = None,
    extra: tuple[str, ...] = (),
) -> str:
    """One sentence group on whether the task is working, waiting, done or failed.

    Built only from facts that exist: a fact that is not known is left out,
    never guessed. *elapsed* is seconds since the turn started, when the
    window timed it; *extra* is further whole sentences (the plan step, the
    usage line) the caller knows to be true.
    """
    waiting = pending.waiting()
    if not stream.turn:
        return "No task has been started in this window."
    parts: list[str] = []
    if waiting:
        count = len(waiting)
        lead = "1 request is" if count == 1 else f"{count} requests are"
        parts.append(f"Waiting for you. {lead} waiting. First: {waiting[0].sentence}")
    elif running:
        lead = f"Working on turn {stream.turn}"
        if elapsed is not None:
            lead += f", for {_elapsed_words(elapsed)}"
        parts.append(lead + ".")
        last = stream.latest(ACTION)
        if last is not None and last.turn == stream.turn:
            parts.append(f"Last step: {_one_line(last.text).rstrip('.')}.")
    elif held:
        parts.append(f"Paused on turn {stream.turn}, at your AI's usage limit. Resume or Stop.")
    else:
        outcome = stream.latest(OUTCOME)
        problem = stream.latest(PROBLEM)
        if outcome is not None and outcome.turn == stream.turn:
            parts.append(f"Turn {stream.turn} has ended. {_one_line(outcome.text)}")
        elif problem is not None and problem.turn == stream.turn:
            parts.append(f"Turn {stream.turn} stopped. {_one_line(problem.text)}")
        else:
            parts.append(f"Turn {stream.turn} has ended.")
    parts.extend(sentence for sentence in extra if sentence)
    return " ".join(part if part.endswith((".", "?", "!")) else part + "." for part in parts)
