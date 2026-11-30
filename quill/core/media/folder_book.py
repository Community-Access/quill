"""A folder of audio files read as one book (Media Player, Open Folder as Book)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.radio.natural_order import natural_key

AUDIO_SUFFIXES = frozenset({".mp3", ".m4a", ".m4b", ".flac"})


def folder_tracks(folder: Path) -> list[Path]:
    """The folder's audio files in the order a person reads them (2 before 10)."""
    files = (p for p in folder.iterdir() if p.suffix.lower() in AUDIO_SUFFIXES)
    return sorted(files, key=lambda p: natural_key(p.name))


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
