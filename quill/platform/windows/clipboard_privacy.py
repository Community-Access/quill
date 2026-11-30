"""Read the clipboard privacy markers on Windows (#2647).

The probe behind :func:`quill.core.private_clipboard.is_private_clipboard`.
Presence checks need no open clipboard; reading a ``Can...`` DWORD does, so one
brief open is tried and, if another program holds the clipboard, the answer
falls back to presence alone. Never raises: a probe that fails says "not
private" only for the formats it could not see, and the caller keeps polling.

Windows-only, wx-free.
"""

from __future__ import annotations

import ctypes

from quill.core.private_clipboard import is_private_clipboard

__all__ = ["clipboard_is_private"]


def _registered_id(name: str) -> int:
    try:
        return int(ctypes.windll.user32.RegisterClipboardFormatW(name))
    except Exception:  # noqa: BLE001
        return 0


def _has_format(name: str) -> bool:
    format_id = _registered_id(name)
    if not format_id:
        return False
    try:
        return bool(ctypes.windll.user32.IsClipboardFormatAvailable(format_id))
    except Exception:  # noqa: BLE001
        return False


def clipboard_is_private() -> bool:
    """Whether what is on the clipboard now is marked do-not-record."""
    try:
        import win32clipboard  # noqa: PLC0415 - optional Windows dependency
    except ImportError:
        return is_private_clipboard(_has_format, lambda _name: None)

    opened = False
    tried = False

    def read_dword(name: str) -> int | None:
        # Opened lazily: most copies carry no marker at all, and those never
        # need the clipboard held open (presence checks do not).
        nonlocal opened, tried
        if not tried:
            tried = True
            try:
                win32clipboard.OpenClipboard()
                opened = True
            except Exception:  # noqa: BLE001 - contention: presence still counts
                opened = False
        if not opened:
            return None
        try:
            data = win32clipboard.GetClipboardData(_registered_id(name))
        except Exception:  # noqa: BLE001
            return None
        if isinstance(data, (bytes, bytearray)) and len(data) >= 4:
            return int.from_bytes(bytes(data[:4]), "little")
        return None

    try:
        return is_private_clipboard(_has_format, read_dword)
    finally:
        if opened:
            try:
                win32clipboard.CloseClipboard()
            except Exception:  # noqa: BLE001
                pass
