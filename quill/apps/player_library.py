"""The local Player library, named playlists and their shared commands."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.media.player_library import PlayerLibrary, SavedPlaylist
from quill.core.media.player_playlist import up_next_entry, up_next_item
from quill.core.media.up_next_entry import UpNextEntry

_LISTS = "Playlists"
_RECENT = "Recently Played"
_PROGRESS = "In Progress"
_FAVOURITES = "Favourites"
_FOLDERS = "Folders"


class PlayerLibraryMixin:
    _list_library: PlayerLibrary | None = None
    _switching_playlist: bool = False

    def _library_menu(self, file_menu: Any) -> None:
        import wx

        def add(menu: Any, label: str, callback: Callable[[], None]) -> None:
            key = wx.NewIdRef()
            menu.Append(key, label)
            self._keep_menu_ids(key)
            self.frame.Bind(wx.EVT_MENU, lambda _e: callback(), id=key)

        add(file_menu, "&Playlists...\tCtrl+Shift+N", lambda: self._browse_library(_LISTS))
        recent = wx.Menu()
        add(recent, "&Recently Played...\tCtrl+Alt+Shift+R", lambda: self._browse_library(_RECENT))
        add(recent, "In &Progress...\tCtrl+Alt+Shift+I", lambda: self._browse_library(_PROGRESS))
        add(recent, "&Favourites...\tCtrl+Alt+Shift+F", lambda: self._browse_library(_FAVOURITES))
        add(recent, "Fol&ders...\tCtrl+Alt+Shift+D", lambda: self._browse_library(_FOLDERS))
        add(recent, "&Toggle Favourite\tCtrl+Alt+Shift+B", self._toggle_favourite)
        add(recent, "Resume the &Last Item\tCtrl+Alt+Shift+L", self._resume_last)
        add(recent, "&Clear Recently Played...\tCtrl+Alt+Shift+Delete", self._clear_recent)
        file_menu.AppendSubMenu(recent, "&Recent")

    def _start_library(self) -> None:
        import wx

        from quill.core.paths import app_data_dir

        library = PlayerLibrary(app_data_dir())
        self._list_library = library
        if library.problem:
            wx.CallAfter(self._announce, library.problem)
        if library.current.entries:
            self._restore_playlist(library.current, play=False)

    def _playlist_record(self) -> SavedPlaylist:
        queue = self._play_queue()
        return SavedPlaylist(
            tuple(up_next_entry(item) for item in self._playlist),
            queue.shuffle,
            queue.repeat,
            tuple(queue.order),
            self._whole_book,
            self._playlist_sound,
        )

    def _save_library_playlist(self, *, detached: bool = False) -> None:
        if self._list_library is None or self._switching_playlist or self._grab is not None:
            return
        try:
            self._list_library.save_current(self._playlist_record(), detached=detached)
        except OSError:
            pass  # guarded_write exposes Retry in Activity

    def _restore_playlist(self, record: SavedPlaylist, *, play: bool) -> None:
        self._switching_playlist = True
        try:
            self._replace_playlist(
                [up_next_item(e) for e in record.entries], whole_book=record.whole_book, current=-1
            )
            self._playlist_sound = record.sound
            self._playlist_sound_changed()
            self._refresh_playlist()
            self._refresh_up_next()
            queue = self._play_queue()
            queue.shuffle, queue.repeat = record.shuffle, record.repeat
            queue.set_rows(range(len(self._playlist)))
            if record.order:
                queue.order = list(record.order)
            self._sync_order_menu()
        finally:
            self._switching_playlist = False
        if play and self._playlist:
            row = self._play_queue().order[0]
            self._playlist_view.select_rows([row])
            self._play_row(row)
        elif play:
            self._announce("This playlist is empty. Insert adds files.")

    def _library_heard(self, title: str, payload: tuple) -> None:
        if self._list_library is None or getattr(self._player, "awaiting_audio", False) is True:
            return
        entry = up_next_entry((title, payload))
        if entry.path:
            try:
                self._list_library.remember(UpNextEntry(entry.path, entry.title))
            except OSError:
                pass  # the retry reads the latest history

    def _library_location(self) -> UpNextEntry | None:
        side = self._focused_list()
        if side:
            rows = self._rows_of(side)
            if rows:
                if side == "up_next":
                    return self._up_next.entries[rows[0]]
                return up_next_entry(self._playlist[rows[0]])
        if self._up_next_playing is not None:
            return self._up_next_playing
        if 0 <= self._playlist_index < len(self._playlist):
            return up_next_entry(self._playlist[self._playlist_index])
        return None

    def _toggle_favourite(self) -> None:
        entry = self._library_location()
        if entry is None or self._list_library is None:
            self._announce("Play or select an item first.")
            return
        self._change_favourite(entry)

    def _change_favourite(self, entry: UpNextEntry) -> None:
        try:
            added = self._list_library.toggle_favourite(entry)
        except ValueError as error:
            self._announce(str(error))
            return
        except OSError:
            self._announce("Favourites could not be saved. Retry in Activity.")
            return
        verb = "Added to" if added else "Removed from"
        self._announce(f"{verb} Favourites: {entry.title}.")

    def _clear_recent(self) -> None:
        import wx

        if (
            self._list_library is not None
            and self._show_message_box(
                "Clear Recently Played? Files, lists, favourites and positions stay.",
                "Clear Recently Played",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            )
            == wx.YES
        ):
            try:
                self._list_library.clear_recent()
            except OSError:
                self._announce("Could not save your change. Retry in Activity.")
                return
            self._announce("Recently Played cleared.")

    def _resume_last(self) -> None:
        if self._list_library is None or not self._list_library.recent:
            self._announce("Nothing has been played yet.")
            return
        self._play_library_item(self._list_library.recent[0])

    def _library_entries(self, category: str) -> list[UpNextEntry]:
        lib = self._list_library
        if lib is None:
            return []
        if category == _LISTS:
            return [
                UpNextEntry(
                    name,
                    f"{name}, {len(record.entries)} items, {record.mode}"
                    + (", active" if name == lib.active else ""),
                )
                for name in lib.names
                for record in (lib.playlists[name],)
            ]
        if category == _FOLDERS:
            return [UpNextEntry(str(folder), str(folder)) for folder in lib.folders()]
        if category == _PROGRESS:
            from quill.core.media.continue_listening import from_position_store, gather
            from quill.core.media.positions import PositionStore

            rows = gather([lambda: from_position_store(PositionStore(lib.folder), lib.folder)])
            return [
                UpNextEntry(row.key, row.title, row.position_ms, in_progress=True) for row in rows
            ]
        return list(lib.favourites if category == _FAVOURITES else lib.recent)

    def _play_library_item(self, entry: UpNextEntry) -> None:
        from dataclasses import replace

        from quill.core.media.positions import PositionStore

        if self._list_library is None:
            return
        if "://" not in entry.path and not entry.position_ms:
            saved = PositionStore(self._list_library.folder).position_for(Path(entry.path))
            if saved:
                entry = replace(entry, position_ms=saved)
        item = up_next_item(entry)
        if self._play_payload(item[1], item[0], autoplay=True):
            self._replace_playlist([item], whole_book=False, current=0)
            self._now_playing.SetValue(item[0])
            self._announce(f"Playing {item[0]}")

    def _queue_library_item(self, category: str, entry: UpNextEntry, play_next: bool) -> None:
        if category == _FOLDERS:
            self._take_queue_handover([entry.path], play_next=play_next)
            return
        before = self._lists_state()
        result = self._up_next.play_next([entry]) if play_next else self._up_next.toggle(entry)
        self._up_next_result(before, result)

    def _browse_library(self, category: str) -> None:
        import wx

        from quill.ui.media.player_library_dialog import PlayerLibraryDialog

        library = self._list_library
        if library is None:
            return
        with PlayerLibraryDialog(self, category, is_playlists=category == _LISTS) as dialog:
            if self._show_modal_dialog(dialog, category) != wx.ID_OK:
                return
            entry = dialog.selected()
        if not entry:
            return
        if category == _LISTS:
            try:
                record = library.open(entry.path)
            except OSError:
                self._announce("Could not save your change. Retry in Activity.")
                return
            self._restore_playlist(record, play=True)
        elif category == _FOLDERS:
            from quill.core.media.folder_book import open_folder_book

            self._autoplay_folder = True
            try:
                if not open_folder_book(self, Path(entry.path)):
                    self._announce("That folder is empty or unavailable.")
            finally:
                self._autoplay_folder = False
        else:
            self._play_library_item(entry)
