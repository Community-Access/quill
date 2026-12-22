"""Pages that arrive: PDFs, the phone folder, page rows and Page information (qs.md stage 8)."""

import json
from pathlib import Path

import pytest
from PIL import Image

from quill.apps import scan_arrivals
from quill.io.ocr import OcrLine, OcrResult
from quill.io.scanning import inbox
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.document import ScanPage


def picture(path, size=(200, 300)):
    Image.new("RGB", size, "white").save(path)
    return path


def test_pictures_pass_through_and_other_files_are_refused(tmp_path):
    shot = picture(tmp_path / "shot.png")
    assert inbox.accepted(shot)
    assert inbox.accepted(Path("IMG_0001.HEIC"))
    assert not inbox.accepted(Path("notes.docx"))
    [incoming] = inbox.expand([shot], tmp_path / "work")
    assert incoming.picture == shot and incoming.text == ""


def test_a_pdf_becomes_one_page_each_with_its_own_text(tmp_path):
    pytest.importorskip("pypdfium2")
    fitz = pytest.importorskip("fitz")
    source = tmp_path / "letter.pdf"
    document = fitz.open()
    words = "Dear reader, this page already has more than enough text of its own."
    document.new_page().insert_text((72, 72), words)
    document.new_page()
    document.save(source)
    document.close()
    pages = inbox.expand([source], tmp_path / "work")
    assert [p.name for p in pages] == ["letter.pdf, page 1", "letter.pdf, page 2"]
    assert pages[0].text.startswith("Dear reader") and pages[1].text == ""
    assert all(p.picture.exists() for p in pages)


def test_a_bmp_screenshot_imports_as_png(tmp_path):
    shot = picture(tmp_path / "shot.bmp")
    target = tmp_path / "page.png"
    inbox.import_image(shot, target, 10**8)
    with Image.open(target) as saved:
        assert saved.format == "PNG"


def read_page(tmp_path, text="Consumers Energy\nAmount due $84.12", confidences=(95, 40)):
    page = ScanPage(picture(tmp_path / "p.png"))
    page.recognize(text)
    lines = [OcrLine(t, c) for t, c in zip(text.splitlines(), confidences, strict=False)]
    result = OcrResult(text=text, engine="x", lines=lines)
    page.reading = ScanRecognition.from_result("windows", result, elapsed_ms=1500)
    return page


def test_page_rows_say_the_chosen_items_in_order(tmp_path):
    page = read_page(tmp_path)
    page.summary = "Bill from Consumers Energy."
    assert scan_arrivals.page_row(page, 3, ()) == "Page 3"
    assert scan_arrivals.page_row(page, 3, ("status",)) == "Page 3, read"
    row = scan_arrivals.page_row(page, 3, ("check", "summary", "first", "confidence"))
    assert (
        row == "Page 3, 1 line to check, Bill from Consumers Energy, Consumers Energy, 68 percent"
    )
    waiting = ScanPage(Path("w.png"))
    assert scan_arrivals.page_row(waiting, 1, ("status", "confidence")) == "Page 1, not read"


def test_page_information_lists_what_is_known(tmp_path):
    page = read_page(tmp_path)
    page.notes = ("The page was upside down, so Scan turned it.",)
    text = scan_arrivals.page_information(page, 2)
    assert text.splitlines()[:2] == ["Page 2", "Picture: 200 by 300 pixels, PNG"]
    assert "Read by: Windows OCR" in text
    assert "Lines to check: 1" in text
    assert "Reading took: 1.5 seconds" in text
    assert "Note: The page was upside down, so Scan turned it." in text


class Phone(scan_arrivals.ScanArrivals):
    def __init__(self, tmp_path):
        self.settings_path = tmp_path / "settings" / "scanner.json"
        self.settings_path.parent.mkdir()
        self.busy, self.added, self.messages = False, [], []
        self.pending = None

    def say(self, message):
        self.messages.append(message)

    def add_pictures(self, paths, origin="", completed=None):
        self.added.append(([p.name for p in paths], origin))
        self.pending = completed
        return True


def test_only_new_pictures_in_the_phone_folder_become_pages(tmp_path):
    folder = tmp_path / "Camera Roll"
    folder.mkdir()
    picture(folder / "old.jpg")
    window = Phone(tmp_path)
    window.save_phone_settings({"folder": str(folder), "seen": ["old.jpg"]})
    window.check_phone_folder()
    assert window.added == []
    picture(folder / "new.heic.png")
    (folder / "notes.txt").write_text("x", encoding="utf-8")
    window.check_phone_folder()
    assert window.added == []
    window.check_phone_folder()
    assert window.added == [(["new.heic.png"], "from your phone folder")]
    window.check_phone_folder()
    assert len(window.added) == 1
    saved = json.loads(window.phone_path().read_text(encoding="utf-8"))
    assert saved["seen"] == ["old.jpg"]
    window.pending(True)
    window.check_phone_folder()
    assert len(window.added) == 1
    saved = json.loads(window.phone_path().read_text(encoding="utf-8"))
    assert saved["seen"] == ["new.heic.png", "old.jpg"]


def test_a_busy_window_leaves_the_phone_folder_for_later(tmp_path):
    folder = tmp_path / "Camera Roll"
    folder.mkdir()
    window = Phone(tmp_path)
    window.save_phone_settings({"folder": str(folder), "seen": []})
    picture(folder / "a.jpg")
    window.busy = True
    window.check_phone_folder()
    assert window.added == []
    window.busy = False
    window.check_phone_folder()
    assert window.added == []
    window.check_phone_folder()
    assert window.added == [(["a.jpg"], "from your phone folder")]


def test_failed_phone_import_is_not_seen_or_automatically_retried(tmp_path):
    folder = tmp_path / "Camera Roll"
    folder.mkdir()
    window = Phone(tmp_path)
    window.save_phone_settings({"folder": str(folder), "seen": []})
    picture(folder / "page.jpg")
    window.check_phone_folder()
    window.check_phone_folder()
    window.pending(False)
    saved = json.loads(window.phone_path().read_text(encoding="utf-8"))
    assert saved["seen"] == [] and "page.jpg" in saved["blocked"]
    window.check_phone_folder()
    assert len(window.added) == 1
    assert "Review any retained pages" in window.messages[-1]
    Image.new("RGB", (210, 310), "black").save(folder / "page.jpg")
    window.check_phone_folder()
    window.check_phone_folder()
    assert len(window.added) == 1


def test_phone_folder_detects_changed_file_without_duplicating_unchanged(tmp_path):
    folder = tmp_path / "Camera Roll"
    folder.mkdir()
    window = Phone(tmp_path)
    window.save_phone_settings({"folder": str(folder), "seen": []})
    source = picture(folder / "page.png")
    window.check_phone_folder()
    window.check_phone_folder()
    window.pending(True)
    window.check_phone_folder()
    assert len(window.added) == 1
    Image.new("RGB", (210, 310), "black").save(source)
    window.check_phone_folder()
    assert len(window.added) == 1
    window.check_phone_folder()
    assert len(window.added) == 2


def test_unavailable_phone_folder_reports_once_and_keeps_settings(tmp_path):
    folder = tmp_path / "missing"
    window = Phone(tmp_path)
    window.save_phone_settings({"folder": str(folder), "seen": []})
    window.check_phone_folder()
    window.check_phone_folder()
    assert len(window.messages) == 1 and "unavailable" in window.messages[0]
    assert json.loads(window.phone_path().read_text())["folder"] == str(folder)


def test_phone_settings_failure_does_not_repeat_import_during_session(tmp_path, monkeypatch):
    folder = tmp_path / "Camera Roll"
    folder.mkdir()
    window = Phone(tmp_path)
    window.save_phone_settings({"folder": str(folder), "seen": []})
    picture(folder / "page.jpg")
    window.check_phone_folder()
    window.check_phone_folder()
    monkeypatch.setattr(window, "save_phone_settings", lambda _data: False)
    window.pending(True)
    window.check_phone_folder()
    window.check_phone_folder()
    assert len(window.added) == 1
    assert "not saved" in window.messages[-1]
