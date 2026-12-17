"""Explicit, verified acquisition of Scan's optional Windows OCR component."""

import os
import subprocess
import sys
from threading import Event

import wx

from quill.core import tesseract_install as installer
from quill.io.scanning.recognition import installed_engine
from quill.stability.safe_subprocess import run_subprocess_safely
from quill.ui.dialog_contract import show_message_box


def installation_status(prefs):
    exe = installed_engine(prefs.executable)
    if not exe or not exe.is_absolute() or not exe.is_file():
        return False, (
            "Tesseract was not found. Choose Read, Get Tesseract, or set its place in "
            "Read, Reading models and settings."
        )
    try:
        version = run_subprocess_safely([str(exe), "--version"], timeout_seconds=8)
        args = [str(exe), "--list-langs"]
        if prefs.tessdata:
            args += ["--tessdata-dir", prefs.tessdata]
        langs = run_subprocess_safely(args, timeout_seconds=8)
    except (OSError, subprocess.TimeoutExpired):
        return False, (
            "Could not start Tesseract. Check Read, Reading models and settings, or "
            "choose Read, Get Tesseract."
        )
    banner = (version.stdout.strip() or version.stderr.strip()).lower()
    if version.returncode or not banner.startswith("tesseract "):
        return False, "The selected executable did not identify itself as Tesseract."
    if langs.returncode or not set(prefs.language.split("+")) <= set(langs.stdout.splitlines()):
        return False, (
            "Language data missing. Check Read, Reading models and settings, or choose "
            "Read, Get Tesseract."
        )
    return True, (
        f"Tesseract is ready for {prefs.language}. "
        "Choose Read, Read this page again to read with it."
    )


class GetTesseractMixin:
    def check_tesseract(self, offer=False):
        self.busy = True
        self.say("Checking local Tesseract and language data.")

        def checked(result):
            try:
                ready, message = result.result()
            except Exception:
                self.finish(
                    "Could not check Tesseract. Check Read, Reading models and settings, "
                    "and try again."
                )
                return
            self.finish(message)
            if ready or not offer:
                return
            if os.environ.get("QUILL_SAFE_MODE") == "1" or "--safe-mode" in sys.argv:
                self.say("Get Tesseract is unavailable in Safe Mode.")
                return
            if not installer.tesseract_install_supported():
                self.say("Get Tesseract requires Windows x64.")
                return
            answer = show_message_box(
                message + "\nDownload the 50 MB UB Mannheim Windows x64 installer from QUILL's "
                "GitHub release and open it? Scan verifies its SHA-256 before opening setup. "
                "Choose languages in setup. Your pages stay on this computer.",
                "Get Tesseract",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            if answer == wx.YES:
                self.download_tesseract()

        self.worker(lambda: installation_status(self.ocr), checked)

    def download_tesseract(self):
        stop = self.ocr_cancel = Event()
        self.busy = True
        self.say("Downloading Tesseract. Escape cancels.")
        last = -1

        def progress(frac, label):
            nonlocal last
            if stop.is_set():
                raise installer.TesseractInstallError("Download cancelled.")
            step = int(frac * 10)
            if step != last:
                last = step
                wx.CallAfter(self.deliver, self.say, f"Tesseract download {step * 10} percent.")

        def downloaded(result):
            self.ocr_cancel = None
            try:
                path = result.result()
                if stop.is_set():
                    path.unlink(missing_ok=True)
                    self.finish("Download cancelled.")
                    return
                installer.launch_tesseract_installer(path)
            except (installer.TesseractInstallError, OSError) as exc:
                self.finish(f"Get Tesseract: {exc}")
                return
            self.finish(
                "Complete or cancel Windows setup, then choose Read, Get Tesseract to check again."
            )

        self.worker(
            lambda: installer.download_tesseract_installer(
                progress, timeout_seconds=30, should_cancel=stop.is_set
            ),
            downloaded,
        )
