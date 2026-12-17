"""Add a folder in the window: one question, Do not ask again, one sentence (2026-12-09)."""

from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from quill.apps import scan_folders, scan_inbox
from quill.io.scanning.options import ScanOptions


def inline(task, callback):
    future = Future()
    try:
        future.set_result(task())
    except Exception as error:  # noqa: BLE001 - delivered like the pool does
        future.set_exception(error)
    callback(future)


class Rows:
    def __init__(self):
        self.rows = []

    def Append(self, row):  # noqa: N802 - wx's name
        self.rows.append(row)


class Window(scan_inbox.ScanInbox):
    def __init__(self, tmp_path, options=None):
        self.pages, self.current, self.said = [], None, []
        self.options = options or ScanOptions(read_after_scan=False)
        self.options_path = tmp_path / "options.json"
        self.storage = SimpleNamespace(name=str(tmp_path / "store"))
        Path(self.storage.name).mkdir()
        self.page_list = Rows()
        self.busy, self.ocr_cancel, self.unsaved = False, None, False
        self.worker = inline

    def select_page(self, index):
        self.current = self.pages[index]

    def finish(self, message):
        self.busy = False
        self.said.append(message)

    say = finish


def picture(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (60, 80), "white").save(path)
    return path


@pytest.fixture
def letters(tmp_path):
    root = tmp_path / "Letters"
    picture(root / "page 2.png")
    picture(root / "page 10.png")
    picture(root / "2024" / "old.png")
    (root / "notes.txt").write_text("x")
    return root


def answer(monkeypatch, include, keep=False):
    asked = []

    def ask(window, name, show=None):
        asked.append(name)
        return include, keep

    monkeypatch.setattr(scan_folders, "ask_subfolders", ask)
    monkeypatch.setattr(scan_folders.FolderChoice.__init__, "__defaults__", (ask,))
    return asked


def test_a_folder_is_added_in_order_after_one_question(tmp_path, letters, monkeypatch):
    asked = answer(monkeypatch, include=False)
    window = Window(tmp_path)
    window.add_pictures([letters], "from the clipboard")
    assert asked == ["Letters"] and len(window.pages) == 2
    assert [Path(p.source_file).name for p in window.pages] == ["page 2.png", "page 10.png"]
    assert window.said[-1] == (
        "Added 2 pages from the folder Letters. "
        "1 file was not a picture, PDF or Kurzweil document and was skipped."
    )


def test_yes_adds_the_folders_inside_and_do_not_ask_again_is_kept(tmp_path, letters, monkeypatch):
    asked = answer(monkeypatch, include=True, keep=True)
    window = Window(tmp_path)
    window.add_pictures([letters], "by drop")
    assert len(window.pages) == 3
    assert window.said[-1].endswith(scan_folders.KEPT)
    saved = ScanOptions.load(window.options_path)
    assert not saved.ask_about_subfolders and saved.include_subfolders
    window.add_pictures([letters], "by drop")  # not asked again; the kept answer holds
    assert asked == ["Letters"] and len(window.pages) == 6


def test_cancel_adds_nothing(tmp_path, letters, monkeypatch):
    def cancel(window, name, show=None):
        raise scan_folders.Cancelled

    monkeypatch.setattr(scan_folders.FolderChoice.__init__, "__defaults__", (cancel,))
    window = Window(tmp_path)
    assert window.add_pictures([letters]) is False
    assert window.pages == [] and window.said == ["Nothing added."]


def test_an_empty_folder_and_a_lone_document_say_why(tmp_path):
    empty = tmp_path / "Empty"
    empty.mkdir()
    (empty / "a.docx").write_text("x")
    window = Window(tmp_path)
    window.add_pictures([empty])
    assert (
        window.said[-1]
        == "The folder Empty has no pictures, PDFs or Kurzweil documents Scan can read."
    )
    window.add_pictures([empty / "a.docx"])
    assert window.said[-1] == "Those are not pictures, PDFs or Kurzweil documents Scan can read."


def test_a_mix_of_pictures_and_a_document_says_what_was_skipped(tmp_path):
    one = picture(tmp_path / "one.png")
    window = Window(tmp_path)
    window.add_pictures([one, tmp_path / "letter.docx"], "by drop")
    assert (
        window.said[-1] == "Added 1 page by drop. "
        "1 file was not a picture, PDF or Kurzweil document and was skipped."
    )


def test_the_question_is_yes_no_cancel_defaulting_to_no_with_the_box_unticked(monkeypatch):
    import wx

    made = {}

    class Box:
        def __init__(self, parent, message, title, style):
            made.update(message=message, title=title, style=style)

        def ShowCheckBox(self, label, checked):  # noqa: N802 - wx's name
            made["box"] = (label, checked)

        def IsCheckBoxChecked(self):  # noqa: N802 - wx's name
            return True

        def Destroy(self):  # noqa: N802 - wx's name
            made["destroyed"] = True

    monkeypatch.setattr(wx, "RichMessageDialog", Box)
    include, keep = scan_folders.ask_subfolders(None, "Letters", show=lambda box, title: wx.ID_NO)
    assert (include, keep) == (False, True)
    assert made["style"] & wx.NO_DEFAULT and made["style"] & wx.CANCEL
    assert made["box"] == ("&Do not ask again", False) and made["destroyed"]
    assert made["message"].startswith("Letters has folders inside it with files Scan can read too.")
    with pytest.raises(scan_folders.Cancelled):
        scan_folders.ask_subfolders(None, "Letters", show=lambda box, title: wx.ID_CANCEL)
