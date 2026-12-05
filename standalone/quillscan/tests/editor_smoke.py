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

from quill.apps import scan, scan_ocr_settings
from quill.io.ocr import OcrResult
from quill.io.scanning.models import TESSERACT_ID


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
                wait_for(lambda: not frame.busy)
                frame.scanners.SetSelection(0)
                frame.update()
                self.assertEqual(
                    len({int(item.GetId()) for item in frame.menu_items.values()}),
                    len(frame.menu_items),
                )
                menu_titles = [
                    frame.GetMenuBar().GetMenuLabel(index).replace("&", "")
                    for index in range(frame.GetMenuBar().GetMenuCount())
                ]
                self.assertEqual(
                    menu_titles, ["File", "Edit", "View", "Scan", "Tools", "AI", "Help"]
                )
                self.assertIn("Ask", frame._app_ai_menu.FindItemByPosition(0).GetItemLabelText())
                original_scan_key = frame.keymap["scan.quick_scan"]
                frame.keymap["scan.quick_scan"] = "Ctrl+Alt+F9"
                frame._reload_shortcuts_from_keymap()
                self.assertIn("Ctrl+Alt+F9", frame.menu_items["scan"].GetItemLabel())
                frame.keymap["scan.quick_scan"] = original_scan_key
                frame._reload_shortcuts_from_keymap()
                frame.ocr = scan.Preferences()
                frame.settings_path = Path(frame.storage.name) / "settings.json"
                frame.ProcessCommand(frame.menu_items["default"].GetId())
                self.assertIn("Default scanner set to Test LAN flatbed", frame.status)
                devices.clear()
                frame.refresh()
                wait_for(lambda: not frame.busy)
                self.assertEqual(frame.scanners.GetSelection(), wx.NOT_FOUND)
                self.assertIn("Default scanner unavailable", frame.status)
                devices.append(device)
                frame.refresh()
                wait_for(lambda: not frame.busy)
                self.assertEqual(frame.scanners.GetStringSelection(), device.name)

                frame.ProcessCommand(frame.menu_items["scan"].GetId())
                wait_for(lambda: not frame.busy)
                ui = wx.UIActionSimulator()
                frame.page_list.SetFocus()
                ui.Char(ord("E"), wx.MOD_CONTROL)
                wait_for(lambda: wx.Window.FindFocus() is frame.editor)
                self.assertIs(wx.Window.FindFocus(), frame.editor)
                self.assertEqual(
                    frame.editor.GetValue(),
                    "First page",
                    (
                        f"status={frame.status}; pages={len(frame.pages)}; "
                        f"current={frame.current!r}; "
                        f"original={getattr(frame.current, 'original', None)!r}; "
                        f"corrected={getattr(frame.current, 'corrected', None)!r}; "
                        f"edited={getattr(frame.current, 'edited', None)!r}"
                    ),
                )
                frame.editor.SetSelection(0, 5)
                ui.Char(ord("C"), wx.MOD_CONTROL)
                wx.Yield()
                frame.editor.SetInsertionPointEnd()
                ui.Char(ord("V"), wx.MOD_CONTROL)
                wait_for(lambda: frame.editor.GetValue() == "First pageFirst")
                self.assertEqual(frame.editor.GetValue(), "First pageFirst")
                frame.editor.SetSelection(2, 4)
                frame.ProcessCommand(frame.menu_items["scan"].GetId())
                wait_for(lambda: not frame.busy)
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
                    session = Path(folder) / "session.qscan"

                    with (
                        patch.object(scan, "show_modal_dialog", return_value=wx.ID_OK),
                        patch.object(wx.FileDialog, "GetPath", return_value=str(session)),
                    ):
                        frame.ProcessCommand(frame.menu_items["session"].GetId())
                        wait_for(lambda: not frame.busy)
                        self.assertTrue(session.is_file())
                        frame.select_page(1)
                        frame.ProcessCommand(frame.menu_items["open"].GetId())
                        wait_for(lambda: not frame.busy)
                        self.assertEqual(frame.current.original, "First page")
                        self.assertEqual(frame.editor.GetValue(), "First pageFirst")
                        self.assertEqual(frame.editor.GetSelection(), (2, 4))
                    frame.ocr_path = Path(folder) / "ocr.json"

                    def choose_tesseract(dialog, label):
                        index = next(
                            i
                            for i, spec in enumerate(scan_ocr_settings.CATALOGUE)
                            if spec.id == TESSERACT_ID
                        )
                        dialog.models.SetSelection(index)
                        dialog.executable.SetValue(sys.executable)
                        for field in (
                            dialog.executable,
                            dialog.language,
                            dialog.data,
                            dialog.docling,
                        ):
                            self.assertTrue(field.GetHelpText())
                        return wx.ID_OK

                    get_module = "quill.apps.scan_get_tesseract"
                    frame.editor.SetFocus()
                    frame.editor.SetSelection(2, 4)
                    with (
                        patch("quill.apps.scan_ocr_settings.show_modal_dialog", choose_tesseract),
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
                                frame.ProcessCommand(frame.menu_items["ocr"].GetId())
                                wait_for(lambda: not frame.busy)
                                probe.assert_called_once()
                                self.assertEqual(confirm.call_count, int(not ready and not safe))
                                confirm.reset_mock()
                                fetch.assert_not_called()
                                self.assertIs(wx.Window.FindFocus(), frame.editor)
                                self.assertEqual(frame.editor.GetSelection(), (2, 4))
                    with (
                        patch(
                            "quill.apps.scan_ocr_settings.show_modal_dialog",
                            return_value=wx.ID_CANCEL,
                        ),
                        patch.object(frame, "check_tesseract") as probe,
                    ):
                        frame.ProcessCommand(frame.menu_items["ocr"].GetId())
                        probe.assert_not_called()
                    self.assertIn("Recognition: Tesseract, English", frame.status)
                    with (
                        patch.object(
                            scan,
                            "recognize",
                            side_effect=scan.RecognitionError("Tesseract was not found."),
                        ),
                        patch.object(frame, "check_tesseract"),
                    ):
                        frame.ProcessCommand(frame.menu_items["continue"].GetId())
                        wait_for(lambda: not frame.busy)
                    self.assertIn("Tesseract was not found", frame.status)
                    self.assertEqual(frame.editor.GetValue(), "First pageFirst")
                    frame.select_page(2)
                    self.assertTrue(frame.current.image.is_file())
                    frame.editor.SetValue("My draft")
                    with patch.object(
                        scan,
                        "recognize",
                        return_value=OcrResult(text="OCR", engine="Tesseract", lines=[]),
                    ):
                        frame.ProcessCommand(frame.menu_items["retry"].GetId())
                        wait_for(lambda: not frame.busy)
                    self.assertEqual(frame.current.original, "OCR")
                    self.assertEqual(frame.editor.GetValue(), "My draft")
            except BaseException as exc:
                failures.append(exc)
            finally:
                frame.unsaved = False
                frame.Close(True)

        backend = SimpleNamespace(list_scanners=lambda: devices, start_scan=acquire)
        with (
            patch.dict(sys.modules, pagescan=backend),
            patch.object(
                scan,
                "recognize",
                side_effect=[
                    OcrResult(text="First page", engine="Windows OCR", lines=[]),
                    OcrResult(text="Second page", engine="Windows OCR", lines=[]),
                ],
            ),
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
