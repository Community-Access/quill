"""QUILL Player's Playlist: the list after the Deck, and what plays next.

The rows are ``self._playlist`` -- the ``(title, payload)`` list the player has
always kept for a multi-file book -- shown in :class:`~quill.ui.media.playlist_view.PlaylistView`.
What each edit does and says is decided in :mod:`quill.core.media.player_playlist`;
the play order (R repeat, S shuffle, Ctrl+V stop after current) is the shared
:class:`~quill.core.radio.play_queue.PlayQueue`, driven from
:mod:`quill.ui.media.winamp_mixin`.

Keys (player.md 4.3), on the Playlist menu so the menu teaches them: Insert
adds a folder and Shift+Insert files (L and Shift+L too, Winamp's keys),
Delete removes (never the file), Alt+Up and Alt+Down move, Ctrl+Shift+1, 2 and 3
sort, Ctrl+Shift+R randomises the list,
Ctrl+Z undoes. Enter plays the highlighted row, Escape goes back to the Deck,
Ctrl+A selects every row, and the Applications key opens the row menu.

Up Next (player.md 10.3) will be a second list straight after this one in the
Tab order; the build leaves its place empty rather than reshuffling later.

Split from :mod:`quill.apps.player` under GATE-11; the frame is ``self``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.apps.player_playlist_arrangement import PlayerPlaylistArrangementMixin
from quill.apps.player_relocation import UNDO_LABEL, PlayerRelocationMixin
from quill.core.arrange_presentation import ViewCollection
from quill.core.media import player_relocation as relocation
from quill.core.media.player_playlist import (
    PlaylistUndo,
    add_items,
    arrangement_indices,
    follow_order,
    item_path,
    move_rows,
    place_words,
    randomised,
    remap_views,
    remove_rows,
    sort_items,
    track_item,
)

__all__ = ["PLAYABLE_SUFFIXES", "PlayerPlaylistMixin"]

#: What Add Folder picks up: the kinds Open File offers.
PLAYABLE_SUFFIXES = frozenset({
    ".mp3",
    ".m4b",
    ".m4a",
    ".aac",
    ".ogg",
    ".oga",
    ".opus",
    ".flac",
    ".wav",
    ".wma",
    ".aiff",
    ".aif",
})
_ORDER_SHUFFLE_KEY = "playlist_shuffle"
_ORDER_REPEAT_KEY = "playlist_repeat"


def folder_files(folder: Path) -> list[Path]:
    """The playable files in *folder*, in the order a person reads them."""
    from quill.core.radio.natural_order import natural_key

    try:
        files = [
            p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in PLAYABLE_SUFFIXES
        ]
    except OSError:
        return []
    return sorted(files, key=lambda p: natural_key(p.name))


class PlayerPlaylistMixin(PlayerRelocationMixin, PlayerPlaylistArrangementMixin):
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

        self._playlist_undo = PlaylistUndo()
        self._playlist_views = ViewCollection()
        self._playlist_visible = []
        self._lengths: dict[str, int] = {}
        self._played: set[str] = set()
        view = PlaylistView(parent)
        view.SetMinSize(dip_size(parent, -1, 110))
        view.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda e: self._play_display_row(e.GetIndex()))
        view.Bind(wx.EVT_CONTEXT_MENU, self._on_playlist_context_menu)
        self._playlist_view = view
        sizer.Add(view, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)
        # Up Next (player.md 10.3) goes here, after the Playlist in the Tab order.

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
        save_device_pref(MEDIA_PLAYER_PREFS, _ORDER_SHUFFLE_KEY, "on" if queue.shuffle else "off")
        save_device_pref(MEDIA_PLAYER_PREFS, _ORDER_REPEAT_KEY, queue.repeat)

    # -- keeping the list current -----------------------------------------

    def _replace_playlist(self, items: list, *, whole_book: bool, current: int = 0) -> None:
        """A new Playlist (Open File, Open Location, Open Playlist)."""
        self._playlist = list(items)
        self._relocation_states = {}
        self._relocation_origins = {}
        self._playlist_arrangement_path = None
        self._playlist_views = ViewCollection()
        self._playlist_index = current if items else -1
        self._whole_book = whole_book
        self._playlist_undo = PlaylistUndo()
        self._play_queue().set_rows(range(len(self._playlist)))
        self._refresh_playlist()

    def _edit_playlist(self, items: list, current: int, what: str) -> None:
        """Adopt an edited list, keeping the play order and an undo step."""
        old = self._playlist
        self._playlist_undo.record(old, self._playlist_index, what)
        queue = self._play_queue()
        queue.order = follow_order(old, items, queue.order)
        self._playlist = list(items)
        self._playlist_views = remap_views(
            getattr(self, "_playlist_views", ViewCollection()),
            {str(id(item)): str(id(item)) for item in items},
        )
        self._playlist_index = current
        queue.follow(range(len(self._playlist)))
        self._whole_book = False  # an edited list is the listener's, not a book's
        self._refresh_playlist()

    def _row_status(self, row: int, path: str) -> str:
        if row == self._playlist_index and self._player.has_media():
            return "Playing" if self._player.is_playing() else "Paused"
        missing = getattr(self, "_relocation_states", {}).get(path, "")
        return missing or ("Played" if path in self._played else "")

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
        if current_path and self._player.has_media():
            self._played.add(current_path)
            length = self._player.length_ms()
            if length > 0:
                self._lengths[current_path] = length
        arrangement = getattr(self, "_playlist_views", ViewCollection()).active
        self._playlist_visible = arrangement_indices(
            self._playlist, arrangement.presentation, show_hidden=arrangement.show_hidden
        )
        rows = []
        for row in self._playlist_visible:
            item = self._playlist[row]
            path = item_path(item)
            length = self._lengths.get(path, 0)
            rows.append((
                arrangement.label(str(id(item)), item[0]),
                format_duration(length) if length else "",
                self._row_status(row, path),
            ))
        view.show_rows(rows)

    # -- playing a row ----------------------------------------------------

    def _play_display_row(self, row: int) -> None:
        visible = self._playlist_visible
        if 0 <= row < len(visible):
            self._play_row(visible[row])

    def _play_row(self, row: int) -> None:
        """Enter on a row: play it from its start."""
        if not 0 <= row < len(self._playlist):
            return
        title, payload = self._playlist[row]
        path = item_path(self._playlist[row])
        if payload[0] == "track" and path in getattr(self, "_relocation_states", {}):
            state = relocation.availability(path, explicit=True)
            if state in (relocation.MISSING, relocation.UNAVAILABLE):
                self._announce(f"{title}: {state}. Use Playlist, Relocate Missing Tracks.")
                return
            self._relocation_states.pop(path, None)
        prior_index = self._playlist_index
        self._playlist_index = row
        if self._play_payload(payload, title, autoplay=True):
            self._now_playing.SetValue(title)
            origins = getattr(self, "_relocation_origins", {})
            if origins and payload[0] == "track" and not self._whole_book:
                if path in origins:
                    from quill.core.media.positions import media_identity

                    old, expected = origins[path]
                    actual = media_identity(Path(path))
                    # Recheck actual bytes at explicit playback; never hand an
                    # unverified replacement an old bookmark key.
                    self._book_key = (
                        old
                        if actual and actual == expected
                        else (f"media:{actual}" if actual else "")
                    )
                else:
                    self._book_key = path
                self._refresh_bookmarks()
        else:
            self._playlist_index = prior_index
        self._refresh_playlist()

    # -- adding -----------------------------------------------------------

    def _add_paths(self, paths: list[Path], what: str) -> None:
        new = [track_item(path) for path in paths]
        if not new:
            self._announce("Nothing to add.")
            return
        after = self._selected_rows()[-1] if self._selected_rows() else None
        items, rows = add_items(self._playlist, new, after=after)
        current = self._playlist_index
        if current >= 0 and after is not None and current > after:
            current += len(new)
        self._edit_playlist(items, current, what)
        self._select_playlist_rows(rows)
        count = len(new)
        self._announce(
            f"Added {count} {'item' if count == 1 else 'items'}, {place_words(items, rows)}"
        )

    def _on_playlist_add_files(self, _event: Any = None) -> None:
        """L or Shift+Insert in the Playlist: add files after the highlighted row."""
        import wx

        from quill.apps.player import _OPEN_WILDCARD

        with wx.FileDialog(
            self.frame,
            "Add files to the playlist",
            wildcard=_OPEN_WILDCARD,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST | wx.FD_MULTIPLE,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            paths = [Path(path) for path in picker.GetPaths()]
        self._add_paths(paths, "add files")

    def _on_playlist_add_folder(self, _event: Any = None) -> None:
        """Insert or Shift+L in the Playlist: add a folder's playable files, in reading order."""
        import wx

        with wx.DirDialog(self.frame, "Add a folder to the playlist") as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            folder = Path(picker.GetPath())
        files = folder_files(folder)
        if not files:
            self._announce("No files this player can play were found in that folder.")
            return
        self._add_paths(files, "add folder")

    # -- removing, moving, sorting ----------------------------------------

    def _selected_rows(self) -> list[int]:
        view = self._playlist_view
        if view is None:
            return []
        visible = getattr(self, "_playlist_visible", list(range(len(self._playlist))))
        return sorted(visible[row] for row in view.selected_rows() if 0 <= row < len(visible))

    def _select_playlist_rows(self, rows: list[int]) -> None:
        visible = getattr(self, "_playlist_visible", list(range(len(self._playlist))))
        self._playlist_view.select_rows([i for i, real in enumerate(visible) if real in rows])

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
            self._select_playlist_rows([min(rows[0], len(items) - 1)])
        self._announce(f"Removed {names}. {self._undo_key()} puts it back.")

    def _move_selection(self, delta: int) -> None:
        rows = self._selected_rows()
        if not rows:
            self._announce("Nothing is selected in the playlist.")
            return
        if getattr(self, "_playlist_views", ViewCollection()).active.presentation.write():
            self._announce("Clear pins and restore hidden items before changing playback order.")
            return
        moved = move_rows(self._playlist, rows, delta)
        if moved is None:
            self._announce("Already at the top" if delta < 0 else "Already at the bottom")
            return
        items, new_rows = moved
        playing = (
            self._playlist[self._playlist_index]
            if 0 <= self._playlist_index < len(self._playlist)
            else None
        )
        current = next((row for row, item in enumerate(items) if item is playing), -1)
        self._edit_playlist(items, current, f"move of {self._playlist[rows[0]][0]}")
        self._select_playlist_rows(new_rows)
        # The reader reads the focused row's title; this says only where it went.
        self._announce(place_words(items, new_rows))

    def _on_playlist_move_position(self, _event: Any = None) -> None:
        from quill.ui.media.arrange_position import choose_position

        rows = self._selected_rows()
        if len(rows) != 1:
            self._announce("Select just one playlist item.")
            return
        if getattr(self, "_playlist_views", ViewCollection()).active.presentation.write():
            self._announce("Clear pins and restore hidden items before changing playback order.")
            return
        row = rows[0]
        before = tuple(id(item) for item in self._playlist)
        position = choose_position(self.frame, self._playlist[row][0], row + 1, len(before))
        if position is None:
            return
        if before != tuple(id(item) for item in self._playlist) or rows != self._selected_rows():
            self._announce("The playlist changed. Choose the item again.")
            return
        if position == row + 1:
            self._announce(f"Already {position} of {len(before)}.")
            return
        self._move_selection(position - row - 1)

    def _on_playlist_move_up(self, _event: Any = None) -> None:
        self._move_selection(-1)

    def _on_playlist_move_down(self, _event: Any = None) -> None:
        self._move_selection(1)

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
            self._select_playlist_rows(rows)
        self._announce(f"{said}. {self._undo_key()} puts the order back.")

    def _on_playlist_sort(self, key: str) -> None:
        if len(self._playlist) < 2:
            self._announce("There is nothing to sort.")
            return
        items, said = sort_items(self._playlist, key)
        self._reorder(items, "sort", said)

    def _on_playlist_randomise(self, _event: Any = None) -> None:
        """Ctrl+Shift+R: the list itself in a new order (shuffle play is S)."""
        if len(self._playlist) < 2:
            self._announce("There is nothing to randomise.")
            return
        self._reorder(randomised(self._playlist), "randomise", "Order randomised")

    def _on_playlist_clear(self, _event: Any = None) -> None:
        if not self._playlist:
            self._announce("The playlist is already empty.")
            return
        self._edit_playlist([], -1, "clear")
        self._announce(f"Playlist cleared. {self._undo_key()} brings it back.")

    def _undo_key(self) -> str:
        """Undo's key now: Preferences > Winamp Keys can give Ctrl+Z to Winamp."""
        chord = getattr(self, "_undo_chord", None)
        return str(chord()) if callable(chord) else "Ctrl+Z"

    def _on_playlist_undo(self, _event: Any = None) -> None:
        """Ctrl+Z: put back the last change, and say which it was."""
        preview = self._playlist_undo.peek()
        playing = (
            self._playing_relocation_row()
            if preview and preview[2] == f"Undid {UNDO_LABEL}"
            else -1
        )
        if (
            preview
            and 0 <= playing < len(self._playlist)
            and (playing >= len(preview[0]) or self._playlist[playing] is not preview[0][playing])
        ):
            self._announce(
                "Open another track before undoing this relocation; playback is unchanged."
            )
            return
        undone = self._playlist_undo.undo()
        if undone is None:
            self._announce("Nothing to undo.")
            return
        items, current, said = undone
        queue = self._play_queue()
        if said == f"Undid {UNDO_LABEL}":
            if playing >= 0:
                current = playing
            if len(items) == len(self._playlist):
                self._playlist_views = remap_views(
                    self._playlist_views,
                    {str(id(old)): str(id(items[i])) for i, old in enumerate(self._playlist)},
                )
            self._relocation_states = {
                item_path(item): state
                for item in items
                if (state := relocation.availability(item_path(item)))
                in (relocation.MISSING, relocation.UNAVAILABLE)
            }
        else:
            queue.order = follow_order(self._playlist, items, queue.order)
        self._playlist = items
        paths = {item_path(item) for item in items}
        self._relocation_origins = {
            path: origin
            for path, origin in getattr(self, "_relocation_origins", {}).items()
            if path in paths
        }
        self._playlist_index = current
        queue.follow(range(len(items)))
        self._refresh_playlist()
        if items:  # a rebuilt list has no focused row; give it one to stand on
            self._select_playlist_rows([current if 0 <= current < len(items) else 0])
        self._announce(said)

    def _on_playlist_select_all(self) -> None:
        self._playlist_view.select_all()
        count = len(self._playlist_visible)
        self._announce(f"{count} selected")

    # -- the Book Library (Alt+L): a LibriVox book is a Playlist of sections

    def _on_open_library(self, _event: Any = None) -> None:
        import json

        import wx

        from quill.core.media import librivox
        from quill.ui.media.library_dialog import LibraryDialog
        from quill.ui.media.output_device_apps import (
            MEDIA_PLAYER_PREFS,
            read_device_pref,
            save_device_pref,
        )

        try:
            raw = json.loads(read_device_pref(MEDIA_PLAYER_PREFS, "librivox_views") or "{}")
        except (TypeError, ValueError):
            raw = {}
        dialog = LibraryDialog(
            self.frame,
            search_fn=lambda q: librivox.search(q),
            views=ViewCollection.read(raw),
            save_views=lambda views: save_device_pref(
                MEDIA_PLAYER_PREFS, "librivox_views", json.dumps(views.write())
            ),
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

    # -- the row menu (Applications key, Shift+F10) ------------------------

    def _on_playlist_context_menu(self, _event: Any = None) -> None:
        import wx

        rows = self._selected_rows()
        if not rows:
            self._announce("The playlist is empty.")
            return
        menu = wx.Menu()
        entries = (
            ("&Play\tEnter", lambda: self._play_row(rows[0])),
            ("Relocate Missing Tracks...\tCtrl+Alt+Shift+R", self._on_relocate_tracks),
            ("File &Info...\tAlt+3", self._on_row_file_info),
            ("Show in &Folder", lambda: self._show_row_in_folder(rows[0])),
            ("Move to &Position...", self._on_playlist_move_position),
            ("Pin or Unpin in &View", lambda: self._toggle_playlist_arrangement(True)),
            ("Hide or Restore in View", lambda: self._toggle_playlist_arrangement(False)),
            ("Item Display Name...", self._on_playlist_display_name),
            ("&Remove from Playlist\tDelete", self._on_playlist_remove),
        )
        for label, handler in entries:
            item = menu.Append(wx.ID_ANY, label)
            menu.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), item)
        # At the row, not the mouse: the Applications key has no pointer.
        rect = self._playlist_view.GetItemRect(self._playlist_visible.index(rows[0]))
        self._playlist_view.PopupMenu(menu, rect.GetBottomLeft())
        menu.Destroy()

    def _on_row_file_info(self) -> None:
        rows = self._selected_rows()
        if rows and rows[0] != self._playlist_index:
            from quill.apps.player_deck import _file_lines

            path = item_path(self._playlist[rows[0]])
            if path and "://" not in path:
                title = self._playlist[rows[0]][0]
                self._show_report(
                    "File Info",
                    "\n".join([f"Title: {title}", *_file_lines(Path(path))]),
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
