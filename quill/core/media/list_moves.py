"""Grab mode, Move To... and undo: the ways QUILL Player's two lists are rearranged.

The Playlist and Up Next (player.md section 10) move by the same rules, so the
parts of a move that are not one list's business live here, beside the shared
list moves in :mod:`quill.core.media.up_next`:

* :class:`ChangeHistory` is undo and redo for any state, newest last. The
  Player snapshots both lists together, so a move from one to the other is one
  change and one Ctrl+Z;
* :class:`Grab` is grab mode (10.6): pick a row up with Shift+M, walk it by ear
  with the arrows, Enter to drop it, Escape to put it back;
* :func:`find_places` is Move To... (M, 10.5): a place ("1", "last") or part of
  a title ("after storm"), answered as every place that matches, each with the
  words that say it.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from quill.core.media.up_next import block_to, valid_rows

__all__ = ["ChangeHistory", "Grab", "Place", "find_places"]


# -- undo and redo --------------------------------------------------------------


@dataclass(slots=True)
class ChangeHistory[S]:
    """What each change replaced, newest last, so Ctrl+Z and Ctrl+Y can walk it.

    *S* is whatever the caller snapshots: one list, or the Playlist and Up Next
    together, so a move from one to the other undoes in one press. A new change
    clears the redo side, as everywhere else in Windows.
    """

    limit: int = 50
    _undo: list[tuple[S, str]] = field(default_factory=list)
    _redo: list[tuple[S, str]] = field(default_factory=list)

    def record(self, before: S, what: str) -> None:
        """Keep *before*, the state a change described by *what* replaced."""
        if self.limit <= 0:
            return
        self._undo.append((before, what))
        del self._undo[: -self.limit]
        self._redo.clear()

    def revise(self, update: Callable[[S], S]) -> None:
        """Carry non-edit changes such as playback into both sides of the history."""
        for stack in (self._undo, self._redo):
            for index, (state, what) in enumerate(stack):
                stack[index] = (update(state), what)

    def undo(self, now: S) -> tuple[S, str] | None:
        """The state before the last change, and what to say; *now* becomes redoable."""
        if not self._undo:
            return None
        before, what = self._undo.pop()
        self._redo.append((now, what))
        return before, f"Undid {what}"

    def redo(self, now: S) -> tuple[S, str] | None:
        """The state the last undo took away, and what to say."""
        if not self._redo:
            return None
        after, what = self._redo.pop()
        self._undo.append((now, what))
        return after, f"Redid {what}"

    def __len__(self) -> int:
        return len(self._undo)


# -- grab mode (10.6) -------------------------------------------------------------


@dataclass(slots=True)
class Grab[T]:
    """One item held in grab mode, walked through a list by ear.

    The host moves the real list with what :meth:`step` and :meth:`jump`
    answer, so the listener hears the item go by; :meth:`put_back` answers the
    list as it was. Nothing here is recorded for undo until the drop, which
    the host records as one move.
    """

    before: list[T]
    origin: int
    at: int
    title: str
    titles_of: Callable[[Sequence[T]], list[str]]

    @staticmethod
    def pick(
        items: Sequence[T], row: int, titles_of: Callable[[Sequence[T]], list[str]]
    ) -> Grab[T] | None:
        if not 0 <= row < len(items):
            return None
        title = titles_of([items[row]])[0]
        return Grab(list(items), row, row, title, titles_of)

    def picked_words(self) -> str:
        return (
            f"Picked up {self.title}. Up and Down to move it, Enter to drop, Escape to put it back."
        )

    def jump(self, items: Sequence[T], target: int) -> tuple[list[T], str] | None:
        """Move the held item to *target* (clamped); None at an edge, with
        the edge words the host says instead (:meth:`edge_words`)."""
        target = max(0, min(len(items) - 1, target))
        if target == self.at:
            return None
        new, _rows = block_to(items, [self.at], target)
        self.at = target
        titles = self.titles_of(new)
        return new, "at the top" if target == 0 else f"after {titles[target - 1]}"

    def step(self, items: Sequence[T], delta: int) -> tuple[list[T], str] | None:
        return self.jump(items, self.at + delta)

    def edge_words(self, delta: int) -> str:
        return "Already at the top" if delta < 0 else "Already at the bottom"

    def drop_words(self, total: int) -> str:
        return f"Dropped, {self.at + 1} of {total}"

    def put_back_words(self) -> str:
        return f"Put back, {self.origin + 1} of {len(self.before)}"


# -- Move To... (10.5) ------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Place:
    """One place Move To... offers: where the block would start, and its words."""

    target: int
    said: str


_NUMBER = re.compile(r"^\d+$")


def find_places(text: str, titles: Sequence[str], rows: Sequence[int]) -> list[Place]:
    """The places *text* names, for the selected *rows* of a list of *titles*.

    A number is that place ("1" is the top); "top", "first", "last", "bottom"
    and "end" are what they say; anything else is part of a title, with
    "after" or "before" in front to say which side ("after storm"), and after
    when neither is said. Places are counted in the list as it would be with
    the block taken out, so "1" always means the top.
    """
    chosen = set(valid_rows(titles, rows))
    rest = [title for row, title in enumerate(titles) if row not in chosen]
    total = len(titles)
    words = " ".join(text.strip().casefold().split())
    if not words or not chosen:
        return []

    def place(target: int) -> Place:
        target = max(0, min(len(rest), target))
        if len(chosen) > 1:
            said = f"{target + 1} to {target + len(chosen)} of {total}"
        else:
            said = f"{target + 1} of {total}"
        said += ", at the top" if target == 0 else f", after {rest[target - 1]}"
        return Place(target, said)

    if _NUMBER.match(words):
        return [place(int(words) - 1)]
    if words in {"top", "first", "start"}:
        return [place(0)]
    if words in {"last", "bottom", "end"}:
        return [place(len(rest))]
    side = "after"
    for word in ("after ", "before "):
        if words.startswith(word):
            side, words = word.strip(), words[len(word) :].strip()
            break
    if not words:
        return []
    places: list[Place] = []
    for index, title in enumerate(rest):
        if words in title.casefold():
            places.append(place(index + 1 if side == "after" else index))
    return places
