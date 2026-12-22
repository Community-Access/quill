"""Delivery to a session is acknowledged only after an explicit save."""

from types import SimpleNamespace

import wx
from PIL import Image

from quill.apps.scan_watch_delivery import ScanWatchDelivery
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import read_session, write_session
from quill.io.scanning.watched_folders import CURRENT_SESSION, StagedScan


class Window(ScanWatchDelivery):
    def __init__(self):
        self.busy = self.closed = False
        self.pages = []
        self.messages = []
        self.commands = []
        self._scan_watch_worker = SimpleNamespace(
            submit=lambda *command: self.commands.append(command)
        )
        self.import_success = True
        self.save_success = True

    def say(self, message):
        self.messages.append(message)

    finish = say

    def add_pictures(self, paths, origin, read, completed):
        assert not read
        self.pages.append(SimpleNamespace(notes=(), source_file=str(paths[0]), page_id="page-1"))
        completed(self.import_success)
        return True

    def session(self, saving, then):
        assert saving
        if self.save_success:
            then()
        return self.save_success


def item(tmp_path):
    path = tmp_path / "staged.png"
    path.write_bytes(b"staged")
    return StagedScan(
        "a" * 32, tmp_path / "original.png", "p", CURRENT_SESSION, "ready", path, 1, ""
    )


def test_current_session_acknowledges_only_after_successful_save(tmp_path, monkeypatch):
    monkeypatch.setattr(wx, "MessageBox", lambda *args: wx.YES)
    window = Window()
    scan = item(tmp_path)
    window.deliver_watch_item(scan)
    assert window.commands == [("acknowledge", scan.item_id)]
    assert window.pages[0].source_file == ""
    assert f"Watch item: {scan.item_id}" in window.pages[0].notes


def test_unsaved_pages_remain_queued_and_can_be_saved_without_reimport(tmp_path, monkeypatch):
    answers = iter([wx.NO, wx.YES])
    monkeypatch.setattr(wx, "MessageBox", lambda *args: next(answers))
    window = Window()
    scan = item(tmp_path)
    window.deliver_watch_item(scan)
    assert not window.commands and len(window.pages) == 1
    window.deliver_watch_item(scan)
    assert window.commands == [("acknowledge", scan.item_id)]
    assert len(window.pages) == 1


def test_partial_or_failed_save_never_acknowledges(tmp_path, monkeypatch):
    monkeypatch.setattr(wx, "MessageBox", lambda *args: wx.YES)
    scan = item(tmp_path)
    partial = Window()
    partial.import_success = False
    partial.deliver_watch_item(scan)
    partial.deliver_watch_item(scan)
    assert not partial.commands and len(partial.pages) == 1
    assert "Review" in partial.messages[-1]

    unsaved = Window()
    unsaved.save_success = False
    unsaved.deliver_watch_item(scan)
    assert not unsaved.commands
    assert "not saved" in unsaved.messages[-1]


def test_reopened_saved_pages_can_be_confirmed_without_reimport(tmp_path, monkeypatch):
    answers = iter([wx.NO, wx.YES])
    monkeypatch.setattr(wx, "MessageBox", lambda *args: next(answers))
    scan = item(tmp_path)
    image = tmp_path / "page.png"
    Image.new("RGB", (10, 10), "white").save(image)
    initial = Window()

    def add_pictures(_paths, _origin, read, completed):
        assert not read
        initial.pages.append(ScanPage(image, corrected="my edits"))
        completed(True)

    initial.add_pictures = add_pictures
    initial.deliver_watch_item(scan)
    assert not initial.commands
    saved = tmp_path / "saved.qscan"
    write_session(saved, initial.pages, 0)
    reopened = tmp_path / "reopened"
    reopened.mkdir()
    window = Window()
    window.pages = read_session(saved, reopened)[0]
    window.deliver_watch_item(scan)
    assert len(window.pages) == 1 and window.pages[0].corrected == "my edits"
    assert window.commands == [("acknowledge", scan.item_id)]


def test_incomplete_or_duplicate_persisted_page_manifest_cannot_acknowledge(tmp_path, monkeypatch):
    monkeypatch.setattr(wx, "MessageBox", lambda *args: wx.YES)
    scan = item(tmp_path)
    marker = f"Watch item: {scan.item_id}"
    first = f"Watch item pages: {scan.item_id} 1/2"
    window = Window()
    window.pages = [SimpleNamespace(notes=(marker, first), page_id="one")]
    window.deliver_watch_item(scan)
    assert not window.commands and len(window.pages) == 1
    window.pages.append(SimpleNamespace(notes=(marker, first), page_id="two"))
    window.deliver_watch_item(scan)
    assert not window.commands and len(window.pages) == 2
    second = f"Watch item pages: {scan.item_id} 2/2"
    window.pages[0].notes = (marker, first, second)
    window.pages[1].notes = (marker,)
    window.deliver_watch_item(scan)
    assert not window.commands
    assert "Review" in window.messages[-1]
