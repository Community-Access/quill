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
