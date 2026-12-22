"""QUILL Player's Playlist: the list after the Deck, and what plays next.

The rows are ``self._playlist`` -- the ``(title, payload)`` list the player has
always kept for a multi-file book -- shown in :class:`~quill.ui.media.playlist_view.PlaylistView`.
What each edit does and says is decided in :mod:`quill.core.media.player_playlist`;
the play order (R shuffle, S repeat, Ctrl+V stop after current) is the shared
:class:`~quill.core.radio.play_queue.PlayQueue`, driven from
:mod:`quill.ui.media.winamp_mixin`.

Keys (player.md 4.3), on the Playlist menu so the menu teaches them: Insert
adds files, Shift+Insert a folder, Delete removes (never the file), Alt+Up and
Alt+Down move, Ctrl+Shift+1, 2 and 3 sort, Ctrl+Shift+R randomises the list,
Ctrl+Z undoes. Enter plays the highlighted row, Escape goes back to the Deck,
Ctrl+A selects every row, and the Applications key opens the row menu.

Up Next (player.md 10.3) will be a second list straight after this one in the
Tab order; the build leaves its place empty rather than reshuffling later.

Split from :mod:`quill.apps.player` under GATE-11; the frame is ``self``.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from quill.core.arrange_presentation import NamedView, ViewCollection
from quill.core.media.player_playlist import (
    PlaylistUndo,
    add_items,
    arrangement_identity,
    arrangement_indices,
    follow_order,
    item_path,
    move_rows,
    place_words,
    randomised,
    remap_views,
    remove_rows,
    restore_views,
    serialize_views,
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
        return "Played" if path in self._played else ""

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
        self._playlist_index = row
        if self._play_payload(payload, title, autoplay=True):
            self._now_playing.SetValue(title)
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
        """Insert: add files after the highlighted row."""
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
        """Shift+Insert: add a folder's playable files, in reading order."""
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
        self._announce(f"Removed {names}. Ctrl+Z puts it back.")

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
        """Ctrl+Z: put back the last change, and say which it was."""
        undone = self._playlist_undo.undo()
        if undone is None:
            self._announce("Nothing to undo.")
            return
        items, current, said = undone
        queue = self._play_queue()
        queue.order = follow_order(self._playlist, items, queue.order)
        self._playlist = items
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

        from quill.core.media.playlist_files import OPEN_WILDCARD, read_playlist_text

        with wx.FileDialog(
            self.frame,
            "Open a playlist",
            wildcard=OPEN_WILDCARD,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            path = Path(picker.GetPath())
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as error:
            self._show_message_box(f"Could not read {path.name}.\n\n{error}", "QUILL Player")
            return
        read = read_playlist_text(text, path)
        if not read.items:
            self._announce(f"{path.name} has nothing this player can play.")
            return
        self._replace_playlist(read.items, whole_book=False, current=-1)
        self._remember_playlist_source(path)
        self._play_row(0)
        skipped = (
            f" Left out {read.skipped} that could not be found or played." if read.skipped else ""
        )
        self._announce(f"{len(read.items)} items from {path.stem}.{skipped}")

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
