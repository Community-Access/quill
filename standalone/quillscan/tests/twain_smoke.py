"""Hosted Windows x64, unsigned build only. No physical device is opened."""

import os
import struct
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import wx

from quill.apps.scan import ScanWindow
from quill.io.scanning import twain


class FrozenDiscovery(unittest.TestCase):
    def test_refresh_with_frozen_helper_and_no_dsm(self):
        self.assertEqual(sys.platform, "win32")
        self.assertEqual(struct.calcsize("P"), 8)
        self.assertFalse(
            (Path(os.environ["SystemRoot"]) / "System32" / "TWAINDSM.dll").exists(),
            "Use the clean Windows runner for the missing-manager check.",
        )
        exe = Path("standalone/quillscan/dist/QuillScan/QuillScan.exe").resolve(strict=True)
        frozen = SimpleNamespace(frozen=True, executable=str(exe), platform=sys.platform)
        app = wx.App(False)
        # Suppress startup refresh only. The menu must bind the real F4 callback.
        wia = ("Office flatbed", "synthetic-wia", "glass")
        with (
            patch("quill.apps.scan.discover_flatbeds", return_value=[wia]),
            patch("quill.apps.scan.FlatbedSearch.refresh"),
        ):
            frame = ScanWindow()
        frame.Show()
        try:
            frame.preferred = None
            frame.scanners.SetFocus()
            wx.Yield()
            self.assertIs(wx.Window.FindFocus(), frame.scanners)
            search = frame.flatbed_search
            with patch.object(twain, "sys", frozen):
                frame.ProcessCommand(frame.commands["refresh"].GetId())
                deadline = time.monotonic() + 15
                while frame.busy or search.pending:
                    self.assertLess(time.monotonic(), deadline, "F4 did not finish")
                    wx.Yield()
                    time.sleep(0.02)
            self.assertEqual(search.problem, twain.MISSING)
            self.assertEqual(frame.devices, [wia])
            self.assertEqual(frame.scanners.GetSelection(), wx.NOT_FOUND)
            self.assertIs(wx.Window.FindFocus(), frame.scanners)
            frame.scanners.SetSelection(0)
            frame.flatbed_chosen()
            with patch("quill.apps.scan.start_flatbed") as start:
                frame.ProcessCommand(frame.commands["scan"].GetId())
                start.assert_called_once()
                self.assertEqual(start.call_args.args[:2], wia[1:])
            print("F4 through frozen QuillScan.exe returned missing DSM. F5 used selected WIA.")
        finally:
            frame.handle = None
            frame.busy = frame.unsaved = False
            frame.Close()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main(verbosity=2)
