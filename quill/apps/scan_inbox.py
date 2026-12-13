"""Scan's Batch menu: add pictures, read waiting pages, review them. One page at a time."""

from collections import deque
from pathlib import Path
from threading import Event
from uuid import uuid4

import wx

from quill.apps.scan_assembly import AssemblyCommands
from quill.apps.scan_folders import KEPT, Cancelled, FolderChoice
from quill.apps.scan_online import OnlineOcrCommands
from quill.io.ocr import ocr_image
from quill.io.scanning.alt_text import offer_file_alt_text
from quill.io.scanning.barcodes import note as code_note
from quill.io.scanning.barcodes import read_codes
from quill.io.scanning.document import ScanPage
from quill.io.scanning.folders import expand_folders
from quill.io.scanning.inbox import (
    PDF_SUFFIX,
    PICTURE_SUFFIXES,
    expand,
    import_image,
    needs_ocr,
    review_state,
)
from quill.io.scanning.models import WINDOWS_ID, legacy_engine_id
from quill.io.scanning.recognition import recognize as recognize_selected
from quill.io.scanning.session import MAX_PAGES, MAX_SESSION
from quill.io.scanning.working_page import working_image
from quill.ui.dialog_contract import show_modal_dialog

OPEN_WILDCARD = "Pictures and PDFs|" + ";".join(f"*{s}" for s in (*PICTURE_SUFFIXES, PDF_SUFFIX))


def skipped_sentence(count):
    """The files left out of a paste or drop because they are not pictures or PDFs."""
    if not count:
        return ""
    if count == 1:
        return " 1 file was not a picture or PDF and was skipped."
    return f" {count} files were not pictures or PDFs and were skipped."


def _scan_made(path):
    """True for a file Scan wrote for itself (a camera page, a temporary copy).

    Those are not the person's pictures, so removing a page never offers to
    delete them; a selfie in Pictures, or a photo from the phone folder, is.
    """
    from tempfile import gettempdir

    try:
        return Path(path).resolve().is_relative_to(Path(gettempdir()).resolve())
    except (OSError, ValueError):
        return True


class ScanInbox(AssemblyCommands, OnlineOcrCommands):
    def read_working_page(self, record, turns, prefs, stop):
        """Recognize a page's working image with the chosen engine."""
        with working_image(record.working_source, turns) as source:
            if legacy_engine_id(prefs.engine) == WINDOWS_ID:
                return ocr_image(source)
            return recognize_selected(source, prefs, stop)

    def inbox_commands(self):
        return [
            *self.assembly_commands(),
            ("online_ocr", "Try online OCR...", self.try_online_ocr),
            ("import_images", "Add pictures or PDFs from this computer...", self.import_images),
            ("ocr_chosen", "Read selected pages...", lambda: self.batch_ocr(True)),
            ("ocr_all", "Read all waiting pages", lambda: self.batch_ocr(False)),
            ("inbox_review", "Review batch pages...", self.inbox_review),
        ]

    def inbox_states(self):
        ready = not self.busy and any(needs_ocr(p) for p in self.pages)
        return {
            **self.assembly_states(),
            "import_images": not self.busy and len(self.pages) < MAX_PAGES,
            "ocr_chosen": ready,
            "ocr_all": ready,
            "inbox_review": bool(self.pages),
        }

    def inbox_rows(self):
        return [f"Page {i}. {review_state(p)}" for i, p in enumerate(self.pages, 1)]

    def inbox_review(self):
        rows = self.inbox_rows()
        if not rows:
            return
        with wx.SingleChoiceDialog(
            self,
            "Select a page to read or correct. Page, Check this page looks at its picture; "
            "reading alone cannot tell whether a page is turned or cut off.",
            "Review batch pages",
            rows,
        ) as dialog:
            dialog.SetSelection(max(0, self.page_list.GetSelection()))
            if show_modal_dialog(dialog, "Review batch pages") == wx.ID_OK:
                self.select_page(dialog.GetSelection())
                self.editor.SetFocus()

    def import_images(self, *, recognize=False):
        if self.busy:
            return
        with wx.FileDialog(
            self,
            "Add pictures or PDFs",
            wildcard=OPEN_WILDCARD,
            style=wx.FD_OPEN | wx.FD_MULTIPLE | wx.FD_FILE_MUST_EXIST,
        ) as dialog:
            if show_modal_dialog(dialog, "Add pictures or PDFs") != wx.ID_OK:
                return
            paths = [Path(p) for p in dialog.GetPaths()]
        self.add_pictures(paths, recognize=recognize)

    def add_pictures(
        self, paths, origin="", then=None, read=True, caption="", *, recognize=False
    ):
        """Add pictures and PDF pages to the document, then read what needs it.

        The one way in for the file dialog, a drop, a paste and the phone
        folder. *origin* finishes the sentence ("from your phone folder");
        *then* runs after the pages are in, before reading. *read* False adds
        them without reading (a selfie has nothing to read). *caption*, when
        given, is each page's text, written by Scan rather than read: a selfie's
        "Selfie, 8 December 2026 at 1:30 PM..." line, so its page is not blank.
        """
        paths = [Path(p) for p in paths]
        if self.busy:
            self.say("Scan is busy. Add the pictures again when it has finished.")
            return False
        # A pasted or dropped folder adds what is in it (scan_folders); files
        # that are not pictures or PDFs are counted and said, never silent.
        choice = FolderChoice(self)
        try:
            gathered = expand_folders(paths, choice)
        except Cancelled:
            self.say("Nothing added.")
            return False
        paths, opened = gathered.files, gathered.folders
        originals = set(paths)
        if not paths:
            if opened:
                where = f"The folder {opened[0]}" if len(opened) == 1 else "Those folders"
                verb = "has" if len(opened) == 1 else "have"
                self.say(f"{where} {verb} no pictures or PDFs Scan can read.")
            else:
                self.say("Those are not pictures or PDFs Scan can read.")
            return False
        after = skipped_sentence(gathered.skipped) + (f" {KEPT}" if choice.kept else "")
        if opened:  # the folder says more than "from the clipboard" or "dropped"
            origin = f"from the folder {opened[0]}" if len(opened) == 1 else "from the folders"
        stop = self.ocr_cancel = Event()
        self.busy = True
        self.say("Adding pages locally. Escape stops after the current one.")
        added = 0
        carried = 0  # pages whose picture brought its own alternative text
        queue = deque()

        def expanded(result):
            if result.exception():
                self.ocr_cancel = None
                self.finish(str(result.exception()))
                return
            queue.extend(result.result())
            if len(queue) + len(self.pages) > MAX_PAGES:
                queue.clear()
                self.ocr_cancel = None
                self.finish(f"Those would pass the {MAX_PAGES}-page document limit. Nothing added.")
                return
            advance()

        def advance():
            if not queue or stop.is_set():
                self.ocr_cancel = None
                left = f"; {len(queue)} remaining" if queue else ""
                pages = f"{added} page{'s' if added != 1 else ''}"
                own = ""
                if carried:
                    which = "1 picture brought" if carried == 1 else f"{carried} pictures brought"
                    own = (
                        f" {which} its own alternative text from the file; review it with "
                        "Alternative text."
                    )
                self.finish(f"Added {pages}{(' ' + origin) if origin else ''}{left}.{own}{after}")
                if then is not None:
                    then()
                if added and recognize and not stop.is_set():
                    incoming_pages = self.pages[-added:]
                    if any(needs_ocr(p) for p in incoming_pages):
                        self.batch_ocr(False, incoming_pages=incoming_pages)
                    else:
                        self.focus_import(incoming_pages)
                elif added and read and not stop.is_set() and self.options.read_after_scan:
                    if any(needs_ocr(p) for p in self.pages):
                        self.batch_ocr(False)
                return
            incoming = queue.popleft()
            record = ScanPage(Path(self.storage.name) / f"inbox-{uuid4().hex}.png")
            existing = [p.image for p in self.pages]

            def ingest():
                available = MAX_SESSION - sum(path.stat().st_size for path in existing)
                evidence = import_image(incoming.picture, record.image, available)
                return evidence, offer_file_alt_text(record, incoming.picture)

            def received(result):
                nonlocal added, carried
                if result.exception():
                    self.ocr_cancel = None
                    self.finish(
                        f"Stopped at {incoming.name}: {result.exception()}. {added} pages retained."
                    )
                    return
                record.import_evidence, offered = result.result()
                carried += int(offered)
                if incoming.picture in originals and not _scan_made(incoming.picture):
                    record.source_file = str(incoming.picture)
                if incoming.text:
                    record.recognize(incoming.text)
                    record.notes = ("Text taken from the PDF, not read again.",)
                elif caption:
                    record.original = record.corrected = caption
                    record.attempted = True  # never read as a document later
                    record.notes = ("Written by Scan: a selfie has nothing on it to read.",)
                self.pages.append(record)
                self.page_list.Append(f"Page {len(self.pages)}")
                if self.current is None:
                    self.select_page(0)
                self.unsaved = True
                added += 1
                advance()

            self.worker(ingest, received)

        self.worker(lambda: expand(paths, Path(self.storage.name), stop.is_set), expanded)
        return True

    def focus_import(self, pages):
        for page in pages:
            if page.corrected:
                self.select_page(self.pages.index(page))
                self.editor.SetFocus()
                break

    def batch_ocr(self, choose, quiet=False, *, incoming_pages=None):
        if self.busy:
            return
        selected = list(self.pages) if incoming_pages is None else incoming_pages
        if choose:
            with wx.MultiChoiceDialog(
                self,
                "Select waiting or failed pages. Completed pages are skipped.",
                "Read selected pages",
                self.inbox_rows(),
            ) as dialog:
                if show_modal_dialog(dialog, "Read selected pages") != wx.ID_OK:
                    return
                selected = [self.pages[i] for i in dialog.GetSelections()]
        # In the background only pages never tried: a failed page waits for
        # the person, or it would be retried every few seconds.
        wanted = (lambda p: not p.attempted and not p.problem) if quiet else needs_ocr
        queue = deque(p for p in selected if wanted(p))
        if not queue:
            if not quiet:
                self.say("No waiting or failed pages selected.")
            return
        stop = self.ocr_cancel = Event()
        self.busy = True
        if quiet:
            self.state = f"Reading {len(queue)} waiting pages in the background."
            self.update()
        else:
            self.say(f"Recognizing {len(queue)} pages locally. Escape stops the queue.")
        done = failed = coded = 0

        def codes_said():
            # Barcodes and QR codes, as a page read with F5 reports them.
            if not coded:
                return ""
            pages = f"{coded} page{'s' if coded != 1 else ''} {'have' if coded != 1 else 'has'}"
            return f" {pages} barcodes or QR codes; Page information shows them."

        def advance():
            if not queue or stop.is_set():
                self.ocr_cancel = None
                if quiet:
                    read = f"{done} waiting page{'s' if done != 1 else ''}"
                    gone = f", {failed} could not be read" if failed else ""
                    self.finish(f"Read {read} in the background{gone}.{codes_said()}")
                    return
                self.finish(
                    f"Batch ended. {done} recognized, {failed} failed, {len(queue)} waiting. "
                    "Choose Batch, Review batch pages for details." + codes_said()
                )
                if incoming_pages and not stop.is_set():
                    self.focus_import(incoming_pages)
                return
            page = queue[0]
            turns = page.turns

            def read_with_codes():
                reading = self.read_working_page(page, turns, self.ocr, stop)
                # Never on a sensitive card side, whose codes stay unread like it.
                codes = () if getattr(page, "pair_id", "") else read_codes(page.working_source)
                return reading, codes

            def received(result):
                nonlocal done, failed, coded
                if not stop.is_set():
                    queue.popleft()
                    if result.exception():
                        page.problem = str(result.exception()) or "Recognition failed."
                        failed += 1
                    else:
                        reading, codes = result.result()
                        text = reading.text
                        if codes:
                            coded += 1
                            kept = tuple(n for n in page.notes if n not in map(code_note, codes))
                            page.notes = (*kept, *(code_note(code) for code in codes))
                        if page.attempted or page.original:
                            page.candidate = text
                        else:
                            page.recognize(text)
                            if self.current is page and not page.edited:
                                selection = self.editor.GetSelection()
                                self.editor.ChangeValue(page.corrected)
                                self.editor.SetSelection(*selection)
                        page.problem = ""
                        page.attempted = True
                        done += 1
                    self.unsaved = True
                advance()

            self.worker(read_with_codes, received)

        advance()
