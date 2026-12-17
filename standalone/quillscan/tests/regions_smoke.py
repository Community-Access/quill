"""Exercise local card proposals with synthetic high-contrast stripes only."""

import unittest
from concurrent.futures import Future
from pathlib import Path
from unittest.mock import patch

import wx
from PIL import Image, ImageDraw

from quill.apps.scan import ScanWindow
from quill.io.scanning.card_regions import regions
from quill.io.scanning.document import ScanPage
from standalone.quillscan.tests.modal_answer import answer_modal


class Regions(unittest.TestCase):
    def test_accept_nudge_undo_and_clipped_crop(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            frame = ScanWindow()
        frame.Show()
        try:
            path = Path(frame.storage.name) / "synthetic.png"
            image = Image.new("RGB", (400, 300), "white")
            draw = ImageDraw.Draw(image)
            for x in range(68, 300, 8):
                draw.rectangle((x, 188, x + 3, 235), fill="black")
            image.save(path)
            source = path.read_bytes()
            assert regions(path).stripe is not None
            page = ScanPage(path, pair_id="a" * 32, side="Back")
            frame.pages = [page]
            frame.redraw_pages(page)

            def work(fn, done):
                result = Future()
                result.set_result(fn())
                done(result)

            def review(dlg, label):
                fields = [c for c in dlg.Children if isinstance(c, wx.SpinCtrl)]
                self.assertEqual(
                    [f.GetName() for f in fields],
                    ["Left percent", "Top percent", "Width percent", "Height percent"],
                )
                fields[0].SetValue(10)
                return wx.ID_OK

            with (
                patch.object(frame, "worker", side_effect=work),
                answer_modal("quill.apps.scan_regions.show_modal_dialog", review),
            ):
                frame.ProcessCommand(frame.commands["mask"].GetId())
                self.assertEqual(frame.share_mask[2][0], 10)
                frame.ProcessCommand(frame.commands["undo_move"].GetId())
                self.assertIsNone(frame.share_mask)
                frame.ProcessCommand(frame.commands["side_bounds"].GetId())
                self.assertIn("Whole side retained", frame.state)
            self.assertEqual(path.read_bytes(), source)
        finally:
            frame.unsaved = False
            frame.Close()
            wx.Yield()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
