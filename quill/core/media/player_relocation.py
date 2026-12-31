"""Conservative, explicit relocation plans; no directory crawling or basename guessing."""

from __future__ import annotations

import os
import stat
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from quill.core.media.player_playlist import Item, item_path

PLAYABLE = frozenset({
    ".mp3",
    ".m4b",
    ".m4a",
    ".aac",
    ".ogg",
    ".oga",
    ".opus",
    ".flac",
    ".wav",
    ".wma",
    ".aiff",
    ".aif",
})
MISSING = "Missing local file"
UNAVAILABLE = "Unavailable drive or path"
READY = "Available"
OTHER = "Not a local audio file"


def _windows_path(raw: str) -> bool:
    return bool(PureWindowsPath(raw).drive) or raw.startswith(("\\\\", "//"))


def _drive_allowed(path: Path, *, explicit: bool) -> bool:
    if sys.platform == "darwin" and str(path).startswith("/Volumes/"):
        return explicit
    if sys.platform != "win32":
        return True
    import ctypes

    drive = int(ctypes.windll.kernel32.GetDriveTypeW(str(path.anchor)))
    # Never probe UNC, mapped network, or an unavailable drive. A directly
    # chosen removable destination is allowed, never a background scan.
    return drive == 3 or (explicit and drive in (2, 5))


def availability(raw: str, *, explicit: bool = False) -> str:
    """Classify without following links or interrogating an offline/network share."""
    if not raw or "://" in raw or Path(raw).suffix.lower() not in PLAYABLE:
        return OTHER
    if raw.startswith(("//", "\\\\")) or (os.name != "nt" and _windows_path(raw)):
        return UNAVAILABLE
    path = Path(raw)
    if not path.is_absolute() or not _drive_allowed(path, explicit=explicit):
        return UNAVAILABLE
    try:
        for part in reversed((path, *path.parents)):
            if part.is_symlink() or (os.name == "nt" and part.is_junction()):
                return UNAVAILABLE
        return READY if stat.S_ISREG(path.stat().st_mode) else UNAVAILABLE
    except FileNotFoundError:
        return MISSING
    except OSError:
        return UNAVAILABLE


def parse_local_reference(raw: str, folder: Path) -> str:
    """Retain absolute Windows references and relative paths without probing."""
    if _windows_path(raw):
        return raw
    path = Path(raw)
    return str(path if path.is_absolute() else folder / path)


def _relative(old: str, root: str) -> tuple[str, ...] | None:
    cls = PureWindowsPath if _windows_path(old) else Path
    try:
        old_path, root_path = cls(old), cls(root)
        if not old_path.is_absolute() or not root_path.is_absolute():
            return None
        relative = old_path.relative_to(root_path)
    except (ValueError, OSError):
        return None
    parts = relative.parts
    if not parts or any(part in ("", ".", "..") for part in parts):
        return None
    return parts


def file_stamp(raw: str) -> tuple[int, int, int, int] | None:
    if availability(raw, explicit=True) != READY:
        return None
    try:
        info = Path(raw).stat()
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    except OSError:
        return None


@dataclass(frozen=True, slots=True)
class Match:
    row: int
    old: str
    new: str = ""
    reason: str = ""
    stamp: tuple[int, int, int, int] | None = None

    @property
    def matched(self) -> bool:
        return bool(self.new) and not self.reason


def folder_plan(
    items: Sequence[Item],
    rows: Sequence[int],
    old_root: str,
    new_root: Path,
) -> tuple[Match, ...]:
    """Only direct relative-path matches under the explicit pair of folder roots."""
    result = []
    for row in sorted(set(rows)):
        old = item_path(items[row])
        relative = _relative(old, old_root)
        if relative is None:
            result.append(Match(row, old, reason="Outside the original folder root"))
            continue
        new = str(new_root.joinpath(*relative))
        stamp = file_stamp(new)
        if new == old or stamp is None:
            result.append(Match(row, old, reason="No safe, exact relative-path match"))
            continue
        result.append(Match(row, old, new, stamp=stamp))
    # Different source references cannot silently collapse into one file.
    # Identical duplicate occurrences are fine. Device/inode also recognizes
    # an alternate spelling or hardlink to the same destination.
    by_destination: dict[tuple[int, int], set[str]] = {}
    for match in result:
        if match.matched and match.stamp is not None:
            key = match.stamp[:2]
            old_key = (
                str(PureWindowsPath(match.old)).casefold()
                if _windows_path(match.old)
                else match.old
            )
            by_destination.setdefault(key, set()).add(old_key)
    return tuple(
        Match(m.row, m.old, reason="Ambiguous destination")
        if m.stamp is not None and len(by_destination.get(m.stamp[:2], ())) > 1
        else m
        for m in result
    )


def single_plan(items: Sequence[Item], row: int, destination: Path) -> Match:
    old = item_path(items[row])
    new = str(destination)
    stamp = file_stamp(new)
    if new == old or stamp is None:
        return Match(row, old, reason="No safe playable replacement")
    return Match(row, old, new, stamp=stamp)


def apply_plan(
    before: Sequence[Item],
    current: Sequence[Item],
    matches: Sequence[Match],
    *,
    playing_row: int = -1,
) -> list[Item] | None:
    """Revalidate every reviewed match; one stale candidate rejects the whole edit.

    Paths alone cannot prove old and new media identity. Do not transfer a
    playlist's saved offset; normal Player content identities will restore
    positions/bookmarks only from the actual replacement file.
    """
    if len(before) != len(current) or any(a is not b for a, b in zip(before, current, strict=True)):
        return None
    new = list(current)
    seen = set()
    for match in matches:
        if not match.matched:
            continue
        row = match.row
        if (
            row in seen
            or not 0 <= row < len(current)
            or row == playing_row
            or item_path(current[row]) != match.old
            or availability(match.old) not in (MISSING, UNAVAILABLE)
            or match.stamp is None
            or file_stamp(match.new) != match.stamp
        ):
            return None
        seen.add(row)
        new[row] = (current[row][0], ("track", (match.new, 0)))
    return new
