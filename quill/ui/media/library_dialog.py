"""The Book Library dialog: search LibriVox and pick an audiobook to play.

Self-contained so the player frame stays under budget. The actual search is an
injected callable (``search_fn``) returning
:class:`~quill.core.media.librivox.LibriVoxBook` records, so this dialog carries
no network code of its own and is easy to drive from either the standalone app or
the in-QUILL player. Shown through the host's ``_show_modal_dialog`` (GATE-16).

Given *on_queue*, Q on a result queues the book in Up Next and Shift+Q plays it
next (player.md 10.4), without closing the dialog: the host says what it did.
"""

from __future__ import annotations

from collections.abc import Callable

import wx

from quill.core.media.librivox import LibriVoxBook
from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids, set_accessible_name
from quill.ui.off_thread import LatestOnly


def _announce(message: str) -> None:
    from quill.platform.sr_announce import announce

    announce(message)


SearchFn = Callable[[str], list[LibriVoxBook]]
#: (book, play_next): Q queues the highlighted book, Shift+Q plays it next.
QueueFn = Callable[[LibriVoxBook, bool], None]


class LibraryDialog(wx.Dialog):
    """Search the free LibriVox audiobook catalog and choose a book."""

    def __init__(
        self, parent: wx.Window, *, search_fn: SearchFn, on_queue: QueueFn | None = None
    ) -> None:
        super().__init__(parent, title="Book Library")
        self._search_fn = search_fn
        self._on_queue = on_queue
        self._books: list[LibriVoxBook] = []
        self._latest = LatestOnly()

        outer = wx.BoxSizer(wx.VERTICAL)

        outer.Add(wx.StaticText(self, label="Search &LibriVox (free audiobooks):"), 0, wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._query = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        set_accessible_name(self._query, "Search LibriVox")
        self._query.SetHelpText(
            "A book title, or part of one, to look for in the free LibriVox "
            "catalog. Enter or the Search button runs the search; clearing "
            "this field clears the results."
        )
        self._query.Bind(wx.EVT_TEXT_ENTER, self._on_search)
        from quill.ui.search_reset import bind_empty_query_reset

        bind_empty_query_reset(self._query, self._reset_results)
        search_btn = wx.Button(self, label="&Search")
        search_btn.SetHelpText(
            "Look the typed title up in the LibriVox catalog. Focus moves to "
            "the results when any are found."
        )
        search_btn.Bind(wx.EVT_BUTTON, self._on_search)
        row.Add(self._query, 1, wx.RIGHT, 6)
        row.Add(search_btn, 0)
        outer.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        outer.Add(wx.StaticText(self, label="&Results:"), 0, wx.LEFT | wx.TOP, 8)
        self._results = wx.ListBox(self, name="Results")
        set_accessible_name(self._results, "Search results")
        self._results.SetHelpText(
            "The books the search found, each as title and author. Enter or "
            "the Play button opens the highlighted book in the player, "
            "streamed section by section."
        )
        if on_queue is not None:
            self._results.SetHelpText(
                "The books the search found, each as title and author. Enter or "
                "the Play button opens the highlighted book in the player, "
                "streamed section by section. Q queues it in Up Next and Shift+Q "
                "plays it next, and the dialog stays open."
            )
        apply_listbox_activation(self._results, lambda _c: self.EndModal(wx.ID_OK))
        self._results.Bind(wx.EVT_KEY_DOWN, self._on_results_key)
        outer.Add(self._results, 1, wx.EXPAND | wx.ALL, 8)

        self._status = wx.StaticText(self, label="Type a title and press Search.")
        outer.Add(self._status, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        buttons = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
        outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizerAndFit(outer)
        apply_modal_ids(
            self, affirmative_id=wx.ID_OK, affirmative_label="&Play", cancel_id=wx.ID_CANCEL
        )

    def _reset_results(self) -> None:
        """Emptying the search field empties the results list (search_reset.py)."""
        self._latest.issue()  # a search still in flight must not refill the list
        if not self._books:
            return
        self._books = []
        self._results.Clear()
        self._status.SetLabel("Type a title and press Search.")

    def _on_search(self, _event: wx.CommandEvent) -> None:
        query = self._query.GetValue().strip()
        if not query:
            return
        from quill.ui.off_thread import run_off_thread

        # The catalog request runs on a worker: the dialog keeps painting and
        # Cancel stays live. Only the newest search may fill the list.
        self._status.SetLabel("Searching LibriVox...")
        run_off_thread(
            lambda: self._search_fn(query),
            self._show_results,
            failed=self._search_failed,
            name="librivox-search",
            announce=_announce,
            busy="Searching LibriVox",
            alive=self._alive,
            current=self._latest.issue(),
        )

    def _alive(self) -> bool:
        try:
            return not self.IsBeingDeleted()
        except RuntimeError:
            return False

    def _search_failed(self, error: BaseException) -> None:
        self._books = []
        self._status.SetLabel(f"Search failed: {error}")
        _announce(f"Search failed: {error}")

    def _show_results(self, books: list[LibriVoxBook]) -> None:
        self._books = books
        self._results.Clear()
        from quill.core.media.playlist_availability import librivox_row

        for book in self._books:
            # A result with no recording yet says so before Play (FUX-13).
            self._results.Append(librivox_row(book))
        if self._books:
            self._results.SetSelection(0)
            self._status.SetLabel(f"{len(self._books)} result(s). Choose one and press Play.")
            self._results.SetFocus()
        else:
            self._status.SetLabel("No results. Try a different title.")

    def _on_results_key(self, event: wx.KeyEvent) -> None:
        """Q queues the highlighted book, Shift+Q plays it next (player.md 10.4)."""
        if (
            self._on_queue is None
            or event.GetKeyCode() != ord("Q")
            or event.ControlDown()
            or event.AltDown()
        ):
            event.Skip()
            return
        book = self.selected_book()
        if book is None:
            _announce("Highlight a book first.")
            return
        self._on_queue(book, event.ShiftDown())

    def selected_book(self) -> LibriVoxBook | None:
        """The chosen book, or None when nothing is selected."""
        index = self._results.GetSelection()
        if 0 <= index < len(self._books):
            return self._books[index]
        return None


__all__ = ["LibraryDialog"]
