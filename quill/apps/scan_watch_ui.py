"""Source-preserving watch-folder UI for Scan.

Integrators: call ``initialize_scan_watch(data_dir, parent, delivery_callback)``
on the GUI thread, bind ``open_scan_watch_dialog`` to a command, and call
``close_scan_watch`` when the parent closes. The optional callback receives one
ready StagedScan on the GUI thread after the modal dialog has closed. It must
start asynchronous work and return promptly. The data directory must persist
and must not be inside any watched folder. Automatic separate-document delivery
is opt-in; current-session delivery remains durable and requires a session save.
"""

from __future__ import annotations

import logging
import queue
import threading
from pathlib import Path

import wx

from quill.io.scanning.watch_delivery import deliver_separate_document
from quill.io.scanning.watched_folders import (
    CURRENT_SESSION,
    MANUAL_DELIVERY_PAUSED,
    SEPARATE_DOCUMENT,
    WatchedFolders,
)
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog

_log = logging.getLogger(__name__)
_MODE_LABELS = {
    CURRENT_SESSION: "Current session",
    SEPARATE_DOCUMENT: "Separate document",
}


def _snapshot(backend):
    """Read on the worker; never drain events or change delivery state."""
    profiles = backend.profiles()
    manager = backend.manager
    active = manager.active_profile_ids()
    rows = []
    for profile in profiles:
        error = manager.last_error(profile.profile_id)
        if not Path(profile.folder_path).is_dir():
            state = "folder unavailable"
        elif error:
            state = f"watch error: {error}"
        elif profile.profile_id in active:
            state = "watching"
        elif not profile.enabled:
            state = "disabled"
        else:
            state = "not watching"
        auto_output = profile.action_options.get("auto_output")
        auto_current = profile.action_options.get("auto_current") is True
        mode = (
            f"Automatic separate documents to {auto_output}"
            if auto_output
            else "Automatic current-session staging; save acknowledges items"
            if auto_current
            else (
                _MODE_LABELS.get(profile.action_options.get("mode"), "Unknown destination")
                + " (manual delivery)"
            )
        )
        existing = "existing and new" if profile.process_existing else "new only"
        subfolders = "including subfolders" if profile.include_subfolders else "this folder only"
        rows.append(f"{profile.folder_path} — {state}; {existing}; {subfolders}; {mode}")
    items = backend.items()
    return {
        "profiles": rows,
        "profile_ids": [profile.profile_id for profile in profiles],
        "items": items,
        "running": manager.is_running,
        "paused": backend.is_paused,
        "backend_error": backend.last_error,
    }


def _item_label(item):
    mode = _MODE_LABELS.get(item.mode, "Unknown destination")
    if item.mode == CURRENT_SESSION:
        mode += " (manual delivery)"
    message = f"; details: {item.message}" if item.message else ""
    staged = f"; staged copy: {item.staged_path}" if item.staged_path else ""
    return (
        f"{item.state}; source: {item.source_path}; {mode}; "
        f"attempts: {item.attempts}{message}{staged}"
    )


class _WatchWorker:
    """Serialize backend calls off the GUI thread, including potentially slow close."""

    def __init__(self, data_dir, callback, factory=WatchedFolders):
        self.data_dir = Path(data_dir)
        self.callback = callback
        self.factory = factory
        self.commands = queue.Queue()
        self.closed = threading.Event()
        self._auto_error_reported = False
        self._auto_blocked = set()
        self.thread = threading.Thread(target=self._run, name="scan-watch-ui", daemon=True)
        self.thread.start()
        self.submit("start")

    def submit(self, command, *args):
        if not self.closed.is_set():
            self.commands.put((command, args))

    def close(self):
        if not self.closed.is_set():
            self.closed.set()
            self.commands.put(("close", ()))

    def _deliver(self, result):
        if not self.closed.is_set():
            self.callback(result)

    def _run(self):
        backend = None
        while True:
            try:
                command, args = self.commands.get(timeout=1)
            except queue.Empty:
                command, args = None, ()
            if command is None:
                if backend is not None and not self.closed.is_set():
                    self._automatic_delivery(backend)
                continue
            if command == "close":
                if backend is not None:
                    try:
                        backend.close()
                    except Exception:
                        # GUI may already be gone. Log instead of calling wx.
                        _log.exception("Could not close Scan watch")
                return
            if self.closed.is_set():
                continue
            error = ""
            note = ""
            delivery_item = None
            try:
                if command == "start":
                    if backend is None:
                        backend = self.factory(self.data_dir)
                    if self.closed.is_set():
                        continue
                    backend.start()
                    note = (
                        "Watching is paused. Choose Resume watching to continue."
                        if backend.is_paused
                        else "Watcher started. Refresh to see changes."
                    )
                elif command == "resume":
                    if backend is None:
                        backend = self.factory(self.data_dir)
                    if self.closed.is_set():
                        continue
                    backend.resume()
                    note = "Watching resumed. Refresh to see changes."
                elif backend is None:
                    raise RuntimeError(
                        "Watcher is not initialized. Choose Resume watching to retry."
                    )
                elif command == "stop":
                    backend.stop()
                    note = (
                        "Stopped temporarily. Scan will try to start watching again next launch. "
                        "Ready items remain in the queue."
                    )
                elif command == "pause":
                    try:
                        backend.pause()
                    except Exception as exc:
                        raise RuntimeError(
                            "Could not confirm a persistent pause. Watching may resume after "
                            f"restart; check status and try again. {exc}"
                        ) from exc
                    note = "Watching paused until you resume it. Queued items remain."
                elif command == "remove":
                    was_running = backend.manager.is_running
                    if was_running:
                        backend.stop()
                    remove_error = None
                    try:
                        if not backend.remove_folder(args[0]):
                            raise ValueError("This folder is no longer present; refresh the list.")
                    except Exception as exc:
                        remove_error = exc
                    restart_error = None
                    if was_running and not self.closed.is_set():
                        try:
                            backend.start()
                        except Exception as exc:
                            restart_error = exc
                    if remove_error or restart_error:
                        parts = []
                        if remove_error:
                            parts.append(f"Folder removal could not be completed: {remove_error}")
                        if restart_error:
                            parts.append(f"Watching could not restart: {restart_error}")
                        raise RuntimeError(" ".join(parts))
                    note = "Folder removed. Source files and queued copies are preserved."
                elif command == "add":
                    was_running = backend.manager.is_running
                    if was_running:
                        backend.stop()
                    if self.closed.is_set():
                        continue
                    add_error = None
                    try:
                        backend.add_folder(*args[:1], **args[1])
                    except Exception as exc:
                        add_error = exc
                    restart_error = None
                    if was_running and not self.closed.is_set():
                        try:
                            backend.start()
                        except Exception as exc:
                            restart_error = exc
                    if add_error or restart_error:
                        parts = []
                        if add_error:
                            parts.append(f"Folder not added: {add_error}")
                        if restart_error:
                            parts.append(f"Watching could not restart: {restart_error}")
                            if not add_error:
                                parts.append("The folder was saved.")
                        raise RuntimeError(" ".join(parts))
                    note = "Folder saved. Source files are left in place."
                    if not was_running:
                        note += " Watching is stopped; choose Resume watching."
                elif command == "retry":
                    if not backend.retry(args[0]):
                        raise ValueError("This item is no longer failed; refresh the list.")
                    note = "Staging retry queued; refresh to see its status."
                elif command == "retry_delivery":
                    if not backend.retry_delivery(args[0]):
                        raise ValueError("This item has no failed automatic delivery; refresh.")
                    note = "Automatic delivery will be tried again while watching is active."
                elif command == "acknowledge":
                    if not backend.acknowledge(args[0]):
                        raise ValueError(
                            "Saved document could not be marked complete; review the queue "
                            "before importing it again."
                        )
                    note = "Saved item marked complete in the queue."
                elif command == "remove_saved_copy":
                    if not backend.remove_saved_copy(args[0]):
                        raise ValueError("No saved staged copy is available; refresh the queue.")
                    note = "Saved staged copy removed. The source and queue record remain."
                elif command == "prepare_delivery":
                    delivery_item = next(
                        (item for item in backend.items("ready") if item.item_id == args[0]), None
                    )
                    if delivery_item is None:
                        raise ValueError("This item is no longer ready; refresh the list.")
                    if delivery_item.staged_path is None or not delivery_item.staged_path.is_file():
                        delivery_item = None
                        raise OSError("The staged copy is unavailable; delivery was not requested.")
                    if any(
                        profile.profile_id == delivery_item.profile_id
                        and (
                            profile.action_options.get("auto_output")
                            or profile.action_options.get("auto_current") is True
                        )
                        for profile in backend.profiles()
                    ):
                        if not backend.report_import_failure(
                            delivery_item.item_id, MANUAL_DELIVERY_PAUSED
                        ):
                            delivery_item = None
                            raise OSError("Could not pause automatic delivery for this item.")
                elif command != "refresh":
                    raise ValueError(f"Unknown watch command: {command}")
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
            snapshot = None
            if backend is not None and not self.closed.is_set():
                try:
                    snapshot = _snapshot(backend)
                except Exception as exc:
                    error = (error + " " if error else "") + f"Could not read watch status: {exc}"
            result = {
                "command": command,
                "snapshot": snapshot,
                "error": error,
                "note": note,
                "delivery_item": delivery_item,
                "delivery_token": args[1] if command == "prepare_delivery" else None,
            }
            if not self.closed.is_set():
                wx.CallAfter(self._deliver, result)

    def _automatic_delivery(self, backend):
        try:
            if not backend.manager.is_running or backend.is_paused:
                return
            profiles = {
                profile.profile_id: profile
                for profile in backend.profiles()
                if profile.enabled
                and (
                    profile.action_options.get("auto_output")
                    or profile.action_options.get("auto_current") is True
                )
            }
            if not profiles:
                self._auto_error_reported = False
                return
            item = next(
                (
                    item
                    for item in backend.items("ready")
                    if item.profile_id in profiles
                    and (
                        (
                            item.mode == SEPARATE_DOCUMENT
                            and profiles[item.profile_id].action_options.get("auto_output")
                        )
                        or (
                            item.mode == CURRENT_SESSION
                            and profiles[item.profile_id].action_options.get("auto_current") is True
                        )
                    )
                    and not item.message
                    and item.item_id not in self._auto_blocked
                ),
                None,
            )
            if item is None:
                self._auto_error_reported = False
                return
            if item.mode == CURRENT_SESSION:
                self._auto_blocked.add(item.item_id)
                if not self.closed.is_set():
                    result = {
                        "command": "automatic_delivery",
                        "snapshot": _snapshot(backend),
                        "error": "",
                        "note": "Automatically adding a watched file to the current session.",
                        "delivery_item": item,
                        "delivery_token": None,
                    }
                    wx.CallAfter(self._deliver, result)
                return
            try:
                output = backend.automatic_output(profiles[item.profile_id])
                document = deliver_separate_document(item, output)
                if not backend.acknowledge(item.item_id):
                    raise OSError("The saved document could not be marked complete")
            except Exception as error:
                message = f"Automatic delivery failed: {error}"
                _log.warning("%s; source: %s", message, item.source_path, exc_info=True)
                try:
                    recorded = backend.report_import_failure(item.item_id, message)
                except Exception as recording_error:
                    self._auto_blocked.add(item.item_id)
                    raise OSError(
                        f"{message}; could not record the failure. "
                        f"Review this item before restarting Scan: {recording_error}"
                    ) from recording_error
                if not recorded:
                    self._auto_blocked.add(item.item_id)
                    raise OSError(f"{message}; could not record the failure") from error
                note, problem = "", f"{message}\nSource: {item.source_path}"
            else:
                note, problem = f"Automatically saved {document}.", ""
            self._auto_error_reported = False
            snapshot = _snapshot(backend)
            result = {
                "command": "automatic_delivery",
                "snapshot": snapshot,
                "error": problem,
                "note": note,
                "delivery_item": None,
                "delivery_token": None,
            }
            if not self.closed.is_set():
                wx.CallAfter(self._deliver, result)
        except Exception as error:
            _log.exception("Automatic delivery status unavailable")
            if not self._auto_error_reported and not self.closed.is_set():
                self._auto_error_reported = True
                result = {
                    "command": "automatic_delivery",
                    "snapshot": None,
                    "error": f"Automatic delivery status unavailable: {error}",
                    "note": "",
                    "delivery_item": None,
                    "delivery_token": None,
                }
                wx.CallAfter(self._deliver, result)


class _AddFolderDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(
            parent, title="Add watch folder", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Folder path:"), 0, wx.ALL, 8)
        self.folder = wx.TextCtrl(self)
        self.folder.SetHelpText(
            "The folder Scan watches for new pictures and PDFs, typed as a full path, such "
            "as a synced phone camera folder. Browse for folder fills it in."
        )
        root.Add(self.folder, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        browse = wx.Button(self, label="&Browse for folder...")
        browse.SetHelpText("Choose the folder to watch instead of typing its path.")
        root.Add(browse, 0, wx.ALL, 8)
        browse.Bind(wx.EVT_BUTTON, self._browse)
        root.Add(wx.StaticText(self, label="Files to sta&ge:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.existing = wx.Choice(
            self, choices=["New or changed files only", "Existing and new files"]
        )
        self.existing.SetSelection(0)
        self.existing.SetHelpText(
            "New or changed files only ignores what is already in the folder. Existing and "
            "new files also stages everything there now."
        )
        root.Add(self.existing, 0, wx.EXPAND | wx.ALL, 8)
        self.subfolders = wx.CheckBox(self, label="Include &subfolders")
        self.subfolders.SetHelpText(
            "Check this to watch the folders inside the folder too. Unchecked, only files "
            "directly in it are staged."
        )
        root.Add(self.subfolders, 0, wx.ALL, 8)
        root.Add(
            wx.StaticText(self, label="&Destination:"),
            0,
            wx.LEFT | wx.RIGHT,
            8,
        )
        self.destination = wx.Choice(
            self, choices=[_MODE_LABELS[CURRENT_SESSION], _MODE_LABELS[SEPARATE_DOCUMENT]]
        )
        self.destination.SetSelection(0)
        self.destination.SetHelpText(
            "Where staged pages go: into the session open in Scan now, or into a separate "
            "document of their own."
        )
        root.Add(self.destination, 0, wx.EXPAND | wx.ALL, 8)
        self.automatic = wx.CheckBox(self, label="Automatically deliver while Scan is open")
        self.automatic.SetHelpText(
            "For Current session, pages are staged into this session but still require a "
            "session save. For Separate document, choose an output folder. "
            "Pages are not read automatically; originals remain."
        )
        root.Add(self.automatic, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        root.Add(
            wx.StaticText(self, label="Automatic out&put folder:"),
            0,
            wx.LEFT | wx.RIGHT | wx.TOP,
            8,
        )
        self.output = wx.TextCtrl(self)
        self.output.SetHelpText(
            "The folder automatic delivery saves separate documents in. It is available "
            "only when Destination is Separate document and automatic delivery is checked."
        )
        root.Add(self.output, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        self.output_browse = wx.Button(self, label="Browse for &output folder...")
        self.output_browse.SetHelpText("Choose the automatic output folder instead of typing it.")
        root.Add(self.output_browse, 0, wx.ALL, 8)
        self.output_browse.Bind(wx.EVT_BUTTON, self._browse_output)
        self.destination.Bind(wx.EVT_CHOICE, self._automatic_changed)
        self.automatic.Bind(wx.EVT_CHECKBOX, self._automatic_changed)
        self._automatic_changed(None)
        explanation = wx.StaticText(
            self,
            label="Manual delivery is the default. Automatic delivery saves without "
            "reading; it stops after the current file when watching is paused. "
            "Source files stay in place.",
        )
        explanation.Wrap(self.FromDIP(550))
        root.Add(explanation, 0, wx.ALL, 8)
        root.Add(self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizerAndFit(root)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.folder.SetFocus()
        self.CentreOnParent()

    def _browse(self, _event):
        with wx.DirDialog(
            self,
            "Choose a local or synced folder",
            style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
        ) as dlg:
            if show_modal_dialog(dlg, "Choose watch folder") == wx.ID_OK:
                self.folder.SetValue(dlg.GetPath())
                self.folder.SetFocus()

    def _browse_output(self, _event):
        with wx.DirDialog(
            self,
            "Choose where automatic separate documents will be saved",
            style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
        ) as dlg:
            if show_modal_dialog(dlg, "Choose automatic output folder") == wx.ID_OK:
                self.output.SetValue(dlg.GetPath())
                self.output.SetFocus()

    def _automatic_changed(self, _event):
        enabled = self.automatic.GetValue() and self.destination.GetSelection() == 1
        self.output.Enable(enabled)
        self.output_browse.Enable(enabled)

    def values(self):
        options = {
            "mode": (CURRENT_SESSION, SEPARATE_DOCUMENT)[self.destination.GetSelection()],
            "process_existing": self.existing.GetSelection() == 1,
            "include_subfolders": self.subfolders.GetValue(),
        }
        if self.automatic.GetValue():
            if options["mode"] == SEPARATE_DOCUMENT:
                options["auto_output"] = Path(self.output.GetValue().strip())
            else:
                options["auto_current"] = True
        return self.folder.GetValue().strip(), options


class ScanWatchDialog(wx.Dialog):
    """Manual-refresh management view. Opening it does not consume queue events."""

    def __init__(self, parent, worker, snapshot=None, error="", delivery_available=False):
        super().__init__(
            parent,
            title="Scan watch folders — staging preview",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.worker = worker
        self._items = []
        self._profile_ids = []
        self.delivery_available = delivery_available
        self.delivery_token = None
        self.delivery_item = None
        root = wx.BoxSizer(wx.VERTICAL)
        explanation = wx.StaticText(
            self,
            label="Preview: manual delivery is the default. Opt-in automatic delivery "
            "saves separate documents. Sources are preserved; pages are not read automatically.",
        )
        explanation.Wrap(self.FromDIP(620))
        root.Add(explanation, 0, wx.EXPAND | wx.ALL, 8)
        root.Add(wx.StaticText(self, label="Watch &folders:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.profiles = wx.ListBox(self, size=self.FromDIP((620, 110)))
        self.profiles.SetHelpText(
            "The folders Scan watches while it is open. Remove selected folder stops "
            "watching the one chosen here."
        )
        root.Add(self.profiles, 1, wx.EXPAND | wx.ALL, 8)
        root.Add(
            wx.StaticText(self, label="&Queue status and source paths:"),
            0,
            wx.LEFT | wx.RIGHT,
            8,
        )
        self.items = wx.ListBox(self, size=self.FromDIP((620, 150)))
        self.items.SetHelpText(
            "Every file the watch has found, with its status, such as ready, saved or "
            "failed. The details of the selected one appear below."
        )
        root.Add(self.items, 1, wx.EXPAND | wx.ALL, 8)
        root.Add(
            wx.StaticText(self, label="Selected queue item de&tails:"),
            0,
            wx.LEFT | wx.RIGHT,
            8,
        )
        self.details = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY, size=self.FromDIP((620, 90))
        )
        self.details.SetHelpText(
            "Everything known about the selected queue item: its source file, its staged "
            "copy and what went wrong, if anything did."
        )
        root.Add(self.details, 0, wx.EXPAND | wx.ALL, 8)
        self.items.Bind(wx.EVT_LISTBOX, self._select_item)
        self.status = wx.StaticText(self, label="Loading watch status. Use Refresh to update.")
        root.Add(self.status, 0, wx.EXPAND | wx.ALL, 8)
        actions = wx.BoxSizer(wx.HORIZONTAL)
        for label, handler, help_text in (
            ("&Add folder...", self._add, "Choose a new folder for Scan to watch."),
            (
                "Re&move selected folder",
                self._remove,
                "Stop watching the folder selected in Watch folders. Its files stay where "
                "they are.",
            ),
            (
                "&Retry failed staging",
                self._retry,
                "Try again to stage the queue items whose staging failed. Their source "
                "files are never changed.",
            ),
            ("&Refresh", self._refresh, "Read the watch folders and queue again."),
        ):
            button = wx.Button(self, label=label)
            button.SetHelpText(help_text)
            button.Bind(wx.EVT_BUTTON, handler)
            actions.Add(button, 0, wx.RIGHT, 6)
        root.Add(actions, 0, wx.ALL, 8)
        watch_actions = wx.BoxSizer(wx.HORIZONTAL)
        for label, handler, help_text in (
            (
                "&Resume watching",
                self._start,
                "Start watching the folders again after a pause.",
            ),
            (
                "&Pause watching",
                self._stop,
                "Stop watching until you resume. The pause is kept when Scan restarts.",
            ),
        ):
            button = wx.Button(self, label=label)
            button.SetHelpText(help_text)
            button.Bind(wx.EVT_BUTTON, handler)
            watch_actions.Add(button, 0, wx.RIGHT, 6)
        self.deliver = wx.Button(self, label="Request &delivery")
        self.deliver.SetHelpText(
            "Pass the selected ready item to the parent after this dialog closes. "
            "This does not mark it saved or imported."
        )
        self.deliver.Bind(wx.EVT_BUTTON, self._request_delivery)
        watch_actions.Add(self.deliver, 0, wx.RIGHT, 6)
        root.Add(watch_actions, 0, wx.ALL, 8)
        self.remove_copy = wx.Button(self, label="Remove saved staged &copy...")
        self.remove_copy.SetHelpText(
            "Permanently remove only the private staged copy for a saved queue item. "
            "The original source and saved document remain."
        )
        self.remove_copy.Bind(wx.EVT_BUTTON, self._remove_saved_copy)
        root.Add(self.remove_copy, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        self.retry_auto = wx.Button(self, label="Retry automatic de&livery")
        self.retry_auto.SetHelpText(
            "Try again to save the queue items whose automatic delivery failed. Pages "
            "are still not read automatically."
        )
        self.retry_auto.Bind(wx.EVT_BUTTON, self._retry_delivery)
        root.Add(self.retry_auto, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        root.Add(
            wx.StaticText(
                self, label="Pause persists across launches. Scan watches only while it is open."
            ),
            0,
            wx.LEFT | wx.RIGHT | wx.BOTTOM,
            8,
        )
        if not delivery_available:
            root.Add(
                wx.StaticText(self, label="Delivery request unavailable: no parent handler."),
                0,
                wx.LEFT | wx.RIGHT | wx.BOTTOM,
                8,
            )
        root.Add(self.CreateStdDialogButtonSizer(wx.CLOSE), 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizerAndFit(root)
        # Escape and the Close button both end the window (wx.Dialog only
        # answers ID_CANCEL by itself).
        apply_modal_ids(self, cancel_id=wx.ID_CLOSE)
        self.SetMinSize(self.GetSize())
        self.CentreOnParent()
        self.update_view(snapshot, error, "")
        self.profiles.SetFocus()
        self.worker.submit("refresh")

    def update_view(self, snapshot, error, note):
        if snapshot is not None:
            selected_profile = self.profiles.GetSelection()
            selected_profile_id = (
                self._profile_ids[selected_profile]
                if 0 <= selected_profile < len(self._profile_ids)
                else None
            )
            self._profile_ids = snapshot.get("profile_ids", [])
            self.profiles.Set(snapshot["profiles"])
            if selected_profile_id in self._profile_ids:
                self.profiles.SetSelection(self._profile_ids.index(selected_profile_id))
            selected = self.items.GetSelection()
            selected_id = (
                self._items[selected].item_id if 0 <= selected < len(self._items) else None
            )
            self._items = snapshot["items"]
            self.items.Set([_item_label(item) for item in self._items])
            for index, item in enumerate(self._items):
                if item.item_id == selected_id:
                    self.items.SetSelection(index)
                    break
            self._select_item(None)
            state = (
                "Paused"
                if snapshot.get("paused")
                else "Watching"
                if snapshot["running"]
                else "Not watching"
            )
            backend_error = snapshot["backend_error"]
            if backend_error:
                state += f"; staging error: {backend_error}"
        else:
            state = "Watch status unavailable"
        self.status.SetLabel(error or note or state + ". Select Refresh for current status.")
        self.Layout()

    def _select_item(self, _event):
        index = self.items.GetSelection()
        self.details.ChangeValue(
            _item_label(self._items[index]) if 0 <= index < len(self._items) else ""
        )
        self.deliver.Enable(
            self.delivery_available
            and self.delivery_token is None
            and 0 <= index < len(self._items)
            and self._items[index].state == "ready"
        )
        self.remove_copy.Enable(
            0 <= index < len(self._items)
            and self._items[index].state == "acknowledged"
            and self._items[index].staged_path is not None
        )
        self.retry_auto.Enable(
            0 <= index < len(self._items)
            and self._items[index].state == "ready"
            and (
                self._items[index].message.startswith("Automatic delivery failed:")
                or self._items[index].message == MANUAL_DELIVERY_PAUSED
            )
        )

    def _add(self, _event):
        with _AddFolderDialog(self) as dlg:
            if show_modal_dialog(dlg, "Add watch folder") == wx.ID_OK:
                path, options = dlg.values()
                if not path:
                    show_message_box(
                        "Enter or browse for a folder.",
                        "Folder required",
                        wx.OK | wx.ICON_ERROR,
                        self,
                    )
                    return
                if (
                    dlg.automatic.GetValue()
                    and options["mode"] == SEPARATE_DOCUMENT
                    and not dlg.output.GetValue().strip()
                ):
                    show_message_box(
                        "For automatic separate documents, choose an output folder.",
                        "Automatic delivery",
                        wx.OK | wx.ICON_ERROR,
                        self,
                    )
                    return
                self.status.SetLabel("Saving folder; watching may pause while it is added.")
                self.worker.submit("add", Path(path), options)

    def _retry(self, _event):
        index = self.items.GetSelection()
        if not 0 <= index < len(self._items) or self._items[index].state != "failed":
            show_message_box(
                "Select a failed staging item first.",
                "Retry staging",
                wx.OK | wx.ICON_INFORMATION,
                self,
            )
            return
        self.worker.submit("retry", self._items[index].item_id)

    def _retry_delivery(self, _event):
        index = self.items.GetSelection()
        if not 0 <= index < len(self._items):
            return
        item = self._items[index]
        if item.state == "ready" and (
            item.message.startswith("Automatic delivery failed:")
            or item.message == MANUAL_DELIVERY_PAUSED
        ):
            self.worker.submit("retry_delivery", item.item_id)

    def _remove(self, _event):
        index = self.profiles.GetSelection()
        if not 0 <= index < len(self._profile_ids):
            show_message_box(
                "Select a watch folder first.",
                "Remove watch folder",
                wx.OK | wx.ICON_INFORMATION,
                self,
            )
            return
        if (
            show_message_box(
                "Remove the selected watch folder? Source files and queued copies will remain.",
                "Remove watch folder",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            == wx.YES
        ):
            self.status.SetLabel("Removing folder; watching may pause while it is removed.")
            self.worker.submit("remove", self._profile_ids[index])

    def _refresh(self, _event):
        self.worker.submit("refresh")

    def _remove_saved_copy(self, _event):
        index = self.items.GetSelection()
        if not 0 <= index < len(self._items):
            return
        item = self._items[index]
        if item.state != "acknowledged" or item.staged_path is None:
            return
        if (
            show_message_box(
                f"Permanently remove this private staged copy?\n\n{item.staged_path}\n\n"
                "The original source and saved document will not be removed.",
                "Remove saved staged copy",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            == wx.YES
        ):
            self.status.SetLabel("Removing the saved staged copy.")
            self.worker.submit("remove_saved_copy", item.item_id)

    def _start(self, _event):
        self.worker.submit("resume")

    def _stop(self, _event):
        self.status.SetLabel("Pausing watching and saving the pause.")
        self.worker.submit("pause")

    def _request_delivery(self, _event):
        index = self.items.GetSelection()
        if (
            not self.delivery_available
            or self.delivery_token is not None
            or not 0 <= index < len(self._items)
            or self._items[index].state != "ready"
        ):
            return
        self.delivery_token = object()
        self.deliver.Enable(False)
        self.status.SetLabel("Checking the selected staged item for delivery.")
        self.worker.submit("prepare_delivery", self._items[index].item_id, self.delivery_token)


class ScanWatchMixin:
    """Optional integration for a wx.Window parent; all methods run on GUI thread."""

    def initialize_scan_watch(self, data_dir, parent=None, delivery_callback=None):
        """Start asynchronously. Callback must start asynchronous work and return promptly.

        The callback receives a ready StagedScan on the GUI thread, after the
        management dialog returns and is destroyed. It owns all delivery,
        saving, failure reporting and eventual acknowledgment, if appropriate.
        """
        if getattr(self, "_scan_watch_worker", None) is not None:
            raise RuntimeError("Scan watch is already initialized")
        if delivery_callback is not None and not callable(delivery_callback):
            raise TypeError("delivery_callback must be callable")
        self._scan_watch_parent = parent if parent is not None else self
        self._scan_watch_delivery_callback = delivery_callback
        self._scan_watch_snapshot = None
        self._scan_watch_error = ""
        self._scan_watch_dialog = None
        self._scan_watch_worker = _WatchWorker(data_dir, self._scan_watch_result)

    def _scan_watch_result(self, result):
        dialog = self._scan_watch_dialog
        if result["command"] == "prepare_delivery":
            # A closed/replaced dialog must never receive an old request.
            if dialog is None or dialog.delivery_token is not result["delivery_token"]:
                return
            dialog.delivery_token = None
        if result["snapshot"] is not None:
            self._scan_watch_snapshot = result["snapshot"]
        self._scan_watch_error = result["error"]
        if dialog:
            dialog.update_view(self._scan_watch_snapshot, result["error"], result["note"])
        if (
            result["command"] == "automatic_delivery"
            and result["delivery_item"] is not None
            and self._scan_watch_delivery_callback is not None
        ):
            automatic = getattr(self, "_automatic_watch_items", set())
            automatic.add(result["delivery_item"].item_id)
            self._automatic_watch_items = automatic
            wx.CallAfter(
                self._deliver_scan_watch_item,
                self._scan_watch_worker,
                self._scan_watch_delivery_callback,
                result["delivery_item"],
            )
            return
        if result["error"] and result["command"] == "automatic_delivery":
            self.say(result["error"])
        elif result["error"]:
            show_message_box(
                result["error"],
                "Scan watch error",
                wx.OK | wx.ICON_ERROR,
                dialog or self._scan_watch_parent,
            )
        elif result["command"] == "prepare_delivery":
            dialog.delivery_item = result["delivery_item"]
            dialog.EndModal(wx.ID_OK)
        elif result["command"] == "acknowledge" and result["note"] and dialog is None:
            self.say(result["note"])
        elif result["command"] == "automatic_delivery" and result["note"] and dialog is None:
            self.say(result["note"])

    def open_scan_watch_dialog(self, _event=None):
        """Open the modal management dialog; initialization must have been requested."""
        worker = getattr(self, "_scan_watch_worker", None)
        if worker is None:
            parent = getattr(self, "_scan_watch_parent", self)
            show_message_box(
                "Scan watch has not been initialized.",
                "Scan watch",
                wx.OK | wx.ICON_ERROR,
                parent,
            )
            return
        if self._scan_watch_dialog is not None:
            self._scan_watch_dialog.Raise()
            return
        callback = self._scan_watch_delivery_callback
        with ScanWatchDialog(
            self._scan_watch_parent,
            worker,
            self._scan_watch_snapshot,
            self._scan_watch_error,
            delivery_available=callback is not None,
        ) as dlg:
            self._scan_watch_dialog = dlg
            try:
                show_modal_dialog(dlg, "Watch folders")
            finally:
                self._scan_watch_dialog = None
            item = dlg.delivery_item
        if item is not None and callback is not None:
            # Beyond ShowModal and the dialog context: parent may now launch work.
            wx.CallAfter(self._deliver_scan_watch_item, worker, callback, item)

    def _deliver_scan_watch_item(self, worker, callback, item):
        if getattr(self, "_scan_watch_worker", None) is not worker or worker.closed.is_set():
            return
        try:
            callback(item)
        except Exception as exc:
            show_message_box(
                f"Could not request delivery: {exc}\nThe item remains in the queue.",
                "Scan watch delivery error",
                wx.OK | wx.ICON_ERROR,
                self._scan_watch_parent,
            )

    def close_scan_watch(self):
        """Request asynchronous shutdown; do not wait for folder I/O on the GUI thread."""
        worker = getattr(self, "_scan_watch_worker", None)
        if worker is not None:
            worker.close()
            self._scan_watch_worker = None
        self._scan_watch_dialog = None
