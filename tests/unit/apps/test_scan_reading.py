"""QUILL Scan reads a page, says one sentence about it, and keeps the reading (qs.md Part 4).

A stand-in window with an inline worker; the models are a table of synthetic results.
"""

from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.apps import scan_reading
from quill.io.ocr import OcrLine, OcrResult
from quill.io.scanning.document import ScanPage
from quill.io.scanning.models import PPOCRV5_MOBILE_ID, RAPIDOCR_V6_ID, TESSERACT_ID, WINDOWS_ID
from quill.io.scanning.options import ScanOptions
from quill.io.scanning.recognition import Preferences


def inline(task, callback):
    future = Future()
    try:
        future.set_result(task())
    except Exception as error:  # noqa: BLE001 - delivered like the pool does
        future.set_exception(error)
    callback(future)


class Editor:
    def __init__(self):
        self.value, self.selection = "", (0, 0)

    def ChangeValue(self, value):  # noqa: N802 - wx's name
        self.value = value

    def GetSelection(self):  # noqa: N802 - wx's name
        return self.selection

    def SetSelection(self, *selection):  # noqa: N802 - wx's name
        self.selection = selection


class Window(scan_reading.ScanReading):
    def __init__(self, tmp_path, table, options=None):
        self.table, self.asked, self.said = table, [], []
        self.pages = [ScanPage(Path(tmp_path / "page.png"))]
        self.current = self.pages[0]
        self.ocr = Preferences(engine=RAPIDOCR_V6_ID)
        self.ocr_path = tmp_path / "ocr.json"
        self.options = options or ScanOptions(auto_turn=False)
        self.editor = Editor()
        self.busy, self.ocr_cancel, self.unsaved = False, None, False
        self.worker = inline

    def read_working_page(self, record, turns, prefs, stop):
        self.asked.append(prefs.engine if not turns else (prefs.engine, turns))
        return self.table[prefs.engine if not turns else (prefs.engine, turns)]

    def finish(self, message):
        self.busy = False
        self.said.append(message)

    say = finish


def ocr(text, *confidences):
    return OcrResult(text=text, engine="x", lines=[OcrLine(text, c) for c in confidences])


@pytest.fixture
def ready(monkeypatch):
    models = [WINDOWS_ID, TESSERACT_ID, RAPIDOCR_V6_ID]
    monkeypatch.setattr(scan_reading, "available_engines", lambda prefs: tuple(models))
    return models


def test_a_poor_page_is_read_again_and_the_reason_is_said(tmp_path, ready):
    table = {PPOCRV5_MOBILE_ID: ocr("Dcar", 40), TESSERACT_ID: ocr("Dear", 92)}
    window = Window(tmp_path, table)
    window.ocr = Preferences(engine=PPOCRV5_MOBILE_ID, language="eng")
    window.recognize_page(window.current)
    assert window.asked == [PPOCRV5_MOBILE_ID, TESSERACT_ID]
    assert window.current.corrected == "Dear"
    assert window.current.reading.model_id == TESSERACT_ID
    assert window.said[-1].startswith("Page 1 ready to read. Read with Tesseract, because")


def test_non_english_tesseract_does_not_switch_to_english_fallback(tmp_path, ready):
    window = Window(tmp_path, {TESSERACT_ID: ocr("نص", 40)})
    window.ocr = Preferences(engine=TESSERACT_ID, language="ara")
    window.recognize_page(window.current)
    assert window.asked == [TESSERACT_ID]
    assert window.current.corrected == "نص"
    assert "compare models manually" in window.said[-1]


def test_read_this_page_again_uses_only_the_chosen_model(tmp_path, ready):
    table = {RAPIDOCR_V6_ID: ocr("Dcar", 40), TESSERACT_ID: ocr("Dear", 92)}
    window = Window(tmp_path, table)
    window.recognize_page(window.current, retry=True)
    assert window.asked == [RAPIDOCR_V6_ID]
    # Not edited: nothing of the person's to lose, so the new reading is applied.
    assert window.current.candidate is None
    assert window.current.corrected == window.editor.value == "Dcar"
    assert window.said[-1] == "Page 1 read again. The new reading is now its text."


def test_read_again_after_a_failed_first_reading_applies_it(tmp_path, ready):
    window = Window(tmp_path, {RAPIDOCR_V6_ID: ocr("Dear", 92)})
    window.current.problem = "Reading failed."
    window.recognize_page(window.current, retry=True)
    assert window.current.corrected == "Dear" and window.current.problem == ""
    assert window.current.candidate is None


def test_reading_records_the_oriented_image_coordinate_frame(tmp_path, ready):
    from PIL import Image

    from quill.io.scanning.geometry import reading_line_location

    result = OcrResult(text="hello", engine="x", lines=[OcrLine("hello", 90, (10, 5, 20, 15))])
    window = Window(tmp_path, {RAPIDOCR_V6_ID: result})
    Image.new("L", (80, 60), 255).save(window.current.image)
    window.current.turns = 1
    window.table = {(RAPIDOCR_V6_ID, 1): result}
    window.recognize_page(window.current, retry=True)
    assert window.current.reading.geometry is not None
    assert reading_line_location(window.current, 0, original=True) == (
        (5, 50),
        (5, 40),
        (15, 40),
        (15, 50),
    )


def test_image_replaced_during_ocr_does_not_get_location_provenance(tmp_path, ready):
    from PIL import Image

    result = OcrResult(text="hello", engine="x", lines=[OcrLine("hello", 90, (10, 5, 20, 15))])
    window = Window(tmp_path, {RAPIDOCR_V6_ID: result})
    Image.new("L", (80, 60), 255).save(window.current.image)

    def read(record, turns, prefs, stop):
        Image.new("L", (80, 60), 0).save(record.image)
        return result

    window.read_working_page = read
    window.recognize_page(window.current, retry=True)
    assert window.current.corrected == ""
    assert window.current.reading is None
    assert "changed during recognition" in window.current.problem


def test_read_again_keeps_edited_text_and_offers_the_new_reading(tmp_path, ready):
    window = Window(tmp_path, {RAPIDOCR_V6_ID: ocr("Dcar", 40)})
    page = window.current
    page.recognize("Dear")
    page.corrected, page.edited = "Dear Sam", True
    window.recognize_page(page, retry=True)
    assert page.corrected == "Dear Sam" and page.candidate == "Dcar"
    assert window.said[-1] == (
        "Page 1 read again. Your edits are kept; to compare, choose Read, Use the second reading."
    )


def test_with_the_toggle_off_one_model_reads(tmp_path, ready):
    table = {RAPIDOCR_V6_ID: ocr("Dcar", 40)}
    window = Window(tmp_path, table, ScanOptions(second_model=False, auto_turn=False))
    window.recognize_page(window.current)
    assert window.asked == [RAPIDOCR_V6_ID]
    assert window.said[-1] == "Page 1 ready to read. 1 line worth checking."


def test_first_launch_picks_the_best_ready_model_once(tmp_path, ready):
    window = Window(tmp_path, {})
    window.ocr = Preferences()
    assert window.choose_first_model() == "Reading with RapidOCR v6 Small."
    assert window.ocr.engine == RAPIDOCR_V6_ID
    assert Preferences.load(window.ocr_path).engine == RAPIDOCR_V6_ID
    assert window.choose_first_model() == ""  # settings exist now: never again


def test_first_launch_with_only_windows_ocr(tmp_path, monkeypatch):
    monkeypatch.setattr(scan_reading, "available_engines", lambda prefs: (WINDOWS_ID,))
    window = Window(tmp_path, {})
    assert window.choose_first_model() == "Reading with Windows OCR."


def test_the_settings_dialog_says_where_each_model_is(monkeypatch):
    from quill.apps import scan_ocr_settings as settings
    from quill.io.scanning.models import MODEL_BY_ID

    stand = SimpleNamespace(executable=SimpleNamespace(GetValue=lambda: ""))
    stand._tesseract_location = lambda: "Found: T"
    locate = settings.ScanPreferencesDialog._location
    assert locate(stand, MODEL_BY_ID[WINDOWS_ID]) == "Found: built into Windows."
    assert locate(stand, MODEL_BY_ID[RAPIDOCR_V6_ID]) == "Found: included with QUILL Scan."
    assert locate(stand, MODEL_BY_ID[TESSERACT_ID]) == "Found: T"


def drawn(tmp_path, name, lines=True):
    from PIL import Image, ImageDraw

    image = Image.new("L", (850, 1100), 255)
    if lines:
        draw = ImageDraw.Draw(image)
        for y in range(150, 950, 40):
            draw.rectangle((120, y, 730, y + 14), fill=0)
    path = tmp_path / name
    image.save(path)
    return path


def test_an_upside_down_page_is_turned_and_said(tmp_path, ready):
    table = {
        RAPIDOCR_V6_ID: ocr("uaq ʇxǝʇ", 20),
        (RAPIDOCR_V6_ID, 2): ocr("Dear reader", 95),
    }
    window = Window(tmp_path, table, ScanOptions())
    window.recognize_page(window.current)
    assert window.current.turns == 2 and window.current.history == (0,)
    assert window.current.corrected == "Dear reader"
    assert "The page was upside down, so Scan turned it." in window.said[-1]
    assert window.current.notes == ("The page was upside down, so Scan turned it.",)


@pytest.mark.parametrize(
    ("bounds", "colour"),
    [
        ((400, 500, 410, 516), "black"),
        ((100, 100, 750, 160), (205, 205, 205)),
        ((0, 250, 6, 500), "black"),
        ((101, 100, 101, 900), (245, 245, 245)),
        ((120, 100, 720, 120), (255, 255, 200)),
    ],
    ids=["small-number", "faint-line", "margin", "hairline", "yellow"],
)
def test_possible_marks_reach_ocr_instead_of_skipping_the_page(tmp_path, ready, bounds, colour):
    from PIL import Image, ImageDraw

    window = Window(tmp_path, {RAPIDOCR_V6_ID: ocr("7", 99)})
    window.remove_record = window.pages.remove
    window.remember = lambda undo: None
    image = Image.new("RGB", (850, 1100), "white")
    ImageDraw.Draw(image).rectangle(bounds, fill=colour)
    image.save(window.current.working_source)

    window.recognize_page(window.current)

    assert window.pages == [window.current]
    assert window.asked == [RAPIDOCR_V6_ID]
    assert window.current.corrected == "7"


def test_a_blank_sheet_is_not_read_and_is_skipped_with_undo(tmp_path, ready):
    window = Window(tmp_path, {})
    window.pages = [
        ScanPage(drawn(tmp_path, "one.png")),
        ScanPage(drawn(tmp_path, "two.png", False)),
    ]
    removed, remembered = [], []
    window.remove_record = lambda page: (removed.append(page), window.pages.remove(page))
    window.remember = remembered.append
    window.redraw_pages = lambda page: None
    blank = window.pages[1]
    window.recognize_page(blank)
    assert window.asked == []
    assert removed == [blank] and len(remembered) == 1
    assert window.said[-1].startswith("Page 2 looks blank, so Scan skipped it.")
    remembered[0]()
    assert window.pages[1] is blank


def test_read_again_can_override_blank_detection(tmp_path, ready):
    window = Window(tmp_path, {RAPIDOCR_V6_ID: ocr("7", 99)}, ScanOptions(auto_turn=False))
    window.current = ScanPage(drawn(tmp_path, "white.png", False))
    window.pages = [window.current]
    window.recognize_page(window.current)
    assert not window.asked
    window.recognize_page(window.current, retry=True)
    assert window.asked == [RAPIDOCR_V6_ID]
    assert window.current.corrected == "7"


def test_with_skipping_off_a_blank_looking_sheet_is_read(tmp_path, ready):
    # The user report: Skip blank pages off still said "looks blank, so it was not read".
    table = {RAPIDOCR_V6_ID: ocr("Very faint print", 95)}
    window = Window(tmp_path, table, ScanOptions(skip_blank=False, auto_turn=False))
    window.current = ScanPage(drawn(tmp_path, "white.png", False))
    window.pages = [window.current]
    window.recognize_page(window.current)
    assert window.asked == [RAPIDOCR_V6_ID]
    assert window.current.corrected == "Very faint print"
    assert window.current.reading is not None
    assert window.current.notes == (scan_reading.LOOKED_BLANK_NOTE,)
    assert window.current.notes == (
        "Looked blank to Scan's check; read anyway because Skip blank pages is off.",
    )
    # Speech is what any reading says: nothing about blankness when text was found.
    assert window.said[-1] == "Page 1 ready to read."
    assert getattr(window, "last_blank", None) is None


def test_with_skipping_off_a_blank_looking_sheet_that_reads_empty_says_why(tmp_path, ready):
    window = Window(tmp_path, {RAPIDOCR_V6_ID: ocr("")}, ScanOptions(skip_blank=False))
    window.current = ScanPage(drawn(tmp_path, "white.png", False))
    window.pages = [window.current]
    window.recognize_page(window.current)
    assert RAPIDOCR_V6_ID in window.asked
    assert window.pages == [window.current]
    assert window.said[-1] == (
        "Page 1. Image retained. No text recognized. It looked blank to Scan's check and "
        "was read anyway, because Skip blank pages is off. Read, Diagnose blank page "
        "(Ctrl+Shift+B) says why and what to try."
    )
    assert scan_reading.LOOKED_BLANK_NOTE in window.current.notes
    assert window.last_blank.record is window.current
    assert window.last_blank.index is None


def test_a_blank_sheet_is_only_flagged_where_it_cannot_be_skipped(tmp_path, ready):
    # Skipping on, but this window has no remove_record: the page stays, unread.
    window = Window(tmp_path, {}, ScanOptions())
    window.pages = [ScanPage(drawn(tmp_path, "blank.png", False))]
    window.recognize_page(window.pages[0])
    assert window.said[-1] == (
        "Page 1 looks blank, so it was not read. Scan's blank check judged it before "
        "RapidOCR v6 Small could read it. Read, Diagnose blank page (Ctrl+Shift+B) says why "
        "and what to try."
    )
    assert window.pages[0].notes == (
        "Blank page.",
        "Judged blank by Scan's own check (every pixel 251 or brighter); "
        "RapidOCR v6 Small did not run.",
    )
    assert window.last_blank.record is window.pages[0]
    assert window.last_blank.index is None


def test_the_same_sheet_twice_is_noticed(tmp_path, ready):
    table = {RAPIDOCR_V6_ID: ocr("Dear reader", 95)}
    window = Window(tmp_path, table)
    window.pages = [ScanPage(drawn(tmp_path, "a.png")), ScanPage(drawn(tmp_path, "b.png"))]
    window.recognize_page(window.pages[0])
    window.recognize_page(window.pages[1])
    assert window.said[-1] == "Page 2 ready to read. It looks the same as page 1."


def test_a_read_page_cues_and_can_be_read_aloud(tmp_path, ready):
    table = {RAPIDOCR_V6_ID: ocr("Dear reader", 95)}
    window = Window(tmp_path, table, ScanOptions(auto_turn=False, read_while_scanning=True))
    cues, spoken = [], []
    window.cue, window._announce = cues.append, spoken.append
    window.recognize_page(window.current)
    assert cues == ["task_complete"]
    assert spoken == ["Dear reader"]


def test_a_page_with_doubtful_lines_cues_differently_and_stays_quiet(tmp_path, ready):
    table = {RAPIDOCR_V6_ID: ocr("Dcar", 40)}
    window = Window(tmp_path, table, ScanOptions(second_model=False, auto_turn=False))
    cues, spoken = [], []
    window.cue, window._announce = cues.append, spoken.append
    window.recognize_page(window.current)
    assert cues == ["spelling_alert"] and spoken == []


def test_a_bill_is_summarized_before_anything_else(tmp_path, ready):
    text = "Consumers Energy\nStatement date December 1, 2026\nAmount due $84.12"
    table = {RAPIDOCR_V6_ID: ocr(text, 95, 95, 95)}
    window = Window(tmp_path, table)
    window.recognize_page(window.current)
    assert window.said[-1] == (
        "Page 1 ready to read. Bill from Consumers Energy, December 1, 2026. Amount due $84.12."
    )
    assert window.current.summary.startswith("Bill from")


def test_a_page_with_codes_says_so_once_and_keeps_them_as_notes(tmp_path, ready, monkeypatch):
    """Barcodes and QR codes, which no reading model reads (2026-12-09)."""
    from quill.io.scanning.barcodes import Code

    qr = Code("QR code", "https://example.org/pay")
    monkeypatch.setattr(scan_reading, "read_codes", lambda picture: (qr,))
    table = {RAPIDOCR_V6_ID: ocr("Dear", 92)}
    window = Window(tmp_path, table, ScanOptions(second_model=False, auto_turn=False))
    window.recognize_page(window.current)
    assert "1 QR code: a web address. Alt+Enter shows it." in window.said[-1]
    assert "QR code: https://example.org/pay" in window.current.notes
    # A sensitive card side is never decoded.
    window.current.pair_id = "card-1"
    monkeypatch.setattr(scan_reading, "read_codes", lambda picture: pytest.fail("decoded"))
    window.recognize_page(window.current, retry=True)
