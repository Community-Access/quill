"""A folder of audio files read as one book (Media Player, Open Folder as Book)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.media.playable_formats import AUDIO, scan_folder

AUDIO_SUFFIXES = frozenset(AUDIO)


def folder_tracks(folder: Path) -> list[Path]:
    """The same files and reading order as Player's Add Folder."""
    return scan_folder(folder).files


def track_nodes(files: list[Path]) -> list[tuple[str, tuple[str, object], int]]:
    """Tree nodes that load each file in turn, so the end of one plays the next."""
    return [(p.stem, ("track", (str(p), 0)), 1) for p in files]


def open_folder_book(host: Any, folder: Path) -> bool:
    """Load the folder's first file, then queue every file so one ends into the next.

    *host* is the Media Player window. ``False`` when the folder holds no audio.
    """
    audio = folder_tracks(folder)
    if not audio:
        return False
    host._load_book(audio[0])
    if len(audio) > 1 and host._book_path == audio[0]:  # a book of tracks
        host._chapter_nodes = track_nodes(audio)
        host._set_playlist_from_nodes()
        host._playlist_index = 0
        host._refresh_chapters()
    return True
