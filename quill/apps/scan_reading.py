"""How QUILL Scan reads a page: with the chosen model, then a second when it reads poorly.

qs.md Part 4. The reading logic itself is wx-free in
``quill.io.scanning.smart_read``; this mixin runs it on the worker, keeps the
reading with the page, and says one sentence about it.
"""

import logging
from dataclasses import replace
from threading import Event
from typing import NamedTuple

from quill.core.sound_events import SoundEvent
from quill.io.ocr import OcrUnavailableError
from quill.io.scanning import page_quality
from quill.io.scanning.barcodes import note as code_note
from quill.io.scanning.barcodes import read_codes
from quill.io.scanning.barcodes import spoken as spoken_codes
from quill.io.scanning.models import RAPIDOCR_V6_ID, TESSERACT_ID, WINDOWS_ID, engine_label
from quill.io.scanning.page_quality import same_sheet
from quill.io.scanning.recognition import Preferences, RecognitionError, available_engines
from quill.io.scanning.smart_read import (
    find_upright,
    outcome_sentence,
    read_best,
    turned_sentence,
)
from quill.io.scanning.summary import (
    HANDWRITING_SENTENCE,
    may_be_handwriting,
    reading_order,
    summarize,
)

_log = logging.getLogger(__name__)


#: Who judges a page blank, in the words a page's notes keep.
BLANK_JUDGE = f"Scan's own check (every pixel {page_quality.PAPER_WHITE} or brighter)"

#: With Skip blank pages off, a page that looks blank is still read: its note.
LOOKED_BLANK_NOTE = "Looked blank to Scan's check; read anyway because Skip blank pages is off."

#: Where to go when a page looked blank or was judged blank.
DIAGNOSE_POINTER = "Read, Diagnose blank page (Ctrl+Shift+B) says why and what to try."


class BlankPage(NamedTuple):
    """The last page judged blank: *index* is where it was, when it was skipped."""

    record: object
    number: int
    index: int | None
    engine: str


class Pass(NamedTuple):
    """One reading pass: the reading (None for a blank sheet), the look, a turn."""

    outcome: object
    looked: object
    upright: object
    codes: tuple = ()  # barcodes and QR codes found on the page


#: First launch: the best model ready on this computer, in this order.
FIRST_CHOICES = (RAPIDOCR_V6_ID, TESSERACT_ID, WINDOWS_ID)


class ScanReading:
    def recognize_page(self, record, retry=False, book=False, model=None):
        """Read *record*; with *model*, once with that reading model (the context
        menu's Read this page again with), leaving the chosen model unchanged."""
        self.busy = True
        stop = self.ocr_cancel = Event()
        prefs, turns, options = self.ocr, record.turns, self.options
        if model is not None:
            prefs = replace(prefs, engine=model)
        number = next(i for i, p in enumerate(self.pages, 1) if p is record)
        self.say(
            ("Page stored. Safe to turn the book page. " if book else "")
            + f"Reading page {number} with {engine_label(prefs.engine)}. Escape cancels."
        )
        # A retry is the person asking for one model's reading: give exactly that.
        fresh = not retry
        second = options.second_model and fresh

        def read(model_id, at=turns):
            return self.read_working_page(record, at, replace(prefs, engine=model_id), stop)

        def task():
            looked = None
            if fresh:
                try:
                    looked = page_quality.look(record.working_source)
                except Exception:  # noqa: BLE001 - a hint we could not compute is no hint
                    _log.exception("Could not look at a scanned page.")
                # Skip blank pages off means read every page, blank-looking or not.
                if looked is not None and looked.blank and options.skip_blank:
                    return Pass(None, looked, None)
            ready = available_engines(prefs) if second else ()
            outcome = read_best(
                read, prefs.engine, ready, second_model=second, cancelled=stop.is_set
            )
            upright = None
            if fresh and options.auto_turn and turns == 0:
                model = outcome.kept.model_id
                upright = find_upright(
                    lambda at: read(model, at), model, outcome.kept, cancelled=stop.is_set
                )
            # Barcodes and QR codes, which no reading model reads. Never on a
            # sensitive card side: what its codes hold stays unread, like it.
            codes = () if getattr(record, "pair_id", "") else read_codes(record.working_source)
            return Pass(outcome, looked, upright, codes)

        def recognized(result):
            if self.ocr_cancel is not stop:
                return
            self.ocr_cancel = None
            if stop.is_set() or not any(p is record for p in self.pages) or turns != record.turns:
                self.finish(f"Page {number} reading cancelled. Text retained.")
                return
            if result.exception():
                issue = result.exception()
                self.page_cue(SoundEvent.ERROR)
                record.problem = (
                    str(issue)
                    if isinstance(issue, (RecognitionError, OcrUnavailableError))
                    else "Reading failed. Check the image and installed OCR languages."
                )
                self.unsaved = True
                self.finish(f"Page {number}. Image retained. {record.problem}")
                return
            done = result.result()
            self.unsaved = True
            record.problem = ""
            if done.looked is not None:
                record.fingerprint = done.looked.fingerprint
            if done.outcome is None:
                self.blank_page(record, number, prefs.engine)
                return
            kept = done.outcome.kept
            if retry:
                # The same column order as a first reading, whichever way it is used.
                ordered = reading_order(kept.lines)
                if ordered is not None and ordered != kept.text:
                    kept = replace(kept, text=ordered)
            if retry and record.edited and record.corrected.strip():
                # Your own edits are never replaced unasked: the new reading
                # waits beside them, to compare and take or leave.
                record.attempted = True
                record.candidate = kept.text
                self.finish(
                    f"Page {number} read again. Your edits are kept; to compare, "
                    "choose Read, Use the second reading."
                )
                return
            if retry:
                # Nothing of the person's to lose: the new reading is the page's text.
                record.edited = False
                record.candidate = None
                record.recognize(kept.text)
                record.reading = kept
                # The old reading's notes and summary described the old text.
                record.notes = tuple(code_note(code) for code in done.codes)
                record.summary = ""
                if self.current is record:
                    self.editor.ChangeValue(record.corrected)
                self.finish(
                    f"Page {number} read again. The new reading is now its text."
                    if kept.text
                    else f"Page {number} read again. No text recognized."
                )
                return
            heard, notes = [], []
            # Read although it looked blank (Skip blank pages is off): kept in
            # the notes, and said only if the reading found nothing either.
            looked_blank = done.looked is not None and done.looked.blank
            if looked_blank:
                notes.append(LOOKED_BLANK_NOTE)
            if done.upright is not None:
                quarter, kept = done.upright
                record.history = (*record.history[-63:], record.turns)
                record.turns = quarter
                heard.append(turned_sentence(quarter))
                notes.append(turned_sentence(quarter))
            else:
                heard.append(outcome_sentence(done.outcome))
            if done.upright is not None and kept.low_confidence_count:
                count = kept.low_confidence_count
                heard.append(f"{count} line{'s' if count != 1 else ''} worth checking.")
            twin = self.previous_twin(record)
            if twin:
                heard.append(f"It looks the same as page {twin}.")
                notes.append(f"Looks the same as page {twin}.")
            placement = done.looked.placement_sentence() if done.looked is not None else ""
            if placement and options.placement_warnings:
                heard.append(placement)
                notes.append(placement)
            ordered = reading_order(kept.lines)
            if ordered is not None and ordered != kept.text:
                kept = replace(kept, text=ordered)
                heard.append("Two columns, read left column first.")
                notes.append("Two columns, read left column first.")
            if may_be_handwriting(kept):
                heard.append(HANDWRITING_SENTENCE)
                notes.append(HANDWRITING_SENTENCE)
            if done.codes:
                heard.append(spoken_codes(done.codes))
                notes.extend(code_note(code) for code in done.codes)
            summary = summarize(kept.text) if options.summary_first else None
            record.summary = summary.sentence() if summary else ""
            if record.summary:
                heard.insert(0, record.summary)
            record.recognize(kept.text)
            record.reading = kept
            record.notes = tuple(notes)
            if self.current is record and not record.edited:
                selection = self.editor.GetSelection()
                self.editor.ChangeValue(record.corrected)
                self.editor.SetSelection(*selection)
            said = " ".join(part for part in heard if part)
            if not kept.text:
                why = ""
                if looked_blank:
                    self.last_blank = BlankPage(record, number, None, kept.model_id)
                    why = (
                        "It looked blank to Scan's check and was read anyway, because Skip "
                        f"blank pages is off. {DIAGNOSE_POINTER}"
                    )
                empty = f"Page {number}. Image retained. No text recognized."
                self.finish(" ".join(part for part in (empty, said, why) if part))
                return
            doubtful = kept.low_confidence_count
            self.page_cue(SoundEvent.SPELLING_ALERT if doubtful else SoundEvent.TASK_COMPLETE)
            self.finish(f"Page {number} ready to read. {said}".strip())
            if options.read_while_scanning:
                # The page itself, after the sentence about it; the next F5 or
                # F8 starts its own sentence, which cuts this one short.
                self.read_aloud(record.corrected)

        self.worker(task, recognized)

    def page_cue(self, event):
        cue = getattr(self, "cue", None)
        if callable(cue):
            cue(event)

    def read_aloud(self, text):
        """Speak *text* without making it the status line."""
        speak = getattr(self, "_announce", None)
        if callable(speak) and text.strip():
            speak(text)

    def previous_twin(self, record):
        """The number of the page just before *record*, when it is the same sheet."""
        index = next(i for i, p in enumerate(self.pages) if p is record)
        if index == 0 or not record.fingerprint:
            return 0
        before = self.pages[index - 1]
        if before.fingerprint and same_sheet(before.fingerprint, record.fingerprint):
            return index
        return 0

    def blank_page(self, record, number, engine=""):
        """A blank sheet, with Skip blank pages on, is not read: skipped, with undo.

        (With Skip blank pages off it never reaches here: recognize_page reads
        it.) A window that cannot remove a page only flags it. Which check
        judged it, and that the reading model (*engine*) never ran, is said and
        kept in the page's notes; Read, Diagnose blank page then measures the
        picture and says what to try (scan_diagnose).
        """
        model = engine_label(engine or self.ocr.engine)
        judged = f"Scan's blank check judged it before {model} could read it."
        record.attempted = True
        record.notes = ("Blank page.", f"Judged blank by {BLANK_JUDGE}; {model} did not run.")
        why = DIAGNOSE_POINTER
        if not self.options.skip_blank or not hasattr(self, "remove_record"):
            self.last_blank = BlankPage(record, number, None, engine or self.ocr.engine)
            self.finish(f"Page {number} looks blank, so it was not read. {judged} {why}")
            return
        index = self.pages.index(record)
        self.remove_record(record)
        self.last_blank = BlankPage(record, number, index, engine or self.ocr.engine)

        def undo():
            if any(page is record for page in self.pages):
                return  # Read it anyway already brought it back
            self.pages.insert(min(index, len(self.pages)), record)
            self.redraw_pages(record)
            self.say(f"Blank page {number} brought back.")

        self.remember(undo)
        self.finish(
            f"Page {number} looks blank, so Scan skipped it. {judged} "
            f"Page, Arrange, Undo last arrangement brings it back. {why}"
        )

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
