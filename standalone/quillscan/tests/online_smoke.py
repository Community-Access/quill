"""Drive the Scan command through native controls with an in-process fake transcriber."""

import os
import unittest
from concurrent.futures import Future
from pathlib import Path
from unittest.mock import Mock, patch

import wx
from PIL import Image, ImageDraw

from quill.apps.scan import ScanWindow
from quill.io.scanning.document import ScanPage
from standalone.quillscan.tests.modal_answer import answer_modal


class OnlineWorkflow(unittest.TestCase):
    def test_review_gates_focus_and_edits(self):
        app = wx.App(False)
        with patch.object(ScanWindow, "refresh"):
            f = ScanWindow()
        f.Show()
        try:
            source = Path(f.storage.name) / "fiction.png"
            image = Image.new("RGB", (300, 100), "white")
            draw = ImageDraw.Draw(image)
            draw.text((15, 20), "Faint field", fill="gray")
            draw.text((180, 20), "Second column", fill="gray")
            image.save(source)
            image.save(source.with_suffix(".pdf"), save_all=True, append_images=[image])
            page = ScanPage(source, original="local OCR", corrected="manual correction")
            f.pages = [page]
            f.redraw_pages(page)
            f.editor.SetFocus()
            wx.Yield()
            handler = f.online_handler = Mock()
            handler.eligible_route.return_value = ("Fixture", "https://example.invalid", "mock")
            handler.transcribe.return_value = "proposed text"

            def work(task, done):
                future = Future()
                try:
                    future.set_result(task())
                except Exception as error:
                    future.set_exception(error)
                done(future)

            def dialog(dlg, title):
                if title == "Try online OCR":
                    dlg.SetSelection(int(scenario == "pdf"))
                    return wx.ID_CANCEL if scenario == "chooser" else wx.ID_OK
                if title == "Choose PDF":
                    dlg.SetPath(str(source.with_suffix(".pdf")))
                    return wx.ID_OK
                if title == "Choose PDF page":
                    dlg.SetValue("2")
                    return wx.ID_OK
                if title == "Review online OCR request":
                    consent = next(c for c in dlg.Children if isinstance(c, wx.CheckBox))
                    self.assertFalse(consent.GetValue())
                    self.assertFalse(dlg.FindWindowById(wx.ID_OK).IsEnabled())
                    consent.SetValue(scenario != "decline")
                    if scenario == "changed":
                        Image.new("RGB", (40, 20), "green").save(source)
                    return wx.ID_OK
                self.assertEqual(title, "Compare online OCR")
                fields = [c.GetValue() for c in dlg.Children if isinstance(c, wx.TextCtrl)]
                self.assertEqual(
                    fields, ["" if scenario == "pdf" else "manual correction", "proposed text"]
                )
                return wx.ID_OK if scenario == "replace" else wx.ID_CANCEL

            with (
                patch.object(f, "worker", side_effect=work),
                patch.object(
                    wx.FileDialog, "GetPath", return_value=str(source.with_suffix(".pdf"))
                ),
                answer_modal("quill.apps.scan_online.show_modal_dialog", dialog),
            ):
                for scenario in (
                    "safe",
                    "sensitive",
                    "missing key",
                    "chooser",
                    "decline",
                    "changed",
                    "keep",
                    "pdf",
                    "replace",
                ):
                    handler.transcribe.reset_mock()
                    page.pair_id = "sensitive" if scenario == "sensitive" else ""
                    handler.eligible_route.return_value = (
                        None
                        if scenario == "missing key"
                        else ("Fixture", "https://example.invalid", "mock")
                    )
                    with patch.dict(
                        os.environ, {"QUILL_SAFE_MODE": "1" if scenario == "safe" else "0"}
                    ):
                        f.ProcessCommand(f.commands["online_ocr"].GetId())
                    wx.Yield()
                    self.assertIs(wx.Window.FindFocus(), f.editor, scenario)
                    self.assertEqual(
                        handler.transcribe.call_count,
                        int(scenario in ("keep", "replace", "pdf")),
                        scenario,
                    )
                    self.assertEqual(page.original, "local OCR")
                    self.assertEqual(
                        page.corrected,
                        "proposed text" if scenario == "replace" else "manual correction",
                    )
        finally:
            f.unsaved = False
            f.Close()
            wx.Yield()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    unittest.main()
