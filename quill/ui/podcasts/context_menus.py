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
from quill.ui.podcasts.feature_rows import area_on, tidy_separators

__all__ = [
    "episode_row_menu",
    "place_menu",
    "place_menu_rows",
    "playlist_row_menu",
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
    if place_id in ("inbox", "new_episodes"):
        rows.append(("Mark &All as Played...", host.podcast_mark_all_played))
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
    if place_id == "inbox":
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
    wx = host._wx
    menu = wx.Menu()
    from quill.ui.podcasts.arrange import append_menu
    from quill.ui.podcasts.context_rows import unique_menu_keys

    _append(host, menu, place_menu_rows(host, place_id))
    append_menu(host, menu, "places")
    tidy_separators(menu)
    unique_menu_keys(menu)
    places = host._places.box
    try:
        places.PopupMenu(menu)
    finally:
        menu.Destroy()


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
    from quill.ui.podcasts.manager_menus import build_menu

    pair = host._selected_episode()
    if pair is None:
        return
    show, episode = pair
    wx = host._wx
    menu = wx.Menu()
    from quill.core.podcasts.interface_profiles import selected

    compact = (
        bool(selected(host._podcast_library).get("compact"))
        if getattr(host, "_podcast_library", None)
        else False
    )
    more = wx.Menu() if compact else menu
    selected_count = host._episodes.GetSelectedItemCount()
    if selected_count > 1:
        host._append_bulk_episode_items(more, selected_count)
        _append_bulk_cast_items(host, more, selected_count)
    if selected_count == 1:
        from quill.ui.podcasts.arrange import append_menu

        if compact:
            from quill.ui.podcasts.my_command_menu import append_pins

            append_pins(host, menu, "list")
            append_menu(host, more, "list", include_pins=False)
        else:
            append_menu(host, menu, "list")
    _append_selection_items(host, more, selected_count)
    from quill.ui.podcasts import mark_episodes

    if mark_episodes.available(wx):
        mark = more.Append(wx.ID_ANY, "Mark Episodes...")
        menu_owner = more
        menu_owner.Bind(wx.EVT_MENU, lambda _e: mark_episodes.show(host), mark)
    # The transport pair and the download-state items act on the player and
    # the transfer, not on the episode, so they stay pinned above the
    # listener's order rather than inside it (as the Manager had them).
    play_item = menu.Append(wx.ID_ANY, "Pla&y/Pause\tCtrl+P")  # the Episode menu's keys
    stop_item = menu.Append(wx.ID_ANY, "&Stop\tCtrl+.")
    menu.Bind(wx.EVT_MENU, lambda _e: host.podcast_toggle_play_pause(), play_item)
    menu.Bind(wx.EVT_MENU, lambda _e: host.podcast_stop(), stop_item)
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
        pause_item = more.Append(wx.ID_ANY, pause_label)
        pause_item.Enable(in_flight)
        if not in_flight:  # a dimmed item says why, like every row action below it
            from quill.core import dimmed_reason

            pause_item.SetHelp(dimmed_reason.explain(pause_label, dimmed_reason.not_downloading()))
        more.Bind(wx.EVT_MENU, lambda _e: host._on_pause_resume_download(None), pause_item)
    from quill.ui.podcasts import context_rows

    # Cancel Download, Copy File, Copy Files to Folder, and Go to Podcast in a
    # list that mixes podcasts (context_rows owns the rows every menu shares).
    cross_show = getattr(host, "_current_show", None) is None
    context_rows.append_rows(
        host, more, context_rows.episode_rows(host, show, episode, cross_show=cross_show)
    )
    from quill.ui.podcasts.failure_details_copy import append_copy_details_item

    append_copy_details_item(
        more, show, episode, queued_item, lambda text: host._announce(text), wx_module=wx
    )
    if getattr(host, "_current_place", "") == "recently_expired":
        restore = menu.Append(wx.ID_ANY, "&Restore to the Play Queue")
        menu.Bind(wx.EVT_MENU, lambda _e: host._on_restore_expired((show, episode)), restore)
        forget = menu.Append(wx.ID_ANY, "&Forget This One")
        menu.Bind(wx.EVT_MENU, lambda _e: host._on_forget_expired((show, episode)), forget)
    host._append_transcript_items(menu, show, episode)
    if show.feed_url and not show.is_local and area_on(host, "keep_episode"):
        # Earshot parity R3: get the file again from wherever the feed says it is.
        from quill.ui.podcasts.refresh_audio_command import refresh_episode_audio

        refresh = more.Append(wx.ID_ANY, "Refresh Episode Audio...")
        more.Bind(wx.EVT_MENU, lambda _e: refresh_episode_audio(host), refresh)
    menu.AppendSeparator()
    actions = resolved_episode_actions(host)
    chords = context_rows.command_chords(host)
    if compact:
        everyday = {
            "play",
            "play_next",
            "add_to_queue",
            "download",
            "toggle_played",
            "show_notes",
            "chapters",
        }
        positions = {row.id: index for index, row in enumerate(actions)}
        build_menu(
            host,
            menu,
            [row for row in actions if row.id in everyday],
            chords=chords,
            positions=positions,
        )
        build_menu(
            host,
            more,
            [row for row in actions if row.id not in everyday],
            chords=chords,
            positions=positions,
        )
        tidy_separators(more)
        context_rows.unique_menu_keys(more)
        menu.AppendSubMenu(more, "&More Actions")
    else:
        build_menu(host, menu, actions, chords=chords)
    tidy_separators(menu)
    context_rows.unique_menu_keys(menu)  # the listener's order can pair any two letters
    _popup(host, menu)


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
    from quill.ui.podcasts.manager_menus import build_menu, ordered_actions, show_actions

    show = host._selected_show()
    if show is None:
        return
    wx = host._wx
    menu = wx.Menu()
    open_item = menu.Append(wx.ID_ANY, "&Open Its Episodes\tEnter")
    menu.Bind(wx.EVT_MENU, lambda _e: host._open_show_in_place(show), open_item)
    pause_label = (
        "&Resume Updates for This Podcast" if show.paused else "&Pause Updates for This Podcast"
    )
    pause_item = menu.Append(wx.ID_ANY, pause_label)
    menu.Bind(wx.EVT_MENU, lambda _e: host._on_toggle_show_paused(show), pause_item)
    # No "Check Now" here: it ran the same handler as Refresh Feed, which the
    # Quick Actions rows below already carry (and can put on a key), so one
    # menu offered the same verb twice under two names.
    if area_on(host, "feed_timer"):
        schedule_item = menu.Append(wx.ID_ANY, "Change Sc&hedule...")
        menu.Bind(wx.EVT_MENU, lambda _e: host.change_show_schedule(show), schedule_item)
    if show.feed_url and not getattr(host, "_safe_mode", False) and area_on(host, "feed_check"):
        # Feed Repair's search for this one show (repair.md); the same command
        # as the tree's and Feed Check's. W, because N is Announce New Episodes.
        from quill.ui.podcasts.feed_repair_hooks import find_new_address

        find_item = menu.Append(wx.ID_ANY, "Find Ne&w Address...")
        menu.Bind(wx.EVT_MENU, lambda _e: find_new_address(host, show), find_item)
    from quill.ui.podcasts import context_rows

    # Refresh All, Copy Downloaded Files, Copy Files to Folder, the download
    # folder and Remove All Downloads: the same rows as the tree's podcast menu.
    context_rows.append_rows(host, menu, context_rows.show_rows(host, show))
    menu.AppendSeparator()
    from quill.ui.podcasts.arrange import append_menu

    append_menu(host, menu, "list")
    build_menu(host, menu, ordered_actions(host, "show", show_actions(host, show)), chords=_KEYS)
    tidy_separators(menu)
    context_rows.unique_menu_keys(menu)
    _popup(host, menu)


#: Cast's own keys for table rows that answer them from a selected podcast row.
_KEYS = {"refresh": "F5", "show_settings": "Ctrl+Alt+,", "move_to_folder": "Ctrl+Shift+V"}
