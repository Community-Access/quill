"""Hide Episode and Show Hidden Episodes (podcastfix.md item 6).

An episode the publisher took down (a 404 or 410), or one the listener simply
never wants to see, leaves the podcast's list without being deleted or marked
played: the flag is ``PodcastEpisode.hidden``, kept across refreshes like
``played``, and ``show_policy.visible_episodes`` is the one place the episode
list honours it. Show Hidden Episodes, on the podcast's own menu, brings them
back -- it lives there because a podcast whose episodes are all hidden has no
episode row left to open a menu on.

What hiding means beyond the list (owner decision, 2026-12-14):

* **It stops counting as unplayed.** ``PodcastEpisode.unheard`` is false for a
  hidden episode, so badges, the New Episodes and Inbox totals, Play an
  Unheard Episode and Mark All as Played all pass it by. Its own ``played``
  flag is untouched, so bringing it back returns it exactly as it was.
* **It leaves the Play Queue**, and **any download waiting or running for it
  is cancelled**: a hidden episode that still played next, or still filled
  the disk, would not be hidden at all.
* **Ctrl+Z puts it back** -- in the list, and in the queue at the slot it had.
  A cancelled download is not restarted; the sentence says so.
"""

from __future__ import annotations

from typing import Any

from quill.core.podcasts.models import PodcastEpisode, PodcastShow

__all__ = [
    "HIDE_KEY",
    "hide",
    "hide_many",
    "hide_selected",
    "show_hidden",
    "unhide",
]

#: Answered by the episode list itself (places_host), as F2 is for Rename.
HIDE_KEY = "Ctrl+Delete"

#: The chooser's first row, when more than one episode is hidden.
_ALL_ROW = "All {count} hidden episodes"


def _refill(host: Any) -> None:
    """Save, then redraw whatever shows the episode.

    Cast's one window redraws the tree's badges and whichever place is open
    (``refresh_tree``) -- a place such as New Episodes has no current podcast,
    so refilling "the current show" there would empty the list. The Podcast
    Manager refills its one podcast's list.
    """
    host._on_library_changed()
    if callable(getattr(host, "_refresh_place", None)) and callable(
        getattr(host, "refresh_tree", None)
    ):
        host.refresh_tree()
        counts = getattr(host, "_refresh_place_counts", None)
        if callable(counts):
            counts()
        return
    refresh = getattr(host, "_refresh_episode_list", None)
    if callable(refresh):
        refresh()  # a cross-show view has no current podcast to refill
        return
    host._fill_episodes(getattr(host, "_current_show", None))


def _library(host: Any) -> Any:
    return getattr(host, "_library", None) or getattr(host, "_podcast_library", None)


def _take_out_of_queue(host: Any, show: PodcastShow, episode: PodcastEpisode) -> int:
    """Remove the episode from the Play Queue; its old slot, or -1."""
    library = _library(host)
    queue = getattr(library, "queue", None)
    if not isinstance(queue, list):
        return -1
    for index, item in enumerate(queue):
        if item.show_id == show.id and item.episode_guid == episode.guid:
            del queue[index]
            return index
    return -1


def _cancel_download(host: Any, show: PodcastShow, episode: PodcastEpisode) -> bool:
    """Cancel a waiting, paused or running download of the episode."""
    from quill.ui.podcasts.manager_lookups import download_id

    downloads = getattr(host, "_download_queue", None) or getattr(
        host, "_podcast_download_queue", None
    )
    if downloads is None:
        return False
    item_id = download_id(show, episode)
    lookup = getattr(downloads, "get", None)
    item = lookup(item_id) if callable(lookup) and item_id else None
    if getattr(item, "status", None) not in ("queued", "downloading", "paused"):
        return False
    cancel = getattr(downloads, "cancel_item", None)
    return bool(cancel(item_id)) if callable(cancel) else False


def _hide_one(host: Any, show: PodcastShow, episode: PodcastEpisode) -> tuple[int, bool]:
    """Set the flag and take it out of the queue and the downloads."""
    episode.hidden = True
    slot = _take_out_of_queue(host, show, episode)
    cancelled = _cancel_download(host, show, episode)
    return slot, cancelled


def _remember_undo(
    host: Any, subject: str, hidden: list[tuple[PodcastShow, PodcastEpisode, int]]
) -> bool:
    """Ctrl+Z: the episodes back in their lists, and in the queue where they were."""
    from quill.ui import undo_last_ui

    scope = getattr(host, "_arrange_scope", "")

    def _undo() -> None:
        library = _library(host)
        queue = getattr(library, "queue", None)
        from quill.core.podcasts.models import QueueItem, now_iso

        # Lowest slot first, so each insert lands where it was taken from.
        for show, episode, slot in sorted(hidden, key=lambda row: row[2]):
            episode.hidden = False
            if slot >= 0 and isinstance(queue, list):
                queue.insert(
                    min(slot, len(queue)),
                    QueueItem(show_id=show.id, episode_guid=episode.guid, added_at=now_iso()),
                )
        if scope and scope == getattr(host, "_arrange_scope", ""):
            show, episode, _ = hidden[0]
            host._arrange_keep = ("episode", f"{show.id}\x00{episode.guid}")
        _refill(host)
        if scope:
            return  # The shared Undo command reports the outcome and its caveat.
        count = len(hidden)
        host._announce(
            f"{hidden[0][1].title} is back in the list."
            if count == 1
            else f"{count} episodes are back in their lists."
        )

    remembered = undo_last_ui.remember(
        "Hide Episode",
        subject,
        "the episode in its list and the Play Queue",
        _undo,
        caveat="A cancelled download is not restarted.",
    )
    if scope and remembered:
        active = undo_last_ui.slot()
        if active:
            host._arrange_hide = (scope, active.peek())
    return remembered


def _sentence(subject: str, count: int, queued: int, cancelled: int, where: str) -> str:
    verb = "is" if count == 1 else "are"
    parts = [f"{subject} {verb} hidden"]
    if queued:
        parts.append("out of the Play Queue" if queued == count else f"{queued} out of the queue")
    if cancelled:
        parts.append(
            "its download cancelled"
            if count == 1
            else f"{cancelled} download{'s' if cancelled != 1 else ''} cancelled"
        )
    text = ", ".join(parts) + "."
    pronoun = "it" if count == 1 else "them"
    return f"{text} Show Hidden Episodes, on {where}'s menu, brings {pronoun} back."


def hide(host: Any, show: PodcastShow, episode: PodcastEpisode) -> None:
    """Take *episode* out of *show*'s list, the queue and the downloads."""
    if episode.hidden:
        return
    slot, cancelled = _hide_one(host, show, episode)
    _refill(host)
    from quill.ui import undo_last_ui

    undoable = _remember_undo(host, episode.title, [(show, episode, slot)])
    sentence = _sentence(episode.title, 1, int(slot >= 0), int(cancelled), show.title)
    host._announce(undo_last_ui.offer(sentence) if undoable else sentence)


def hide_many(host: Any, pairs: list[tuple[PodcastShow, PodcastEpisode]]) -> int:
    """Hide every episode in *pairs* (a multi-row selection); returns how many."""
    fresh = [(show, episode) for show, episode in pairs if not episode.hidden]
    if not fresh:
        return 0
    if len(fresh) == 1:
        hide(host, *fresh[0])
        return 1
    rows = []
    cancelled = 0
    for show, episode in fresh:
        slot, stopped = _hide_one(host, show, episode)
        rows.append((show, episode, slot))
        cancelled += int(stopped)
    _refill(host)
    from quill.ui import undo_last_ui

    count = len(fresh)
    shows = {show.id for show, _episode in fresh}
    where = fresh[0][0].title if len(shows) == 1 else "each podcast"
    queued = sum(1 for row in rows if row[2] >= 0)
    undoable = _remember_undo(host, f"{count} episodes", rows)
    sentence = _sentence(f"{count} episodes", count, queued, cancelled, where)
    host._announce(undo_last_ui.offer(sentence) if undoable else sentence)
    return count


def hide_selected(host: Any) -> None:
    """The list's Ctrl+Delete: hide the selected rows (or the one row)."""
    rows = getattr(host, "_selected_rows", None)
    is_list = getattr(host, "_content_is_list", None)
    in_list = is_list() if callable(is_list) else True  # Cast's tree is not the list
    selection = rows() if callable(rows) and in_list else []
    if len(selection) > 1:
        hide_many(host, [(show, episode) for _index, show, episode in selection])
        return
    pair = host._selected_episode()
    if pair is not None:
        hide(host, *pair)


def unhide(host: Any, show: PodcastShow, episodes: list[PodcastEpisode]) -> int:
    """Put *episodes* back in *show*'s list; returns how many came back."""
    back = [episode for episode in episodes if episode.hidden]
    for episode in back:
        episode.hidden = False
    if not back:
        return 0
    _refill(host)
    count = len(back)
    if count == 1:
        host._announce(f"{back[0].title} is back in {show.title}'s list.")
    else:
        host._announce(f"{count} hidden episodes are back in {show.title}'s list.")
    return count


def _choose_hidden(
    host: Any, show: PodcastShow, hidden: list[PodcastEpisode]
) -> list[PodcastEpisode] | None:
    """Which hidden episodes to bring back: all of them, or one. None on Cancel.

    A plain list, not checkboxes: the first row brings back everything, each
    row after it one episode, and Enter on it is the whole of the gesture.
    """
    import wx

    from quill.ui.dialog_contract import show_modal_dialog

    choices = [_ALL_ROW.format(count=len(hidden))] + [
        f"{episode.title}{' (' + episode.published[:10] + ')' if episode.published else ''}"
        for episode in hidden
    ]
    parent = getattr(host, "dialog", None) or getattr(host, "frame", None)
    title = "Show Hidden Episodes"
    dialog = wx.SingleChoiceDialog(  # dialog_button_contract: exempt
        parent, f"Bring back which hidden episode of {show.title}?", title, choices
    )
    try:
        dialog.SetSelection(0)
        if show_modal_dialog(dialog, title) != wx.ID_OK:
            return None
        index = dialog.GetSelection()
    finally:
        dialog.Destroy()
    if index <= 0:
        return list(hidden)
    return [hidden[index - 1]]


def show_hidden(host: Any, show: PodcastShow) -> int:
    """Show Hidden Episodes: bring back one hidden episode, or all of them.

    One hidden episode comes straight back. Several open a short list whose
    first row is all of them, so "unhide this one" and "unhide everything" are
    the same command. Returns how many came back (0 for none hidden or Cancel).
    """
    hidden = [episode for episode in show.episodes if episode.hidden]
    if not hidden:
        host._announce(f"No episode of {show.title} is hidden.")
        return 0
    chosen = hidden if len(hidden) == 1 else _choose_hidden(host, show, hidden)
    if not chosen:
        return 0
    return unhide(host, show, chosen)
