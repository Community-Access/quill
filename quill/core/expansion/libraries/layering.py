"""Subscribed libraries beside your own entries: read-only, in a clear order (IW-LIB-6).

The order is the rule, and it is one sentence: **your own entries first, then
each subscription in the order you set.** A trigger an earlier layer already
answers to is left out of every later one, so exactly one entry answers each
trigger and which one is never an accident of list order.

Subscribed entries are never written to ``abbreviations.json``. They are
joined to your library in memory, for matching and Quick Insert, and carry an
id that says where they came from (``library:<subscription>:<entry>``), so
anything that edits entries can refuse them -- "Copy to My Abbreviations"
makes an editable copy instead, and that copy, being yours, wins.

An entry that presses keys or waits (``${key:Enter}``, ``${wait:500}``) is
switched off until keys are allowed for its library (IW-LIB-8).

Pure and wx-free.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import replace

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.core.expansion.conflicts import plain_triggers
from quill.core.expansion.keys import has_keys
from quill.core.expansion.libraries.content import LibraryContent
from quill.core.expansion.libraries.store import Subscription

__all__ = [
    "LIBRARY_ID_PREFIX",
    "copy_to_mine",
    "held_back",
    "is_library_entry",
    "layer_entries",
    "layered_library",
    "library_entry_id",
    "subscription_of",
]

LIBRARY_ID_PREFIX = "library:"

Layer = tuple[Subscription, LibraryContent]


def library_entry_id(sub_id: str, entry_id: str) -> str:
    return f"{LIBRARY_ID_PREFIX}{sub_id}:{entry_id}"


def is_library_entry(entry: object) -> bool:
    """Whether *entry* came from a subscription (and so may not be edited)."""
    return str(getattr(entry, "id", "") or "").startswith(LIBRARY_ID_PREFIX)


def subscription_of(entry: object) -> str:
    """The subscription id an entry came from; ``""`` for one of your own."""
    entry_id = str(getattr(entry, "id", "") or "")
    if not entry_id.startswith(LIBRARY_ID_PREFIX):
        return ""
    return entry_id[len(LIBRARY_ID_PREFIX) :].split(":", 1)[0]


def held_back(entry: Abbreviation, sub: Subscription) -> bool:
    """Whether a library entry stays off because it presses keys or waits."""
    return not sub.allow_keys and has_keys(entry.expansion)


def layer_entries(sub: Subscription, content: LibraryContent) -> list[Abbreviation]:
    """The library's entries as they join yours: read-only copies, grouped.

    An entry with no group of its own is listed under the library's name, so
    Quick Insert and the Groups window say where it came from -- and a whole
    library can be switched off as a group like any other.
    """
    group = content.manifest.name
    return [
        replace(
            entry,
            id=library_entry_id(sub.id, entry.id),
            category=entry.category or group,
            enabled=entry.enabled and not held_back(entry, sub),
            usage_count=0,
            last_used="",
        )
        for entry in content.entries
    ]


def _keys(entry: Abbreviation) -> set[str]:
    return {trigger.casefold() for trigger in plain_triggers(entry)}


def layered_library(user: AbbreviationLibrary, layers: Sequence[Layer]) -> AbbreviationLibrary:
    """*user* followed by each layer's entries that no earlier layer answers.

    Returns a new library and never modifies *user*; the result is for
    matching and must never be saved.
    """
    if not layers:
        return user
    taken: set[str] = set()
    for entry in user.abbreviations:
        taken |= _keys(entry)
    joined = list(user.abbreviations)
    for sub, content in layers:
        for entry in layer_entries(sub, content):
            keys = _keys(entry)
            # A pattern trigger has no literal text to compare; it joins as is.
            if keys and keys & taken:
                continue
            taken |= keys
            joined.append(entry)
    library = AbbreviationLibrary(version=user.version, abbreviations=joined)
    library.disabled_groups = list(user.disabled_groups)
    return library


def copy_to_mine(entry: Abbreviation, library: AbbreviationLibrary) -> Abbreviation:
    """An editable copy of a library entry, added to *library* (the caller saves).

    The copy is yours, so it is first in the order and wins over the original
    from then on. It is switched on even when the original was held back for
    its keys: copying it is the choice to have it.
    """
    copy = replace(
        entry,
        id=str(uuid.uuid4()),
        enabled=True,
        usage_count=0,
        last_used="",
    )
    library.abbreviations.append(copy)
    return copy
