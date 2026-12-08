"""Scan beyond its own window (qs.md Part 6, items 4, 9 to 12).

- **The Scan key**: one system-wide key, chosen with the family's shared picker
  (which warns when another program owns a key and refuses keys every app
  needs), scans and reads a page from any program. None until chosen.
- **Results wait while you are away**: a page that finishes reading while Scan
  is not the active window is not said into another program. It is said when
  Scan is next active: "While you were away: Page 3 ready to read." A scan
  started with the Scan key is the exception, because you asked from there.
- **Help > Check this PC**: one report of what this computer has for Scan.
- **Help > Get the face model**: download Face in View's face-finding model ahead
  of time, after the same question the Camera window asks, so the first selfie
  needs no internet.
"""

import json
import logging
import sys
from pathlib import Path

import wx

from quill.core.atomic_io import atomic_output
from quill.io.scanning import face_model
from quill.io.scanning.models import CATALOGUE
from quill.io.scanning.recognition import available_engines

_log = logging.getLogger(__name__)

SCAN_KEY_ID = 0x5C01
AWAY = "While you were away: "
FIRST_DESCRIPTION = (
    "The first description takes longest, up to half a minute. Pages that are mostly "
    "text are better read than described."
)


def camera_access():
    """Windows' camera privacy switch for desktop apps: "on", "off" or ""."""
    if not sys.platform.startswith("win"):
        return ""
    try:
        import winreg

        path = (
            r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\webcam"
        )
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            value, _kind = winreg.QueryValueEx(key, "Value")
    except OSError:
        return ""
    return "on" if str(value).lower() == "allow" else "off"


class ScanSystem:
    def system_commands(self):
        return [
            ("scan_key", "Scan &key for any program...", self.choose_scan_key),
            ("check_pc", "Check this &PC...", self.check_this_pc),
            ("face_model", "Get the &face model for Face in View...", self.get_face_model),
        ]

    # -- the face model -------------------------------------------------------------

    def get_face_model(self):
        """Help > Get the face model: the Camera window's download, asked for ahead of time."""
        if self.busy:
            self.say("Scan is still working. Press Escape to stop it, or wait.")
            return
        if face_model.installed():
            self.say(f"The face model is already on this computer, at {face_model.model_path()}.")
            return
        from quill.ui.dialog_contract import show_message_box

        if (
            show_message_box(
                face_model.QUESTION, "Face in View", wx.YES_NO | wx.ICON_QUESTION, self
            )
            != wx.YES
        ):
            return
        self.say("Downloading the face model.")

        def fetched(result):
            error = result.exception()
            if error is not None:
                _log.warning("face model download failed: %s", error)
                self.say(f"The face model could not be downloaded: {error}")
                return
            self.say("Face in View is ready. It now works without the internet.")

        self.worker(face_model.download, fetched)

    # -- the Scan key -------------------------------------------------------------

    def key_settings_path(self):
        return self.settings_path.with_name("keys.json")

    def saved_scan_key(self):
        try:
            data = json.loads(self.key_settings_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return ""
        key = data.get("scan_key", "") if isinstance(data, dict) else ""
        return key if isinstance(key, str) else ""

    def start_system(self):
        self.scan_key = ""
        self.deferred = ""
        self.key_scan = False
        self.Bind(wx.EVT_HOTKEY, lambda _e: self.scan_from_key(), id=SCAN_KEY_ID)
        self.Bind(wx.EVT_ACTIVATE, self.activated)
        chosen = self.saved_scan_key()
        if chosen and not self.replace_scan_key(chosen):
            _log.info("The Scan key %s is held by another program.", chosen)

    def replace_scan_key(self, chord):
        """Swap the registered key for *chord* ("" for none); False when Windows refuses."""
        if not sys.platform.startswith("win"):
            self.scan_key = chord
            return True
        old = self.scan_key
        if old:
            self.UnregisterHotKey(SCAN_KEY_ID)
            self.scan_key = ""
        if not chord:
            return True
        from quill.ui.tray_hotkey import parse_hotkey

        parsed = parse_hotkey(wx, chord)
        if parsed is not None and self.RegisterHotKey(SCAN_KEY_ID, *parsed):
            self.scan_key = chord
            return True
        if old:
            parsed_old = parse_hotkey(wx, old)
            if parsed_old is not None and self.RegisterHotKey(SCAN_KEY_ID, *parsed_old):
                self.scan_key = old
        return False

    def save_scan_key(self, chord):
        try:
            with atomic_output(self.key_settings_path()) as temp:
                temp.write_text(json.dumps({"scan_key": chord}), encoding="utf-8")
        except OSError:
            self.say("Could not save the Scan key. Check folder permissions.")

    def choose_scan_key(self):
        from quill.ui.show_hide_key_picker import run_system_key_command

        run_system_key_command(
            self,
            wx,
            app_id="quillscan",
            current=self.scan_key,
            caption="Scan Key",
            purpose="scans and reads a page in QUILL Scan from any program",
            name="The Scan key",
            replace=self.replace_scan_key,
            save=self.save_scan_key,
        )

    def scan_from_key(self):
        """The Scan key: scan and read, and say the result wherever you are."""
        if self.closed:
            return
        if self.busy:
            self._announce("QUILL Scan is busy. Escape in Scan stops it.")
            return
        if self.scanners.GetSelection() == wx.NOT_FOUND and self.feeder_route is None:
            self._announce("QUILL Scan has no scanner selected. Open Scan to choose one.")
            return
        self.key_scan = True
        self.go(self.options.read_after_scan)

    # -- results that wait --------------------------------------------------------

    def away(self):
        """Whether a finished result should wait rather than be said now."""
        if self.key_scan:
            return False
        try:
            return not self.IsActive()
        except RuntimeError:
            return False

    def hold_or_say(self, message):
        """finish()'s last step: say the result, or keep it until Scan is active."""
        if self.away():
            self.deferred = message
            self.state = message
            self.update()
            return
        self.key_scan = False
        self.say(message)

    def activated(self, event):
        event.Skip()
        if event.GetActive() and self.deferred:
            message, self.deferred = self.deferred, ""
            wx.CallLater(400, self.say, AWAY + message)

    # -- first use ------------------------------------------------------------------

    def first_description_note(self):
        """Said once, before the first description: it is slow, and text reads better."""
        marker = self.settings_path.with_name("described-once")
        if marker.exists():
            return ""
        try:
            marker.write_text("1", encoding="utf-8")
        except OSError:
            return ""
        return FIRST_DESCRIPTION

    # -- Check this PC -----------------------------------------------------------------

    def check_this_pc(self):
        from quill.apps.scan_arrivals import PageInformationDialog
        from quill.ui.dialog_contract import show_modal_dialog

        dialog = PageInformationDialog(self, self.pc_report(), 0, title="Check this PC")
        try:
            show_modal_dialog(dialog, "Check this PC")
        finally:
            dialog.Destroy()

    def pc_report(self):
        rows = ["Reading models:"]
        try:
            ready = set(available_engines(self.ocr))
        except Exception:  # noqa: BLE001 - a report shows what it could find
            ready = set()
        for spec in CATALOGUE:
            where = "ready" if spec.id in ready else "not ready"
            rows.append(f"  {spec.plain_name} ({spec.name}): {where}")
        rows.append(f"  Tesseract: {self.tesseract_where()}")
        names = [name for name, _device, _source in self.devices]
        rows.append(
            "Scanners: " + (", ".join(names) if names else "none found at the last refresh")
        )
        camera = camera_access()
        rows.append(
            "Camera for desktop apps: "
            + {"on": "allowed", "off": "turned off in Windows Settings, Privacy, Camera"}.get(
                camera, "not known"
            )
        )
        rows.append("Cameras: " + self.cameras_line())
        rows.append(
            "Face model for Face in View: "
            + (
                f"downloaded, at {face_model.model_path()}"
                if face_model.installed()
                else "not downloaded yet; Help > Get the face model for Face in View gets it"
            )
        )
        editor = self.editor_found()
        rows.append(
            f"Editor for Open in QUILL: {editor or 'neither QUILL nor QUILL Lite is installed'}"
        )
        rows.append(f"Scan key: {self.scan_key or 'none chosen'}")
        phone = self.phone_settings().get("folder", "")
        rows.append(f"Phone folder: {phone or 'none chosen'}")
        from quill.platform.windows.scan_startup import is_launch_at_startup_enabled

        rows.append(
            "Starts at sign-in: "
            + ("yes, in the notification area" if is_launch_at_startup_enabled() else "no")
        )
        return "\n".join(rows)

    def cameras_line(self):
        """Each camera by name, and how Scan last opened it (the Camera window remembers)."""
        from quill.apps.scan_camera_devices import list_cameras
        from quill.apps.scan_camera_notes import opened_sentence

        try:
            path = Path(self.settings_path).with_name("camera.json")
            saved = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        opened = (saved.get("opened") if isinstance(saved, dict) else None) or {}
        cameras = [camera for camera in list_cameras() if camera.name]
        if not cameras:
            return "none named by Windows"
        return "; ".join(opened_sentence(c.name, opened.get(c.key)) for c in cameras)

    def tesseract_where(self):
        try:
            from quill.io.scanning.recognition import installed_engine

            found = installed_engine(self.ocr.executable)
        except Exception:  # noqa: BLE001
            found = None
        return f"found at {found}" if found else "not found"
