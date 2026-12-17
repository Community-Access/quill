"""Export corrected text through the native File command without changing selection."""

import time
import unittest
from pathlib import Path
from unittest.mock import patch

import wx

from quill.apps.scan import ScanWindow
from quill.io.scanning.document import ScanPage
from standalone.quillscan.tests.modal_answer import answer_modal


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
            with (
                answer_modal("quill.apps.scan_text_export.show_modal_dialog", wx.ID_OK),
                patch.object(wx.MultiChoiceDialog, "GetSelections", return_value=[2, 0]),
                patch.object(wx.FileDialog, "GetPath", return_value=str(target)),
                patch(
                    "quill.apps.scan_text_export.show_message_box", side_effect=[wx.NO, wx.YES]
                ) as warning,
            ):
                frame.ProcessCommand(frame.commands["document_text"].GetId())
                self.assertFalse(target.exists())
                frame.ProcessCommand(frame.commands["document_text"].GetId())
                end = time.monotonic() + 5
                while frame.busy and time.monotonic() < end:
                    wx.Yield()
                    time.sleep(0.01)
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
