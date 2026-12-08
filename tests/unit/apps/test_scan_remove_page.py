"""Removing a page: Delete in the page list, the question, and the page's own picture file.

Asked for on 2026-12-08: Delete in the page list removes a page and its text,
asks whether to remove its picture file too, and a setting lets a person stop
being asked. A file is never erased: it goes to the Recycle Bin.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import wx

from quill.apps import scan_assembly, scan_inbox
from quill.io.scanning.document import ScanPage
from quill.io.scanning.options import ScanOptions


class Window(scan_assembly.AssemblyCommands):
    def __init__(self, pages, options=None):
        self.pages = list(pages)
        self.current = self.pages[0]
        self.busy = False
        self.options = options or ScanOptions()
        self.said, self.undo = [], []

    def say(self, message):
        self.said.append(message)

    def remember(self, undo):
        self.undo.append(undo)

    def redraw_pages(self, focus):
        self.current = focus


@pytest.fixture
def selfie(tmp_path):
    picture = tmp_path / "Selfies" / "Selfie 2026-12-08 13-47-23.jpg"
    picture.parent.mkdir()
    picture.write_bytes(b"fictional picture")
    return picture


@pytest.fixture
def answers(monkeypatch):
    asked = []

    def box(message, title, style, parent):
        asked.append((message, style))
        return asked.answer

    asked = type("Asked", (list,), {"answer": wx.YES})()
    monkeypatch.setattr(scan_assembly, "show_message_box", box)
    return asked


@pytest.fixture
def recycled(monkeypatch):
    from quill.platform.windows import recycle_bin

    sent = []

    def send(path):
        sent.append(Path(path))
        return True

    monkeypatch.setattr(recycle_bin, "send_to_recycle_bin", send)
    return sent


def pages(tmp_path, source=""):
    return [ScanPage(tmp_path / "1.png", source_file=source), ScanPage(tmp_path / "2.png")]


def test_a_scanned_page_asks_only_about_the_page(tmp_path, answers, recycled):
    window = Window(pages(tmp_path))
    window.remove_page()
    ((message, _style),) = answers
    assert message == "Remove page 1 from this document?" and "Recycle Bin" not in message
    assert len(window.pages) == 1 and recycled == []
    assert window.said[-1] == "Page removed. Undo is available."


def test_a_page_from_a_picture_file_offers_the_recycle_bin(tmp_path, selfie, answers, recycled):
    window = Window(pages(tmp_path, str(selfie)))
    window.remove_page()
    ((message, style),) = answers
    assert "Selfie 2026-12-08 13-47-23.jpg" in message and "Recycle Bin" in message
    assert style & wx.CANCEL and style & wx.CANCEL_DEFAULT  # Enter alone changes nothing
    assert recycled == [selfie]
    assert "sent to the Recycle Bin" in window.said[-1]


def test_no_keeps_the_picture_file_and_cancel_keeps_both(tmp_path, selfie, answers, recycled):
    answers.answer = wx.NO
    window = Window(pages(tmp_path, str(selfie)))
    window.remove_page()
    assert len(window.pages) == 1 and recycled == []
    answers.answer = wx.CANCEL
    window = Window(pages(tmp_path, str(selfie)))
    window.remove_page()
    assert len(window.pages) == 2 and recycled == []


def test_with_asking_off_delete_removes_at_once_and_keeps_the_file(
    tmp_path, selfie, answers, recycled
):
    window = Window(pages(tmp_path, str(selfie)), ScanOptions(ask_before_removing=False))
    window.remove_page()
    assert answers == [] and len(window.pages) == 1 and recycled == []


def test_with_asking_off_the_file_setting_sends_it_to_the_recycle_bin(
    tmp_path, selfie, answers, recycled
):
    options = ScanOptions(ask_before_removing=False, remove_picture_files=True)
    window = Window(pages(tmp_path, str(selfie)), options)
    window.remove_page()
    assert answers == [] and recycled == [selfie]


def test_undo_brings_the_page_back(tmp_path, answers, recycled):
    window = Window(pages(tmp_path))
    first = window.pages[0]
    window.remove_page()
    window.undo[-1]()
    assert window.pages[0] is first and window.said[-1] == "Removed page restored."


def test_a_file_another_page_came_from_or_that_is_gone_is_not_offered(tmp_path, selfie):
    twice = [
        ScanPage(tmp_path / "1.png", source_file=str(selfie)),
        ScanPage(tmp_path / "2.png", source_file=str(selfie)),
    ]
    window = Window(twice)
    assert window.picture_file_of(window.pages[0]) is None
    gone = ScanPage(tmp_path / "3.png", source_file=str(tmp_path / "missing.jpg"))
    assert Window([gone]).picture_file_of(gone) is None


def test_a_file_that_could_not_be_deleted_is_said(tmp_path, selfie, answers, monkeypatch):
    from quill.platform.windows import recycle_bin

    monkeypatch.setattr(recycle_bin, "send_to_recycle_bin", lambda path: False)
    window = Window(pages(tmp_path, str(selfie)))
    window.remove_page()
    assert window.said[-1].endswith("could not be deleted and is still there.")


def test_delete_in_the_page_list_removes_the_page(monkeypatch):
    """Del is the Edit menu's accelerator, so it arrives as Edit > Delete, never
    as a key in the page list (the built copy proved a key handler there never
    ran, 2026-12-08). Edit > Delete with the page list focused removes the page;
    in a text box it still deletes forward."""
    from quill.apps import scan_edit
    from quill.apps.scan_edit import EditCommands

    removed, deleted = [], []
    page_list, text_box = object(), object()

    class Holder(EditCommands):
        current = "a page"

        def __init__(self):
            self.page_list = page_list

        def remove_page(self):
            removed.append(True)

        def edit_text(self, key):
            deleted.append(key)

    holder = Holder()
    focus = {"now": page_list, "text": None}
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: focus["now"]))
    monkeypatch.setattr(scan_edit, "focused_text", lambda: focus["text"])
    rows = {key: handler for key, _label, handler in filter(None, holder.edit_commands())}
    rows["edit_delete"]()
    assert removed == [True] and deleted == []
    focus["now"] = focus["text"] = text_box
    rows["edit_delete"]()
    assert removed == [True] and deleted == ["edit_delete"]
    focus["now"], focus["text"] = None, None  # somewhere else: nothing happens
    rows["edit_delete"]()
    assert removed == [True] and deleted == ["edit_delete"]


def test_files_scan_made_for_itself_are_never_offered(tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path / "temp"))
    (tmp_path / "temp").mkdir()
    assert scan_inbox._scan_made(tmp_path / "temp" / "quill-scan-camera" / "camera-1.png")
    assert not scan_inbox._scan_made(tmp_path / "Pictures" / "Selfie.jpg")


def test_the_picture_file_is_kept_with_a_saved_session(tmp_path):
    from PIL import Image

    from quill.io.scanning import session

    image = tmp_path / "page.png"
    Image.new("RGB", (8, 8), "white").save(image)
    page = ScanPage(image, source_file=r"C:\Users\someone\Pictures\Selfies\Selfie.jpg")
    saved = tmp_path / "doc.qscan"
    session.write_session(saved, [page], 0)
    (tmp_path / "out").mkdir()
    loaded, _current = session.read_session(saved, tmp_path / "out")
    assert loaded[0].source_file == page.source_file
