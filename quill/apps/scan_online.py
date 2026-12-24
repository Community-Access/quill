"""Keyboard review for one explicitly selected raster, sent on the shared reviewed route."""

import os
import sys
from io import BytesIO
from pathlib import Path

import wx

from quill.io.scanning.online_review import (
    OcrComparison,
    review_pdf,
    review_scan,
    selected_pdf_text,
)
from quill.stability.safe_mode import should_enable_safe_mode
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size

#: What a person can truthfully say before a page leaves: they cannot review
#: pixels they cannot see, only that they know of nothing private on it.
CONSENT = "I approve sending this page. It holds nothing private that I know of."
#: Re-asked, in place, when the page number is not one.
PAGE_NUMBER_HELP = "Enter the page number as a whole number, such as 1."


def page_number(text):
    """The PDF page number typed in *text*, or None when it is not a whole number above 0."""
    text = text.strip()
    if not text.isdecimal() or int(text) < 1:
        return None
    return int(text)


def review_dialog(
    frame,
    title,
    description,
    raster=None,
    comparison=None,
    replacement=False,
    consent_label=CONSENT,
    send_label="Send this page",
    accept_label="",
    cancel_label="",
):
    with wx.Dialog(frame, title=title) as dialog:
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(wx.StaticText(dialog, label=description), 0, wx.ALL, 8)
        if raster is not None:
            image = wx.Image(BytesIO(raster.pixels))
            scale = min(1, 560 / image.Width, 360 / image.Height)
            bitmap = wx.StaticBitmap(
                dialog,
                bitmap=wx.Bitmap(
                    image.Scale(max(1, int(image.Width * scale)), max(1, int(image.Height * scale)))
                ),
            )
            bitmap.SetName("Preview of selected pixels")
            layout.Add(bitmap, 0, wx.ALL, 8)
        if comparison is not None:
            # Each entry is (name, value, help): the caller knows what the text is.
            for name, value, help_text in comparison:
                layout.Add(wx.StaticText(dialog, label=name), 0, wx.LEFT, 8)
                field = wx.TextCtrl(
                    dialog,
                    value=value,
                    name=name,
                    size=dip_size(dialog, 520, 90),
                    style=wx.TE_MULTILINE | wx.TE_READONLY,
                )
                field.SetName(name)
                field.SetHelpText(help_text)
                layout.Add(field, 0, wx.EXPAND | wx.ALL, 8)
        consent = None
        if raster is not None:
            consent = wx.CheckBox(dialog, label=consent_label)
            consent.SetHelpText(
                "Check this once you have decided the picture above may leave this "
                "computer. The send button stays unavailable until you do, and Cancel "
                "sends nothing."
            )
            layout.Add(consent, 0, wx.ALL, 8)
        buttons = dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        layout.Add(buttons, 0, wx.ALL | wx.EXPAND, 8)
        accept = dialog.FindWindowById(wx.ID_OK)
        accept.SetLabel(
            send_label
            if consent
            else accept_label or ("Replace editor text" if replacement else "Done")
        )
        if consent:
            accept.Disable()
            consent.Bind(wx.EVT_CHECKBOX, lambda event: accept.Enable(consent.GetValue()))
        cancel = dialog.FindWindowById(wx.ID_CANCEL)
        cancel.SetLabel(cancel_label or ("Keep current text" if replacement else "Cancel"))
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        cancel.SetDefault()
        cancel.SetFocus()
        dialog.SetSizerAndFit(layout)
        return show_modal_dialog(dialog, title) == wx.ID_OK and (not consent or consent.GetValue())


class OnlineOcrCommands:
    online_handler = None

    def online_route(self):
        if should_enable_safe_mode(sys.argv[1:], os.environ):
            raise ValueError("Safe Mode blocks online OCR.")
        if self.current and (self.current.pair_id or self.current.side):
            raise ValueError("Sensitive sides stay local.")
        if self.online_handler is None:
            from quill.apps.scan_online_route import SharedOcrRoute

            self.online_handler = SharedOcrRoute(self)
        route = self.online_handler.eligible_route()
        if not route or len(route) != 3 or not all(route):
            raise ValueError("A supported provider and billing-enabled API key are required.")
        return tuple(route)

    def try_online_ocr(self):
        if self.busy:
            return
        focus = wx.Window.FindFocus()

        def finish(message):
            self.finish(message)
            if focus and focus.IsShownOnScreen():
                focus.SetFocus()

        try:
            route = self.online_route()
            with wx.SingleChoiceDialog(
                self,
                "Choose one page to review.",
                "Try online OCR",
                ["Current working page", "Select a PDF page"],
            ) as chooser:
                if show_modal_dialog(chooser, "Try online OCR") != wx.ID_OK:
                    finish("Online OCR cancelled.")
                    return
                pdf = chooser.GetSelection() == 1
            if pdf:
                with wx.FileDialog(
                    self,
                    "Choose a local PDF",
                    wildcard="PDF (*.pdf)|*.pdf",
                    style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
                ) as dlg:
                    if show_modal_dialog(dlg, "Choose PDF") != wx.ID_OK:
                        finish("PDF selection cancelled.")
                        return
                    path = Path(dlg.GetPath())
                number = self.ask_page_number()
                if number is None:
                    finish("Page selection cancelled.")
                    return
                page = None
                label = f"PDF page {number}"

                def prepare():
                    return review_pdf(path, (number,), confirmed_non_sensitive=True)[0]

            else:
                page = self.current
                if page is None:
                    raise ValueError("Select a page first.")
                label = f"Working page {self.pages.index(page) + 1}"

                def prepare():
                    return review_scan(page, confirmed_non_sensitive=True)

            previous = page.corrected if page else ""
            self.busy = True
            self.say("Preparing a local review copy.")
        except (ValueError, OSError) as error:
            finish(str(error))
            return

        def ready(result):
            try:
                raster, local = result.result()
                if self.online_route() != route or (page and self.current is not page):
                    raise ValueError("Selection or provider changed. Review again.")
                if not review_dialog(
                    self,
                    "Review online OCR request",
                    f"{label}. Send these pixels for transcription to {route[0]} at {route[1]} "
                    f"using {route[2]}? A billing-enabled API key is required. Usage is separately "
                    "billable. Cancel keeps the page local.",
                    raster=raster,
                    comparison=[
                        (
                            "Existing local text",
                            local,
                            "The text Scan already read from these pixels on this computer, "
                            "so you can judge whether an online reading is worth paying for.",
                        )
                    ],
                ):
                    finish("Online OCR declined. No page sent.")
                    return

                def submit():
                    if (
                        self.online_route() != route
                        or (page and self.current is not page)
                        or prepare().version != raster.version
                    ):
                        raise ValueError("Page or provider changed. Review again.")
                    return self.online_handler.transcribe(raster.pixels, route)

                self.worker(submit, lambda outcome: completed(outcome, raster, local))
            except Exception as error:
                finish(str(error) if isinstance(error, ValueError) else "Page review failed.")
                return

        def completed(result, raster, local_text):
            try:
                text = result.result()
                if not isinstance(text, str) or not text.strip() or len(text) > 100_000:
                    raise ValueError("No usable transcription was returned.")
                if page and self.current is not page:
                    raise ValueError("Current page changed. Editor preserved.")
                apply = review_dialog(
                    self,
                    "Compare online OCR",
                    label,
                    comparison=[
                        (
                            "Current local text",
                            page.corrected if page else local_text,
                            "The page's text as it stands in Scan now, read on this computer "
                            "and including your corrections.",
                        ),
                        (
                            "Online transcription",
                            text,
                            "What the online service read from the same pixels. The button "
                            "below uses it; Cancel keeps the text you already have.",
                        ),
                    ],
                    replacement=page is not None,
                    # A PDF page has no page in Scan to replace: the paid
                    # transcription becomes one, or goes to the clipboard.
                    accept_label="" if page else "Add as a page",
                    cancel_label="" if page else "Copy text and close",
                )
                if page is None:
                    named = f"{label} of {path.name}"
                    self.keep_online_text(raster.pixels, text, named, apply, finish)
                    return
                if apply:
                    if not OcrComparison(page.page_id, raster.version, previous, text).apply(
                        page, explicitly_replace=True
                    ):
                        raise ValueError("Page or editor changed. Edits preserved.")
                    self.editor.ChangeValue(page.corrected)
                    self.unsaved = True
                finish("Online OCR comparison finished.")
            except Exception as error:
                finish(
                    str(error)
                    if isinstance(error, ValueError)
                    else "Online OCR failed. Edits retained."
                )

        def load():
            raster = prepare()
            local = selected_pdf_text(path, number) if pdf else previous
            return raster, local

        self.worker(load, ready)

    def ask_page_number(self):
        """The PDF page to review, asked again in a plain sentence until it is a number."""
        prompt, value = "Enter one page number.", "1"
        while True:
            with wx.TextEntryDialog(self, prompt, "Choose PDF page", value) as dlg:
                if show_modal_dialog(dlg, "Choose PDF page") != wx.ID_OK:
                    return None
                value = dlg.GetValue()
            number = page_number(value)
            if number is not None:
                return number
            prompt = PAGE_NUMBER_HELP

    def keep_online_text(self, pixels, text, label, add, finish):
        """Keep a PDF page's paid transcription: as a new page, or on the clipboard."""
        from quill.apps.scan_context import copy_text

        def copied(lead):
            if copy_text(text):
                return f"{lead} The online text is on the clipboard."
            return f"{lead} The clipboard is busy, so the online text was not kept."

        if not add:
            finish(copied("No page added."))
            return
        from uuid import uuid4

        from quill.core.atomic_io import atomic_output
        from quill.io.scanning.document import ScanPage
        from quill.io.scanning.session import MAX_PAGES, MAX_SESSION

        if len(self.pages) >= MAX_PAGES:
            finish(copied(f"Scan holds {MAX_PAGES} pages at most, so no page was added."))
            return
        record = ScanPage(Path(self.storage.name) / f"online-{uuid4().hex}.png")
        existing = [p.image for p in self.pages]

        def store():
            if sum(path.stat().st_size for path in existing) + len(pixels) > MAX_SESSION:
                raise ValueError("full")
            with atomic_output(record.image, require_nonempty=True) as temporary:
                temporary.write_bytes(pixels)

        def stored(result):
            if result.exception():
                finish(copied("Could not add the page."))
                return
            record.recognize(text)
            record.notes = (f"Text from online OCR of {label}.",)
            self.pages.append(record)
            self.page_list.Append(f"Page {len(self.pages)}")
            if self.current is None:
                self.select_page(0)
            self.unsaved = True
            finish(f"Added page {len(self.pages)} with the online text.")

        self.worker(store, stored)
