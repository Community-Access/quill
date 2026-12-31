"""Opted-in connected-phone UI; independent of Wi-Fi and filesystem watchers.

Integration: compose ``ScanPortablePhone`` into Scan and register
``portable_phone_commands()``. The host supplies ``worker``, ``say`` and
``add_pictures(..., completed=...)``. Frozen entry points also need the backend's
pre-wx ``dispatch_helper_mode`` hook. This module performs no startup discovery.
"""

from __future__ import annotations

import os
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import wx

from quill.apps.scan_checked_rows import (
    CheckedRows,
    add_selection_controls,
    bind_checked,
    native_checks_available,
    picked_indices,
    update_summary,
)
from quill.io.scanning.inbox import PICTURE_SUFFIXES
from quill.io.scanning.portable_device import MAX_OBJECTS, PhotoIntake, PortableDeviceError
from quill.stability.safe_mode import should_enable_safe_mode
from quill.ui.app_context_help import ensure_help_provider
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size

MAX_SELECTION = 20
MAX_BATCH_BYTES = 200_000_000
MONITOR_CHECKS = 10

INTRO = (
    "Windows only. Unlock your phone and allow Trust/access on the phone first. "
    "Nothing is accessed until you allow access and choose Find devices. Choose a device, "
    "list its DCIM photos, then check only the photos you want. Originals are never changed. "
    "Local copies remain in the chosen folder, even after closing. "
    "Images only: connected PDFs/documents and new camera capture are not supported here."
)
FALLBACK = (
    "If Windows does not expose DCIM, use Windows Photos Import or File Explorer to copy "
    "selected photos to a local folder. Do not select delete originals. Then use Scan's "
    "Add files command. Existing Receive over Wi-Fi and synced-folder options are unchanged. "
    "HEIC decoding requires Scan's installed HEIC support. Native devices and packaged builds "
    "have not been validated on hardware."
)


@dataclass
class Copies:
    paths: list[Path]
    problem: str = ""


class PortablePhoneDialog(wx.Dialog):
    """Worker callbacks must be delivered on the wx thread, as Scan.worker does.

    ``copy_dir`` is an explicitly chosen existing local folder. Copies remain
    there after import, failure or close; successful session insertion is not
    a durable save acknowledgement. Monitoring is finite and offers choices only.
    """

    def __init__(
        self,
        parent,
        copy_dir,
        *,
        backend_factory=PhotoIntake,
        worker=None,
        announce=None,
        on_import=None,
    ):
        ensure_help_provider(wx)
        super().__init__(parent, title="Connected phone photos")
        self.host = parent
        self.copy_dir = Path(copy_dir)
        self.factory = backend_factory
        self.worker = worker if worker is not None else parent.worker
        self.announce = announce if announce is not None else parent.say
        self.on_import = on_import if on_import is not None else parent.add_pictures
        self.device_rows, self.photo_rows, self.pending = [], [], []
        self.running = self.delivering = self.closed = False
        self.generation = 0
        self.stop = threading.Event()
        self.monitor_problem = ""
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(self, label=INTRO)
        intro.Wrap(dip_size(self, 500, 0)[0])
        root.Add(intro, 0, wx.ALL, 8)
        self.allow = wx.CheckBox(self, label="&Allow Windows connected-device access")
        self.allow.SetHelpText(
            "Off initially. Checking this enables Find devices; it does not access any device. "
            "Stop an operation before turning access off."
        )
        root.Add(self.allow, 0, wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&Device:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.devices = wx.Choice(self)
        self.devices.SetHelpText(
            "Choose explicitly after Find devices. No device is selected automatically. "
            "Choosing a device alone does not read its photos; use List photos."
        )
        root.Add(self.devices, 0, wx.EXPAND | wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&Photos to import:"), 0, wx.LEFT | wx.RIGHT, 8)
        if native_checks_available():
            self.photos = CheckedRows(self, "Photos to import")
        else:
            self.photos = wx.CheckListBox(self, size=dip_size(self, 500, 180))
        self.photos.SetName("Photos to import")
        self.photos.SetHelpText(
            "Use arrows to move and Space to check or uncheck a photo. Only checked photos "
            "are copied when you choose Import selected. Up to 20 photos and 200 MB per batch."
        )
        root.Add(self.photos, 1, wx.EXPAND | wx.ALL, 8)
        self.bulk, self.checked_summary = add_selection_controls(
            self,
            root,
            self.photos,
            self.photo_labels,
            self.sync,
        )
        root.Add(wx.StaticText(self, label="Local cop&y folder:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.destination = wx.TextCtrl(self, value=str(self.copy_dir), style=wx.TE_READONLY)
        self.destination.SetHelpText(
            "The local folder chosen before opening. Generated collision-safe names are used; "
            "these copies remain here even after closing or importing. Phone originals stay."
        )
        root.Add(self.destination, 0, wx.EXPAND | wx.ALL, 8)
        root.Add(wx.StaticText(self, label="S&tatus:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.status = wx.TextCtrl(
            self,
            value=(
                "Access is off. No device has been accessed."
                if sys.platform == "win32"
                else "Windows WPD is unavailable on this platform. Use Local fallback."
            ),
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, 500, 95),
        )
        self.status.SetHelpText(
            "Current progress, errors and prerequisites. This text is also announced by Scan. "
            "You can focus it to review or copy it without starting another operation."
        )
        root.Add(self.status, 0, wx.EXPAND | wx.ALL, 8)
        self.buttons = {}
        actions = (
            (
                "find",
                "&Find devices",
                self.find_devices,
                "List Windows portable devices, only now.",
            ),
            ("list", "&List photos", self.list_photos, "Read DCIM metadata for the chosen device."),
            (
                "import",
                "&Import selected",
                self.import_selected,
                "Copy checked photos to the chosen local folder and offer them to Scan.",
            ),
            (
                "monitor",
                "&Monitor new",
                self.monitor,
                "Explicitly baseline this device, then check ten times every two seconds. "
                "New photos appear unchecked. No automatic copies/imports. Stop before importing.",
            ),
            (
                "stop",
                "&Stop",
                self.cancel,
                "Cancel the current native operation or monitoring. Completed local copies remain.",
            ),
            (
                "fallback",
                "Local fall&back",
                self.fallback,
                "Explain user-mediated Windows import and unchanged Wi-Fi/synced-folder choices.",
            ),
            (
                "close",
                "&Close",
                self.close_dialog,
                "Cancel native work and close. Completed local copies remain; no phone changes.",
            ),
        )
        for group in (actions[:4], actions[4:]):
            row = wx.BoxSizer(wx.HORIZONTAL)
            for key, label, handler, help_text in group:
                button = wx.Button(self, wx.ID_CANCEL if key == "close" else wx.ID_ANY, label)
                button.SetHelpText(help_text)
                button.Bind(wx.EVT_BUTTON, lambda event, fn=handler: fn())
                self.buttons[key] = button
                row.Add(button, 0, wx.RIGHT, 6)
            root.Add(row, 0, wx.ALL, 8)
        self.allow.Bind(wx.EVT_CHECKBOX, lambda event: self.access_changed())
        self.devices.Bind(wx.EVT_CHOICE, lambda event: self.device_changed())
        bind_checked(self.photos, self.sync)
        self.Bind(wx.EVT_CLOSE, self.on_close)
        self.Bind(wx.EVT_WINDOW_DESTROY, self.on_destroy)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="&Close")
        self.SetSizerAndFit(root)
        self.sync()
        self._quill_keep_initial_focus = True
        (self.allow if sys.platform == "win32" else self.status).SetFocus()

    def say(self, message):
        if not self.closed:
            self.status.ChangeValue(message)
            self.announce(message)

    def sync(self):
        permitted = self.allow.GetValue() and sys.platform == "win32"
        idle = not self.running and not self.delivering
        self.allow.Enable(idle and sys.platform == "win32")
        self.devices.Enable(permitted and idle)
        self.photos.Enable(idle)
        for button in self.bulk:
            button.Enable(idle and bool(self.photo_rows))
        update_summary(self.checked_summary, self.photo_labels(), self.photos.GetCheckedItems())
        chosen = 0 <= self.devices.GetSelection() < len(self.device_rows)
        self.buttons["find"].Enable(permitted and idle)
        self.buttons["list"].Enable(permitted and chosen and idle)
        self.buttons["monitor"].Enable(permitted and chosen and idle)
        self.buttons["import"].Enable(
            idle and not self.delivering and bool(self.pending or self.photos.GetCheckedItems())
        )
        self.buttons["import"].SetLabel(
            "&Import retained copies" if self.pending else "&Import selected"
        )
        self.buttons["stop"].Enable(self.running)

    def access_changed(self):
        if not self.allow.GetValue():
            self.stop.set()
            self.device_rows, self.photo_rows = [], []
            self.devices.Clear()
            self.photos.Clear()
            self.say("Access is off. Retained local copies can still be added.")
        self.sync()

    def device_changed(self):
        self.photo_rows = []
        self.photos.Clear()
        self.say("Device chosen. List photos to read its DCIM metadata.")
        self.sync()

    def chosen_device(self):
        index = self.devices.GetSelection()
        return self.device_rows[index].id if 0 <= index < len(self.device_rows) else None

    def begin(self, task, completed, message):
        if (
            self.closed
            or self.running
            or self.delivering
            or not self.allow.GetValue()
            or sys.platform != "win32"
        ):
            return
        self.running = True
        self.monitor_problem = ""
        self.generation += 1
        token = self.generation
        stop = self.stop = threading.Event()
        self.say(message)
        self.sync()

        def done(future):
            if self.closed or token != self.generation:
                return
            self.running = False
            try:
                result = future.result()
            except (PortableDeviceError, OSError, ValueError) as error:
                self.say(
                    self.monitor_problem
                    or (f"{error} Unlock/trust the phone or use Local fallback.")
                )
            except Exception:  # noqa: BLE001 - worker errors must not escape into wx
                self.say(
                    "Connected-phone operation failed. Use Local fallback or retry explicitly."
                )
            else:
                if stop.is_set() and not isinstance(result, Copies):
                    self.say(
                        self.monitor_problem
                        or ("Connected-phone work cancelled. Nothing copied automatically.")
                    )
                else:
                    completed(result)
            self.sync()

        try:
            self.worker(lambda: task(self.factory(stop=stop)), done)
        except Exception:  # noqa: BLE001 - shutting-down host executor
            self.running = False
            self.stop.set()
            self.say("The phone worker could not start. Use Local fallback.")
            self.sync()

    def find_devices(self):
        if self.closed or self.running or self.delivering or not self.allow.GetValue():
            return
        self.device_rows, self.photo_rows = [], []
        self.devices.Clear()
        self.photos.Clear()

        def found(rows):
            self.device_rows = list(rows)
            self.devices.SetItems([f"{i}. {row.name}" for i, row in enumerate(rows, 1)])
            self.devices.SetSelection(wx.NOT_FOUND)
            self.say(f"{len(rows)} devices found. Choose one explicitly; none was opened.")

        self.begin(lambda backend: backend.list_devices(), found, "Finding Windows devices…")

    def list_photos(self):
        device = self.chosen_device()
        if device is None:
            self.say("Choose a device first.")
            return

        # Only the exact same device/object/name/size may remain checked.
        checked = {
            self.photo_rows[i]
            for i in picked_indices(
                self.photos.GetCheckedItems(),
                len(self.photo_rows),
            )
        }

        def listed(rows):
            self.photo_rows = list(rows)
            self.photos.Set(self.photo_labels())
            self.photos.SetCheckedItems([
                i for i, photo in enumerate(self.photo_rows) if photo in checked
            ])
            self.say(f"{len(rows)} DCIM photos available. Check only the photos you want.")

        self.begin(
            lambda backend: backend.list_photos(device), listed, "Listing chosen DCIM photos…"
        )

    def photo_labels(self):
        return [self.photo_label(photo) for photo in self.photo_rows]

    @staticmethod
    def photo_label(photo):
        return f"{photo.name}, {photo.size / 1_000_000:.1f} MB"

    def import_selected(self):
        if self.pending:
            self.deliver()
            return
        try:
            selected = [
                self.photo_rows[i]
                for i in picked_indices(
                    self.photos.GetCheckedItems(),
                    len(self.photo_rows),
                )
            ]
        except ValueError as error:
            self.say(str(error))
            return
        if not selected:
            self.say("Check one or more photos first.")
            return
        if len(selected) > MAX_SELECTION or sum(photo.size for photo in selected) > MAX_BATCH_BYTES:
            self.say("Choose at most 20 photos and 200 MB per import. Nothing copied.")
            return

        def copy(backend):
            copies = Copies([])
            for photo in selected:
                try:
                    suffix = Path(photo.name).suffix.lower()
                    if suffix not in PICTURE_SUFFIXES:
                        raise ValueError("Unsupported connected photo format.")
                    target = self.copy_dir / f"phone-{uuid4().hex}{suffix}"
                    copies.paths.append(backend.copy_photo(photo, target))
                except (PortableDeviceError, OSError, ValueError) as error:
                    copies.problem = str(error)
                    break
            return copies

        def copied(result):
            self.pending.extend(result.paths)
            if self.stop.is_set() and not result.problem:
                result.problem = "Photo intake cancelled."
            if result.problem:
                self.say(
                    f"{result.problem} {len(result.paths)} completed copies retained in "
                    f"{self.copy_dir}. Choose Import retained copies to add them; nothing deleted."
                )
            else:
                self.deliver()

        self.begin(copy, copied, f"Copying {len(selected)} checked photos. Stop cancels intake.")

    def deliver(self):
        if self.closed or self.delivering or not self.pending:
            return
        if self.host.busy:
            self.say("Scan is busy. Local copies retained; choose Import retained copies later.")
            self.sync()
            return
        paths = list(self.pending)
        self.delivering = True

        def completed(success):
            if self.closed:
                return
            self.delivering = False
            if success:
                self.pending = [path for path in self.pending if path not in paths]
                self.photos.SetCheckedItems([])
                self.say("Copies added to the session, not yet saved. Local copies are retained.")
            else:
                self.say("Import incomplete. Local copies retained; review Scan before retrying.")
            self.sync()

        try:
            accepted = self.on_import(paths, "from connected phone", completed=completed)
        except Exception:  # noqa: BLE001 - preserve copies if the host rejects an import
            accepted = False
        if accepted is False:
            self.delivering = False
            self.say("Scan did not accept the import. Local copies retained for explicit retry.")
        self.sync()

    def monitor(self):
        device = self.chosen_device()
        if device is None:
            self.say("Choose a device first.")
            return
        token = self.generation + 1
        self.monitor_problem = ""

        def watch(backend):
            for batch in backend.monitor(device, checks=MONITOR_CHECKS, interval=2):
                if batch:
                    wx.CallAfter(self.offered, token, batch)

        def ended(result):
            self.say(
                self.monitor_problem
                or (
                    "Monitoring ended after ten checks. No automatic copies/imports. "
                    "Restart explicitly."
                )
            )

        self.begin(
            watch,
            ended,
            (
                "Monitoring explicitly started: a new baseline, then ten checks every two seconds. "
                "Only while this dialog stays open. New photos appear unchecked; "
                "Stop before importing."
            ),
        )

    def offered(self, token, batch):
        if self.closed or token != self.generation or self.stop.is_set():
            return
        known = {photo.object_id for photo in self.photo_rows}
        new = [photo for photo in batch if photo.object_id not in known]
        if len(self.photo_rows) + len(new) > MAX_OBJECTS:
            self.monitor_problem = "Monitoring stopped at the photo-list limit; refresh explicitly."
            self.stop.set()
            self.say(self.monitor_problem)
            return
        self.photo_rows.extend(new)
        for photo in new:
            self.photos.Append(self.photo_label(photo))
        self.say(f"{len(new)} new photos offered unchecked. Stop monitoring, then choose photos.")
        self.sync()

    def cancel(self):
        self.stop.set()
        self.say(
            "Stopping connected-phone work. Completed local copies remain in the chosen folder."
        )

    def fallback(self):
        self.say(FALLBACK)
        self.status.SetFocus()

    def finish(self):
        if not self.closed:
            self.stop.set()
            self.closed = True

    def close_dialog(self):
        self.finish()
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Close()

    def on_close(self, event):
        self.finish()
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            event.Skip()

    def on_destroy(self, event):
        if event.GetEventObject() is self:
            self.finish()
        event.Skip()


class ScanPortablePhone:
    def portable_phone_commands(self):
        return [("connected_phone", "&Connected phone photos…", self.connected_phone)]

    def connected_phone(self):
        if self.busy:
            self.say("Finish the current Scan operation before opening connected-phone intake.")
            return
        if should_enable_safe_mode(sys.argv[1:], os.environ):
            self.say("Connected-phone intake is off in Safe Mode. Use local file import.")
            return
        with wx.DirDialog(
            self,
            "Choose an existing local folder for retained phone copies",
            style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
        ) as choose:
            if show_modal_dialog(choose, "Phone copy folder") != wx.ID_OK:
                return
            destination = Path(choose.GetPath())
        with PortablePhoneDialog(self, destination) as dialog:
            try:
                show_modal_dialog(dialog, "Connected phone photos")
            finally:
                dialog.finish()
