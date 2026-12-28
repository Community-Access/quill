"""Taking back an expansion that fired when you did not want it.

Inside QUILL's editor, pressing Backspace immediately after an expansion undoes
it, because the editor owns the text and can simply put it back. System-wide
there is no document to read -- so the same promise is kept by remembering what
was just typed and, if the next keystroke is Backspace, typing the reverse.

**No time limit** (Inkwell 1.0.0). It used to close after five seconds, which
is not long enough for somebody who first has their screen reader read the
line back to check what expanded. What keeps it safe is not a clock but the
next keystroke: the undo stays armed only until the user does anything else --
types a key, moves the caret, changes focus, or expands something new. A
screen reader's reading keys (Insert+Up Arrow) are not "anything else"; that
is decided in :mod:`quill.core.expansion.keystrokes`.

**Once, and in order.** From the Backspace that takes it until the undo has
been typed, the undo is *in flight*. A further Backspace then is an ordinary
Backspace: it neither re-arms nor undoes again, and the caller holds it back
(:meth:`UndoTracker.hold_backspace`) and presses it after the undo, so it
lands on the restored text rather than in the middle of the retyping.

**An expansion overtaken by typing is not armed.** The expansion is typed on a
worker thread, after the trigger key. A key the user presses while that is
happening means the moment has passed, so :meth:`UndoTracker.expecting` at the
match and :meth:`UndoTracker.interrupt` on every real key decide whether the
later :meth:`UndoTracker.record` arms anything.

Pure and wx-free -- the caller performs the keystrokes. Thread-safe: the hook
thread and the worker thread both use it.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass


@dataclass(slots=True)
class UndoPlan:
    """What to send to put the abbreviation back."""

    #: Characters to erase: the expansion, plus its trailing space if it added
    #: one. The Backspace that asked for the undo is swallowed, so this is the
    #: whole count. The trigger character is not included -- it was the user's
    #: own keystroke and is typed back with the abbreviation.
    backspaces: int
    #: The text to type in its place -- the abbreviation as they typed it.
    text: str
    #: The window it expanded in: the undo is typed there or not at all (FUX-07).
    window_handle: int = 0
    #: The focused control in that window (0 when Windows could not say): a
    #: refused undo presses the user's Backspace back only there.
    focus_handle: int = 0


@dataclass(slots=True)
class PendingExpansion:
    """The one expansion that could still be taken back."""

    abbreviation: str
    expanded_text: str
    trailing_space: bool
    window_handle: int
    #: The focused control inside that window, when Windows can say (0 if not).
    focus_handle: int = 0

    def plan(self) -> UndoPlan:
        return UndoPlan(
            backspaces=len(self.expanded_text) + (1 if self.trailing_space else 0),
            text=self.abbreviation,
            window_handle=self.window_handle,
            focus_handle=self.focus_handle,
        )


def still_in_place(plan: UndoPlan, *, window_handle: int, focus_handle: int) -> bool:
    """Whether the window and control in front now are still *plan*'s.

    Asked before a refused undo gives the user's Backspace back: it is pressed
    where it was pressed, or nowhere. A handle that cannot be read (0) does not
    block, the same rule :meth:`UndoTracker.take_undo` uses.
    """
    return not _differs(window_handle, plan.window_handle) and not _differs(
        focus_handle, plan.focus_handle
    )


def _differs(now: int, then: int) -> bool:
    """Two handles that are both known and not the same. An unknown one (0)
    never blocks the undo: the platform layer failing to read it must not
    cost the user their undo."""
    return bool(now and then and now != then)


class UndoTracker:
    """Remembers the last expansion for as long as it is safely undoable."""

    __slots__ = ("_held", "_in_flight", "_interrupted", "_lock", "_pending")

    def __init__(self) -> None:
        self._pending: PendingExpansion | None = None
        self._interrupted = False
        self._in_flight = False
        self._held = 0
        self._lock = threading.Lock()

    def expecting(self) -> None:
        """An expansion has just been queued; nothing has been typed since."""
        with self._lock:
            self._pending = None
            self._interrupted = False

    def interrupt(self) -> None:
        """The user did something else: a key, a caret move, a focus change."""
        with self._lock:
            self._pending = None
            self._interrupted = True

    #: The old name, kept for callers that only want the undo gone.
    clear = interrupt

    def record(
        self,
        *,
        abbreviation: str,
        expanded_text: str,
        trailing_space: bool,
        window_handle: int,
        focus_handle: int = 0,
    ) -> bool:
        """Arm the undo for an expansion just typed. False when the user had
        already moved on while it was being typed, so there is nothing to arm."""
        with self._lock:
            if self._interrupted:
                self._pending = None
                return False
            self._pending = PendingExpansion(
                abbreviation=abbreviation,
                expanded_text=expanded_text,
                trailing_space=trailing_space,
                window_handle=window_handle,
                focus_handle=focus_handle,
            )
            return True

    @property
    def armed(self) -> bool:
        return self._pending is not None

    @property
    def in_flight(self) -> bool:
        return self._in_flight

    def take_undo(self, *, window_handle: int, focus_handle: int = 0) -> UndoPlan | None:
        """The plan for a Backspace pressed right now, or None.

        Consumes the pending expansion either way: an undo happens once, and a
        Backspace in another window or field means the moment has passed, so
        nothing should stay armed behind it. Never while an undo is in flight.
        """
        with self._lock:
            pending = self._pending
            self._pending = None
            if pending is None or self._in_flight:
                return None
            if _differs(window_handle, pending.window_handle):
                # Focus moved. Whatever is under the caret now is not our expansion.
                return None
            if _differs(focus_handle, pending.focus_handle):
                return None  # another field in the same window
            self._in_flight = True
            self._held = 0
            return pending.plan()

    def hold_backspace(self) -> bool:
        """A Backspace arrived while the undo is being typed: hold it back.

        True when it was held (the caller swallows the key and presses it again
        once :meth:`finish_undo` says so); False when no undo is in flight and
        the key is simply a Backspace.
        """
        with self._lock:
            if not self._in_flight:
                return False
            self._held += 1
            return True

    def finish_undo(self) -> int:
        """The undo has been typed (or refused). Returns how many Backspaces
        were held back meanwhile, for the caller to press now, in order."""
        with self._lock:
            held, self._held = self._held, 0
            self._in_flight = False
            return held
