"""Send a file to the Windows Recycle Bin, so deleting it can be undone.

Used where QUILL deletes something a person made (Scan's "Also delete a removed
page's picture file", 2026-12-08). The Shell's own FO_DELETE with
FOF_ALLOWUNDO is the one call that puts a file in the Recycle Bin rather than
erasing it; ``os.remove`` cannot. Silent, no confirmation of its own (the app
has already asked) and no error dialog: the caller says what happened.

ctypes only, so nothing new goes into any build.
"""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path

__all__ = ["send_to_recycle_bin"]

_FO_DELETE = 3
_FOF_SILENT = 0x0004
_FOF_NOCONFIRMATION = 0x0010
_FOF_ALLOWUNDO = 0x0040
_FOF_NOERRORUI = 0x0400


class _SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p),
        ("wFunc", ctypes.c_uint),
        ("pFrom", ctypes.c_wchar_p),
        ("pTo", ctypes.c_wchar_p),
        ("fFlags", ctypes.c_ushort),
        ("fAnyOperationsAborted", ctypes.c_int),
        ("hNameMappings", ctypes.c_void_p),
        ("lpszProgressTitle", ctypes.c_wchar_p),
    ]


def send_to_recycle_bin(path: Path) -> bool:
    """True when *path* is now in the Recycle Bin (and so gone from where it was).

    False, with the file left exactly where it was, off Windows, for a path that
    is not a file, or when the Shell refuses.
    """
    path = Path(path)
    if not sys.platform.startswith("win") or not path.is_file():
        return False
    operation = _SHFILEOPSTRUCTW(
        None,
        _FO_DELETE,
        str(path.resolve()) + "\0",  # the list ends with a second NUL; ctypes adds one
        None,
        _FOF_ALLOWUNDO | _FOF_NOCONFIRMATION | _FOF_SILENT | _FOF_NOERRORUI,
        0,
        None,
        None,
    )
    try:
        result = ctypes.WinDLL("shell32").SHFileOperationW(ctypes.byref(operation))
    except OSError:
        return False
    return result == 0 and not operation.fAnyOperationsAborted and not path.exists()
