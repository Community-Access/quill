"""Cast archive and hidden-row verbs, with restoration instead of deletion."""

from __future__ import annotations

from typing import Any

from quill.core.podcasts import archive_arrange as model
from quill.ui.podcasts.place_shortcuts import _choose


def _title(library: Any, key: str) -> str:
    kind, _, ident = key.partition(":")
    if kind == "show":
        show = library.find_show(ident)
        return show.title if show else "Unavailable podcast"
    if kind == "episode":
        show_id, _, guid = ident.partition("\x00")
        show = library.find_show(show_id)
        episode = next((ep for ep in show.episodes if ep.guid == guid), None) if show else None
        return episode.title if episode else "Unavailable episode"
    folder = next((f for f in (*library.folders, *library.inbox_folders) if f.id == ident), None)
    return folder.name if folder else "Unavailable folder"


def run_archive(host: Any, command: str, area: str) -> None:
    import wx

    from quill.ui.dialog_contract import show_message_box

    library = host._podcast_library
    scope = host._current_place
    if command in ("restore_archive", "restore_hidden"):
        archive = command == "restore_archive"
        keys = (
            ["show:" + s.id for s in library.shows if s.id in model.archived(library)]
            if archive
            else sorted(model.hidden(library, scope))
        )
        if not keys:
            raise ValueError(
                "There are no archived podcasts." if archive else "No hidden rows in this place."
            )
        title = "Restore Archived Podcast" if archive else "Restore Hidden Row"
        index = _choose(
            host.frame, title, "Choose a row to restore:", [_title(library, key) for key in keys]
        )
        if index is None:
            return
        if host._podcast_library is not library or host._current_place != scope:
            raise ValueError("The place changed. Choose the row again.")
        if archive:
            model.set_archived(library, keys[index][5:], False)
        else:
            model.set_hidden(library, scope, keys[index], False)
        host._save_podcast_library(refresh_now=True)
        host._announce(f"Restored {_title(library, keys[index])}.")
        return
    if command == "show_hidden":
        count = len(model.hidden(library, scope))
        if not count:
            raise ValueError("No rows hidden from this place.")
        showing = model.toggle_show_hidden(library, scope)
        host._save_podcast_library(refresh_now=True)
        host._announce(f"{count} hidden row(s) {'shown' if showing else 'hidden'}.")
        return
    selected = (
        host._selected_tree_data()
        if area == "tree"
        else host._list_selected_data()
        if area == "list"
        else None
    )
    if not selected:
        raise ValueError("Choose a row in the place first.")
    kind, ident = selected[:2]
    show_id = ident.partition("\x00")[0] if kind == "episode" else ident if kind == "show" else ""
    if command == "archive_show":
        show = library.find_show(show_id)
        if show is None or not any(s.id == show_id for s in library.shows):
            raise ValueError("Choose a followed podcast first.")
        answer = show_message_box(
            f"Archive {show.title}? Cast hides it from ordinary places. "
            "You still follow it, and its downloads and progress remain. Arrange can restore it.",
            "Archive Podcast",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            host.frame,
            announce=host._announce,
        )
        if answer != wx.YES:
            return
        if host._podcast_library is not library:
            raise ValueError("The library changed. Choose the podcast again.")
        model.set_archived(library, show_id, True)
        host._save_podcast_library(refresh_now=True)
        host._announce(f"Archived {show.title}.")
        return
    if scope == "new_episodes" and show_id:
        key = f"show:{show_id}"
    elif scope == "inbox" and kind in ("inbox_folder", "inbox_browse_folder", "episode", "show"):
        key = f"{kind}:{ident}"
    elif kind in ("show", "episode"):
        key = f"{kind}:{ident}"
    else:
        raise ValueError("Choose a podcast, episode, or Inbox folder.")
    model.set_hidden(library, scope, key, True)
    host._save_podcast_library(refresh_now=True)
    host._announce("Hidden from this place. Restore Hidden Row brings it back.")
