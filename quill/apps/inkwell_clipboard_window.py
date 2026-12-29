"""Clipboard History: the list of what you copied, its search, and its commands.

IW-CLIP-9 and IW-CLIP-10. A search box, then the list -- newest first, each
row saying where it is in the marked order, what it is and its first words,
which program it came from and whether it is pinned -- then the commands as
buttons, and the same commands on the list's context menu (the Applications
key or Shift+F10), default first.

On the list: **Enter** pastes the entry where you were working when the window
opened (or copies it, when there was nowhere to paste); **Space** marks it,
**full stop** unmarks it and **slash** clears every mark; **Delete** deletes;
**F2** names; **Ctrl+C** copies it back to the clipboard; **Ctrl+K** opens a
web address in your browser and **Ctrl+E** shows a file or folder in File
Explorer (IW-CLIP-9). Each button and menu row is enabled exactly when it can
act on the selected entry (:func:`presentation.entry_can`): Open Link on a web
address, Open Folder on a file or a path, the text commands not on a picture.

**Pictures** are listed by their shape and size ("Image, 1024 by 768, 3.1
MB") with the program they came from. Enter and Copy Back put the picture
back; Enter then presses Ctrl+V where you were working.

**Clipman's entries** (IW-CLIP-17), when Clipman is on this computer, follow
Inkwell's own in the same list, from a fresh ``--export`` snapshot made as the
window opens and again on **F5**; the From column says Clipman. They are read,
never written back: pasting or copying one is just a paste, and the commands
that change an entry are dimmed on them. A history Clipman keeps behind a
password asks for it once; it is held only while the window is open. Without
Clipman nothing about the window changes.

**Paste in Order** starts a run over the marked entries and closes the window,
so the next Ctrl+V in your program pastes the first. **Combine** joins the
marked entries into one, with a separator you choose, and copies it.

Nothing here speaks what the screen reader already says. A command's outcome
is said (marked, pinned, deleted); the list's own rows are read by the reader.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.clipboard_history import presentation
from quill.core.clipboard_history.model import (
    EntryKind,
    folder_target,
    link_target,
    spoken_summary,
)
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip, dip_size
from quill.ui.list_context_menu import ContextRow, bind_list_context_menu
from quill.ui.spoken_name import set_spoken_name

__all__ = ["HISTORY_TITLE", "ClipboardHistoryWindow"]

HISTORY_TITLE = "Clipboard History"

_COLUMN_WIDTHS = (80, 330, 100, 60)


class ClipboardHistoryWindow(wx.Dialog):
    """The history list and its commands; ``paste_text`` is set when Enter pasted."""

    def __init__(self, parent: Any, host: Any, service: Any, *, note: str = "") -> None:
        super().__init__(
            parent,
            title=HISTORY_TITLE,
            size=dip_size(parent, 640, 460),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._host = host
        self._service = service
        self._visible: list[Any] = []
        #: Clipman's entries from the last snapshot, as rows (never stored).
        self._clipman_rows: list[Any] = []
        #: Shown only when Clipman is on this computer.
        self.shows_clipman = bool(host._clipman_view_wanted())
        #: Clipman's history password, asked once and held only while open.
        self._clipman_password: str | None = None
        #: The text Enter chose to paste where you were working, or "".
        self.paste_text = ""
        #: The picture entry Enter chose to paste, or "".
        self.paste_image_id = ""
        #: True when Paste in Order started, so the caller goes back to your program.
        self.started_run = False
        root = wx.BoxSizer(wx.VERTICAL)
        gap = dip(self, 8)

        root.Add(wx.StaticText(self, label="&Search:"), 0, wx.LEFT | wx.TOP | wx.RIGHT, gap)
        self._search = wx.TextCtrl(self)
        self._search.SetName("Search")
        self._search.SetHelpText(
            "Type words to show only the entries that hold them, in any order: their "
            "text, their name or the program they came from. Empty shows every entry."
        )
        root.Add(self._search, 0, wx.EXPAND | wx.ALL, gap)

        root.Add(wx.StaticText(self, label="&Entries:"), 0, wx.LEFT | wx.RIGHT, gap)
        self._list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.BORDER_SUNKEN)
        set_spoken_name(self._list, "Entries")
        self._list.SetHelpText(
            "What you copied, newest first: where the entry is in the marked order, "
            "what it is and its first words, the program it came from, and whether "
            "it is pinned. Enter pastes it where you were working; Space marks it, "
            "full stop unmarks it and slash clears every mark; Delete deletes it; F2 "
            "names it; Ctrl+C copies it back; Ctrl+K opens a web address and Ctrl+E "
            "shows a file or folder. When Clipman is on this computer its entries "
            "follow Inkwell's, read from Clipman as the window opens; F5 reads them "
            "again. The Applications key or Shift+F10 opens a menu of everything you "
            "can do with it."
        )
        for index, title in enumerate(presentation.ROW_COLUMNS):
            self._list.InsertColumn(index, title, width=dip(self, _COLUMN_WIDTHS[index]))
        root.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)

        self._note = wx.StaticText(self, label=note or service.store.load_problem or "")
        root.Add(self._note, 0, wx.ALL, gap)

        grid = wx.WrapSizer(wx.HORIZONTAL)
        self._buttons: dict[str, wx.Button] = {}
        for key, label, help_text in (
            ("paste", "&Paste", "Paste the selected entry where you were working, and close."),
            ("copy", "&Copy Back", "Put the selected entry back on the clipboard."),
            ("open_link", "&Open Link", "Open the selected web address in your browser."),
            ("open_folder", "Open &Folder", "Show the selected file or folder in File Explorer."),
            ("pin", "P&in or Unpin", "Pin the selected entry so it is never removed, or unpin it."),
            ("name", "Na&me...", "Give the selected entry a name, said instead of its words."),
            ("delete", "&Delete", "Delete the selected entry from the history."),
            ("order", "Paste in O&rder", "Paste the marked entries one per Ctrl+V, in order."),
            ("combine", "Com&bine...", "Join the marked entries into one and copy it."),
            ("abbreviation", "Make an Abbre&viation...", "Save the entry as an abbreviation."),
            ("clipman", "Send to C&lipman", "Send the entry, or the marked ones, to Clipman."),
            ("clear", "Clear &All...", "Delete every entry; pinned entries are kept."),
        ):
            button = wx.Button(self, label=label)
            button.SetHelpText(help_text)
            button.Bind(wx.EVT_BUTTON, lambda _e, k=key: self.run(k))
            grid.Add(button, 0, wx.ALL, dip(self, 3))
            self._buttons[key] = button
        root.Add(grid, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)

        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Close the clipboard history. Marks are kept until Inkwell closes.")
        root.Add(close, 0, wx.ALIGN_RIGHT | wx.ALL, gap)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, escape_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)
        self.SetSizer(root)

        self._search.Bind(wx.EVT_TEXT, lambda _e: self.refresh())
        self._list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _e: self.run("paste"))
        self._list.Bind(wx.EVT_LIST_ITEM_SELECTED, lambda _e: self._sync_buttons())
        self._list.Bind(wx.EVT_CHAR, self._on_list_char)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)
        bind_list_context_menu(self._list, self.context_rows)
        self.refresh()
        self._list.SetFocus()
        if self.shows_clipman:
            self.refresh_clipman()

    # -- the rows ------------------------------------------------------------ #

    def selected(self) -> Any:
        index = self._list.GetFirstSelected()
        return self._visible[index] if 0 <= index < len(self._visible) else None

    def refresh(self, *, note: str = "") -> None:
        """Rebuild the rows from the history, keeping the selection where it was."""
        if note:
            self._note.SetLabel(note)
        chosen = self.selected()
        index = self._list.GetFirstSelected()
        query = self._search.GetValue().strip()
        service = self._service
        own = service.search(query) if query else service.store.entries()
        self._visible = own + presentation.clipman_rows(self._clipman_rows, own, query)
        self._list.DeleteAllItems()
        for row, entry in enumerate(self._visible):
            columns = presentation.row_columns(entry, service.marks.position(entry.entry_id))
            self._list.InsertItem(row, columns[0])
            for column, text in enumerate(columns[1:], start=1):
                self._list.SetItem(row, column, text)
        if self._visible:
            ids = [entry.entry_id for entry in self._visible]
            if chosen is not None and chosen.entry_id in ids:
                index = ids.index(chosen.entry_id)
            index = min(max(index, 0), len(self._visible) - 1)
            self._list.Select(index)
            self._list.Focus(index)
        self._sync_buttons()

    def can(self, command: str) -> bool:
        """Whether *command* can act now, on the selected entry or the marks."""
        has_marks = len(self._service.marks) > 0
        if command in ("order", "combine", "clear_marks"):
            return has_marks
        if command == "clear":
            return len(self._service.store) > 0
        if command == "refresh_clipman":
            return self.shows_clipman
        if command == "clipman":
            return has_marks or presentation.entry_can(command, self.selected())
        return presentation.entry_can(command, self.selected())

    def _sync_buttons(self) -> None:
        for key, button in self._buttons.items():
            button.Enable(self.can(key))

    def context_rows(self) -> list[ContextRow]:
        can = self.can

        def row(label: str, key: str, command: str, separator: bool = False) -> ContextRow:
            return ContextRow(label, key, lambda: self.run(command), can(command), separator)

        rows = [
            row("&Paste", "Enter", "paste"),
            row("&Copy Back", "Ctrl+C", "copy"),
            row("&Open Link", "Ctrl+K", "open_link"),
            row("Open &Folder", "Ctrl+E", "open_folder"),
            row("&Mark", "Space", "mark", True),
            row("&Unmark", "Period", "unmark"),
            row("Clear Mar&ks", "Slash", "clear_marks"),
            row("P&in or Unpin", "Ctrl+P", "pin", True),
            row("Na&me...", "F2", "name"),
            row("&Delete", "Delete", "delete"),
            row("Paste in O&rder", "Ctrl+R", "order", True),
            row("Com&bine...", "Ctrl+B", "combine"),
            row("Make an Abbre&viation...", "Ctrl+N", "abbreviation"),
            row("Store in a Clip &Slot...", "Ctrl+T", "slot"),
            row("Send to C&lipman", "Ctrl+L", "clipman"),
        ]
        if self.shows_clipman:
            rows.append(row("Refresh Clipman's &Entries", "F5", "refresh_clipman", True))
        return rows

    # -- Clipman's entries (IW-CLIP-17) -------------------------------------- #

    def refresh_clipman(self, *, announce: bool = False) -> None:
        """Ask Clipman for a fresh snapshot; its rows replace the last ones when it comes."""
        if not self.shows_clipman:
            self._host._announce(presentation.CLIPMAN_MISSING)
            return
        self._host.fetch_clipman_view(self, password=self._clipman_password, announce=announce)

    def show_clipman(self, entries: Any, *, announce: bool = False) -> None:
        """A snapshot arrived (UI thread): show its entries, or ask for its password once."""
        from quill.core.clipboard_history.clipman import ClipmanPasswordRequiredError

        if isinstance(entries, ClipmanPasswordRequiredError):
            if self._clipman_password is not None:
                self._clipman_password = None
                self.clipman_failed(
                    "That is not Clipman's history password. F5 asks again.", announce=True
                )
                return
            asked = self._host._ask_clipman_password(
                "Clipman keeps its history behind a password. Type it to see Clipman's "
                "entries here; Inkwell holds it only while this window is open."
            )
            if not asked:
                self.clipman_failed("Clipman's entries need its password. F5 asks again.")
                return
            self._clipman_password = asked
            self.refresh_clipman(announce=announce)
            return
        self._clipman_rows = self._service.clipman_view(list(entries or []))
        count = len(self._clipman_rows)
        noun = "entry" if count == 1 else "entries"
        verb = "follows" if count == 1 else "follow"
        self.refresh(note=f"Clipman's {count} {noun} {verb} Inkwell's. F5 reads them again.")
        if announce:
            self._host._announce(f"Read {count} Clipman {noun}.")

    def clipman_failed(self, sentence: str, *, announce: bool = False) -> None:
        """A snapshot could not be made: say so, and keep the rows already shown."""
        self.refresh(note=sentence)
        if announce:
            self._host._announce(sentence)

    # -- keys ---------------------------------------------------------------- #

    def _on_list_char(self, event: Any) -> None:
        char = chr(event.GetUnicodeKey()) if event.GetUnicodeKey() else ""
        action = presentation.list_key_action(char) if not event.HasAnyModifiers() else ""
        if action:
            self.run(action)
            return
        event.Skip()

    #: Ctrl+letter -> command, anywhere in the window.
    _CTRL_KEYS = {
        ord("C"): "copy",
        ord("P"): "pin",
        ord("R"): "order",
        ord("B"): "combine",
        ord("N"): "abbreviation",
        ord("T"): "slot",
        ord("L"): "clipman",
        ord("K"): "open_link",
        ord("E"): "open_folder",
    }

    def _on_char_hook(self, event: Any) -> None:
        code = event.GetKeyCode()
        in_list = wx.Window.FindFocus() is self._list
        if event.ControlDown() and not event.AltDown() and code in self._CTRL_KEYS:
            if code == ord("C") and not in_list:
                event.Skip()  # Ctrl+C in the search box copies its text
                return
            self.run(self._CTRL_KEYS[code])
            return
        if code == wx.WXK_F5 and not event.HasAnyModifiers():
            self.run("refresh_clipman")
            return
        if in_list and not event.HasAnyModifiers() and code in (wx.WXK_DELETE, wx.WXK_F2):
            self.run("delete" if code == wx.WXK_DELETE else "name")
            return
        event.Skip()

    # -- the commands -------------------------------------------------------- #

    def run(self, command: str) -> None:
        """One command on the selected entry or the marks; says what happened."""
        entry = self.selected()
        service = self._service
        say = self._host._announce
        needs_entry = command in (
            "paste", "copy", "pin", "name", "delete", "mark", "unmark", "abbreviation", "slot",
            "open_link", "open_folder",
        )  # fmt: skip
        if needs_entry and entry is None:
            say(presentation.NO_ENTRY)
            return
        if command == "refresh_clipman":
            self.refresh_clipman(announce=True)
            return
        refusal = presentation.entry_refusal(command, entry) if entry is not None else ""
        if refusal and (needs_entry or not len(service.marks)):
            say(refusal)
            return
        clipman_row = entry is not None and presentation.is_clipman_row(entry)
        if command == "paste":
            if entry.kind is EntryKind.IMAGE:
                self.paste_image_id = entry.entry_id
            elif clipman_row:
                self.paste_text = entry.text
            else:
                self.paste_text = service.entry_text(entry.entry_id).text
            self.EndModal(wx.ID_OK)
        elif command == "copy":
            if clipman_row:
                say(service.copy_text(entry.text, spoken_summary(entry)))
            else:
                say(service.copy_back(entry.entry_id))
        elif command == "open_link":
            self._host.open_history_link(link_target(entry))
        elif command == "open_folder":
            self._host.open_history_folder(folder_target(entry))
        elif command == "mark":
            say(service.mark(entry.entry_id))
        elif command == "unmark":
            say(service.unmark(entry.entry_id))
        elif command == "clear_marks":
            say(service.clear_marks())
        elif command == "pin":
            say(service.set_pinned(entry.entry_id, not entry.pinned))
        elif command == "name":
            self._name(entry)
        elif command == "delete":
            say(service.delete(entry.entry_id))
        elif command == "clear":
            self._clear_all()
        elif command == "order":
            self._paste_in_order()
            return
        elif command == "combine":
            self._combine()
        elif command == "abbreviation":
            self._host.new_from_clipboard(entry.text)
        elif command == "slot":
            self._host.choose_slot_and("store", entry.text)
        elif command == "clipman":
            self._send_to_clipman(entry)
        self.refresh()

    def _name(self, entry: Any) -> None:
        dialog = wx.TextEntryDialog(
            self,
            "A name for this entry. It is said instead of its first words; leave it "
            "empty to remove the name.",
            "Name Entry",
            entry.name,
        )
        try:
            if self._host._show_modal_dialog(dialog, "Name Entry") == wx.ID_OK:
                self._host._announce(self._service.rename(entry.entry_id, dialog.GetValue()))
        finally:
            dialog.Destroy()

    def _clear_all(self) -> None:
        dialog = wx.MessageDialog(
            self,
            "Delete every entry in the clipboard history? Pinned entries are kept.",
            "Clear the Clipboard History",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        )
        try:
            answer = self._host._show_modal_dialog(dialog, "Clear the Clipboard History")
        finally:
            dialog.Destroy()
        if answer == wx.ID_YES:
            self._host._announce(self._service.clear_all(keep_pinned=True))

    def _paste_in_order(self) -> None:
        if not len(self._service.marks):
            self._host._announce(presentation.NO_MARKS)
            return
        self._host.start_paste_in_order()
        self.started_run = self._service.paste_in_order_active
        if self.started_run:
            self.EndModal(wx.ID_OK)

    def _combine(self) -> None:
        from quill.core.clip_library import COMBINE_SEPARATORS
        from quill.core.clipboard_history.config import separator_label

        if not len(self._service.marks):
            self._host._announce(presentation.NO_MARKS)
            return
        labels = list(COMBINE_SEPARATORS)
        dialog = wx.SingleChoiceDialog(
            self,
            "Join the marked entries, in the order you marked them, with:",
            "Combine Marked Entries",
            labels,
        )
        current = separator_label(self._service.config.combine_separator)
        if current in labels:
            dialog.SetSelection(labels.index(current))
        try:
            if self._host._show_modal_dialog(dialog, "Combine Marked Entries") != wx.ID_OK:
                return
            separator = COMBINE_SEPARATORS[labels[dialog.GetSelection()]]
        finally:
            dialog.Destroy()
        count = len(self._service.marks)
        text = self._service.combine_marked(separator)
        self._host._announce(self._service.copy_text(text, f"{count} entries, combined"))

    def _send_to_clipman(self, entry: Any) -> None:
        facts = self._host._clipman_facts()
        if self._host._clipboard_or_say("clipman_send", **facts) is None:
            return
        marked = [self._service.store.get(i) for i in self._service.marks.ids()]
        rows = [(e.text, e.name) for e in marked if e is not None and e.text]
        if rows:
            self._host.send_entries_to_clipman(rows)
        elif entry is not None:
            self._host.send_text_to_clipman(entry.text)
