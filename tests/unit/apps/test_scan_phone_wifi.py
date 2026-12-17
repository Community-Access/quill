"""The Receive from phone window: pages held while busy, closing, Safe Mode (qs.md stage 13)."""

from pathlib import Path

import pytest
import wx

from quill.apps import scan_phone_wifi


class FakeReceiver:
    def __init__(self, fail=False):
        self.fail, self.stopped, self.received, self.quiet = fail, False, 0, False

    def start(self):
        if self.fail:
            raise OSError("This computer is not on a local network, so a phone cannot reach it.")
        return "http://192.168.1.20:50000/123456"

    def stop(self, reason=""):
        self.stopped = True

    def idle(self):
        return self.quiet


class Scan(wx.Frame):
    def __init__(self):
        super().__init__(None)
        self.busy, self.said, self.added = False, [], []

    def say(self, message):
        self.said.append(message)

    def add_pictures(self, paths, origin="", then=None, read=True):
        self.added.append((list(paths), origin))
        if then is not None:
            then()


@pytest.fixture
def scan(wx_session_app):
    window = Scan()
    yield window
    window.Destroy()


def test_the_address_is_shown_and_pages_are_added_from_your_phone(scan, tmp_path):
    dialog = scan_phone_wifi.ReceiveDialog(scan, FakeReceiver())
    assert dialog.start() and dialog.address.GetValue().endswith("/123456")
    picture = tmp_path / "phone-1.jpg"
    picture.write_bytes(b"x")
    dialog.receiver.received = 1
    dialog.arrived([picture])
    assert scan.added == [([picture], "from your phone")]
    assert dialog.status.GetLabel() == "1 page received."
    assert not picture.exists()  # the temporary copy is tidied once Scan has its own
    dialog.finish()
    dialog.Destroy()
    assert dialog.receiver.stopped


def test_pages_wait_while_scan_is_busy_and_are_never_dropped(scan):
    receiver = FakeReceiver()
    dialog = scan_phone_wifi.ReceiveDialog(scan, receiver)
    dialog.start()
    scan.busy = True
    dialog.arrived([Path("a.jpg")])
    assert scan.added == [] and dialog.pending == [Path("a.jpg")]
    scan.busy = False
    dialog.tick()
    assert scan.added == [([Path("a.jpg")], "from your phone")]
    dialog.finish()
    dialog.Destroy()
    assert receiver.stopped


def test_a_receiver_that_cannot_start_says_why(scan):
    dialog = scan_phone_wifi.ReceiveDialog(scan, FakeReceiver(fail=True))
    assert not dialog.start()
    assert dialog.error.endswith("so a phone cannot reach it.")
    dialog.finish()
    dialog.Destroy()


def test_safe_mode_refuses(scan, monkeypatch):
    class Window(scan_phone_wifi.ScanPhoneWifi):
        said = []

        def say(self, message):
            self.said.append(message)

    monkeypatch.setattr(scan_phone_wifi, "should_enable_safe_mode", lambda *a: True)
    window = Window()
    window.receive_from_phone()
    assert window.said == ["Receive from phone is off in Safe Mode."]


def test_the_address_is_also_a_qr_code_the_phone_camera_can_read(scan):
    pytest.importorskip("segno")  # the ocr extra; the unit-test CI installs .[dev]
    dialog = scan_phone_wifi.ReceiveDialog(scan, FakeReceiver())
    try:
        assert dialog.start()
        assert dialog.qr.IsShown() and dialog.qr.GetBitmap().IsOk()
        assert dialog.qr.GetBitmap().GetWidth() > 100
    finally:
        dialog.finish()
        dialog.Destroy()


def test_without_segno_the_address_alone_serves(scan, monkeypatch):
    monkeypatch.setattr(scan_phone_wifi, "qr_image", lambda address, scale: None)
    dialog = scan_phone_wifi.ReceiveDialog(scan, FakeReceiver())
    try:
        assert dialog.start() and not dialog.qr.IsShown()
    finally:
        dialog.finish()
        dialog.Destroy()
