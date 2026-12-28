"""Work with Clipman when it is there, through Clipman's own command line (Part 1 and 3).

Clipman stays a separate app; nothing here replaces it, and nothing here
writes into Clipman's history file. Every change in Clipman is made **by
Clipman**, asked through what it already offers:

* **Finding it** (:meth:`ClipmanBridge.locate`): Clipman's discovery file
  ``%LOCALAPPDATA%\\Clipman\\running-instance.json`` (checked against the live
  process, so a stale file after a crash says "not running"), its "start
  with Windows" Run entry, and a path the person chose. Clipman is portable,
  so there is no install folder to look in.
* **Inkwell to Clipman, quietest first** (:meth:`send_text`):
  1. ``clipboard`` -- put the text on the clipboard as an ordinary copy;
     Clipman records it like any copy. Works with every Clipman version;
  2. ``file`` -- write a ``.txt`` in Inkwell's own temporary folder and pass
     it to ``clipman.exe``; the window opens or not by Clipman's own "Show
     history after Send To" setting. The file is deleted afterwards;
  3. :meth:`send_entries` -- many named entries at once through
     ``--import`` (opens Clipman's window, fine for a bulk send);
  4. ``add`` -- ``--add <text>``, which always opens the window: last.
* **Clipman to Inkwell** (:meth:`export_snapshot`): ``--export`` into a fresh
  temporary folder, read, then deleted. The snapshot is a ``.clipdb``, so a
  password-protected history stays encrypted on disk while it exists; its
  password is asked by the UI, used once and not kept.
* :meth:`signal` -- ``--show``, ``--pause`` and ``--resume``, for Open Clipman
  History and "Pause Clipman while I dictate or expand".

Every run goes through :func:`quill.stability.safe_subprocess.run_subprocess_safely`
(argv list, no shell, a timeout). Only an executable named ``clipman.exe`` is
started. No network.

Windows-only, wx-free.
"""

from __future__ import annotations

import ctypes
import logging
import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.clipboard_history import clipman
from quill.core.clipboard_history.clipman import ClipmanEntry, ClipmanFormatError
from quill.core.error_codes import CodedError

logger = logging.getLogger(__name__)

__all__ = ["ClipmanBridge", "ClipmanStatus", "ClipmanUnavailableError", "describe_status"]

_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_VALUE = "Clipman"
_STILL_ACTIVE = 259
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_SIGNAL_TIMEOUT_S = 15.0
_EXPORT_TIMEOUT_S = 60.0


class ClipmanUnavailableError(CodedError):
    """Clipman could not be found, or did not do what it was asked."""

    code = "QUILL-PLATFORM-CLIPMAN-UNAVAILABLE"
    user_hint = "Nothing in Clipman was changed."


@dataclass(frozen=True, slots=True)
class ClipmanStatus:
    """Where Clipman is and whether it is running."""

    executable: Path | None
    running: bool
    process_id: int = 0

    @property
    def installed(self) -> bool:
        return self.executable is not None


def _process_image(process_id: int) -> str:
    """The running image path of *process_id*, or ``""`` when it is not running."""
    if process_id <= 0:
        return ""
    try:
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel32.QueryFullProcessImageNameW.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            wintypes.LPWSTR,
            ctypes.POINTER(wintypes.DWORD),
        ]
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, process_id)
        if not handle:
            return ""
        try:
            code = wintypes.DWORD(0)
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return ""
            if code.value != _STILL_ACTIVE:
                return ""
            buffer = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(1024)
            if kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
                return buffer.value
            return ""
        finally:
            kernel32.CloseHandle(handle)
    except Exception:  # noqa: BLE001
        return ""


def _run_entry() -> str:
    """The executable in Clipman's "start with Windows" entry, or ``""``."""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as key:
            value, _kind = winreg.QueryValueEx(key, _RUN_VALUE)
    except OSError:
        return ""
    return str(value or "").strip().strip('"')


def _default_runner(argv: Sequence[str], timeout: float) -> int:
    from quill.stability.safe_subprocess import run_subprocess_safely

    completed = run_subprocess_safely(argv, timeout_seconds=timeout)
    return int(completed.returncode)


class ClipmanBridge:
    """Clipman, reached only through its own command line, files it makes and the clipboard."""

    def __init__(
        self,
        *,
        configured_path: str = "",
        local_appdata: Path | None = None,
        runner: Callable[[Sequence[str], float], int] = _default_runner,
        process_image: Callable[[int], str] = _process_image,
        run_entry: Callable[[], str] = _run_entry,
        temp_root: Path | None = None,
    ) -> None:
        self._configured = configured_path.strip().strip('"')
        appdata = local_appdata or Path(os.environ.get("LOCALAPPDATA", "") or Path.home())
        self._discovery = appdata / "Clipman" / "running-instance.json"
        self._runner = runner
        self._process_image = process_image
        self._run_entry = run_entry
        self._temp_root = temp_root

    # -- finding it --

    def locate(self) -> ClipmanStatus:
        """Where Clipman is, and whether it is running now."""
        instance = None
        try:
            if self._discovery.is_file():
                instance = clipman.parse_instance_state(self._discovery.read_bytes()[:65536])
        except OSError:
            instance = None
        if instance is not None:
            image = self._process_image(instance.process_id)
            if image and os.path.normcase(image) == os.path.normcase(instance.executable):
                return ClipmanStatus(Path(instance.executable), True, instance.process_id)
        for raw in (self._configured, self._run_entry()):
            candidate = str(raw or "").strip().strip('"')
            if (
                candidate
                and Path(candidate).name.lower() == "clipman.exe"
                and Path(candidate).is_file()
            ):
                return ClipmanStatus(Path(candidate), False)
        if instance is not None and Path(instance.executable).is_file():
            return ClipmanStatus(Path(instance.executable), False)
        return ClipmanStatus(None, False)

    def _executable(self) -> Path:
        status = self.locate()
        if status.executable is None:
            raise ClipmanUnavailableError("Clipman was not found on this computer.")
        return status.executable

    def _run(self, argv: Sequence[str], timeout: float) -> int:
        try:
            return self._runner(argv, timeout)
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            raise ClipmanUnavailableError("Clipman did not answer.") from exc

    # -- signals --

    def signal(self, verb: str) -> str:
        """``--show``, ``--pause`` or ``--resume``; the sentence says what happened."""
        status = self.locate()
        if status.executable is None:
            return "Clipman was not found on this computer."
        if not status.running:
            return "Clipman is not running. Start Clipman first."
        try:
            self._run(clipman.signal_argv(status.executable, verb), _SIGNAL_TIMEOUT_S)
        except ClipmanUnavailableError as problem:
            return problem.user_message()
        return {
            "--show": "",  # Clipman's own window opening is the answer
            "--pause": "Clipman paused.",
            "--resume": "Clipman resumed.",
        }.get(verb, "")

    # -- Inkwell to Clipman --

    def _scratch(self) -> Path:
        root = self._temp_root or Path(tempfile.gettempdir())
        root.mkdir(parents=True, exist_ok=True)
        return Path(tempfile.mkdtemp(prefix="quill-inkwell-clipman-", dir=root))

    def send_text(
        self,
        text: str,
        *,
        via: str = "clipboard",
        write_clipboard: Callable[[str], int] | None = None,
    ) -> str:
        """Send *text* to Clipman; *via* is ``clipboard``, ``file`` or ``add``."""
        if not text:
            return "There is no text to send to Clipman."
        if via == "clipboard":
            if write_clipboard is None or write_clipboard(text) <= 0:
                return "Could not put the text on the clipboard. Another program is using it."
            if not self.locate().running:
                return "Copied. Clipman is not running, so it did not record it."
            return "Sent to Clipman."
        try:
            exe = self._executable()
            if via == "add" and len(text) <= clipman.MAX_ADD_CHARS:
                self._run(clipman.add_argv(exe, text), _SIGNAL_TIMEOUT_S)
                return "Sent to Clipman."
            folder = self._scratch()
            try:
                path = folder / "Inkwell.txt"
                path.write_text(text, encoding="utf-8")
                self._run(clipman.send_file_argv(exe, path), _SIGNAL_TIMEOUT_S)
            finally:
                shutil.rmtree(folder, ignore_errors=True)
        except ClipmanUnavailableError as problem:
            return problem.user_message()
        return "Sent to Clipman."

    def send_entries(self, entries: Sequence[tuple[str, str]], *, group: str = "") -> str:
        """Send several ``(text, name)`` entries at once, through ``--import``."""
        rows = [(text, name) for text, name in entries if text]
        if not rows:
            return "There is nothing to send to Clipman."
        try:
            exe = self._executable()
            folder = self._scratch()
            try:
                path = folder / "Inkwell entries.json"
                path.write_bytes(clipman.import_document(rows, group=group))
                self._run(clipman.import_argv(exe, path), _EXPORT_TIMEOUT_S)
            finally:
                shutil.rmtree(folder, ignore_errors=True)
        except ClipmanUnavailableError as problem:
            return problem.user_message()
        noun = "entry" if len(rows) == 1 else "entries"
        return f"Sent {len(rows)} {noun} to Clipman."

    # -- Clipman to Inkwell --

    def export_snapshot(self, *, password: str | None = None) -> list[ClipmanEntry]:
        """A fresh snapshot of Clipman's history, read and deleted.

        Raises :class:`ClipmanUnavailableError` when Clipman cannot be found
        or made no snapshot, :class:`clipman.ClipmanPasswordRequiredError`
        when the history is protected and *password* is missing or wrong, and
        :class:`ClipmanFormatError` when the snapshot is in an unknown shape.
        """
        exe = self._executable()
        folder = self._scratch()
        try:
            path = folder / "Clipman history.clipdb"
            self._run(clipman.export_argv(exe, path), _EXPORT_TIMEOUT_S)
            if not path.is_file():
                raise ClipmanUnavailableError("Clipman did not make a snapshot of its history.")
            size = path.stat().st_size
            if size > clipman.MAX_SNAPSHOT_BYTES:
                raise ClipmanFormatError("The Clipman snapshot is larger than Inkwell reads.")
            data = path.read_bytes()
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        return clipman.parse_snapshot(data, password=password)


def describe_status(status: ClipmanStatus) -> str:
    """One sentence for a status line or the Preferences page."""
    if status.executable is None:
        return "Clipman was not found on this computer."
    if status.running:
        return "Clipman is running."
    return "Clipman is installed but not running."
