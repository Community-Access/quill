"""QUILL Player's Playlist, as data: the edits, their words, and the book rule.

The Playlist is the list in QUILL Player's main window, after the Deck (player.md
sections 3 and 4.3). Each item is a ``(title, payload)`` pair, the shape the
player has always kept for a multi-file book: ``("track", (path, offset_ms))``
for a file on this computer and ``("load", address)`` for a web address.

This module decides what every edit does and what it says, so the words are
tested in one place and never in the window:

* :func:`move_rows`, :func:`remove_rows`, :func:`sort_items` and
  :func:`add_items` return the new list and where the selection lands;
* :func:`place_words` says where an item now is ("2 of 9, after Arrival");
* undo and redo are :class:`quill.core.media.up_next.ChangeHistory`, one
  history over the Playlist and Up Next together;
* :func:`follow_order` keeps a shuffled play order honest across an edit;
* :func:`counts_as_book` is the "Treat items longer than N minutes as books"
  rule (player.md 4.1 and 16.4) that decides what X does while playing.

The play *order* rules (shuffle as a permutation, repeat, stop after current)
are not here: they are :class:`quill.core.radio.play_queue.PlayQueue`'s, and
the Player uses that one rather than a second copy.

Up Next (player.md section 10, :mod:`quill.core.media.up_next`) is the second
list, after this one. Nothing here assumes the Playlist is the only list: every
function takes the items it works on.

wx-free and strict-typed.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.media.up_next import UpNextEntry

__all__ = [
    "BOOK_MINUTES_CHOICES",
    "BOOK_SUFFIXES",
    "DEFAULT_BOOK_MINUTES",
    "SORT_KEYS",
    "Item",
    "add_items",
    "counts_as_book",
    "follow_order",
    "item_path",
    "move_rows",
    "place_words",
    "randomised",
    "remove_rows",
    "sort_items",
    "track_item",
    "up_next_entry",
    "up_next_item",
]

#: One Playlist item: its title and what plays it.
Item = tuple[str, tuple[str, object]]

#: "Treat items longer than [10] minutes as books" (player.md 16.4).
DEFAULT_BOOK_MINUTES = 10
#: The choices Preferences offers for that setting, in minutes.
BOOK_MINUTES_CHOICES: tuple[int, ...] = (5, 10, 15, 20, 30, 45, 60)
#: A file of one of these kinds is a book whatever its length.
BOOK_SUFFIXES = frozenset({".m4b"})

#: Sort keys, in the order of the Sort submenu (Ctrl+Shift+1, 2 and 3).
SORT_KEYS: tuple[str, ...] = ("title", "name", "path")
_SORT_WORDS = {"title": "title", "name": "file name", "path": "folder and file name"}


def track_item(path: Path | str) -> Item:
    """A file on this computer as a Playlist item, titled by its name."""
    file = Path(path)
    return (file.stem, ("track", (str(file), 0)))


def up_next_entry(item: Item) -> UpNextEntry:
    """A Playlist item as an Up Next entry (Q, Shift+Q, a move to Up Next)."""
    from quill.core.media.up_next import UpNextEntry

    kind, value = item[1]
    position = int(value[1]) if kind == "track" and isinstance(value, tuple) else 0
    return UpNextEntry(path=item_path(item), title=item[0], position_ms=max(0, position))


def up_next_item(entry: UpNextEntry) -> Item:
    """An Up Next entry as a Playlist item, playing from its saved place."""
    if "://" in entry.path:
        return (entry.title, ("load", entry.path))
    return (entry.title, ("track", (entry.path, int(entry.position_ms))))


def item_path(item: Item) -> str:
    """The file or address an item plays, or "" when it has none."""
    kind, value = item[1]
    if kind == "track" and isinstance(value, tuple) and value:
        return str(value[0])
    if kind == "load":
        return str(value)
    return ""


def counts_as_book(
    *,
    length_ms: int,
    threshold_minutes: int = DEFAULT_BOOK_MINUTES,
    has_chapters: bool = False,
    suffix: str = "",
    whole_book: bool = False,
) -> bool:
    """Whether the item playing is a book, for X and for resume (player.md 16.4).

    A book is anything with chapters, an M4B, a DAISY book or a folder opened
    as a book (*whole_book*), or anything longer than *threshold_minutes*. A
    length not known yet (a stream that has not said) is not a book: X then
    restarts it, which is what X does in Winamp.
    """
    if has_chapters or whole_book or suffix.lower() in BOOK_SUFFIXES:
        return True
    minutes = max(1, int(threshold_minutes))
    return length_ms > minutes * 60_000


def place_words(items: Sequence[Item], rows: Sequence[int]) -> str:
    """Where *rows* now are, said once after a move ("2 of 9, after Arrival").

    The words are the family's, shared with Up Next
    (:func:`quill.core.media.up_next.place_words`): the screen reader reads the
    focused row's title itself, so this says only the place and the neighbour
    above (GATE-13). A block names its span: "3 items, now 4 to 6 of 9".
    """
    from quill.core.media.up_next import place_words as words

    return words([item[0] for item in items], rows)


def move_rows(
    items: Sequence[Item], rows: Sequence[int], delta: int
) -> tuple[list[Item], list[int]] | None:
    """Move the selected *rows* by *delta* places as one block, keeping their order.

    Answers the new list and the rows the block now occupies, or None when the
    block is already at that end (the caller says so; nothing wraps). The move
    is the one Up Next makes (:func:`quill.core.media.up_next.shift_block`).
    """
    from quill.core.media.up_next import shift_block

    return shift_block(items, rows, delta)


def remove_rows(items: Sequence[Item], rows: Sequence[int], current: int) -> tuple[list[Item], int]:
    """The list without *rows*, and where the playing row now is (-1 if it went)."""
    gone = {row for row in rows if 0 <= row < len(items)}
    kept = [item for row, item in enumerate(items) if row not in gone]
    if current in gone or current < 0:
        return kept, -1
    return kept, current - sum(1 for row in gone if row < current)


def add_items(
    items: Sequence[Item], new: Sequence[Item], *, after: int | None = None
) -> tuple[list[Item], list[int]]:
    """*new* added after row *after* (at the end when None), and the rows they took."""
    at = len(items) if after is None else max(0, min(len(items), after + 1))
    merged = [*items[:at], *new, *items[at:]]
    return merged, list(range(at, at + len(new)))


def sort_items(items: Sequence[Item], key: str) -> tuple[list[Item], str]:
    """The list sorted by *key* (one of :data:`SORT_KEYS`), and what to say."""
    from quill.core.radio.natural_order import natural_key

    def by(item: Item) -> tuple[object, ...]:
        path = item_path(item)
        if key == "name":
            return natural_key(Path(path).name if path else item[0])
        if key == "path":
            return natural_key(path or item[0])
        return natural_key(item[0])

    return sorted(items, key=by), f"Sorted by {_SORT_WORDS.get(key, key)}"


def randomised(
    items: Sequence[Item], *, shuffler: Callable[[list[Item]], None] | None = None
) -> list[Item]:
    """The list itself in a new random order (Ctrl+Shift+R), not shuffle play."""
    mixed = list(items)
    (shuffler or random.shuffle)(mixed)
    return mixed


def follow_order(old: Sequence[Item], new: Sequence[Item], order: Sequence[int]) -> list[int]:
    """A play order over *old* rows, rewritten as rows of *new*.

    Items are matched by identity, so a move keeps each item's place in a
    shuffled order and a removed item simply drops out. Rows that are new to
    the list are left for :meth:`PlayQueue.follow` to add.
    """
    where = {id(item): row for row, item in enumerate(new)}
    rewritten: list[int] = []
    for row in order:
        if 0 <= row < len(old):
            target = where.get(id(old[row]))
            if target is not None:
                rewritten.append(target)
    return rewritten
