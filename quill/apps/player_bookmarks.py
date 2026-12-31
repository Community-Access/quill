"""QUILL Player's bookmarks: add, note, edit, copy, export, remove, jump.

Moved out of ``player.py`` (2026-11-04), which sat at its GATE-11 budget, to make
room for opening a web address. Every method reads the frame's ``_player``,
``_book_key``, ``_bookmarks`` (a :class:`~quill.core.media.bookmarks.BookmarkStore`)
and ``_bookmarks_list``; the window owns those, this owns what is done with them.
The note prompt (``_prompt_text``) stays in the frame, where the dialog inventory
finds it.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.media import format_spoken
from quill.core.media.bookmarks import MediaBookmark
from quill.core.structure_landing import describe_boundary, describe_landing

__all__ = ["PlayerBookmarksMixin"]

_PLAYER_TITLE = "QUILL Player"

#: How close to a bookmark still counts as "on" it, so Next after landing on
#: one moves on rather than finding the same one again.
_ON_MARK_MS = 1500


class PlayerBookmarksMixin:
    """The Bookmarks menu's handlers and the bookmark list, for the Player frame."""

    _player: Any
    _book_key: str
    _bookmarks: Any
    _bookmarks_list: Any
    _now_playing: Any

    def _on_add_bookmark(self, _event: Any) -> None:
        if not self._book_key:
            self._show_message_box("Open a file first.", _PLAYER_TITLE)
            return
        position = self._player.playhead_ms()
        self._bookmarks.add(self._book_key, position)
        self._refresh_bookmarks()
        self._announce(f"Bookmark added at {format_spoken(position)}.")

    def _on_add_bookmark_note(self, _event: Any) -> None:
        if not self._book_key:
            self._show_message_box("Open a file first.", _PLAYER_TITLE)
            return
        note = self._prompt_text("Add Bookmark", "Note for this bookmark:", "")
        if note is None:
            return
        position = self._player.playhead_ms()
        self._bookmarks.add(self._book_key, position, note=note)
        self._refresh_bookmarks()
        self._announce(f"Bookmark added at {format_spoken(position)}.")

    def _on_edit_bookmark(self, _event: Any) -> None:
        mark = self._selected_bookmark()
        if mark is None:
            return
        note = self._prompt_text("Edit Bookmark", "Note:", mark.note)
        if note is None:
            return
        self._bookmarks.add(self._book_key, mark.position_ms, label=mark.label, note=note)
        self._refresh_bookmarks()
        self._announce("Bookmark note updated.")

    def _on_copy_bookmark(self, _event: Any) -> None:
        mark = self._selected_bookmark()
        if mark is None:
            return
        from quill.ui.media.bookmark_actions import copy_bookmark_to_clipboard

        copy_bookmark_to_clipboard(self, mark, self._now_playing.GetValue())

    def _on_export_bookmarks(self, _event: Any) -> None:
        if not self._book_key:
            self._show_message_box("Open a book first.", _PLAYER_TITLE)
            return
        from quill.ui.media.bookmark_actions import export_bookmarks_markdown

        export_bookmarks_markdown(
            self, self._now_playing.GetValue(), self._bookmarks.list(self._book_key)
        )

    def _on_export_sync(self, _event: Any) -> None:
        from quill.ui.media.bookmark_actions import export_sync_bundle

        export_sync_bundle(self, self._bookmarks)

    def _on_import_sync(self, _event: Any) -> None:
        from quill.ui.media.bookmark_actions import import_sync_bundle

        import_sync_bundle(self, self._bookmarks, self._refresh_bookmarks)

    def _on_import_bookmarks(self, _event: Any = None) -> None:
        """Ctrl+Alt+Shift+I: bookmarks from a file into this item."""
        if not self._book_key:
            self._show_message_box("Open a file first.", _PLAYER_TITLE)
            return
        from quill.ui.media.bookmark_actions import import_bookmarks_file

        import_bookmarks_file(self, self._bookmarks, self._book_key, self._refresh_bookmarks)

    def _on_remove_all_bookmarks(self, _event: Any = None) -> None:
        """Alt+Shift+Delete: every bookmark of this item, after asking."""
        marks = self._bookmarks.list(self._book_key) if self._book_key else []
        if not marks:
            self._announce("This item has no bookmarks.")
            return
        noun = "bookmark" if len(marks) == 1 else "bookmarks"
        with wx.MessageDialog(
            self.frame,  # type: ignore[attr-defined]
            f"Remove all {len(marks)} {noun} for this item? This cannot be undone.",
            "Remove All Bookmarks",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        ) as dialog:
            answer = self._show_modal_dialog(dialog, "Remove All Bookmarks")  # type: ignore[attr-defined]
        if answer != wx.ID_YES:
            return
        removed = self._bookmarks.clear(self._book_key)
        self._refresh_bookmarks()
        self._announce(f"Removed {removed} {noun}.")

    def _on_remove_bookmark(self, _event: Any) -> None:
        mark = self._selected_bookmark()
        if mark is None:
            return
        self._bookmarks.remove(self._book_key, mark.position_ms)
        self._refresh_bookmarks()
        self._announce("Bookmark removed.")

    def _on_bookmark_activate(self, _control: object) -> None:
        mark = self._selected_bookmark()
        if mark is not None:
            self._land_on_bookmark(mark)

    def _step_bookmark(self, direction: int) -> None:
        """Next (1) or Previous (-1) Bookmark from the playhead (F2, Shift+F2)."""
        if not self._book_key:
            self._announce("Open a file first.")
            return
        marks = self._bookmarks.list(self._book_key)
        if not marks:
            self._announce("This book has no bookmarks.")
            return
        position = self._player.playhead_ms()
        if direction > 0:
            ahead = [m for m in marks if m.position_ms > position + _ON_MARK_MS]
            target = ahead[0] if ahead else None
        else:
            behind = [m for m in marks if m.position_ms < position - _ON_MARK_MS]
            target = behind[-1] if behind else None
        if target is None:
            self._announce(describe_boundary("bookmark", forward=direction > 0))
            return
        self._land_on_bookmark(target)

    def _land_on_bookmark(self, mark: MediaBookmark) -> None:
        """Seek to *mark* and say it once: its note, its place, its time.

        The panel's own timestamp is switched off, because this sentence
        already carries the time -- choosing a bookmark used to say only the
        timestamp, and never the note that made it worth keeping.
        """
        marks = self._bookmarks.list(self._book_key) if self._book_key else []
        index = next((i for i, m in enumerate(marks) if m.position_ms == mark.position_ms), 0)
        self._player.seek_to(mark.position_ms, announce=False)
        view = getattr(self, "_bookmarks_list", None)
        if view is not None and view.GetSelection() != index:
            view.SetSelection(index)
            if view.HasFocus():
                return  # the reader says the row it moved to; once is enough
        when = format_spoken(mark.position_ms)
        name = mark.note or mark.label
        self._announce(
            describe_landing(
                "bookmark", name or when, index, len(marks), detail=when if name else ""
            )
        )

    def _selected_bookmark(self) -> MediaBookmark | None:
        if getattr(self, "_bookmarks_list", None) is None:
            return None
        index = self._bookmarks_list.GetSelection()
        marks = self._bookmarks.list(self._book_key) if self._book_key else []
        if index == wx.NOT_FOUND or not (0 <= index < len(marks)):
            return None
        return marks[index]

    def _refresh_bookmarks(self) -> None:
        """Row by row, keeping the reader on their bookmark (FUX-06).

        Clearing the list lost the selection after every Add, Edit and Remove;
        now an edited bookmark stays selected, a new one leaves the reader
        where they were, and Remove lands on the bookmark after it.
        """
        if getattr(self, "_bookmarks_list", None) is None:
            return
        from quill.ui.list_stay_still import refill_listbox

        marks = self._bookmarks.list(self._book_key) if self._book_key else []
        labels = []
        for mark in marks:
            when = format_spoken(mark.position_ms)
            note = mark.note or mark.label
            labels.append(f"{note} ({when})" if note else when)
        old = list(getattr(self, "_bookmark_keys", []))
        index = self._bookmarks_list.GetSelection()
        wanted = old[index] if 0 <= index < len(old) else None
        # Scoped to the book, and numbered when two share a millisecond.
        keys = [f"{self._book_key}:{mark.position_ms}" for mark in marks]
        self._bookmark_keys = [f"{key}:{keys[:n].count(key)}" for n, key in enumerate(keys)]
        refill_listbox(self._bookmarks_list, old, self._bookmark_keys, labels, wanted)
