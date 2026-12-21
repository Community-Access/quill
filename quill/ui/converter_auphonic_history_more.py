"""Production History's report, one-file and Load Older actions (#2183, #2185).

The methods of :class:`~quill.ui.converter_auphonic_history_dialog.AuphonicHistoryDialog`
that ask Auphonic for something beyond a refresh, split out so the window's own
module stays inside its size budget. Each is reached from a button; the window
supplies the state they use (``_entries``, ``_offset``, ``_busy`` ...), and the
host supplies the actual requests as callables, so nothing here touches the
network or a file by itself.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import wx

from quill.core.publish.auphonic_account import RECENT_LIMIT
from quill.core.publish.auphonic_history import HistoryEntry


class HistoryMoreMixin:
    """Load Older, Production Report and Download File for the history window."""

    def older(self) -> None:
        """Ask for the next page of older productions (one explicit request)."""
        if self._load_older is None or self._offset is None:
            self._announce("Refresh from Auphonic first; then older productions can be loaded.")
            return
        if self._refreshing:
            self._announce("Still asking Auphonic.")
            return
        self._refreshing = True
        self._announce(f"Asking Auphonic for the next {RECENT_LIMIT} older productions...")
        self._load_older(self._offset, self.older_loaded)

    def older_loaded(self, entries: list[HistoryEntry] | None, message: str, got: int = 0) -> None:
        """Load Older's answer, on the UI thread (also called directly by tests)."""
        if not self:
            return
        self._refreshing = False
        if entries is not None:
            current = self.selected()
            self._entries = list(entries)
            more = self._offset is not None and got >= RECENT_LIMIT
            self._offset = self._offset + got if more and self._offset is not None else None
            self._reload(current.uuid if current is not None else "")
        self._announce(message)

    # -- the production report ------------------------------------------------------------

    def show_report(self) -> None:
        """Put the report in Details: the kept one, or one read from Auphonic now."""
        entry = self.selected()
        if entry is None or self._report is None:
            return
        if entry.report:
            self._focus_report(entry)
            return
        if self._busy:
            self._announce("Still asking Auphonic.")
            return
        self._busy = True
        self._announce("Asking Auphonic for the production report...")
        self._report(entry, self.reported)

    def reported(self, uuid: str, lines: list[str] | None, message: str) -> None:
        """The report's answer, on the UI thread (also called directly by tests)."""
        if not self:
            return
        self._busy = False
        entry = next((e for e in self._entries if e.uuid == uuid), None)
        if lines is None or entry is None:
            self._announce(message)
            return
        entry.report = list(lines)
        self._focus_report(entry)

    def _focus_report(self, entry: HistoryEntry) -> None:
        if self.selected() is entry:
            self._show_details()
        self._announce(f"Report for {entry.title}: {entry.report[0]} It is in Details.")
        self._details.SetFocus()

    # -- one file ---------------------------------------------------------------------------

    def download_file(self) -> None:
        entry = self.selected()
        if entry is None or self._list_files is None:
            return
        if self._busy:
            self._announce("Still asking Auphonic.")
            return
        self._busy = True
        self._announce("Asking Auphonic which files this production holds...")
        self._list_files(entry, self.files_listed)

    def files_listed(self, choices: list[Any] | None, message: str) -> None:
        """The file list's answer, on the UI thread: pick one, then where to save it."""
        if not self:
            return
        self._busy = False
        entry = self.selected()
        if not choices or entry is None or self._save_file is None:
            self._announce(message)
            return
        index = self._choose_file(self, [c.label for c in choices])
        if index is None or not 0 <= index < len(choices):
            self._announce("Nothing was downloaded.")
            return
        choice = choices[index]
        folder = entry.out_dir if entry.out_dir and Path(entry.out_dir).is_dir() else ""
        picked = self._choose_target(self, folder, choice.filename)
        if not picked:
            self._announce("Nothing was downloaded.")
            return
        self._busy = True
        self._asked = Path(picked)
        self._announce(f"Downloading {choice.filename}...")
        self._save_file(choice, self._asked, self.file_saved)

    def file_saved(self, path: Path | None, message: str) -> None:
        """The download's answer, on the UI thread (also called directly by tests)."""
        if not self:
            return
        self._busy = False
        if path is None:
            self._announce(message)
            return
        words = f"Saved {path.name} in {path.parent}."
        asked = getattr(self, "_asked", None)
        if asked is not None and path != asked:
            words += f" A file named {asked.name} was already there, so it was not replaced."
        self._announce(words)


def choose_one_file(parent: wx.Window, labels: list[str]) -> int | None:
    """The index of the file picked from *labels*, or ``None`` when cancelled."""
    with wx.SingleChoiceDialog(parent, "Which file?", "Download File", labels) as picker:
        if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
            return None
        return int(picker.GetSelection())


def choose_save_target(parent: wx.Window, folder: str, name: str) -> str:
    """Where to save *name* (Save As), or ``""``. A taken name is numbered later, never replaced."""
    with wx.FileDialog(
        parent,
        "Save the file as",
        defaultDir=folder,
        defaultFile=name,
        style=wx.FD_SAVE,  # no overwrite prompt: the download never replaces a file
    ) as picker:
        if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
            return ""
        return str(Path(picker.GetPath()))
