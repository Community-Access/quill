"""Two optional links between the Inbox and the Play Queue, both off as shipped.

* **Queuing takes it out of the Inbox.** An episode the listener adds to the Play
  Queue leaves the Inbox by the route Delete uses there: it stays unplayed in its
  podcast and keeps its download. Removing it from the queue later does not put it
  back. Only the listener's own adds count. Auto-Queue New Episodes and a watched
  folder add by themselves, so those episodes stay in the Inbox: taking away one
  nobody has looked at yet could lose it.
* **Clear Inbox opens the Play Queue.** See ``quill/ui/podcasts/clear_inbox.py``.

wx-free, strict-typed.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field

from quill.core.podcasts.inbox import REMOVED_MARKER, TRIMMED_MARKER, in_inbox, inbox_key
from quill.core.podcasts.subscriptions import PodcastLibrary

LEAVE_WHEN_QUEUED = "inbox_leave_when_queued"
CLEAR_OPENS_QUEUE = "inbox_clear_opens_queue"

Key = tuple[str, str]


def is_on(library: PodcastLibrary, setting: str) -> bool:
    return getattr(library, "extra_settings", {}).get(setting) is True


@dataclass(slots=True)
class Added:
    """What one action queued, and what that took out of the Inbox."""

    queued: list[Key] = field(default_factory=list)
    #: Inbox key -> what was stored there before, so Undo can put it back.
    left: dict[str, str | None] = field(default_factory=dict)


def _queue_keys(library: PodcastLibrary) -> list[Key]:
    return [(item.show_id, item.episode_guid) for item in library.queue]


def take_out(library: PodcastLibrary, keys: Iterable[Key]) -> dict[str, str | None]:
    """Take these episodes out of the Inbox; returns what was stored for each."""
    left: dict[str, str | None] = {}
    for show_id, guid in keys:
        show = library.find_show(show_id)
        if show is None or not in_inbox(library, show):
            continue
        episode = show.find_episode(guid)
        key = inbox_key(show_id, guid)
        stored = library.inbox_assignments.get(key)
        if episode is None or not episode.unheard or stored in (REMOVED_MARKER, TRIMMED_MARKER):
            continue
        left[key] = stored
        library.inbox_assignments[key] = REMOVED_MARKER
    return left


def put_back(library: PodcastLibrary, left: dict[str, str | None]) -> None:
    """Undo a removal, except where something has changed since."""
    for key, stored in left.items():
        if library.inbox_assignments.get(key) != REMOVED_MARKER:
            continue
        if stored is None:
            del library.inbox_assignments[key]
        else:
            library.inbox_assignments[key] = stored


@contextmanager
def queued_by_listener(library: PodcastLibrary) -> Iterator[Added]:
    """Wrap a listener's own queue add; new items leave the Inbox when that is on.

    Comparing the queue before and after means every way of adding gets the same
    answer. An episode that was already queued is not an add, so it stays.
    """
    added = Added()
    if not is_on(library, LEAVE_WHEN_QUEUED):
        yield added
        return
    before = set(_queue_keys(library))
    yield added
    added.queued = [key for key in _queue_keys(library) if key not in before]
    added.left = take_out(library, added.queued)


def undo_add(library: PodcastLibrary, added: Added) -> None:
    """Take the adds back out of the queue and put the episodes back in the Inbox."""
    gone = set(added.queued)
    library.queue[:] = [
        item for item in library.queue if (item.show_id, item.episode_guid) not in gone
    ]
    put_back(library, added.left)
