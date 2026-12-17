"""Exercise the integrated native command routes using fictional pages only."""

import socket
import unittest
from pathlib import Path
from unittest.mock import patch

import wx
from PIL import Image

from quill.apps.scan import ScanWindow
from quill.io.scanning.document import ScanPage
from quill.ui import menu_palette


class Matrix(unittest.TestCase):
    def test_routes(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            f = ScanWindow()
        f.Show()
        try:
            if not hasattr(f, "context") or "scribe_page" not in f.commands:
                self.skipTest("Requires integrated context menus and current-page Scribe.")
            for i in range(2):
                path = Path(f.storage.name) / f"fiction{i}.png"
                im = Image.new("RGB", (400, 300), "black")
                im.save(path)
                f.pages.append(ScanPage(path, pair_id="1" * 32, side=("Front", "Back")[i]))
            f.redraw_pages(f.pages[0])
            with (
                patch.object(f, "save") as save,
                patch.object(f, "_scribe") as host,
                patch.object(
                    socket.socket, "connect", side_effect=AssertionError("unexpected network")
                ),
            ):
                for i in range(2):
                    f.select_page(i)
                    item = f.commands["scribe_page"]
                    # Rows stay enabled and say why (scan_why_not); nothing is sent.
                    self.assertFalse(f.command_allowed("scribe_page"))
                    said = []
                    with patch.object(f, "say", side_effect=said.append):
                        f.ProcessCommand(item.GetId())
                        row = next(
                            r
                            for r in menu_palette.menu_rows(f.GetMenuBar())
                            if r.item_id == item.GetId()
                        )
                        menu_palette._run(f, row)
                    self.assertTrue(said and all("card side" in s for s in said), said)

                    def pick(menu, pos):
                        result = next(
                            x for x in menu.GetMenuItems() if "Scribe" in x.GetItemLabel()
                        )
                        self.assertFalse(result.IsEnabled())
                        return result.GetId()

                    with patch.object(
                        f.page_list, "GetPopupMenuSelectionFromUser", side_effect=pick
                    ):
                        f.context.popup(f.page_list, wx.DefaultPosition)
                    f.convert_with_scribe(True)
                save.assert_not_called()
                host.assert_not_called()
            ordinary = Path(f.storage.name) / "ordinary.txt"
            ordinary.write_text("Fictional ordinary document")
            f.pages.append(ScanPage(f.pages[0].image))
            f.redraw_pages(f.pages[-1])
            with (
                patch.object(f, "_scribe_pick", return_value=[ordinary]),
                patch("quill.apps.scan_scribe.show_message_box", return_value=wx.YES) as consent,
                patch.object(f, "_scribe") as shared,
            ):
                shared.return_value.convert_files.return_value = []
                f.ProcessCommand(f.commands["scribe_file"].GetId())
                self.assertIn(ordinary.name, consent.call_args.args[0])
                shared.return_value.convert_files.assert_called_once_with([ordinary])
        finally:
            f.unsaved = False
            f.Close()
            wx.Yield()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
