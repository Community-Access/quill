"""QUILL Player's Playlist: the list after the Deck, and what plays next.

The rows are ``self._playlist`` -- the ``(title, payload)`` list the player has
always kept for a multi-file book -- shown in :class:`~quill.ui.media.playlist_view.PlaylistView`.
What each edit does and says is decided in :mod:`quill.core.media.player_playlist`;
the play order (R shuffle, S repeat, Ctrl+V stop after current) is the shared
:class:`~quill.core.radio.play_queue.PlayQueue`, driven from
:mod:`quill.ui.media.winamp_mixin`.

Keys (player.md 4.3), on the Playlist menu so the menu teaches them: Insert
adds files, Shift+Insert a folder, Delete removes (never the file), Ctrl+Shift+1,
2 and 3 sort, Ctrl+Shift+R randomises the list. Enter plays the highlighted
row, Escape goes back to the Deck, Ctrl+A selects every row, and the
Applications key opens the row menu. The moves, cut and paste, Move To, grab
mode and undo work in both lists and are :mod:`quill.apps.player_list_edit`'s.

Up Next (player.md 10.3, :mod:`quill.apps.player_up_next`) is the second list,
straight after this one in the Tab order.

Split from :mod:`quill.apps.player` under GATE-11; the frame is ``self``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.media.list_moves import ChangeHistory
from quill.core.media.playable_formats import OPEN_WILDCARD as _OPEN_WILDCARD
from quill.core.media.playable_formats import PLAYABLE_SUFFIXES, scan_folder
from quill.core.media.player_playlist import (
    add_items,
    follow_order,
    item_path,
    place_words,
    randomised,
    remove_rows,
    sort_items,
)

__all__ = ["PLAYABLE_SUFFIXES", "PlayerPlaylistMixin"]

_ORDER_SHUFFLE_KEY = "playlist_shuffle"
_ORDER_REPEAT_KEY = "playlist_repeat"


def folder_files(folder: Path) -> list[Path]:
    """Folder books and queues use one natural order and one list of formats."""
    return scan_folder(folder).files


class PlayerPlaylistMixin:
    """The Playlist list: building it, keeping it current, and its edits."""

    frame: Any
    _player: Any
    _playlist: list
    _playlist_index: int
    _playlist_view: Any = None
    _whole_book: bool = False

    # -- building ---------------------------------------------------------

    def _build_playlist(self, parent: Any, sizer: Any) -> None:
        import wx

        from quill.ui.dpi import dip_size
        from quill.ui.media.playlist_view import PlaylistView

        # One history over the Playlist and Up Next, so a move between them is
        # one change and one Ctrl+Z (player_list_edit.py).
        self._history: ChangeHistory[Any] = ChangeHistory()
        self._lengths: dict[str, int] = {}
        self._played: set[str] = set()
        view = PlaylistView(parent)
        view.SetMinSize(dip_size(parent, -1, 110))
        view.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda e: self._play_row(e.GetIndex()))
        view.Bind(wx.EVT_CONTEXT_MENU, self._on_list_context_menu)
        view.Bind(wx.EVT_SET_FOCUS, self._on_list_focus)
        view.Bind(wx.EVT_KEY_UP, self._on_move_release)
        view.Bind(wx.EVT_KILL_FOCUS, self._on_list_blur)  # a held item goes back
        self._playlist_view = view
        sizer.Add(view, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)

    def _playlist_has_focus(self) -> bool:
        import wx

        view = self._playlist_view
        try:
            return view is not None and wx.Window.FindFocus() is view
        except Exception:  # noqa: BLE001 - no focus is not the Playlist
            return False

    # -- what the order keeps (R and S persist; Ctrl+V never does) --------

    def _order_prefs(self) -> tuple[bool, str]:
        from quill.core.radio.play_queue import normalize_repeat_mode
        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

        shuffle = read_device_pref(MEDIA_PLAYER_PREFS, _ORDER_SHUFFLE_KEY) == "on"
        repeat = normalize_repeat_mode(read_device_pref(MEDIA_PLAYER_PREFS, _ORDER_REPEAT_KEY))
        return shuffle, repeat

    def _save_order_prefs(self) -> None:
        from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, save_device_pref

        queue = self._play_queue()
        self._save_library_playlist()
        if self._list_library is not None and self._list_library.active:
            return
        save_device_pref(MEDIA_PLAYER_PREFS, _ORDER_SHUFFLE_KEY, "on" if queue.shuffle else "off")
        save_device_pref(MEDIA_PLAYER_PREFS, _ORDER_REPEAT_KEY, queue.repeat)

    # -- keeping the list current -----------------------------------------

    def _replace_playlist(
        self, items: list, *, whole_book: bool, current: int = 0, sound: Any = None
    ) -> None:
        """A new Playlist (Open File, Open Location, Open Playlist)."""
        from quill.core.media.player_sound import SoundChoice

        self._playlist_sound = sound or SoundChoice()
        self._playlist = list(items)
        self._playlist_sound_changed()
        self._playlist_index = current if items else -1
        self._whole_book = whole_book
        self._history = ChangeHistory()  # a new Playlist starts a new history
        self._cut = None
        self._play_queue().set_rows(range(len(self._playlist)))
        self._save_library_playlist(detached=True)
        self._refresh_playlist()

    def _edit_playlist(self, items: list, current: int, what: str) -> None:
        """Adopt an edited list, keeping the play order and an undo step."""
        old = self._playlist
        self._history.record(self._lists_state(), what)
        queue = self._play_queue()
        queue.order = follow_order(old, items, queue.order)
        self._playlist = list(items)
        self._playlist_sound_changed()
        self._playlist_index = current
        queue.follow(range(len(self._playlist)))
        self._whole_book = False  # an edited list is the listener's, not a book's
        self._save_library_playlist()
        self._refresh_playlist()

    def _row_status(self, row: int, path: str) -> str:
        """Cut, Playing or Paused, its place in Up Next ("Up next, 2nd"), or Played."""
        parts = ["Cut"] if self._is_cut("playlist", self._playlist[row]) else []
        from_up_next = self._up_next_playing
        if from_up_next is not None:
            playing = path == from_up_next.path
        else:
            playing = row == self._playlist_index
        if playing and self._player.has_media():
            parts.append("Playing" if self._player.is_playing() else "Paused")
        queued = self._up_next.status_words(path) if path else ""
        if queued:
            parts.append(queued)
        elif not playing and path in self._played:
            parts.append("Played")
        if sound := self._row_sound(path).status():
            parts.append(sound)
        return ", ".join(parts)

    def _refresh_playlist(self) -> None:
        """Rewrite the rows; called on every change and from the status tick."""
        view = self._playlist_view
        if view is None:
            return
        from quill.core.media.player_info import format_duration

        current_path = (
            item_path(self._playlist[self._playlist_index])
            if 0 <= self._playlist_index < len(self._playlist)
            else ""
        )
        if self._up_next_playing is not None:  # what plays is Up Next's, not this row
            current_path = self._up_next_playing.path
        if current_path and self._player.has_media():
            self._played.add(current_path)
            length = self._player.length_ms()
            if length > 0:
                self._lengths[current_path] = length
        rows = []
        for row, item in enumerate(self._playlist):
            path = item_path(item)
            length = self._lengths.get(path, 0)
            rows.append((
                item[0],
                format_duration(length) if length else "",
                self._row_status(row, path),
            ))
        view.show_rows(rows)

    # -- playing a row ----------------------------------------------------

    def _winamp_jump_to_file(self) -> None:
        """J: live title filtering with the same keyboard picker as the editor."""
        import wx

        from quill.ui.searchable_picker import choose_searchable_option

        if not self._playlist:
            self._announce("There are no tracks to jump to.")
            return
        # Include row numbers so identically titled tracks can be distinguished.
        choices = {f"{row + 1}. {item[0]}": item for row, item in enumerate(self._playlist)}

        def find(query: str) -> list[str]:
            words = query.casefold().split()
            return [label for label in choices if all(word in label.casefold() for word in words)]

        picked = choose_searchable_option(
            wx,
            self.frame,
            self._show_modal_dialog,
            {},
            title="Jump to File",
            prompt="&Find a title or row number:",
            dialog_label="Jump to File",
            initial_choices=list(choices),
            search_callback=find,
        )
        if not picked:
            return
        row = next((i for i, item in enumerate(self._playlist) if item is choices[picked]), -1)
        if row < 0:
            self._announce("That item has left the Playlist.")
            return
        self._playlist_view.select_rows([row])
        self._play_row(row)

    def _play_row(self, row: int) -> None:
        """Enter on a row: play it from its start."""
        if not 0 <= row < len(self._playlist):
            return
        title, payload = self._playlist[row]
        previous, self._playlist_index = self._playlist_index, row
        if self._play_payload(payload, title, autoplay=True):
            self._now_playing.SetValue(title)
        else:
            self._playlist_index = previous
        self._refresh_playlist()

    # -- adding -----------------------------------------------------------

    def _add_paths(self, paths: list[Path], what: str) -> None:
        new = self._items_from_files(paths)
        if not new:
            self._announce("Nothing to add.")
            return
        after = self._selected_rows()[-1] if self._selected_rows() else None
        items, rows = add_items(self._playlist, new, after=after)
        current = self._playlist_index
        if current >= 0 and after is not None and current > after:
            current += len(new)
        self._edit_playlist(items, current, what)
        self._playlist_view.select_rows(rows)
        count = len(new)
        self._announce(
            f"Added {count} {'item' if count == 1 else 'items'}, {place_words(items, rows)}"
        )

    def _on_playlist_add_files(self, _event: Any = None) -> None:
        """Insert: add files after the highlighted row."""
        import wx

        from quill.apps.player_open import queue_held

        with wx.FileDialog(
            self.frame,
            "Add files to the playlist",
            wildcard=_OPEN_WILDCARD,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST | wx.FD_MULTIPLE,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            paths = [Path(path) for path in picker.GetPaths()]
            queue = queue_held()
        if queue or self._list_side() == "up_next":
            self._queue_inputs(paths, play_next=False)
            return
        self._add_paths(paths, "add files")

    def _on_playlist_add_folder(self, _event: Any = None) -> None:
        """Shift+Insert: add a folder's playable files, in reading order."""
        import wx

        with wx.DirDialog(self.frame, "Add a folder to the playlist") as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            folder = Path(picker.GetPath())
        self._add_folder_contents(folder)

    # -- removing, moving, sorting ----------------------------------------

    def _selected_rows(self) -> list[int]:
        view = self._playlist_view
        return view.selected_rows() if view is not None else []

    def _on_playlist_remove(self, _event: Any = None) -> None:
        """Delete: off the playlist; the file itself is never touched."""
        rows = self._selected_rows()
        if not rows:
            self._announce("Nothing is selected in the playlist.")
            return
        names = self._playlist[rows[0]][0] if len(rows) == 1 else f"{len(rows)} items"
        items, current = remove_rows(self._playlist, rows, self._playlist_index)
        self._edit_playlist(items, current, f"remove of {names}")
        if items:
            self._playlist_view.select_rows([min(rows[0], len(items) - 1)])
        self._announce(f"Removed {names}. Ctrl+Z puts it back.")

    def _on_playlist_move_up(self, _event: Any = None) -> None:
        self._move_by(-1)  # in whichever list is in use (player_list_edit.py)

    def _on_playlist_move_down(self, _event: Any = None) -> None:
        self._move_by(1)

    def _reorder(self, items: list, what: str, said: str) -> None:
        playing = (
            self._playlist[self._playlist_index]
            if 0 <= self._playlist_index < len(self._playlist)
            else None
        )
        current = next((row for row, item in enumerate(items) if item is playing), -1)
        chosen = [self._playlist[row] for row in self._selected_rows()]
        self._edit_playlist(items, current, what)
        # The same items stay selected, wherever they went, so the next Delete
        # or Alt+Up acts on what the listener chose, not on what moved under it.
        rows = [row for row, item in enumerate(items) if any(item is c for c in chosen)]
        if rows:
            self._playlist_view.select_rows(rows)
        self._announce(f"{said}. Ctrl+Z puts the order back.")

    def _on_playlist_sort(self, key: str) -> None:
        if len(self._playlist) < 2:
            self._announce("There is nothing to sort.")
            return
        items, said = sort_items(self._playlist, key)
        self._reorder(items, "sort", said)

    def _on_playlist_randomise(self, _event: Any = None) -> None:
        """Ctrl+Shift+R: the list itself in a new order (shuffle play is R)."""
        if len(self._playlist) < 2:
            self._announce("There is nothing to randomise.")
            return
        self._reorder(randomised(self._playlist), "randomise", "Order randomised")

    def _on_playlist_clear(self, _event: Any = None) -> None:
        if not self._playlist:
            self._announce("The playlist is already empty.")
            return
        self._edit_playlist([], -1, "clear")
        self._announce("Playlist cleared. Ctrl+Z brings it back.")

    def _on_playlist_undo(self, _event: Any = None) -> None:
        """Ctrl+Z: one history over both lists (player_list_edit.py)."""
        self._on_list_undo()

    def _on_playlist_select_all(self) -> None:
        self._on_list_select_all()

    # -- the Book Library (Alt+L): a LibriVox book is a Playlist of sections

    def _on_open_library(self, _event: Any = None) -> None:
        import wx

        from quill.core.media import librivox
        from quill.ui.media.library_dialog import LibraryDialog

        if getattr(self, "_safe_mode", False):
            self._announce("The online Book Library is off in Safe Mode.")
            return
        dialog = LibraryDialog(
            self.frame, search_fn=lambda q: librivox.search(q), on_queue=self._queue_book
        )
        try:
            if self._show_modal_dialog(dialog, "Book Library") == wx.ID_OK:
                book = dialog.selected_book()
                if book is not None:
                    self._open_librivox_book(book)
        finally:
            dialog.Destroy()

    def _open_librivox_book(self, book: Any) -> None:
        if not book.has_audio:
            self._show_message_box("That book has no playable audio.", "QUILL Player")
            return
        self._book_path = None
        self._book_key = f"librivox:{book.book_id}"
        self._chapters = []
        self._chapter_nodes = [(s.title, ("load", s.url), 1) for s in book.sections]
        self._set_playlist_from_nodes()
        title = f"{book.title} - {book.authors}" if book.authors else book.title
        self._now_playing.SetValue(title)
        self._refresh_chapters()
        self._refresh_bookmarks()
        first = book.sections[0]
        self._playlist_index = 0
        if self._play_payload(("load", first.url), first.title, autoplay=False):
            self._announce(f"{book.title}. {len(book.sections)} sections. Press Play.")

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
        self._open_playlist_path(path)

    def _on_save_playlist(self, _event: Any = None) -> None:
        import wx

        from quill.core.media.playlist_files import SAVE_WILDCARD, playlist_file_text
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
            chosen = Path(picker.GetPath())
            selected = getattr(picker, "GetFilterIndex", lambda: 0)()
        try:
            path, text = playlist_file_text(
                self._playlist,
                chosen,
                selected=selected,
                choice=self._playlist_sound,
                state=self._sound_state,
            )
        except ValueError as error:
            self._announce(str(error))
            return
        if path != chosen and path.exists():
            if (
                self._show_message_box(
                    f"Replace the existing playlist {path.name}?",
                    "Save Playlist",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                )
                != wx.YES
            ):
                return
        try:
            write_text_atomic(path, text)
        except OSError as error:
            self._show_message_box(f"Could not save {path.name}.\n\n{error}", "QUILL Player")
            return
        self._announce(f"Playlist saved as {path.name}")

    # -- the row menu (Applications key, Shift+F10) ------------------------

    def _on_row_file_info(self) -> None:
        rows = self._selected_rows()
        if rows and rows[0] != self._playlist_index:
            from quill.apps.player_deck import _file_lines

            path = item_path(self._playlist[rows[0]])
            if path and "://" not in path:
                title = self._playlist[rows[0]][0]
                lines = [f"Title: {title}", *_file_lines(Path(path))]
                if sound := self._row_sound(path).status():
                    lines.append(f"Remembered: {sound}")
                self._show_report(
                    "File Info",
                    "\n".join(lines),
                    "File &information:",
                )
                return
        self._on_file_info()

    def _show_row_in_folder(self, row: int) -> None:
        path = item_path(self._playlist[row])
        if not path or "://" in path:
            self._announce("That item is a web address, not a file.")
            return
        from quill.core.file_manager import reveal_in_file_manager

        try:
            reveal_in_file_manager(Path(path))
        except OSError:
            self._announce("Could not open the folder.")
