"""Native Scan batch entry points with fictional images and a controlled OCR worker."""

import time
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch

import wx
from PIL import Image

from quill.apps.scan import ScanWindow
from quill.io.scanning.session import read_session, write_session
from standalone.quillscan.tests.modal_answer import answer_modal, choose_scan_pages


class InboxWorkflow(unittest.TestCase):
    def test_import_edit_cancel_resume_review(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            frame = ScanWindow()
        frame.Show()

        def until(predicate):
            end = time.monotonic() + 6
            while not predicate() and time.monotonic() < end:
                wx.Yield()
                time.sleep(0.01)
            self.assertTrue(predicate())

        release = Event()
        # Pictures are read as they arrive when reading after scanning is on
        # (10c738b35); off here so they wait for the batch commands under test.
        frame.options = replace(frame.options, read_after_scan=False)
        try:
            with TemporaryDirectory() as folder:
                root = Path(folder)
                paths = [root / "second.png", root / "first.jpg"]
                Image.new("RGB", (25, 12), "white").save(paths[0])
                exif = Image.Exif()
                exif[274] = 6
                Image.new("RGB", (24, 11), "blue").save(paths[1], exif=exif)
                with (
                    answer_modal("quill.apps.scan_inbox.show_modal_dialog", wx.ID_OK),
                    patch.object(wx.FileDialog, "GetPaths", return_value=list(map(str, paths))),
                ):
                    frame.ProcessCommand(frame.commands["import_images"].GetId())
                    until(lambda: not frame.busy)
                self.assertEqual(len(frame.pages), 2)
                self.assertEqual(frame.pages[0].image.read_bytes(), paths[0].read_bytes())
                self.assertIn("Uniform", frame.inbox_rows()[0])
                self.assertIn("orientation tag", frame.inbox_rows()[1])
                frame.editor.SetFocus()
                frame.editor.SetValue("My correction")
                frame.editor.SetSelection(1, 4)
                calls = []

                def recognize(page, turns, prefs, stop):
                    calls.append(page)
                    if len(calls) == 2:
                        release.wait(4)
                    return SimpleNamespace(text="short")

                with patch.object(frame, "read_working_page", side_effect=recognize):
                    frame.ProcessCommand(frame.commands["ocr_all"].GetId())
                    until(lambda: len(calls) == 2)
                    frame.ProcessCommand(frame.commands["cancel"].GetId())
                    release.set()
                    until(lambda: not frame.busy)
                self.assertEqual(frame.pages[0].original, "short")
                self.assertFalse(frame.pages[1].attempted)
                self.assertEqual(frame.editor.GetValue(), "My correction")
                self.assertEqual(frame.editor.GetSelection(), (1, 4))
                self.assertIs(wx.Window.FindFocus(), frame.editor)
                with (
                    answer_modal(
                        "quill.apps.scan_inbox.show_modal_dialog",
                        lambda dialog, _title: choose_scan_pages(
                            dialog, (1,), initial=(), highlight=0
                        ),
                    ),
                    patch.object(
                        frame, "read_working_page", return_value=SimpleNamespace(text="")
                    ) as retry,
                ):
                    frame.ProcessCommand(frame.commands["ocr_chosen"].GetId())
                    until(lambda: not frame.busy)
                    self.assertEqual(retry.call_count, 1)
                    self.assertIs(retry.call_args.args[0], frame.pages[1])
                self.assertIn("Sparse", frame.inbox_rows()[0])
                self.assertIn("no words", frame.inbox_rows()[1])
                # A deliberate checked selection now includes a completed page.
                # Its retry must not replace either original OCR or the listener's edits.
                with (
                    answer_modal(
                        "quill.apps.scan_inbox.show_modal_dialog",
                        lambda dialog, _title: choose_scan_pages(
                            dialog, (0,), initial=(), highlight=1
                        ),
                    ),
                    patch.object(
                        frame, "read_working_page", return_value=SimpleNamespace(text="New retry")
                    ) as retry_completed,
                ):
                    frame.ProcessCommand(frame.commands["ocr_chosen"].GetId())
                    until(lambda: not frame.busy)
                    self.assertEqual(retry_completed.call_count, 1)
                    self.assertIs(retry_completed.call_args.args[0], frame.pages[0])
                self.assertEqual(frame.pages[0].original, "short")
                self.assertEqual(frame.pages[0].corrected, "My correction")
                self.assertEqual(frame.pages[0].candidate, "New retry")
                self.assertEqual(frame.editor.GetValue(), "My correction")
                self.assertEqual(frame.editor.GetSelection(), (1, 4))
                session = root / "saved.qscan"
                write_session(session, frame.pages, 0)
                restored, _ = read_session(session, root)
                self.assertEqual(restored[0].corrected, "My correction")
                self.assertEqual(restored[1].import_evidence, frame.pages[1].import_evidence)
        finally:
            release.set()
            frame.unsaved = False
            frame.Close()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
