"""Native File menu export, with real offline OCR of two fictional pages."""

import os
import shutil
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import wx
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader

from quill.apps.scan import ScanWindow
from quill.io.scanning.document import ScanPage
from quill.io.scanning.recognition import Preferences
from standalone.quillscan.tests.modal_answer import answer_modal


class PdfWorkflow(unittest.TestCase):
    def test_order_orientation_alignment_and_no_replace(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            frame = ScanWindow()
        frame.Show()
        try:
            root = Path(frame.storage.name)
            frame.ocr = Preferences(
                executable=os.getenv("SCAN_TEST_ENGINE") or shutil.which("tesseract")
            )
            font = ImageFont.truetype("arial.ttf" if os.name == "nt" else "DejaVuSans.ttf", 72)
            words = ["Café", "Bravo"]
            positions = [(90, 70), (410, 190)]
            for index, (word, pos) in enumerate(zip(words, positions, strict=True)):
                source = root / f"fiction-{index}.png"
                with Image.new("RGB", (1200, 400), "white") as image:
                    ImageDraw.Draw(image).text(pos, word, font=font, fill="black")
                    if index:
                        image = image.transpose(Image.Transpose.ROTATE_90)
                    image.save(source)
                frame.pages.append(ScanPage(source, turns=index, corrected="editor correction"))
            frame.page_list.SetItems(words)
            frame.select_page(0)
            target = root / "fiction.pdf"

            def export():
                with (
                    patch("quill.apps.scan_page_actions.show_message_box", return_value=wx.YES),
                    answer_modal("quill.apps.scan_page_actions.show_modal_dialog", wx.ID_OK),
                    patch.object(wx.FileDialog, "GetPath", return_value=str(target)),
                ):
                    frame.ProcessCommand(frame.commands["pdf"].GetId())
                end = time.monotonic() + 30
                while frame.busy and time.monotonic() < end:
                    wx.Yield()
                    time.sleep(0.02)
                self.assertFalse(frame.busy)

            export()
            self.assertTrue(target.exists(), frame.state)
            pages = PdfReader(target).pages
            self.assertEqual(len(pages), 2)
            for page, word, (x, y) in zip(pages, words, positions, strict=True):
                origins = []

                def visit(text, cm, tm, font_dict, size, origins=origins):
                    if text.strip():
                        origins.append((tm[4], tm[5]))

                self.assertEqual(page.extract_text(visitor_text=visit).strip(), word)
                self.assertEqual(tuple(page.mediabox), (0, 0, 288, 96))
                left, baseline = origins[0]
                self.assertAlmostEqual(left / 0.24, x, delta=10)
                self.assertAlmostEqual(400 - baseline / 0.24, y + font.getbbox(word)[3], delta=10)
            # A file that appeared after choosing a new name was never
            # approved for replacement, even when the Save dialog returned OK.
            target.unlink()
            submit = frame.worker

            def concurrent_save(task, callback):
                target.write_bytes(b"another application's file")
                submit(task, callback)

            with patch.object(frame, "worker", side_effect=concurrent_save):
                export()
            self.assertEqual(target.read_bytes(), b"another application's file")
            self.assertIn("already exists", frame.state)
            # Now the name exists when the simulated Save dialog accepts it.
            export()
            self.assertEqual(frame.state, "Searchable PDF saved.")
            self.assertEqual(len(PdfReader(target).pages), 2)
            target.unlink()
            with Image.new("RGB", (1200, 400), "white") as blank:
                blank.save(frame.pages[1].image)
            export()
            self.assertFalse(target.exists())
            self.assertIn("Page 2", frame.state)
        finally:
            frame.unsaved = False
            frame.Close()
            wx.Yield()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
