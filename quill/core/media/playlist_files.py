"""Playlist files for QUILL Player: read M3U, M3U8, PLS and XSPF; write M3U8 and XSPF.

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

Saving writes extended M3U8 (UTF-8), which every player reads, or XSPF when
the name asked for one (Save Up Next as Playlist, player.md 10.7). An XSPF's
local files are ``file://`` addresses, so reading one back keeps them: the
locations come from Quill Radio's own XSPF reader
(:func:`quill.core.radio.xspf.parse_xspf_entries`), and only the turning of a
``file://`` address back into a path is done here.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from quill.core.media.player_playlist import Item, item_path, track_item
from quill.core.media.player_sources import valid_web_source

__all__ = [
    "OPEN_WILDCARD",
    "SAVE_WILDCARD",
    "PlaylistRead",
    "playlist_file_text",
    "read_playlist_text",
    "write_m3u8",
    "write_xspf",
]

OPEN_WILDCARD = (
    "Playlists (*.m3u;*.m3u8;*.pls;*.xspf)|*.m3u;*.m3u8;*.pls;*.xspf|All files (*.*)|*.*"
)
SAVE_WILDCARD = "M3U8 playlist (*.m3u8)|*.m3u8|XSPF playlist (*.xspf)|*.xspf"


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
        if valid_web_source(line):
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


def _xspf(text: str, folder: Path) -> PlaylistRead:
    from urllib.parse import urlsplit
    from urllib.request import url2pathname

    from quill.core.radio.xspf import parse_xspf_entries

    read = PlaylistRead()
    for entry in parse_xspf_entries(text):
        location = entry.location.strip()
        if valid_web_source(location):
            read.items.append(_address_item(location, entry.title))
            continue
        if location.lower().startswith("file:"):
            path = Path(url2pathname(urlsplit(location).path))
        elif "://" in location or not location:
            read.skipped += 1
            continue
        else:
            path = Path(location) if Path(location).is_absolute() else folder / location
        if path.is_file():
            item = track_item(path)
            read.items.append((entry.title or item[0], item[1]))
        else:
            read.skipped += 1
    return read


def read_playlist_text(text: str, path: Path) -> PlaylistRead:
    """The items in a playlist file's *text*; *path* names it and its folder."""
    suffix = path.suffix.lower()
    if suffix == ".xspf":
        return _xspf(text, path.parent)
    if suffix == ".pls":
        from quill.core.radio.playlist_formats import PlaylistFormatError, parse_playlist

        try:
            stations = parse_playlist(text, url=path.name)
        except PlaylistFormatError:
            return PlaylistRead(skipped=1)
        read = PlaylistRead()
        for station in stations:
            url = str(getattr(station, "stream_url", "") or "")
            if valid_web_source(url):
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


def write_xspf(items: list[Item]) -> str:
    """The items as an XSPF playlist: a ``file://`` location for a file on this
    computer, the address itself for a web address."""
    from xml.sax.saxutils import escape

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<playlist version="1" xmlns="http://xspf.org/ns/0/">',
        "  <trackList>",
    ]
    for title, payload in items:
        target = item_path((title, payload))
        if not target:
            continue
        location = target if "://" in target else Path(target).resolve().as_uri()
        clean = " ".join(title.split())
        lines.append(
            f"    <track><location>{escape(location)}</location>"
            f"<title>{escape(clean)}</title></track>"
        )
    lines += ["  </trackList>", "</playlist>"]
    return "\n".join(lines) + "\n"


def playlist_file_text(items: list[Item], path: Path) -> tuple[Path, str]:
    """The file to write for a Save as Playlist, and its text.

    XSPF when the name ends in ``.xspf``; otherwise M3U8, with the suffix put
    right, so a name typed without one still opens in every player.
    """
    if path.suffix.lower() == ".xspf":
        return path, write_xspf(items)
    if path.suffix.lower() != ".m3u8":
        path = path.with_suffix(".m3u8")
    return path, write_m3u8(items)
