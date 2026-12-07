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


def review_dialog(
    frame,
    title,
    description,
    raster=None,
    comparison=None,
    replacement=False,
    consent_label="I reviewed these pixels and confirm they are non-sensitive",
    send_label="Send this page",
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
            for name, value in comparison:
                layout.Add(wx.StaticText(dialog, label=name), 0, wx.LEFT, 8)
                field = wx.TextCtrl(
                    dialog,
                    value=value,
                    name=name,
                    size=dip_size(dialog, 520, 90),
                    style=wx.TE_MULTILINE | wx.TE_READONLY,
                )
                field.SetName(name)
                layout.Add(field, 0, wx.EXPAND | wx.ALL, 8)
        consent = None
        if raster is not None:
            consent = wx.CheckBox(dialog, label=consent_label)
            layout.Add(consent, 0, wx.ALL, 8)
        buttons = dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        layout.Add(buttons, 0, wx.ALL | wx.EXPAND, 8)
        accept = dialog.FindWindowById(wx.ID_OK)
        accept.SetLabel(
            send_label if consent else ("Replace editor text" if replacement else "Done")
        )
        if consent:
            accept.Disable()
            consent.Bind(wx.EVT_CHECKBOX, lambda event: accept.Enable(consent.GetValue()))
        cancel = dialog.FindWindowById(wx.ID_CANCEL)
        cancel.SetLabel("Keep current text" if replacement else "Cancel")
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
                with wx.TextEntryDialog(
                    self, "Enter one page number.", "Choose PDF page", "1"
                ) as dlg:
                    if show_modal_dialog(dlg, "Choose PDF page") != wx.ID_OK:
                        finish("Page selection cancelled.")
                        return
                    number = int(dlg.GetValue())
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
                    comparison=[("Existing local text", local)],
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

                self.worker(submit, lambda outcome: completed(outcome, raster.version, local))
            except Exception as error:
                finish(str(error) if isinstance(error, ValueError) else "Page review failed.")
                return

        def completed(result, version, local_text):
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
                        ("Current local text", page.corrected if page else local_text),
                        ("Online transcription", text),
                    ],
                    replacement=page is not None,
                )
                if page and apply:
                    if not OcrComparison(page.page_id, version, previous, text).apply(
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
