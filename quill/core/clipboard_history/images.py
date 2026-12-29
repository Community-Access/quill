"""Pictures in the clipboard history: their shape, their size and where they are kept.

IW-CLIP-9 describes an image entry as "Image, 1024 by 768, from Edge". A
picture copied in any program reaches the history as a device-independent
bitmap (``CF_DIB``, which Windows makes from every other bitmap format), so
:func:`dib_dimensions` reads its width and height from the header, without
decoding a pixel.

**Kept like the text, never beside it in plain form.** The history file stays
one small protected token (:mod:`.store`); each picture is its own file in
:data:`IMAGES_FOLDER`, written once, protected by the same :class:`Protector`
(DPAPI on Windows, for the signed-in account) and deleted the moment its entry
goes -- deleted, trimmed, expired, cleared, or the history turned off. With no
protector the pictures live in memory only, like the rest of the history.

**Limits.** A picture over :data:`MAX_IMAGE_BYTES` is skipped, never shrunk
(the same rule as text: half of a picture is not what anybody copied), and at
most :data:`MAX_IMAGES_KEPT` pictures are kept: the oldest unpinned one goes
first, because a thousand screenshots is gigabytes, not a history.

Pure and wx-free. Nothing here logs picture content.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import logging
import re
import shutil
import struct
import threading
from pathlib import Path
from typing import Protocol

from quill.core.storage import read_text_retrying, write_text_atomic

logger = logging.getLogger(__name__)

__all__ = [
    "IMAGES_FOLDER",
    "MAX_IMAGES_KEPT",
    "MAX_IMAGE_BYTES",
    "ImageStore",
    "dib_dimensions",
    "image_digest",
    "size_words",
]

#: The most one picture may take, as Windows hands it over (uncompressed).
#: A full-screen 4K screenshot is about 33 MB, so this keeps those.
MAX_IMAGE_BYTES = 40 * 1024 * 1024

#: The most pictures the history keeps at once.
MAX_IMAGES_KEPT = 50

#: The folder beside the history file that holds one protected file per picture.
IMAGES_FOLDER = "clipboard_history_images"

_FILE = re.compile(r"^[0-9a-f]{32}\.dat$")
_MAX_SIDE = 100_000


class TextProtector(Protocol):
    """Encrypts text for the disk and back (the store's :class:`Protector`)."""

    def protect(self, text: str) -> str: ...

    def unprotect(self, token: str) -> str: ...


def dib_dimensions(data: bytes) -> tuple[int, int] | None:
    """``(width, height)`` of a device-independent bitmap, or None when it is not one.

    The header is a ``BITMAPINFOHEADER`` (40 bytes or a later, longer version:
    signed 32-bit width and height, a negative height meaning top-down) or the
    old 12-byte ``BITMAPCOREHEADER`` (unsigned 16-bit width and height).
    """
    if len(data) < 12:
        return None
    header = struct.unpack_from("<I", data, 0)[0]
    if header == 12:
        width, height = struct.unpack_from("<HH", data, 4)
    elif 40 <= header <= len(data):
        width, height = struct.unpack_from("<ii", data, 4)
    else:
        return None
    width, height = abs(int(width)), abs(int(height))
    if not (0 < width <= _MAX_SIDE and 0 < height <= _MAX_SIDE):
        return None
    return width, height


def image_digest(data: bytes) -> str:
    """What makes two copied pictures "the same" for de-duplication."""
    return hashlib.sha256(data).hexdigest()


def size_words(size: int) -> str:
    """A size the way a person says it: "800 bytes", "12 KB", "3.1 MB"."""
    if size < 1024:
        return "1 byte" if size == 1 else f"{max(0, size)} bytes"
    if size < 1024 * 1024:
        return f"{round(size / 1024)} KB"
    return f"{size / (1024 * 1024):.1f} MB"


class ImageStore:
    """The pictures of the history's image entries: one protected file each, or memory."""

    def __init__(self, folder: Path, protector: TextProtector | None) -> None:
        self._folder = folder
        self._protector = protector
        self._memory: dict[str, bytes] = {}
        self._known: set[str] = set()
        self._lock = threading.RLock()

    @property
    def folder(self) -> Path:
        return self._folder

    def _path(self, entry_id: str) -> Path:
        return self._folder / f"{entry_id}.dat"

    def put(self, entry_id: str, data: bytes) -> bool:
        """Keep *data* for *entry_id*; False when it could not be written."""
        with self._lock:
            if self._protector is None:
                self._memory[entry_id] = bytes(data)
                return True
            try:
                token = self._protector.protect(base64.b64encode(data).decode("ascii"))
                self._folder.mkdir(parents=True, exist_ok=True)
                write_text_atomic(self._path(entry_id), token)
            except (OSError, ValueError):
                logger.warning("A clipboard picture could not be saved")
                return False
            self._known.add(entry_id)
            return True

    def has(self, entry_id: str) -> bool:
        with self._lock:
            if self._protector is None:
                return entry_id in self._memory
            return self._path(entry_id).is_file()

    def get(self, entry_id: str) -> bytes | None:
        """The picture kept for *entry_id*, or None when it is gone or unreadable."""
        with self._lock:
            if self._protector is None:
                return self._memory.get(entry_id)
            try:
                token = read_text_retrying(self._path(entry_id))
                return base64.b64decode(self._protector.unprotect(token), validate=True)
            except (OSError, ValueError, UnicodeError, binascii.Error):
                return None

    def adopt(self, ids: set[str]) -> None:
        """At start-up: remember *ids* as kept, and delete every other picture file."""
        with self._lock:
            self._known = set(ids)
            if self._protector is None or not self._folder.is_dir():
                return
            for path in self._folder.iterdir():
                if _FILE.match(path.name) and path.stem not in ids:
                    path.unlink(missing_ok=True)

    def keep_only(self, ids: set[str]) -> None:
        """Delete every picture whose entry is gone."""
        with self._lock:
            for entry_id in [i for i in self._memory if i not in ids]:
                del self._memory[entry_id]
            for entry_id in [i for i in self._known if i not in ids]:
                self._known.discard(entry_id)
                try:
                    self._path(entry_id).unlink(missing_ok=True)
                except OSError:
                    logger.warning("A clipboard picture could not be deleted")

    def wipe(self) -> None:
        """Forget every picture, in memory and on disk."""
        with self._lock:
            self._memory.clear()
            self._known.clear()
            shutil.rmtree(self._folder, ignore_errors=True)
