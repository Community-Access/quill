"""Stable row ordering, independent of any toolkit or storage backend.

Positions in the public API are one-based. A pickup is only a reference, never
a removal or an operating-system clipboard operation.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Row:
    scope: str
    key: str
    name: str


@dataclass(frozen=True, slots=True)
class Move:
    order: tuple[str, ...]
    position: int
    changed: bool

    def sentence(self, name: str, *, relative: str = "") -> str:
        position = f"{self.position} of {len(self.order)}"
        if not self.changed:
            return f"{name} is already {position}."
        return f"{name}, {relative}{position}."


def arrange(rows: Sequence[str], key: str, position: int, *, insert: bool = False) -> Move:
    """Move to a final position, or insert a reference arriving from another list."""
    order = list(rows)
    if len(order) != len(set(order)) or (key in order) == insert:
        raise ValueError("The list changed. Choose the item again.")
    if not 1 <= position <= len(order) + int(insert):
        raise ValueError("Choose a position in the list.")
    if not insert:
        order.remove(key)
    order.insert(position - 1, key)
    return Move(tuple(order), position, order != list(rows))


def drop(rows: Sequence[str], key: str, anchor: str, *, before: bool, insert: bool = False) -> Move:
    """Resolve the destination *after* removal, even when moving downward."""
    if anchor not in rows:
        raise ValueError("The destination changed. Choose another row.")
    position = rows.index(anchor) + 1
    if key != anchor:
        if not insert and key in rows and rows.index(key) < rows.index(anchor):
            position -= 1
        position += int(not before)
    return arrange(rows, key, position, insert=insert)


def ordered(rows: Iterable[str], saved: object) -> tuple[str, ...]:
    """Project a saved order onto today's rows, adding new arrivals in list order."""
    remaining = dict.fromkeys(rows)
    if not isinstance(saved, (list, tuple)):
        return tuple(remaining)
    kept = []
    for key in saved:
        if isinstance(key, str) and key in remaining:
            kept.append(key)
            del remaining[key]
    return (*kept, *remaining)


def replace_visible(order: Sequence[str], visible: Sequence[str]) -> tuple[str, ...]:
    """Leave hidden and feature-disabled rows in their slots."""
    members = set(visible)
    it = iter(visible)
    result = [next(it) if key in members else key for key in order]
    return (*result, *it)


def _keys(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, (list, tuple)):
        return ()
    return tuple(dict.fromkeys(key for key in raw if isinstance(key, str) and key))


@dataclass(frozen=True, slots=True)
class ListState:
    """Pins are an overlay, independent of the list's usual sort and filters.

    Never prune a key because a filter, page limit or unavailable feature hid
    it. Reconcile deletions only against a complete inventory of owned rows.
    """

    order: tuple[str, ...] = ()
    pinned: tuple[str, ...] = ()

    @classmethod
    def read(cls, raw: object) -> ListState:
        if not isinstance(raw, dict):
            return cls()
        return cls(_keys(raw.get("order")), _keys(raw.get("pinned")))

    def write(self, previous: object = None) -> dict[str, object]:
        result = dict(previous) if isinstance(previous, dict) else {}
        for key, rows in (("order", self.order), ("pinned", self.pinned)):
            if rows:
                result[key] = list(rows)
            else:
                result.pop(key, None)
        return result

    def toggle_pin(self, key: str) -> ListState:
        if key in self.pinned:
            return ListState(self.order, tuple(k for k in self.pinned if k != key))
        return ListState(self.order, (*self.pinned, key))

    def project(self, rows: Iterable[str]) -> tuple[str, ...]:
        return ordered(ordered(rows, self.order), self.pinned)

    def band(self, rows: Iterable[str], key: str) -> tuple[str, ...]:
        """A numbered position belongs to the pinned group or ordinary group."""
        pins = set(self.pinned)
        pinned = key in pins
        return tuple(k for k in rows if (k in pins) == pinned)

    def save_band(self, move: Move) -> ListState:
        pins = set(self.pinned)
        if pins.intersection(move.order):
            if not pins.issuperset(move.order):
                raise ValueError("Choose a destination in the same group.")
            return ListState(self.order, replace_visible(self.pinned, move.order))
        return ListState(replace_visible(self.order, move.order), self.pinned)

    def pin_result(self, row: Row, visible: Iterable[str]) -> str:
        if row.key not in self.pinned:
            return f"Unpinned {row.name}."
        pins = self.band(self.project(visible), row.key)
        return f"{row.name}, {pins.index(row.key) + 1} of {len(pins)} pinned."

    def label(self, key: str, name: str) -> str:
        return f"{name}, pinned" if key in self.pinned else name
