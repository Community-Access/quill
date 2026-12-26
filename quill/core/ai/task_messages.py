"""Messages typed while a task runs: the queue, steering, and their words (#2549).

A message typed while an agent task is working has two honest destinations,
and the person picks one by key:

- **Send** queues it. The queue is the window's, not the engine's, so every
  waiting message is a row the person can read, edit, delete or send now. The
  engine asks for the next one only when its turn ends (:meth:`QueuedMessages.take_next`
  is each session's ``follow_up_source``), so a message is never sent early and
  never lost: one the engine did not take is still in the list.
- **Steer** adds it to the turn that is running, without stopping it. A steered
  note is read at the engine's next step boundary -- a step that is already
  running is never interrupted -- and it is told back as *taken in*, or it is
  *returned* when the turn ended first. Steering is a separate channel from
  approvals: a steered note never answers or approves anything pending.

**What a session offers (duck-typed, both optional).** ``follow_up_source``, a
``() -> str | None`` the session calls when its turn ends and its own queue is
empty; and ``steer(text) -> bool`` with ``steer_listener``, a
``(outcome, text) -> None`` called with :data:`STEER_TAKEN` or
:data:`STEER_RETURNED`. An engine with no ``steer`` cannot be steered, and the
window queues the message instead and says so once (:func:`can_steer`).

**Spoken (GATE-13): outcomes only, never the typing.** "Queued.", "Steering.",
"Steering taken in." and a message that came back. The message itself is echoed
at most once, in the transcript row, short and with code blocks left out
(:func:`echo`). Tier: worth knowing; each fires once per message.

Idea informed by Kelly Ford's The Chat Place ("Steering a running turn", MIT)
and OpenCode's steer and queue keys (MIT). Re-implemented; no code copied.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

__all__ = [
    "ALREADY_SENT",
    "CANNOT_STEER",
    "NOTHING_QUEUED",
    "NOTHING_TO_SEND",
    "NOT_RUNNING",
    "NOT_RUNNING_WITH",
    "QUEUED",
    "QUEUE_EMPTIED",
    "SENT_QUEUED",
    "STEERING",
    "STEER_RETURNED",
    "STEER_TAKEN",
    "STEER_TAKEN_SAID",
    "QueuedMessage",
    "QueuedMessages",
    "attach",
    "can_steer",
    "deleted",
    "echo",
    "edited",
    "goes_next",
    "left_waiting",
    "queued_row",
    "returned",
    "steer",
    "steering_row",
]

#: The two outcomes a session reports to its ``steer_listener``.
STEER_TAKEN = "taken"
STEER_RETURNED = "returned"

# -- what is spoken (and brailled): outcomes only ------------------------------- #
QUEUED = "Queued."
STEERING = "Steering. Your note is read after this step."
STEER_TAKEN_SAID = "Steering taken in."
SENT_QUEUED = "Sent your queued message."
NOTHING_QUEUED = "No messages are queued."
ALREADY_SENT = "That message has already been sent."
NOTHING_TO_SEND = "Type the message first."
NOT_RUNNING = "No task is running to steer. Press Enter to send this as a new instruction."
#: :data:`NOT_RUNNING` with the send key in use (#2549): Enter, or Control+Enter.
NOT_RUNNING_WITH = "No task is running to steer. Press {key} to send this as a new instruction."
QUEUE_EMPTIED = "No messages are queued now."
#: Said once a window, the first time a message could not be steered.
CANNOT_STEER = (
    "This AI cannot be steered while it works. Your message is queued instead, "
    "and goes out when this turn ends."
)

_ECHO_LIMIT = 80
_FENCE = re.compile(r"```.*?(```|\Z)", re.DOTALL)


def echo(text: str, limit: int = _ECHO_LIMIT) -> str:
    """*text* as it is echoed once: one line, short, code blocks left out."""
    plain = _FENCE.sub(" (code left out) ", text)
    plain = " ".join(plain.split())
    if len(plain) <= limit:
        return plain
    cut = plain[:limit].rsplit(" ", 1)[0] or plain[:limit]
    return cut.rstrip(" ,;:.") + "..."


def queued_row(text: str) -> str:
    """The transcript's record of a queued message."""
    return f"Queued: {echo(text)}"


def steering_row(text: str) -> str:
    """The transcript's record of a steer on its way."""
    return (
        f"Steering, waiting for the agent: {echo(text)} The step that is running is "
        "not interrupted; your note is read when it ends."
    )


def returned(in_field: bool) -> str:
    """A steer the turn ended before reading: where the message is now."""
    where = "It is back in the instruction field." if in_field else "It is queued instead."
    return f"The turn ended before your steering was read. {where}"


def goes_next() -> str:
    return "This message goes next, when this turn ends."


def deleted(remaining: int) -> str:
    if remaining == 0:
        return f"Deleted. {QUEUE_EMPTIED}"
    return f"Deleted. {_count(remaining)} still queued."


def edited() -> str:
    return "Queued message changed."


def left_waiting(count: int) -> str:
    """Said when a turn ended without taking what was queued."""
    verb = "was" if count == 1 else "were"
    return f"{_count(count)} {verb} not sent, and still queued."


def _count(count: int) -> str:
    return "1 message" if count == 1 else f"{count} messages"


@dataclass(frozen=True, slots=True)
class QueuedMessage:
    """One waiting message; ``ident`` survives edits and reordering."""

    ident: int
    text: str


class QueuedMessages:
    """The messages waiting for the running turn to end. Thread-safe.

    The window adds, edits and deletes on the UI thread; the engine's worker
    calls :meth:`take_next` when its turn ends. ``on_taken`` is called, on the
    taking thread, with each message an engine took, so the window can say
    "Sent your queued message" (it marshals to the UI thread itself).
    """

    def __init__(self, on_taken: Callable[[str], None] | None = None) -> None:
        self._lock = threading.Lock()
        self._items: list[QueuedMessage] = []
        self._next_ident = 1
        self._closed = False
        self.on_taken = on_taken

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)

    def items(self) -> list[QueuedMessage]:
        with self._lock:
            return list(self._items)

    def rows(self) -> list[str]:
        """Each waiting message as one sentence, in the order they will go."""
        items = self.items()
        total = len(items)
        return [
            f"{'Next' if n == 1 else 'Then'}, {n} of {total}: {echo(item.text, 200)}"
            for n, item in enumerate(items, 1)
        ]

    def add(self, text: str, *, first: bool = False) -> QueuedMessage | None:
        clean = text.strip()
        if not clean:
            return None
        with self._lock:
            item = QueuedMessage(self._next_ident, clean)
            self._next_ident += 1
            if first:
                self._items.insert(0, item)
            else:
                self._items.append(item)
            return item

    def edit(self, ident: int, text: str) -> bool:
        """Change a waiting message; False when it has gone, or the text is empty."""
        clean = text.strip()
        if not clean:
            return False
        with self._lock:
            for index, item in enumerate(self._items):
                if item.ident == ident:
                    self._items[index] = QueuedMessage(ident, clean)
                    return True
        return False

    def delete(self, ident: int) -> QueuedMessage | None:
        """Remove a waiting message, and hand it back; None when it has gone."""
        with self._lock:
            for index, item in enumerate(self._items):
                if item.ident == ident:
                    return self._items.pop(index)
        return None

    def move_first(self, ident: int) -> bool:
        with self._lock:
            for index, item in enumerate(self._items):
                if item.ident == ident:
                    self._items.insert(0, self._items.pop(index))
                    return True
        return False

    def hold(self) -> None:
        """Stop handing messages out (Stop was pressed): what waits, stays."""
        with self._lock:
            self._closed = True

    def release(self) -> None:
        with self._lock:
            self._closed = False

    def take_next(self) -> str | None:
        """The next message for the engine, removed from the queue; None when empty."""
        with self._lock:
            if self._closed or not self._items:
                return None
            item = self._items.pop(0)
        listener = self.on_taken
        if listener is not None:
            listener(item.text)
        return item.text


def attach(
    session: Any,
    queue: QueuedMessages,
    listener: Callable[[str, str], None],
    *,
    feed: bool = True,
) -> None:
    """Give *session* the window's queue and steering listener, where it takes them.

    A session that has neither attribute is left alone: its turn simply ends,
    and the window starts the next queued message itself. ``feed=False`` does
    the same on purpose, for a window where each queued message is its own turn.
    """
    if feed and hasattr(session, "follow_up_source"):
        session.follow_up_source = queue.take_next
    if hasattr(session, "steer_listener"):
        session.steer_listener = listener


def can_steer(session: Any) -> bool:
    """True when *session* can take a note into its running turn."""
    return callable(getattr(session, "steer", None))


def steer(session: Any, text: str) -> bool:
    """Steer *session* with *text*; False when it cannot take it now."""
    if not can_steer(session):
        return False
    try:
        return bool(session.steer(text))
    except Exception:  # noqa: BLE001 - a steer that fails is a message kept, not a crash
        return False
