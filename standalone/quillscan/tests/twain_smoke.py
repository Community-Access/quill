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
        # Show the workspace without launching its deferred optional services.
        # The F4 below must be its first scanner discovery, using the real handler.
        wia = ("Office flatbed", "synthetic-wia", "glass")
        frame = ScanWindow()
        frame.Show()
        try:
            frame.preferred = None
            frame.scanners.SetFocus()
            wx.Yield()
            self.assertIs(wx.Window.FindFocus(), frame.scanners)
            search = frame.flatbed_search
            self.assertFalse(getattr(frame, "_scan_startup_queued", False))
            self.assertFalse(frame.scanner_searching)
            self.assertFalse(search.pending)
            with (
                patch.object(twain, "sys", frozen),
                patch("quill.apps.scan.discover_flatbeds", return_value=[wia]) as discover,
                patch("quill.apps.scan.save_default") as saved,
            ):
                frame.ProcessCommand(frame.commands["refresh"].GetId())
                deadline = time.monotonic() + 15
                self.assertTrue(frame.scanner_searching)
                self.assertTrue(search.pending)
                while frame.scanner_searching or search.pending:
                    self.assertLess(time.monotonic(), deadline, "F4 did not finish")
                    wx.Yield()
                    time.sleep(0.02)
                discover.assert_called_once_with()
            self.assertEqual(search.problem, twain.MISSING)
            self.assertEqual(frame.devices, [wia])
            # Scan 1.0's rule is kept: a lone WIA scanner is chosen and saved.
            self.assertEqual(frame.scanners.GetSelection(), 0)
            saved.assert_called_once()
            self.assertIs(wx.Window.FindFocus(), frame.scanners)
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
