"""Exercise Scan acquisition decisions with a fake installer and no network."""

import unittest
from concurrent.futures import Future
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import wx

from quill.apps import scan_get_tesseract as get
from quill.io.scanning.recognition import Preferences


class Host(get.GetTesseractMixin):
    ocr = Preferences()
    say = Mock()
    finish = Mock()
    deliver = Mock()

    def worker(self, task, complete):
        result = Future()
        try:
            result.set_result(task())
        except Exception as exc:
            result.set_exception(exc)
        complete(result)


class Obtain(unittest.TestCase):
    def test_decisions(self):
        for ready, answer, failure, cancel in [
            (True, wx.YES, False, False),
            (False, wx.NO, False, False),
            (False, wx.YES, False, False),
            (False, wx.YES, True, False),
            (False, wx.YES, False, True),
        ]:
            with (
                self.subTest(ready=ready, answer=answer, failure=failure, cancel=cancel),
                TemporaryDirectory() as temp,
            ):
                host = Host()
                path = Path(temp) / "fixture.exe"
                path.touch()

                def download(
                    progress, failure=failure, cancel=cancel, host=host, path=path, **kwargs
                ):
                    if failure:
                        raise get.installer.TesseractInstallError("Checksum mismatch")
                    if cancel:
                        host.ocr_cancel.set()
                    return path

                with (
                    patch.object(get, "installation_status", return_value=(ready, "Local check")),
                    patch.object(get.installer, "tesseract_install_supported", return_value=True),
                    patch.object(get, "show_message_box", return_value=answer) as confirm,
                    patch.object(
                        get.installer, "download_tesseract_installer", side_effect=download
                    ) as fetch,
                    patch.object(get.installer, "launch_tesseract_installer") as launch,
                ):
                    host.check_tesseract(True)
                self.assertEqual(confirm.called, not ready)
                self.assertEqual(fetch.called, not ready and answer == wx.YES)
                self.assertEqual(launch.called, fetch.called and not (failure or cancel))
                if cancel:
                    self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
