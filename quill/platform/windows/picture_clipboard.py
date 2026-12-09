"""Put a :class:`~quill.io.picture_clipboard.ClipboardPayload` on the Windows clipboard.

The bytes are built in :mod:`quill.io.picture_clipboard`; this module only owns
the clipboard: open it (retrying briefly, since another program may hold it),
empty it, and hand Windows one global memory block per format. Every format of
one copy goes on together, so a destination chooses among them.

``wx.TheClipboard`` is not used because wx writes its own CF_HTML header and
cannot write the registered ``PNG`` format or a preferred drop effect; the
offsets this feature promises are the ones :func:`quill.io.picture_clipboard.cf_html`
computed and its tests check.

Pass the owning window's handle: with no owner, Windows documents that
``SetClipboardData`` may fail after ``EmptyClipboard``.
"""

from __future__ import annotations

import ctypes
import os
import time
from ctypes import wintypes

from quill.io.picture_clipboard import ClipboardPayload, dropfiles

__all__ = ["CF_DIB", "CF_HDROP", "CF_UNICODETEXT", "read_formats", "write_payload"]

CF_DIB = 8
CF_UNICODETEXT = 13
CF_HDROP = 15
HTML_FORMAT = "HTML Format"
PNG_FORMAT = "PNG"
DROP_EFFECT_FORMAT = "Preferred DropEffect"
_DROPEFFECT_COPY = 1
_GMEM_MOVEABLE = 0x0002
_OPEN_TRIES = 10
_OPEN_PAUSE = 0.03


def _apis():  # noqa: ANN202 - (user32, kernel32) with argument types set
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.CloseClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = wintypes.HANDLE
    user32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
    user32.RegisterClipboardFormatW.restype = wintypes.UINT
    user32.EnumClipboardFormats.argtypes = [wintypes.UINT]
    user32.EnumClipboardFormats.restype = wintypes.UINT
    user32.GetClipboardFormatNameW.argtypes = [wintypes.UINT, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClipboardFormatNameW.restype = ctypes.c_int
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = wintypes.LPVOID
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL
    kernel32.GlobalSize.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalSize.restype = ctypes.c_size_t
    return user32, kernel32


def _blocks(payload: ClipboardPayload, user32) -> list[tuple[int, bytes]]:  # noqa: ANN001
    blocks: list[tuple[int, bytes]] = []
    if payload.html:
        blocks.append((user32.RegisterClipboardFormatW(HTML_FORMAT), payload.html + b"\0"))
    if payload.png:
        blocks.append((user32.RegisterClipboardFormatW(PNG_FORMAT), payload.png))
    if payload.dib:
        blocks.append((CF_DIB, payload.dib))
    if payload.files:
        blocks.append((CF_HDROP, dropfiles(payload.files)))
        effect = _DROPEFFECT_COPY.to_bytes(4, "little")
        blocks.append((user32.RegisterClipboardFormatW(DROP_EFFECT_FORMAT), effect))
    if payload.text:
        blocks.append((CF_UNICODETEXT, payload.text.encode("utf-16-le") + b"\0\0"))
    return blocks


def _open(user32, owner: int) -> bool:  # noqa: ANN001
    for _attempt in range(_OPEN_TRIES):
        if user32.OpenClipboard(owner or None):
            return True
        time.sleep(_OPEN_PAUSE)
    return False


def write_payload(payload: ClipboardPayload, owner: int = 0) -> bool:
    """Replace the clipboard's contents with *payload*; True when every format went on.

    *owner* is the window handle that owns the clipboard (0 for none). Off
    Windows, nothing happens and the answer is False.
    """
    if os.name != "nt":
        return False
    user32, kernel32 = _apis()
    blocks = _blocks(payload, user32)
    if not blocks or not _open(user32, owner):
        return False
    try:
        if not user32.EmptyClipboard():
            return False
        for format_id, data in blocks:
            handle = kernel32.GlobalAlloc(_GMEM_MOVEABLE, len(data))
            if not handle:
                return False
            pointer = kernel32.GlobalLock(handle)
            if not pointer:
                kernel32.GlobalFree(handle)
                return False
            try:
                ctypes.memmove(pointer, data, len(data))
            finally:
                kernel32.GlobalUnlock(handle)
            if not user32.SetClipboardData(format_id, handle):
                kernel32.GlobalFree(handle)  # still ours when Windows refused it
                return False
        return True
    finally:
        user32.CloseClipboard()


def read_formats(owner: int = 0) -> dict[str, bytes]:
    """What is on the clipboard now, by format name, for the tests that check a copy.

    Standard formats are named ``CF_DIB``, ``CF_UNICODETEXT`` and ``CF_HDROP``;
    registered ones by their registered name. Only those four kinds are read.
    """
    if os.name != "nt":
        return {}
    user32, kernel32 = _apis()
    if not _open(user32, owner):
        return {}
    found: dict[str, bytes] = {}
    try:
        standard = {CF_DIB: "CF_DIB", CF_UNICODETEXT: "CF_UNICODETEXT", CF_HDROP: "CF_HDROP"}
        wanted = {HTML_FORMAT, PNG_FORMAT, DROP_EFFECT_FORMAT}
        format_id = user32.EnumClipboardFormats(0)
        while format_id:
            name = standard.get(format_id, "")
            if not name and format_id >= 0xC000:
                buffer = ctypes.create_unicode_buffer(256)
                if user32.GetClipboardFormatNameW(format_id, buffer, 256):
                    name = buffer.value if buffer.value in wanted else ""
            if name:
                handle = user32.GetClipboardData(format_id)
                pointer = kernel32.GlobalLock(handle) if handle else None
                if pointer:
                    try:
                        found[name] = ctypes.string_at(pointer, kernel32.GlobalSize(handle))
                    finally:
                        kernel32.GlobalUnlock(handle)
            format_id = user32.EnumClipboardFormats(format_id)
    finally:
        user32.CloseClipboard()
    return found
