"""Clear Inbox: take every listed episode out of the Inbox in one step.

The end of a morning's sorting: queue what you want, then clear the rest. It uses
the same marker as Delete on one Inbox row, so nothing is marked played, no
download is deleted and the Play Queue is not touched. Only what the Inbox lists
is cleared: a View > Show choice, a typed filter or an Inbox folder leaves the
others waiting, and the question says how many. Preferences > The Inbox can make it
open the Play Queue afterwards.
"""

from __future__ import annotations

from typing import Any

__all__ = ["clear_inbox", "listed_pairs", "then_open_queue"]


def listed_pairs(host: Any) -> list[tuple[Any, Any]]:
    """The episodes the Inbox lists now, by the same rules as its own list."""
    from quill.core.podcasts import archive_arrange, library_view
    from quill.core.podcasts.filtering import filter_episodes
    from quill.core.podcasts.finish_window import window_for
    from quill.core.podcasts.inbox_browse import filter_pairs
    from quill.core.podcasts.virtual_views import virtual_view_pairs
    from quill.ui.podcasts.inbox_browse_ui import has_folder_view, query

    library = host._podcast_library
    pairs = virtual_view_pairs(library, "inbox")
    folder = getattr(host, "_place_opened_inbox_folder", "")
    if folder and getattr(host, "_current_place", "") == "inbox":
        pairs = library_view.inbox_folder_pairs(library, pairs, folder)
    else:
        pairs = list(filter_pairs(pairs, query(host)))
    # Inbox Folder Mode is a tree of everything; View > Show does not apply to it.
    mode = "all" if has_folder_view(library) else host._episode_show_filter()
    if mode != "all":
        pairs = [
            (show, episode)
            for show, episode in pairs
            if filter_episodes([episode], mode, window_seconds=window_for(library, show))
        ]
    return list(archive_arrange.pairs(library, "inbox", pairs))


def _count(number: int) -> str:
    return f"{number} episode{'' if number == 1 else 's'}"


def clear_inbox(host: Any) -> None:
    """Ask once, clear what is listed, say the result, and keep one Undo step."""
    import wx

    from quill.core.podcasts.inbox import REMOVED_MARKER, inbox_key, iter_inbox_pairs
    from quill.core.podcasts.inbox_queue import put_back
    from quill.ui import undo_last_ui
    from quill.ui.dialog_contract import show_message_box

    library = host._podcast_library
    listed = listed_pairs(host)
    others = sum(1 for _pair in iter_inbox_pairs(library)) - len(listed)
    if not listed:
        host._announce(
            f"Nothing is listed in the Inbox. {_count(others)} not shown "
            f"{'is' if others == 1 else 'are'} still waiting there."
            if others
            else "The Inbox is already empty."
        )
        return
    stay = f"\n\n{_count(others)} not shown in the list will stay in the Inbox." if others else ""
    answer = show_message_box(
        f"Clear {_count(len(listed))} from the Inbox?\n\n"
        "They stay unplayed in their podcasts. Downloads and the Play Queue do not "
        f"change.{stay}{_checked_warning(host, listed)}",
        "Clear Inbox",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        host.frame,
        announce=host._announce,
    )
    if answer != wx.YES or host._podcast_library is not library:
        return
    before: dict[str, str | None] = {}
    for show, episode in listed:
        key = inbox_key(show.id, episode.guid)
        before[key] = library.inbox_assignments.get(key)
        library.inbox_assignments[key] = REMOVED_MARKER

    def refresh() -> None:
        host._save_podcast_library()
        host._refresh_place(keep=True)
        host._refresh_place_counts()

    def undo() -> None:
        if host._podcast_library is not library:
            raise ValueError("The podcast library was reloaded, so the Inbox was not changed.")
        put_back(library, before)
        refresh()

    undo_last_ui.remember("Clear Inbox", "the Inbox", _count(len(before)), undo)
    refresh()
    said = f"Cleared {_count(len(before))} from the Inbox."
    if others:
        said += f" {_count(others)} not shown stayed."
    host._announce(undo_last_ui.offer(said + then_open_queue(host, library)))


def then_open_queue(host: Any, library: Any) -> str:
    """Open the Play Queue if Preferences asks for that after clearing; what to add."""
    from quill.core.podcasts.inbox_queue import CLEAR_OPENS_QUEUE, is_on

    if not is_on(library, CLEAR_OPENS_QUEUE):
        return ""
    if not library.queue:
        return " The Play Queue is empty, so you are still here."
    host.show_place("queue", focus=True)
    return " Now in the Play Queue."


def _checked_warning(host: Any, listed: list[tuple[Any, Any]]) -> str:
    """Checked means "I want this one", so clearing it unqueued deserves a warning."""
    from quill.ui.podcasts.inbox_checks import checked_pairs

    library = host._podcast_library
    queued = {(item.show_id, item.episode_guid) for item in library.queue}
    checked = {(show.id, episode.guid) for show, episode in checked_pairs(host)} - queued
    count = sum((show.id, episode.guid) in checked for show, episode in listed)
    if not count:
        return ""
    return (
        f"\n\nWarning: {_count(count)} you checked {'is' if count == 1 else 'are'} "
        "not in the Play Queue, and will be cleared too."
    )
