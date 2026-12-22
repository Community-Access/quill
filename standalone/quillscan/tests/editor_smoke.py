"""Run with native wxPython and a display. Uses the real standalone launcher."""

import os
import runpy
import sys
import time
import unittest
from base64 import b64decode
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import wx

from quill.apps import scan
from standalone.quillscan.tests.modal_answer import answer_modal, answer_modal_on


class EditorWorkflow(unittest.TestCase):
    def test_launcher_scan_edit_and_switch(self):
        device = SimpleNamespace(
            name="Test LAN flatbed",
            id="test",
            sources=[SimpleNamespace(kind="flatbed", id="glass")],
        )
        devices = [device]
        pixels = b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aLCsAAAAASUVORK5CYII="
        )
        page = SimpleNamespace(width=1, height=1, to_png=lambda: pixels)
        handle = SimpleNamespace(cancel=lambda: None)

        def acquire(device_id, callback, **settings):
            self.assertEqual((device_id, settings["source"]), ("test", "glass"))
            for kind in ("page", "done", "done"):
                callback(SimpleNamespace(kind=kind, number=1, page=page, error=None))
            return handle

        def wait_for(predicate):
            end = time.monotonic() + 5
            while not predicate() and time.monotonic() < end:
                wx.Yield()
                time.sleep(0.01)
            self.assertTrue(predicate())

        failures = []

        def exercise():
            frame = next(w for w in wx.GetTopLevelWindows() if isinstance(w, scan.ScanWindow))
            try:
                wait_for(lambda: not frame.busy and not frame.scanner_searching)
                frame.scanners.SetSelection(0)
                frame.update()
                frame.settings_path = Path(frame.storage.name) / "settings.json"
                frame.ProcessCommand(frame.commands["default"].GetId())
                self.assertIn("Default scanner set to Test LAN flatbed", frame.status)
                devices.clear()
                frame.refresh()
                wait_for(lambda: not frame.busy and not frame.scanner_searching)
                self.assertEqual(frame.scanners.GetSelection(), wx.NOT_FOUND)
                self.assertIn("No flatbed scanner found", frame.status)  # wording since ff7b19864
                devices.append(device)
                frame.refresh()
                wait_for(lambda: not frame.busy and not frame.scanner_searching)
                self.assertEqual(frame.scanners.GetStringSelection(), device.name)

                frame.ProcessCommand(frame.commands["scan"].GetId())
                # Reading starts just after the scan finishes: wait for the text.
                wait_for(lambda: not frame.busy and frame.pages and frame.pages[0].original)
                # The menu commands behind Ctrl+E, Ctrl+C and Ctrl+V, run directly:
                # simulated OS keystrokes are unreliable on a shared desktop, and
                # the keys themselves are held by test_menu_accelerators.
                frame.page_list.SetFocus()
                frame.ProcessCommand(frame.commands["editor"].GetId())
                wait_for(lambda: wx.Window.FindFocus() is frame.editor)
                self.assertIs(wx.Window.FindFocus(), frame.editor)
                self.assertEqual(frame.editor.GetValue(), "First page")
                frame.editor.SetSelection(0, 5)
                frame.editor.Copy()
                wx.Yield()
                frame.editor.SetInsertionPointEnd()
                frame.editor.Paste()
                wait_for(lambda: frame.editor.GetValue() == "First pageFirst")
                self.assertEqual(frame.editor.GetValue(), "First pageFirst")
                frame.editor.SetSelection(2, 4)
                frame.ProcessCommand(frame.commands["scan"].GetId())
                wait_for(lambda: not frame.busy and not frame.scanner_searching)
                self.assertIs(wx.Window.FindFocus(), frame.editor)
                self.assertEqual(frame.editor.GetSelection(), (2, 4))
                self.assertEqual(len(frame.pages), 2)
                frame.select_page(1)
                self.assertEqual(frame.editor.GetValue(), "Second page")
                frame.select_page(0)
                self.assertEqual(frame.editor.GetValue(), "First pageFirst")
                self.assertEqual(frame.editor.GetSelection(), (2, 4))
                self.assertEqual(frame.current.original, "First page")
                with TemporaryDirectory() as folder:
                    target = Path(folder) / "share.png"

                    def accept_share(dialog, title):
                        if title == "Review safe copy":
                            self.assertEqual(dialog.GetAffirmativeId(), wx.ID_OK)
                            self.assertEqual(dialog.GetEscapeId(), wx.ID_CANCEL)
                            texts = [c for c in dialog.GetChildren() if isinstance(c, wx.TextCtrl)]
                            texts[0].SetValue("Reviewed page")
                            check = next(
                                c for c in dialog.GetChildren() if isinstance(c, wx.CheckBox)
                            )
                            self.assertFalse(check.IsChecked())
                            check.SetValue(True)
                        return wx.ID_OK

                    with (
                        answer_modal(
                            "quill.apps.scan_page_actions.show_modal_dialog",
                            accept_share,
                        ),
                        patch.object(wx.FileDialog, "GetPath", return_value=str(target)),
                    ):
                        frame.ProcessCommand(frame.commands["share"].GetId())
                        wait_for(lambda: not frame.busy and not frame.scanner_searching)
                    self.assertTrue(target.exists(), frame.status)
                    self.assertIn(b"Reviewed page", target.read_bytes())
                    self.assertEqual(frame.current.alt_short, "Reviewed page")
                    session = Path(folder) / "session.qscan"

                    with (
                        answer_modal_on(scan, wx.ID_OK),
                        patch.object(wx.FileDialog, "GetPath", return_value=str(session)),
                    ):
                        frame.ProcessCommand(frame.commands["session"].GetId())
                        wait_for(lambda: not frame.busy and not frame.scanner_searching)
                        self.assertTrue(session.is_file())
                        frame.select_page(1)
                        frame.ProcessCommand(frame.commands["open"].GetId())
                        wait_for(lambda: not frame.busy and not frame.scanner_searching)
                        self.assertEqual(frame.current.original, "First page")
                        self.assertEqual(frame.current.alt_short, "Reviewed page")
                        self.assertEqual(frame.editor.GetValue(), "First pageFirst")
                        self.assertEqual(frame.editor.GetSelection(), (2, 4))
                    frame.ocr_path = Path(folder) / "ocr.json"

                    def choose_tesseract(dialog, label):
                        # The settings dialog is now a list of reading models
                        # (d46a4249c), with the Tesseract fields in their own box.
                        from quill.apps.scan_ocr_settings import CATALOGUE
                        from quill.io.scanning.models import TESSERACT_ID

                        fields = (dialog.executable, dialog.language, dialog.data)
                        self.assertTrue(all(w.GetHelpText() for w in fields))
                        row = next(i for i, s in enumerate(CATALOGUE) if s.id == TESSERACT_ID)
                        dialog.models.SetSelection(row)
                        dialog.executable.SetValue(str(Path(folder) / "missing.exe"))
                        return wx.ID_OK

                    get_module = "quill.apps.scan_get_tesseract"
                    frame.editor.SetFocus()
                    frame.editor.SetSelection(2, 4)
                    with (
                        answer_modal(
                            "quill.apps.scan_ocr_settings.show_modal_dialog",
                            choose_tesseract,
                        ),
                        patch(
                            get_module + ".installer.tesseract_install_supported", return_value=True
                        ),
                        patch(get_module + ".show_message_box", return_value=wx.NO) as confirm,
                        patch.object(frame, "download_tesseract") as fetch,
                    ):
                        for ready, safe in [(True, False), (False, False), (False, True)]:
                            with (
                                patch(
                                    get_module + ".installation_status",
                                    return_value=(ready, "Checked"),
                                ) as probe,
                                patch.dict(os.environ, QUILL_SAFE_MODE="1" if safe else "0"),
                            ):
                                frame.ProcessCommand(frame.commands["ocr"].GetId())
                                wait_for(lambda: not frame.busy and not frame.scanner_searching)
                                probe.assert_called_once()
                                self.assertEqual(confirm.call_count, int(not ready and not safe))
                                confirm.reset_mock()
                                fetch.assert_not_called()
                                self.assertIs(wx.Window.FindFocus(), frame.editor)
                                self.assertEqual(frame.editor.GetSelection(), (2, 4))
                    with (
                        answer_modal(
                            "quill.apps.scan_ocr_settings.show_modal_dialog",
                            wx.ID_CANCEL,
                        ),
                        patch.object(frame, "check_tesseract") as probe,
                    ):
                        frame.ProcessCommand(frame.commands["ocr"].GetId())
                        probe.assert_not_called()
                    self.assertIn("OCR: Tesseract, English", frame.status)
                    frame.ProcessCommand(frame.commands["scan"].GetId())
                    wait_for(lambda: not frame.busy and frame.pages[2].attempted)
                    # Since d46a4249c a page Tesseract cannot read is read by the
                    # next ready model. (The sentence saying so is held while this
                    # window is not in front, so check the page, not the status.)
                    self.assertEqual(frame.pages[2].original, "Second page")
                    self.assertNotEqual(frame.pages[2].reading.model_id, "tesseract")
                    self.assertEqual(frame.editor.GetValue(), "First pageFirst")
                    frame.select_page(2)
                    self.assertTrue(frame.current.image.is_file())
                    frame.editor.SetValue("My draft")
                    from quill.io.ocr import OcrLine, OcrResult

                    retried = OcrResult("OCR", "tesseract", lines=[OcrLine("OCR", 95.0)])
                    with patch.object(scan.ScanWindow, "read_working_page", new=lambda *a: retried):
                        frame.ProcessCommand(frame.commands["retry"].GetId())
                        wait_for(lambda: not frame.busy and not frame.scanner_searching)
                    self.assertEqual(frame.current.original, "Second page")  # kept; OCR waits
                    self.assertEqual(frame.editor.GetValue(), "My draft")
                    frame.ProcessCommand(frame.commands["right"].GetId())
                    self.assertEqual(frame.current.turns, 1)
                    frame.ProcessCommand(frame.commands["undo"].GetId())
                    self.assertEqual(frame.current.turns, 0)
                    with patch("quill.apps.scan_page_actions.show_message_box", return_value=wx.NO):
                        frame.ProcessCommand(frame.commands["review"].GetId())
                        self.assertEqual(frame.editor.GetValue(), "My draft")
                    with patch(
                        "quill.apps.scan_page_actions.show_message_box", return_value=wx.YES
                    ):
                        frame.ProcessCommand(frame.commands["review"].GetId())
                        self.assertEqual(frame.editor.GetValue(), "OCR")
                    from concurrent.futures import Future

                    pending = Future()
                    pending.set_result(SimpleNamespace(text="late result"))
                    with patch.object(frame, "worker") as worker:
                        frame.ProcessCommand(frame.commands["retry"].GetId())
                        callback = worker.call_args.args[1]
                        frame.select_page(0)
                        frame.cancel()
                        callback(pending)
                        self.assertEqual(frame.editor.GetValue(), "First pageFirst")
                        self.assertEqual(frame.pages[2].candidate, "OCR")
                        callback(pending)
                        self.assertEqual(frame.editor.GetValue(), "First pageFirst")
            except BaseException as exc:
                failures.append(exc)
            finally:
                frame.unsaved = False
                frame.Close(True)

        real_read = scan.ScanWindow.read_working_page

        def read(window, record, turns, prefs, stop):
            # One reading per page, however often the reading pipeline asks
            # (a second model, the upright check): page 1, then page 2.
            from quill.io.ocr import OcrLine, OcrResult
            from quill.io.scanning.models import TESSERACT_ID, legacy_engine_id

            if legacy_engine_id(prefs.engine) == TESSERACT_ID:
                return real_read(window, record, turns, prefs, stop)  # the real error path
            number = next(i for i, p in enumerate(window.pages) if p is record)
            text = ("First page", "Second page")[min(number, 1)]
            return OcrResult(text, prefs.engine, lines=[OcrLine(text, 95.0)])

        backend = SimpleNamespace(list_scanners=lambda: devices, start_scan=acquire)
        scratch_root = Path.home() / ".quill-pytest-tmp"
        scratch_root.mkdir(exist_ok=True)
        scratch = TemporaryDirectory(
            dir=scratch_root, prefix="scan-editor-smoke-", ignore_cleanup_errors=True
        )  # the log file stays open until the process ends
        self.addCleanup(scratch.cleanup)
        profile = Path(scratch.name)
        for name in ("Roaming", "Local", "quill", "family"):
            (profile / name).mkdir()
        with (
            patch.dict(sys.modules, pagescan=backend),
            # Never the real %APPDATA%\QUILL Scan or QuillVille folders: a
            # scratch profile under the home folder (QUILL_DATA_DIR must be).
            patch.dict(
                os.environ,
                APPDATA=str(profile / "Roaming"),
                LOCALAPPDATA=str(profile / "Local"),
                QUILL_DEV_BUILD="1",
                QUILL_DATA_DIR=str(profile / "quill"),
                QUILL_FAMILY_DIR=str(profile / "family"),
            ),
            # OCR moved from scan.ocr_image into ScanInbox.read_working_page,
            # which picks the chosen engine; stand in at that one seam.
            patch.object(scan.ScanWindow, "read_working_page", autospec=True, side_effect=read),
            patch.object(
                scan.ScanWindow,
                "Show",
                new=lambda window: (wx.Frame.Show(window), wx.CallAfter(exercise)),
            ),
            self.assertRaises(SystemExit) as result,
        ):
            runpy.run_path(
                str(Path(__file__).resolve().parents[1] / "launcher.py"), run_name="__main__"
            )
        self.assertEqual(result.exception.code, 0)
        if failures:
            raise failures[0]


if __name__ == "__main__":
    unittest.main()
