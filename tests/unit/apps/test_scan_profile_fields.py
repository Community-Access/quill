"""A scanner profile's saved choices are applied, or no longer offered (#5103).

Four fields were saved and never used. Now the recognition task chooses how a
page is finished (summary first, column order), Detect and review tables says
when a read page holds a table, Flag and omit blank pages drops a page that
looked blank and read empty, and the Archive profile's searchable PDF is
offered on the flatbed path too. Original image format could not be applied
soundly -- a session stores its pictures as PNG -- so it is no longer offered.
"""

from __future__ import annotations

import json
from dataclasses import fields, replace

import pytest

from quill.apps import scan_reading
from quill.io.ocr import OcrLine, OcrResult
from quill.io.scanning.document import ScanPage
from quill.io.scanning.models import RAPIDOCR_V6_ID
from quill.io.scanning.options import ScanOptions
from quill.io.scanning.scanner_profiles import (
    TASK_READING,
    TASKS,
    ScannerProfile,
    builtin_profiles,
    load_profiles,
    task_reading,
)
from tests.unit.apps.test_scan_reading import Window, drawn
from tests.wx_session import patch_call_after

BILL = "Consumers Energy\nStatement date December 1, 2026\nAmount due $84.12"


@pytest.fixture
def ready(monkeypatch):
    monkeypatch.setattr(scan_reading, "available_engines", lambda prefs: (RAPIDOCR_V6_ID,))


def boxed(text, left, top, right):
    return OcrLine(text, 95, (left, top, right, top + 20))


def two_columns():
    lines = [boxed("Town News", 100, 20, 900)]
    for row in range(3):
        lines.append(boxed(f"left {row}", 100, 100 + row * 30, 480))
        lines.append(boxed(f"right {row}", 540, 100 + row * 30, 900))
    return OcrResult(text="\n".join(line.text for line in lines), engine="x", lines=lines)


def read_with(tmp_path, result, profile, options=None):
    window = Window(tmp_path, {RAPIDOCR_V6_ID: result}, options or ScanOptions(auto_turn=False))
    window.active_scan_profile = profile
    window.recognize_page(window.current)
    return window


# -- task ---------------------------------------------------------------------- #


def test_every_task_has_a_reading():
    assert set(TASK_READING) == set(TASKS)
    assert task_reading(None) == TASK_READING["general"]


def test_a_receipt_task_says_its_summary_even_with_summaries_off(tmp_path, ready):
    lines = [OcrLine(line, 95) for line in BILL.split("\n")]
    result = OcrResult(text=BILL, engine="x", lines=lines)
    quiet = ScanOptions(auto_turn=False, summary_first=False)
    general = read_with(tmp_path, result, ScannerProfile("Plain"), quiet)
    assert general.current.summary == ""
    receipt = read_with(tmp_path, result, ScannerProfile("Till", task="receipt"), quiet)
    assert receipt.current.summary.startswith("Bill from Consumers Energy")
    assert receipt.said[-1].startswith("Page 1 ready to read. Bill from Consumers Energy")


def test_a_book_task_says_no_summary_of_a_page_that_reads_like_a_bill(tmp_path, ready):
    lines = [OcrLine(line, 95) for line in BILL.split("\n")]
    result = OcrResult(text=BILL, engine="x", lines=lines)
    book = read_with(tmp_path, result, ScannerProfile("Novel", task="book"))
    assert book.current.summary == ""
    assert book.said[-1] == "Page 1 ready to read."


def test_a_financial_task_keeps_lines_in_order_where_general_reads_columns(tmp_path, ready):
    general = read_with(tmp_path, two_columns(), ScannerProfile("Plain"))
    assert general.current.corrected.splitlines()[1] == "left 0 left 1 left 2"
    assert "Two columns, read left column first." in general.said[-1]
    statement = read_with(tmp_path, two_columns(), ScannerProfile("Bank", task="financial"))
    assert statement.current.corrected.splitlines()[:3] == ["Town News", "left 0", "right 0"]
    assert "Two columns" not in statement.said[-1]


# -- tables -------------------------------------------------------------------- #


def table_result():
    lines = []
    for row, (item, amount) in enumerate((("Item", "Amount"), ("Gas", "$12"), ("Water", "$9"))):
        lines.append(boxed(item, 100, 100 + row * 40, 300))
        lines.append(boxed(amount, 600, 100 + row * 40, 800))
    return OcrResult(text="\n".join(line.text for line in lines), engine="x", lines=lines)


def test_detect_and_review_tables_says_a_table_was_found_and_notes_it(tmp_path, ready):
    profile = ScannerProfile("Bills", task="financial", tables=True)
    window = read_with(tmp_path, table_result(), profile)
    assert scan_reading.TABLE_FOUND in window.said[-1]
    assert scan_reading.TABLE_FOUND in window.current.notes


def test_with_tables_off_nothing_is_said_about_a_table(tmp_path, ready):
    window = read_with(
        tmp_path, table_result(), ScannerProfile("Bills", task="financial", tables=False)
    )
    assert scan_reading.TABLE_FOUND not in window.said[-1]
    assert scan_reading.TABLE_FOUND not in window.current.notes


def test_without_a_profile_reading_says_nothing_about_tables(tmp_path, ready):
    window = read_with(tmp_path, table_result(), None)
    assert scan_reading.TABLE_FOUND not in window.said[-1]


# -- remove_blank -------------------------------------------------------------- #


def blank_window(tmp_path, profile):
    options = ScanOptions(auto_turn=False, skip_blank=False)
    window = Window(tmp_path, {RAPIDOCR_V6_ID: OcrResult(text="", engine="x", lines=[])}, options)
    window.active_scan_profile = profile
    blank = ScanPage(drawn(tmp_path, "white.png", False))
    window.pages = [ScanPage(drawn(tmp_path, "inked.png")), blank]
    window.current = window.pages[0]
    removed, remembered = [], []
    window.remove_record = lambda page: (removed.append(page), window.pages.remove(page))
    window.remember = remembered.append
    window.redraw_pages = lambda page: None
    return window, blank, removed, remembered


def test_flag_and_omit_drops_a_page_that_looked_blank_and_read_empty(tmp_path, ready):
    profile = ScannerProfile("Stack", skip_blank=False, remove_blank=True)
    window, blank, removed, remembered = blank_window(tmp_path, profile)
    window.recognize_page(blank)
    assert window.asked == [RAPIDOCR_V6_ID], "it was read first, in case of faint writing"
    assert removed == [blank] and window.pages == [window.current]
    assert window.said[-1] == (
        "Page 2 looked blank and no text was found, so Scan omitted it. "
        "Page, Arrange, Undo last arrangement brings it back."
    )
    remembered[0]()
    assert window.pages[1] is blank
    assert window.said[-1] == "Blank page 2 brought back."


def test_without_flag_and_omit_the_empty_blank_page_stays(tmp_path, ready):
    profile = ScannerProfile("Stack", skip_blank=False, remove_blank=False)
    window, blank, removed, _remembered = blank_window(tmp_path, profile)
    window.recognize_page(blank)
    assert removed == [] and blank in window.pages
    assert window.said[-1].startswith("Page 2. Image retained. No text recognized.")


def test_flag_and_omit_keeps_a_blank_looking_page_that_had_text(tmp_path, ready):
    profile = ScannerProfile("Stack", skip_blank=False, remove_blank=True)
    window, blank, removed, _remembered = blank_window(tmp_path, profile)
    window.table = {
        RAPIDOCR_V6_ID: OcrResult(text="faint", engine="x", lines=[OcrLine("faint", 90)])
    }
    window.recognize_page(blank)
    assert removed == [] and blank.corrected == "faint"


# -- original_format ------------------------------------------------------------ #


def test_original_format_is_no_longer_a_profile_choice(tmp_path):
    assert "original_format" not in {field.name for field in fields(ScannerProfile)}
    # A profile saved by an earlier build still loads; the old key is ignored.
    saved = ScannerProfile("Older").as_json() | {"original_format": "jpeg"}
    (tmp_path / "profile-Older.json").write_text(json.dumps(saved), encoding="utf-8")
    assert load_profiles(tmp_path) == (ScannerProfile("Older"),)


def test_the_profile_window_offers_task_tables_and_blank_pages_but_no_image_format(
    wx_session_app, monkeypatch
):
    import wx

    from quill.apps import scan_profiles

    names = []

    def look(dialog, _title):
        def walk(window):
            for child in window.GetChildren():
                names.append(child.GetName())
                walk(child)

        walk(dialog)
        return wx.ID_CANCEL

    monkeypatch.setattr(scan_profiles, "show_modal_dialog", look)
    frame = wx.Frame(None)
    try:
        host = scan_profiles.ScanProfileCommands()
        assert host._edit_scanner_profile(frame, ScannerProfile("Mine")) is None
    finally:
        frame.Destroy()
    assert "Recognition task" in names
    assert "Detect and review tables" in names
    assert "Flag and omit blank pages" in names
    assert "Original image format" not in names


# -- searchable_pdf on the flatbed ----------------------------------------------- #


class Choice:
    def __init__(self):
        self.selection = 0

    def GetSelection(self):  # noqa: N802 - wx's name
        return self.selection

    def SetSelection(self, index):  # noqa: N802 - wx's name
        self.selection = index


@pytest.fixture
def flatbed(monkeypatch, tmp_path):
    from quill.apps.scan import ScanWindow
    from quill.apps.scan_profiles import ScanProfileCommands

    later = []
    patch_call_after(monkeypatch, lambda fn, *args: later.append((fn, args)))

    class Host(ScanProfileCommands):
        finish = ScanWindow.finish

        def __init__(self):
            self.pages, self.busy, self.closed, self.handle = [], False, False, None
            self.devices = [("Flatbed", "device", "source")]
            self.scanners = Choice()
            self.said, self.pdfs, self.scans = [], 0, []
            self.image = tmp_path / "page.png"

        def scan(self, recognize, book=False):
            self.busy = True
            self.scans.append((recognize, book))

        def hold_or_say(self, message):
            self.said.append(message)

        def say(self, message):
            self.said.append(message)

        def export_pdf(self):
            self.pdfs += 1

        def stored_and_read(self, count=1):
            """The flatbed's page is stored and read, and its last sentence said."""
            self.pages.extend(ScanPage(self.image) for _ in range(count))
            self.finish("Page ready to read.")

        def run_later(self):
            while later:
                fn, args = later.pop(0)
                fn(*args)

    return Host()


def archive():
    return next(profile for profile in builtin_profiles() if profile.name == "Archive")


def test_the_archive_profile_offers_a_pdf_after_a_flatbed_scan(flatbed):
    profile = archive()
    assert profile.kind == "archive" and profile.searchable_pdf
    flatbed.run_scanner_profile(profile)
    assert flatbed.scans == [(True, False)], "Archive scans the flatbed and reads the page"
    assert flatbed.pdfs == 0, "nothing is offered before the page is done"
    flatbed.stored_and_read()
    flatbed.run_later()
    assert flatbed.pdfs == 1
    flatbed.finish("Something later.")
    flatbed.run_later()
    assert flatbed.pdfs == 1, "offered once"


def test_the_offer_waits_while_more_work_runs(flatbed):
    flatbed.run_scanner_profile(replace(archive(), kind="book"))
    flatbed.stored_and_read(count=2)  # a spread split in two...
    flatbed.busy = True  # ...whose pages are now being read
    flatbed.run_later()
    assert flatbed.pdfs == 0
    flatbed.finish("Batch ended.")
    flatbed.run_later()
    assert flatbed.pdfs == 1


def test_no_pdf_is_offered_when_the_scan_kept_no_page(flatbed):
    flatbed.run_scanner_profile(archive())
    flatbed.finish("The scanner did not answer.")
    flatbed.run_later()
    assert flatbed.pdfs == 0
    flatbed.stored_and_read()  # a later, unrelated page
    flatbed.run_later()
    assert flatbed.pdfs == 0


def test_a_profile_without_the_pdf_choice_offers_nothing(flatbed):
    flatbed.run_scanner_profile(replace(archive(), searchable_pdf=False))
    flatbed.stored_and_read()
    flatbed.run_later()
    assert flatbed.pdfs == 0
