"""Player playlist file commands, shared by the menu and shell launch."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.media import player_relocation as relocation
from quill.core.media.player_playlist import item_path


class PlayerPlaylistFilesMixin:
    """Load and save an exact playlist file through the frame's playlist model."""

    # -- playlist files (File > Open Playlist, Save Playlist) --------------

    def _on_open_playlist(self, _event: Any = None) -> None:
        import wx

        from quill.core.media.playlist_files import OPEN_WILDCARD

        with wx.FileDialog(
            self.frame,
            "Open a playlist",
            wildcard=OPEN_WILDCARD,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            path = Path(picker.GetPath())
        self._load_playlist_file(path)

    def _load_playlist_file(self, path: Path) -> bool:
        """Open the exact file, whether from File > Open Playlist or the shell."""
        from quill.core.media.playlist_files import read_playlist_text

        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as error:
            self._show_message_box(f"Could not read {path.name}.\n\n{error}", "QUILL Player")
            return False
        read = read_playlist_text(text, path)
        if not read.items:
            self._announce(f"{path.name} has nothing this player can play.")
            return False
        self._replace_playlist(read.items, whole_book=False, current=-1)
        self._remember_playlist_source(path)
        self._relocation_states = {
            item_path(item): state
            for item in self._playlist
            if (state := relocation.availability(item_path(item)))
            in (relocation.MISSING, relocation.UNAVAILABLE)
        }
        self._refresh_playlist()
        if item_path(self._playlist[0]) not in self._relocation_states:
            self._play_row(0)
        skipped = f" Left out {read.skipped} unsupported references." if read.skipped else ""
        missing = (
            f" {sum(item_path(i) in self._relocation_states for i in self._playlist)} missing "
            "or unavailable; use Playlist, Relocate Missing Tracks."
            if self._relocation_states
            else ""
        )
        self._announce(f"{len(read.items)} items from {path.stem}.{skipped}{missing}")
        return True

    def _on_save_playlist(self, _event: Any = None) -> None:
        import wx

        from quill.core.media.playlist_files import SAVE_WILDCARD, write_m3u8
        from quill.core.storage import write_text_atomic

        if not self._playlist:
            self._announce("The playlist is empty.")
            return
        with wx.FileDialog(
            self.frame,
            "Save the playlist",
            wildcard=SAVE_WILDCARD,
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            path = Path(picker.GetPath())
        if path.suffix.lower() != ".m3u8":
            path = path.with_suffix(".m3u8")
        try:
            write_text_atomic(path, write_m3u8(self._playlist))
        except OSError as error:
            self._show_message_box(f"Could not save {path.name}.\n\n{error}", "QUILL Player")
            return
        self._announce(f"Playlist saved as {path.name}")
