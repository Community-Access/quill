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
from quill.io.scanning.models import RAPIDOCR_V6_ID, TESSERACT_ID, WINDOWS_ID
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
        self.options, self.editor = options or ScanOptions(), Editor()
        self.busy, self.ocr_cancel, self.unsaved = False, None, False
        self.worker = inline

    def read_working_page(self, record, turns, prefs, stop):
        self.asked.append(prefs.engine)
        return self.table[prefs.engine]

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
    table = {RAPIDOCR_V6_ID: ocr("Dcar", 40), TESSERACT_ID: ocr("Dear", 92)}
    window = Window(tmp_path, table)
    window.recognize_page(window.current)
    assert window.asked == [RAPIDOCR_V6_ID, TESSERACT_ID]
    assert window.current.corrected == "Dear"
    assert window.current.reading.model_id == TESSERACT_ID
    assert window.said[-1].startswith("Page 1 ready to read. Read with Tesseract, because")


def test_read_this_page_again_uses_only_the_chosen_model(tmp_path, ready):
    table = {RAPIDOCR_V6_ID: ocr("Dcar", 40), TESSERACT_ID: ocr("Dear", 92)}
    window = Window(tmp_path, table)
    window.recognize_page(window.current, retry=True)
    assert window.asked == [RAPIDOCR_V6_ID]
    assert window.current.candidate == "Dcar"
    assert window.said[-1] == "Page 1 read again. Choose Read, Use the second reading."


def test_with_the_toggle_off_one_model_reads(tmp_path, ready):
    table = {RAPIDOCR_V6_ID: ocr("Dcar", 40)}
    window = Window(tmp_path, table, ScanOptions(second_model=False))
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
