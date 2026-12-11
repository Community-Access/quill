"""The names people know programs by, for lists of apps that play sound.

Windows lists a sound session by its executable ("Code.exe"); the program's own
version resource carries the name its maker gives it ("Visual Studio Code").
:func:`friendly_app_name` prefers that description, then the product name, then
the executable without ``.exe``. A browser engine's helper (WebView2, which
plays the sound of Teams, Outlook and many others) is named for the program
that owns it, since that is the program the person thinks is playing.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

__all__ = ["friendly_app_name", "version_name"]

#: Helpers that play sound for another program; named for their owner.
_HOSTED = frozenset({"msedgewebview2.exe", "msedge_webview2.exe"})
#: Descriptions that name a framework or a generic host, not the program.
_GENERIC = frozenset({"", "electron", "chromium", "application", "host process"})


def version_name(path: str) -> str:
    """The FileDescription, else ProductName, from ``path``'s version resource."""
    try:
        import win32api

        translations = win32api.GetFileVersionInfo(path, r"\VarFileInfo\Translation") or []
        codes = [f"{lang:04x}{page:04x}" for lang, page in translations] + ["040904b0"]
        for field in ("FileDescription", "ProductName"):
            for code in codes:
                try:
                    value = win32api.GetFileVersionInfo(path, rf"\StringFileInfo\{code}\{field}")
                except Exception:  # noqa: BLE001, S112 - try the next language
                    continue
                text = " ".join(str(value or "").split())
                if text.casefold() not in _GENERIC:
                    return text
    except Exception:  # noqa: BLE001 - no resource means no name from it
        logger.debug("No version name for %s", path, exc_info=True)
    return ""


def _own_name(process: Any) -> str:
    try:
        path = process.exe()
    except Exception:  # noqa: BLE001 - protected or gone
        path = ""
    name = version_name(path) if path else ""
    if name:
        return name
    try:
        return Path(process.name()).stem
    except Exception:  # noqa: BLE001
        return ""


def friendly_app_name(process: Any) -> str:
    """The name to show for a ``psutil.Process`` playing sound."""
    try:
        executable = process.name().casefold()
    except Exception:  # noqa: BLE001
        return ""
    if executable in _HOSTED:
        try:
            for parent in process.parents():
                if parent.name().casefold() not in _HOSTED:
                    owner = _own_name(parent)
                    if owner:
                        return f"{owner} (web content)"
                    break
        except Exception:  # noqa: BLE001 - fall back to the helper's own name
            pass
    return _own_name(process)
