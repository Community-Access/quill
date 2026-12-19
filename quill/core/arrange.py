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
