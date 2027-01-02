"""A listener's queue add, with its Inbox half and one Undo (Preferences > The Inbox).

Every place that queues an episode because the listener asked wraps the add in
:func:`listener_adds` and calls :func:`show_result` once it has saved. With the
setting off both do nothing, so the add is exactly what it always was.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from quill.core.podcasts.inbox_queue import Added, queued_by_listener, undo_add

__all__ = ["listener_adds", "show_result"]


@contextmanager
def listener_adds(host: Any, library: Any) -> Iterator[Added]:
    """Queue inside this; what left the Inbox goes back with one Ctrl+Z."""
    with queued_by_listener(library) as added:
        yield added
    if not added.left:
        return
    from quill.ui import undo_last_ui

    count = len(added.queued)
    subject = f"{count} episodes"
    if count == 1:
        show = library.find_show(added.queued[0][0])
        episode = show.find_episode(added.queued[0][1]) if show is not None else None
        subject = str(getattr(episode, "title", "") or "the episode")

    def undo() -> None:
        current = getattr(host, "_podcast_library", None) or getattr(host, "_library", None)
        if current is not library:
            raise ValueError("The podcast library was reloaded, so nothing was undone.")
        undo_add(library, added)
        save = getattr(host, "_save_podcast_library", None) or getattr(
            host, "_on_library_changed", None
        )
        if callable(save):
            save()
        refresh = getattr(host, "_refresh_place", None)
        if callable(refresh):
            refresh(keep=True)

    undo_last_ui.remember(
        "Add to Queue",
        subject,
        "its place in the Inbox" if len(added.left) == 1 else "their places in the Inbox",
        undo,
        caveat="Taken back out of the Play Queue",
    )


def show_result(host: Any, added: Added) -> None:
    """Redraw the Inbox after the save, so focus lands on the next episode.

    The refill does what Delete's does: the row that moved up takes the cursor,
    or the last one left when the episode was at the end.
    """
    if added.left and getattr(host, "_current_place", "") == "inbox":
        host._refresh_place(keep=True)
