"""Suggested names and folders, and Open in QUILL with its installed check (qs.md stage 7)."""

from pathlib import Path

from quill.apps import scan_afterwards
from quill.io.scanning.document import ScanPage

BILL = "Consumers Energy\nStatement date December 1, 2026\nAmount due $84.12\n"


class Window(scan_afterwards.ScanAfterwards):
    def __init__(self, tmp_path, *texts):
        self.settings_path = tmp_path / "QUILL Scan" / "scanner.json"
        self.settings_path.parent.mkdir(parents=True)
        self.pages, self.said = [], []
        for text in texts:
            page = ScanPage(Path("p.png"))
            page.recognize(text)
            self.pages.append(page)

    def say(self, message):
        self.said.append(message)


def test_the_name_comes_from_the_summary_and_the_folder_is_remembered_by_kind(tmp_path):
    window = Window(tmp_path, BILL)
    assert window.suggested_file(".pdf").endswith(" Consumers Energy bill.pdf")
    assert window.suggested_folder() == ""
    bills = tmp_path / "Bills"
    bills.mkdir()
    window.remember_folder(bills / "x.pdf")
    assert window.suggested_folder() == str(bills)
    letters = Window(tmp_path / "other", "Dear reader,\nHello.")
    assert letters.suggested_folder() == ""


def test_open_in_quill_writes_every_page_and_names_the_editor(tmp_path, monkeypatch):
    window = Window(tmp_path, BILL, "", "Page three")
    opened = []
    monkeypatch.setattr(window, "open_with_editor", lambda path: opened.append(path) or "QUILL")
    window.open_in_quill()
    assert window.said == ["Opening 2 pages in QUILL."]
    assert opened[0].read_text(encoding="utf-8") == BILL.strip() + "\n\nPage three"


def test_without_quill_the_text_still_opens_and_says_where_to_get_it(tmp_path, monkeypatch):
    window = Window(tmp_path, "Hello")
    monkeypatch.setattr(window, "open_with_editor", lambda path: "")
    monkeypatch.setattr(window, "open_with_default", lambda path: True)
    window.open_in_quill()
    assert window.said == [
        "QUILL is not installed, so 1 page opened in your text editor. " + scan_afterwards.GET_QUILL
    ]


def test_nothing_to_open(tmp_path):
    window = Window(tmp_path)
    window.open_in_quill()
    assert window.said == ["There is no text yet to open. Scan and read a page first."]


def test_the_label_names_what_is_installed():
    assert scan_afterwards.open_label("QUILL Lite") == "Open in &QUILL Lite\tCtrl+Shift+Q"
    assert scan_afterwards.open_label("") == "Open in &QUILL\tCtrl+Shift+Q"


def test_ctrl_s_saves_the_selected_page_and_says_which(tmp_path, monkeypatch):
    """Ctrl+S saves the selected page only, so everything about it says so: the
    name suggested comes from that page (it came from page 1), the dialog's
    title and the sentence afterwards name it (it said "Recognized text saved.")."""
    import wx

    letter = "Dear reader,\nThe meeting is on Friday.\n"
    window = Window(tmp_path, BILL, "", letter)
    window.current = window.pages[2]
    target = tmp_path / "chosen.txt"
    asked = {}

    class Dialog:
        def __init__(self, parent, title, **kwargs):
            asked.update(kwargs, title=title)

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return False

        def GetPath(self):  # noqa: N802 - wx's name
            return str(target)

    monkeypatch.setattr(scan_afterwards.wx, "FileDialog", Dialog)
    monkeypatch.setattr(scan_afterwards, "show_modal_dialog", lambda dialog, label: wx.ID_OK)
    assert window.save(False) == target
    assert target.read_text(encoding="utf-8") == letter
    assert asked["title"] == "Save page 3 text"
    assert asked["defaultFile"].endswith(" letter page 3.txt")
    assert "Consumers" not in asked["defaultFile"]
    assert window.said == ["Page 3 text saved."]

    # A page with nothing to summarize is still named for its number.
    window.current = window.pages[1]
    window.said.clear()
    window.save(False)
    assert asked["defaultFile"].endswith(" Scanned page 2.txt")
    assert window.said == ["Page 2 text saved."]


def test_the_menu_row_says_it_saves_the_page():
    import inspect

    from quill.apps.scan_menu_table import ScanMenus

    source = inspect.getsource(ScanMenus.menu_table)
    assert '("text", "Save page &text...' in source and "Save &text" not in source
