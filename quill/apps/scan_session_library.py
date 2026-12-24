"""Opt-in local browser for saved QUILL Scan sessions."""

from __future__ import annotations

import zipfile
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

import wx

from quill.io.scanning.library_management import (
    backup_library,
    backup_session,
    empty_trash,
    restore_library,
    restore_session,
    trash_session,
    trashed_sessions,
)
from quill.io.scanning.session import read_session
from quill.io.scanning.session_library import (
    SearchLimits,
    SessionLibraryIndex,
    SessionSearchError,
    SessionSearchHit,
    SessionSearchResult,
    list_sessions,
    search_sessions,
)
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog

__all__ = [
    "SessionLibraryDialog",
    "open_library_session",
    "open_session_library",
]


def open_library_session(host, path: Path) -> bool:
    """Open one selected result through Scan's existing host confirmation flow.

    The host must provide ``confirm_discard``, ``worker``, ``finish``,
    ``select_page``, and the session fields used by ``ScanSessions``. The live
    session is not replaced until the selected file has passed ``read_session``.
    """
    path = Path(path)
    if host.busy or path.suffix.casefold() != ".qscan":
        return False
    if not host.confirm_discard():
        return False

    staged = TemporaryDirectory(prefix="quill-scan-library-open-")
    in_pages = host.page_list.HasFocus()
    host.busy = True
    host.editor.SetEditable(False)
    host.page_list.Disable()
    host.say(f"Opening {path.name}.")

    def complete(result: Future) -> None:
        if getattr(host, "closed", False):
            staged.cleanup()
            return
        host.page_list.Enable()
        if in_pages and not host.page_list.HasFocus():
            host.page_list.SetFocus()
        host.editor.SetEditable(host.current is not None)
        if result.exception():
            staged.cleanup()
            host.finish(
                f"Could not open {path.name}. The current session was not changed. "
                "Check the file, free space and permissions."
            )
            return

        old_storage = host.storage
        host.pages, selected = result.result()
        host.storage = staged
        host.move_history = ()
        host.current = None
        host.page_list.SetItems([page.label(index) for index, page in enumerate(host.pages, 1)])
        host.select_page(selected)
        old_storage.cleanup()
        host.unsaved = False
        host.finish(f"Opened {path.name}.")

    try:
        host.worker(partial(read_session, path, Path(staged.name)), complete)
    except Exception:
        staged.cleanup()
        host.page_list.Enable()
        host.editor.SetEditable(host.current is not None)
        host.busy = False
        raise
    return True


class SessionLibraryDialog(wx.Dialog):
    """Accessible read-only folder search with explicit per-file failures."""

    def __init__(
        self,
        parent,
        *,
        on_open: Callable[[Path], bool],
        folder: Path | None = None,
        limits: SearchLimits | None = None,
        on_folder: Callable[[Path], bool] | None = None,
    ):
        super().__init__(parent, title="Scan session library")
        self._on_open = on_open
        self._limits = limits or SearchLimits()
        self._on_folder = on_folder
        self._folder = Path(folder) if folder is not None else None
        self._rows: list[SessionSearchHit | SessionSearchError] = []
        self._search_future: Future | None = None
        self._cancel_event = None
        self._closing = False
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="quill-scan-library")

        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(
            wx.StaticText(
                panel,
                label=(
                    "Search, back up, open and restore saved .qscan files in the local "
                    "session library. Searches include corrected page text and metadata."
                ),
            ),
            0,
            wx.EXPAND | wx.ALL,
            8,
        )

        folder_row = wx.BoxSizer(wx.HORIZONTAL)
        folder_row.Add(
            wx.StaticText(panel, label="Selected folder:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            8,
        )
        self.folder_text = wx.TextCtrl(panel, style=wx.TE_READONLY, name="Selected folder")
        self.folder_text.SetHelpText("The folder containing saved Scan sessions to search.")
        folder_row.Add(self.folder_text, 1, wx.EXPAND | wx.RIGHT, 8)
        self.choose_button = wx.Button(panel, label="Choose folder...")
        self.choose_button.SetHelpText("Pick a different folder of saved Scan sessions to search.")
        folder_row.Add(self.choose_button, 0)
        layout.Add(folder_row, 0, wx.EXPAND | wx.ALL, 8)

        self.subfolders = wx.CheckBox(
            panel,
            label="Include subfolders",
            name="Include subfolders",
        )
        self.subfolders.SetHelpText("Search .qscan files in folders below the selected folder.")
        layout.Add(self.subfolders, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        query_row = wx.BoxSizer(wx.HORIZONTAL)
        query_row.Add(
            wx.StaticText(panel, label="Search corrected page text:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            8,
        )
        self.query_text = wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER, name="Search text")
        self.query_text.SetHelpText("Enter a word or phrase to find in corrected page text.")
        query_row.Add(self.query_text, 1, wx.EXPAND | wx.RIGHT, 8)
        self.search_button = wx.Button(panel, label="Search")
        self.search_button.SetHelpText(
            "Search the saved sessions for the words in Search text. Results appear in "
            "Sessions found; pressing Enter in Search text does the same."
        )
        query_row.Add(self.search_button, 0)
        self.list_button = wx.Button(panel, label="List all sessions")
        self.list_button.SetHelpText("List every saved session in the folder, without searching.")
        query_row.Add(self.list_button, 0, wx.LEFT, 6)
        self.cancel_button = wx.Button(panel, label="Cancel search")
        self.cancel_button.SetHelpText(
            "Stop a search that is still running. What was found so far stays listed."
        )
        self.cancel_button.Disable()
        query_row.Add(self.cancel_button, 0, wx.LEFT, 6)
        layout.Add(query_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        layout.Add(wx.StaticText(panel, label="Sessions found:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.results = wx.ListCtrl(
            panel,
            style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.BORDER_SUNKEN,
            name="Session search results",
        )
        self.results.InsertColumn(0, "Filename")
        self.results.InsertColumn(1, "Page")
        self.results.InsertColumn(2, "Excerpt or error")
        self.results.SetHelpText(
            "Search results show the saved filename, page number and corrected-text excerpt. "
            "Errors are listed here too."
        )
        layout.Add(self.results, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        self.status = wx.StaticText(panel, label="Choose a folder and enter search text.")
        layout.Add(self.status, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.AddStretchSpacer()
        self.open_button = wx.Button(panel, wx.ID_OPEN, label="Open selected session")
        self.open_button.Disable()
        buttons.Add(self.open_button, 0, wx.RIGHT, 8)
        self.backup_button = wx.Button(panel, label="Back up selected")
        self.backup_button.Disable()
        buttons.Add(self.backup_button, 0, wx.RIGHT, 8)
        self.trash_button = wx.Button(panel, label="Move selected to trash")
        self.trash_button.Disable()
        buttons.Add(self.trash_button, 0, wx.RIGHT, 8)
        self.restore_button = wx.Button(panel, label="Restore from trash")
        buttons.Add(self.restore_button, 0, wx.RIGHT, 8)
        self.index_button = wx.Button(panel, label="Rebuild search index")
        buttons.Add(self.index_button, 0, wx.RIGHT, 8)
        self.library_backup_button = wx.Button(panel, label="Back up library...")
        buttons.Add(self.library_backup_button, 0, wx.RIGHT, 8)
        self.library_restore_button = wx.Button(panel, label="Restore library backup...")
        buttons.Add(self.library_restore_button, 0, wx.RIGHT, 8)
        self.empty_trash_button = wx.Button(panel, label="Empty trash...")
        buttons.Add(self.empty_trash_button, 0, wx.RIGHT, 8)
        # Each sentence is set by name, at its button: F1's audit reads it there.
        self.open_button.SetHelpText(
            "Open the selected saved session after unsaved-work confirmation."
        )
        self.backup_button.SetHelpText("Copy the selected session into the library backup folder.")
        self.trash_button.SetHelpText("Move the selected session into reversible library trash.")
        self.restore_button.SetHelpText("Choose and restore a session from library trash.")
        self.index_button.SetHelpText("Rebuild and verify the local full-text session index.")
        self.library_backup_button.SetHelpText(
            "Create a verified ZIP backup of all library sessions."
        )
        self.library_restore_button.SetHelpText("Restore valid sessions from a library backup.")
        self.empty_trash_button.SetHelpText("Permanently remove sessions in library trash.")
        self.close_button = wx.Button(panel, wx.ID_CANCEL, label="Close")
        self.close_button.SetHelpText("Close the library and return to Scan.")
        buttons.Add(self.close_button, 0)
        layout.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(layout)

        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.SetSizerAndFit(outer)
        self.SetMinSize(self.FromDIP((760, 440)))

        self.choose_button.Bind(wx.EVT_BUTTON, self._choose_folder)
        self.search_button.Bind(wx.EVT_BUTTON, self._start_search)
        self.list_button.Bind(wx.EVT_BUTTON, self._list_sessions)
        self.query_text.Bind(wx.EVT_TEXT_ENTER, self._start_search)
        self.cancel_button.Bind(wx.EVT_BUTTON, self._cancel_search)
        self.results.Bind(wx.EVT_LIST_ITEM_SELECTED, self._selection_changed)
        self.results.Bind(wx.EVT_LIST_ITEM_DESELECTED, self._selection_changed)
        self.results.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._open_selected)
        self.open_button.Bind(wx.EVT_BUTTON, self._open_selected)
        self.backup_button.Bind(wx.EVT_BUTTON, self._backup_selected)
        self.trash_button.Bind(wx.EVT_BUTTON, self._trash_selected)
        self.restore_button.Bind(wx.EVT_BUTTON, self._restore_from_trash)
        self.index_button.Bind(wx.EVT_BUTTON, self._rebuild_index)
        self.library_backup_button.Bind(wx.EVT_BUTTON, self._backup_library)
        self.library_restore_button.Bind(wx.EVT_BUTTON, self._restore_library)
        self.empty_trash_button.Bind(wx.EVT_BUTTON, self._empty_trash)
        self.close_button.Bind(wx.EVT_BUTTON, self._cancel_dialog)
        self.Bind(wx.EVT_CLOSE, self._close)
        apply_modal_ids(self, affirmative_id=wx.ID_OPEN, cancel_id=wx.ID_CANCEL)
        self._show_folder()

    def _show_folder(self) -> None:
        self.folder_text.ChangeValue(str(self._folder) if self._folder else "")
        self.search_button.Enable(self._folder is not None)
        self.list_button.Enable(self._folder is not None)

    def _choose_folder(self, _event) -> None:
        with wx.DirDialog(self, "Choose a folder containing .qscan files") as dialog:
            if show_modal_dialog(dialog, "Choose session library folder") != wx.ID_OK:
                return
            self._folder = Path(dialog.GetPath())
        if self._on_folder is not None and not self._on_folder(self._folder):
            self.status.SetLabel("The library folder could not be saved.")
            return
        self._show_folder()
        self._clear_results("Folder selected. Enter search text.")

    def _start_search(self, _event=None) -> None:
        if self._folder is None or self._search_future is not None:
            if self._folder is None:
                self.status.SetLabel("Choose a folder before searching.")
            return
        query = self.query_text.GetValue()
        self.results.DeleteAllItems()
        self._rows.clear()
        self.open_button.Disable()
        self._cancel_event = Event()
        cancel_event = self._cancel_event
        folder = self._folder
        self.status.SetLabel("Searching saved sessions in the background...")
        self.choose_button.Disable()
        self.search_button.Disable()
        self.cancel_button.Enable()
        self._search_future = self._pool.submit(
            search_sessions,
            folder,
            query,
            cancel_event=cancel_event,
            limits=self._limits,
            include_subfolders=self.subfolders.GetValue(),
        )
        self._search_future.add_done_callback(self._search_done)

    def _list_sessions(self, _event=None) -> None:
        if self._folder is None or self._search_future is not None:
            return
        self.results.DeleteAllItems()
        self._rows.clear()
        self.open_button.Disable()
        self._cancel_event = Event()
        cancel_event = self._cancel_event
        folder = self._folder
        self.status.SetLabel("Listing saved sessions in the background...")
        self.choose_button.Disable()
        self.search_button.Disable()
        self.list_button.Disable()
        self.cancel_button.Enable()
        self._search_future = self._pool.submit(
            list_sessions,
            folder,
            cancel_event=cancel_event,
            limits=self._limits,
            include_subfolders=self.subfolders.GetValue(),
        )
        self._search_future.add_done_callback(self._search_done)

    def _search_done(self, future: Future) -> None:
        if self._closing:
            return
        try:
            outcome = future.result()
            error = None
        except Exception as failure:
            outcome, error = None, failure
        wx.CallAfter(self._finish_search, outcome, error)

    def _finish_search(self, outcome: SessionSearchResult | None, error: Exception | None) -> None:
        if self._closing:
            return
        self._search_future = None
        self._cancel_event = None
        self.choose_button.Enable()
        self.search_button.Enable(self._folder is not None)
        self.list_button.Enable(self._folder is not None)
        self.cancel_button.Disable()
        if error is not None:
            self._clear_results(f"Search failed: {error}")
            return
        assert outcome is not None
        rows: list[SessionSearchHit | SessionSearchError] = [*outcome.hits, *outcome.errors]
        self._rows = rows
        for row in rows:
            index = self.results.InsertItem(self.results.GetItemCount(), row.filename)
            if isinstance(row, SessionSearchHit):
                self.results.SetItem(
                    index,
                    1,
                    str(row.page_number) if row.page_number > 0 else "Document",
                )
                self.results.SetItem(index, 2, row.excerpt)
            else:
                self.results.SetItem(index, 1, "—")
                self.results.SetItem(index, 2, f"Error: {row.message}")
        self.results.SetColumnWidth(0, wx.LIST_AUTOSIZE_USEHEADER)
        self.results.SetColumnWidth(1, wx.LIST_AUTOSIZE_USEHEADER)
        self.results.SetColumnWidth(2, wx.LIST_AUTOSIZE)
        if outcome.cancelled:
            message = f"Search cancelled. {len(outcome.hits)} result(s) found."
        else:
            message = (
                f"Search complete. {len(outcome.hits)} result(s) in "
                f"{outcome.scanned_files} session file(s); {len(outcome.errors)} error(s)."
            )
        if outcome.truncated:
            message += " A search limit was reached; narrow the search."
        self.status.SetLabel(message)
        self._selection_changed()

    def _clear_results(self, message: str) -> None:
        self.results.DeleteAllItems()
        self._rows.clear()
        self.open_button.Disable()
        self.backup_button.Disable()
        self.trash_button.Disable()
        self.status.SetLabel(message)

    def _cancel_search(self, _event) -> None:
        if self._cancel_event is not None:
            self._cancel_event.set()
            self.cancel_button.Disable()
            self.status.SetLabel("Cancelling search...")

    def _selection_changed(self, _event=None) -> None:
        selected = self.results.GetFirstSelected()
        usable = 0 <= selected < len(self._rows) and isinstance(
            self._rows[selected], SessionSearchHit
        )
        self.open_button.Enable(usable)
        self.backup_button.Enable(usable)
        self.trash_button.Enable(usable)

    def _selected_hit(self) -> SessionSearchHit | None:
        selected = self.results.GetFirstSelected()
        if 0 <= selected < len(self._rows):
            row = self._rows[selected]
            return row if isinstance(row, SessionSearchHit) else None
        return None

    def _backup_selected(self, _event=None) -> None:
        hit = self._selected_hit()
        if hit is None or self._folder is None:
            return
        try:
            target = backup_session(hit.path, self._folder)
        except (OSError, ValueError, FileNotFoundError) as error:
            self.status.SetLabel(f"Backup failed: {error}")
            return
        self.status.SetLabel(f"Backed up selected session to {target.name}.")

    def _trash_selected(self, _event=None) -> None:
        hit = self._selected_hit()
        if hit is None or self._folder is None:
            return
        answer = show_message_box(
            f"Move {hit.filename} to the local session trash?",
            "Move session to trash",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            self,
        )
        if answer != wx.YES:
            return
        try:
            trash_session(hit.path, self._folder)
        except (OSError, ValueError, FileNotFoundError) as error:
            self.status.SetLabel(f"Trash failed: {error}")
            return
        self._clear_results("Session moved to trash. It can be restored from trash.")
        self._start_search()

    def _restore_from_trash(self, _event=None) -> None:
        if self._folder is None:
            return
        location = Path(self._folder) / ".quill-trash"
        if not location.is_dir():
            self.status.SetLabel("The session trash is empty.")
            return
        choices = sorted(path.name for path in location.glob("*.qscan"))
        if not choices:
            self.status.SetLabel("The session trash is empty.")
            return
        with wx.SingleChoiceDialog(
            self,
            "Choose a session to restore.",
            "Restore session",
            choices,
        ) as dialog:
            if show_modal_dialog(dialog, "Restore session") != wx.ID_OK:
                return
            target = location / choices[dialog.GetSelection()]
        try:
            restored = restore_session(target, self._folder)
        except (OSError, ValueError, FileNotFoundError) as error:
            self.status.SetLabel(f"Restore failed: {error}")
            return
        self.status.SetLabel(f"Restored {restored.name}.")

    def _rebuild_index(self, _event=None) -> None:
        if self._folder is None or self._search_future is not None:
            return
        self.status.SetLabel("Rebuilding the saved-session search index...")
        self.index_button.Disable()
        self.choose_button.Disable()
        self.search_button.Disable()
        self.list_button.Disable()
        folder = self._folder

        def rebuild():
            index = SessionLibraryIndex(folder / "library.sqlite3")
            try:
                count = index.rebuild()
                return count, index.integrity()
            finally:
                index.close()

        self._search_future = self._pool.submit(rebuild)
        self._search_future.add_done_callback(self._index_done)

    def _index_done(self, future: Future) -> None:
        try:
            count, integrity = future.result()
            message = f"Indexed {count} session file(s)."
            if any(integrity[key] for key in ("missing", "stale", "orphaned")):
                message += " The index still reports entries that need review."
            else:
                message += " Index and library files agree."
        except Exception as error:
            message = f"Index rebuild failed: {error}"
        wx.CallAfter(self._finish_index, message)

    def _finish_index(self, message: str) -> None:
        self._search_future = None
        self.index_button.Enable()
        self.choose_button.Enable()
        self.search_button.Enable(self._folder is not None)
        self.list_button.Enable(self._folder is not None)
        self.status.SetLabel(message)

    def _backup_library(self, _event=None) -> None:
        if self._folder is None:
            self.status.SetLabel("Choose a library folder before backing it up.")
            return
        with wx.FileDialog(
            self,
            "Save QUILL Scan library backup",
            defaultFile="QUILL Scan library-backup.zip",
            wildcard="Library backup (*.zip)|*.zip",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            if show_modal_dialog(dialog, "Save library backup") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        try:
            count = backup_library(self._folder, target, overwrite=True)  # the Save dialog asked
        except (OSError, ValueError, FileExistsError) as error:
            self.status.SetLabel(f"Library backup failed: {error}")
            return
        self.status.SetLabel(f"Backed up {count} session file(s) to {target.name}.")

    def _restore_library(self, _event=None) -> None:
        if self._folder is None:
            self.status.SetLabel("Choose a library folder before restoring.")
            return
        with wx.FileDialog(
            self,
            "Restore QUILL Scan library backup",
            wildcard="Library backup (*.zip)|*.zip",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dialog:
            if show_modal_dialog(dialog, "Restore library backup") != wx.ID_OK:
                return
            source = Path(dialog.GetPath())
        try:
            restored, skipped = restore_library(source, self._folder)
        except (OSError, ValueError, FileNotFoundError, zipfile.BadZipFile) as error:
            self.status.SetLabel(f"Library restore failed: {error}")
            return
        self.status.SetLabel(
            f"Restored {restored} session file(s); {skipped} existing or invalid file(s) skipped."
        )

    def _empty_trash(self, _event=None) -> None:
        if self._folder is None:
            return
        items = trashed_sessions(self._folder)
        if not items:
            self.status.SetLabel("The session trash is empty.")
            return
        answer = show_message_box(
            f"Permanently delete {len(items)} session file(s) from the library trash? "
            "This cannot be undone.",
            "Empty session trash",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
            self,
        )
        if answer != wx.YES:
            return
        try:
            removed = empty_trash(self._folder)
        except OSError as error:
            self.status.SetLabel(f"Could not empty trash: {error}")
            return
        self.status.SetLabel(f"Permanently removed {removed} session file(s) from trash.")

    def _open_selected(self, _event=None) -> None:
        selected = self.results.GetFirstSelected()
        if not 0 <= selected < len(self._rows):
            return
        row = self._rows[selected]
        if not isinstance(row, SessionSearchHit):
            return
        try:
            opened = self._on_open(row.path)
        except Exception as error:
            self.status.SetLabel(f"Could not open {row.filename}: {error}")
            return
        if opened:
            self._end_modal(wx.ID_OK)

    def _close(self, event) -> None:
        self._stop_search()
        event.Skip()

    def _cancel_dialog(self, _event=None) -> None:
        self._end_modal(wx.ID_CANCEL)

    def _end_modal(self, result: int) -> None:
        self._stop_search()
        self.EndModal(result)

    def _stop_search(self) -> None:
        self._closing = True
        if self._cancel_event is not None:
            self._cancel_event.set()
        self._pool.shutdown(wait=False, cancel_futures=True)


def open_session_library(
    host,
    folder: Path | None = None,
    on_folder: Callable[[Path], bool] | None = None,
) -> int:
    """Open the opt-in browser; bind this function to the host's command/menu."""
    dialog = SessionLibraryDialog(
        host,
        on_open=partial(open_library_session, host),
        folder=folder,
        on_folder=on_folder,
    )
    try:
        return show_modal_dialog(dialog, "Scan session library")
    finally:
        dialog._stop_search()
        dialog.Destroy()
