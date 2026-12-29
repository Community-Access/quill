"""Windows' known folders, by name: Downloads, Documents and the rest (IW-SEL-4).

``SHGetKnownFolderPath`` is the only right answer for where a person's
Downloads folder is: it follows a folder moved to another drive or
redirected to OneDrive. Off Windows (tests, a developer's machine) the answer
falls back to the folder of that name under the home directory.
"""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

__all__ = ["KNOWN_FOLDER_IDS", "known_folder"]

#: Names to their KNOWNFOLDERID.
KNOWN_FOLDER_IDS: dict[str, str] = {
    "Downloads": "374DE290-123F-4565-9164-39C4925E467B",
    "Documents": "FDD39AD0-238F-46AF-ADB4-6C85480369C7",
    "Desktop": "B4BFCC3A-DB2C-424C-B029-7FE99A87C641",
    "Pictures": "33E28130-4E1E-4676-835A-98395C3BC3BB",
    "Music": "4BD8D571-6D19-48D3-BE97-422220080E43",
    "Videos": "18989B1D-99B5-455B-841C-AB7C74E4DDFC",
}

_ENVIRONMENT: dict[str, str] = {
    "Home": "USERPROFILE",
    "AppData": "APPDATA",
    "LocalAppData": "LOCALAPPDATA",
    "Temp": "TEMP",
}


def _shell_path(folder_id: str) -> str | None:
    import ctypes

    try:
        guid = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(folder_id).bytes_le)
        path = ctypes.c_wchar_p()
        shell32 = ctypes.windll.shell32  # type: ignore[attr-defined]
        if shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(path)):
            return None
        try:
            return path.value or None
        finally:
            ctypes.windll.ole32.CoTaskMemFree(path)  # type: ignore[attr-defined]
    except (AttributeError, OSError, ValueError):
        return None


def known_folder(name: str) -> str | None:
    """The path of known folder *name* (as :data:`KNOWN_FOLDER_IDS` spells it)."""
    if name in _ENVIRONMENT:
        value = os.environ.get(_ENVIRONMENT[name], "")
        if value:
            return value
        if name == "Home":
            return str(Path.home())
        return None
    folder_id = KNOWN_FOLDER_IDS.get(name)
    if folder_id is None:
        return None
    if sys.platform.startswith("win"):
        found = _shell_path(folder_id)
        if found:
            return found
    return str(Path.home() / name)
