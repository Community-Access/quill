"""Export corrected text through the native File command without changing selection."""

import time
import unittest
from pathlib import Path
from unittest.mock import patch

import wx

from quill.apps.scan import ScanWindow
from quill.io.scanning.document import ScanPage
from standalone.quillscan.tests.modal_answer import answer_modal, choose_scan_pages


class ExportText(unittest.TestCase):
    def test_selected_and_empty(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            frame = ScanWindow()
        frame.Show()
        try:
            root = Path(frame.storage.name)
            frame.pages = [
                ScanPage(root / f"{i}.png", original="old", corrected=value)
                for i, value in enumerate(("edited café", "omit", ""))
            ]
            frame.redraw_pages(frame.pages[1])
            target = root / "selected.txt"
            attempts = iter(((), (2, 0), (2, 0)))
            selections = []
            saves = []

            def answer(dialog, title):
                if title == "Select pages to export":
                    indices = next(attempts)
                    result = choose_scan_pages(dialog, indices, initial=(0, 1, 2), highlight=1)
                    selections.append(indices)
                    return result
                self.assertEqual(title, "Export page text")
                self.assertIsInstance(dialog, wx.FileDialog)
                saves.append(title)
                return wx.ID_OK

            with (
                answer_modal("quill.apps.scan_text_export.show_modal_dialog", answer),
                patch.object(wx.FileDialog, "GetPath", return_value=str(target)),
                patch(
                    "quill.apps.scan_text_export.show_message_box", side_effect=[wx.NO, wx.YES]
                ) as warning,
            ):
                # Zero checks, even though page two is highlighted, must not open a save.
                frame.ProcessCommand(frame.commands["document_text"].GetId())
                self.assertFalse(target.exists())
                self.assertFalse(frame.busy)
                self.assertEqual(warning.call_count, 0)
                self.assertEqual(saves, [])
                # Pages one and three are checked; page two is only highlighted.
                frame.ProcessCommand(frame.commands["document_text"].GetId())
                self.assertFalse(target.exists())
                self.assertEqual(warning.call_count, 1)
                self.assertEqual(saves, [])
                frame.ProcessCommand(frame.commands["document_text"].GetId())
                end = time.monotonic() + 5
                while frame.busy and time.monotonic() < end:
                    wx.Yield()
                    time.sleep(0.01)
                self.assertEqual(selections, [(), (2, 0), (2, 0)])
                self.assertEqual(saves, ["Export page text"])
                self.assertEqual(warning.call_count, 2)
                self.assertIn("pages 3", warning.call_args.args[0])
                self.assertEqual(target.read_bytes(), "edited café\n\f\n".encode())
                self.assertIs(frame.current, frame.pages[1])
                self.assertEqual(frame.editor.GetValue(), "omit")
        finally:
            frame.unsaved = False
            frame.Close()
            wx.Yield()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
