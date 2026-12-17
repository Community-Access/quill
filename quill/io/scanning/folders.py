"""A folder of pictures added as one batch (QUILL Scan 1.0.0, 2026-12-09).

Copying a folder in File Explorer and pasting it into Scan, or dropping it on
the window, adds every picture and PDF in it, in the order a person reads file
names: "page 2" before "page 10". Subfolders are a question, because a folder
of folders can hold hundreds of pages nobody meant to add; the window asks
once, or uses the answer the person chose to keep (ScanOptions).
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from quill.io.scanning.inbox import accepted

__all__ = ["Expanded", "expand_folders", "folder_files", "has_pages_below", "natural_key"]

#: At most this many files are gathered from folders in one go; the document
#: limit (MAX_PAGES) still applies afterwards and says so.
MOST_FILES = 2000

_DIGITS = re.compile(r"(\d+)")


def natural_key(path: Path) -> tuple[tuple[int, int | str], ...]:
    """Sort key for file names as people read them: "page 2" before "page 10"."""
    parts: list[tuple[int, int | str]] = []
    for piece in _DIGITS.split(path.as_posix().casefold()):
        if piece.isdigit():
            parts.append((0, int(piece)))
        elif piece:
            parts.append((1, piece))
    return tuple(parts)


def _visible(name: str) -> bool:
    return not name.startswith(".") and name.casefold() not in {"thumbs.db", "desktop.ini"}


def folder_files(folder: Path, *, subfolders: bool) -> tuple[list[Path], int]:
    """The pictures and PDFs in *folder*, in reading order, and how many other files.

    With *subfolders*, folders inside it are included, each folder's files
    together and in name order. Links to folders are not followed, so a
    folder that contains itself cannot loop.
    """
    found: list[Path] = []
    other = 0
    if subfolders:
        walk: Iterable[tuple[str, list[str], list[str]]] = os.walk(folder, followlinks=False)
    else:
        try:
            names = os.listdir(folder)
        except OSError:
            return [], 0
        walk = [(str(folder), [], [n for n in names if (folder / n).is_file()])]
    for root, dirs, files in walk:
        dirs[:] = [d for d in dirs if _visible(d)]
        for name in files:
            if not _visible(name):
                continue
            path = Path(root) / name
            if accepted(path):
                found.append(path)
                if len(found) >= MOST_FILES:
                    break
            else:
                other += 1
        if len(found) >= MOST_FILES:
            break
    found.sort(key=lambda p: natural_key(p.relative_to(folder)))
    return found, other


def has_pages_below(folder: Path) -> bool:
    """Whether any folder inside *folder* holds a picture or PDF (the question's reason)."""
    try:
        children = [folder / n for n in os.listdir(folder) if _visible(n)]
    except OSError:
        return False
    for child in children:
        if child.is_dir() and not child.is_symlink():
            for _root, dirs, files in os.walk(child, followlinks=False):
                dirs[:] = [d for d in dirs if _visible(d)]
                if any(accepted(Path(name)) for name in files if _visible(name)):
                    return True
    return False


@dataclass(frozen=True, slots=True)
class Expanded:
    """What a mix of files and folders came to."""

    files: list[Path]
    #: Files that are not pictures or PDFs, skipped.
    skipped: int
    #: The folders that were opened, by name, for the sentence.
    folders: list[str]


def expand_folders(paths: Iterable[Path], subfolders: Callable[[Path], bool]) -> Expanded:
    """Files as they are, folders opened; *subfolders(folder)* is asked only if it matters,
    and at most once: its answer holds for every folder in the same paste.

    Files keep the order they came in; each folder's files follow in reading
    order. A file named twice (directly and inside a folder) is added once.
    """
    files: list[Path] = []
    skipped = 0
    folders: list[str] = []
    seen: set[Path] = set()
    decided: bool | None = None
    for path in paths:
        if path.is_dir():
            if decided is None and has_pages_below(path):
                decided = subfolders(path)
            inside, other = folder_files(path, subfolders=bool(decided))
            folders.append(path.name or str(path))
            skipped += other
            batch = inside
        elif accepted(path):
            batch = [path]
        else:
            skipped += 1
            continue
        for item in batch:
            key = item.resolve() if item.exists() else item
            if key not in seen:
                seen.add(key)
                files.append(item)
    return Expanded(files, skipped, folders)
