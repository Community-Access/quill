"""Native start screen, startup preferences and Explorer import on Windows."""

import time
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import wx
from PIL import Image

from quill.apps import scan_start
from quill.apps.scan import ScanWindow
from quill.io.scanning.options import ScanOptions


class StartWorkflow(unittest.TestCase):
    def test_start_and_recognize(self):
        app = wx.App(False)
        frame = ScanWindow(explorer=True)
        frame.Show()
        try:
            root = Path(frame.storage.name)
            frame.options_path = root / "options.json"
            frame.options = ScanOptions(read_after_scan=False)
            with (
                patch.object(scan_start, "show_modal_dialog", return_value=wx.ID_OK),
                patch.object(wx.SingleChoiceDialog, "GetSelection", return_value=3),
            ):
                frame.ProcessCommand(frame.commands["startup"].GetId())
            self.assertEqual(ScanOptions.load(frame.options_path).startup, "files")

            def pick_file(dialog, title):
                buttons = [b for b in dialog.GetChildren() if isinstance(b, wx.Button)]
                button = buttons[0]
                self.assertIn("&file", button.GetLabel())
                self.assertTrue(button.GetHelpText())
                event = wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId())
                wx.CallAfter(button.ProcessWindowEvent, event)
                timeout = wx.CallLater(5000, dialog.EndModal, wx.ID_CANCEL)
                try:
                    return frame._show_modal_dialog(dialog, title)
                finally:
                    timeout.Stop()

            with (
                patch.object(scan_start, "show_modal_dialog", side_effect=pick_file),
                patch.object(frame, "import_images") as picker,
            ):
                frame.ProcessCommand(frame.commands["start_screen"].GetId())
                picker.assert_called_once_with(recognize=True)

            paths = [root / "one & two.png", root / "page three.JPG"]
            for path in paths:
                Image.new("RGB", (50, 50), "white").save(path)
            frame.tray.start = True
            frame.options = replace(frame.options, startup="camera")
            with patch.object(
                frame, "read_working_page", return_value=SimpleNamespace(text="Hello")
            ):
                scan_start.launch(frame, ["--recognize", *map(str, paths)])
                deadline = time.monotonic() + 15
                while (not frame.pages or frame.busy) and time.monotonic() < deadline:
                    wx.Yield()
                    time.sleep(0.01)
                self.assertFalse(frame.busy)
                self.assertTrue(frame.IsShown())
                self.assertEqual([p.corrected for p in frame.pages], ["Hello", "Hello"])
                self.assertEqual(frame.editor.GetValue(), "Hello")
                self.assertFalse(frame.options.read_after_scan)
        finally:
            frame.unsaved = False
            frame.Close()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
