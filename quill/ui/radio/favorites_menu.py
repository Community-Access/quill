"""The Manage Favorites row menu -- station rows and folder rows.

Extracted from ``favorites_manager_dialog`` under GATE-11 when folder rows
gained actions of their own. The seam is a real one: this module is entirely
about *what a row offers*, and the dialog it came out of is about a tree that
refreshes in place without losing the cursor, which is the delicate part.

**A folder is a place you listen from.** Radio has had folders on favorites for
a long time and never had a single action on one, so filing forty stations into
"News" organised the list and did nothing for the listening. Play All, Shuffle
and Export close that. There is deliberately no folder-settings item: a station
has far fewer per-item settings than a podcast and there is nothing worth
batch-applying.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.radio import favorites_details

__all__ = ["entries_for", "popup"]


def _selected_folder(dialog: Any) -> str:
    selected = dialog._selected()
    return selected[1] if selected is not None and selected[0] == "folder" else ""


def _folder_host(dialog: Any) -> Any:
    """Where the folder queue lives, and what speaks.

    The app frame when there is one, because Next and Previous have to keep
    working after the window closes; the dialog itself otherwise, which is the
    embedded case where there is no frame to hand over to.
    """
    host = getattr(dialog, "_host", None)
    return host if host is not None else dialog


def _play_folder(dialog: Any, *, shuffle: bool) -> None:
    from quill.ui.radio import favorite_folder_actions

    folder = _selected_folder(dialog)
    if not folder:
        return
    favorite_folder_actions.play_folder(
        _folder_host(dialog),
        folder,
        store=dialog._store,
        controller=dialog._controller,
        shuffle=shuffle,
    )
    dialog._on_selection_changed()


def _export_folder(dialog: Any) -> None:
    from quill.ui.radio import favorite_folder_actions

    folder = _selected_folder(dialog)
    if not folder:
        return
    favorite_folder_actions.export_folder(_folder_host(dialog), folder, store=dialog._store)


def entries_for(dialog: Any) -> list[tuple[str, Callable[[], None]]]:
    """The menu for whatever is selected, or [] when nothing is."""
    selected = dialog._selected()
    if selected is None:
        return []
    if selected[0] == "station":
        entries: list[tuple[str, Callable[[], None]]] = [
            ("&Play", dialog._on_play),
            ("Rena&me Station...\tF2", dialog._on_rename_station),
            ("&Remove...\tDelete", dialog._on_remove),
            ("Move &Up", lambda: dialog._on_move(-1)),
            ("Move &Down", lambda: dialog._on_move(1)),
            ("&Mark for Move", dialog._on_mark),
            ("Move to F&older...", dialog._on_move_to_folder),
            # The note is read back in the details pane below the tree, so the
            # only thing missing here was a way to write one without going
            # back to the browse window to find the same station again.
            ("&Note to Self...", lambda: favorites_details.edit_note(dialog)),
            # Words a search should find it by: a team, a show, your own label.
            ("Edit Station &Tags...", lambda: favorites_details.edit_tags(dialog)),
            (
                "Edit &Website...",
                lambda: _edit_website(dialog),
            ),
        ]
        if dialog._marked_key is not None:
            entries.insert(5, ("Move &Above", lambda: dialog._on_move_marked(True)))
            entries.insert(6, ("Move Be&low", lambda: dialog._on_move_marked(False)))
        from quill.core.radio.followed_playlists import source_url
        from quill.core.radio.guarded_favorites import addresses

        favorite = dialog._selected_favorite()
        if favorite is not None and (pair := addresses(favorite.station)) is not None:
            host = _folder_host(dialog)
            from quill.core.radio.guarded_favorites import playable
            from quill.ui.radio.followed_playlist_commands import information

            if (station := playable(favorite.station, label=favorite.display_label)) is not None:
                entries.insert(1, ("Station Information...", lambda: information(host, station)))
            if not any(source_url(row.station) == pair[0] for row in dialog._store.favorites):
                from quill.ui.radio.followed_playlist_commands import follow

                entries.append((
                    "Add Playlist to Favorites...",
                    lambda: follow(host, source=pair[0]),
                ))
        # A system-wide key for this station (xradio2 4.9): standalone Quill
        # Radio only, where the keys are registered (favorite_hotkeys_ui).
        host = _folder_host(dialog)
        if getattr(host, "_favorite_hotkey_ids", None) is not None:
            entries.append(("S&ystem-Wide Key...", lambda: _choose_key(dialog, host)))
        # Mark for Deleting / Remove N Marked / Clear Marks (xradio2 4.10).
        from quill.ui.radio import favorites_marks

        return favorites_marks.dialog_menu_entries(dialog, entries)
    return [
        ("&Play All in Folder", lambda: _play_folder(dialog, shuffle=False)),
        ("&Shuffle Folder", lambda: _play_folder(dialog, shuffle=True)),
        ("&Export This Folder...", lambda: _export_folder(dialog)),
        ("Rena&me Folder...\tF2", dialog._on_rename_folder),
        ("&Delete Folder...", dialog._on_delete_folder),
    ]


def _choose_key(dialog: Any, host: Any) -> None:
    favorite = dialog._selected_favorite()
    if favorite is None:
        return
    from quill.ui.radio import favorite_hotkeys_ui

    favorite_hotkeys_ui.choose_key(host, favorite, parent=dialog.dialog)


def _edit_website(dialog: Any) -> None:
    favorite = dialog._selected_favorite()
    if favorite is None:
        return
    from quill.ui.radio import station_website_button

    host = _folder_host(dialog)
    station_website_button.edit_website(
        host,
        favorite.station,
        parent=dialog.dialog,
    )
    dialog._on_selection_changed()


def popup(dialog: Any, _event: Any) -> list[Any]:
    """Show the row menu. Returns the id refs the caller must pin.

    They are returned rather than stored here because a menu id that is garbage
    collected while its popup can still fire gets reused, and the observable
    symptom is a random menu item closing the window. The dialog keeps them in
    an attribute *separate* from its menu-bar refs for the same reason.
    """
    import wx

    entries = entries_for(dialog)
    if not entries:
        return []
    menu = wx.Menu()
    id_refs: list[Any] = []
    for label, handler in entries:
        item_id = wx.NewIdRef()
        id_refs.append(item_id)
        menu.Append(item_id, label)
        menu.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=item_id)
    dialog._tree.PopupMenu(menu)
    menu.Destroy()
    return id_refs
