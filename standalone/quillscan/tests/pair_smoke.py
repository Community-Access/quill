"""Native local pairing, swapped export selection, and persistent sensitive labels."""

import unittest
from pathlib import Path
from unittest.mock import patch

import wx
from PIL import Image

from quill.apps.scan import ScanWindow
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import read_session, write_session
from standalone.quillscan.tests.modal_answer import answer_modal


class PairWorkflow(unittest.TestCase):
    def test_menu_pair_and_reopen(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            frame = ScanWindow()
        frame.Show()
        try:
            root = Path(frame.storage.name)
            for number in range(3):
                path = root / f"fiction{number}.png"
                Image.new("RGB", (50, 80), "white").save(path)
                frame.pages.append(ScanPage(path, corrected=f"edited {number}"))
            front, other, back = frame.pages
            frame.redraw_pages(front)

            def invoke(key):
                frame.ProcessCommand(frame.commands[key].GetId())

            invoke("front")
            with (
                answer_modal("quill.apps.scan_pair.show_modal_dialog", wx.ID_OK),
                patch.object(wx.SingleChoiceDialog, "GetSelection", return_value=1),
            ):
                invoke("back")
            self.assertEqual(frame.pages, [front, back, other])
            invoke("swap_sides")
            with patch.object(frame, "export_pdf") as export:
                invoke("pair_pdf")
                export.assert_called_once_with([back, front])
            with (
                patch.object(wx.TextEntryDialog, "GetValue", return_value="10 0 0 0 3"),
                answer_modal("quill.apps.scan_assembly.show_modal_dialog", wx.ID_OK),
            ):
                # Run the normal worker and completion synchronously for this fixture.
                from concurrent.futures import Future

                def work(fn, done):
                    result = Future()
                    result.set_result(fn())
                    done(result)

                with patch.object(frame, "worker", side_effect=work):
                    invoke("crop_page")
            self.assertIsNotNone(back.replacement)
            invoke("undo_move")
            self.assertIsNone(back.replacement)
            dst = root / "fiction.qscan"
            write_session(dst, frame.pages, 0)
            output = root / "open"
            output.mkdir()
            pages, _ = read_session(dst, output)
            self.assertEqual([p.side for p in pages], ["Front", "Back", ""])
            self.assertEqual([p.pair_id for p in pages], [back.pair_id, front.pair_id, ""])
            self.assertEqual([p.corrected for p in pages], ["edited 2", "edited 0", "edited 1"])
        finally:
            frame.unsaved = False
            frame.Close()
            wx.Yield()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
