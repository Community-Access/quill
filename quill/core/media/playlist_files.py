"""Playlist files for QUILL Player: read M3U, M3U8, PLS and XSPF; write M3U8.

QUILL Player's playlist keeps local audio references and HTTPS addresses.
The local parser retains supported references even when the underlying file is
missing. That lets a listener relocate them without losing order or duplicates.
Relative paths are interpreted against the playlist folder. XSPF uses the same
defused XML parser used by Radio, and imported paths are not probed here.

Saving writes extended M3U8 (UTF-8), which every player reads.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote, urlsplit

from quill.core.media.player_playlist import Item, item_path, track_item
from quill.core.media.player_relocation import PLAYABLE, parse_local_reference

__all__ = ["OPEN_WILDCARD", "SAVE_WILDCARD", "PlaylistRead", "read_playlist_text", "write_m3u8"]

OPEN_WILDCARD = (
    "Playlists (*.m3u;*.m3u8;*.pls;*.xspf)|*.m3u;*.m3u8;*.pls;*.xspf|All files (*.*)|*.*"
)
SAVE_WILDCARD = "M3U8 playlist (*.m3u8)|*.m3u8"


@dataclass(slots=True)
class PlaylistRead:
    """What a playlist file gave: the items, and how many lines were left out."""

    items: list[Item] = field(default_factory=list)
    skipped: int = 0


def _address_item(url: str, title: str = "") -> Item:
    name = title or url.rstrip("/").rsplit("/", 1)[-1] or url
    return (name, ("load", url))


def _reference(result: PlaylistRead, raw: str, title: str, folder: Path) -> None:
    line = raw.strip()
    if not line:
        result.skipped += 1
        return
    if line.lower().startswith("https://"):
        result.items.append(_address_item(line, title))
        return
    if line.lower().startswith("file:"):
        try:
            uri = urlsplit(line)
            line = unquote(uri.path)
            if uri.netloc and uri.netloc.lower() != "localhost":
                line = f"//{uri.netloc}{line}"
            elif re.match(r"^/[A-Za-z]:/", line):
                line = line[1:]
        except ValueError:
            result.skipped += 1
            return
    if "://" in line or "\x00" in line:
        result.skipped += 1
        return
    path = parse_local_reference(line, folder)
    if Path(path).suffix.lower() not in PLAYABLE:
        result.skipped += 1
        return
    item = track_item(path)
    name = PureWindowsPath(path).stem if "\\" in path else item[0]
    result.items.append((title or name, item[1]))


def _xspf_location(raw: str, folder: Path) -> str:
    """An XSPF ``location`` is a URI, so ``My%20Song.mp3`` names ``My Song.mp3``.

    Web and ``file:`` addresses are left for :func:`_reference`. Some players
    write plain file names, so a file really called ``50%20off.mp3`` still wins.
    """
    line = raw.strip()
    if "%" not in line or "://" in line or line.lower().startswith("file:"):
        return line
    try:
        if Path(parse_local_reference(line, folder)).is_file():
            return line
    except (OSError, ValueError):
        pass
    return unquote(line)


def _m3u(text: str, folder: Path) -> PlaylistRead:
    result = PlaylistRead()
    title = ""
    for raw in text.splitlines():
        line = raw.strip().lstrip("﻿")
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            title = line.partition(",")[2].strip()
            continue
        if line.startswith("#"):
            continue
        _reference(result, line, title, folder)
        title = ""
    return result


def read_playlist_text(text: str, path: Path) -> PlaylistRead:
    """Retain missing playable references, preserving source order and occurrences."""
    suffix = path.suffix.lower()
    result = PlaylistRead()
    if suffix == ".pls":
        titles = dict(re.findall(r"^\s*Title(\d+)\s*=([^\r\n]*)", text, re.I | re.M))
        for number, location in re.findall(r"^\s*File(\d+)\s*=([^\r\n]*)", text, re.I | re.M):
            _reference(result, location, titles.get(number, "").strip(), path.parent)
        return result
    if suffix == ".xspf":
        from quill.core import safe_xml

        try:
            root = safe_xml.fromstring(text)
        except (safe_xml.ParseError, safe_xml.UnsafeXMLError, ValueError):
            return PlaylistRead(skipped=1)
        for track in root.iter():
            if track.tag.rsplit("}", 1)[-1] != "track":
                continue
            fields = {child.tag.rsplit("}", 1)[-1]: child.text or "" for child in track}
            location = _xspf_location(fields.get("location", ""), path.parent)
            _reference(result, location, fields.get("title", ""), path.parent)
        return result
    return _m3u(text, path.parent)


def write_m3u8(items: list[Item]) -> str:
    """The Playlist as extended M3U8 text, one ``#EXTINF`` and one line per item."""
    lines = ["#EXTM3U"]
    for title, _payload in items:
        target = item_path((title, _payload))
        if not target:
            continue
        clean = " ".join(title.split())
        lines.append(f"#EXTINF:-1,{clean}")
        lines.append(target)
    return "\n".join(lines) + "\n"
