"""Batch reading reports barcodes and QR codes as F5 does (2026-12-09).

Pictures added from the Batch menu, and pages read in the background, are read
by ScanInbox.batch_ocr rather than recognize_page; the first real-app check of
barcode reading found the codes missing there.
"""

from concurrent.futures import Future
from pathlib import Path

from quill.apps import scan_inbox
from quill.io.ocr import OcrResult
from quill.io.scanning.barcodes import Code
from quill.io.scanning.document import ScanPage
from quill.io.scanning.recognition import Preferences


def inline(task, callback):
    future = Future()
    try:
        future.set_result(task())
    except Exception as error:  # noqa: BLE001 - delivered like the pool does
        future.set_exception(error)
    callback(future)


class Window(scan_inbox.ScanInbox):
    def __init__(self, tmp_path, count=1):
        self.pages = [ScanPage(Path(tmp_path / f"page{i}.png")) for i in range(count)]
        self.current = None
        self.ocr = Preferences()
        self.busy, self.ocr_cancel, self.unsaved, self.said = False, None, False, []
        self.worker = inline

    def read_working_page(self, record, turns, prefs, stop):
        return OcrResult(text="Dear Sam", engine="x", lines=[])

    def finish(self, message):
        self.busy = False
        self.said.append(message)

    say = finish

    def update(self):
        pass


QR = Code("QR code", "https://example.org/pay")


def test_a_batch_page_with_a_code_keeps_it_as_a_note_and_the_batch_says_so(tmp_path, monkeypatch):
    found = {"page0.png": (QR,), "page1.png": ()}
    monkeypatch.setattr(scan_inbox, "read_codes", lambda picture: found[Path(picture).name])
    window = Window(tmp_path, count=2)
    window.batch_ocr(choose=False)
    first, second = window.pages
    assert first.notes == ("QR code: https://example.org/pay",) and second.notes == ()
    assert first.corrected == "Dear Sam"
    assert window.said[-1].endswith(
        " 1 page has barcodes or QR codes; Page information shows them."
    )


def test_background_reading_says_so_too_and_reading_again_does_not_double_the_note(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(scan_inbox, "read_codes", lambda picture: (QR,))
    window = Window(tmp_path)
    window.batch_ocr(choose=False, quiet=True)
    assert window.said[-1] == (
        "Read 1 waiting page in the background. 1 page has barcodes or QR codes; "
        "Page information shows them."
    )
    page = window.pages[0]
    page.problem, page.attempted = "again", False
    window.batch_ocr(choose=False)
    assert page.notes == ("QR code: https://example.org/pay",)


def test_a_batch_without_codes_says_nothing_about_them(tmp_path, monkeypatch):
    monkeypatch.setattr(scan_inbox, "read_codes", lambda picture: ())
    window = Window(tmp_path)
    window.batch_ocr(choose=False)
    assert "barcode" not in window.said[-1]


def test_a_sensitive_card_side_is_never_decoded_in_a_batch(tmp_path, monkeypatch):
    def refuse(picture):
        raise AssertionError("decoded a card side")

    monkeypatch.setattr(scan_inbox, "read_codes", refuse)
    window = Window(tmp_path)
    window.pages[0].pair_id = "card-1"
    window.batch_ocr(choose=False)
    assert window.pages[0].corrected == "Dear Sam"


def test_explicit_noncontiguous_batch_retry_preserves_existing_text(tmp_path, monkeypatch):
    monkeypatch.setattr(scan_inbox, "read_codes", lambda _picture: ())
    monkeypatch.setattr(scan_inbox, "select_pages", lambda *_a, **_kw: (0, 2))
    window = Window(tmp_path, count=3)
    first, middle, last = window.pages
    first.recognize("Old OCR")
    first.corrected, first.edited = "My corrections", True
    last.recognize("Last raw")
    last.corrected = "Last corrected"
    window.batch_ocr(choose=True)
    assert first.original == "Old OCR"
    assert first.corrected == "My corrections"
    assert first.candidate == "Dear Sam"
    assert last.original == "Last raw"
    assert last.corrected == "Last corrected"
    assert last.candidate == "Dear Sam"
    assert not middle.attempted and middle.candidate is None


def test_explicit_batch_refuses_changed_snapshot(tmp_path, monkeypatch):
    window = Window(tmp_path, count=3)

    def choose(*_args, **_kwargs):
        window.pages.reverse()
        return (0, 2)

    monkeypatch.setattr(scan_inbox, "select_pages", choose)
    window.batch_ocr(choose=True)
    assert all(not page.attempted for page in window.pages)
    assert window.said[-1] == "The pages changed. Select pages again."


def test_first_ocr_on_edited_waiting_page_keeps_correction_and_sets_original(tmp_path, monkeypatch):
    monkeypatch.setattr(scan_inbox, "read_codes", lambda _picture: ())
    window = Window(tmp_path)
    page = window.pages[0]
    page.corrected, page.edited = "My correction", True
    assert not page.attempted and not page.original
    window.batch_ocr(choose=False)
    assert page.attempted and page.original == "Dear Sam"
    assert page.corrected == "My correction"
    assert page.candidate is None
