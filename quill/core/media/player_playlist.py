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
* :class:`PlaylistUndo` keeps what each change replaced, so Ctrl+Z puts it back;
* :func:`follow_order` keeps a shuffled play order honest across an edit;
* :func:`counts_as_book` is the "Treat items longer than N minutes as books"
  rule (player.md 4.1 and 16.4) that decides what X does while playing.

The play *order* rules (shuffle as a permutation, repeat, stop after current)
are not here: they are :class:`quill.core.radio.play_queue.PlayQueue`'s, and
the Player uses that one rather than a second copy.

Up Next (player.md section 10) is a second list that will sit after this one.
Nothing here assumes the Playlist is the only list: every function takes the
items it works on.

wx-free and strict-typed.
"""

from __future__ import annotations

import hashlib
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.arrange_presentation import NamedView, Presentation, ViewCollection

__all__ = [
    "BOOK_MINUTES_CHOICES",
    "BOOK_SUFFIXES",
    "DEFAULT_BOOK_MINUTES",
    "SORT_KEYS",
    "Item",
    "PlaylistUndo",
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


def _ordinal_words(row: int, total: int) -> str:
    return f"{row + 1} of {total}"


def place_words(items: Sequence[Item], rows: Sequence[int]) -> str:
    """Where *rows* now are, said once after a move.

    The screen reader reads the focused row's title itself, so this says only
    the place and the neighbour above (GATE-13): "2 of 9, after Arrival", or
    "1 of 9, at the top". A block names its span: "3 items, now 4 to 6 of 9".
    """
    total = len(items)
    if not rows or total == 0:
        return ""
    first, last = min(rows), max(rows)
    if len(rows) > 1:
        return f"{len(rows)} items, now {first + 1} to {last + 1} of {total}"
    if first == 0:
        return f"{_ordinal_words(first, total)}, at the top"
    return f"{_ordinal_words(first, total)}, after {items[first - 1][0]}"


def move_rows(
    items: Sequence[Item], rows: Sequence[int], delta: int
) -> tuple[list[Item], list[int]] | None:
    """Move the selected *rows* by *delta* places as one block, keeping their order.

    Answers the new list and the rows the block now occupies, or None when the
    block is already at that end (the caller says so; nothing wraps).
    """
    chosen = sorted({row for row in rows if 0 <= row < len(items)})
    if not chosen or delta == 0:
        return None
    if (delta < 0 and chosen[0] == 0) or (delta > 0 and chosen[-1] == len(items) - 1):
        return None
    if len(chosen) == 1:
        from quill.core.arrange import arrange

        row = chosen[0]
        position = max(1, min(len(items), row + delta + 1))
        plan = arrange(tuple(str(index) for index in range(len(items))), str(row), position)
        return [items[int(index)] for index in plan.order], [position - 1]
    block = [items[row] for row in chosen]
    rest = [item for row, item in enumerate(items) if row not in set(chosen)]
    start = max(0, min(len(rest), chosen[0] + delta))
    moved = rest[:start] + block + rest[start:]
    return moved, list(range(start, start + len(block)))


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
    from collections import defaultdict, deque

    positions: dict[int, deque[int]] = defaultdict(deque)
    for row, item in enumerate(new):
        positions[id(item)].append(row)
    # One mapping per occurrence, even if two rows refer to the same tuple.
    # The caller can supply an exact positional mapping after marked edits.
    where = {}
    for row, item in enumerate(old):
        available = positions[id(item)]
        if available:
            where[row] = available.popleft()
    return [where[row] for row in order if row in where]


@dataclass(slots=True)
class _Change:
    items: list[Item]
    current: int
    what: str


@dataclass(slots=True)
class PlaylistUndo:
    """What each Playlist change replaced, newest last, so Ctrl+Z restores it."""

    limit: int = 50
    _changes: list[_Change] = field(default_factory=list)

    def record(self, items: Sequence[Item], current: int, what: str) -> None:
        """Keep the list as it was before a change described by *what*."""
        self._changes.append(_Change(list(items), current, what))
        del self._changes[: -self.limit]

    def peek(self) -> tuple[list[Item], int, str] | None:
        """Inspect the last change without consuming the undo step."""
        if not self._changes:
            return None
        change = self._changes[-1]
        return list(change.items), change.current, f"Undid {change.what}"

    def undo(self) -> tuple[list[Item], int, str] | None:
        """The list before the last change, where play was, and what to say."""
        if not self._changes:
            return None
        change = self._changes.pop()
        return change.items, change.current, f"Undid {change.what}"

    def __len__(self) -> int:
        return len(self._changes)


def arrangement_indices(
    items: Sequence[Item], presentation: Presentation, *, show_hidden: bool = False
) -> list[int]:
    """Return display-to-playback indices, retaining duplicate object occurrences."""
    keys = [str(id(item)) for item in items]
    if len(set(keys)) != len(keys):
        return list(range(len(items)))
    index = {key: row for row, key in enumerate(keys)}
    return [index[key] for key in presentation.project(keys, show_hidden=show_hidden)]


def arrangement_identity(path: Path, items: Sequence[Item]) -> tuple[str, list[str]]:
    """Only persist local, unambiguous saved-playlist identities; never URLs or titles."""
    identity: list[str] = []
    for item in items:
        kind, value = item[1]
        if kind != "track" or not isinstance(value, tuple) or len(value) != 2:
            return "", []
        identity.append(hashlib.sha256(str(value).encode("utf-8")).hexdigest())
    if not identity or len(set(identity)) != len(identity):
        return "", []
    scope = hashlib.sha256(
        ("playlist:" + str(path.absolute()) + ":" + ",".join(identity)).encode("utf-8")
    ).hexdigest()
    return scope, identity


def _mapped(values: object, mapping: dict[str, str]) -> list[str]:
    """*values* (one written row-key list) translated through *mapping*; unknown keys drop."""
    if not isinstance(values, list | tuple):
        return []
    return [mapping[k] for k in values if isinstance(k, str) and k in mapping]


def serialize_arrangement(
    state: Presentation, items: Sequence[Item], keys: Sequence[str]
) -> dict[str, list[str]]:
    mapping = {str(id(item)): key for item, key in zip(items, keys, strict=True)}
    return {field: _mapped(values, mapping) for field, values in state.write().items()}


def restore_arrangement(raw: object, items: Sequence[Item], keys: Sequence[str]) -> Presentation:
    mapping = {key: str(id(item)) for item, key in zip(items, keys, strict=True)}
    state = Presentation.read(raw)
    return Presentation.read({
        field: _mapped(values, mapping) for field, values in state.write().items()
    })


def remap_views(views: ViewCollection, mapping: dict[str, str]) -> ViewCollection:
    """Translate runtime row identities to/from stable local track hashes."""

    def remap(view: NamedView) -> NamedView:
        raw = view.presentation.write()
        mapped = {field: _mapped(values, mapping) for field, values in raw.items()}
        return NamedView(
            Presentation.read(mapped),
            tuple((mapping[k], name) for k, name in view.names if k in mapping),
            view.show_hidden,
        )

    return ViewCollection(
        remap(views.active), tuple((name, remap(view)) for name, view in views.saved)
    )


def serialize_views(views: ViewCollection, items: Sequence[Item], keys: Sequence[str]) -> dict:
    return remap_views(
        views, {str(id(item)): key for item, key in zip(items, keys, strict=True)}
    ).write()


def restore_views(raw: object, items: Sequence[Item], keys: Sequence[str]) -> ViewCollection:
    if isinstance(raw, dict) and "active" not in raw and "saved" not in raw:
        views = ViewCollection(NamedView(Presentation.read(raw)))  # previous format
    else:
        views = ViewCollection.read(raw)
    return remap_views(views, {key: str(id(item)) for item, key in zip(items, keys, strict=True)})
