"""The Windows pieces of Inkwell's clipboard history, and the one call that builds it.

* :class:`DpapiProtector` -- the history's encryption at rest, through
  :mod:`quill.platform.windows.dpapi` with its own entropy, scoped to the
  signed-in Windows account.
* :class:`WindowsHistoryClipboard` -- the :class:`ClipboardPort` the service
  reads, writes and clears through, and puts a kept picture back with. A
  write is an ordinary copy (paste recent, append mode and "Send to Clipman
  through the clipboard" all want other programs to see it); the service
  remembers its sequence number so the history never records it.
* :func:`key_taken_elsewhere` -- the clash probe for
  :meth:`ClipboardHistoryService.key_clashes`, built on
  :func:`quill.platform.windows.hotkey_owner.chord_owner`.
* :func:`read_clipman_entries` -- Clipman's ``Clipman.Entries.Json`` clipboard
  format, when somebody copies entries inside Clipman.
* :class:`ClipboardWatcher` -- the listener, the reader and the service tied
  together: each change is screened and, if allowed, kept; *on_outcome* hears
  about it on the listener thread.
* :func:`build_service` -- what Inkwell calls at start-up.

Windows-only, wx-free.
"""

from __future__ import annotations

import ctypes
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.clipboard_history.clipman import (
    CLIPBOARD_FORMAT,
    ClipmanEntry,
    ClipmanFormatError,
    parse_entries_clipboard,
)
from quill.core.clipboard_history.keys import chord_to_win32
from quill.core.clipboard_history.service import CaptureOutcome, ClipboardHistoryService
from quill.core.clipboard_history.slots import TrayLike
from quill.platform.windows.clipboard_listener import (
    CF_DIB,
    CF_UNICODETEXT,
    ClipboardListener,
    read_capture,
    read_context,
)

logger = logging.getLogger(__name__)

__all__ = [
    "ClipboardWatcher",
    "DpapiProtector",
    "WindowsHistoryClipboard",
    "build_service",
    "current_sequence",
    "key_taken_elsewhere",
    "read_clipman_entries",
]

#: The history's own DPAPI entropy, so its blobs are not interchangeable with
#: credentials'. Never change it: every saved history would become unreadable.
_ENTROPY = b"quill-inkwell-clipboard-history"


class DpapiProtector:
    """Encrypt the history for this Windows account (DPAPI, no UI prompt)."""

    def protect(self, text: str) -> str:
        from quill.platform.windows.dpapi import protect_secret

        return protect_secret(text, entropy=_ENTROPY)

    def unprotect(self, token: str) -> str:
        from quill.platform.windows.dpapi import unprotect_secret

        return unprotect_secret(token, entropy=_ENTROPY)


def _win32clipboard() -> Any:
    import win32clipboard  # noqa: PLC0415 - optional Windows dependency

    return win32clipboard


def _sequence() -> int:
    try:
        user32 = ctypes.WinDLL("user32")
        user32.GetClipboardSequenceNumber.restype = ctypes.c_ulong
        return int(user32.GetClipboardSequenceNumber())
    except Exception:  # noqa: BLE001
        return 0


def current_sequence() -> int:
    """Windows' clipboard sequence number now, or 0 when it cannot be read."""
    return _sequence()


class WindowsHistoryClipboard:
    """The machine's clipboard for the service: read text, write text, clear."""

    def __init__(self, api: Any = None, sequence: Callable[[], int] | None = None) -> None:
        self._api = api
        self._sequence = sequence or _sequence

    def _clipboard(self) -> Any:
        return self._api if self._api is not None else _win32clipboard()

    def read_text(self) -> str | None:
        try:
            api = self._clipboard()
            api.OpenClipboard()
        except Exception:  # noqa: BLE001 - another program holds it
            return None
        try:
            if not api.IsClipboardFormatAvailable(CF_UNICODETEXT):
                return ""
            value = api.GetClipboardData(CF_UNICODETEXT)
            return value if isinstance(value, str) else ""
        except Exception:  # noqa: BLE001
            return None
        finally:
            try:
                api.CloseClipboard()
            except Exception:  # noqa: BLE001
                pass

    def write_text(self, text: str) -> int:
        return self._write(CF_UNICODETEXT, text)

    def write_image(self, dib: bytes) -> int:
        """Put a kept picture (a device-independent bitmap) back on the clipboard."""
        return self._write(CF_DIB, dib)

    def _write(self, fmt: int, value: Any) -> int:
        try:
            api = self._clipboard()
            api.OpenClipboard()
        except Exception:  # noqa: BLE001
            return 0
        try:
            api.EmptyClipboard()
            api.SetClipboardData(fmt, value)
        except Exception:  # noqa: BLE001
            return 0
        finally:
            try:
                api.CloseClipboard()
            except Exception:  # noqa: BLE001
                pass
        return self._sequence() or 0

    def clear(self) -> bool:
        try:
            api = self._clipboard()
            api.OpenClipboard()
        except Exception:  # noqa: BLE001
            return False
        try:
            api.EmptyClipboard()
            return True
        except Exception:  # noqa: BLE001
            return False
        finally:
            try:
                api.CloseClipboard()
            except Exception:  # noqa: BLE001
                pass


def key_taken_elsewhere(chord: str) -> bool | None:
    """True when another program holds *chord* system-wide; None when unknown."""
    win32 = chord_to_win32(chord)
    if win32 is None:
        return None
    from quill.platform.windows.hotkey_owner import ChordOwner, chord_owner

    owner = chord_owner(*win32)
    if owner is ChordOwner.ANOTHER_APPLICATION:
        return True
    if owner is ChordOwner.FREE:
        return False
    return None


def read_clipman_entries(api: Any = None) -> list[ClipmanEntry] | None:
    """Clipman's entries on the clipboard, or None when there are none (or unreadable)."""
    try:
        clipboard = api if api is not None else _win32clipboard()
        format_id = int(clipboard.RegisterClipboardFormat(CLIPBOARD_FORMAT))
        if not format_id or not clipboard.IsClipboardFormatAvailable(format_id):
            return None
        clipboard.OpenClipboard()
    except Exception:  # noqa: BLE001
        return None
    try:
        raw = clipboard.GetClipboardData(format_id)
    except Exception:  # noqa: BLE001
        return None
    finally:
        try:
            clipboard.CloseClipboard()
        except Exception:  # noqa: BLE001
            pass
    data = raw.encode("utf-16-le") if isinstance(raw, str) else bytes(raw or b"")
    try:
        return parse_entries_clipboard(data) or None
    except ClipmanFormatError:
        logger.info("Clipman clipboard entries were not in a known shape")
        return None


class ClipboardWatcher:
    """Listener + reader + service: every change screened, the allowed ones kept."""

    def __init__(
        self,
        service: ClipboardHistoryService,
        *,
        on_outcome: Callable[[CaptureOutcome], None] | None = None,
        listener_factory: Callable[[Callable[[], None]], Any] = ClipboardListener,
        capture_reader: Callable[..., Any] = read_capture,
        context_reader: Callable[..., Any] = read_context,
    ) -> None:
        self._service = service
        self._on_outcome = on_outcome
        self._listener = listener_factory(self.handle_change)
        self._read_capture = capture_reader
        self._read_context = context_reader

    @property
    def running(self) -> bool:
        return bool(getattr(self._listener, "running", False))

    def start(self) -> bool:
        return bool(self._listener.start())

    def stop(self) -> None:
        self._listener.stop()

    def handle_change(self) -> None:
        """One clipboard change: read, describe, screen, keep (listener thread)."""
        service = self._service
        config = service.config
        if not config.enabled and not service.append_mode_on:
            return  # nothing to do: the copy is not even read
        read = self._read_capture(config.max_item_chars)
        if read is None:
            return
        capture, owner, private = read
        if service.is_own_write(capture.sequence):
            return
        context = self._read_context(owner, private)
        outcome = service.on_clipboard_change(capture, context)
        if self._on_outcome is not None:
            self._on_outcome(outcome)


def build_service(data_dir: Path, *, tray: TrayLike | None = None) -> ClipboardHistoryService:
    """The clipboard history service with DPAPI storage and the real clipboard."""
    return ClipboardHistoryService(
        data_dir,
        protector=DpapiProtector(),
        clipboard=WindowsHistoryClipboard(),
        tray=tray,
    )
