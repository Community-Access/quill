"""Exercise the scanner menu, shared conversion dialog, queue and in-process Scribe."""

import os
import socket
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import wx

from quill.apps.scan import ScanWindow
from quill.core.scribe import queue as q
from quill.core.scribe.client import ScribeClient
from quill.core.scribe.options import ScribeOptions
from quill.core.scribe.runner import QueueService, default_channel_opener
from quill.io.scanning.document import ScanPage
from standalone.quillscan.tests.modal_answer import answer_modal
from tests.unit.core.scribe.fake_scribe import BASE, FakeClock, FakeScribe, StaticTokens


class ScribeWorkflow(unittest.TestCase):
    def test_scan_menu_consent_cancel_and_convert(self):
        app = wx.App(False)
        with TemporaryDirectory() as folder, patch.object(ScanWindow, "refresh"):
            root = Path(folder)
            frame = ScanWindow()
            frame.Show()
            self.addCleanup(frame.Destroy)
            self.addCleanup(frame.pool.shutdown)
            self.addCleanup(frame.storage.cleanup)
            self.assertNotIn("_scribe_host", frame.__dict__)
            server = FakeScribe()
            clock = FakeClock()
            server.clock = clock
            client = ScribeClient(StaticTokens(server), base_url=BASE, transport=server.transport)
            queue = q.FamilyQueue(root / "queue", now=clock)
            service = QueueService(
                "QUILL Scan",
                queue=queue,
                client_factory=lambda: client,
                channel_opener=default_channel_opener(server.connector),
                download_root=lambda: str(root / "out"),
                clock=clock,
                sleep=clock.sleep,
            )
            source = root / "selected.png"
            page = Path(frame.storage.name) / "page-1.png"
            image = wx.Image(2, 2)
            self.assertTrue(image.SaveFile(str(page), wx.BITMAP_TYPE_PNG))
            frame.pages = [ScanPage(page)]
            frame.page_list.Append("Page 1")
            frame.select_page(0)
            with (
                patch.object(socket.socket, "connect", side_effect=AssertionError("network")),
                patch.dict(os.environ, {"QUILL_SAFE_MODE": "1"}),
                patch.object(frame, "save") as save,
            ):
                frame.ProcessCommand(frame.commands["scribe_page"].GetId())
                save.assert_not_called()
                self.assertIn("Safe Mode", frame.state)
            with (
                patch.object(frame, "_scribe_pick", return_value=[source]),
                patch("quill.apps.scan_scribe.show_message_box", return_value=wx.NO),
            ):
                frame.ProcessCommand(frame.commands["scribe_file"].GetId())
                self.assertNotIn("_scribe_host", frame.__dict__)

            controller = frame._scribe()
            controller._queue = queue
            options = ScribeOptions(default_formats=["docx"])
            answer = wx.ID_CANCEL

            def review(dialog, _label):
                self.assertIn(source.name, dialog.consent.GetValue())
                self.assertFalse(dialog.groups.describe.IsShown())
                self.assertFalse(dialog.result().settings.add_image_descriptions)
                return answer

            save_as = []  # one entry per Save As dialog answered

            with (
                patch.object(socket.socket, "connect", side_effect=AssertionError("network")),
                answer_modal(
                    "quill.apps.scan_afterwards.show_modal_dialog",
                    lambda *_: save_as.append(1) or wx.ID_OK,
                ),
                patch.object(wx.FileDialog, "GetPath", return_value=str(source)),
                patch("quill.apps.scan_scribe.show_message_box", return_value=wx.YES) as confirm,
                answer_modal("quill.ui.dialog_contract.show_modal_dialog", review),
                patch.object(controller, "ensure_signed_in", return_value=True),
                patch.object(controller, "options", return_value=options),
                patch.object(controller, "save_options"),
                patch.object(controller, "_background"),
                patch.object(controller, "wake", side_effect=service.tick),
                patch.object(controller, "open_conversions") as conversions,
            ):
                frame.ProcessCommand(frame.commands["scribe_page"].GetId())
                self.assertEqual(save_as, [1])
                self.assertEqual(source.read_bytes(), page.read_bytes())
                self.assertIn("original image of page 1", confirm.call_args.args[0])
                self.assertEqual(server.requests, [])
                self.assertEqual(queue.jobs(), [])
                answer = wx.ID_OK
                frame.ProcessCommand(frame.commands["scribe_page"].GetId())
                self.assertEqual(save_as, [1, 1])
                self.assertEqual(len(queue.jobs()), 1, frame.state)
                job = queue.jobs()[0]
                self.assertEqual(job.state, q.DONE)
                self.assertEqual(job.app, "QUILL Scan")
                self.assertTrue(Path(job.outputs["docx"]).is_file())
                conversions.assert_called_once()
            with (
                patch.object(frame, "_scribe_pick", return_value=[source]),
                patch("quill.apps.scan_scribe.show_message_box", return_value=wx.YES),
                patch.object(controller, "convert_files", side_effect=OSError("synthetic failure")),
            ):
                frame.ProcessCommand(frame.commands["scribe_file"].GetId())
                self.assertIn("Check the account or connection", frame.state)
                self.assertTrue(frame.current.image.is_file())
            service.stop()
            frame.Hide()
            app.Yield()


if __name__ == "__main__":
    unittest.main()
