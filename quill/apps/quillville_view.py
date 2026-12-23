"""QuillVille's window: the Apps, What's New and News pages, and the status bar.

``quillville-hub.md`` sections 7 and 8. Stock controls only -- a search box,
report-mode lists, plain read-only text and buttons -- so every screen reader
reads them the way it reads any Windows program. Three rules shape it:

* **The list is the list's.** Enter opens the selected app
  (``EVT_LIST_ITEM_ACTIVATED``, which fires however the item is activated) and
  Delete uninstalls it after a confirmation, caught by the frame's
  ``EVT_CHAR_HOOK`` before the native list sees the key -- never as menu
  accelerators, which would take Enter and Delete from the search box too.
  The Applications key and Shift+F10 open the context menu (``EVT_CONTEXT_MENU``
  covers both).
* **Say only what the reader cannot (GATE-13).** Typing in the search box moves
  the selection in a list that does not have the focus, which the reader does
  not say, so the best match's reason is spoken -- once, after typing pauses.
  Selection, focus and the text of the focused control are never spoken.
* **No checkboxes in lists** (the house rule): what an app *is* lives in the
  Status column, and what can be done with it on the buttons and menus.

Plain read-only boxes are filled after they are made, never through the
constructor, so wx builds the plain EDIT control braille displays read
(``quill/ui/weather/reading_box.py`` has the story).
"""

from __future__ import annotations

from typing import Any

import wx

from quill.apps.quillville_model import (
    FILTERS,
    AppRow,
    Filter,
    ReleaseRow,
    count_installed,
    count_updates,
    filter_rows,
    last_checked_text,
    recent_releases,
    search_rows,
)
from quill.ui.dpi import dip

__all__ = ["QuillVilleViewMixin", "PRIMARY_LABELS"]

_PAD = 8
#: How long typing must pause before the best match is said (milliseconds).
SEARCH_PAUSE_MS = 900

#: The primary button's label for each primary action. Letters clear of the
#: menu bar's F, V, A, T, O and H and of every other control here (GATE-14/15).
PRIMARY_LABELS: dict[str, str] = {
    "open": "O&pen",
    "install": "&Install",
    "update": "&Update",
    "update_quillville": "Update &QuillVille",
    "none": "O&pen",
}

_READ_STYLE = wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP


class QuillVilleViewMixin:
    """The pages, the list and the status bar. Mixed into ``QuillVilleFrame``."""

    _rows: list[AppRow]
    _shown: list[AppRow]

    # -- building -------------------------------------------------------------- #

    def _build_main_panel(self) -> None:
        frame = self.frame  # type: ignore[attr-defined]
        self._notebook = wx.Notebook(frame)
        self._notebook.AddPage(self._build_apps_page(self._notebook), "Apps")
        self._notebook.AddPage(self._build_releases_page(self._notebook), "What's New")
        self._notebook.AddPage(self._build_news_page(self._notebook), "News")
        bar = frame.GetStatusBar()
        bar.SetFieldsCount(4)
        bar.SetStatusWidths([-3, -2, -2, -2])
        frame.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)

    def _build_apps_page(self, parent: Any) -> Any:
        page = wx.Panel(parent)
        root = wx.BoxSizer(wx.VERTICAL)

        search_label = wx.StaticText(page, label="What do you &want to do?")
        self._search = wx.TextCtrl(page, style=wx.TE_PROCESS_ENTER)
        self._search.SetName("What do you want to do?")
        self._search.SetHelpText(
            "Type what you want to do, such as record a podcast or read a scanned letter, "
            "or part of an app's name. The list keeps the apps that do it, best match first "
            "and selected, and QuillVille says why once you stop typing. Enter moves to the "
            "list; Escape clears the box."
        )
        self._search.Bind(wx.EVT_TEXT, self._on_search_text)
        self._search.Bind(wx.EVT_TEXT_ENTER, lambda _e: self._focus_list())
        root.Add(search_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self._search, 0, wx.EXPAND | wx.ALL, _PAD)

        list_label = wx.StaticText(page, label="App &list:")
        self._list = wx.ListCtrl(page, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self._list.SetName("App list")
        self._list.SetHelpText(
            "Every QUILL app, with its status, the version on this computer and the newest "
            "version published. Enter opens the selected app, Delete uninstalls it after "
            "asking, and the Applications key lists everything you can do with it."
        )
        for index, (title, width) in enumerate((
            ("Name", 200),
            ("Status", 220),
            ("Installed", 110),
            ("Available", 110),
        )):
            self._list.InsertColumn(index, title, width=dip(page, width))
        self._list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_app_selected)
        self._list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _e: self.cmd_open_app())  # type: ignore[attr-defined]
        self._list.Bind(wx.EVT_CONTEXT_MENU, self._on_list_context_menu)
        root.Add(list_label, 0, wx.LEFT | wx.RIGHT, _PAD)
        root.Add(self._list, 1, wx.EXPAND | wx.ALL, _PAD)

        details_label = wx.StaticText(page, label="&Description:")
        self._details = wx.TextCtrl(page, style=_READ_STYLE)
        self._details.SetName("Description")
        self._details.SetHelpText(
            "The selected app's status in one sentence, what it is for, and, after a "
            "search, why it was chosen. Read it with the arrow keys."
        )
        root.Add(details_label, 0, wx.LEFT | wx.RIGHT, _PAD)
        root.Add(self._details, 1, wx.EXPAND | wx.ALL, _PAD)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._primary = wx.Button(page, label=PRIMARY_LABELS["open"])
        self._primary.SetHelpText(
            "Does what the selected app needs most, and is named for it: Open starts it, "
            "Install gets it, Update installs the newer version, and Update QuillVille "
            "is for an app this QuillVille is too old to install."
        )
        self._primary.Bind(wx.EVT_BUTTON, lambda _e: self.cmd_primary())  # type: ignore[attr-defined]
        self._guide_button = wx.Button(page, label="User &Guide")
        self._guide_button.SetHelpText("Opens the selected app's user guide in your browser.")
        self._guide_button.Bind(wx.EVT_BUTTON, lambda _e: self.cmd_app_user_guide())  # type: ignore[attr-defined]
        buttons.Add(self._primary, 0, wx.RIGHT, _PAD)
        buttons.Add(self._guide_button, 0)
        root.Add(buttons, 0, wx.ALL, _PAD)
        page.SetSizer(root)
        return page

    def _build_releases_page(self, parent: Any) -> Any:
        page = wx.Panel(parent)
        root = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(page, label="&Releases:")
        self._releases_list = wx.ListCtrl(page, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self._releases_list.SetName("Releases")
        self._releases_list.SetHelpText(
            "Recent releases across the whole family, newest first: which app, which "
            "version, and when. The notes for the selected release are below."
        )
        for index, (title, width) in enumerate((("App", 200), ("Version", 110), ("Date", 120))):
            self._releases_list.InsertColumn(index, title, width=dip(page, width))
        self._releases_list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_release_selected)
        notes_label = wx.StaticText(page, label="Release &notes:")
        self._release_notes = wx.TextCtrl(page, style=_READ_STYLE)
        self._release_notes.SetName("Release notes")
        self._release_notes.SetHelpText(
            "What changed in the selected release, as its authors wrote it. Read it with "
            "the arrow keys."
        )
        root.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self._releases_list, 1, wx.EXPAND | wx.ALL, _PAD)
        root.Add(notes_label, 0, wx.LEFT | wx.RIGHT, _PAD)
        root.Add(self._release_notes, 1, wx.EXPAND | wx.ALL, _PAD)
        page.SetSizer(root)
        self._release_rows: list[ReleaseRow] = []
        return page

    def _build_news_page(self, parent: Any) -> Any:
        page = wx.Panel(parent)
        root = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(page, label="Announce&ments:")
        self._news_list = wx.ListCtrl(page, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self._news_list.SetName("Announcements")
        self._news_list.SetHelpText(
            "The QUILL family's announcements, newest first, such as a new app or a change "
            "that affects every app."
        )
        for index, (title, width) in enumerate((("Date", 120), ("Title", 400))):
            self._news_list.InsertColumn(index, title, width=dip(page, width))
        self._news_list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_news_selected)
        self._news_list.Bind(wx.EVT_SET_FOCUS, self._on_news_focus)
        self._news_list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _e: self.cmd_open_news())
        summary_label = wx.StaticText(page, label="&Summary:")
        self._news_summary = wx.TextCtrl(page, style=_READ_STYLE)
        self._news_summary.SetName("Summary")
        self._news_summary.SetHelpText("The selected announcement, to read with the arrow keys.")
        self._news_button = wx.Button(page, label="Open in &Browser")
        self._news_button.SetHelpText(
            "Opens the whole announcement on the QUILL website, in your browser."
        )
        self._news_button.Bind(wx.EVT_BUTTON, lambda _e: self.cmd_open_news())
        root.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self._news_list, 1, wx.EXPAND | wx.ALL, _PAD)
        root.Add(summary_label, 0, wx.LEFT | wx.RIGHT, _PAD)
        root.Add(self._news_summary, 1, wx.EXPAND | wx.ALL, _PAD)
        root.Add(self._news_button, 0, wx.ALL, _PAD)
        page.SetSizer(root)
        return page

    # -- pages ------------------------------------------------------------------ #

    def show_page(self, index: int) -> None:
        """View > Apps / What's New / News Page: that page, with its list focused."""
        self._notebook.SetSelection(index)
        target = (self._list, self._releases_list, self._news_list)[index]
        target.SetFocus()

    def _focus_initial_control(self) -> None:
        self._notebook.SetSelection(0)
        self._list.SetFocus()

    def _focus_list(self) -> None:
        self._list.SetFocus()

    def cmd_find_app(self) -> None:
        """Tools > Find the Right App: the search box, its text selected to type over."""
        self._notebook.SetSelection(0)
        self._search.SetFocus()
        self._search.SelectAll()

    # -- the app list ------------------------------------------------------------- #

    def _visible_rows(self) -> tuple[list[AppRow], Any]:
        rows = filter_rows(self._rows, self._filter)
        return search_rows(rows, self._search.GetValue())

    def _populate_list(self, *, select_key: str = "") -> None:
        """Put the rows on screen, keeping the selection where it was when it can."""
        current = self.selected_row()
        keep = select_key or (current.key if current is not None else "")
        shown, best = self._visible_rows()
        self._best_match = best
        searching = bool(self._search.GetValue().strip())
        if searching and best is not None and not select_key:
            keep = best.app_key
        elif searching and shown and not select_key:
            keep = shown[0].key
        self._shown = shown
        checked = self._releases_checked
        lst = self._list
        lst.Freeze()
        try:
            if lst.GetItemCount() != len(shown):
                lst.DeleteAllItems()
                for index in range(len(shown)):
                    lst.InsertItem(index, "")
            for index, row in enumerate(shown):
                cells = (*row.cells, row.available_cell(checked))
                for column, text in enumerate(cells):
                    if lst.GetItemText(index, column) != text:
                        lst.SetItem(index, column, text)
        finally:
            lst.Thaw()
        target = next((i for i, row in enumerate(shown) if row.key == keep), 0 if shown else -1)
        if target >= 0 and not lst.GetItemState(target, wx.LIST_STATE_SELECTED):
            self._select_index(target)
        elif target >= 0:
            lst.EnsureVisible(target)
        self._show_selected()
        self._refresh_status_cells()

    def selected_row(self) -> AppRow | None:
        index = self._list.GetFirstSelected() if hasattr(self, "_list") else -1
        shown = getattr(self, "_shown", [])
        if 0 <= index < len(shown):
            return shown[index]
        return None

    def _select_index(self, index: int) -> None:
        """Select a row from code: not the person choosing it, so it is not "seen"."""
        state = wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED
        self._selecting = True
        try:
            self._list.SetItemState(index, state, state)
        finally:
            self._selecting = False
        self._list.EnsureVisible(index)

    def select_app(self, key: str) -> bool:
        """Select *key*'s row, if it is on screen."""
        for index, row in enumerate(self._shown):
            if row.key == key:
                self._select_index(index)
                self._show_selected()
                return True
        return False

    def _on_app_selected(self, event: Any) -> None:
        self._show_selected()
        if not getattr(self, "_selecting", False):
            self._mark_seen(self.selected_row())
        event.Skip()

    def _show_selected(self) -> None:
        row = self.selected_row()
        if row is None:
            text = (
                "No app matches what you typed. Try other words, or clear the box."
                if self._search.GetValue().strip()
                else "No apps are in this list."
            )
            self._set_box(self._details, text)
            self._primary.SetLabel(PRIMARY_LABELS["none"])
            self._primary.Enable(False)
            self._guide_button.Enable(False)
            return
        lines = [row.app.name, row.status.status]
        best = getattr(self, "_best_match", None)
        if best is not None and best.app_key == row.key:
            lines.append(f"Best match for what you typed: {best.why}.")
        if row.app.summary:
            lines.append(row.app.summary)
        if row.app.description:
            lines.append(row.app.description)
        self._set_box(self._details, "\n\n".join(lines))
        action = row.status.primary_action
        label = PRIMARY_LABELS.get(action, PRIMARY_LABELS["none"])
        if self._primary.GetLabel() != label:
            self._primary.SetLabel(label)
        self._primary.Enable(action != "none")
        self._guide_button.Enable(bool(row.app.user_guide_url))

    @staticmethod
    def _set_box(box: Any, text: str) -> None:
        if box.GetValue() != text:
            box.ChangeValue(text)
            box.SetInsertionPoint(0)

    def _mark_seen(self, row: AppRow | None) -> None:
        """A New app is seen once the person has selected its row; saved at once.

        The row keeps saying New until the list is next rebuilt, rather than
        changing under the reader while it is the focused row.
        """
        if row is None or not row.is_new:
            return
        from quill.core.quillville.settings import mark_seen

        self._new_keys = frozenset(self._new_keys - {row.key})
        if mark_seen(self._settings, {row.key}):  # type: ignore[attr-defined]
            self._save_settings()  # type: ignore[attr-defined]

    def _on_list_context_menu(self, _event: Any) -> None:
        from quill.apps.quillville_menus import build_context_menu

        menu = build_context_menu(self, self.selected_row())
        try:
            self._list.PopupMenu(menu)
        finally:
            menu.Destroy()

    def _on_char_hook(self, event: Any) -> None:
        """Delete on the list, Escape in the search box: before the native control."""
        key = event.GetKeyCode()
        focused = wx.Window.FindFocus()
        plain = not (event.ControlDown() or event.AltDown() or event.ShiftDown())
        if plain and key in (wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE) and focused is self._list:
            wx.CallAfter(self.cmd_uninstall_app)  # type: ignore[attr-defined]
            return
        if plain and key == wx.WXK_ESCAPE and focused is self._search and self._search.GetValue():
            self._search.SetValue("")
            return
        event.Skip()

    # -- the search --------------------------------------------------------------- #

    def _on_search_text(self, _event: Any) -> None:
        self._populate_list()
        timer = getattr(self, "_search_timer", None)
        if timer is not None:
            timer.Stop()
        query = self._search.GetValue().strip()
        if not query:
            self._search_timer = None
            return
        self._search_timer = wx.CallLater(SEARCH_PAUSE_MS, self._say_best_match, query)

    def _say_best_match(self, query: str) -> None:
        """Once typing pauses: why the best match was chosen, said once per query."""
        self._search_timer = None
        if self._search.GetValue().strip() != query or query == self._said_for_query:
            return
        self._said_for_query = query
        best = getattr(self, "_best_match", None)
        if best is not None:
            self._announce(f"Best match: {best.why}.")  # type: ignore[attr-defined]
        elif self._shown:
            count = len(self._shown)
            self._announce(f"{count} {'app matches' if count == 1 else 'apps match'} the name.")  # type: ignore[attr-defined]
        else:
            self._announce("No app matches that.")  # type: ignore[attr-defined]

    # -- the View menu's lists -------------------------------------------------------- #

    def set_filter(self, which: Filter) -> None:
        """View > All Apps / Installed / Updates Available / Not Installed."""
        self._filter = which
        menu_bar = self.frame.GetMenuBar()  # type: ignore[attr-defined]
        item_id = getattr(self, "_filter_item_ids", {}).get(which)
        if menu_bar is not None and item_id is not None:
            menu_bar.Check(int(item_id), True)
        self._populate_list()
        count = len(self._shown)
        self._announce(f"{FILTERS[which]}: {count}.")  # type: ignore[attr-defined]

    # -- the status bar ----------------------------------------------------------------- #

    def updates_ready(self) -> int:
        return count_updates(getattr(self, "_rows", []))

    def updates_cell(self) -> str:
        if not self._releases_checked:
            return "Updates: could not check"
        ready = self.updates_ready()
        if not ready:
            return "No updates ready"
        return f"{ready} {'update' if ready == 1 else 'updates'} ready"

    def installed_cell(self) -> str:
        count = count_installed(self._rows)
        if not count:
            return "No apps installed"
        return f"{count} {'app' if count == 1 else 'apps'} installed"

    def last_checked_cell(self) -> str:
        return last_checked_text(
            self._settings.last_checked,  # type: ignore[attr-defined]
            self._check_problem,
            now=self._services.now(),  # type: ignore[attr-defined]
        )

    def _refresh_status_cells(self) -> None:
        bar = self.frame.GetStatusBar()  # type: ignore[attr-defined]
        if bar is None or bar.GetFieldsCount() < 4:
            return
        for index, text in (
            (1, self.installed_cell()),
            (2, self.updates_cell()),
            (3, self.last_checked_cell()),
        ):
            if bar.GetStatusText(index) != text:
                bar.SetStatusText(text, index)

    # -- What's New and News ---------------------------------------------------------------- #

    def _populate_releases(self) -> None:
        rows = recent_releases(self._rows) if self._releases_checked else []
        self._release_rows = rows
        lst = self._releases_list
        lst.DeleteAllItems()
        for index, item in enumerate(rows):
            lst.InsertItem(index, item.app_name)
            lst.SetItem(index, 1, item.release.version)
            lst.SetItem(index, 2, item.date)
        if rows:
            lst.SetItemState(0, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)
            self._set_box(self._release_notes, rows[0].notes)
        else:
            self._set_box(
                self._release_notes,
                "QuillVille has not been able to read the family's releases yet. "
                "Refresh, on the View menu, tries again.",
            )

    def _on_release_selected(self, event: Any) -> None:
        index = self._releases_list.GetFirstSelected()
        if 0 <= index < len(self._release_rows):
            self._set_box(self._release_notes, self._release_rows[index].notes)
        event.Skip()

    def _populate_news(self) -> None:
        # Only the messages aimed at this computer (quillville_messages.py).
        news = self._news_for_window()  # type: ignore[attr-defined]
        self._news_items = news
        lst = self._news_list
        lst.DeleteAllItems()
        from quill.core.quillville.messages import KIND_LABELS

        for index, item in enumerate(news):
            lst.InsertItem(index, item.date)
            # The kind leads, so "Urgent" is heard before the title.
            kind = KIND_LABELS.get(item.kind, "")
            lst.SetItem(index, 1, f"{kind}: {item.title}" if kind else item.title)
        if news:
            lst.SetItemState(0, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)
        self._show_news(0 if news else -1)
        self._deliver_messages()  # type: ignore[attr-defined]

    def _show_news(self, index: int) -> None:
        news = getattr(self, "_news_items", [])
        if 0 <= index < len(news):
            from quill.ui.family_news import message_text

            item = news[index]
            self._set_box(self._news_summary, message_text(item))
            self._news_button.Enable(bool(item.url))
        else:
            self._set_box(self._news_summary, "There is no news yet.")
            self._news_button.Enable(False)

    def _on_news_selected(self, event: Any) -> None:
        index = self._news_list.GetFirstSelected()
        self._show_news(index)
        # Read only when the person moved to it: filling the list selects the
        # first row too, and that is not reading it.
        if wx.Window.FindFocus() is self._news_list:
            self.mark_news_read(index)  # type: ignore[attr-defined]
        event.Skip()

    def _on_news_focus(self, event: Any) -> None:
        # Arriving in the list reads its selected row: that row is read. Marks
        # only; says nothing (GATE-13 -- the reader reads the row itself).
        event.Skip()
        self.mark_news_read(self._news_list.GetFirstSelected())  # type: ignore[attr-defined]

    def cmd_open_news(self) -> None:
        news = getattr(self, "_news_items", [])
        index = self._news_list.GetFirstSelected()
        if not 0 <= index < len(news) or not news[index].url:
            self._announce("This announcement has no page to open.")  # type: ignore[attr-defined]
            return
        if not self._services.open_url(news[index].url):  # type: ignore[attr-defined]
            self._announce(f"Could not open the browser. The page is {news[index].url}")  # type: ignore[attr-defined]
