"""How QUILL Scan reads a page: with the chosen model, then a second when it reads poorly.

qs.md Part 4. The reading logic itself is wx-free in
``quill.io.scanning.smart_read``; this mixin runs it on the worker, keeps the
reading with the page, and says one sentence about it.
"""

from dataclasses import replace
from threading import Event

from quill.io.ocr import OcrUnavailableError
from quill.io.scanning.models import RAPIDOCR_V6_ID, TESSERACT_ID, WINDOWS_ID, engine_label
from quill.io.scanning.recognition import Preferences, RecognitionError, available_engines
from quill.io.scanning.smart_read import outcome_sentence, read_best

#: First launch: the best model ready on this computer, in this order.
FIRST_CHOICES = (RAPIDOCR_V6_ID, TESSERACT_ID, WINDOWS_ID)


class ScanReading:
    def recognize_page(self, record, retry=False, book=False):
        self.busy = True
        stop = self.ocr_cancel = Event()
        prefs, turns = self.ocr, record.turns
        number = next(i for i, p in enumerate(self.pages, 1) if p is record)
        self.say(
            ("Page stored. Safe to turn the book page. " if book else "")
            + f"Reading page {number} with {engine_label(prefs.engine)}. Escape cancels."
        )
        # A retry is the person asking for one model's reading: give exactly that.
        second = self.options.second_model and not retry

        def read(model_id):
            return self.read_working_page(record, turns, replace(prefs, engine=model_id), stop)

        def task():
            ready = available_engines(prefs) if second else ()
            return read_best(read, prefs.engine, ready, second_model=second, cancelled=stop.is_set)

        def recognized(result):
            if self.ocr_cancel is not stop:
                return
            self.ocr_cancel = None
            if stop.is_set() or not any(p is record for p in self.pages) or turns != record.turns:
                self.finish(f"Page {number} reading cancelled. Text retained.")
                return
            if result.exception():
                issue = result.exception()
                record.problem = (
                    str(issue)
                    if isinstance(issue, (RecognitionError, OcrUnavailableError))
                    else "Reading failed. Check the image and installed OCR languages."
                )
                self.unsaved = True
                self.finish(f"Page {number}. Image retained. {record.problem}")
                return
            outcome = result.result()
            self.unsaved = True
            record.problem = ""
            text = outcome.kept.text
            if retry:
                record.attempted = True
                record.candidate = text
                self.finish(f"Page {number} read again. Choose Read, Use the second reading.")
                return
            record.recognize(text)
            record.reading = outcome.kept
            if self.current is record and not record.edited:
                selection = self.editor.GetSelection()
                self.editor.ChangeValue(record.corrected)
                self.editor.SetSelection(*selection)
            heard = outcome_sentence(outcome)
            if not text:
                self.finish("Image retained. No text recognized.")
            else:
                self.finish(f"Page {number} ready to read. {heard}".strip())

        self.worker(task, recognized)

    def choose_first_model(self):
        """On a first launch (no saved OCR settings), use the best ready model.

        Says nothing itself: the caller folds the model's name into the first
        thing Scan says, so a first launch is one sentence, not two.
        """
        if self.ocr_path.exists():
            return ""
        ready = set(available_engines(self.ocr))
        chosen = next((model for model in FIRST_CHOICES if model in ready), None)
        if chosen is None:
            return ""
        self.ocr = Preferences(engine=chosen)
        try:
            self.ocr.save(self.ocr_path)
        except OSError:
            pass  # it still applies for this session
        return f"Reading with {engine_label(chosen)}."
