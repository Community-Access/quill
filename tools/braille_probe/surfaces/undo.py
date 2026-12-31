"""Multi-level undo and redo for a control that only has one level.

A Win32 EDIT control remembers one change. This stack is fed the text before
and after each change, stores only the part that differs, and joins a run of
typed characters into one step so Undo removes a word, not a letter.

No window and no wx: it is unit tested on its own.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Change:
    """Replace ``removed`` at ``position`` with ``inserted``."""

    position: int
    removed: str
    inserted: str
    caret_before: int
    caret_after: int


def difference(before: str, after: str) -> tuple[int, str, str]:
    """The smallest single replacement that turns *before* into *after*."""
    limit = min(len(before), len(after))
    start = 0
    while start < limit and before[start] == after[start]:
        start += 1
    end = 0
    while end < limit - start and before[-1 - end] == after[-1 - end]:
        end += 1
    return start, before[start : len(before) - end], after[start : len(after) - end]


class UndoStack:
    def __init__(self, limit: int = 2000) -> None:
        self._undo: list[Change] = []
        self._redo: list[Change] = []
        self._limit = limit
        self._open = False  # the newest step may still take more typing

    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def depth(self) -> int:
        return len(self._undo)

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()
        self._open = False

    def close_step(self) -> None:
        """End the current typing run: a caret move or a pause does this."""
        self._open = False

    def record(self, before: str, after: str, caret_before: int, caret_after: int) -> bool:
        """Note the change from *before* to *after*. False when nothing changed."""
        if before == after:
            return False
        position, removed, inserted = difference(before, after)
        self._redo.clear()
        newest = self._undo[-1] if self._undo and self._open else None
        typed_one = len(inserted) == 1 and not removed
        if (
            newest is not None
            and typed_one
            and not newest.removed
            and newest.position + len(newest.inserted) == position
            and not inserted.isspace()
            and "\n" not in newest.inserted
        ):
            newest.inserted += inserted
            newest.caret_after = caret_after
            return True
        self._undo.append(Change(position, removed, inserted, caret_before, caret_after))
        del self._undo[: -self._limit]
        self._open = typed_one and not inserted.isspace()
        return True

    def undo(self, text: str) -> tuple[str, int] | None:
        """The text and caret after undoing one step, or None with nothing to undo."""
        if not self._undo:
            return None
        change = self._undo.pop()
        self._redo.append(change)
        self._open = False
        end = change.position + len(change.inserted)
        return text[: change.position] + change.removed + text[end:], change.caret_before

    def redo(self, text: str) -> tuple[str, int] | None:
        if not self._redo:
            return None
        change = self._redo.pop()
        self._undo.append(change)
        self._open = False
        end = change.position + len(change.removed)
        return text[: change.position] + change.inserted + text[end:], change.caret_after
