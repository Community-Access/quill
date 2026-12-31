"""The Book Library dialog: search LibriVox and pick an audiobook to play.

Self-contained so the player frame stays under budget. The actual search is an
injected callable (``search_fn``) returning
:class:`~quill.core.media.librivox.LibriVoxBook` records, so this dialog carries
no network code of its own and is easy to drive from either the standalone app or
the in-QUILL player. Shown through the host's ``_show_modal_dialog`` (GATE-16).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import wx

from quill.core.arrange_presentation import NamedView, ViewCollection, project_items
from quill.core.media.librivox import LibriVoxBook
from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids, set_accessible_name
from quill.ui.off_thread import LatestOnly
from quill.ui.spoken_name import set_spoken_name


def _announce(message: str) -> None:
    from quill.platform.sr_announce import announce

    announce(message)


SearchFn = Callable[[str], list[LibriVoxBook]]


class LibraryDialog(wx.Dialog):
    """Search the free LibriVox audiobook catalog and choose a book."""

    def __init__(
        self,
        parent: wx.Window,
        *,
        search_fn: SearchFn,
        views: ViewCollection | None = None,
        save_views: Callable[[ViewCollection], bool] | None = None,
        modeless_play: Callable[[LibriVoxBook], None] | None = None,
        modeless_close: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent, title="Book Library")
        self._search_fn = search_fn
        self._modeless_play = modeless_play
        self._modeless_close = modeless_close
        self._retired = False
        self._books: list[LibriVoxBook] = []
        self._all_books: list[LibriVoxBook] = []
        self._views = views
        self._save_views = save_views
        self._latest = LatestOnly()

        outer = wx.BoxSizer(wx.VERTICAL)

        outer.Add(wx.StaticText(self, label="Search &LibriVox (free audiobooks):"), 0, wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._query = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        set_accessible_name(self._query, "Search LibriVox")
        set_spoken_name(self._query, "Search LibriVox")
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
        set_spoken_name(self._results, "Search results")
        self._results.SetHelpText(
            "The books the search found, each as title and author. Enter or "
            "the Play button opens the highlighted book in the player, "
            "streamed section by section."
        )
        apply_listbox_activation(self._results, self._activate_book)
        outer.Add(self._results, 1, wx.EXPAND | wx.ALL, 8)
        if self._views is not None:
            arrange = wx.Button(self, label="&Arrange...")
            set_accessible_name(arrange, "Arrange book library results")
            arrange.SetHelpText(
                "Pin, hide, name and save views of library results without changing the books."
            )
            arrange.Bind(wx.EVT_BUTTON, self._arrange_menu)
            self._results.Bind(wx.EVT_CONTEXT_MENU, self._arrange_menu)
            outer.Add(arrange, 0, wx.LEFT | wx.BOTTOM, 8)

        self._status = wx.StaticText(self, label="Type a title and press Search.")
        outer.Add(self._status, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        buttons = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
        outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizerAndFit(outer)
        apply_modal_ids(
            self, affirmative_id=wx.ID_OK, affirmative_label="&Play", cancel_id=wx.ID_CANCEL
        )
        if self._modeless_play is not None:
            self.Bind(wx.EVT_BUTTON, self._activate_book, id=wx.ID_OK)
            self.Bind(wx.EVT_BUTTON, self._close_modeless, id=wx.ID_CANCEL)
            self.Bind(wx.EVT_CLOSE, self._close_modeless)

    def _activate_book(self, _event=None) -> None:
        if self._modeless_play is None:
            self.EndModal(wx.ID_OK)
            return
        book = self.selected_book()
        if book is not None and not self._retired:
            self._modeless_play(book)

    def retire(self) -> None:
        """Invalidate pending search delivery before destroying a modeless view."""
        self._retired = True
        self._latest.issue()

    def _close_modeless(self, _event=None) -> None:
        if self._modeless_close is not None and not self._retired:
            self._modeless_close()

    def _reset_results(self) -> None:
        """Emptying the search field empties the results list (search_reset.py)."""
        self._latest.issue()  # a search still in flight must not refill the list
        if not self._all_books:
            return
        self._all_books = []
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
            return not self._retired and not self.IsBeingDeleted()
        except RuntimeError:
            return False

    def _search_failed(self, error: BaseException) -> None:
        self._all_books = []
        self._books = []
        self._results.Clear()
        self._status.SetLabel(f"Search failed: {error}")
        _announce(f"Search failed: {error}")

    def _show_results(self, books: list[LibriVoxBook]) -> None:
        self._all_books = books
        self._render_books(focus=True)

    def _render_books(self, *, focus: bool = False) -> None:
        previous = self.selected_book()
        view = self._views.active if self._views is not None else NamedView()
        self._books = project_items(self._all_books, view, lambda book: book.book_id)
        self._results.Clear()
        from quill.core.media.playlist_availability import librivox_row

        for book in self._books:
            # A result with no recording yet says so before Play (FUX-13).
            # Keep availability and author text even when using a personal label.
            label = librivox_row(book)
            alias = dict(view.names).get(book.book_id)
            if alias:
                label = f"{alias}, {label}"
            self._results.Append(
                view.presentation.label(book.book_id, label, show_hidden=view.show_hidden)
            )
        if self._books:
            index = next(
                (
                    i
                    for i, book in enumerate(self._books)
                    if previous is not None and book.book_id == previous.book_id
                ),
                0,
            )
            self._results.SetSelection(index)
            self._status.SetLabel(f"{len(self._books)} result(s). Choose one and press Play.")
            if focus and (self._modeless_play is None or self.IsActive()):
                self._results.SetFocus()
        elif self._all_books:
            self._status.SetLabel("All results hidden. Arrange can reveal them.")
        else:
            self._status.SetLabel("No results. Try a different title.")

    def _arrange_menu(self, event) -> None:
        if self._views is None:
            return
        menu = wx.Menu()
        for label, action in (
            ("Pin or Unpin in View", "pin"),
            ("Hide or Restore Item", "hide"),
            ("Show or Hide Hidden Items", "show"),
            ("Item Display Name...", "name"),
            ("Save View...", "save"),
            ("Switch View...", "switch"),
            ("Reset View", "reset"),
            ("Apply View Changes", "apply"),
        ):
            item = menu.Append(wx.ID_ANY, label)
            menu.Bind(wx.EVT_MENU, lambda _e, verb=action: self._arrange_action(verb), item)
        target = event.GetEventObject()
        target.PopupMenu(menu)
        menu.Destroy()

    def _arrange_action(self, action: str) -> None:
        views = self._views
        if views is None:
            return
        view = views.active
        selected = self.selected_book()
        if action in ("pin", "hide", "name"):
            if (
                selected is None
                or not selected.book_id
                or sum(b.book_id == selected.book_id for b in self._all_books) != 1
            ):
                _announce("Choose a book with a unique identity first.")
                return
            key = selected.book_id
            if action == "pin":
                view = replace(view, presentation=view.presentation.toggle_pin(key))
            elif action == "hide":
                view = replace(
                    view,
                    presentation=view.presentation.set_hidden(
                        key, key not in view.presentation.hidden
                    ),
                )
            else:
                with wx.TextEntryDialog(
                    self,
                    "Name in this view (blank restores original):",
                    "Book Display Name",
                    value=dict(view.names).get(key, selected.title),
                ) as dialog:
                    if dialog.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                        return
                    name = dialog.GetValue()
                if self.selected_book() is not selected:
                    _announce("The library results changed. Try again.")
                    return
                view = view.rename(key, name)
            views = replace(views, active=view)
        elif action == "show":
            views = replace(views, active=replace(view, show_hidden=not view.show_hidden))
        elif action == "reset":
            views = replace(views, active=NamedView())
        elif action == "save":
            with wx.TextEntryDialog(self, "Name this library view:", "Save View") as dialog:
                if dialog.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                    return
                name = dialog.GetValue().strip()
            if not name:
                return
            if any(key.casefold() == name.casefold() for key, _ in views.saved):
                with wx.MessageDialog(
                    self,
                    "Replace this saved view?",
                    "Replace View",
                    style=wx.YES_NO | wx.NO_DEFAULT,
                ) as dialog:
                    if dialog.ShowModal() != wx.ID_YES:  # dialog_button_contract: exempt
                        return
            views = views.save(name)
        elif action == "switch":
            choices = [name for name, _ in views.saved]
            if not choices:
                _announce("No saved views yet.")
                return
            with wx.SingleChoiceDialog(self, "Choose a view:", "Switch View", choices) as dialog:
                if dialog.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                    return
                index = dialog.GetSelection()
            if not 0 <= index < len(choices):
                return
            views = views.restore(choices[index])
        elif action == "apply":
            if self._save_views is not None:
                saved = self._save_views(views)
                _announce("Library view saved." if saved else "Library view could not be saved.")
            return
        self._views = views
        self._render_books()
        _announce("Library view updated. Apply View Changes to remember it.")

    def selected_book(self) -> LibriVoxBook | None:
        """The chosen book, or None when nothing is selected."""
        index = self._results.GetSelection()
        if 0 <= index < len(self._books):
            return self._books[index]
        return None


__all__ = ["LibraryDialog"]
