"""Player playlist presentation and persistent named-view commands."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from quill.core.arrange_presentation import NamedView
from quill.core.media.player_playlist import arrangement_identity, restore_views, serialize_views


class PlayerPlaylistArrangementMixin:
    """Arrangement commands; the playlist host owns selection and playback."""

    def _toggle_playlist_arrangement(self, pin: bool) -> None:
        rows = self._selected_rows()
        if len(rows) != 1:
            self._announce("Select just one playlist item.")
            return
        keys = [str(id(item)) for item in self._playlist]
        if len(keys) != len(set(keys)):
            self._announce(
                "This playlist contains repeated row identities. Arrangement is unavailable."
            )
            return
        key = keys[rows[0]]
        view = self._playlist_views.active
        state = view.presentation
        if pin:
            state = state.toggle_pin(key)
            said = "Pinned in view." if key in state.rows.pinned else "Unpinned."
        else:
            hidden = key not in state.hidden
            state = state.set_hidden(key, hidden)
            said = "Hidden from view. Playback unchanged." if hidden else "Restored to view."
        self._playlist_views = replace(
            self._playlist_views, active=replace(view, presentation=state)
        )
        self._apply_playlist_view(rows, said)

    def _apply_playlist_view(self, rows: list[int], said: str) -> None:
        self._save_playlist_arrangement()
        self._refresh_playlist()
        self._select_playlist_rows(rows)
        self._announce(said)

    def _on_playlist_toggle_hidden(self, _event: Any = None) -> None:
        rows = self._selected_rows()
        view = self._playlist_views.active
        view = replace(view, show_hidden=not view.show_hidden)
        self._playlist_views = replace(self._playlist_views, active=view)
        self._apply_playlist_view(
            rows, "Showing hidden items." if view.show_hidden else "Hidden items not shown."
        )

    def _on_playlist_display_name(self, _event: Any = None) -> None:
        rows = self._selected_rows()
        if len(rows) != 1:
            self._announce("Select just one playlist item.")
            return
        item = self._playlist[rows[0]]
        if sum(other is item for other in self._playlist) != 1:
            self._announce("This row has an ambiguous identity.")
            return
        view = self._playlist_views.active
        name = self._prompt_text(
            "Item Display Name",
            "Name in this view (blank restores original):",
            dict(view.names).get(str(id(item)), item[0]),
        )
        if name is None:
            return
        if rows != self._selected_rows() or self._playlist[rows[0]] is not item:
            self._announce("The playlist changed. Choose the item again.")
            return
        self._playlist_views = replace(
            self._playlist_views, active=view.rename(str(id(item)), name)
        )
        self._apply_playlist_view(rows, "Display name updated. Playback unchanged.")

    def _on_playlist_save_view(self, _event: Any = None) -> None:
        import wx

        before = tuple(id(item) for item in self._playlist)
        name = self._prompt_text("Save View", "Name this playlist view:", "")
        if not name:
            return
        if any(key.casefold() == name.casefold() for key, _ in self._playlist_views.saved):
            with wx.MessageDialog(
                self.frame,
                "Replace that saved view?",
                "Replace View",
                style=wx.YES_NO | wx.NO_DEFAULT,
            ) as dialog:
                if self._show_modal_dialog(dialog, "Replace View") != wx.ID_YES:
                    return
        if before != tuple(id(item) for item in self._playlist):
            self._announce("The playlist changed. Try again.")
            return
        self._playlist_views = self._playlist_views.save(name)
        self._apply_playlist_view(self._selected_rows(), "View saved.")

    def _on_playlist_switch_view(self, _event: Any = None) -> None:
        import wx

        before = self._playlist_views
        names = [name for name, _ in before.saved]
        if not names:
            self._announce("No saved views yet.")
            return
        with wx.SingleChoiceDialog(self.frame, "Choose a view:", "Switch View", names) as dialog:
            if self._show_modal_dialog(dialog, "Switch View") != wx.ID_OK:
                return
            index = dialog.GetSelection()
        if before is not self._playlist_views or not 0 <= index < len(names):
            self._announce("The playlist view changed. Try again.")
            return
        self._playlist_views = before.restore(names[index])
        self._apply_playlist_view(self._selected_rows(), "View restored. Playback unchanged.")

    def _on_playlist_reset_view(self, _event: Any = None) -> None:
        self._playlist_views = replace(self._playlist_views, active=NamedView())
        self._apply_playlist_view(
            self._selected_rows(), "Default view restored. Saved views retained."
        )

    def _remember_playlist_source(self, path: Path) -> None:
        """Associate exact local playlist/book contents, not the current playing track."""
        self._playlist_arrangement_path = path
        self._load_playlist_arrangement()
        self._refresh_playlist()

    def _load_playlist_arrangement(self) -> None:
        import json

        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

        scope, keys = arrangement_identity(self._playlist_arrangement_path, self._playlist)
        self._playlist_arrangement_scope = scope
        if not scope:
            return
        try:
            raw = json.loads(read_device_pref(MEDIA_PLAYER_PREFS, "playlist_arrangements") or "{}")
        except (ValueError, TypeError):
            return
        if isinstance(raw, dict):
            self._playlist_views = restore_views(raw.get(scope), self._playlist, keys)

    def _save_playlist_arrangement(self) -> None:
        import json

        from quill.ui.media.output_device_apps import (
            MEDIA_PLAYER_PREFS,
            read_device_pref,
            save_device_pref,
        )

        path = getattr(self, "_playlist_arrangement_path", None)
        if path is None:
            return
        scope, keys = arrangement_identity(path, self._playlist)
        if not scope or scope != getattr(self, "_playlist_arrangement_scope", ""):
            return  # unsaved edits are session-only, not applied to the on-disk playlist
        try:
            raw = json.loads(read_device_pref(MEDIA_PLAYER_PREFS, "playlist_arrangements") or "{}")
        except (ValueError, TypeError):
            return  # preserve malformed settings instead of overwriting them
        if not isinstance(raw, dict):
            return
        raw.pop(scope, None)
        raw[scope] = serialize_views(self._playlist_views, self._playlist, keys)
        # Bound the settings size to the most recent arrangements.
        save_device_pref(
            MEDIA_PLAYER_PREFS, "playlist_arrangements", json.dumps(dict(list(raw.items())[-32:]))
        )
