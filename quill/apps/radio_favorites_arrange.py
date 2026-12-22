"""Extracted arrangement commands; the host owns state and widgets."""

from __future__ import annotations

from dataclasses import replace

import wx

from quill.core.arrange_presentation import NamedView


class RadioFavoritesArrangeMixin:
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
