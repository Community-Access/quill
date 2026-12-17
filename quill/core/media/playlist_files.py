"""Playlist files for QUILL Player: read M3U, M3U8, PLS and XSPF; write M3U8.

QUILL Player's Playlist holds files on this computer and https addresses
(:mod:`quill.core.media.player_playlist`). Quill Radio's parsers
(:mod:`quill.core.radio.playlist_formats`) read PLS and XSPF safely, but they
are written for stations and skip local files on purpose, so a music playlist
read through them alone would come back empty. This reads the local lines of
an M3U itself and hands PLS and XSPF to Radio's parsers for their addresses,
rather than writing a second XML reader.

A relative path is read against the playlist's own folder, which is how every
other player writes them. Lines that are neither a file nor an https address
are skipped and counted, so the Player can say how many it left out.

Saving writes extended M3U8 (UTF-8), which every player reads.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from quill.core.media.player_playlist import Item, item_path, track_item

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
        if line.lower().startswith("https://"):
            result.items.append(_address_item(line, title))
        elif "://" in line:
            result.skipped += 1
        else:
            path = Path(line)
            if not path.is_absolute():
                path = folder / path
            if path.is_file():
                item = track_item(path)
                result.items.append((title or item[0], item[1]))
            else:
                result.skipped += 1
        title = ""
    return result


def read_playlist_text(text: str, path: Path) -> PlaylistRead:
    """The items in a playlist file's *text*; *path* names it and its folder."""
    suffix = path.suffix.lower()
    if suffix in (".pls", ".xspf"):
        from quill.core.radio.playlist_formats import PlaylistFormatError, parse_playlist

        try:
            stations = parse_playlist(text, url=path.name)
        except PlaylistFormatError:
            return PlaylistRead(skipped=1)
        read = PlaylistRead()
        for station in stations:
            url = str(getattr(station, "stream_url", "") or "")
            if url.lower().startswith("https://"):
                read.items.append(_address_item(url, str(getattr(station, "name", "") or "")))
            else:
                read.skipped += 1
        return read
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
