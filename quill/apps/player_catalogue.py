"""Keep a source query separate from the user's explicit choice to play."""

from __future__ import annotations

from typing import Any

from quill.core.quillins.player import PlayerContribution


class PlayerSourceMixin:
    def _run_player_source(self, row: PlayerContribution) -> None:
        from quill.core.media.player_catalogue import source_picks

        if self._tool_row(row.id) is not row or row.kind != "source":
            return
        if self._tool_busy:
            self._announce("A plugin is already running.")
            return
        wx = self._wx
        with wx.TextEntryDialog(
            self.frame, "Search words, or leave blank to browse:", "Find Plugin Tracks"
        ) as dialog:
            dialog.SetHelpText(
                "Type a name for this plugin to find. Do not type a password or private link. "
                "Enter asks the plugin for tracks. Escape cancels."
            )
            if self._show_modal_dialog(dialog, "Find Plugin Tracks") != wx.ID_OK:
                return
            query = dialog.GetValue().strip()
        if self._tool_row(row.id) is not row:
            return
        if len(query) > 160 or (query and not query.isprintable()) or "://" in query:
            self._announce("Use a short name without a link.")
            return
        self._tool_busy = True
        playlist = tuple(self._playlist)
        host = self._app_host

        def receive(raw: str) -> None:
            self._tool_busy = False
            if self._tool_row(row.id) is not row:
                return
            results = [
                pick for pick in source_picks(raw) if not pick.row or pick.row <= len(playlist)
            ]
            if not results:
                self._announce("The plugin found no playable tracks.")
                return
            with wx.SingleChoiceDialog(
                self.frame,
                "Choose a track to review:",
                "Plugin Tracks",
                [pick.label() for pick in results],
            ) as choices:
                choices.SetHelpText(
                    "Use arrows to hear each title and site or playlist row. "
                    "Press Enter to check the details before playing. Escape cancels."
                )
                if self._show_modal_dialog(choices, "Plugin Tracks") != wx.ID_OK:
                    return
                index = choices.GetSelection()
                if not 0 <= index < len(results):
                    return
            self._open_plugin_pick(row, results[index], playlist)

        def worker() -> None:
            reply = ""
            try:
                reply = host.run_player_entry(
                    row, {"query": query, "playlist_count": len(playlist)}
                )
            finally:
                wx.CallAfter(receive, reply)

        self._run_quillin_in_background(row.display_name, worker)

    def _open_plugin_pick(
        self, row: PlayerContribution, pick: Any, playlist: tuple[Any, ...]
    ) -> None:
        from quill.core.media.player_playlist import item_path

        if self._tool_row(row.id) is not row:
            return
        target = pick.url if pick.url else item_path(playlist[pick.row - 1])
        wx = self._wx
        question = f"Play {pick.title} from {row.display_name}?\n\n{target}"
        flags = wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
        if self._show_message_box(question, "Play Plugin Track", flags) != wx.YES:
            return
        if self._tool_row(row.id) is not row:
            return
        if pick.url:
            self._open_address(target, source=pick)
        elif tuple(self._playlist) == playlist:
            self._play_row(pick.row - 1)
        else:
            self._announce("The playlist changed. Ask the plugin again.")
