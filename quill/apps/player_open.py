"""Player file, folder and playlist routes for menus, Explorer and the command line."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.apps.player_library import PlayerLibraryMixin
from quill.core.media.playable_formats import OPEN_WILDCARD, PLAYLISTS, FolderScan, scan_folder
from quill.core.media.player_playlist import Item

_TITLE = "QUILL Player"


def queue_held() -> bool:
    """Shift+Enter on the native picker queues the choice without replacing playback."""
    import wx

    return bool(wx.GetApp() and wx.GetKeyState(wx.WXK_SHIFT))


def _playlist_file(host: Any, path: Path) -> Any:
    from quill.core.media.playlist_files import read_playlist_text

    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        result = read_playlist_text(text, path)
    except (OSError, ValueError) as error:
        host._show_message_box(f"Could not read {path.name}.\n\n{error}", _TITLE)
        return None
    if not result.items:
        host._announce(f"{path.name} has nothing this player can play.")
        return None
    if result.chapters:
        host._register_cues(result.chapters)
    return result


class PlayerOpenMixin(PlayerLibraryMixin):
    """Keep the meaning of a file independent of where it was opened."""

    def _on_open_file(self, _event: Any = None) -> None:
        import wx

        with wx.FileDialog(
            self.frame,
            "Open media or a playlist",
            wildcard=OPEN_WILDCARD,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            path = Path(picker.GetPath())
            queue = queue_held()
        if queue:
            self._queue_inputs([path], play_next=False)
        else:
            self._open_launch_file(path)

    def _on_open_folder(self, _event: Any = None) -> None:
        import wx

        from quill.core.media.folder_book import open_folder_book

        with wx.DirDialog(self.frame, "Open a folder as a book") as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            folder = Path(picker.GetPath())
            queue = queue_held()
        if queue:
            self._take_queue_handover([str(folder)], play_next=False)
            return
        self._autoplay_folder = True
        try:
            if not open_folder_book(self, folder):
                self._show_message_box("No audio files were found in that folder.", _TITLE)
        finally:
            self._autoplay_folder = False

    def _open_playlist_path(self, path: Path) -> bool:
        result = _playlist_file(self, path)
        if result is None:
            return False
        from quill.apps.player_handoff import offer_file

        if all(kind == "load" for _title, (kind, _value) in result.items):
            answer = offer_file(self, path, online_playlist=True)
            if answer is not None:
                return answer
        self._replace_playlist(result.items, whole_book=False, current=-1, sound=result.sound)
        self._play_row(0)
        skipped = (
            f" Left out {result.skipped} that could not be found or played."
            if result.skipped
            else ""
        )
        if result.ignored_effects:
            skipped += " Could not read the playlist effects. Skipped those settings."
        self._announce(f"{len(result.items)} items from {path.stem}.{skipped}")
        return True

    def _items_from_files(self, paths: list[Path]) -> list[Item]:
        from quill.core.media.player_playlist import track_item

        items: list[Item] = []
        for path in paths:
            if path.suffix.lower() in PLAYLISTS:
                result = _playlist_file(self, path)
                if result:
                    items.extend(result.items)
            elif path.suffix.lower() not in (".mid", ".midi"):
                items.append(track_item(path))
        return items

    def _queue_inputs(self, paths: list[Path], *, play_next: bool) -> None:
        from quill.core.media.player_playlist import up_next_entry

        entries = [up_next_entry(item) for item in self._items_from_files(paths)]
        if not entries:
            return
        before = self._lists_state()
        result = self._up_next.play_next(entries) if play_next else self._up_next.add(entries)
        self._up_next_result(before, result)

    def _add_folder_contents(self, folder: Path) -> None:
        import wx

        reply = self._show_message_box(
            f"Include files in the subfolders of {folder.name}?",
            "Add Folder",
            wx.YES_NO | wx.CANCEL | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        if reply not in (wx.YES, wx.NO):
            return
        side = self._list_side()
        target = self._items_of(side)
        view = self._view_of(side)
        focus = view.GetFocusedItem()
        anchor = target[focus] if 0 <= focus < len(target) else None

        def scan(**_options: Any) -> FolderScan:
            return scan_folder(folder, recursive=reply == wx.YES)

        def add(_op: Any, found: FolderScan) -> None:
            if not found.files:
                self._announce("No playable files found." + found.summary())
                return
            current = self._items_of(side)
            at = next((i + 1 for i, item in enumerate(current) if item is anchor), len(current))
            self._insert_files(side, [str(f) for f in found.files], at, details=found.summary())

        self._task_manager.submit(
            "player-folder",
            scan,
            on_success=add,
            on_failure=lambda _op, _error: self._announce(f"Could not read {folder.name}."),
        )

    def _register_cues(self, chapters: dict[str, list[tuple[int, str]]]) -> None:
        self._cue_chapters = {**getattr(self, "_cue_chapters", {}), **chapters}

    def _show_cue_chapters(self, path: str) -> None:
        """CUE tracks are time markers in the same file, never duplicate plays of it."""
        from quill.core.speech.chapters import Chapter

        pairs = getattr(self, "_cue_chapters", {}).get(path, ())
        if not pairs:
            if getattr(self, "_cue_source", ""):
                self._cue_source = ""
                self._chapters = []
                self._chapter_nodes = []
                self._refresh_chapters()
            return
        self._cue_source = path
        self._chapters = [
            Chapter(
                i + 1,
                title,
                ms,
                pairs[i + 1][0] if i + 1 < len(pairs) else max(ms + 1, self._player.length_ms()),
            )
            for i, (ms, title) in enumerate(pairs)
        ]
        self._chapter_nodes = [(title, ("seek", ms), 1) for ms, title in pairs]
        self._player.set_chapters(self._chapters)
        self._refresh_chapters()
