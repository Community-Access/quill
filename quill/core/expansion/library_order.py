"""Your own order for the abbreviation library, and the words for each move (IW-TXT-1).

The manager's list is the library in its saved order, so moving an entry up
or down changes that order, and the move is said with its new neighbour:
"Moved sig below addr." A move steps over the entries a search or category
filter hides, because the person is moving among what they can hear. Sort A
to Z puts the whole library in alphabetical order again, and a new entry goes
in at its alphabetical place without disturbing an order somebody made
(:func:`insert_in_order`).

Pure and wx-free: every function takes the library's list and changes it in
place, returning the sentence to say.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

__all__ = ["insert_in_order", "move", "move_to_category", "sort_a_to_z"]


def _key(entry: Any) -> str:
    return str(getattr(entry, "abbreviation", "")).lower()


def move(entries: list[Any], entry_id: str, visible_ids: Sequence[str], step: int) -> str:
    """Move *entry_id* one place up (*step* -1) or down (+1) among *visible_ids*."""
    order = list(visible_ids)
    if entry_id not in order:
        return "No abbreviation selected."
    at = order.index(entry_id)
    to = at + (1 if step > 0 else -1)
    by_id = {e.id: e for e in entries}
    entry = by_id[entry_id]
    if not 0 <= to < len(order):
        return f"{entry.abbreviation} is already {'last' if step > 0 else 'first'}."
    neighbour = by_id[order[to]]
    i, j = entries.index(entry), entries.index(neighbour)
    entries[i], entries[j] = entries[j], entries[i]
    where = "below" if step > 0 else "above"
    return f"Moved {entry.abbreviation} {where} {neighbour.abbreviation}."


def sort_a_to_z(entries: list[Any]) -> str:
    """The whole library in alphabetical order again."""
    entries.sort(key=_key)
    count = len(entries)
    noun = "abbreviation" if count == 1 else "abbreviations"
    return f"Sorted {count} {noun} A to Z."


def insert_in_order(entries: list[Any], entry: Any) -> None:
    """Put *entry* before the first entry that sorts after it, keeping every other place."""
    key = _key(entry)
    for index, other in enumerate(entries):
        if _key(other) > key:
            entries.insert(index, entry)
            return
    entries.append(entry)


def move_to_category(entry: Any, category: str) -> str:
    """Give *entry* its new category; "" is Uncategorised."""
    category = category.strip()
    if (entry.category or "") == category:
        where = category or "Uncategorised"
        return f"{entry.abbreviation} is already in {where}."
    entry.category = category
    return f"Moved {entry.abbreviation} to {category or 'Uncategorised'}."
