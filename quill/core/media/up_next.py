"""Up Next: QUILL Player's queue, and the list moves the family shares.

Winamp had two lists people mix up: the playlist, the order things play in,
and the queue -- press Q on an item and it jumps the line, playing after the
current track, before the playlist carries on. QUILL Player keeps both under
plain names, the Playlist and **Up Next** (player.md section 10). This module
is Up Next as data, and nothing here knows about wx or a window:

* :class:`UpNext` holds the entries and does every change -- add, play next,
  move, move to, remove, clear, undo and redo -- and each change returns an
  :class:`UpNextResult` holding the words to say, so what is spoken is decided
  in one tested place and never in the UI;
* :meth:`UpNext.start_next` and :meth:`UpNext.finish` are the play-order half:
  Up Next plays first, top to bottom, each entry leaving as it starts, except a
  book, which stays "In progress" until it is finished or removed (10.2);
* grab mode, Move To... and undo, which both lists share, are in
  :mod:`quill.core.media.list_moves`;
* :func:`load_up_next` and :func:`save_up_next` keep it across a restart with
  ``write_json_atomic`` (10.7).

**The list moves are shared, and some of them came from QUILL Cast.** Cast's
Play Queue already solved the nudge (``queue.move``), mark-and-move
(``queue.move_relative_to``), a block to either end (``queue_selection.
move_selection``) and a block dropped beside another (``queue_selection.
move_block_next_to``). They moved here, unchanged, as functions over a plain
list (:func:`nudge`, :func:`place_relative`, :func:`block_to_end`,
:func:`block_next_to`); Cast's modules keep their names and call these, so no
Cast caller changed. The Player's own block move (:func:`shift_block`) and the
words that say where a row went (:func:`place_words`) live beside them, so the
Playlist and Up Next move by one set of rules.

Two rules every move keeps, from Cast: **a block keeps its own order**, and
**everything not moved keeps its order too**. Edges do not wrap: a move that
would go past the end answers None and the caller says so.

wx-free and strict-typed.
"""

from __future__ import annotations

import json
from collections.abc import Callable, MutableSequence, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

__all__ = [
    "FILE_NAME",
    "UpNext",
    "UpNextEntry",
    "UpNextResult",
    "block_next_to",
    "block_to",
    "block_to_end",
    "load_up_next",
    "nudge",
    "ordinal",
    "paste_block",
    "place_relative",
    "place_words",
    "save_up_next",
    "shift_block",
    "valid_rows",
]


#: Where Up Next is kept, in the Player's data folder.
FILE_NAME = "player_up_next.json"

#: The row Up Next shows when it is empty (player.md 10.3).
EMPTY_ROW = "Nothing queued. Press Q on a playlist item, or Shift+Q to play it next."


# -- the shared list moves ------------------------------------------------------


def valid_rows(items: Sequence[object], rows: Sequence[int]) -> list[int]:
    """*rows* that exist in *items*, de-duplicated, in ascending order.

    A stale row is somebody else's bug arriving here, and the honest answer is
    to ignore it rather than raise: a move that half-worked because one row had
    already gone is worse than one that worked on what was there. (From QUILL
    Cast's ``queue_selection._valid``.)
    """
    size = len(items)
    return sorted({row for row in rows if 0 <= row < size})


def nudge[T](items: MutableSequence[T], index: int, delta: int) -> int:
    """Move the item at *index* by *delta* places; answer its new index.

    Unchanged when the move would fall off either end. (QUILL Cast's
    ``queue.move``.)
    """
    target = index + delta
    if not (0 <= index < len(items)) or not (0 <= target < len(items)):
        return index
    item = items.pop(index)
    items.insert(target, item)
    return target


def place_relative[T](items: MutableSequence[T], marked: int, anchor: int, *, above: bool) -> int:
    """Mark-and-move: put *marked*'s item directly above or below *anchor*'s.

    Answers the marked item's new index. (QUILL Cast's ``queue.move_relative_to``.)
    """
    if not (0 <= marked < len(items)):
        return marked
    if not (0 <= anchor < len(items)) or marked == anchor:
        return marked
    item = items.pop(marked)
    if marked < anchor:
        anchor -= 1
    target = anchor if above else anchor + 1
    items.insert(target, item)
    return target


def block_to_end[T](items: MutableSequence[T], rows: Sequence[int], *, where: str) -> list[int]:
    """Move the *rows* to ``"top"`` or ``"bottom"``, keeping their order.

    Answers their new rows, always one contiguous block at that end. (QUILL
    Cast's ``queue_selection.move_selection``.)
    """
    valid = valid_rows(items, rows)
    if not valid:
        return []
    moving = [items[row] for row in valid]
    # Back to front, so each removal cannot renumber the ones still to come.
    for row in reversed(valid):
        del items[row]
    if where == "top":
        items[0:0] = moving
        return list(range(len(moving)))
    items.extend(moving)
    start = len(items) - len(moving)
    return list(range(start, len(items)))


def block_next_to[T](
    items: MutableSequence[T], rows: Sequence[int], anchor: Sequence[int], *, above: bool
) -> list[int]:
    """Pick up a block and drop it just above or below another block.

    Answers the block's new rows; ``[]`` when there is nothing to move or the
    anchor is inside the block. (QUILL Cast's ``queue_selection.move_block_next_to``.)
    """
    valid = valid_rows(items, rows)
    targets = [row for row in valid_rows(items, anchor) if row not in valid]
    if not valid or not targets:
        return []
    moving = [items[row] for row in valid]
    pivot = items[targets[0] if above else targets[-1]]
    for row in reversed(valid):
        del items[row]
    at = next(i for i, item in enumerate(items) if item is pivot)
    at = at if above else at + 1
    items[at:at] = moving
    return list(range(at, at + len(moving)))


def shift_block[T](
    items: Sequence[T], rows: Sequence[int], delta: int
) -> tuple[list[T], list[int]] | None:
    """The selected *rows* moved by *delta* places as one block, keeping their order.

    Answers the new list and the rows the block now holds, or None when the
    block is already at that end (the caller says so; nothing wraps). A move of
    ten from row 3 stops at the top rather than refusing.
    """
    chosen = valid_rows(items, rows)
    if not chosen or delta == 0:
        return None
    if (delta < 0 and chosen[0] == 0) or (delta > 0 and chosen[-1] == len(items) - 1):
        return None
    return block_to(items, chosen, chosen[0] + delta)


def block_to[T](items: Sequence[T], rows: Sequence[int], target: int) -> tuple[list[T], list[int]]:
    """The *rows* taken out and put back as one block starting at *target*.

    *target* counts in the list without the block, and is clamped to it, so 0
    is the top and anything past the end is the bottom.
    """
    chosen = set(valid_rows(items, rows))
    block = [items[row] for row in sorted(chosen)]
    rest = [item for row, item in enumerate(items) if row not in chosen]
    start = max(0, min(len(rest), target))
    return rest[:start] + block + rest[start:], list(range(start, start + len(block)))


def paste_block[T](
    items: Sequence[T], rows: Sequence[int], anchor: int, *, after: bool
) -> tuple[list[T], list[int]] | None:
    """Cut *rows*, then paste them after (or before) the row at *anchor*.

    None when the anchor is one of the cut rows, which has nowhere to go.
    """
    chosen = valid_rows(items, rows)
    if not chosen or not 0 <= anchor < len(items) or anchor in chosen:
        return None
    before_anchor = sum(1 for row in chosen if row < anchor)
    target = anchor - before_anchor + (1 if after else 0)
    return block_to(items, chosen, target)


# -- the words ------------------------------------------------------------------


def ordinal(number: int) -> str:
    """1st, 2nd, 3rd, 4th, 11th, 12th, 13th, 21st."""
    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def place_words(titles: Sequence[str], rows: Sequence[int]) -> str:
    """Where *rows* now are, said once after a move.

    The screen reader reads the focused row's title itself, so this says only
    the place and the neighbour above (GATE-13): "2 of 9, after Arrival", or
    "1 of 9, at the top". A block names its span: "3 items, now 4 to 6 of 9".
    """
    total = len(titles)
    if not rows or total == 0:
        return ""
    first, last = min(rows), max(rows)
    if len(rows) > 1:
        return f"{len(rows)} items, now {first + 1} to {last + 1} of {total}"
    if first == 0:
        return f"1 of {total}, at the top"
    return f"{first + 1} of {total}, after {titles[first - 1]}"


def _names(titles: Sequence[str]) -> str:
    return titles[0] if len(titles) == 1 else f"{len(titles)} items"


# -- the entries ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class UpNextEntry:
    """One queued item: what plays, its title, and what it remembers.

    *path* is a file on this computer or an https address. *position_ms* is
    where a book resumes; *speed* and *effects* are this item's own, when it
    has them (player.md 7 and 8.3). *in_progress* marks a book that has
    started and stays in Up Next until it is finished (10.2).
    """

    path: str
    title: str
    position_ms: int = 0
    speed: float | None = None
    effects: str = ""
    in_progress: bool = False

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {"path": self.path, "title": self.title}
        if self.position_ms:
            data["position_ms"] = int(self.position_ms)
        if self.speed is not None:
            data["speed"] = float(self.speed)
        if self.effects:
            data["effects"] = self.effects
        if self.in_progress:
            data["in_progress"] = True
        return data

    @staticmethod
    def from_dict(data: object) -> UpNextEntry | None:
        if not isinstance(data, dict):
            return None
        path = str(data.get("path", "") or "")
        if not path:
            return None
        speed_raw = data.get("speed")
        try:
            speed = float(speed_raw) if speed_raw is not None else None
            position = max(0, int(data.get("position_ms", 0) or 0))
        except (TypeError, ValueError):
            speed, position = None, 0
        return UpNextEntry(
            path=path,
            title=str(data.get("title", "") or Path(path).stem or path),
            position_ms=position,
            speed=speed,
            effects=str(data.get("effects", "") or ""),
            in_progress=bool(data.get("in_progress", False)),
        )


@dataclass(frozen=True, slots=True)
class UpNextResult:
    """What a change did: the words to say, the rows to select, whether
    anything changed (a refusal changes nothing and still says why), and what
    Ctrl+Z will call it ("move of The Storm"), for a host keeping its own undo."""

    said: str
    rows: tuple[int, ...] = ()
    changed: bool = False
    what: str = ""


class UpNext:
    """The queue: an ordered list of :class:`UpNextEntry`, and every change to it.

    Entries refer to what plays by path, so an item can be queued and stay in
    the Playlist; taking it off Up Next never touches the Playlist (10.5).
    *history_limit* 0 keeps no undo of its own, for a host that keeps one
    history over both lists.
    """

    def __init__(self, entries: Sequence[UpNextEntry] = (), *, history_limit: int = 50) -> None:
        self._entries: list[UpNextEntry] = list(entries)
        from quill.core.media.list_moves import ChangeHistory

        self.history: ChangeHistory[tuple[UpNextEntry, ...]] = ChangeHistory(limit=history_limit)

    # -- reading ------------------------------------------------------------

    @property
    def entries(self) -> tuple[UpNextEntry, ...]:
        return tuple(self._entries)

    def __len__(self) -> int:
        return len(self._entries)

    def titles(self) -> list[str]:
        return [entry.title for entry in self._entries]

    def place_of(self, path: str) -> int:
        """Where *path* is queued, or -1."""
        return next((i for i, entry in enumerate(self._entries) if entry.path == path), -1)

    def status_words(self, path: str) -> str:
        """The Playlist's Status column for a queued item: "Up next, 2nd"."""
        place = self.place_of(path)
        return f"Up next, {ordinal(place + 1)}" if place >= 0 else ""

    def count_words(self) -> str:
        """Up Next's own name, which says how many it holds (10.3)."""
        count = len(self._entries)
        if not count:  # beside its one "Nothing queued" row, never "0 items"
            return "Up Next, empty"
        return f"Up Next, {count} {'item' if count == 1 else 'items'}"

    def tail_words(self, *, skip_path: str = "") -> str:
        """Where Am I?'s last sentence: "Then: The Storm, and 3 more queued"."""
        waiting = [e for e in self._entries if not (skip_path and e.path == skip_path)]
        if not waiting:
            return ""
        more = len(waiting) - 1
        if more == 0:
            return f"Then: {waiting[0].title}"
        return f"Then: {waiting[0].title}, and {more} more queued"

    # -- changing -----------------------------------------------------------

    def restore(self, entries: Sequence[UpNextEntry]) -> None:
        """Put *entries* back as they were, recording nothing (a host's undo)."""
        self._entries = list(entries)

    def _change(
        self, new: list[UpNextEntry], what: str, said: str, rows: Sequence[int]
    ) -> UpNextResult:
        self.history.record(tuple(self._entries), what)
        self._entries = new
        return UpNextResult(said, tuple(rows), True, what)

    def add(self, new: Sequence[UpNextEntry]) -> UpNextResult:
        """Q: to the end of Up Next, in order; what is already queued stays put."""
        fresh = [entry for entry in _unique(new) if self.place_of(entry.path) < 0]
        if not fresh:
            if len(new) == 1:
                place = self.place_of(new[0].path)
                return UpNextResult(f"Already queued, {ordinal(place + 1)}", (place,))
            return UpNextResult("Already queued")
        start = len(self._entries)
        rows = list(range(start, start + len(fresh)))
        if len(fresh) == 1:
            said = f"Queued, {ordinal(start + 1)}"
        else:
            said = f"{len(fresh)} queued, {ordinal(start + 1)} to {ordinal(rows[-1] + 1)}"
        return self._change(
            [*self._entries, *fresh], f"queue of {_names([e.title for e in fresh])}", said, rows
        )

    def toggle(self, entry: UpNextEntry) -> UpNextResult:
        """Q on one item: queue it, or, when it is queued already, take it off (Winamp)."""
        place = self.place_of(entry.path)
        if place < 0:
            return self.add([entry])
        new = [e for i, e in enumerate(self._entries) if i != place]
        return self._change(new, f"taking off {entry.title}", "Taken off Up Next", ())

    def play_next(self, new: Sequence[UpNextEntry]) -> UpNextResult:
        """Shift+Q: to the top of Up Next, in order, moving any already queued."""
        chosen = _unique(new)
        if not chosen:
            return UpNextResult("Nothing to queue.")
        paths = {entry.path for entry in chosen}
        kept = {e.path: e for e in self._entries if e.path in paths}
        top = [kept.get(entry.path, entry) for entry in chosen]
        rest = [e for e in self._entries if e.path not in paths]
        said = "Plays next" if len(top) == 1 else f"{len(top)} play next"
        what = f"play next of {_names([e.title for e in top])}"
        return self._change([*top, *rest], what, said, range(len(top)))

    def move(self, rows: Sequence[int], delta: int) -> UpNextResult:
        """Alt+Up, Alt+Down, Alt+Page Up, Alt+Page Down: by *delta* places."""
        chosen = valid_rows(self._entries, rows)
        if not chosen:
            return UpNextResult("Nothing is selected in Up Next.")
        moved = shift_block(self._entries, chosen, delta)
        if moved is None:
            return UpNextResult("Already at the top" if delta < 0 else "Already at the bottom")
        return self._moved(moved, chosen)

    def move_to(self, rows: Sequence[int], target: int) -> UpNextResult:
        """Alt+Home (0), Alt+End (past the end), Move To... and grab mode's drop."""
        chosen = valid_rows(self._entries, rows)
        if not chosen:
            return UpNextResult("Nothing is selected in Up Next.")
        new, new_rows = block_to(self._entries, chosen, target)
        if new_rows == chosen:
            if chosen[0] == 0 and target <= 0:
                edge = "Already at the top"
            elif chosen[-1] == len(self._entries) - 1 and target >= len(new) - len(chosen):
                edge = "Already at the bottom"
            else:
                edge = "Already there"
            return UpNextResult(edge, tuple(chosen))
        return self._moved((new, new_rows), chosen)

    def paste(self, rows: Sequence[int], anchor: int, *, after: bool) -> UpNextResult:
        """Ctrl+V (after) or Ctrl+Shift+V (before) the focused row, for rows cut here."""
        pasted = paste_block(self._entries, rows, anchor, after=after)
        if pasted is None:
            return UpNextResult("Paste on a row that was not cut.")
        return self._moved(pasted, valid_rows(self._entries, rows))

    def _moved(self, moved: tuple[list[UpNextEntry], list[int]], chosen: list[int]) -> UpNextResult:
        new, new_rows = moved
        what = f"move of {_names([self._entries[row].title for row in chosen])}"
        return self._change(new, what, place_words([e.title for e in new], new_rows), new_rows)

    def remove(self, rows: Sequence[int]) -> UpNextResult:
        """Delete: off Up Next. Nothing else is touched, and Ctrl+Z puts it back."""
        chosen = valid_rows(self._entries, rows)
        if not chosen:
            return UpNextResult("Nothing is selected in Up Next.")
        names = _names([self._entries[row].title for row in chosen])
        new = [e for i, e in enumerate(self._entries) if i not in set(chosen)]
        back = "it" if len(chosen) == 1 else "them"
        land = min(chosen[0], len(new) - 1)
        said = f"Took {names} off Up Next. Ctrl+Z puts {back} back."
        return self._change(new, f"taking off {names}", said, (land,) if new else ())

    def take(self, rows: Sequence[int]) -> tuple[list[UpNextEntry], UpNextResult]:
        """The entries at *rows*, taken off for a move to the Playlist."""
        chosen = valid_rows(self._entries, rows)
        taken = [self._entries[row] for row in chosen]
        if not taken:
            return [], UpNextResult("Nothing is selected in Up Next.")
        new = [e for i, e in enumerate(self._entries) if i not in set(chosen)]
        names = _names([e.title for e in taken])
        land = min(chosen[0], len(new) - 1)
        return taken, self._change(
            new, f"move of {names} to the Playlist", "", (land,) if new else ()
        )

    def clear(self) -> UpNextResult:
        """Clear Up Next: asks nothing, because Ctrl+Z brings it all back (10.7)."""
        if not self._entries:
            return UpNextResult("Up Next is already empty.")
        return self._change([], "clearing Up Next", "Up Next cleared. Ctrl+Z brings it back.", ())

    def undo(self) -> UpNextResult:
        undone = self.history.undo(tuple(self._entries))
        if undone is None:
            return UpNextResult("Nothing to undo.")
        self._entries = list(undone[0])
        return UpNextResult(undone[1], (), True)

    def redo(self) -> UpNextResult:
        redone = self.history.redo(tuple(self._entries))
        if redone is None:
            return UpNextResult("Nothing to redo.")
        self._entries = list(redone[0])
        return UpNextResult(redone[1], (), True)

    # -- playing (10.2) -----------------------------------------------------

    def start_next(
        self, *, is_book: Callable[[UpNextEntry], bool], skip_path: str = ""
    ) -> UpNextEntry | None:
        """The entry to play now, or None when Up Next is empty.

        It leaves Up Next as it starts -- unless *is_book* says it is a book,
        which stays at its place marked in progress until :meth:`finish`.
        *skip_path* is the book playing now, so B moves on past it. Not an
        undoable change: playing is not editing.
        """
        for index, entry in enumerate(self._entries):
            if skip_path and entry.path == skip_path:
                continue
            if is_book(entry):
                started = replace(entry, in_progress=True)
                self._entries[index] = started
                return started
            del self._entries[index]
            return entry
        return None

    def finish(self, path: str) -> bool:
        """A book that was in progress has ended: it leaves Up Next now."""
        place = self.place_of(path)
        if place < 0 or not self._entries[place].in_progress:
            return False
        del self._entries[place]
        return True

    def keep_position(self, path: str, position_ms: int) -> bool:
        """Remember where an in-progress book is, so a restart resumes it."""
        place = self.place_of(path)
        if place < 0:
            return False
        entry = self._entries[place]
        if entry.position_ms == int(position_ms):
            return False
        self._entries[place] = replace(entry, position_ms=max(0, int(position_ms)))
        return True


def _unique(entries: Sequence[UpNextEntry]) -> list[UpNextEntry]:
    seen: set[str] = set()
    out: list[UpNextEntry] = []
    for entry in entries:
        if entry.path not in seen:
            seen.add(entry.path)
            out.append(entry)
    return out


# -- keeping it (10.7) ------------------------------------------------------------


def load_up_next(data_dir: Path) -> tuple[list[UpNextEntry], str]:
    """Up Next as it was saved, and what to say about it.

    No file is an empty queue, said nothing about. A file that cannot be read
    is an empty queue too, said once, because a queue the listener built has
    gone and they should not have to discover it.
    """
    path = data_dir / FILE_NAME
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return [], ""
    except OSError:
        return [], "Up Next could not be read, so it starts empty."
    try:
        raw = json.loads(text)
    except ValueError:
        return [], "Up Next could not be read, so it starts empty."
    if not isinstance(raw, dict) or not isinstance(raw.get("entries"), list):
        return [], "Up Next could not be read, so it starts empty."
    entries = [entry for entry in map(UpNextEntry.from_dict, raw["entries"]) if entry is not None]
    return entries, ""


def save_up_next(data_dir: Path, entries: Sequence[UpNextEntry]) -> None:
    """Keep Up Next, atomically (temp file and ``os.replace``), with each
    item's position. A failure is reported in Activity with a Retry."""
    from quill.core import storage
    from quill.core.persistence_outcome import guarded_write

    path = data_dir / FILE_NAME
    data = {"version": 1, "entries": [entry.to_dict() for entry in entries]}
    guarded_write("QUILL Player's Up Next", path, lambda: storage.write_json_atomic(path, data))
