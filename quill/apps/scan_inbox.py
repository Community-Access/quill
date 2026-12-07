"""Scan Batch Inbox commands. Only one page is sent to the worker at a time."""

from collections import deque
from pathlib import Path
from threading import Event
from uuid import uuid4

import wx

from quill.apps.scan_assembly import AssemblyCommands
from quill.apps.scan_online import OnlineOcrCommands
from quill.io.ocr import ocr_image
from quill.io.scanning.document import ScanPage
from quill.io.scanning.inbox import import_image, needs_ocr, review_state
from quill.io.scanning.models import WINDOWS_ID, legacy_engine_id
from quill.io.scanning.recognition import recognize as recognize_selected
from quill.io.scanning.session import MAX_PAGES, MAX_SESSION
from quill.io.scanning.working_page import working_image
from quill.ui.dialog_contract import show_modal_dialog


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
            ("import_images", "Add local images to Batch Inbox...", self.import_images),
            ("ocr_chosen", "Recognize selected inbox pages...", lambda: self.batch_ocr(True)),
            ("ocr_all", "Recognize all waiting or failed pages", lambda: self.batch_ocr(False)),
            ("inbox_review", "Batch Inbox page review...", self.inbox_review),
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
            "Select a page to read or correct. "
            "Use Check this page for image evidence. OCR cannot establish orientation or clipping.",
            "Batch Inbox review",
            rows,
        ) as dialog:
            dialog.SetSelection(max(0, self.page_list.GetSelection()))
            if show_modal_dialog(dialog, "Batch Inbox review") == wx.ID_OK:
                self.select_page(dialog.GetSelection())
                self.editor.SetFocus()

    def import_images(self):
        if self.busy:
            return
        with wx.FileDialog(
            self,
            "Add local still images",
            wildcard="PNG or JPEG|*.png;*.jpg;*.jpeg",
            style=wx.FD_OPEN | wx.FD_MULTIPLE | wx.FD_FILE_MUST_EXIST,
        ) as dialog:
            if show_modal_dialog(dialog, "Add local still images") != wx.ID_OK:
                return
            paths = deque(Path(p) for p in dialog.GetPaths())
        if not paths or len(paths) + len(self.pages) > MAX_PAGES:
            self.say(f"Choose images that fit within the {MAX_PAGES}-page document limit.")
            return
        stop = self.ocr_cancel = Event()
        self.busy = True
        self.say("Adding images locally. Escape stops after the current image.")
        added = 0

        def advance():
            if not paths or stop.is_set():
                self.ocr_cancel = None
                self.finish(
                    f"Added {added} pages; {len(paths)} remaining. Save the session to keep them."
                )
                return
            source = paths.popleft()
            record = ScanPage(Path(self.storage.name) / f"inbox-{uuid4().hex}.png")
            existing = [p.image for p in self.pages]

            def ingest():
                available = MAX_SESSION - sum(path.stat().st_size for path in existing)
                return import_image(source, record.image, available)

            def received(result):
                nonlocal added
                if result.exception():
                    self.ocr_cancel = None
                    self.finish(
                        f"Stopped at {source.name}: {result.exception()}. {added} pages retained."
                    )
                    return
                record.import_evidence = result.result()
                self.pages.append(record)
                self.page_list.Append(f"Page {len(self.pages)}")
                if self.current is None:
                    self.select_page(0)
                self.unsaved = True
                added += 1
                advance()

            self.worker(ingest, received)

        advance()

    def batch_ocr(self, choose):
        if self.busy:
            return
        selected = list(self.pages)
        if choose:
            with wx.MultiChoiceDialog(
                self,
                "Select waiting or failed pages. Completed pages are skipped.",
                "Recognize selected inbox pages",
                self.inbox_rows(),
            ) as dialog:
                if show_modal_dialog(dialog, "Recognize selected inbox pages") != wx.ID_OK:
                    return
                selected = [self.pages[i] for i in dialog.GetSelections()]
        queue = deque(p for p in selected if needs_ocr(p))
        if not queue:
            self.say("No waiting or failed pages selected.")
            return
        stop = self.ocr_cancel = Event()
        self.busy = True
        self.say(f"Recognizing {len(queue)} pages locally. Escape stops the queue.")
        done = failed = 0

        def advance():
            if not queue or stop.is_set():
                self.ocr_cancel = None
                self.finish(
                    f"Batch ended. {done} recognized, {failed} failed, {len(queue)} waiting. "
                    "Open Batch Inbox page review for details."
                )
                return
            page = queue[0]
            turns = page.turns

            def received(result):
                nonlocal done, failed
                if not stop.is_set():
                    queue.popleft()
                    if result.exception():
                        page.problem = str(result.exception()) or "Recognition failed."
                        failed += 1
                    else:
                        text = result.result().text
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

            self.worker(lambda: self.read_working_page(page, turns, self.ocr, stop), received)

        advance()
