"""Exercise the native Scan preset, page-turn and Find commands with fictional pages."""

import io
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import wx
from PIL import Image, ImageDraw

from quill.apps.scan import ScanWindow
from quill.apps.scan_book import RESULT_LIMIT, document_matches
from quill.io.scanning.document import ScanPage
from standalone.quillscan.tests.modal_answer import answer_modal


class BookWorkflow(unittest.TestCase):
    def test_page_turn_and_find(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            frame = ScanWindow()
        frame.Show()
        frame.settings_path = Path(frame.storage.name) / "scanner.json"
        try:
            frame.devices = [("Fictional flatbed", "unit", "glass")]
            frame.scanners.SetItems(["Fictional flatbed"])
            frame.scanners.SetSelection(0)
            first = ScanPage(
                Path(frame.storage.name) / "first.png",
                original="original",
                corrected="Reader\n😀 correction",
                edited=True,
            )
            frame.pages.append(first)
            frame.page_list.Append("Page 1")
            frame.select_page(0)
            frame.editor.SetFocus()
            frame.editor.SetSelection(0, 3)
            with (
                answer_modal("quill.apps.scan_book.show_modal_dialog", wx.ID_OK),
                patch.object(wx.SingleChoiceDialog, "GetSelection", return_value=2),
            ):
                frame.ProcessCommand(frame.commands["preset_save"].GetId())
            buf = io.BytesIO()
            # Not blank: Scan skips a blank page by default (Skip blank pages).
            picture = Image.new("RGB", (400, 300), "white")
            ImageDraw.Draw(picture).rectangle((40, 60, 360, 90), fill="black")
            picture.save(buf, "PNG")

            def capture(device, source, done):
                self.assertEqual((device, source), ("unit", "glass"))
                done(SimpleNamespace(to_png=buf.getvalue), "")
                return SimpleNamespace(cancel=lambda: None)

            with (
                patch("quill.apps.scan.start_flatbed", side_effect=capture),
                patch.object(
                    frame, "read_working_page", return_value=SimpleNamespace(text="another page")
                ),
                patch.object(frame, "_announce") as say,
            ):
                frame.ProcessCommand(frame.commands["book"].GetId())
                end = time.monotonic() + 5
                while frame.busy and time.monotonic() < end:
                    wx.Yield()
                    time.sleep(0.01)
                self.assertFalse(frame.busy)
                self.assertTrue(any("Safe to turn" in c.args[0] for c in say.call_args_list))
            self.assertIs(frame.current, first)
            self.assertEqual(frame.editor.GetSelection(), (0, 3))
            frame.select_page(1)
            with (
                answer_modal("quill.apps.scan_book.show_modal_dialog", wx.ID_OK),
                patch.object(wx.TextEntryDialog, "GetValue", return_value="CORRECTION"),
                patch.object(wx.SingleChoiceDialog, "GetSelection", return_value=0),
            ):
                frame.ProcessCommand(frame.commands["find_pages"].GetId())
            self.assertIs(frame.current, first)
            self.assertEqual(frame.editor.GetStringSelection(), "correction")
            frame.ProcessCommand(frame.commands["find_back"].GetId())
            self.assertIs(frame.current, frame.pages[1])
            frame.devices = []
            with patch("quill.apps.scan.start_flatbed") as scanner:
                frame.ProcessCommand(frame.commands["book"].GetId())
                scanner.assert_not_called()
            self.assertIn("unavailable", frame.state)
            results, limited = document_matches([ScanPage(first.image, corrected="x" * 101)], "x")
            self.assertEqual(len(results), RESULT_LIMIT)
            self.assertTrue(limited)
        finally:
            frame.unsaved = False
            frame.Close()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
