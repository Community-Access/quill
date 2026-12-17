"""Native move/undo and explicit session-order verification using synthetic pages."""

import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import wx
from PIL import Image

from quill.apps.scan import ScanWindow
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import read_session, write_session
from standalone.quillscan.tests.modal_answer import answer_modal


class AssemblyWorkflow(unittest.TestCase):
    def test_move_save_and_undo(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            f = ScanWindow()
        f.Show()
        try:
            root = Path(f.storage.name)
            for i in range(3):
                path = root / f"fixture-{i}.png"
                Image.new("RGB", (1 + i, 2)).save(path)
                f.pages.append(
                    ScanPage(path, original=str(i), corrected=f"Edited {i}", edited=True)
                )
            f.page_list.SetItems(["Page 1", "Page 2", "Page 3"])
            f.select_page(0)
            f.editor.SetSelection(1, 3)
            with (
                answer_modal("quill.apps.scan_assembly.show_modal_dialog", wx.ID_OK),
                patch.object(wx.SingleChoiceDialog, "GetSelection", return_value=2),
            ):
                f.ProcessCommand(f.commands["move_page"].GetId())
            self.assertEqual([p.original for p in f.pages], ["1", "2", "0"])
            self.assertEqual(f.editor.GetSelection(), (1, 3))
            write_session(root / "order.qscan", f.pages, 2)
            restored, index = read_session(root / "order.qscan", root)
            self.assertEqual(index, 2)
            self.assertEqual([p.corrected for p in restored], ["Edited 1", "Edited 2", "Edited 0"])
            f.select_page(0)
            f.ProcessCommand(f.commands["undo_move"].GetId())
            self.assertEqual([p.original for p in f.pages], ["0", "1", "2"])
            self.assertEqual(f.current.original, "1")

            def idle():
                end = time.monotonic() + 6
                while f.busy and time.monotonic() < end:
                    wx.Yield()
                    time.sleep(0.01)
                self.assertFalse(f.busy)

            page = f.current
            original = page.image.read_bytes()
            source = root / "new.png"
            Image.new("RGB", (9, 3), "pink").save(source)
            with (
                answer_modal("quill.apps.scan_assembly.show_modal_dialog", wx.ID_OK),
                patch.object(wx.FileDialog, "GetPath", return_value=str(source)),
            ):
                f.ProcessCommand(f.commands["insert_page"].GetId())
                idle()
                self.assertEqual(f.pages.index(f.current), 1)
                f.ProcessCommand(f.commands["undo_move"].GetId())
                self.assertIs(f.current, page)
                f.ProcessCommand(f.commands["replace_page"].GetId())
                idle()
            self.assertEqual(page.image.read_bytes(), original)
            self.assertEqual(page.working_source.read_bytes(), source.read_bytes())
            self.assertEqual(page.corrected, "Edited 1")
            f.devices = [("Test", "test", "flatbed")]
            f.scanners.SetItems(["Test"])
            f.scanners.SetSelection(0)
            f.update()

            def acquire(device, source_id, callback):
                callback(SimpleNamespace(to_png=lambda: source.read_bytes()), "")
                return SimpleNamespace(cancel=lambda: None)

            with (
                patch("quill.apps.scan_assembly.show_message_box", return_value=wx.YES),
                patch("quill.apps.scan.start_flatbed", side_effect=acquire),
            ):
                f.ProcessCommand(f.commands["rescan_page"].GetId())
                idle()
                f.ProcessCommand(f.commands["remove_page"].GetId())
                self.assertNotIn(page, f.pages)
                f.ProcessCommand(f.commands["undo_move"].GetId())
                self.assertIs(f.current, page)
            path = root / "with-replacement.qscan"
            write_session(path, f.pages, 1)
            unpack = root / "unpack"
            unpack.mkdir()
            opened, index = read_session(path, unpack)
            self.assertEqual(opened[index].page_id, page.page_id)
            self.assertEqual(opened[index].image.read_bytes(), original)
            self.assertEqual(opened[index].working_source.read_bytes(), source.read_bytes())
            self.assertEqual(opened[index].corrected, "Edited 1")
        finally:
            f.unsaved = False
            f.Close()
            wx.Yield()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
