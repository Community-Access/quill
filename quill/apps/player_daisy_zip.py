"""DAISY books that arrive as a zip, for QUILL Player.

QUILL's Send to Media Player (and anybody's command line) can hand the Player
a DAISY book still in its zip. Only a zip that holds a DAISY 3 navigation file
(``.ncx``) is unpacked, beside itself, and opened from that file; a DAISY 2.02
book is named as one, so the person hears why it did not open.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

__all__ = ["is_daisy2_zip", "open_daisy_zip"]


def _names(path: Path) -> list[str] | None:
    """The zip's member names, lower-cased; ``None`` when it is not a zip."""
    try:
        with zipfile.ZipFile(path) as archive:
            return [name.lower() for name in archive.namelist()]
    except (OSError, zipfile.BadZipFile):
        return None


def open_daisy_zip(path: Path) -> Path | None:
    """A DAISY zip's navigation file, unpacked beside it; ``None`` for any other zip.

    Only a zip that holds a DAISY navigation file is unpacked, so a zip passed
    to the Player by mistake never leaves a folder behind.
    """
    from quill.core.scribe.results import daisy_entry

    names = _names(path)
    if names is None or not any(name.endswith(".ncx") for name in names):
        return None  # DAISY 2.02 (ncc.html) or not DAISY at all: nothing unpacked
    return daisy_entry(path)


def is_daisy2_zip(path: Path) -> bool:
    """A DAISY 2.02 book, which the Player does not open (it reads DAISY 3).

    Decided by the files (``ncc.html``, no ``.ncx``), never by a ``dc:format``
    label."""
    names = _names(path)
    if names is None:
        return False
    return any(name.endswith("ncc.html") for name in names) and not any(
        name.endswith(".ncx") for name in names
    )
