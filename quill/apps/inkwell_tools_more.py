"""The rest of Quill Inkwell's tools: marks, tables, symbols, notes, help.

Split from :mod:`quill.apps.inkwell_tools` under GATE-11.

* **Two-point selection** (IW-SEL-1): Inkwell key and B marks the start, N the
  end; Y copies the text between, P appends it to the clipboard, Delete
  deletes it. Through UI Automation text ranges, in any program that has them.
* **Copy a Table** (IW-SEL-2, Ctrl+Alt+T): a cell, a row, a column, the headers
  or the whole table, as plain text with your separator.
* **Symbols and Emoji** (IW-SPELL-6) and **Insert by Alt Code** (IW-SPELL-5).
* **Quick Note** (IW-WRITE-4) and **Notes for Programs** (IW-WRITE-5).
* **Ask Inkwell How To** (IW-CMD-4) and **Copy Last Announcement** (IW-SEL-3).
"""

from __future__ import annotations

import datetime as _dt
from typing import Any

import wx

from quill.apps.inkwell_tools_help import InkwellToolsHelpMixin

__all__ = ["InkwellToolsMoreMixin"]


class InkwellToolsMoreMixin(InkwellToolsHelpMixin):
    """On ``QuillInkwellFrame`` through :class:`InkwellToolsMixin`."""

    frame: Any
    _data_dir: Any

    # -- what the tools keep ---------------------------------------------- #

    def _tools(self) -> Any:
        settings = getattr(self, "_tool_settings", None)
        if settings is None:
            from quill.core.inkwell_tools.settings import load_tool_settings

            settings = self._tool_settings = load_tool_settings(self._data_dir)
        return settings

    def _save_tools(self) -> None:
        from quill.core.inkwell_tools.settings import save_tool_settings

        try:
            save_tool_settings(self._data_dir, self._tools())
        except OSError:
            self._announce("Inkwell could not save that, check the data folder.")  # type: ignore[attr-defined]

    def _ask_text(self, prompt: str, title: str, value: str = "") -> str | None:
        """One line of text from the person, or ``None`` on Cancel."""
        dialog = wx.TextEntryDialog(self.frame, prompt, title, value)
        try:
            if self._show_modal_dialog(dialog, title) != wx.ID_OK:  # type: ignore[attr-defined]
                return None
            return str(dialog.GetValue())
        finally:
            dialog.Destroy()

    # -- two-point selection (IW-SEL-1) ------------------------------------- #

    def _mark(self) -> Any:
        from quill.platform.windows.foreground import foreground_window_info
        from quill.platform.windows.selection_text import mark_here

        return mark_here(foreground_window_info().hwnd)

    def mark_selection_start(self) -> None:
        mark = self._mark()
        if mark is None:
            self._announce("Inkwell cannot mark a place here: this program gives no text to mark.")  # type: ignore[attr-defined]
            return
        self._marks = [mark, None]
        self._announce("Start marked. Move to the end, then press the Inkwell key and N.")  # type: ignore[attr-defined]

    def _marked_text(self) -> str | None:
        from quill.platform.windows.selection_text import text_between

        marks = getattr(self, "_marks", None)
        if not marks or marks[0] is None:
            self._announce("Mark the start first: the Inkwell key, then B.")  # type: ignore[attr-defined]
            return None
        if marks[1] is None:
            self._announce("Mark the end first: the Inkwell key, then N.")  # type: ignore[attr-defined]
            return None
        text = text_between(marks[0], marks[1])
        if text is None:
            self._announce("The two marks are not in the same text. Mark the start again.")  # type: ignore[attr-defined]
        return text

    def mark_selection_end(self) -> None:
        from quill.platform.windows.selection_text import select_between

        marks = getattr(self, "_marks", None)
        if not marks or marks[0] is None:
            self._announce("Mark the start first: the Inkwell key, then B.")  # type: ignore[attr-defined]
            return
        mark = self._mark()
        if mark is None:
            self._announce("Inkwell cannot mark a place here.")  # type: ignore[attr-defined]
            return
        marks[1] = mark
        text = self._marked_text()
        if text is None:
            return
        words = len(text.split())
        selected = select_between(marks[0], marks[1])
        tail = ", selected" if selected else ""
        self._announce(  # type: ignore[attr-defined]
            f"End marked: {words} {'word' if words == 1 else 'words'} between the marks{tail}. "
            "Y copies, P appends, Delete deletes."
        )

    def copy_marked_text(self) -> None:
        text = self._marked_text()
        if text is None:
            return
        ok = self._copy_to_clipboard(text)  # type: ignore[attr-defined]
        words = len(text.split())
        self._announce(  # type: ignore[attr-defined]
            f"Copied {words} {'word' if words == 1 else 'words'}."
            if ok
            else "The clipboard could not be opened."
        )

    def append_marked_text(self) -> None:
        text = self._marked_text()
        if text is None:
            return
        before = self._clipboard_text()  # type: ignore[attr-defined]
        joined = f"{before}\n{text}" if before else text
        ok = self._copy_to_clipboard(joined)  # type: ignore[attr-defined]
        self._announce("Appended to the clipboard." if ok else "The clipboard could not be opened.")  # type: ignore[attr-defined]

    def delete_marked_text(self) -> None:
        from quill.core.external_text import TextCapability
        from quill.platform.windows.selection_text import select_between

        if self._marked_text() is None:
            return
        target = self._destination_now()  # type: ignore[attr-defined]
        if target is None or not target.supports(TextCapability.INSERT_TEXT):
            self._announce("This text cannot be changed, so nothing was deleted. Y copies it.")  # type: ignore[attr-defined]
            return
        if not select_between(self._marks[0], self._marks[1]) or not self._press_delete():
            self._announce("Nothing was deleted: this program would not select the marked text.")  # type: ignore[attr-defined]
            return
        self._marks = [None, None]
        self._announce("Deleted the marked text.")  # type: ignore[attr-defined]

    def _press_delete(self) -> bool:
        from quill.platform.windows.text_injector import send_key_checked

        return bool(send_key_checked("Delete").complete)

    # -- tables (IW-SEL-2) --------------------------------------------------- #

    def _read_table(self) -> Any:
        from quill.platform.windows.selection_text import focused_table

        return focused_table()

    def capture_table(self) -> None:
        """Ctrl+Alt+T: copy part of the table the cursor is in."""
        self._in_place(lambda _target: self._capture_table_here())  # type: ignore[attr-defined]

    def _capture_table_here(self) -> None:
        from quill.core.inkwell_tools.settings import TABLE_SEPARATORS
        from quill.core.inkwell_tools.tables import CAPTURE_PARTS, capture_text

        table = self._read_table()
        if table is None or not table.rows:
            self._announce("Table Capture works in a table: move into a cell first.")  # type: ignore[attr-defined]
            return
        part = self._tool_choose(  # type: ignore[attr-defined]
            "Copy a Table",
            f"&Copy, from a table of {table.size}:",
            "What to copy as plain text: the whole table, the row or column you are in, "
            "your cell, or the column headers. Values are separated by a tab, so it "
            "pastes into a spreadsheet as cells.",
            list(CAPTURE_PARTS),
        )
        if part is None:
            return
        separator = TABLE_SEPARATORS.get(self._tools().table_separator, "\t")
        text = capture_text(table, str(part), separator)
        if not text:
            self._announce("That part of the table has no text to copy.")  # type: ignore[attr-defined]
            return
        label = dict(CAPTURE_PARTS)[str(part)].lower()
        ok = self._copy_to_clipboard(text)  # type: ignore[attr-defined]
        self._announce(f"Copied {label}." if ok else "The clipboard could not be opened.")  # type: ignore[attr-defined]

    # -- symbols and Alt codes (IW-SPELL-5, IW-SPELL-6) ----------------------- #

    def _insert_char(self, target: Any, char: str) -> None:
        from quill.core.expansion.destination import HeldText

        self._insert_held(HeldText(char, target))  # type: ignore[attr-defined]

    def open_symbol_picker(self) -> None:
        """Ctrl+Shift+F2: search every emoji and symbol by name, and insert one."""
        self._in_place(self._pick_symbol_for)  # type: ignore[attr-defined]

    def _pick_symbol_for(self, target: Any) -> None:
        from quill.apps.inkwell_tools_windows import SymbolPickerDialog

        dialog = SymbolPickerDialog(self.frame, self._tools(), self._announce)  # type: ignore[attr-defined]
        try:
            ok = self._show_modal_dialog(dialog, "Symbols and Emoji") == wx.ID_OK  # type: ignore[attr-defined]
            char = dialog.chosen if ok else None
        finally:
            dialog.Destroy()
        if char:
            self._tools().note_symbol_used(char)
        self._save_tools()
        if char:
            self._insert_char(target, char)

    def open_alt_code(self) -> None:
        """Ctrl+Shift+F3: type an Alt code, such as 0233, and insert its character."""
        self._in_place(self._alt_code_for)  # type: ignore[attr-defined]

    def _alt_code_for(self, target: Any) -> None:
        from quill.apps.inkwell_tools_windows import AltCodeDialog

        dialog = AltCodeDialog(self.frame, self._tools(), self._announce, self._ask_text)  # type: ignore[attr-defined]
        try:
            ok = self._show_modal_dialog(dialog, "Insert by Alt Code") == wx.ID_OK  # type: ignore[attr-defined]
            char = dialog.chosen if ok else None
        finally:
            dialog.Destroy()
        self._save_tools()
        if ok and not char:
            self._announce("That code gives no character.")  # type: ignore[attr-defined]
        if char:
            self._insert_char(target, char)

    # -- notes (IW-WRITE-4, IW-WRITE-5) ---------------------------------------- #

    def open_quick_note(self) -> None:
        """Ctrl+Alt+N, and the tray: a note titled with the date and time."""
        from quill.apps.inkwell_tools_windows import QuickNoteDialog
        from quill.core.inkwell_tools.notes import note_title, note_when, notes_folder, save_note

        moment = _dt.datetime.now()
        title = note_title(moment)
        dialog = QuickNoteDialog(self.frame, note_when(moment))
        try:
            ok = self._show_modal_dialog(dialog, title) == wx.ID_OK  # type: ignore[attr-defined]
            text = str(dialog.text.GetValue()) if ok else ""
        finally:
            dialog.Destroy()
        if not ok:
            return
        if not text.strip():
            self._announce("The note was empty, so nothing was saved.")  # type: ignore[attr-defined]
            return
        try:
            path = save_note(text, moment, self._notes_folder() or notes_folder())
        except OSError:
            self._announce("The note could not be saved in Quill Notes.")  # type: ignore[attr-defined]
            return
        self._announce(f"Saved in Quill Notes as {path.name}.")  # type: ignore[attr-defined]

    def _notes_folder(self) -> Any:
        """The folder notes go in; the tests give their own."""
        return None

    def edit_program_notes(self) -> None:
        """Tools > Notes for Programs: your note for each program."""
        from quill.apps.inkwell_preference_pages import running_programs
        from quill.apps.inkwell_tools_windows import ProgramNotesDialog

        target = self._destination_now()  # type: ignore[attr-defined]
        first = str(getattr(target, "process_name", "") or "").lower()
        tools = self._tools()
        dialog = ProgramNotesDialog(self.frame, tools.program_notes, running_programs(), first)
        try:
            if self._show_modal_dialog(dialog, "Notes for Programs") != wx.ID_OK:  # type: ignore[attr-defined]
                return
            notes = dict(dialog.notes)
        finally:
            dialog.Destroy()
        tools.program_notes = notes
        self._save_tools()
        self._announce(
            f"Notes saved for {len(notes)} {'program' if len(notes) == 1 else 'programs'}."
        )  # type: ignore[attr-defined]

    def _front_process(self) -> str:
        from quill.platform.windows.foreground import foreground_window_info

        return str(foreground_window_info().process_name or "").lower()

    def show_program_note(self) -> None:
        """The Inkwell key and F: the note for the program in front, if it has one."""
        from quill.core.inkwell_tools.notes import program_label
        from quill.ui.inkwell_text_viewer import show_text

        process = self._front_process()
        note = self._tools().program_notes.get(process, "")
        if not note:
            name = program_label(process) or "this program"
            self._announce(  # type: ignore[attr-defined]
                f"No note for {name}. Add one in Tools, Notes for Programs."
            )
            return
        title = f"Note for {program_label(process)}"
        show_text(self.frame, self._viewer_places(), f"note:{process}", title, note)  # type: ignore[attr-defined]
