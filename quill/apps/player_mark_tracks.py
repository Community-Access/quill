"""Player's reviewed batch actions. No filesystem deletion or new playback keys."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.arrange_presentation import ViewCollection
from quill.core.media.player_marks import TrackMarks, move_group
from quill.core.media.player_playlist import item_path, remove_rows


class PlayerMarkTracksMixin:
    """An explicit playlist-only marking mode; ordinary transport stays unchanged."""

    def _on_mark_tracks(self, _event: Any = None) -> None:
        import wx

        from quill.ui.media.player_mark_tracks import MarkTracksDialog

        if not self._playlist:
            self._announce("The playlist is empty.")
            return
        arrangement = getattr(self, "_playlist_views", ViewCollection()).active
        marks = TrackMarks(
            self._playlist,
            [arrangement.label(str(id(item)), item[0]) for item in self._playlist],
            [self._lengths.get(item_path(item), 0) for item in self._playlist],
        )
        dialog = MarkTracksDialog(self.frame, marks)
        try:
            if self._show_modal_dialog(dialog, "Mark Tracks") != wx.ID_OK:
                return
            action = dialog.selected_action()
        finally:
            dialog.Destroy()
        self._apply_marked_tracks(marks, action)

    def _apply_marked_tracks(self, marks: TrackMarks, action: str) -> None:
        if not marks.matches(self._playlist):
            self._announce("The playlist changed. Open Mark Tracks again.")
            return
        rows = marks.rows()
        if not rows:
            self._announce("No tracks checked.")
            return
        chosen = [self._playlist[row] for row in rows]
        current = self._playlist_index
        old_queue = list(self._play_queue().order)
        if action == "save":
            self._save_marked_tracks(chosen)
            return
        if action == "play":
            # Keep this edit undoable; the chosen playlist is now what the
            # normal transport and resume checkpoint see.
            self._edit_playlist(chosen, -1, "play checked tracks")
            self._play_queue().order = list(range(len(chosen)))
            self._continue_row = -1
            self._play_row(0)
            self._announce(
                f"Playing {len(chosen)} checked tracks only. "
                f"{self._undo_key()} restores the playlist."
            )
        elif action == "queue":
            # Insert new occurrences; existing references are not moved or
            # removed. With shuffle on, put them immediately after current
            # in the existing permutation rather than reshuffling.
            start = current + 1 if 0 <= current < len(self._playlist) else 0
            copies = [(item[0], item[1]) for item in chosen]
            items = self._playlist[:start] + copies + self._playlist[start:]
            self._edit_playlist(items, current, "queue checked tracks")
            queue = self._play_queue()
            shifted = [r if r < start else r + len(copies) for r in old_queue]
            place = shifted.index(current) + 1 if current in shifted else 0
            added = list(range(start, start + len(copies)))
            queue.order = shifted[:place] + added + shifted[place:]
            # A queued stop marker should continue through the new order.
            if getattr(self, "_continue_row", -1) >= 0:
                self._continue_row = queue.next_row(current)
            self._select_playlist_rows(added)
            self._announce(
                f"Queued {len(chosen)} checked tracks next. {self._undo_key()} removes the copies."
            )
        elif action == "move":
            self._move_marked_tracks(marks)
        elif action == "remove":
            items, new_current = remove_rows(self._playlist, rows, current)
            self._edit_playlist(items, new_current, f"remove {len(rows)} checked tracks")
            if self._play_queue().shuffle:
                self._play_queue().order = [
                    r - sum(i < r for i in rows) for r in old_queue if r not in rows
                ]
            pending = getattr(self, "_continue_row", -1)
            if pending >= 0:
                self._continue_row = (
                    -1 if pending in rows else pending - sum(r < pending for r in rows)
                )
            if items:
                self._select_playlist_rows([min(rows[0], len(items) - 1)])
            self._announce(
                f"Removed {len(rows)} playlist references, files unchanged. "
                f"{self._undo_key()} puts them back."
            )

    def _move_marked_tracks(self, marks: TrackMarks) -> None:
        from quill.ui.media.arrange_position import choose_position

        if getattr(self, "_playlist_views", ViewCollection()).active.presentation.write():
            self._announce("Clear pins and restore hidden items before changing playback order.")
            return
        rows = marks.rows()
        position = choose_position(
            self.frame,
            f"{len(rows)} checked tracks",
            min(rows[0] + 1, len(self._playlist) - len(rows) + 1),
            len(self._playlist) - len(rows) + 1,
        )
        if position is None:
            return
        if not marks.matches(self._playlist):
            self._announce("The playlist changed. Open Mark Tracks again.")
            return
        order, new_rows = move_group(len(self._playlist), rows, position - 1)
        current = self._playlist_index
        old_queue = list(self._play_queue().order)
        pending = getattr(self, "_continue_row", -1)
        self._edit_playlist(
            [self._playlist[i] for i in order],
            order.index(current) if current in order else -1,
            "move checked tracks",
        )
        if self._play_queue().shuffle:
            self._play_queue().order = [order.index(r) for r in old_queue]
        self._continue_row = order.index(pending) if pending in order else -1
        self._select_playlist_rows(new_rows)
        self._announce(
            f"{len(rows)} checked tracks moved to position {position}. "
            f"{self._undo_key()} puts them back."
        )

    def _save_marked_tracks(self, items: list) -> None:
        import wx

        from quill.core.media.playlist_files import SAVE_WILDCARD, write_m3u8
        from quill.core.storage import write_text_atomic

        if any(not item_path(item) for item in items):
            self._announce("Some checked tracks cannot be saved in this playlist format.")
            return
        # M3U8 describes media addresses, not chapter offsets. Refuse rather
        # than exporting another portion of a book as if it were the chapter.
        if any(item[1][0] == "track" and item[1][1][1] != 0 for item in items):
            self._announce("M3U8 cannot preserve chapter offsets. Choose full tracks to save.")
            return
        with wx.FileDialog(
            self.frame,
            "Save checked tracks as a new playlist",
            wildcard=SAVE_WILDCARD,
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            path = Path(picker.GetPath())
        if path.suffix.lower() != ".m3u8":
            path = path.with_suffix(".m3u8")
        # The selected name is not necessarily the final path after suffix
        # normalization. Never overwrite an existing playlist silently.
        if path.exists():
            self._announce("Choose a new playlist name. That file already exists.")
            return
        try:
            write_text_atomic(path, write_m3u8(items))
        except OSError as error:
            self._show_message_box(f"Could not save {path.name}.\n\n{error}", "QUILL Player")
            return
        self._announce(f"Saved {len(items)} checked tracks as {path.name}.")
