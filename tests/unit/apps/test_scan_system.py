"""The Scan key, results that wait, first-use notes, Check this PC, sign-in (qs.md stage 10)."""

from types import SimpleNamespace

from quill.apps import scan_system
from quill.io.scanning.models import WINDOWS_ID
from quill.io.scanning.recognition import Preferences
from quill.platform.windows import scan_startup


class Window(scan_system.ScanSystem):
    def __init__(self, tmp_path, active=True):
        self.settings_path = tmp_path / "scanner.json"
        self.active, self.said, self.state = active, [], ""
        self.key_scan, self.deferred, self.scan_key = False, "", ""
        self.closed = self.busy = False
        self.scanned = []
        self.options = SimpleNamespace(read_after_scan=True)
        self.scanners = SimpleNamespace(GetSelection=lambda: 0)
        self.devices = [("Canon LiDE", "dev", "flatbed")]
        self.ocr = Preferences()

    def IsActive(self):  # noqa: N802 - wx's name
        return self.active

    def say(self, message):
        self.said.append(message)

    _announce = say

    def update(self):
        pass

    feeder_route = None

    def go(self, read):
        self.scan(read)

    def scan(self, read):
        self.scanned.append(read)

    def editor_found(self):
        return "QUILL Lite"

    def phone_settings(self):
        return {}


class Activate:
    def __init__(self, active):
        self.active = active

    def GetActive(self):  # noqa: N802 - wx's name
        return self.active

    def Skip(self):  # noqa: N802 - wx's name
        pass


def test_a_result_waits_while_scan_is_not_active_and_is_said_on_return(tmp_path, monkeypatch):
    later = []
    monkeypatch.setattr(
        scan_system.wx, "CallLater", lambda _ms, fn, *args: later.append((fn, args))
    )
    window = Window(tmp_path, active=False)
    window.hold_or_say("Page 3 ready to read.")
    assert window.said == [] and window.state == "Page 3 ready to read."
    window.activated(Activate(True))
    fn, args = later[0]
    fn(*args)
    assert window.said == ["While you were away: Page 3 ready to read."]
    assert window.deferred == ""


def test_while_active_the_result_is_said_at_once(tmp_path):
    window = Window(tmp_path)
    window.hold_or_say("Page 1 ready to read.")
    assert window.said == ["Page 1 ready to read."]


def test_the_scan_key_scans_and_its_result_is_said_wherever_you_are(tmp_path):
    window = Window(tmp_path, active=False)
    window.scan_from_key()
    assert window.scanned == [True] and window.key_scan
    window.hold_or_say("Page 1 ready to read.")
    assert window.said == ["Page 1 ready to read."] and not window.key_scan


def test_the_scan_key_says_why_it_cannot_scan(tmp_path):
    window = Window(tmp_path)
    window.busy = True
    window.scan_from_key()
    assert window.said == ["QUILL Scan is busy. Escape in Scan stops it."]
    window.busy = False
    window.scanners = SimpleNamespace(GetSelection=lambda: -1)
    window.scan_from_key()
    assert window.said[-1] == "QUILL Scan has no scanner selected. Open Scan to choose one."
    assert window.scanned == []


def test_the_chosen_key_is_kept(tmp_path):
    window = Window(tmp_path)
    assert window.saved_scan_key() == ""
    window.save_scan_key("Ctrl+Alt+Shift+S")
    assert window.saved_scan_key() == "Ctrl+Alt+Shift+S"


def test_the_first_description_note_is_said_once(tmp_path):
    window = Window(tmp_path)
    assert window.first_description_note() == scan_system.FIRST_DESCRIPTION
    assert window.first_description_note() == ""


def test_check_this_pc_reports_models_scanners_and_editor(tmp_path, monkeypatch):
    monkeypatch.setattr(scan_system, "available_engines", lambda prefs: (WINDOWS_ID,))
    monkeypatch.setattr(scan_system, "camera_access", lambda: "off")
    report = Window(tmp_path).pc_report()
    assert "Fast and built into Windows (Windows OCR): ready" in report
    assert "Best for many languages (Tesseract 5): not ready" in report
    assert "Scanners: Canon LiDE" in report
    assert "turned off in Windows Settings, Privacy, Camera" in report
    assert "Editor for Open in QUILL: QUILL Lite" in report
    assert "Scan key: none chosen" in report


def test_sign_in_starts_scan_in_the_tray():
    assert scan_startup.launch_command().endswith(scan_startup.TRAY_ARGUMENT)


class Done:
    def __init__(self, error=None):
        self.error = error

    def exception(self):
        return self.error


def face_window(tmp_path, monkeypatch, *, installed=False, answer=None, error=None):
    import wx

    from quill.ui import dialog_contract

    window = Window(tmp_path)
    window.asked = []
    monkeypatch.setattr(scan_system.face_model, "installed", lambda: installed)
    monkeypatch.setattr(
        dialog_contract,
        "show_message_box",
        lambda message, *a, **k: window.asked.append(message) or (answer or wx.NO),
    )
    window.worker = lambda task, callback: callback(Done(error))
    return window


def test_get_the_face_model_says_where_it_is_when_already_downloaded(tmp_path, monkeypatch):
    window = face_window(tmp_path, monkeypatch, installed=True)
    window.get_face_model()
    assert window.asked == []
    assert window.said[-1].startswith("The face model is already on this computer, at ")


def test_get_the_face_model_asks_first_and_no_downloads_nothing(tmp_path, monkeypatch):
    window = face_window(tmp_path, monkeypatch)
    window.get_face_model()
    assert window.asked == [scan_system.face_model.QUESTION] and window.said == []


def test_get_the_face_model_downloads_after_yes(tmp_path, monkeypatch):
    import wx

    window = face_window(tmp_path, monkeypatch, answer=wx.YES)
    window.get_face_model()
    assert window.said == [
        "Downloading the face model.",
        "Face in View is ready. It now works without the internet.",
    ]


def test_a_failed_face_model_download_says_why(tmp_path, monkeypatch):
    import wx

    window = face_window(tmp_path, monkeypatch, answer=wx.YES, error=OSError("no network"))
    window.get_face_model()
    assert window.said[-1] == "The face model could not be downloaded: no network"


def test_check_this_pc_says_whether_the_face_model_is_here(tmp_path, monkeypatch):
    monkeypatch.setattr(scan_system.face_model, "installed", lambda: False)
    report = Window(tmp_path).pc_report()
    assert "Face model for Face in View: not downloaded yet" in report
    assert "Copilot" not in report
