"""Experimental, local-only business card capture and review."""

from dataclasses import replace
from io import BytesIO
from threading import Event

import wx
from PIL import Image, ImageOps

from quill.apps.scan_why_not import BUSINESS_CARDS_OFF
from quill.io.scanning import start_flatbed
from quill.io.scanning.card_split import MAX_CARDS
from quill.io.scanning.card_workflow import process_cards
from quill.io.scanning.models import DOCLING_ID, legacy_engine_id
from quill.io.scanning.recognition import engine_available
from quill.io.scanning.working_page import working_image
from quill.ui.accessible_group import GroupedRadioBox
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog

TITLE = "Business Cards to Contacts (Experimental)"
DESCRIPTION = (
    "Read up to ten separate cards locally. Review every field before saving; "
    "Scan can miss cards or misread text. Separate cards with clear gaps. "
    "AI cleanup and direct contact imports are not available."
)
NOT_SURE = "I am not sure"
CARD_COUNTS = (NOT_SURE, *(str(number) for number in range(1, MAX_CARDS + 1)))


class ScanCards:
    def card_states(self):
        """The opt-in dialog is available while idle; source choice happens in the command."""
        return {
            "experimental_cards": not self.busy,
            "business_cards": not self.busy and self.options.experimental_business_cards,
        }

    def cards_finished(self, message):
        self.handle = None
        self.ocr_cancel = None
        self.busy = False
        self.say(message)

    def configure_experimental_cards(self):
        if self.busy:
            self.say("Finish the current operation first.")
            return
        with wx.Dialog(self, title="Experimental Features") as dialog:
            root = wx.BoxSizer(wx.VERTICAL)
            description_label = wx.StaticText(dialog, label=DESCRIPTION)
            description_label.Wrap(dialog.FromDIP(540))
            root.Add(description_label, 0, wx.ALL, 10)
            enable = wx.CheckBox(dialog, label="Enable &Business Cards to Contacts (Experimental)")
            enable.SetValue(self.options.experimental_business_cards)
            enable.SetHelpText(
                "Off by default. Enable to use the experimental Page menu command. "
                "You can turn it off at any time; existing files are unaffected."
            )
            root.Add(enable, 0, wx.ALL, 10)
            root.Add(dialog.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 10)
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
            dialog.SetSizerAndFit(root)
            enable.SetFocus()
            if show_modal_dialog(dialog, "Experimental Features") == wx.ID_OK:
                if self.save_scan_options(
                    replace(self.options, experimental_business_cards=enable.GetValue())
                ):
                    self.say("Experimental features saved.")

    def business_cards(self):
        if self.busy:
            self.say("Finish the current operation first.")
            return
        if not self.options.experimental_business_cards:
            self.say(BUSINESS_CARDS_OFF)
            return
        prefs = replace(self.ocr, threads=self.options.ocr_threads)
        if legacy_engine_id(prefs.engine) == DOCLING_ID or not engine_available(prefs):
            self.say(
                "Choose an installed text reading model other than Granite Docling "
                "before reading cards."
            )
            return
        with wx.Dialog(self, title="Business Cards to Contacts (Experimental)") as dialog:
            layout = wx.BoxSizer(wx.VERTICAL)
            description_label = wx.StaticText(dialog, label=DESCRIPTION)
            description_label.Wrap(dialog.FromDIP(540))
            layout.Add(description_label, 0, wx.ALL, 10)
            source = GroupedRadioBox(
                dialog,
                label="Card &source",
                choices=["Selected page", "Scan the flatbed now"],
                majorDimension=1,
                style=wx.RA_SPECIFY_COLS,
            )
            source.SetName("Card source")
            source.SetSelection(0 if self.current else 1)
            source.SetHelpText("Use a selected photo or page, or acquire a new flatbed image.")
            layout.Add(source, 0, wx.ALL, 10)
            layout.Add(wx.StaticText(dialog, label="&Expected card count"), 0, wx.LEFT, 10)
            expected = wx.Choice(dialog, choices=list(CARD_COUNTS), name="Expected card count")
            expected.SetSelection(0)
            expected.SetHelpText(
                "How many cards you placed. Choose a number and Scan warns you when it finds "
                "more or fewer. With I am not sure, it only says how many it found."
            )
            layout.Add(expected, 0, wx.ALL, 10)
            single = wx.CheckBox(dialog, label="&Use entire image as one card")
            single.SetHelpText("For a closely cropped single card only; bypass outline detection.")
            layout.Add(single, 0, wx.ALL, 10)
            layout.Add(dialog.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL | wx.EXPAND, 10)
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
            dialog.SetSizerAndFit(layout)
            source.SetFocus()
            if show_modal_dialog(dialog, TITLE) != wx.ID_OK:
                return
            count, whole, flatbed = (
                expected.GetSelection() or None,  # the first row, I am not sure, is no count
                single.GetValue(),
                source.GetSelection() == 1,
            )
        if whole and count not in (None, 1):
            self.say("Use entire image is for one card. Set the count to 1 or I am not sure.")
            return
        if flatbed:
            self.capture_card_glass(count, whole, prefs)
        elif self.current is None:
            self.say("Choose a page or photograph first.")
        else:
            page = self.current
            if page.pair_id:
                # Existing Card sides also represents sensitive IDs/payment cards.
                # Never decode their contact/barcode payloads via this experimental command.
                self.say("Card sides are treated as sensitive. Use a separate business-card photo.")
                return
            source_path, turns = page.working_source, page.turns

            def load():
                with working_image(source_path, turns) as source_file:
                    with Image.open(source_file) as original:
                        if original.width * original.height > 40_000_000:
                            raise ValueError("Page exceeds the 40 megapixel card limit.")
                        return ImageOps.exif_transpose(original).convert("RGB")

            self.read_card_glass(load, count, whole, prefs)

    def capture_card_glass(self, count, whole, prefs):
        index = self.scanners.GetSelection()
        if not 0 <= index < len(self.devices):
            self.say("Select a flatbed scanner or press F4 to refresh scanners, then try again.")
            return
        self.busy = True
        self.say("Acquiring business cards. Escape cancels.")
        profile = getattr(self, "active_scan_profile", None)
        kwargs = (
            {}
            if profile is None
            else {"dpi": profile.dpi, "color": profile.color, "timeout": float(profile.timeout)}
        )

        def acquired(page, issue):
            if self.closed:
                return
            self.handle = None
            if page is None or issue:
                self.cards_finished("Card acquisition did not complete. Nothing was saved.")
                return

            def load():
                with Image.open(BytesIO(page.to_png())) as image:
                    if image.width * image.height > 40_000_000:
                        raise ValueError("Page exceeds the 40 megapixel card limit.")
                    return image.convert("RGB")

            self.read_card_glass(load, count, whole, prefs)

        try:
            self.handle = start_flatbed(
                *self.devices[index][1:], lambda p, e: wx.CallAfter(acquired, p, e), **kwargs
            )
            self.update()
        except Exception:
            self.cards_finished("Could not acquire cards. Refresh scanners and try again.")

    def read_card_glass(self, load, count, whole, prefs):
        self.busy = True
        stop = self.ocr_cancel = Event()
        self.say("Finding and reading business cards locally. Escape cancels.")

        def task():
            with load() as image:
                return process_cards(image, count, whole, prefs, stop)

        def ready(result):
            self.ocr_cancel = None
            self.busy = False
            if stop.is_set():
                self.cards_finished("Card reading cancelled. Nothing was saved.")
                return
            try:
                readings, warning = result.result()
            except Exception:
                self.cards_finished(
                    "Could not read cards. Check the scanner image and local OCR engine."
                )
                return
            turned = sum(bool(item.turns) for item in readings)
            noun = "card" if len(readings) == 1 else "cards"
            summary = f"Found {len(readings)} {noun}. {turned} turned upright. {warning}".strip()
            self.cards_finished(summary)
            if not readings:
                show_message_box(
                    summary
                    + " Space the cards and scan again, or use an entire single-card image.",
                    TITLE,
                    wx.OK,
                    self,
                )
                return
            from quill.apps.scan_cards_review import CardReviewDialog

            self.busy = True
            try:
                with CardReviewDialog(self, readings, prefs, summary) as dialog:
                    show_modal_dialog(dialog, TITLE)
            finally:
                self.busy = False
                self.update()

        self.worker(task, ready)
