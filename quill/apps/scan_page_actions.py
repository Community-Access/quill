"""Local commands that operate on one Scan page."""

from dataclasses import replace
from pathlib import Path

import wx

from quill.apps.scan_alt_text import STALE, ScanAltText
from quill.apps.scan_revise import ScanReviseMixin
from quill.apps.scan_text_export import EXISTS, DocumentTextExport, save_problem
from quill.core.ai.reviewed_picture_alt import DECORATIVE_COPY_NOTE, is_decorative
from quill.core.atomic_io import atomic_copy
from quill.io.scanning.working_page import page_facts, working_image
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog
from quill.ui.dpi import dip_size

REDACT_PROMPT = (
    "To black out part of the page, type four numbers separated by commas: left, top, "
    "width and height, each a percent of the page. One rectangle per line. "
    "Leave blank to black out nothing."
)
REDACT_AGAIN = (
    "Enter four numbers separated by commas, one rectangle per line. "
    "Each is a percent of the page, and each rectangle must fit on the page."
)
NO_TESSERACT = (
    "Save as searchable PDF needs Tesseract, and it is not installed. "
    "Choose Read, Get Tesseract, then try again."
)
NO_WORDS = (
    "This page has no alternative text yet, so nothing can be embedded. "
    "Write it with Page, Alternative text for page image."
)


def parse_regions(text):
    """The rectangles typed in *text* as lists of four percents, or None when any line is wrong.

    Checked on the UI thread before any work, so a typing slip is re-asked in a
    sentence instead of reaching the worker as Python's own message.
    """
    regions = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = [part.strip().rstrip("%") for part in line.split(",")]
        try:
            values = [float(part) for part in parts]
        except ValueError:
            return None
        if len(values) != 4 or not all(0 <= v <= 100 for v in values):
            return None
        left, top, width, height = values
        if width <= 0 or height <= 0 or left + width > 100 or top + height > 100:
            return None
        regions.append(values)
    return regions


class ScanPageActions(ScanAltText, ScanReviseMixin, DocumentTextExport):
    """Page commands; alternative text and Revise this copy live in their own mixins."""

    def turn_page(self, action):
        page = self.current
        page.orient(action)
        self.unsaved = True
        self.say(f"Working copy rotated {page.turns * 90} degrees clockwise from original.")

    def check_page(self):
        page = self.current
        snapshot = replace(page)
        self.busy = True
        self.say("Checking page locally.")

        def checked(result):
            message = "Image unavailable or unreadable." if result.exception() else result.result()
            if self.current is not page:
                self.finish("Check finished for the previous page.")
                return
            # The box reads the result; speaking it too would say it twice (GATE-13).
            self.handle = None
            self.busy = False
            self.state = message
            self.last_message = message  # Shift+F12 repeats it, as for every result
            self.update()
            show_message_box(message, "Check this page", wx.OK, self)

        self.worker(lambda: page_facts(snapshot), checked)

    def review_retry(self):
        page = self.current
        if page.candidate is None:
            return
        answer = show_message_box(
            page.candidate + "\n\nReplace this page’s editor text with the retry result?",
            "Review retry text",
            wx.YES_NO | wx.NO_DEFAULT,
            self,
        )
        if answer != wx.YES:
            self.say("Kept your text.")
        elif self.current is page:
            page.corrected = page.candidate
            page.edited = self.unsaved = True
            self.editor.ChangeValue(page.corrected)
            self.say("Editor text replaced. Original OCR retained.")

    def export_pdf(self, selected=None):
        from threading import Event

        from quill.io.scanning.models import TESSERACT_ID
        from quill.io.scanning.recognition import engine_available

        if self.busy or not self.pages:
            return
        # Asked before the question and the file dialog, not after them.
        if not engine_available(self.ocr, TESSERACT_ID):
            self.say(NO_TESSERACT)
            return
        if (
            show_message_box(
                "Scan reads the pages again with Tesseract to make the PDF's searchable "
                "text, so your corrections are not in it; Save all text keeps them. "
                "A page where Tesseract finds no text stops the save. Continue?",
                "Save as searchable PDF",
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            != wx.YES
        ):
            return
        with wx.FileDialog(
            self,
            "Save as searchable PDF",
            wildcard="PDF (*.pdf)|*.pdf",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            **self.save_dialog_defaults(".pdf"),
        ) as dialog:
            if show_modal_dialog(dialog, "Save as searchable PDF") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
            # Only an existing destination could have prompted for replacement.
            # A new file may appear while the worker is waiting or reading pages.
            overwrite = target.exists()
            self.remember_folder(target)
        pages = tuple((p.working_source, p.turns) for p in (selected or self.pages))
        stop = self.ocr_cancel = Event()
        prefs = self.ocr
        self.busy = True
        self.say("Saving a searchable PDF with Tesseract. Escape cancels.")

        def complete(result):
            self.ocr_cancel = None
            error = result.exception()
            self.finish(
                f"PDF not saved. {save_problem(error)}" if error else "Searchable PDF saved."
            )

        # Imported here, not at the top: the Tesseract check above needs no PDF library.
        from quill.io.scanning.searchable_pdf import export_pdf

        self.worker(lambda: export_pdf(pages, target, prefs, stop, overwrite=overwrite), complete)

    def export_working(self):
        page = self.current
        with wx.FileDialog(
            self,
            "Save working image copy",
            wildcard="PNG image (*.png)|*.png",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            if show_modal_dialog(dialog, "Save working image copy") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        self.busy = True
        self.say("Saving working copy.")

        def export():
            with working_image(page.working_source, page.turns) as source:
                atomic_copy(source, target)

        self.worker(
            export,
            lambda result: self.finish(
                "Could not save working image."
                if result.exception()
                else "Working image copy saved."
            ),
        )

    def share_page(self):
        from quill.io.picture_clean_copy import prepare_share_picture
        from quill.io.scanning.alt_text import needs_review, page_picture

        page = self.current
        turns = page.turns
        message = "Save safe copy to a new file"
        while True:
            with wx.FileDialog(
                self,
                message,
                wildcard="PNG (*.png)|*.png|JPEG (*.jpg)|*.jpg",
                style=wx.FD_SAVE,
            ) as dialog:
                if show_modal_dialog(dialog, "Save safe copy to a new file") != wx.ID_OK:
                    return
                target = Path(dialog.GetPath())
                format_name = ("PNG", "JPEG")[dialog.GetFilterIndex()]
            # A safe copy is only ever a new file: asked again here, not refused at the end.
            if not target.exists():
                break
            message = EXISTS
        accepted = getattr(self, "share_mask", None)
        if accepted and accepted[0] != page.page_id:
            accepted = None
        prompt, region_text = REDACT_PROMPT, ",".join(map(str, accepted[2])) if accepted else ""
        while True:
            with wx.TextEntryDialog(
                self,
                prompt,
                "Redact safe copy",
                value=region_text,
                style=wx.OK | wx.CANCEL | wx.TE_MULTILINE,
            ) as dialog:
                if show_modal_dialog(dialog, "Redact safe copy") != wx.ID_OK:
                    return
                region_text = dialog.GetValue()
            regions = parse_regions(region_text)
            if regions is not None:
                break
            prompt = REDACT_AGAIN
        self.busy = True
        self.say("Preparing local share copy.")

        def prepare():
            with working_image(page.working_source, turns) as source:
                if accepted:
                    from quill.io.scanning.card_regions import regions as inspect_regions

                    if inspect_regions(source).version != accepted[1]:
                        raise ValueError("Working side changed. Review the mask again.")
                copy = prepare_share_picture(source, format_name, regions)
            # The page's words are bound to its own picture, not to this redacted copy.
            stale = needs_review(page, page_picture(page.working_source, turns)[0].version)
            return copy, stale

        def reviewed(result):
            error = result.exception()
            if error or self.current is not page or page.turns != turns:
                self.finish(
                    (str(error) if isinstance(error, ValueError) else "Could not read the page.")
                    if error
                    else "Page changed. Choose the page again."
                )
                return
            import io

            picture, stale = result.result()
            # Read here, never written: the page's alternative text belongs to
            # the Alternative text window, which binds it to the page's picture.
            decorative = is_decorative(page.alt_purpose)
            short, extended = ("", "") if decorative else (page.alt_short, page.alt_extended)
            words = bool(short.strip() or extended.strip())
            with wx.Dialog(self, title="Review safe copy") as dialog:
                layout = wx.BoxSizer(wx.VERTICAL)
                preview = wx.Image(io.BytesIO(picture.encoded))
                w, h = preview.GetSize()
                scale = min(1, 400 / w, 220 / h)
                layout.Add(
                    wx.StaticBitmap(
                        dialog,
                        bitmap=wx.Bitmap(
                            preview.Scale(max(1, int(w * scale)), max(1, int(h * scale)))
                        ),
                    ),
                    0,
                    wx.ALL,
                    8,
                )
                blacked = "; ".join(
                    " ".join(line.split()) for line in region_text.splitlines() if line.strip()
                )
                info = f"{format_name}, {w} by {h} pixels. " + (
                    f"Blacked out, in percent: {blacked}." if blacked else "Nothing blacked out."
                )
                if decorative:
                    info += " " + DECORATIVE_COPY_NOTE
                elif not words:
                    info += " " + NO_WORDS
                elif stale:
                    info += " " + STALE
                layout.Add(wx.StaticText(dialog, label=info), 0, wx.ALL, 8)
                dialog.SetHelpText(
                    "Check the copy before it is saved: its size, what is blacked out, and "
                    "the page's alternative text, which you can embed in the copy. To change "
                    "the words, cancel and choose Page, Alternative text for page image."
                )
                first = None
                for label, value, explained in (
                    (
                        "&Alternative text:",
                        short,
                        "The page's alternative text. Read only here; it is what gets embedded.",
                    ),
                    (
                        "&Long description:",
                        extended,
                        "The page's long description. Read only here; it is embedded too.",
                    ),
                ):
                    if not value.strip():
                        continue
                    layout.Add(wx.StaticText(dialog, label=label), 0, wx.LEFT | wx.RIGHT, 8)
                    box = wx.TextCtrl(
                        dialog,
                        value=value,
                        style=wx.TE_MULTILINE | wx.TE_READONLY,
                        size=dip_size(dialog, 420, 60),
                        name=label.replace("&", "").rstrip(":"),
                    )
                    box.SetHelpText(explained)
                    layout.Add(box, 0, wx.EXPAND | wx.ALL, 8)
                    first = first or box
                embed = wx.CheckBox(dialog, label="&Embed this text in the copy")
                embed.SetHelpText(
                    "Put the alternative text inside the picture file, where other apps "
                    "and screen readers can find it. Off when the page has no text to embed."
                )
                embed.Enable(words and not decorative)
                layout.Add(embed, 0, wx.ALL, 8)
                layout.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL, 8)
                apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
                dialog.SetSizerAndFit(layout)
                (first or dialog.FindWindowById(wx.ID_OK)).SetFocus()
                if show_modal_dialog(dialog, "Review safe copy") != wx.ID_OK:
                    self.finish("Share copy cancelled.")
                    return
                embedded = embed.IsEnabled() and embed.IsChecked()
            approval = (picture.version, short, extended) if embedded else None

            def saved(outcome):
                if outcome.exception():
                    self.finish(f"Safe copy not saved. {save_problem(outcome.exception())}")
                    return
                self.finish(
                    "Safe copy saved with its alternative text." if approval else "Safe copy saved."
                )

            self.worker(lambda: picture.save(target, approval, app="QUILL Scan"), saved)

        self.worker(prepare, reviewed)
