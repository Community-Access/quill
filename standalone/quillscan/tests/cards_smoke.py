"""Native packaged card review and export, with synthetic contact data only."""

import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import wx
from PIL import Image

from quill.apps.scan import ScanWindow
from quill.apps.scan_cards_review import CardReviewDialog
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.card_upright import CardReading
from quill.io.scanning.card_workflow import selected_contacts
from quill.io.scanning.options import ScanOptions
from quill.io.scanning.recognition import Preferences
from quill.io.vcard import export_contacts
from quill.ui.accessible_group import GroupedRadioBox
from standalone.quillscan.tests.modal_answer import answer_modal


class CardReviewSmoke(unittest.TestCase):
    def test_packaged_entry_and_review_export(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            frame = ScanWindow()
        frame.Show()
        try:
            frame.options = ScanOptions()
            frame.update()
            said = []
            with patch.object(frame, "say", side_effect=said.append):
                frame.ProcessCommand(frame.commands["business_cards"].GetId())
            self.assertTrue(said and "Enable Business Cards" in said[-1], said)
            # Exercise the actual opt-in command and the accessible source/count dialog.
            # The scanner entry is intercepted: no physical device is opened.
            frame.options = replace(frame.options, experimental_business_cards=True)
            frame.update()
            frame.ocr = Preferences()

            def choose_source_and_count(dialog, _title):
                source = next(c for c in dialog.GetChildren() if isinstance(c, GroupedRadioBox))
                expected = next(c for c in dialog.GetChildren() if isinstance(c, wx.Choice))
                self.assertEqual(source.GetName(), "Card source")
                self.assertTrue(source.GetHelpText())
                self.assertEqual(source.GetSelection(), 1)
                self.assertTrue(expected.GetHelpText())
                self.assertEqual(expected.GetStringSelection(), "I am not sure")
                self.assertTrue(expected.SetStringSelection("4"))
                return wx.ID_OK

            with (
                patch("quill.apps.scan_cards.engine_available", return_value=True),
                patch.object(frame, "capture_card_glass") as capture,
                answer_modal("quill.apps.scan_cards.show_modal_dialog", choose_source_and_count),
            ):
                frame.ProcessCommand(frame.commands["business_cards"].GetId())
                self.assertEqual(capture.call_count, 1)
                self.assertEqual(capture.call_args.args[:2], (4, False))
            reading = CardReading(
                Image.new("RGB", (320, 160), "white"),
                ScanRecognition("synthetic", "Synthetic", "Name: Test Example"),
                contact_codes=(
                    "BEGIN:VCARD\nVERSION:3.0\nN:Example;Test;;;\n"
                    "EMAIL:test@example.invalid\nEND:VCARD",
                ),
            )
            with CardReviewDialog(frame, [reading], Preferences(), "Found one card.") as review:
                self.assertEqual(review.fields["first_name"].GetValue(), "Test")
                self.assertEqual(review.fields["emails"].GetValue(), "test@example.invalid")
                self.assertTrue(review.fields["first_name"].GetHelpText())
                with self.assertRaises(ValueError):
                    selected_contacts(review.drafts)
                review.approve.SetValue(True)
                review.store()
                with TemporaryDirectory() as folder:
                    dest = Path(folder) / "contacts.vcf"
                    export_contacts(selected_contacts(review.drafts), dest)
                    self.assertIn("test@example.invalid", dest.read_text(encoding="utf-8"))
        finally:
            frame.busy = False
            frame.unsaved = False
            frame.Close()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
