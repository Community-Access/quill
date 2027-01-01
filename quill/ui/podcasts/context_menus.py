"""The context menus of the one window (qc.md section 7), one builder per kind.

Three menus: a **place** (what the place can do as a whole), an **episode
row** in the content list (the transport pair pinned above the listener's
Quick Actions order, exactly as the Podcast Manager offered them, from the
same tables in :mod:`manager_menus`), and a **podcast row** in the Favorites
list (the Manager's show actions, in Quick Actions order, plus the
subscription's own state rows). The tree's own menu stays in
``podcasts_library_actions``.

Order matters here more than in most menus -- a listener learns "third row is
Download" -- so each builder is a function of the host that a test can call
with a fake menu and assert the labels of.
"""

from __future__ import annotations

from typing import Any

from quill.core.menu_text import unique_access_keys
from quill.core.podcasts.menu_layout import clean
from quill.ui.podcasts.feature_rows import (
    EPISODE_ACTION_AREAS,
    SHOW_ACTION_AREAS,
    area_on,
)
from quill.ui.podcasts.row_menus import Collector, assemble, popup, standard_rows_on

__all__ = [
    "episode_menu",
    "episode_row_menu",
    "place_menu",
    "place_menu_rows",
    "playlist_row_menu",
    "podcast_menu",
    "show_tree_menu",
    "tree_menu",
    "podcast_row_menu",
]


def _popup(host: Any, menu: Any) -> None:
    control = host._content.control
    try:
        control.PopupMenu(menu)
    finally:
        menu.Destroy()


def _append(host: Any, menu: Any, rows: list[tuple[str, Any]]) -> None:
    wx = host._wx
    for label, run in rows:
        if not label:
            menu.AppendSeparator()
            continue
        item = menu.Append(wx.ID_ANY, label)
        menu.Bind(wx.EVT_MENU, lambda _e, r=run: r(), item)


# -- a place ------------------------------------------------------------------- #


def place_menu_rows(host: Any, place_id: str) -> list[tuple[str, Any]]:
    """What the Applications key offers on a place, as (label, handler)."""
    rows: list[tuple[str, Any]] = []
    if place_id == "inbox":
        from quill.ui.podcasts.clear_inbox import clear_inbox

        rows.append(("&Clear Inbox...", lambda: clear_inbox(host)))
    if place_id in ("inbox", "new_episodes"):
        from quill.ui.podcasts.place_played import mark_place_played

        rows.append(("Mark &All as Played...", lambda: mark_place_played(host, place_id)))
    if place_id == "queue":
        rows.append(("&Clear Entire Queue...", host.podcast_clear_entire_queue))
        rows.append(("Play Queue &Shuffled", host.podcast_shuffle_queue))
        if area_on(host, "lineups"):
            rows.append(("Save &Lineup...", host.podcast_save_queue_lineup))
            rows.append(("Appl&y Lineup...", host.podcast_apply_queue_lineup))
        rows.append(("Arrange in the Play Queue &Window...", lambda: _open_queue_window(host)))
    if place_id == "downloads":
        rows.append(("&Pause All Downloads", host.podcast_pause_all_downloads))
        rows.append(("&Resume All Downloads", host.podcast_resume_all_downloads))
        if area_on(host, "retention"):
            rows.append(("&Free Up Space", host.podcast_free_up_space))
    if place_id == "podcasts":
        # _on_check_all_feeds is Podcasts > Refresh All Now's own handler; the
        # row named a method no frame had, so the Podcasts place had no menu.
        rows.append(("&Refresh All Now\tCtrl+F5", host._on_check_all_feeds))
        if area_on(host, "directory"):
            rows.append(("&Add Podcast...", host._podcast_open_add_dialog))
        if area_on(host, "folders"):
            rows.append(("New &Folder...", host._new_library_folder))
    if place_id == "inbox" and standard_rows_on(host):
        rows.append(("Inbox &Folder...", host.choose_inbox_folder_scope))
    if place_id == "recently_expired":
        rows.append(("Restore &All to the Queue", host._on_restore_all_expired))
    if place_id == "playlists":
        rows.append(("New &Playlist...", host._on_new_manual_playlist))
        if area_on(host, "filters"):  # smart playlists are rules, like the filters
            rows.append(("New &Smart Playlist...", host._on_new_smart_playlist))
            rows.append(("Add Starter Playlis&ts", host._on_add_starter_playlists))
    if place_id == "notifications":
        rows.append(("Mark All as &Read", host.mark_all_notices_read))
        rows.append(("Clear &List", host.clear_all_notices))
        rows.append(("&Open in a Window...", host.open_notifications))
    if place_id in (
        "inbox",
        "new_episodes",
        "continue_listening",
        "queue",
        "downloads",
        "personal_audio",
    ) and area_on(host, "customizing"):
        rows.append(("Choose Col&umns...", lambda: _open_columns(host)))
    if place_id not in ("notifications",) and area_on(host, "downloads"):
        # Edit > Copy All, on the place's own menu: its downloaded files.
        from quill.ui.podcasts.context_rows import _label

        rows.append((
            _label(host, "Copy All F&iles", "podcasts.copy_all_files", "Alt+Shift+A"),
            host.podcast_copy_all_files,
        ))
    if rows:
        rows.append(("", None))
    rows.append(("Re&name This Place...\tF2", lambda: host._on_place_rename(place_id)))
    rows.append(("&Hide This Place\tDelete", lambda: host._on_place_hide(place_id)))
    rows.append(("&Places...", host.open_places_chooser))
    # If two rows request a letter, the later row takes a free one.
    labels = unique_access_keys([label for label, _run in rows])
    return [(label, run) for label, (_old, run) in zip(labels, rows, strict=True)]


def _open_queue_window(host: Any) -> None:
    from quill.ui.podcasts.queue_row_context import open_queue_window

    open_queue_window(host)


def _open_columns(host: Any) -> None:
    from quill.ui.podcasts.list_columns_command import open_list_columns

    open_list_columns(host)


def place_menu(host: Any, place_id: str) -> None:
    from quill.ui.podcasts.arrange import append_menu

    rows = Collector()
    if place_id == "inbox":
        from quill.ui.podcasts.inbox_checked_queue import append_rows as append_checked

        append_checked(host, rows)
    _append(host, rows, place_menu_rows(host, place_id))
    append_menu(host, rows, "places")
    menu = assemble(host, "place", rows)
    if not menu.GetMenuItemCount():  # Simple keeps some places down to their list
        menu.Destroy()
        host._announce(f"Nothing to choose for {host._place_label(place_id)}. Enter opens it.")
        return
    popup(menu, host._places.box)


# -- an episode row ------------------------------------------------------------- #


def resolved_episode_actions(host: Any) -> list[Any]:
    """The selected episode's actions in the listener's Quick Actions order."""
    from quill.ui.podcasts.manager_menus import episode_actions, ordered_actions

    pair = host._selected_episode()
    if pair is None:
        return []
    show, episode = pair
    return ordered_actions(host, "episode", episode_actions(host, show, episode))


def _append_selection_items(host: Any, menu: Any, selected_count: int) -> None:
    """Select All and Invert Selection, with the list's own keys (earshot.md E5)."""
    from quill.ui.podcasts.episode_selection import invert_selection, select_all

    wx = host._wx
    total = host._episodes.GetItemCount()
    if total < 2:
        return
    if selected_count < total:
        everything = menu.Append(wx.ID_ANY, "Select &All\tCtrl+A")
        menu.Bind(wx.EVT_MENU, lambda _e: select_all(host), everything)
    invert = menu.Append(wx.ID_ANY, "In&vert Selection\tAlt+Shift+I")
    menu.Bind(wx.EVT_MENU, lambda _e: invert_selection(host), invert)
    menu.AppendSeparator()


def episode_row_menu(host: Any) -> None:
    menu = episode_menu(host)
    if menu is not None:
        popup(menu, host._content.control)


def episode_menu(host: Any, *, in_tree: bool = False) -> Any:
    """An episode's menu, the same one in a list and in the podcast tree.

    *in_tree* leaves out what needs a list: several rows at once, Select, and the
    Ctrl+number keys.
    """
    pair = host._selected_episode()
    if pair is None:
        return None
    show, episode = pair
    wx = host._wx
    rows = Collector()
    lead: tuple[str, ...] = ()
    if not in_tree and getattr(host, "_current_place", "") == "inbox":
        from quill.ui.podcasts import inbox_checked_queue, inbox_checks

        inbox_checked_queue.append_rows(host, rows)
        if inbox_checks.has_checks(host):
            lead = tuple(entry.key for entry in rows.rows)
    selected_count = 1 if in_tree else host._episodes.GetSelectedItemCount()
    if not in_tree:
        _append_selection_items(host, rows, selected_count)
        from quill.ui.podcasts import mark_episodes

        if mark_episodes.available(wx):
            mark = rows.Append(wx.ID_ANY, "Mark Episodes...")
            rows.Bind(wx.EVT_MENU, lambda _e: mark_episodes.show(host), mark)
    if selected_count > 1:
        _collect_bulk(host, rows, selected_count)
        return assemble(host, "episodes", rows, lead=lead)
    _collect_episode(host, rows, show, episode, in_tree=in_tree)
    return assemble(host, "episode", rows, lead=lead, actions="episode")


def _collect_episode(host: Any, rows: Any, show: Any, episode: Any, *, in_tree: bool) -> None:
    from quill.ui.podcasts import context_rows
    from quill.ui.podcasts.arrange import append_menu
    from quill.ui.podcasts.failure_details_copy import append_copy_details_item

    wx = host._wx
    append_menu(host, rows, "tree" if in_tree else "list")
    # These two act on the player, whichever episode the menu is for.
    play_item = rows.Append(wx.ID_ANY, "Pla&y/Pause\tCtrl+P")  # the Playback menu's keys
    stop_item = rows.Append(wx.ID_ANY, "&Stop\tCtrl+.")
    rows.Bind(wx.EVT_MENU, lambda _e: host.podcast_toggle_play_pause(), play_item)
    rows.Bind(wx.EVT_MENU, lambda _e: host.podcast_stop(), stop_item)
    queued_item = host._download_queue.get(host._download_item_id(episode))
    in_flight = queued_item is not None and queued_item.status in (
        "queued",
        "downloading",
        "paused",
    )
    pause_label = (
        "Resu&me Download"
        if (queued_item is not None and queued_item.status == "paused")
        else "Pause Do&wnload"
    )
    if in_flight or area_on(host, "downloads"):  # a running download stays stoppable
        pause_item = rows.Append(wx.ID_ANY, pause_label)
        pause_item.Enable(in_flight)
        if not in_flight:  # a dimmed item says why, like every row action below it
            from quill.core import dimmed_reason

            pause_item.SetHelp(dimmed_reason.explain(pause_label, dimmed_reason.not_downloading()))
        rows.Bind(wx.EVT_MENU, lambda _e: host._on_pause_resume_download(None), pause_item)
    # Cancel Download, Copy File, Copy Files to Folder, and Go to Podcast in a
    # list that mixes podcasts (context_rows owns the rows every menu shares).
    cross_show = in_tree or getattr(host, "_current_show", None) is None
    context_rows.append_rows(
        host, rows, context_rows.episode_rows(host, show, episode, cross_show=cross_show)
    )
    append_copy_details_item(
        rows, show, episode, queued_item, lambda text: host._announce(text), wx_module=wx
    )
    if not in_tree and getattr(host, "_current_place", "") == "recently_expired":
        restore = rows.Append(wx.ID_ANY, "&Restore to the Play Queue")
        rows.Bind(wx.EVT_MENU, lambda _e: host._on_restore_expired((show, episode)), restore)
        forget = rows.Append(wx.ID_ANY, "&Forget This One")
        rows.Bind(wx.EVT_MENU, lambda _e: host._on_forget_expired((show, episode)), forget)
    host._append_transcript_items(rows, show, episode)
    _read_takes_the_lead(rows)
    if show.feed_url and not show.is_local and area_on(host, "keep_episode"):
        # Earshot parity R3: get the file again from wherever the feed says it is.
        from quill.ui.podcasts.refresh_audio_command import refresh_episode_audio

        refresh = rows.Append(wx.ID_ANY, "Refresh Episode Audio...")
        rows.Bind(wx.EVT_MENU, lambda _e: refresh_episode_audio(host), refresh)
    rows.add_actions(
        resolved_episode_actions(host),
        context_rows.command_chords(host),
        EPISODE_ACTION_AREAS,
        direct=not in_tree,
    )
    if in_tree:  # these two find their podcast from the list's row, which is not showing
        for entry in rows.rows:
            if entry.key == "download":
                entry.run = lambda _e: host._on_library_download_episode()
            elif entry.key == "remove_download":
                entry.run = lambda _e: host._on_library_remove_episode_download()


def _read_takes_the_lead(rows: Any) -> None:
    """With a transcript already here, reading it is the everyday row."""
    by_key = {entry.key: entry for entry in rows.rows}
    read, make = by_key.get("Read Transcript..."), by_key.get("transcribe")
    if read is not None:
        read.key = "transcribe"
        if make is not None:
            make.key = "transcribe_again"


#: The start of each bulk row's words -> its place in the layout.
_BULK_KEYS = (
    ("Download", "bulk_download"),
    ("Remove", "bulk_remove"),
    ("Copy", "bulk_copy"),
    ("Hide", "bulk_hide"),
    ("File", "bulk_inbox"),
)


def _collect_bulk(host: Any, rows: Any, count: int) -> None:
    """The rows that act on the whole selection. The number is in each label."""
    start = len(rows.rows)
    host._append_bulk_episode_items(rows, count)
    _append_bulk_cast_items(host, rows, count)
    for entry in rows.rows[start:]:
        words = clean(entry.label)
        if words.endswith("to Queue"):
            entry.key = "bulk_queue"
        elif words.endswith("to Playlist..."):
            entry.key = "bulk_playlist"
        elif words.endswith("as Played"):
            entry.key = "bulk_played"
        elif words.endswith("as Unplayed"):
            entry.key = "bulk_unplayed"
        else:
            entry.key = next((key for start_, key in _BULK_KEYS if words.startswith(start_)), "")


def _append_bulk_cast_items(host: Any, menu: Any, count: int) -> None:
    """Hide and Copy for the whole selection, with the keys the list answers."""
    from quill.ui.podcasts import context_rows
    from quill.ui.podcasts.hide_episode import HIDE_KEY, hide_selected

    rows = [
        (
            context_rows._label(
                host, f"&Copy {count} Episode Files", "podcasts.copy_files", "Alt+Shift+F"
            ),
            host.podcast_copy_files,
        ),
        (f"&Hide {count} Episodes\t{HIDE_KEY}", lambda: hide_selected(host)),
    ]
    if not area_on(host, "downloads") and not any(
        episode.downloaded_path for _index, _show, episode in host._selected_rows()
    ):
        rows.pop(0)
    context_rows.append_rows(host, menu, rows)


# -- the podcast tree ------------------------------------------------------------- #


def show_tree_menu(host: Any) -> bool:
    """Open the tree row's menu. False for a row with only its own few actions."""
    ask = getattr(host, "_selected_tree_data", None)
    selected = ask() if callable(ask) else None
    if selected is None or selected[0] not in ("show", "episode", "folder"):
        return False
    menu = tree_menu(host, selected)
    if menu is None:
        return False
    popup(menu, host._shows_tree)
    return True


def tree_menu(host: Any, selected: tuple[str, str]) -> Any:
    """The tree's menu for a podcast, an episode or a folder Cast itself keeps.

    None for a row it does not know, such as a publisher collection's, whose own
    rows the tree shows as they are.
    """
    from quill.ui.podcasts import collection_tree, context_rows
    from quill.ui.podcasts.arrange import append_menu

    if collection_tree.context_entries(host, selected) is not None:
        return None
    if selected[0] == "episode":
        return episode_menu(host, in_tree=True)
    if selected[0] == "show":
        return podcast_menu(host, in_tree=True)
    entries = host._library_context_entries()
    if not entries:
        return None
    rows = Collector()
    context_rows.append_rows(host, rows, entries)
    append_menu(host, rows, "tree")
    return assemble(host, "folder", rows)


# -- a podcast row (Favorites) ---------------------------------------------------- #


def playlist_row_menu(host: Any, playlist_id: str) -> None:
    """A playlist row: Open, Edit Rules (smart), Rename, Delete."""
    playlist = next((p for p in host._podcast_library.playlists if p.id == playlist_id), None)
    if playlist is None:
        return
    rows: list[tuple[str, Any]] = [
        ("&Open\tEnter", lambda: host._open_playlist_in_place(playlist_id)),
    ]
    if playlist.kind == "smart":
        rows.append(("&Edit Rules...", lambda: host._on_edit_playlist_rules(playlist)))
    rows.append(("&Rename Playlist...", lambda: host._on_rename_playlist(playlist)))
    rows.append(("&Delete Playlist...\tDelete", lambda: host._on_delete_playlist(playlist)))
    wx = host._wx
    menu = wx.Menu()
    _append(host, menu, rows)
    from quill.ui.podcasts.arrange import append_menu

    append_menu(host, menu, "list")
    _popup(host, menu)


def collection_row_menu(host: Any, selected: tuple[str, str]) -> None:
    from quill.ui.podcasts.arrange import append_menu

    menu = host._wx.Menu()
    _append(host, menu, [("&Open Collection\tEnter", lambda: host._activate_content_row(selected))])
    append_menu(host, menu, "list")
    _popup(host, menu)


def podcast_row_menu(host: Any) -> None:
    menu = podcast_menu(host)
    if menu is not None:
        popup(menu, host._content.control)


def podcast_menu(host: Any, *, in_tree: bool = False) -> Any:
    """A podcast's menu, the same one in a list and in the podcast tree."""
    from quill.ui.podcasts import context_rows
    from quill.ui.podcasts.arrange import append_menu
    from quill.ui.podcasts.manager_menus import ordered_actions, show_actions

    show = host._selected_show()
    if show is None:
        return None
    wx = host._wx
    rows = Collector()
    # Enter opens the podcast's branch in the tree, so the key is the list's alone.
    open_item = rows.Append(wx.ID_ANY, "&Open Its Episodes" + ("" if in_tree else "\tEnter"))
    rows.Bind(wx.EVT_MENU, lambda _e: host._open_show_in_place(show), open_item)
    if in_tree:
        # The tree's own handlers keep its place after a move or an unfollow.
        context_rows.append_rows(host, rows, host._library_context_entries())
    else:
        _collect_podcast_rows(host, rows, show)
    append_menu(host, rows, "tree" if in_tree else "list")
    have = {entry.key for entry in rows.rows}
    actions = ordered_actions(host, "show", show_actions(host, show))
    rows.add_actions(actions, _KEYS, SHOW_ACTION_AREAS, direct=not in_tree)
    if in_tree:
        rows.rows = _tree_rows_win(rows.rows, have)
    return assemble(host, "show", rows, actions="show")


def _words(entry: Any) -> str:
    return clean(entry.label).removesuffix("...")


def _tree_rows_win(rows: list[Any], from_tree: set[str]) -> list[Any]:
    """One row per command: the tree's own where it has one, else the table's."""
    ids = {_words(entry): entry.key for entry in rows if entry.key not in from_tree}
    for entry in rows:
        entry.key = ids.get(_words(entry), entry.key)
    words: set[str] = set()
    keys: set[str] = set()
    kept = []
    for entry in rows:  # the tree's rows come first
        text = _words(entry)
        if text in words or entry.key in keys:
            continue
        words.add(text)
        keys.add(entry.key)
        kept.append(entry)
    return kept


def _collect_podcast_rows(host: Any, rows: Any, show: Any) -> None:
    """What a podcast's menu has beyond the Quick Actions table."""
    from quill.ui.podcasts import context_rows

    wx = host._wx
    pause_label = (
        "&Resume Updates for This Podcast" if show.paused else "&Pause Updates for This Podcast"
    )
    pause_item = rows.Append(wx.ID_ANY, pause_label)
    rows.Bind(wx.EVT_MENU, lambda _e: host._on_toggle_show_paused(show), pause_item)
    # No "Check Now" here: it ran the same handler as Refresh Feed, which the
    # Quick Actions rows below already carry (and can put on a key), so one
    # menu offered the same verb twice under two names.
    if area_on(host, "feed_timer"):
        schedule_item = rows.Append(wx.ID_ANY, "Change Sc&hedule...")
        rows.Bind(wx.EVT_MENU, lambda _e: host.change_show_schedule(show), schedule_item)
    if show.feed_url and not getattr(host, "_safe_mode", False) and area_on(host, "feed_check"):
        # Feed Repair's search for this one show (repair.md); the same command
        # as the tree's and Feed Check's. W, because N is Announce New Episodes.
        from quill.ui.podcasts.feed_repair_hooks import find_new_address

        find_item = rows.Append(wx.ID_ANY, "Find Ne&w Address...")
        rows.Bind(wx.EVT_MENU, lambda _e: find_new_address(host, show), find_item)
    if area_on(host, "folders"):
        for label, run in (
            ("Cop&y to Folder...\tCtrl+Shift+Y", host._on_library_copy_to_folder),
            ("New F&older...\tCtrl+Shift+E", host._on_library_new_folder),
        ):
            item = rows.Append(wx.ID_ANY, label)
            rows.Bind(wx.EVT_MENU, lambda _e, go=run: go(), item)
    # Refresh All, Copy Downloaded Files, Copy Files to Folder, the download
    # folder and Remove All Downloads: the same rows as the tree's podcast menu.
    context_rows.append_rows(host, rows, context_rows.show_rows(host, show))


#: Cast's own keys for table rows that answer them from a selected podcast row.
_KEYS = {"refresh": "F5", "show_settings": "Ctrl+Alt+,", "move_to_folder": "Ctrl+Shift+V"}
