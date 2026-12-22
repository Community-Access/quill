"""Native Scan context commands, using a fictional page and scanner."""

import unittest
from pathlib import Path
from unittest.mock import patch

import wx

from quill.apps.scan import ScanWindow
from quill.apps.scan_context import CELLS
from quill.io.scanning.document import ScanPage


class ContextCommands(unittest.TestCase):
    def test_workspace_commands(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            frame = ScanWindow()
        frame.Show()
        try:
            editor = frame.editor
            frame.devices = [("Fictional flatbed", "test-device", "glass")]
            frame.scanners.SetItems(["Fictional flatbed"])
            frame.scanners.SetSelection(0)
            frame.update()
            # Rows stay enabled and say why (scan_why_not); the gate is command_allowed.
            self.assertTrue(frame.commands["check"].IsEnabled())
            self.assertFalse(frame.command_allowed("check"))
            said = []
            with patch.object(frame, "say", side_effect=said.append):
                frame.ProcessCommand(frame.commands["check"].GetId())
            self.assertTrue(said and "page" in said[-1].lower(), said)
            self.assertTrue(frame.command_allowed("scan"))
            page = ScanPage(Path(frame.storage.name) / "page.png", corrected="Local text")
            frame.pages = [page]
            frame.page_list.Append("Page 1")
            frame.select_page(0)
            editor.SetFocus()
            editor.SetSelection(1, 4)
            labels = []

            def dismiss(menu, position):
                labels.extend(i.GetItemLabelText() for i in menu.GetMenuItems())
                return wx.ID_NONE

            with patch.object(
                editor, "GetPopupMenuSelectionFromUser", side_effect=dismiss
            ) as popup:
                for key in (wx.WXK_F10, wx.WXK_WINDOWS_MENU):
                    event = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
                    event.SetKeyCode(key)
                    event.SetShiftDown(key == wx.WXK_F10)
                    editor.GetEventHandler().ProcessEvent(event)
                pointer = wx.ContextMenuEvent(wx.wxEVT_CONTEXT_MENU, editor.GetId())
                pointer.SetPosition(editor.ClientToScreen((1, 1)))
                editor.GetEventHandler().ProcessEvent(pointer)
                self.assertEqual(popup.call_count, 3)
            self.assertEqual(labels.count("Copy"), 3)
            self.assertEqual(editor.GetSelection(), (1, 4))
            self.assertIs(frame.current, page)

            def turn_right(menu, position):
                return menu.FindItem("Rotate right")

            with patch.object(
                frame.page_list, "GetPopupMenuSelectionFromUser", side_effect=turn_right
            ):
                frame.context.popup(frame.page_list, wx.DefaultPosition)
            self.assertEqual(page.turns, 1)
            frame.context.focus_status()  # F6 is now Next area (10c738b35)
            wx.Yield()
            cells = frame.context.cells
            self.assertTrue(cells.has_focus())
            # The six workspace cells, then the family AI cell (2a87f76aa).
            self.assertEqual(len(cells.visible_cells()), len(CELLS) + 1)
            self.assertEqual(cells.visible_cells()[-1].key, "AI")
            for cell in cells.visible_cells():
                rows = [label for label, _ in cells.menu_rows(cell)]
                self.assertIn("Copy", rows)
                self.assertIn("Help for This Cell", rows)
            cells.leave()
            wx.Yield()
            self.assertIs(wx.Window.FindFocus(), editor)
            frame.busy = True
            frame.update()
            self.assertFalse(frame.command_allowed("scan"))
            self.assertFalse(frame.command_allowed("retry"))
            self.assertFalse(frame.command_allowed("cancel"))
            frame.handle = object()
            frame.update()
            self.assertTrue(frame.command_allowed("cancel"))
        finally:
            frame.handle = None
            frame.busy = False
            frame.unsaved = False
            frame.Close()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
