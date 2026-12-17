"""Native preset and advertised feeder command checks with fictional sources."""

import io
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import wx
from PIL import Image

from quill.apps.scan import ScanWindow
from quill.apps.scan_book import PRESETS
from quill.io.scanning.feeder import Feeder
from standalone.quillscan.tests.modal_answer import answer_modal


class FeederWorkflow(unittest.TestCase):
    def test_presets_and_feeder(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            frame = ScanWindow()
        frame.Show()
        try:
            frame.settings_path = Path(frame.storage.name) / "settings.json"
            frame.devices = [("Fictional device", "d", "flatbed")]
            frame.scanners.SetItems(["Fictional device"])
            frame.scanners.SetSelection(0)
            frame.update()
            with answer_modal("quill.apps.scan_book.show_modal_dialog", wx.ID_OK):
                for i, name in enumerate(PRESETS):
                    with patch.object(wx.SingleChoiceDialog, "GetSelection", return_value=i):
                        frame.ProcessCommand(frame.commands["preset_save"].GetId())
                        self.assertTrue(frame.preset_path(name).is_file())
                        with patch.object(frame, "scan") as start:
                            frame.ProcessCommand(frame.commands["preset_run"].GetId())
                            start.assert_called_once_with(name != "Archive", book=name == "Book")
            feeder = Feeder("Fictional device", "d", "adf", True)
            output = io.BytesIO()
            Image.new("RGB", (4, 4), "blue").save(output, "PNG")
            handle = SimpleNamespace(cancel=lambda: None)

            def start(device, notify, **settings):
                self.assertEqual(
                    (device, settings["source"], settings["duplex"]), ("d", "adf", True)
                )
                for n in (1, 2):
                    page = SimpleNamespace(width=4, height=4, to_png=output.getvalue)
                    notify(SimpleNamespace(kind="page", number=n, page=page, scan=handle))
                notify(SimpleNamespace(kind="done", number=2, error=None))
                return handle

            with (
                patch("quill.apps.scan_feeder.discover_feeders", return_value=[feeder]),
                patch("quill.io.scanning.feeder.discover_feeders", return_value=[feeder]),
                patch(
                    "quill.io.scanning.feeder.import_module",
                    return_value=SimpleNamespace(start_scan=start),
                ),
                answer_modal("quill.apps.scan_feeder.show_modal_dialog", wx.ID_OK),
                patch.object(wx.SingleChoiceDialog, "GetSelection", return_value=1),
            ):
                frame.editor.SetFocus()
                frame.ProcessCommand(frame.commands["feeder"].GetId())
                end = time.monotonic() + 6
                while frame.busy and time.monotonic() < end:
                    wx.Yield()
                    time.sleep(0.01)
            self.assertIn("2 feeder pages retained", frame.state)
            self.assertEqual(len(frame.pages), 2)
            self.assertTrue(all(p.image.read_bytes() == output.getvalue() for p in frame.pages))
            self.assertIs(wx.Window.FindFocus(), frame.editor)
        finally:
            frame.unsaved = False
            frame.Close()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
