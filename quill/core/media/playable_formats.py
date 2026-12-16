"""One Player format list for open, folders, clipboard and Explorer integration.

The Player PRD records the checks against our pinned libmpv-2.dll. The list is
about extensions offered by Player. A container alone cannot guarantee that a
given file has an audio track, is readable or uses an available codec.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from quill.core.radio.natural_order import natural_key

AUDIO = (
    ".mp3",
    ".mp2",
    ".aac",
    ".m4a",
    ".m4b",
    ".ogg",
    ".oga",
    ".opus",
    ".flac",
    ".wav",
    ".wma",
    ".aiff",
    ".aif",
    ".ape",
    ".wv",
    ".mka",
    ".ac3",
    ".eac3",
    ".dts",
    ".amr",
    ".au",
    ".caf",
    ".mpc",
    ".tta",
    ".spx",
)
VIDEO = (
    ".mp4",
    ".m4v",
    ".mkv",
    ".webm",
    ".avi",
    ".mov",
    ".wmv",
    ".flv",
    ".mpg",
    ".mpeg",
    ".ts",
    ".3gp",
)
PLAYLISTS = (".m3u", ".m3u8", ".pls", ".xspf", ".cue")
PLAYABLE_SUFFIXES = frozenset((*AUDIO, *VIDEO))


def _mask(suffixes: tuple[str, ...]) -> str:
    return ";".join(f"*{s}" for s in suffixes)


PLAYLIST_WILDCARD = f"Playlists and CUE sheets ({_mask(PLAYLISTS)})|{_mask(PLAYLISTS)}"
OPEN_WILDCARD = (
    f"All playable files|{_mask(AUDIO + VIDEO + PLAYLISTS)}"
    f"|Audio and audiobook files|{_mask(AUDIO)}"
    f"|Video soundtracks|{_mask(VIDEO)}"
    f"|{PLAYLIST_WILDCARD}|Cast subscription lists (*.opml)|*.opml|All files (*.*)|*.*"
)


def unavailable_message(name: str, *, native: bool) -> str:
    if native:
        return f"Could not open {name}."
    suffix = Path(name).suffix.lstrip(".").upper()
    kind = f"{suffix} playback" if suffix else "Playback"
    return (
        f"Could not open {name}. {kind} may be unavailable with wx.media on this computer. "
        "Try the libmpv playback engine."
    )


@dataclass(frozen=True, slots=True)
class FolderScan:
    files: list[Path]
    skipped: list[str]

    def summary(self) -> str:
        if not self.skipped:
            return ""
        return " Skipped " + ", ".join(self.skipped) + "."


def scan_folder(folder: Path, *, recursive: bool = False) -> FolderScan:
    """Use natural order across subfolders, without following junctions or links."""
    files: list[Path] = []
    skipped: list[str] = []
    pending = [folder]
    while pending:
        current = pending.pop()
        try:
            children = sorted(current.iterdir(), key=lambda child: natural_key(child.name))
        except OSError:
            skipped.append(current.name)
            continue
        for child in children:
            try:
                if child.is_symlink() or child.is_junction():
                    skipped.append(str(child.relative_to(folder)))
                elif child.is_dir():
                    if recursive:
                        pending.append(child)
                elif child.suffix.lower() in PLAYABLE_SUFFIXES and child.is_file():
                    files.append(child)
                else:
                    skipped.append(str(child.relative_to(folder)))
            except OSError:
                skipped.append(str(child.relative_to(folder)))
    files.sort(key=lambda p: natural_key(str(p.relative_to(folder))))
    return FolderScan(files, sorted(skipped, key=natural_key))
