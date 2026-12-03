"""Quill Converter's Auphonic Production History and Auphonic Account windows.

Post-MVP (``docs/planning/QUILL-Converter-Auphonic-Integration-PRD.md``,
section 14). An empty history with a stored token performs one refresh when
opened; otherwise opening the dialog is local.

**Auphonic Production History** lists every production Quill Converter has
sent, newest first, from a file on this computer: its title, its last known
status and when it was sent, with the whole record in a read-only details box.
When the local list is empty and a token is stored, it refreshes once when
opened so an empty history does not require a separate refresh action.
**Refresh from Auphonic** reads the account's recent productions to bring the
statuses up to date (and adds ones sent from elsewhere); **Download Again**
(the default button) fetches a production's results once more, into its own
folder, never over an existing file; **Open Folder** opens where its results
went; **Remove from List** forgets it here only.
**Check Files** explicitly fetches returned filenames, formats and available
sizes for selected-file or all-file downloads, including non-audio outputs.
**Load older History** reads the next group of 100 account productions.
Closing or Stop Download cancels an active history-file download; completed
files remain and incomplete files are removed.

**Auphonic Account** says whether a token is stored (signed in) and, after
an explicit **Check Account**, who it belongs to, the credits left and the
plan. **Sign In** checks a typed token and stores it only when Auphonic
accepts it; **Sign Out** removes the stored token, after asking.

Access keys are unique within each window (GATE-14); the default button,
Close and Cancel carry none. Every control has its F1 sentence inline
(GATE-CONVERTER-HELP). Background answers arrive through the callbacks and
change only unfocused text, which is then spoken (GATE-12/13).
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

import wx

from quill.core.publish.auphonic_history import HistoryEntry
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip_size

HISTORY_TITLE = "Auphonic Production History"
ACCOUNT_TITLE = "Auphonic Account"
_EMPTY = (
    "No productions yet. Productions you send with Process with Auphonic are listed "
    "here; Refresh from Auphonic adds the ones already in your account."
)


class AuphonicHistoryDialog(wx.Dialog):
    """Past productions; :meth:`selected` is the one Download Again fetches."""

    def __init__(
        self,
        parent: Any,
        entries: list[HistoryEntry],
        *,
        refresh: Callable[[Callable[[list[HistoryEntry] | None, str], None]], None],
        open_folder: Callable[[HistoryEntry], str],
        remove: Callable[[HistoryEntry], None],
        announce: Callable[[str], None],
        report: Callable[[HistoryEntry, Callable[[str | None, str], None]], None] | None = None,
        files: Any = None,
        download: Any = None,
        page: Any = None,
        auto_refresh: bool = False,
    ) -> None:
        super().__init__(
            parent,
            title=HISTORY_TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.auphonic_history",
        )
        self._entries = list(entries)
        self._refresh = refresh
        self._open_folder = open_folder
        self._remove = remove
        self._announce = announce
        self._report = report
        self._report_generation = 0
        self._report_closed = False
        self._refreshing = False
        self._files_request = files
        self._download_request = download
        self._page_request = page
        self._file_status = None
        self._files_generation = 0
        self._page_generation = 0
        self._next_offset = 0
        self._has_older = False
        self._downloading = False
        self._download_cancel = threading.Event()
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Productions, newest first:"), 0, wx.ALL, 8)
        self._list = wx.ListBox(self, size=dip_size(self, 600, 160))
        set_accessible_name(self._list, "Productions")
        self._list.SetHelpText(
            "Every production Quill Converter sent to Auphonic, newest first: its "
            "title, its last known status and when it was sent. The list is kept on "
            "this computer; nothing contacted Auphonic to show it."
        )
        root.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        root.Add(wx.StaticText(self, label="D&etails:"), 0, wx.LEFT | wx.TOP, 8)
        self._details = wx.TextCtrl(
            self,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            size=dip_size(self, 600, 140),
        )
        set_accessible_name(self._details, "Details")
        self._details.SetHelpText(
            "Everything known about the highlighted production, one fact a line: its "
            "status, the files sent, the preset, the results folder, each file saved, "
            "the last outcome and its Auphonic id. Production Report adds the latest "
            "available measurements here. Read-only."
        )
        root.Add(self._details, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        root.Add(wx.StaticText(self, label="Returned &Files:"), 0, wx.LEFT | wx.TOP, 8)
        self._files_list = wx.ListBox(self, size=dip_size(self, 600, 90))
        set_accessible_name(self._files_list, "Returned files")
        self._files_list.SetHelpText(
            "Check Files asks for the selected production's actual output files. "
            "Use arrows to pick one, then Enter or Download Selected File. "
            "Download All Files saves every listed output, including non-audio files. "
            "Nothing is fetched just by selecting a production."
        )
        root.Add(self._files_list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._files_btn = wx.Button(self, label="&Check Files")
        self._files_btn.SetHelpText(
            "Explicitly asks Auphonic for this production's output filenames, formats "
            "and sizes. Does not upload, start a production or use credits."
        )
        self._selected_btn = wx.Button(self, label="Download &Selected File")
        self._selected_btn.SetHelpText(
            "Downloads only the highlighted returned file into the production's results "
            "folder. Existing files are kept; a numbered filename is used instead."
        )
        self._all_btn = wx.Button(self, label="Download &All Files")
        self._all_btn.SetHelpText(
            "Downloads every listed file from this production into its results folder. "
            "Stop Download or Close cancels; completed files are kept."
        )
        self._stop_btn = wx.Button(self, label="Stop &Download")
        self._stop_btn.SetHelpText(
            "Stops the current history download at the next network block. Completed "
            "files are kept and the incomplete file is removed."
        )
        for button in (self._files_btn, self._selected_btn, self._all_btn, self._stop_btn):
            row.Add(button, 0, wx.RIGHT, 6)
        root.Add(row, 0, wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._refresh_btn = wx.Button(self, label="&Refresh from Auphonic")
        self._refresh_btn.SetHelpText(
            "Asks Auphonic for your account's recent productions and brings every "
            "status here up to date; productions sent from elsewhere are added. "
            "Nothing is uploaded and no credits are used."
        )
        self._report_btn = wx.Button(self, label="Production Repor&t")
        self._report_btn.SetHelpText(
            "Asks Auphonic for the selected production's report and shows its status, "
            "warnings, output files and available input and output measurements in Details. "
            "Nothing is uploaded."
        )
        download = wx.Button(self, wx.ID_OK, label="Download Again")
        download.SetHelpText(
            "Fetches the highlighted production's results from Auphonic again, into "
            "its results folder. A file already there is never replaced; the new one "
            "gets a number. If it is still processing, this waits for it."
        )
        self._folder_btn = wx.Button(self, label="&Open Folder")
        self._folder_btn.SetHelpText(
            "Opens the highlighted production's results folder in File Explorer."
        )
        self._remove_btn = wx.Button(self, label="Re&move from List")
        self._remove_btn.SetHelpText(
            "Forgets the highlighted production on this computer. It stays in your "
            "Auphonic account and its saved files stay where they are."
        )
        self._older_btn = wx.Button(self, label="Load older &History (100)")
        self._older_btn.SetHelpText(
            "After Refresh from Auphonic, requests the next group of up to 100 older "
            "productions. Each press makes one request; failed requests can be retried."
        )
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Closes this window; the history is kept for next time.")
        for button in (
            self._refresh_btn,
            self._report_btn,
            download,
        ):
            row.Add(button, 0, wx.RIGHT, 6)
        root.Add(row, 0, wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        for button in (self._older_btn, self._folder_btn, self._remove_btn, close):
            row.Add(button, 0, wx.RIGHT, 6)
        root.Add(row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        bind_close_button(self, close, modeless=False)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Download Again",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Close",
        )
        self.SetSizerAndFit(root)
        self._list.Bind(wx.EVT_LISTBOX, lambda _e: self._show_details())
        # Enter and a double-click both mean Download Again; Delete removes.
        self._list.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self.activate())
        self._list.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        self._refresh_btn.Bind(wx.EVT_BUTTON, lambda _e: self.refresh())
        self._report_btn.Bind(wx.EVT_BUTTON, lambda _e: self.request_report())
        self._folder_btn.Bind(wx.EVT_BUTTON, lambda _e: self.open_folder())
        self._remove_btn.Bind(wx.EVT_BUTTON, lambda _e: self.remove_selected())
        self._files_btn.Bind(wx.EVT_BUTTON, lambda _e: self.request_files())
        self._selected_btn.Bind(wx.EVT_BUTTON, lambda _e: self.download_files(False))
        self._all_btn.Bind(wx.EVT_BUTTON, lambda _e: self.download_files(True))
        self._stop_btn.Bind(wx.EVT_BUTTON, lambda _e: self.stop_download())
        self._older_btn.Bind(wx.EVT_BUTTON, lambda _e: self.load_page(self._next_offset))
        self._files_list.Bind(wx.EVT_LISTBOX, lambda _e: self._file_buttons())
        self._files_list.Bind(wx.EVT_KEY_DOWN, self._on_file_key)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self._reload()
        (self._list if self._entries else self._refresh_btn).SetFocus()
        if auto_refresh and not self._entries:
            self.refresh()

    # -- state -----------------------------------------------------------------------

    def _reload(self, keep: str = "") -> None:
        self._list.Set([entry.describe() for entry in self._entries])
        if self._entries:
            uuids = [entry.uuid for entry in self._entries]
            self._list.SetSelection(uuids.index(keep) if keep in uuids else 0)
        has = bool(self._entries)
        ok = self.FindWindow(wx.ID_OK)
        if ok is not None:
            ok.Enable(has)
        self._folder_btn.Enable(has)
        self._remove_btn.Enable(has)
        self._report_btn.Enable(has and self._report is not None)
        self._show_details()

    def _show_details(self) -> None:
        self._report_generation += 1
        self._files_generation += 1
        self._file_status = None
        self._files_list.Clear()
        self._file_buttons()
        entry = self.selected()
        self._details.SetValue(entry.details() if entry is not None else _EMPTY)

    def _file_buttons(self) -> None:
        has_files = self._file_status is not None and self._files_list.GetCount() > 0
        self._files_btn.Enable(self.selected() is not None and self._files_request is not None)
        self._selected_btn.Enable(
            has_files
            and not self._downloading
            and self._files_list.GetSelection() != wx.NOT_FOUND
            and self._download_request is not None
        )
        self._all_btn.Enable(
            has_files and not self._downloading and self._download_request is not None
        )
        self._stop_btn.Enable(self._downloading)
        self._older_btn.Enable(
            self._has_older and not self._refreshing and self._page_request is not None
        )

    def _on_file_key(self, event: Any) -> None:
        if event.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self.download_files(False)
        else:
            event.Skip()

    def request_files(self) -> None:
        from quill.core.publish.auphonic_history_download import available_files

        entry = self.selected()
        if entry is None or self._files_request is None:
            return
        self._files_generation += 1
        generation = self._files_generation
        self._file_status = None
        self._files_list.Clear()
        self._file_buttons()
        self._announce("Asking Auphonic for production files.")

        def arrived(status: Any, error: str) -> None:
            if self._report_closed or not self or generation != self._files_generation:
                return
            if status is None:
                self._announce(error or "Production files were unavailable.")
                return
            if not status.done:
                self._announce(
                    "This production is not finished. Check Files again after it finishes."
                )
                return
            outputs, skipped = available_files(status)
            self._file_status = status
            self._files_list.Set([
                f"{item['filename']} — {item.get('format') or 'format unavailable'}, "
                f"{item.get('size_string') or 'size unavailable'}"
                for item in outputs
            ])
            if outputs:
                self._files_list.SetSelection(0)
            self._file_buttons()
            words = f"{len(outputs)} downloadable production files listed."
            if skipped:
                words += f" {skipped} unavailable or unsafe file entries were omitted."
            self._announce(words)

        self._files_request(entry, arrived)

    def download_files(self, all_files: bool) -> None:
        entry = self.selected()
        if (
            self._downloading
            or entry is None
            or self._file_status is None
            or self._download_request is None
        ):
            return
        indices = (
            list(range(self._files_list.GetCount()))
            if all_files
            else [self._files_list.GetSelection()]
        )
        if not indices or wx.NOT_FOUND in indices:
            return
        self._downloading = True
        self._download_cancel = threading.Event()
        self._file_buttons()

        def progress(words: str) -> None:
            if not self._report_closed and self:
                self._announce(words)

        def arrived(result: Any) -> None:
            if self._report_closed or not self:
                return
            self._downloading = False
            self._file_buttons()
            words = f"{len(result.files)} file(s) saved in {entry.out_dir}."
            if result.cancelled:
                words += " Download stopped; incomplete files were removed."
            if result.error:
                words += f" Download failed: {result.error}"
            for current in self._entries:
                if current.uuid == entry.uuid:
                    for path in result.files:
                        if str(path) not in current.files:
                            current.files.append(str(path))
                    current.message = words
            selected = self.selected()
            if selected is not None and selected.uuid == entry.uuid:
                self._details.SetValue(selected.details())
            self._announce(words)

        self._download_request(
            entry, self._file_status, indices, self._download_cancel, progress, arrived
        )

    def stop_download(self) -> None:
        if self._downloading:
            self._download_cancel.set()
            self._announce("Stopping the history download.")

    def load_page(self, offset: int) -> None:
        if self._refreshing or self._page_request is None:
            return
        self._refreshing = True
        self._page_generation += 1
        generation = self._page_generation
        self._file_buttons()
        self._announce("Asking Auphonic for productions.")

        def arrived(entries: Any, message: str, more: bool) -> None:
            if self._report_closed or not self or generation != self._page_generation:
                return
            self._refreshing = False
            if entries is not None:
                if offset:
                    updates = {entry.uuid: entry for entry in entries}
                    entries = [updates.pop(entry.uuid, entry) for entry in self._entries] + list(
                        updates.values()
                    )
                self._next_offset = offset + 100
                self._has_older = more
            self.refreshed(
                entries,
                message + ("" if more else " No more older productions.")
                if entries is not None
                else message,
            )
            self._file_buttons()

        self._page_request(offset, arrived)

    def selected(self) -> HistoryEntry | None:
        index = self._list.GetSelection()
        if index == wx.NOT_FOUND or not 0 <= index < len(self._entries):
            return None
        return self._entries[index]

    def entries(self) -> list[HistoryEntry]:
        return list(self._entries)

    def _on_list_key(self, event: Any) -> None:
        key = event.GetKeyCode()
        if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self.activate()
            return
        if key in (wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE):
            self.remove_selected()
            return
        event.Skip()

    def activate(self) -> None:
        """Download Again for the highlighted production (Enter or a double-click)."""
        if self.selected() is not None and self.IsModal():
            self.EndModal(wx.ID_OK)

    # -- the buttons -------------------------------------------------------------------

    def request_report(self) -> None:
        """Request the selected production's report without blocking the dialog."""
        entry = self.selected()
        if entry is None or self._report is None:
            return
        self._report_generation += 1
        generation = self._report_generation
        uuid = entry.uuid
        self._announce("Asking Auphonic for the production report.")

        def arrived(text: str | None, error: str) -> None:
            if self._report_closed or not self or generation != self._report_generation:
                return
            selected = self.selected()
            if selected is None or selected.uuid != uuid:
                return
            if text is None:
                self._announce(error or "The production report was unavailable.")
                return
            self._details.SetValue(selected.details() + "\n\nAuphonic production report:\n" + text)
            self._announce("Production report ready in Details.")

        self._report(entry, arrived)

    def Destroy(self) -> bool:
        self._report_closed = True
        self._download_cancel.set()
        return super().Destroy()

    def EndModal(self, result: int) -> None:
        self._report_closed = True
        self._download_cancel.set()
        super().EndModal(result)

    def _on_close(self, event: Any) -> None:
        self._report_closed = True
        self._download_cancel.set()
        event.Skip()

    def refresh(self) -> None:
        """One explicit read of the account's productions; the host runs it off the UI thread."""
        if self._page_request is not None:
            self.load_page(0)
            return
        if self._refreshing:
            self._announce("Still asking Auphonic.")
            return
        self._refreshing = True
        self._announce("Asking Auphonic for your recent productions...")
        self._refresh(self.refreshed)

    def refreshed(self, entries: list[HistoryEntry] | None, message: str) -> None:
        """The refresh's answer, on the UI thread (also called directly by tests)."""
        if self._report_closed or not self:  # closed while Auphonic answered
            return
        self._refreshing = False
        if entries is not None:
            current = self.selected()
            self._entries = list(entries)
            self._reload(current.uuid if current is not None else "")
        self._announce(message)

    def open_folder(self) -> None:
        entry = self.selected()
        if entry is None:
            return
        problem = self._open_folder(entry)
        if problem:
            self._announce(problem)

    def remove_selected(self) -> None:
        entry = self.selected()
        if entry is None:
            return
        index = self._list.GetSelection()
        self._entries.remove(entry)
        self._remove(entry)
        self._reload()
        if self._entries:
            self._list.SetSelection(min(index, len(self._entries) - 1))
            self._show_details()
            self._list.SetFocus()
        else:
            self._refresh_btn.SetFocus()  # the disabled buttons would drop focus
        self._announce(
            f"Removed {entry.title} from the list. It is still in your Auphonic account."
        )


def ask_history(
    host: Any,
    entries: list[HistoryEntry],
    *,
    refresh: Callable[[Callable[[list[HistoryEntry] | None, str], None]], None],
    open_folder: Callable[[HistoryEntry], str],
    remove: Callable[[HistoryEntry], None],
    report: Callable[[HistoryEntry, Callable[[str | None, str], None]], None] | None = None,
    files: Any = None,
    download: Any = None,
    page: Any = None,
    auto_refresh: bool = False,
) -> HistoryEntry | None:
    """The production to download again, or ``None`` when closed."""
    launcher = wx.Window.FindFocus()
    dialog = AuphonicHistoryDialog(
        host.frame,
        entries,
        refresh=refresh,
        open_folder=open_folder,
        remove=remove,
        announce=lambda text: host._announce(text),
        report=report,
        files=files,
        download=download,
        page=page,
        auto_refresh=auto_refresh,
    )
    try:
        if (
            host._show_modal_dialog(dialog, HISTORY_TITLE) != wx.ID_OK
        ):  # dialog_button_contract: exempt
            return None
        return dialog.selected()
    finally:
        dialog.Destroy()
        if launcher:
            launcher.SetFocus()


class AuphonicAccountDialog(wx.Dialog):
    """Sign-in state, the account check, Sign In and Forget key."""

    def __init__(
        self,
        parent: Any,
        *,
        stored_token: Callable[[], str],
        check: Callable[[str, Callable[[Any, str], None]], None],
        save: Callable[[str], bool],
        forget: Callable[[], bool],
        confirm_sign_out: Callable[[], bool],
        announce: Callable[[str], None],
    ) -> None:
        super().__init__(
            parent,
            title=ACCOUNT_TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.auphonic_account",
        )
        self._stored_token = stored_token
        self._check = check
        self._save = save
        self._forget = forget
        self._confirm_sign_out = confirm_sign_out
        self._announce = announce
        # Bumped by every request and by Sign Out. An answer carrying an older
        # number is dropped, so a slow sign-in can never store its token after
        # a later Sign Out, and a slow check never lands over a newer one.
        self._generation = 0
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="Account &details:"), 0, wx.ALL, 8)
        self._details = wx.TextCtrl(
            self,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            size=dip_size(self, 520, 150),
        )
        set_accessible_name(self._details, "Account details")
        self._details.SetHelpText(
            "Whether you are signed in, and after Check Account, the account name, "
            "the credits left in hours, split into one-time and recurring credits "
            "when Auphonic says, and the plan. Read-only."
        )
        root.Add(self._details, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        self._check_btn = wx.Button(self, label="&Check Account")
        self._check_btn.SetHelpText(
            "Asks Auphonic, with the stored token, who the account is, how many "
            "credits are left and which plan it has. Nothing is uploaded."
        )
        root.Add(self._check_btn, 0, wx.ALL, 8)
        root.Add(wx.StaticText(self, label="API to&ken to sign in with:"), 0, wx.LEFT, 8)
        self._token = wx.TextCtrl(self, style=wx.TE_PASSWORD)
        set_accessible_name(self._token, "API token to sign in with")
        self._token.SetHelpText(
            "Your Auphonic API token, from the account settings page on auphonic.com. "
            "Sign In checks it with Auphonic before storing it in Windows Credential "
            "Manager, where the Audio Studio and QUILL find it too."
        )
        root.Add(self._token, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._sign_in = wx.Button(self, label="&Sign In")
        self._sign_in.SetHelpText(
            "Checks the token you typed with Auphonic and, only if Auphonic accepts "
            "it, stores it on this computer in place of any token stored before."
        )
        self._sign_out = wx.Button(self, label="&Forget key")
        self._sign_out.SetHelpText(
            "Removes the stored Auphonic API token from this computer, after asking. "
            "The Audio Studio uses the same token, so it is signed out too. Your "
            "Auphonic account and its productions are not touched."
        )
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Closes this window.")
        for button in (self._sign_in, self._sign_out, close):
            row.Add(button, 0, wx.RIGHT, 6)
        root.Add(row, 0, wx.ALL, 8)
        bind_close_button(self, close, modeless=False)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.SetSizerAndFit(root)
        self._check_btn.Bind(wx.EVT_BUTTON, lambda _e: self.check_account())
        self._sign_in.Bind(wx.EVT_BUTTON, lambda _e: self.sign_in())
        self._sign_out.Bind(wx.EVT_BUTTON, lambda _e: self.sign_out())
        self._details.SetValue(self._state() + "\nNot checked yet.")
        (self._check_btn if self._stored_token() else self._token).SetFocus()

    def _state(self) -> str:
        if self._stored_token():
            return "Signed in: an Auphonic token is stored on this computer."
        return "Not signed in: no Auphonic token is stored on this computer."

    def _show(self, text: str, *, speak: str = "") -> None:
        self._details.SetValue(text)
        self._announce(speak or text.splitlines()[0])

    def check_account(self) -> None:
        token = self._stored_token()
        if not token:
            self._show(
                self._state() + "\nType your API token and choose Sign In first.",
                speak="Not signed in. Type your API token and choose Sign In first.",
            )
            self._token.SetFocus()
            return
        self._ask(token, store=False)

    def sign_in(self) -> None:
        token = self._token.GetValue().strip()
        if not token:
            self._show(self._state() + "\nType or paste your Auphonic API token first.",
                       speak="Type or paste your Auphonic API token first.")  # fmt: skip
            self._token.SetFocus()
            return
        self._ask(token, store=True)

    def _ask(self, token: str, *, store: bool) -> None:
        # Not disabled while it works: disabling the focused button would drop
        # focus out of the window for a screen-reader user. Pressing again
        # simply asks again; only the newest answer is used.
        self._generation += 1
        generation = self._generation
        self._announce("Asking Auphonic...")
        self._check(
            token,
            lambda info, error: self.answered(info, error, token, store, generation=generation),
        )

    def answered(
        self,
        info: Any,
        error: str,
        token: str = "",
        store: bool = False,
        *,
        generation: int | None = None,
    ) -> None:
        """Auphonic's answer, on the UI thread (also called directly by tests).

        *generation* is the request's number; an answer to anything but the
        newest request is dropped. ``None`` (a direct call) counts as the newest.
        """
        if not self:  # the window closed while Auphonic answered
            return
        if generation is not None and generation != self._generation:
            return  # a newer request, or a Sign Out, came after this one
        if error or info is None:
            what = "Sign-in failed; nothing was stored" if store else "The account check failed"
            self._show(f"{what}: {error or 'no answer'}\n{self._state()}")
            return
        lines = info.lines()
        if store:
            if not self._save(token):
                self._show(
                    "Auphonic accepted the token, but it could not be stored on this "
                    "computer, so you are not signed in. Try Sign In again; if it keeps "
                    "failing, Windows Credential Manager may be unavailable.\n" + self._state(),
                    speak="The token could not be stored. You are not signed in.",
                )
                return
            self._token.SetValue("")
            heading = "Signed in. The token is stored on this computer."
        else:
            heading = self._state()
        self._show("\n".join([heading, *lines]), speak=f"{heading} {lines[0]}. {lines[-1]}")

    def sign_out(self) -> None:
        if not self._stored_token():
            self._show(self._state(), speak="Not signed in; there is no token to remove.")
            return
        if not self._confirm_sign_out():
            return
        self._generation += 1  # an answer still on its way must not sign back in
        if not self._forget():
            self._show(
                "The token could not be removed from this computer, so you are still "
                "signed in. Try Sign Out again, or remove the quill:publish:auphonic "
                "entry in Windows Credential Manager.\n" + self._state(),
                speak="The token could not be removed. You are still signed in.",
            )
            return
        self._show(
            "Signed out. The Auphonic token was removed from this computer; the Audio "
            "Studio is signed out too. Your Auphonic account is not touched.\n" + self._state()
        )
        self._token.SetFocus()


def show_account(
    host: Any,
    *,
    stored_token: Callable[[], str],
    check: Callable[[str, Callable[[Any, str], None]], None],
    save: Callable[[str], bool],
    forget: Callable[[], bool],
) -> None:
    """Show the account window until it is closed."""

    def confirm() -> bool:
        answer = host._show_message_box(
            "Remove the stored Auphonic token from this computer? The Audio Studio "
            "uses the same token. You can sign in again with the token from your "
            "Auphonic account settings.",
            ACCOUNT_TITLE,
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        return answer == wx.YES

    dialog = AuphonicAccountDialog(
        host.frame,
        stored_token=stored_token,
        check=check,
        save=save,
        forget=forget,
        confirm_sign_out=confirm,
        announce=lambda text: host._announce(text),
    )
    try:
        host._show_modal_dialog(dialog, ACCOUNT_TITLE)  # dialog_button_contract: exempt
    finally:
        dialog.Destroy()
