"""Create a new, bounded local M3U8 from an Explorer selection.

The optional template is read, never edited. Publishing is exclusive: no
existing file or symlink at the destination can ever be replaced.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable
from pathlib import Path

from quill.core.media import player_explorer as model
from quill.core.media.player_playlist import Item, item_path
from quill.core.media.playlist_files import write_m3u8
from quill.core.windows_media import PLAYER_AUDIO_TYPES


def _checked_items(items: list[Item], cancelled: Callable[[], bool]) -> None:
    if len(items) > model.MAX_ROWS:
        raise model.SelectionLimitError("Combined playlist exceeds the item limit")
    for item in items:
        if cancelled():
            raise InterruptedError
        raw = item_path(item)
        if item[1][0] != "track" or any(ord(char) < 32 for char in raw):
            raise ValueError("Playlist contains an unsafe audio reference")
        path = model.local_path(raw)
        if path is None or path.suffix.lower() not in PLAYER_AUDIO_TYPES or not path.is_file():
            raise ValueError("A selected audio file is no longer available")


def prepare(
    selected: list[Item], template: Path | None, cancelled: Callable[[], bool]
) -> list[Item]:
    """Copy validated template order, then append selection order, repeats included."""
    if not selected:
        raise ValueError("No supported audio was selected")
    existing: list[Item] = []
    if template is not None:
        existing, skipped = model.playlist(template, cancelled)
        if skipped:
            raise ValueError("The template has unavailable or unsafe references; no copy was made")
    combined = [*existing, *selected]
    _checked_items(combined, cancelled)
    return combined


def _destination(path: Path) -> Path:
    if not path.suffix:
        path = path.with_suffix(".m3u8")
    if (
        path.suffix.lower() != ".m3u8"
        or not path.is_absolute()
        or len(str(path)) > model.MAX_PATH
        or path.name.startswith(".")
        or any(ord(char) < 32 for char in path.name)
        or (
            os.name == "nt"
            and (":" in path.name or path.name.endswith((".", " ")) or path.is_reserved())
        )
    ):
        raise ValueError("Choose a new local .m3u8 file")
    parent = model.local_path(str(path.parent))
    if parent is None or not parent.is_dir():
        raise ValueError("The destination folder is not an available local folder")
    return parent / path.name


def create(path: Path, items: list[Item]) -> Path:
    """Recheck local audio and exclusively create a complete new M3U8."""
    target = _destination(path)
    if not items:
        raise ValueError("No supported audio was selected")
    _checked_items(items, lambda: False)
    content = write_m3u8(items).encode("utf-8")
    if len(content) > model.MAX_PLAYLIST_BYTES:
        raise model.SelectionLimitError("Combined playlist exceeds the byte limit")

    # Write to a private same-directory temporary file, then publish without
    # replacement. Windows rename refuses an existing destination (even if it
    # appeared after the dialog); POSIX rename would overwrite, so link instead.
    # The destination never contains partially written text.
    parent_identity = target.parent.stat()
    fd, name = tempfile.mkstemp(prefix=".quill-playlist-", suffix=".tmp", dir=target.parent)
    temp = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if model.local_path(str(target.parent)) is None or not os.path.samestat(
            parent_identity, target.parent.stat()
        ):
            raise ValueError("The destination folder changed; choose it again")
        if os.name == "nt":
            temp.rename(target)
        else:
            os.link(temp, target)
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass  # only our private staging copy; never remove the destination
    return target
