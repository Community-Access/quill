"""Local commands that operate on one Scan page."""

from dataclasses import replace
from pathlib import Path

import wx

from quill.apps.scan_alt_text import ScanAltText
from quill.apps.scan_revise import ScanReviseMixin
from quill.apps.scan_text_export import DocumentTextExport
from quill.core.ai.reviewed_picture_alt import DECORATIVE_COPY_NOTE, is_decorative
from quill.core.atomic_io import atomic_copy
from quill.io.scanning.working_page import page_facts, working_image
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog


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
            self.finish(
                message if self.current is page else "Check finished for the previous page."
            )
            if self.current is page:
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
        if answer == wx.YES and self.current is page:
            page.corrected = page.candidate
            page.edited = self.unsaved = True
            self.editor.ChangeValue(page.corrected)
            self.say("Editor text replaced. Original OCR retained.")

    def export_pdf(self, selected=None):
        from threading import Event

        from quill.io.scanning.searchable_pdf import export_pdf

        if self.busy or not self.pages:
            return
        if (
            show_message_box(
                "Run fresh local Tesseract OCR on the chosen working images in order? "
                "Editor corrections are excluded. OCR can miss text. A page with no recognized "
                "text stops export. Use Escape to cancel.",
                "Export searchable PDF",
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            != wx.YES
        ):
            return
        with wx.FileDialog(
            self,
            "Choose a new PDF filename",
            wildcard="PDF (*.pdf)|*.pdf",
            style=wx.FD_SAVE,
            **self.save_dialog_defaults(".pdf"),
        ) as dialog:
            if show_modal_dialog(dialog, "Export searchable PDF") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
            self.remember_folder(target)
        pages = tuple((p.working_source, p.turns) for p in (selected or self.pages))
        stop = self.ocr_cancel = Event()
        prefs = self.ocr
        self.busy = True
        self.say("Exporting searchable PDF with local Tesseract.")

        def complete(result):
            self.ocr_cancel = None
            error = result.exception()
            self.finish(f"PDF export stopped. {error}" if error else "Searchable PDF saved.")

        self.worker(lambda: export_pdf(pages, target, prefs, stop), complete)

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

        page = self.current
        turns = page.turns
        with wx.FileDialog(
            self,
            "Save safe copy to a new file",
            wildcard="PNG (*.png)|*.png|JPEG (*.jpg)|*.jpg",
            style=wx.FD_SAVE,
        ) as dialog:
            if show_modal_dialog(dialog, "Save safe copy to a new file") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
            format_name = ("PNG", "JPEG")[dialog.GetFilterIndex()]
        accepted = getattr(self, "share_mask", None)
        if accepted and accepted[0] != page.page_id:
            accepted = None
        with wx.TextEntryDialog(
            self,
            "Enter black rectangles as left, top, width, height percentages "
            "of the working page, one per line. Leave blank for none. "
            "Review visible private details yourself.",
            "Redact safe copy",
            value=",".join(map(str, accepted[2])) if accepted else "",
            style=wx.OK | wx.CANCEL | wx.TE_MULTILINE,
        ) as dialog:
            if show_modal_dialog(dialog, "Redact safe copy") != wx.ID_OK:
                return
            region_text = dialog.GetValue()
        self.busy = True
        self.say("Preparing local share copy.")

        def prepare():
            regions = [
                [float(n) for n in line.split(",")]
                for line in region_text.splitlines()
                if line.strip()
            ]
            with working_image(page.working_source, turns) as source:
                if accepted:
                    from quill.io.scanning.card_regions import regions as inspect_regions

                    if inspect_regions(source).version != accepted[1]:
                        raise ValueError("Working side changed. Review the mask again.")
                return prepare_share_picture(source, format_name, regions)

        def reviewed(result):
            if result.exception() or self.current is not page or page.turns != turns:
                self.finish(str(result.exception() or "Page changed. Choose the page again."))
                return
            import io

            picture = result.result()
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
                    )
                )
                info = f"{format_name}, {w} by {h} pixels."
                info += f" Redactions in percent: {region_text.strip() or 'none'}."
                if (page.alt_short or page.alt_extended) and page.alt_version != picture.version:
                    info += " Review this draft for the current picture."
                layout.Add(wx.StaticText(dialog, label=info))
                dialog.SetHelpText(
                    "Review the rendered picture and redaction locations. You can copy either "
                    "description. Check approval to include the text in this image file."
                )
                controls = []
                # A decorative page has nothing to embed; its kept words never
                # reach these boxes, so they cannot be written into the copy.
                decorative = is_decorative(page.alt_purpose)
                for label, value in (
                    ("Short accessibility text", page.alt_short),
                    ("Extended description", page.alt_extended),
                ):
                    layout.Add(wx.StaticText(dialog, label=label))
                    control = wx.TextCtrl(
                        dialog, value="" if decorative else value, style=wx.TE_MULTILINE, name=label
                    )
                    control.SetEditable(not decorative)
                    controls.append(control)
                    layout.Add(control, flag=wx.EXPAND)
                if decorative:
                    layout.Add(wx.StaticText(dialog, label=DECORATIVE_COPY_NOTE))
                embed = wx.CheckBox(
                    dialog, label="I approve embedding this text in this picture copy"
                )
                embed.Enable(not decorative)
                layout.Add(embed)
                layout.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL))
                apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
                dialog.SetSizerAndFit(layout)
                controls[0].SetFocus()
                if show_modal_dialog(dialog, "Review safe copy") != wx.ID_OK:
                    self.finish("Share copy cancelled.")
                    return
                short, extended = [control.GetValue() for control in controls]
                if decorative:
                    short, extended = page.alt_short, page.alt_extended  # kept as they were
                approval = (
                    (picture.version, short, extended)
                    if embed.IsChecked() and not decorative
                    else None
                )

            def saved(outcome):
                if outcome.exception():
                    self.finish(f"Share copy failed: {outcome.exception()}")
                    return
                if not decorative:  # a decorative page's kept words are left as they were
                    page.alt_short, page.alt_extended = short, extended
                    page.alt_version = picture.version if approval else ""
                self.unsaved = True
                self.finish("Safe copy saved.")

            self.worker(lambda: picture.save(target, approval, app="QUILL Scan"), saved)

        self.worker(prepare, reviewed)
