"""Quick Insert -- pick an abbreviation and insert its expansion.

The way to use an abbreviation without remembering it, and the only way to
reach an entry whose trigger mode is "manual". Type to filter, arrow to choose,
Enter to insert; the list starts in most-used order so the everyday entries are
one keystroke away.

Each row says what the entry is before it is used (IW-SR-4): its second column
is :func:`quill.core.expansion.review.summary` -- "3 lines, 2 fields: Name,
Date" -- which the screen reader reads with the row, so nothing has to be
announced on top of it (GATE-13). Review (Alt+R) shows the finished text
exactly as it will be typed, dates worked out and keys said in words, before
anything is typed; Group narrows the list to one group (IW-ORG-1). Hear (Alt+H)
reads the whole entry aloud and in braille with every variable named in words
-- "(cursor goes here)", "(today's date)" -- before it is chosen (IW-SR-4).
View (Alt+W) closes Quick Insert and opens the entry in a window that stays open
while you work (IW-TXT-2, :mod:`quill.ui.inkwell_text_viewer`).

Hardened dialog (A11Y-4): exposes show() and close(); callers never touch the
inner wx.Dialog.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.abbreviations import (
    Abbreviation,
    AbbreviationLibrary,
    quick_insert_order,
)
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip, dip_size
from quill.ui.spoken_name import set_spoken_name

#: The first row of the Group filter.
_ALL_GROUPS = "All groups"


class _ReviewDialog:
    """What an entry will type, read-only, with Insert and Back."""

    def __init__(self, parent: object, trigger: str, text: str) -> None:
        self.dialog = wx.Dialog(
            parent, title="Review Before Typing", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 440, 260))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self.dialog, label=f"&What {trigger} will type:"), 0, wx.ALL, 8)
        self.text = wx.TextCtrl(self.dialog, value=text, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.text.SetName(f"What {trigger} will type")
        self.text.SetHelpText(
            "The finished text, read-only: questions are shown with their starting "
            "answers, dates are worked out, and keys, waits and the cursor are said in "
            "brackets. Insert types it; Back returns to the list."
        )
        root.Add(self.text, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            ok = self.dialog.FindWindowById(wx.ID_OK)
            if ok is not None:
                ok.SetLabel("Insert")
                ok.SetDefault()
            cancel = self.dialog.FindWindowById(wx.ID_CANCEL)
            if cancel is not None:
                cancel.SetLabel("Back")
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="Insert",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Back",
        )
        self.text.SetFocus()

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()


class QuickInsertDialog:
    """A type-to-filter picker over the abbreviation library."""

    def __init__(self, parent: object, library: AbbreviationLibrary, announce: Any = None) -> None:
        # Says "no matches" -- the list emptying is not something the reader
        # announces while focus is in Find (#4698 row 21).
        self._announce = announce or (lambda _message: None)
        self._library = library
        self._summaries: dict[str, str] = {}
        self._entries = quick_insert_order(library)
        self._visible: list[Abbreviation] = list(self._entries)
        self._chosen: Abbreviation | None = None
        #: "insert", or "view" when View closed the picker to open the viewer.
        self.action = "insert"
        self._had_matches = True

        self.dialog = wx.Dialog(
            parent,
            title="Quick Insert",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 520, 380))

        root = wx.BoxSizer(wx.VERTICAL)

        filter_row = wx.BoxSizer(wx.HORIZONTAL)
        filter_row.Add(
            wx.StaticText(self.dialog, label="&Find:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4
        )
        self._filter_ctrl = wx.TextCtrl(self.dialog, style=wx.TE_PROCESS_ENTER)
        self._filter_ctrl.SetName("Filter abbreviations by name or text")
        filter_row.Add(self._filter_ctrl, 1, wx.EXPAND)
        filter_row.Add(
            wx.StaticText(self.dialog, label="&Group:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.LEFT | wx.RIGHT,
            4,
        )
        self._group_ctrl = wx.Choice(self.dialog, choices=self._group_choices())
        self._group_ctrl.SetName("Group")
        self._group_ctrl.SetHelpText(
            "Show only the abbreviations in one group, or All groups. A group is an "
            "abbreviation's Category; a group switched off is not listed."
        )
        self._group_ctrl.SetSelection(0)
        filter_row.Add(self._group_ctrl, 0)
        root.Add(filter_row, 0, wx.EXPAND | wx.ALL, 8)

        self._list = wx.ListCtrl(
            self.dialog, style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.BORDER_SUNKEN
        )
        self._list.SetName("Abbreviations")
        set_spoken_name(self._list, "Abbreviations")
        self._list.SetHelpText(
            "The abbreviations that match Find, most used first, each with how many "
            "lines it types and what it will ask. Enter inserts the selected one; "
            "Alt+R reviews exactly what will be typed first; Alt+H reads the whole "
            "text with its variables in words; Alt+W views it in a window that stays "
            "open; Ctrl+C copies what it expands to; the Applications key or Shift+F10 "
            "opens a menu with all of them."
        )
        self._list.InsertColumn(0, "Abbreviation", width=dip(self._list, 130))
        self._list.InsertColumn(1, "About", width=dip(self._list, 170))
        self._list.InsertColumn(2, "Expands to", width=dip(self._list, 230))
        self._list.InsertColumn(3, "Category", width=dip(self._list, 90))
        root.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        self._preview = wx.TextCtrl(
            self.dialog, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self.dialog, -1, 70)
        )
        self._preview.SetName("Full expansion of the selected abbreviation")
        set_spoken_name(self._preview, "Full expansion of the selected abbreviation")
        root.Add(self._preview, 0, wx.EXPAND | wx.ALL, 8)

        self._review_btn = wx.Button(self.dialog, label="&Review...")
        self._review_btn.SetHelpText(
            "Show the selected abbreviation exactly as it will be typed, with dates "
            "worked out, sections and keys said in words and where the cursor lands, "
            "before anything is typed. Insert from there types it; Back returns here."
        )
        self._review_btn.Bind(wx.EVT_BUTTON, lambda _e: self.review_selected())
        self._hear_btn = wx.Button(self.dialog, label="&Hear")
        self._hear_btn.SetHelpText(
            "Read the selected abbreviation aloud and in braille, the whole text, with "
            "every question, date, key and the cursor named in words. Nothing is typed."
        )
        self._hear_btn.Bind(wx.EVT_BUTTON, lambda _e: self.hear_selected())
        self._view_btn = wx.Button(self.dialog, label="Vie&w")
        self._view_btn.SetHelpText(
            "Close Quick Insert and open the selected abbreviation in a read-only window "
            "that stays open while you work, at the line you left it last time."
        )
        self._view_btn.Bind(wx.EVT_BUTTON, lambda _e: self.view_selected())
        actions = wx.BoxSizer(wx.HORIZONTAL)
        for button in (self._review_btn, self._hear_btn, self._view_btn):
            actions.Add(button, 0, wx.RIGHT, 6)
        root.Add(actions, 0, wx.LEFT | wx.RIGHT, 8)

        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            ok_btn = self.dialog.FindWindowById(wx.ID_OK)
            if ok_btn is not None:
                ok_btn.SetLabel("&Insert")
                ok_btn.SetDefault()
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)

        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="Insert",
            cancel_id=wx.ID_CANCEL,
        )

        self._filter_ctrl.Bind(wx.EVT_TEXT, self._on_filter)
        self._group_ctrl.Bind(wx.EVT_CHOICE, self._on_filter)
        # Down from the filter field moves into the list, so the whole dialog is
        # usable without leaving the keyboard's home position.
        self._filter_ctrl.Bind(wx.EVT_KEY_DOWN, self._on_filter_key)
        self._filter_ctrl.Bind(wx.EVT_TEXT_ENTER, self._on_accept)
        self._list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_selected)
        self._list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._on_accept)
        self._list.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        from quill.ui.list_context_menu import bind_list_context_menu

        bind_list_context_menu(self._list, self._context_rows)

        self._rebuild()
        self._filter_ctrl.SetFocus()

    # -- public API --------------------------------------------------------------

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()

    @property
    def chosen(self) -> Abbreviation | None:
        """The entry the user picked, or None when they cancelled."""
        return self._chosen

    # -- internals ---------------------------------------------------------------

    def _group_choices(self) -> list[str]:
        return [_ALL_GROUPS, *sorted({a.category for a in self._entries if a.category})]

    def _selected_group(self) -> str:
        control = getattr(self, "_group_ctrl", None)
        index = control.GetSelection() if control is not None else -1
        return str(control.GetString(index)) if index > 0 else ""

    def summary_of(self, entry: Abbreviation) -> str:
        """ "3 lines, 2 fields: Name, Date" for *entry*, worked out once."""
        found = self._summaries.get(entry.id)
        if found is None:
            from quill.core.expansion.review import summary

            try:
                found = summary(entry.expansion)
            except Exception:  # noqa: BLE001 - a template that will not parse is still listed
                found = ""
            self._summaries[entry.id] = found
        return found

    def _rebuild(self) -> None:
        query = self._filter_ctrl.GetValue().strip().lower()
        group = self._selected_group()
        entries = [a for a in self._entries if a.category == group] if group else self._entries
        if query:
            self._visible = [
                a
                for a in entries
                if query in a.abbreviation.lower()
                or query in a.expansion.lower()
                or query in a.description.lower()
            ]
        else:
            self._visible = list(entries)
        self._list.DeleteAllItems()
        for i, entry in enumerate(self._visible):
            self._list.InsertItem(i, entry.abbreviation)
            self._list.SetItem(i, 1, self.summary_of(entry))
            self._list.SetItem(i, 2, entry.expansion.replace("\n", " ")[:60])
            self._list.SetItem(i, 3, entry.category)
        window = getattr(self, "dialog", None)
        ok_btn = window.FindWindowById(wx.ID_OK) if window is not None else None
        if ok_btn is not None:
            # Dimmed with nothing to insert; Enter still says why (_on_accept).
            ok_btn.Enable(bool(self._visible))
        if self._visible:
            self._list.Select(0)
            self._list.EnsureVisible(0)
            self._update_preview(0)
        else:
            self._preview.SetValue("")
            if query and self._had_matches:
                self._announce(f"No abbreviations match {query}.")
        self._had_matches = bool(self._visible)

    def _update_preview(self, index: int) -> None:
        if 0 <= index < len(self._visible):
            self._preview.SetValue(self._visible[index].expansion)

    def _on_filter(self, _event: object) -> None:
        self._rebuild()

    def _on_filter_key(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() == wx.WXK_DOWN and self._visible:
            self._list.SetFocus()
            return
        event.Skip()

    def _on_selected(self, event: wx.ListEvent) -> None:
        self._update_preview(event.GetIndex())
        event.Skip()

    def _selected_entry(self) -> Abbreviation | None:
        index = self._list.GetFirstSelected()
        return self._visible[index] if 0 <= index < len(self._visible) else None

    def _context_rows(self) -> list[Any]:
        from quill.ui.list_context_menu import ContextRow

        chosen = self._selected_entry() is not None
        return [
            ContextRow("&Insert", "Enter", lambda: self._on_accept(None), chosen),
            ContextRow("&Review...", "Alt+R", self.review_selected, chosen),
            ContextRow("&Hear", "Alt+H", self.hear_selected, chosen),
            ContextRow("Vie&w", "Alt+W", self.view_selected, chosen),
            ContextRow("&Copy Expansion", "Ctrl+C", self.copy_selected, chosen),
        ]

    def review_text_of(self, entry: Abbreviation) -> str:
        """*entry* as it will be typed, with nested entries brought in."""
        from quill.core.expansion.compose import entry_template
        from quill.core.expansion.review import review_text
        from quill.core.expansion.template_fill import form_specs

        template, problem = entry_template(entry, self._library)
        if problem:
            return problem
        labels: list[str] = []
        for spec in form_specs(template):
            if spec.kind != "repeat" and spec.label not in labels:
                labels.append(spec.label)
        text = review_text(template)
        return f"Asks first: {', '.join(labels)}. Then types:\n{text}" if labels else text

    def review_selected(self) -> None:
        """Review before typing: the finished text, then Insert or Back."""
        entry = self._selected_entry()
        if entry is None:
            self._announce("No abbreviation selected.")
            return
        review = _ReviewDialog(self.dialog, entry.abbreviation, self.review_text_of(entry))
        try:
            accepted = review.show() == wx.ID_OK
        finally:
            review.close()
        if accepted:
            self._on_accept(None)
        else:
            self._list.SetFocus()

    def spoken_text_of(self, entry: Abbreviation) -> str:
        """*entry*'s whole text with its variables named in words (IW-SR-4)."""
        from quill.core.expansion.compose import entry_template
        from quill.core.expansion.review import spoken_template

        template, problem = entry_template(entry, self._library)
        if problem:
            return problem
        return f"{entry.abbreviation}: {spoken_template(template)}"

    def hear_selected(self) -> None:
        """Hear (Alt+H): the whole entry, said and brailled; nothing is typed."""
        entry = self._selected_entry()
        if entry is None:
            self._announce("No abbreviation selected.")
            return
        self._announce(self.spoken_text_of(entry))

    def view_selected(self) -> None:
        """View (Alt+W): close the picker; the caller opens the entry's viewer."""
        entry = self._selected_entry()
        if entry is None:
            self._announce("No abbreviation selected.")
            return
        self._chosen = entry
        self.action = "view"
        self.dialog.EndModal(wx.ID_OK)

    def copy_selected(self) -> None:
        """Ctrl+C on the list: what the selected abbreviation expands to."""
        from quill.ui.say_commands import set_clipboard_text

        entry = self._selected_entry()
        if entry is None:
            self._announce("No abbreviation selected.")
        elif set_clipboard_text(entry.expansion):
            self._announce(f"Copied what {entry.abbreviation} expands to.")
        else:
            self._announce("The clipboard is busy. Try again in a moment.")

    def _on_list_key(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() == ord("C") and event.GetModifiers() == wx.MOD_CONTROL:
            self.copy_selected()
            return
        event.Skip()

    def _on_accept(self, _event: object) -> None:
        index = self._list.GetFirstSelected()
        if index < 0 and self._visible:
            index = 0
        if 0 <= index < len(self._visible):
            self._chosen = self._visible[index]
            self.dialog.EndModal(wx.ID_OK)
            return
        # Enter with nothing matching inserts nothing, and says so, rather than
        # doing nothing at all (#4698 row 21).
        self._chosen = None
        self._announce("Nothing matches, so there is nothing to insert.")
