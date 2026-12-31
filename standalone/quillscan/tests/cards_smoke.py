"""Native packaged card review and export, with synthetic contact data only."""

import unittest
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


class CardReviewSmoke(unittest.TestCase):
    def test_packaged_entry_and_review_export(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            frame = ScanWindow()
        frame.Show()
        try:
            frame.options = ScanOptions()
            said = []
            with patch.object(frame, "say", side_effect=said.append):
                frame.ProcessCommand(frame.commands["business_cards"].GetId())
            self.assertTrue(said and "Enable Business Cards" in said[-1], said)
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
