"""Exercise native Scan tray handlers without depending on a physical shell."""

import unittest
from pathlib import Path
from unittest.mock import patch

import wx
import wx.adv

from quill.apps.scan import ScanWindow
from quill.apps.scan_tray import ScanIcon
from standalone.quillscan.tests.modal_answer import answer_modal


class TrayWorkflow(unittest.TestCase):
    def test_restore_menu_and_exit(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            frame = ScanWindow()
        tray = frame.tray
        tray.path = Path(frame.storage.name) / "tray.json"
        tray.start = tray.minimize = False
        tray.launch()
        try:
            self.assertTrue(frame.IsShown())
            with (
                answer_modal("quill.apps.scan_tray.show_modal_dialog", wx.ID_OK),
                patch.object(wx.MultiChoiceDialog, "GetSelections", return_value=[1]),
            ):
                frame.ProcessCommand(frame.commands["tray_settings"].GetId())
            self.assertFalse(tray.minimize)
            self.assertTrue(tray.start)
            self.assertIn('"start": true', tray.path.read_text())
            frame.editor.SetEditable(True)
            frame.editor.ChangeValue("private fixture")
            frame.editor.SetFocus()
            frame.editor.SetSelection(1, 4)
            wx.Yield()
            with (
                patch.object(wx.adv.TaskBarIcon, "IsAvailable", return_value=True),
                patch.object(ScanIcon, "SetIcon", return_value=True) as tooltip,
                patch.object(ScanIcon, "IsIconInstalled", return_value=True),
            ):
                tray.launch()
                self.assertFalse(frame.IsShown())
                icon = tray.icon
                for binder in (wx.adv.EVT_TASKBAR_LEFT_UP, wx.adv.EVT_TASKBAR_LEFT_DCLICK):
                    icon.ProcessEvent(
                        wx.TaskBarIconEvent(binder.typeId, icon)
                        if hasattr(wx, "TaskBarIconEvent")
                        else wx.adv.TaskBarIconEvent(binder.typeId, icon)
                    )
                    wx.Yield()
                    self.assertTrue(frame.IsShown())
                    self.assertIs(tray.icon, icon)
                self.assertEqual(frame.editor.GetSelection(), (1, 4))
                self.assertIs(wx.Window.FindFocus(), frame.editor)
                menu = icon.CreatePopupMenu()
                try:
                    self.assertEqual(menu.GetMenuItems()[0].GetItemLabelText(), "Open QUILL Scan")
                    # The rows are the main menu's own labels, and every row runs:
                    # one that cannot says why (run_or_explain), so none is dimmed.
                    scan_label = frame.commands["scan"].GetItemLabelText()
                    row = menu.FindItemById(menu.FindItem(scan_label))
                    self.assertIsNotNone(row)
                    self.assertTrue(row.IsEnabled())
                finally:
                    menu.Destroy()
                frame.busy = True
                tray.check(None)
                self.assertEqual(tooltip.call_args.args[1], "QUILL Scan — Busy")
                frame.busy = False
                frame.unsaved = True
                with patch.object(frame, "confirm_discard", return_value=False):
                    frame.Close()
                    self.assertFalse(frame.closed)
                tray.hide()
                with patch.object(ScanIcon, "IsIconInstalled", return_value=False):
                    tray.check(None)
                    wx.Yield()
                self.assertTrue(frame.IsShown())
                self.assertIsNone(tray.icon)
            with patch.object(wx.adv.TaskBarIcon, "IsAvailable", return_value=False):
                tray.launch()
                self.assertTrue(frame.IsShown())
        finally:
            frame.unsaved = False
            frame.Close()
            wx.Yield()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
