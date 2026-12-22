"""Quill Radio's Favorites tree: drawing it, moving and marking stations,
its keys and context menu, details, rename, remove, folders and their order.

Moved whole out of ``RadioAppFrame`` under qc.md F-08 (2026-10-03); the host
contract is unchanged.
"""

from __future__ import annotations

from dataclasses import replace

import wx

from quill.core.arrange_presentation import NamedView
from quill.core.list_follow import land
from quill.core.radio.row_marks import RowMarks
from quill.ui.radio import dial_tuning_ui, favorites_first_task, favorites_marks
from quill.ui.radio.volume_keys import volume_chord_handled

#: The keys favorites_marks answers: "." (and the keypad's), and Delete.
_MARK_KEYS = (ord("."), wx.WXK_NUMPAD_DECIMAL, wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE)


def _tree_rows(tree: wx.TreeCtrl) -> list[tuple[tuple[str, str], wx.TreeItemId]]:
    """Every folder and station row, top to bottom, with what it holds."""
    rows: list[tuple[tuple[str, str], wx.TreeItemId]] = []

    def walk(parent: wx.TreeItemId) -> None:
        child, cookie = tree.GetFirstChild(parent)
        while child.IsOk():
            data = tree.GetItemData(child)
            if isinstance(data, tuple) and len(data) == 2:
                rows.append((data, child))
            walk(child)
            child, cookie = tree.GetNextChild(parent, cookie)

    root = tree.GetRootItem()
    if root.IsOk():
        walk(root)
    return rows


class RadioFavoritesTreeMixin:
    """The Favorites tree and its verbs; mixed into ``RadioAppFrame``."""

    #: Stations marked for deleting with "." (xradio2 4.10). Per window, never
    #: saved: a mark is a selection in progress, not a property of a station.
    _favorite_marks: RowMarks | None = None

    def _favorite_marks_set(self) -> RowMarks:
        marks = getattr(self, "_favorite_marks", None)
        if marks is None:
            marks = RowMarks()
            self._favorite_marks = marks
        return marks

    def _after_marks_changed(self, keep_key: str | None = None) -> None:
        self._save_radio_favorites()
        self._reload_favorites_tree(keep_key=keep_key)

    def _reload_favorites_tree(self, keep_key: str | None = None) -> None:
        """Rebuild the tree; the reader stays on their station or folder (FUX-06).

        By identity, folder or station alike; when it has gone, on the row that
        moved into its place rather than the top. Folders the reader closed
        stay closed. The window that made the change says what it did.
        """
        from quill.ui import app_context_help

        tree = self._favorites_tree
        # F1 also says what the selected row does now (FUX-10); asked only on F1.
        app_context_help.set_selection_help(tree, self._favorites_row_help)
        store, sort = self._radio_favorites, self._radio_history.favorites_sort
        folder_sorts = self._radio_history.folder_sort_orders
        marks = getattr(self, "_favorite_marks", None)
        show_hidden = store.views.active.show_hidden
        favorites = store.arranged_favorites(sort, folder_sorts, show_hidden=show_hidden)
        shape = (
            list(store.folders_in_display_order(sort)),
            [
                (
                    f.key,
                    f.folder,
                    favorites_marks.label_for(
                        marks,
                        f.key,
                        store.views.active.label(f.key, f.display_label),
                    ),
                )
                for f in favorites
            ],
        )
        selected = self._selected_tree_data()
        unmoved = keep_key is None or selected == ("station", keep_key)
        drawn = tree.GetCount() > 0 or not shape[1]
        if unmoved and drawn and shape == getattr(self, "_favorites_shape", None):
            return  # nothing to redraw: the reader's row is not touched, nor re-read
        self._favorites_shape = shape
        before = _tree_rows(tree)
        wanted = repr(("station", keep_key) if keep_key is not None else selected)
        keys = [repr(data) for data, _item in before]
        previous = keys.index(wanted) if wanted in keys else -1
        closed = {
            data for data, item in before if data[0] == "folder" and not tree.IsExpanded(item)
        }
        tree.DeleteAllItems()
        root = tree.AddRoot("Favorites")
        folder_items: dict[str, wx.TreeItemId] = {}

        def folder_item(path: str) -> wx.TreeItemId:
            if not path:
                return root
            existing = folder_items.get(path)
            if existing is not None:
                return existing
            parent_path, _, name = path.rpartition("/")
            item = tree.AppendItem(folder_item(parent_path), name)
            tree.SetItemData(item, ("folder", path))
            folder_items[path] = item
            return item

        for path in store.folders_in_display_order(sort):
            folder_item(path)
        for favorite in favorites:
            # "(marked)" on a row marked for deleting (favorites_marks).
            label = favorites_marks.label_for(
                getattr(self, "_favorite_marks", None),
                favorite.key,
                store.views.active.label(favorite.key, favorite.display_label),
            )
            item = tree.AppendItem(folder_item(favorite.folder), label)
            tree.SetItemData(item, ("station", favorite.key))
        tree.ExpandAll()
        after = _tree_rows(tree)
        for data, item in after:
            if data in closed:
                tree.Collapse(item)
        landing = land([repr(data) for data, _item in after], wanted, previous)
        if landing.index >= 0:
            tree.SelectItem(after[landing.index][1])
        favorites_first_task.refresh(self)  # the line before an empty tree (FUX-09)

    def _selected_tree_data(self) -> tuple[str, str] | None:
        tree = getattr(self, "_favorites_tree", None)
        if tree is None:
            return None
        item = tree.GetSelection()
        if not item.IsOk():
            return None
        data = tree.GetItemData(item)
        return data if isinstance(data, tuple) and len(data) == 2 else None

    def _selected_favorite(self):
        selected = self._selected_tree_data()
        if selected is None or selected[0] != "station":
            return None
        return self._radio_favorites.find(selected[1])

    def _favorites_row_help(self) -> str:
        """What F1 adds about the selected favorite or folder, asked only on F1."""
        from quill.core.radio import favorite_row_help as words
        from quill.ui.radio import favorites_details
        from quill.ui.radio.playback_state import RUNNING_STATES, RadioPlayerState

        selected = self._selected_tree_data()
        if selected is None:
            return ""
        if selected[0] == "folder":
            path = selected[1]
            held = sum(
                1
                for fav in self._radio_favorites.favorites
                if fav.folder == path or fav.folder.startswith(f"{path}/")
            )
            return words.folder_situation(held)
        favorite = self._selected_favorite()
        if favorite is None:
            return ""
        state = ""
        if self._favorite_is_playing(favorite):  # the station the player holds
            now = self._radio_controller.state.state
            state = (
                words.RUNNING
                if now in RUNNING_STATES
                else words.PAUSED
                if now is RadioPlayerState.PAUSED
                else words.HELD
            )
        marked_key = getattr(self, "_marked_favorite_key", None)
        marked = self._radio_favorites.find(marked_key) if marked_key else None
        return words.station_situation(
            held=state,
            marked_label=marked.display_label if marked is not None else "",
            marked_is_this=marked is not None and marked.key == favorite.key,
            note=favorites_details._note_for(favorite.station),
        )

    def _on_favorites_activated(self, event: wx.CommandEvent) -> None:
        selected = self._selected_tree_data()
        if selected is not None and selected[0] == "station":
            # Enter on a station dial tuning is passing through plays it for
            # real (quill.ui.radio.dial_tuning_ui); otherwise the usual Play.
            station = getattr(self._selected_favorite(), "station", None)
            if not dial_tuning_ui.commit(self._radio_controller, station, self._announce):
                self._play_selected_favorite()
            return
        event.Skip()  # a folder: let the tree toggle it

    def _on_favorites_key(self, event: wx.KeyEvent) -> None:
        code = event.GetKeyCode()
        if code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self._on_favorites_activated(event)
            return
        # Space on the row you are listening to pauses it. Only that row: Space
        # everywhere else in a tree belongs to the tree, and hijacking it would
        # take away a key people use to select. A podcast paused here keeps its
        # place; the old behaviour reloaded the episode from the beginning.
        if code == wx.WXK_SPACE and not (
            event.ControlDown() or event.ShiftDown() or event.AltDown()
        ):
            favorite = self._selected_favorite()
            if favorite is not None and self._favorite_is_playing(favorite):
                self._toggle_current_playback()
                return
        if code in _MARK_KEYS and favorites_marks.handle_key(
            wx,
            event,
            tree=self._favorites_tree,
            marks=RadioFavoritesTreeMixin._favorite_marks_set(self),
            store=self._radio_favorites,
            parent=self.frame,
            announce=self._announce,
            changed=self._after_marks_changed,
        ):
            return
        if code in (wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE):
            self._on_tree_remove()
            return
        if code == wx.WXK_F2:
            self._on_tree_rename()
            return
        # The tree claims Up/Down before the menu accelerator can (volume_keys).
        if volume_chord_handled(self, event, code):
            return
        # Alt+Shift+Up/Down reordering is handled in the frame char hook
        # (_on_radio_char_hook) -- Windows steals Alt+arrow for the menu before
        # a focused TreeCtrl's EVT_KEY_DOWN can see it.
        event.Skip()

    def _move_selected_favorite(self, delta: int) -> None:
        """Move the selected favorite up (-1) or down (+1) within its folder,
        only when that folder is in manual order, and speak where it landed."""
        favorite = self._selected_favorite()
        if favorite is None:
            self._announce("Select a station to move it.")
            return
        store = self._radio_favorites
        if store.presentation.rows.pinned or store.presentation.hidden:
            show_hidden = store.views.active.show_hidden
            rows = store.arrange_band(favorite.key, show_hidden=show_hidden)
            if favorite.key not in rows:
                self._announce("The folder changed. Choose the station again.")
                return
            position = rows.index(favorite.key) + 1 + delta
            if not 1 <= position <= len(rows) or not store.move_arranged(
                favorite.key, position, show_hidden=show_hidden
            ):
                self._announce("Already at the edge of its arrangement group.")
                return
            if favorite.key not in store.presentation.rows.pinned:
                self._force_favorites_manual_order()
            self._save_radio_favorites()
            self._reload_favorites_tree(keep_key=favorite.key)
            self._announce(f"{position} of {len(rows)} in its arrangement group.")
            return
        folder_sort = self._radio_history.folder_sort_orders.get(
            favorite.folder, self._radio_history.favorites_sort
        )
        switched = False
        if folder_sort != "manual":
            # Reordering is a clear intent to reorder: switch to manual order
            # (revealing the preserved hand-arranged order, announced below) and
            # move within it. No longer bakes the sorted view over the stored
            # order, which used to destroy it (#1186).
            self._force_favorites_manual_order()
            switched = True
        from quill.ui.radio.favorites_manager_dialog import move_announcement

        if not self._radio_favorites.move(favorite.key, delta=delta):
            self._announce("Already at the edge of its folder.")
            if switched:
                self._reload_favorites_tree(keep_key=favorite.key)
            return
        # Speak the new position before the tree reload re-announces the item, so
        # "Moved down, now above X" is what the listener hears.
        prefix = "Switched to manual order. " if switched else ""
        self._announce(prefix + move_announcement(self._radio_favorites, favorite.key, delta))
        self._save_radio_favorites()
        self._reload_favorites_tree(keep_key=favorite.key)

    def _move_favorite_to_position(self) -> None:
        from quill.ui.media.arrange_position import choose_position

        favorite = self._selected_favorite()
        if favorite is None:
            self._announce("Select a station to move it.")
            return
        store = self._radio_favorites
        show_hidden = store.views.active.show_hidden
        use_overlay = bool(store.presentation.rows.pinned or store.presentation.hidden)
        rows = (
            store.arrange_band(favorite.key, show_hidden=show_hidden)
            if use_overlay
            else tuple(f.key for f in store.favorites if f.folder == favorite.folder)
        )
        if favorite.key not in rows or len(rows) != len(set(rows)):
            self._announce("The folder changed. Choose the station again.")
            return
        current = rows.index(favorite.key) + 1
        position = choose_position(
            self.frame, f"{favorite.display_label} (manual order)", current, len(rows)
        )
        if position is None:
            return
        fresh = (
            store.arrange_band(favorite.key, show_hidden=show_hidden)
            if use_overlay
            else tuple(f.key for f in store.favorites if f.folder == favorite.folder)
        )
        if self._radio_favorites is not store or rows != fresh:
            self._announce("The folder changed. Choose the station again.")
            return
        changed = (
            store.move_arranged(favorite.key, position, show_hidden=show_hidden)
            if use_overlay
            else store.move_to_position(favorite.key, position)
        )
        if not changed:
            self._announce(
                f"{favorite.display_label} is already {current} of {len(rows)} in manual order."
            )
            return
        if favorite.key not in store.presentation.rows.pinned:
            self._force_favorites_manual_order()
        self._save_radio_favorites()
        self._reload_favorites_tree(keep_key=favorite.key)
        self._announce(f"{position} of {len(rows)} in its arrangement group.")

    def _toggle_favorite_pin(self) -> None:
        favorite = self._selected_favorite()
        if favorite is None:
            self._announce("Select a station first.")
            return
        store = self._radio_favorites
        if store.read_failed:
            self._announce("Favorites must load before changing the arrangement.")
            return
        store.presentation = store.presentation.toggle_pin(favorite.key)
        self._save_radio_favorites()
        self._reload_favorites_tree(keep_key=favorite.key)
        self._announce(
            "Pinned to top." if favorite.key in store.presentation.rows.pinned else "Unpinned."
        )

    def _toggle_favorite_hidden(self) -> None:
        favorite = self._selected_favorite()
        if favorite is None:
            self._announce("Select a station first.")
            return
        store = self._radio_favorites
        if store.read_failed:
            self._announce("Favorites must load before changing the arrangement.")
            return
        hidden = favorite.key not in store.presentation.hidden
        store.presentation = store.presentation.set_hidden(favorite.key, hidden)
        self._save_radio_favorites()
        self._reload_favorites_tree(keep_key=favorite.key)
        self._announce("Hidden from Favorites." if hidden else "Restored to Favorites.")

    def _apply_favorites_view(self, views, said: str, *, keep_key: str | None = None) -> None:
        store = self._radio_favorites
        if store.read_failed:
            self._announce("Favorites must load before changing the arrangement.")
            return
        store.views = views
        self._save_radio_favorites()
        self._reload_favorites_tree(keep_key=keep_key)
        self._announce(said)

    def _toggle_show_hidden_favorites(self) -> None:
        store = self._radio_favorites
        view = store.views.active
        view = replace(view, show_hidden=not view.show_hidden)
        self._apply_favorites_view(
            replace(store.views, active=view),
            "Showing hidden stations." if view.show_hidden else "Hidden stations not shown.",
        )

    def _rename_favorite_in_view(self) -> None:
        store = self._radio_favorites
        favorite = self._selected_favorite()
        if favorite is None or store.read_failed:
            self._announce("Select a loaded favorite first.")
            return
        before = store.views
        with wx.TextEntryDialog(
            self.frame,
            "Name in this view (blank restores original):",
            "Station Display Name",
            value=dict(before.active.names).get(favorite.key, favorite.display_label),
        ) as dialog:
            if self._show_modal_dialog(dialog, "Station Display Name") != wx.ID_OK:
                return
            name = dialog.GetValue()
        if (
            store is not self._radio_favorites
            or store.views != before
            or store.find(favorite.key) is None
        ):
            self._announce("Favorites changed. Choose the station again.")
            return
        self._apply_favorites_view(
            replace(before, active=before.active.rename(favorite.key, name)),
            "Display name updated.",
            keep_key=favorite.key,
        )

    def _save_favorites_view(self) -> None:
        store = self._radio_favorites
        before = store.views
        with wx.TextEntryDialog(self.frame, "Name this favorites view:", "Save View") as dialog:
            if self._show_modal_dialog(dialog, "Save View") != wx.ID_OK:
                return
            name = dialog.GetValue().strip()
        if not name:
            return
        if any(key.casefold() == name.casefold() for key, _ in before.saved):
            with wx.MessageDialog(
                self.frame,
                "Replace that saved view?",
                "Replace View",
                style=wx.YES_NO | wx.NO_DEFAULT,
            ) as dialog:
                if self._show_modal_dialog(dialog, "Replace View") != wx.ID_YES:
                    return
        if store is not self._radio_favorites or store.views != before:
            self._announce("Favorites changed. Try again.")
            return
        self._apply_favorites_view(before.save(name), "View saved.")

    def _switch_favorites_view(self) -> None:
        store = self._radio_favorites
        before = store.views
        names = [name for name, _ in before.saved]
        if not names:
            self._announce("No saved views yet.")
            return
        with wx.SingleChoiceDialog(
            self.frame, "Choose a favorites view:", "Switch View", names
        ) as dialog:
            if self._show_modal_dialog(dialog, "Switch View") != wx.ID_OK:
                return
            index = dialog.GetSelection()
        if (
            store is not self._radio_favorites
            or store.views != before
            or not 0 <= index < len(names)
        ):
            self._announce("Favorites changed. Try again.")
            return
        self._apply_favorites_view(before.restore(names[index]), "View restored.")

    def _reset_favorites_view(self) -> None:
        store = self._radio_favorites
        self._apply_favorites_view(
            replace(store.views, active=NamedView()), "Default view restored. Saved views retained."
        )

    def _force_favorites_manual_order(self) -> None:
        """Switch favorites to manual sort WITHOUT rewriting the stored order.

        Reordering from a sorted (A-Z/Z-A) view is a clear intent to hand-arrange,
        so flip the sort to manual -- which reveals the preserved stored order (the
        caller reloads the tree and announces "Switched to manual order") -- and
        then the move happens within that now-visible order. Crucially this does
        NOT bake the sorted display over the stored list: doing so silently
        destroyed a listener's hand-arranged order the first time they reordered
        from an A-Z view, with no way to recover it (#1186). The stored list is
        left untouched; only the sort setting changes.
        """
        self._radio_history.favorites_sort = "manual"
        self._radio_history.folder_sort_orders = {}
        self._save_radio_history()
        self._save_radio_favorites()

    def _on_favorites_context_menu(self, _event: object) -> None:
        from quill.ui.radio.playback_state import ACTIVE_STATES

        selected = self._selected_tree_data()
        if selected is None:
            return
        menu = wx.Menu()
        entries: list[tuple[str, object]] = []
        if selected[0] == "station":
            favorite = self._selected_favorite()
            if favorite is None:
                menu.Destroy()
                return
            playing = (
                favorite is not None
                and self._radio_controller.state.station is not None
                and self._radio_controller.state.station.stream_url == favorite.station.stream_url
                and self._radio_controller.state.state in ACTIVE_STATES
            )
            entries = [
                ("&Stop" if playing else "&Play", self._on_play_stop_context),
                ("Station &Details...", self._on_favorite_details),
                ("Edit Station &Tags...", self._on_favorite_tags),
                ("Rena&me...\tF2", self._on_tree_rename),
                # The chord already worked; the menu now says so. A shortcut
                # only a document mentions is a shortcut most listeners never
                # hear about.
                ("Move &Up\tAlt+Shift+Up", lambda: self._move_selected_favorite(-1)),
                ("Move Dow&n\tAlt+Shift+Down", lambda: self._move_selected_favorite(1)),
                ("Move to &Position...", self._move_favorite_to_position),
                (
                    "Unpin"
                    if favorite.key in self._radio_favorites.presentation.rows.pinned
                    else "Pin to Top",
                    self._toggle_favorite_pin,
                ),
                (
                    "Restore Hidden Station"
                    if favorite.key in self._radio_favorites.presentation.hidden
                    else "Hide from Favorites",
                    self._toggle_favorite_hidden,
                ),
                ("Show or Hide Hidden Stations", self._toggle_show_hidden_favorites),
                ("Station Display Name...", self._rename_favorite_in_view),
                # "F&older"/"Fold&er": Move to Folder and New Folder both said
                # &o, so one of the pair silently never answered its key.
                ("Move to F&older...", self._on_tree_move_to_folder),
                ("&Remove...\tDelete", self._on_tree_remove),
                ("New Fold&er...\tCtrl+Shift+E", self._on_new_folder),
            ]
            # Mark-and-Move (#1190): pick a station up once, then drop it above
            # or below any destination in one step -- no Alt+Shift+Up/Down 30
            # times. Mirrors the Favorites Manager's Mark for Move. "Mar&k",
            # not "&Mark": Rena&me already answers M in this menu.
            marked = getattr(self, "_marked_favorite_key", None)
            entries.append(("Mar&k for Move", self._on_mark_favorite))
            if marked is not None and (favorite is None or marked != favorite.key):
                entries.append(("Move Marked A&bove", lambda: self._on_move_marked_favorite(True)))
                entries.append(("Move Marked Belo&w", lambda: self._on_move_marked_favorite(False)))
            entries += self._favorite_mark_entries(entries)
            # A key that plays this station from anywhere (xradio2 4.9).
            entries.append(("S&ystem-Wide Key...", self._on_favorite_system_key))
            entries.append(("Manage Fa&vorites...", self.open_manage_radio_favorites))
            # QUILL Lineups. "&Add": Move &Up already answers U in this menu.
            entries.append(("&Add to Lineup...", self._on_favorite_add_to_lineup))
        else:
            entries = [
                ("Rena&me Folder...\tF2", self._on_tree_rename),
                ("&Sort This Folder...", self._on_sort_folder),
                ("&Delete Folder...", self._on_tree_remove),
                ("New F&older...\tCtrl+Shift+E", self._on_new_folder),
                ("Manage Fa&vorites...", self.open_manage_radio_favorites),
                ("Show or Hide Hidden Stations", self._toggle_show_hidden_favorites),
            ]
        id_refs = []
        for label, handler in entries:
            item_id = wx.NewIdRef()
            id_refs.append(item_id)
            menu.Append(item_id, label)
            menu.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=item_id)
        # id_refs lives on this stack until the popup and its bindings are gone.
        try:
            self._favorites_tree.PopupMenu(menu)
        finally:
            menu.Destroy()

    def _on_favorite_system_key(self) -> None:
        from quill.ui.radio import favorite_hotkeys_ui

        favorite = self._selected_favorite()
        if favorite is not None:
            favorite_hotkeys_ui.choose_key(self, favorite, parent=self.frame)

    def _favorite_mark_entries(self, entries: list) -> list:
        """Mark for Deleting and, while marks exist, Remove N Marked in place
        of the single-row Remove... -- one claimant for the Delete key."""
        marks = self._favorite_marks_set()
        if marks:
            entries[:] = [entry for entry in entries if not entry[0].startswith("&Remove...")]
        return favorites_marks.mark_menu_entries(
            marks,
            toggle=lambda: favorites_marks.toggle_selected(
                self._favorites_tree, marks, self._radio_favorites, announce=self._announce
            ),
            remove=lambda: favorites_marks.remove_and_land(
                self._favorites_tree,
                self.frame,
                self._radio_favorites,
                marks,
                announce=self._announce,
                changed=self._after_marks_changed,
            ),
            clear=lambda: (
                favorites_marks.clear_marks(marks, announce=self._announce),
                self._reload_favorites_tree(),
            ),
        )

    def _on_play_stop_context(self) -> None:
        from quill.ui.radio.playback_state import ACTIVE_STATES

        favorite = self._selected_favorite()
        if favorite is None:
            return
        state = self._radio_controller.state
        if (
            state.station is not None
            and state.station.stream_url == favorite.station.stream_url
            and state.state in ACTIVE_STATES
        ):
            self.radio_stop()
        else:
            self._radio_controller.play_station(favorite.station)
            self._announce(f"Playing {favorite.display_label}.")

    def _on_favorite_details(self) -> None:
        """Show the selected favorite's details (name, source, stream, format,
        country) in the same reviewable, copyable window the search results use,
        so a listener can arrow through them and copy -- reachable per favorite."""
        favorite = self._selected_favorite()
        if favorite is None:
            self._announce("Select a station to see its details.")
            return
        from quill.core.radio.station_tags import details_with_tags
        from quill.ui.radio.now_playing_dialog import NowPlayingDialog

        NowPlayingDialog(
            self.frame,
            details_with_tags(favorite.station.details_text, favorite.user_tags),
            self._show_modal_dialog,
            self._copy_to_clipboard,
            self._announce,
            title=f"Details: {favorite.display_name}",
            transport_host=self,
            windows=getattr(self, "_windows", None),
        ).show()

    def _on_favorite_add_to_lineup(self) -> None:
        """Add to Lineup... on the selected favorite (a station or a saved place)."""
        favorite = self._selected_favorite()
        from quill.ui.radio import lineups_commands

        lineups_commands.add_station(self, favorite.station if favorite is not None else None)

    def _on_favorite_tags(self) -> None:
        """Edit Station Tags... on the selected favorite: words a search should
        find it by ("Detroit Tigers, MLB"), kept with the favorite."""
        favorite = self._selected_favorite()
        if favorite is None:
            self._announce("Select a station to tag.")
            return
        from quill.ui.radio.station_tags_dialog import edit_station_tags

        edit_station_tags(self, favorite.station)

    def _on_mark_favorite(self) -> None:
        """Mark-and-Move step 1 (#1190): remember the selected station so a
        single Move Marked Above/Below drops it, instead of nudging one step at
        a time with Alt+Shift+Up/Down."""
        favorite = self._selected_favorite()
        if favorite is None:
            return
        self._marked_favorite_key = favorite.key
        self._announce(
            f"Marked {favorite.display_label}. Select a destination, then choose "
            "Move Marked Above or Move Marked Below from this menu."
        )

    def _on_move_marked_favorite(self, before: bool) -> None:
        """Mark-and-Move step 2 (#1190): drop the marked station directly above
        or below the currently selected one (adopting its folder)."""
        target = self._selected_favorite()
        marked_key = getattr(self, "_marked_favorite_key", None)
        if target is None or marked_key is None:
            return
        if marked_key == target.key:
            self._announce("Select a different station as the destination.")
            return
        # Reordering only makes sense in manual order; switch to it first. This
        # reveals your preserved hand-arranged order -- it never overwrites it.
        folder_sort = self._radio_history.folder_sort_orders.get(
            target.folder, self._radio_history.favorites_sort
        )
        if folder_sort != "manual":
            self._force_favorites_manual_order()
        if self._radio_favorites.move_relative_to(marked_key, target.key, before=before):
            self._marked_favorite_key = None
            self._save_radio_favorites()
            self._reload_favorites_tree(keep_key=marked_key)
            where = "above" if before else "below"
            self._announce(f"Moved {where} {target.display_label}.")
        else:
            self._announce("Could not move the marked station there.")

    def _on_tree_rename(self) -> None:
        from quill.ui.radio import favorite_actions

        selected = self._selected_tree_data()
        if selected is None:
            return
        if selected[0] == "station":
            favorite = self._selected_favorite()
            if favorite is not None and favorite_actions.rename_favorite(
                self.frame, self._radio_favorites, favorite, announce=self._announce
            ):
                self._save_radio_favorites()
                self._reload_favorites_tree(keep_key=favorite.key)
        elif favorite_actions.rename_folder_prompt(
            self.frame, self._radio_favorites, selected[1], announce=self._announce
        ):
            self._save_radio_favorites()
            self._reload_favorites_tree()

    def _on_tree_remove(self) -> None:
        from quill.ui.radio import favorite_actions

        selected = self._selected_tree_data()
        if selected is None:
            return
        if selected[0] == "station":
            favorite = self._selected_favorite()
            if favorite is not None and favorite_actions.remove_favorite(
                self.frame, self._radio_favorites, favorite, announce=self._announce
            ):
                self._save_radio_favorites()
                self._reload_favorites_tree()
        elif favorite_actions.delete_folder_prompt(
            self.frame, self._radio_favorites, selected[1], announce=self._announce
        ):
            self._save_radio_favorites()
            self._reload_favorites_tree()

    def _on_new_folder(self) -> None:
        from quill.ui.radio import favorite_actions

        selected = self._selected_tree_data()
        initial_parent = selected[1] if selected is not None and selected[0] == "folder" else ""
        if favorite_actions.create_folder_prompt(
            self.frame,
            self._radio_favorites,
            announce=self._announce,
            initial_parent=initial_parent,
        ):
            self._save_radio_favorites()
            self._reload_favorites_tree()

    def _on_sort_folder(self) -> None:
        """Give the selected folder its own sort order -- A to Z, Z to A,
        Unsorted, or follow the global default -- applied to its stations and
        remembered (per-folder override of Favorites sort order)."""
        selected = self._selected_tree_data()
        if selected is None or selected[0] != "folder":
            return
        path = selected[1]
        labels = [
            "Follow the default",
            "Ascending (A to Z)",
            "Descending (Z to A)",
            "Unsorted (manual order)",
        ]
        values: list[str | None] = [None, "az", "za", "manual"]
        current = self._radio_history.folder_sort_orders.get(path)
        with wx.SingleChoiceDialog(
            self.frame, f'Sort order for the folder "{path}":', "Sort Folder", labels
        ) as dlg:
            dlg.SetSelection(values.index(current) if current in values else 0)
            if dlg.ShowModal() != wx.ID_OK:
                return
            chosen = values[dlg.GetSelection()]
        orders = dict(self._radio_history.folder_sort_orders)
        if chosen is None:
            orders.pop(path, None)
        else:
            orders[path] = chosen
        self._radio_history.folder_sort_orders = orders
        self._save_radio_history()
        self._reload_favorites_tree()
        self._announce(f"{path}: {dict(zip(values, labels, strict=True))[chosen]}.")
