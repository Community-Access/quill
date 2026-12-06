"""Native move/undo and explicit session-order verification using synthetic pages."""

import unittest
from pathlib import Path
from unittest.mock import patch

import wx
from PIL import Image

from quill.apps.scan import ScanWindow
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import read_session, write_session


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
                patch("quill.apps.scan_assembly.show_modal_dialog", return_value=wx.ID_OK),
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
        finally:
            f.unsaved = False
            f.Close()
            wx.Yield()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
