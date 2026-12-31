"""Scan's Batch menu: add pictures, read waiting pages, review them. One page at a time."""

from collections import deque
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from uuid import uuid4

import wx

from quill.apps.scan_assembly import AssemblyCommands
from quill.apps.scan_checked_rows import select_pages, unchanged_snapshot
from quill.apps.scan_folders import KEPT, Cancelled, FolderChoice
from quill.apps.scan_online import OnlineOcrCommands
from quill.io.ocr import ocr_image
from quill.io.scanning.acquisition import PageSource
from quill.io.scanning.alt_text import offer_file_alt_text
from quill.io.scanning.barcodes import note as code_note
from quill.io.scanning.barcodes import read_codes
from quill.io.scanning.document import ScanPage
from quill.io.scanning.folders import expand_folders
from quill.io.scanning.inbox import (
    KES_SUFFIX,
    PDF_SUFFIX,
    PICTURE_SUFFIXES,
    SESSION_SUFFIX,
    TEXT_SUFFIXES,
    PdfPasswordNeeded,
    expand,
    import_image,
    needs_ocr,
    review_state,
)
from quill.io.scanning.models import WINDOWS_ID, legacy_engine_id
from quill.io.scanning.recognition import recognize as recognize_selected
from quill.io.scanning.session import MAX_PAGES, MAX_SESSION
from quill.io.scanning.working_page import working_image
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    show_message_box,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size

OPEN_WILDCARD = "Pictures, PDFs and Kurzweil documents|" + ";".join(
    f"*{s}"
    for s in (
        *PICTURE_SUFFIXES,
        PDF_SUFFIX,
        KES_SUFFIX,
        *TEXT_SUFFIXES,
        SESSION_SUFFIX,
    )
)


def skipped_sentence(count):
    """The files left out of a paste or drop because Scan cannot read them."""
    if not count:
        return ""
    if count == 1:
        return " 1 file was not a picture, PDF or Kurzweil document and was skipped."
    return f" {count} files were not pictures, PDFs or Kurzweil documents and were skipped."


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
        profile = getattr(self, "active_scan_profile", None)
        prefs = replace(
            prefs,
            engine=profile.engine or prefs.engine if profile is not None else prefs.engine,
            language=(
                "+".join(profile.languages)
                if profile is not None and profile.languages
                else prefs.language
            ),
            threads=getattr(self.options, "ocr_threads", 0),
        )
        with working_image(record.working_source, turns) as source:
            if profile is None or not profile.denoise:
                if legacy_engine_id(prefs.engine) == WINDOWS_ID:
                    return ocr_image(source)
                return recognize_selected(source, prefs, stop)
            from quill.io.scanning.image_correction import CorrectionOptions, apply_correction

            with TemporaryDirectory(prefix="quill-scan-ocr-") as temporary:
                cleaned = Path(temporary) / "cleaned.png"
                apply_correction(
                    source,
                    0,
                    cleaned,
                    CorrectionOptions(inversion="off", median=True),
                    cancel=stop,
                )
                if legacy_engine_id(prefs.engine) == WINDOWS_ID:
                    return ocr_image(cleaned)
                return recognize_selected(cleaned, prefs, stop)

    def inbox_commands(self):
        return [
            *self.assembly_commands(),
            ("online_ocr", "Try online OCR...", self.try_online_ocr),
            ("import_images", "Add files...", self.import_images),
            ("folder_documents", "Save folder as separate documents...", self.folder_documents),
            ("ocr_chosen", "Read selected pages...", lambda: self.batch_ocr(True)),
            ("ocr_all", "Read all waiting pages", lambda: self.batch_ocr(False)),
            ("inbox_review", "Review batch pages...", self.inbox_review),
        ]

    def inbox_states(self):
        ready = not self.busy and any(needs_ocr(p) for p in self.pages)
        return {
            **self.assembly_states(),
            "import_images": not self.busy and len(self.pages) < MAX_PAGES,
            "folder_documents": not self.busy,
            "ocr_chosen": not self.busy and bool(self.pages),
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

    def import_images(self):
        if self.busy:
            return
        with wx.FileDialog(
            self,
            "Add files: pictures, PDFs, text, QUILL Scan sessions or Kurzweil documents",
            wildcard=OPEN_WILDCARD,
            style=wx.FD_OPEN | wx.FD_MULTIPLE | wx.FD_FILE_MUST_EXIST,
        ) as dialog:
            if show_modal_dialog(dialog, "Add files") != wx.ID_OK:
                return
            paths = [Path(p) for p in dialog.GetPaths()]
        self.add_pictures(paths)

    def folder_documents(self):
        from quill.io.scanning.folder_documents import import_folder_documents

        if self.busy:
            return
        with wx.DirDialog(self, "Choose the folder to import", style=wx.DD_DIR_MUST_EXIST) as dlg:
            if show_modal_dialog(dlg, "Choose folder to import") != wx.ID_OK:
                return
            folder = Path(dlg.GetPath())
        answer = show_message_box(
            "Include files in subfolders? No imports only the selected folder.",
            "Include subfolders",
            wx.YES_NO | wx.CANCEL | wx.NO_DEFAULT | wx.ICON_QUESTION,
            self,
        )
        if answer not in (wx.YES, wx.ID_YES, wx.NO, wx.ID_NO):
            return
        subfolders = answer in (wx.YES, wx.ID_YES)
        with wx.DirDialog(
            self, "Choose where to save the separate Scan documents", style=wx.DD_DIR_MUST_EXIST
        ) as dlg:
            if show_modal_dialog(dlg, "Choose output folder") != wx.ID_OK:
                return
            output = Path(dlg.GetPath())
        stop = self.ocr_cancel = Event()
        self.busy = True
        self.say("Saving separate documents locally. Escape stops after the current file.")

        def progress(index, total, source):
            def announce():
                if self.ocr_cancel is stop and not getattr(self, "closed", False):
                    self.say(f"Processing file {index} of {total}: {source.name}.")

            wx.CallAfter(announce)

        def finished(result):
            if self.ocr_cancel is stop:
                self.ocr_cancel = None
            if result.exception():
                self.finish(f"Folder import could not start: {result.exception()}")
                return
            items, stopped = result.result()
            counts = {
                status: sum(item.status == status for item in items)
                for status in ("saved", "failed", "skipped")
            }
            summary = (
                f"{counts['saved']} saved, {counts['failed']} failed, {counts['skipped']} skipped."
                + (" Stopped before the remaining files." if stopped else "")
            )
            self.finish(summary)
            details = (
                "\n\n".join(
                    f"{item.status.capitalize()}: {item.source}\n{item.detail}" for item in items
                )
                or "No files were processed."
            )
            with wx.Dialog(
                self,
                title="Separate document import results",
                style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            ) as dialog:
                root = wx.BoxSizer(wx.VERTICAL)
                root.Add(wx.StaticText(dialog, label="&Results:"), 0, wx.ALL, 8)
                body = wx.TextCtrl(
                    dialog,
                    value=summary + "\n\n" + details,
                    style=wx.TE_MULTILINE | wx.TE_READONLY,
                    size=dip_size(dialog, 600, 350),
                )
                body.SetHelpText(
                    "What happened to each file you imported as a separate document: "
                    "whether it was saved, skipped or failed, and why. Read it with the "
                    "arrow keys."
                )
                root.Add(body, 1, wx.EXPAND | wx.ALL, 8)
                close = wx.Button(dialog, wx.ID_CANCEL, "Close")
                close.SetHelpText("Close the results and return to Scan.")
                root.Add(close, 0, wx.ALL, 8)
                dialog.SetSizerAndFit(root)
                apply_modal_ids(dialog, affirmative_id=wx.ID_CANCEL, cancel_id=wx.ID_CANCEL)
                bind_close_button(dialog, close, modeless=False)
                body.SetFocus()
                show_modal_dialog(dialog, "Separate document import results")

        self.worker(
            lambda: import_folder_documents(
                folder,
                output,
                Path(self.storage.name),
                subfolders=subfolders,
                cancel=stop,
                progress=progress,
            ),
            finished,
        )

    def add_pictures(self, paths, origin="", then=None, read=True, caption="", completed=None):
        """Add pictures and PDF pages to the document, then read what needs it.

        The one way in for the file dialog, a drop, a paste and the phone
        folder. *origin* finishes the sentence ("from your phone folder");
        *then* runs after the pages are in, before reading. *read* False adds
        them without reading (a selfie has nothing to read). *caption*, when
        given, is each page's text, written by Scan rather than read: a selfie's
        "Selfie, 8 December 2026 at 1:30 PM..." line, so its page is not blank.
        If the import starts, *completed* receives whether every page was
        added; this does not mean the document has been saved.
        """
        paths = [Path(p) for p in paths]
        if self.busy:
            self.say("Scan is busy. Add the pictures again when it has finished.")
            return False
        # A pasted or dropped folder adds what is in it (scan_folders); files
        # Scan cannot read are counted and said, never silent.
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
                self.say(f"{where} {verb} no pictures, PDFs or Kurzweil documents Scan can read.")
            else:
                self.say("Those are not pictures, PDFs or Kurzweil documents Scan can read.")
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
        pdf_passwords: dict[str, str] = {}

        def expanded(result):
            if result.exception():
                error = result.exception()
                if isinstance(error, PdfPasswordNeeded):
                    with wx.PasswordEntryDialog(
                        self,
                        (
                            f"Enter the password for {error.path.name}. It is used only "
                            "for this import and is not stored."
                        ),
                        "Open protected PDF",
                    ) as dialog:
                        if show_modal_dialog(dialog, "Open protected PDF") == wx.ID_OK:
                            pdf_passwords[str(error.path)] = dialog.GetValue()
                            self.worker(do_expand, expanded)
                            return
                self.ocr_cancel = None
                self.finish(str(error))
                if completed is not None:
                    completed(False)
                return
            queue.extend(result.result())
            if len(queue) + len(self.pages) > MAX_PAGES:
                queue.clear()
                self.ocr_cancel = None
                self.finish(f"Those would pass the {MAX_PAGES}-page document limit. Nothing added.")
                if completed is not None:
                    completed(False)
                return
            advance()

        def advance():
            nonlocal added, carried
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
                if completed is not None:
                    completed(bool(added) and not queue and not stop.is_set())
                if added and read and not stop.is_set() and self.options.read_after_scan:
                    if any(needs_ocr(p) for p in self.pages):
                        self.batch_ocr(False)
                return
            incoming = queue.popleft()
            if incoming.page is not None:
                record = incoming.page
                record.acquired = PageSource(
                    "file",
                    file_name=incoming.name,
                )
                self.pages.append(record)
                self.page_list.Append(record.label(len(self.pages)))
                if self.current is None:
                    self.select_page(0)
                self.unsaved = True
                added += 1
                advance()
                return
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
                    if completed is not None:
                        completed(False)
                    return
                record.import_evidence, offered = result.result()
                carried += int(offered)
                record.acquired = (
                    PageSource("camera")
                    if origin == "from the camera"
                    else PageSource("file", file_name=incoming.name)
                )
                if incoming.picture in originals and not _scan_made(incoming.picture):
                    record.source_file = str(incoming.picture)
                if incoming.taken_from:
                    record.recognize(incoming.text)
                    taken = f"Text taken from {incoming.taken_from}, not read again."
                    record.notes = (taken, *incoming.notes)
                elif caption:
                    record.original = record.corrected = caption
                    record.attempted = True  # never read as a document later
                    record.notes = ("Written by Scan: a selfie has nothing on it to read.",)
                elif incoming.notes:
                    record.notes = incoming.notes
                self.pages.append(record)
                self.page_list.Append(f"Page {len(self.pages)}")
                if self.current is None:
                    self.select_page(0)
                self.unsaved = True
                added += 1
                advance()

            self.worker(ingest, received)

        def do_expand():
            arguments = (paths, Path(self.storage.name), stop.is_set)
            return (
                expand(*arguments, pdf_passwords=pdf_passwords)
                if pdf_passwords
                else expand(*arguments)
            )

        self.worker(do_expand, expanded)
        return True

    def batch_ocr(self, choose, quiet=False):
        if self.busy:
            return
        selected = tuple(self.pages)
        if choose:
            try:
                indices = select_pages(
                    self,
                    "Check pages to recognize locally, including previously read pages. "
                    "Retry text is held for review; original and corrected text stay unchanged.",
                    "Read selected pages",
                    self.inbox_rows(),
                    show=show_modal_dialog,
                )
            except ValueError as error:
                self.say(str(error))
                return
            if indices is None:
                return
            if self.busy or not unchanged_snapshot(selected, self.pages):
                self.say("The pages changed. Select pages again.")
                return
            selected = tuple(selected[i] for i in indices)
        # Automatic/background reading still only processes waiting pages.
        # An explicit selection includes retries, whose results remain candidates.
        wanted = (
            (lambda p: not p.attempted and not p.problem)
            if quiet
            else ((lambda _p: True) if choose else needs_ocr)
        )
        queue = deque(p for p in selected if wanted(p))
        if not queue:
            if not quiet:
                self.say("No pages selected." if choose else "No waiting or failed pages selected.")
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
                        if page.attempted or page.original or page.edited or page.corrected:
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
