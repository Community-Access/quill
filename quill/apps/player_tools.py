"""User-invoked descriptions and transport requests. No polling or unsolicited speech."""

from __future__ import annotations

from typing import Any

from quill.apps.player_catalogue import PlayerSourceMixin
from quill.core.media.player_sharing import SHARE
from quill.core.media.player_tools import FACTS, player_action, short_text, track_details
from quill.core.quillins.player import PlayerContribution


class PlayerToolsMixin(PlayerSourceMixin):
    _tool_busy = False

    def _tool_row(self, key: str) -> PlayerContribution | None:
        return next((r for r in self._active_plugins() if r.id == key), None)

    def _register_player_tools(self) -> None:
        for row in self._active_plugins():
            if row.kind in ("command", "announcer", "source"):
                self.register_command(
                    row.id,
                    row.display_name,
                    lambda r=row: self._run_player_tool(r),
                    "Ctrl+Shift+I" if row.id == FACTS else None,
                )

    def _add_player_tools(self, add: Any) -> None:
        for row in self._active_plugins():
            if row.kind == "effect" or row.id not in self._quillin_command_ids:
                continue
            label = row.display_name.replace("&", "&&")
            if row.id == FACTS:
                label = "Track &Facts\tCtrl+Shift+I"
            add(label, lambda r=row: self._run_player_tool(r), "tool:" + row.id)

    def _track_facts(self) -> None:
        row = self._tool_row(FACTS) if getattr(self, "_app_host", None) else None
        if row:
            self._run_player_tool(row)
        else:
            self._announce("Track Facts is unavailable. Check Plugins after startup.")

    def _run_player_tool(self, row: PlayerContribution) -> None:
        if row.kind == "source":
            self._run_player_source(row)
            return
        if self._tool_row(row.id) is not row or row.kind not in ("announcer", "command"):
            return
        if self._tool_busy:
            self._announce("A plugin is already running.")
            return
        player = self._player
        if not player.has_media():
            self._announce("Open a track first.")
            return
        item = player.item
        path, title = self._sound_path(), self._deck_title()
        position = player.playhead_ms()
        playlist = tuple(self._playlist) if row.kind == "command" else ()
        snapshot = {
            "position_ms": position,
            "length_ms": player.length_ms(),
            "playing": player.is_playing(),
            "playlist_count": len(playlist),
        }
        self._tool_busy = True
        host = self._app_host

        if row.id == SHARE and "://" in path:
            from quill.apps.player_sharing import stream_tags

            snapshot.update(stream_tags(player))

        def receive(reply: str, episode: Any) -> None:
            self._tool_busy = False
            if self._tool_row(row.id) is not row:
                return
            if player.item is not item or not player.has_media() or self._sound_path() != path:
                self._announce("The track changed. Try the plugin again.")
                return
            if row.id == SHARE:
                from quill.apps.player_sharing import review_share

                review_share(self, reply, episode)
                return
            if row.kind == "announcer":
                self._announce(short_text(reply, 500) or "No track details available.")
                return
            action = player_action(reply)
            if not action or not self._transport_request(*action, playlist):
                self._announce("The plugin requested an unavailable action.")

        def work() -> None:
            reply = ""
            episode = None
            try:
                context = {**track_details(path, title), **snapshot}
                if row.id == SHARE:
                    from quill.core.media.player_sharing import episode_draft
                    from quill.core.paths import app_data_dir

                    episode = episode_draft(path, position, app_data_dir())
                    if episode is not None:
                        context.update(
                            episode=True,
                            show=episode.show,
                            title=episode.title,
                            where=episode.where,
                        )
                reply = host.run_player_entry(row, context)
            finally:
                self._wx.CallAfter(receive, reply, episode)

        self._run_quillin_in_background(row.display_name, work)

    def _transport_request(self, action: str, value: int, playlist: tuple[Any, ...]) -> bool:
        player = self._player
        if action == "play":
            if not player.is_playing():
                player.play()
            self._announce("Playing")
        elif action == "pause":
            if player.is_playing():
                player.pause()
            self._announce("Paused")
        elif action == "seek" and player.length_ms() > 0 and 0 <= value < player.length_ms():
            player.seek_to(value, announce=True)
        elif (
            action == "queue" and 1 <= value <= len(playlist) and tuple(self._playlist) == playlist
        ):
            from quill.core.media.player_playlist import up_next_entry

            before = self._lists_state()
            entry = up_next_entry(playlist[value - 1])
            self._up_next_result(before, self._up_next.add([entry]))
        else:
            return False
        return True
