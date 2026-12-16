"""Playlist files for QUILL Player: read and write M3U, M3U8, PLS and XSPF.

Radio reads M3U, PLS and XSPF into entries. Player keeps local files and
HTTPS addresses. CUE sheets use the existing chapter marker reader and
stay inside the sheet's folder.

A relative path is read against the playlist's own folder, which is how every
other player writes them. Lines that are neither a file nor an https address
are skipped and counted, so the Player can say how many it left out.

Saving defaults to extended M3U8 (UTF-8), with XSPF, M3U and PLS as other choices. An XSPF's
local files are ``file://`` addresses, so reading one back keeps them: the
locations come from Quill Radio's own XSPF reader
(:func:`quill.core.radio.xspf.parse_xspf_entries`), and only the turning of a
``file://`` address back into a path is done here.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from quill.core.media.playable_formats import PLAYABLE_SUFFIXES, PLAYLIST_WILDCARD
from quill.core.media.player_playlist import Item, item_path, track_item
from quill.core.media.player_sound import ListeningChoices, SoundChoice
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

OPEN_WILDCARD = PLAYLIST_WILDCARD + "|All files (*.*)|*.*"
SAVE_TYPES = (".m3u8", ".xspf", ".m3u", ".pls")
SAVE_WILDCARD = "|".join(f"{s[1:].upper()} playlist (*{s})|*{s}" for s in SAVE_TYPES)


@dataclass(slots=True)
class PlaylistRead:
    """What a playlist file gave: the items, and how many lines were left out."""

    items: list[Item] = field(default_factory=list)
    skipped: int = 0
    sound: SoundChoice = SoundChoice()
    ignored_effects: bool = False
    chapters: dict[str, list[tuple[int, str]]] = field(default_factory=dict)


def _address_item(url: str, title: str = "") -> Item:
    name = title or url.rstrip("/").rsplit("/", 1)[-1] or url
    return (name, ("load", url))


def _playlist_entry(folder: Path, location: str, title: str) -> Item | None:
    from urllib.parse import urlsplit
    from urllib.request import url2pathname

    location = location.strip()
    if valid_web_source(location):
        return _address_item(location, title)
    if not location or any(ord(c) < 32 for c in location):
        return None
    try:
        if location.lower().startswith("file:"):
            parts = urlsplit(location)
            if parts.netloc not in ("", "localhost"):
                return None
            location = url2pathname(parts.path)
        elif "://" in location:
            return None
        if location.startswith(("\\\\", "//")):
            return None
        path = Path(location)
        if not path.is_absolute():
            path = folder / path
        if path.suffix.lower() in PLAYABLE_SUFFIXES and path.is_file():
            item = track_item(path)
            return title or item[0], item[1]
    except (ValueError, OSError):
        pass
    return None


def _cue(text: str, folder: Path) -> PlaylistRead:
    """Each FILE is played once. Its INDEX entries are chapter positions."""
    import re

    from quill.core.media.daisy import resolve_within
    from quill.core.speech.chapter_io import parse_cue_pairs

    result = PlaylistRead()
    pieces = re.split(r"(?im)^\s*FILE\s+", text)
    for piece in pieces[1:]:
        lines = piece.splitlines()
        if not lines:
            continue
        words = lines[0].rsplit(maxsplit=1)
        if not words:
            result.skipped += 1
            continue
        name = words[0].strip('"')
        audio = resolve_within(folder, name)
        if audio is None or audio.suffix.lower() not in PLAYABLE_SUFFIXES or not audio.is_file():
            result.skipped += 1
            continue
        pairs = parse_cue_pairs(lines[1:])
        if not pairs:
            result.skipped += 1
            continue
        result.items.append(track_item(audio))
        result.chapters[str(audio)] = [(ms, title) for ms, title in pairs if ms >= 0]
    return result


def read_playlist_text(text: str, path: Path) -> PlaylistRead:
    """Keep local tracks and HTTPS entries using the family's existing readers."""
    from quill.core.radio.playlist_formats import classify_m3u, pls_entries
    from quill.core.radio.playlist_import import m3u_entries
    from quill.core.radio.xspf import parse_xspf_entries

    suffix = path.suffix.lower()
    if suffix == ".cue":
        return _cue(text.lstrip("\ufeff"), path.parent)
    if suffix == ".xspf":
        pairs = [(entry.title, entry.location) for entry in parse_xspf_entries(text)]
    elif suffix == ".pls":
        pairs = pls_entries(text)
    elif classify_m3u(text) == "hls":
        # Do not turn fragments of one continuous stream into individual tracks.
        return PlaylistRead(items=[track_item(path)]) if path.is_file() else PlaylistRead(skipped=1)
    else:
        pairs = m3u_entries(text)
    result = PlaylistRead()
    paths: list[str] = []
    for title, location in pairs:
        item = _playlist_entry(path.parent, location, title)
        paths.append(item_path(item) if item else "")
        if item is None:
            result.skipped += 1
        else:
            result.items.append(item)
    if suffix in (".m3u", ".m3u8"):
        from quill.core.media.playlist_effects import read_header

        try:
            result.sound = read_header(text, paths)
        except ValueError:
            result.ignored_effects = True
    return result


def write_m3u8(
    items: list[Item], *, choice: SoundChoice | None = None, state: ListeningChoices | None = None
) -> str:
    """The Playlist as extended M3U8 text, one ``#EXTINF`` and one line per item."""
    from quill.core.media.playlist_effects import header

    lines = ["#EXTM3U"]
    paths = []
    for title, _payload in items:
        target = item_path((title, _payload))
        if not target or len(target.splitlines()) != 1 or target.endswith(("\r", "\n")):
            continue
        paths.append(target)
        clean = " ".join(title.split())
        lines.append(f"#EXTINF:-1,{clean}")
        lines.append(target)
    if extra := header(paths, choice or SoundChoice(), state):
        lines.insert(1, extra)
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


def write_pls(items: list[Item]) -> str:
    """PLS version 2. Do not let embedded line breaks create extra records."""
    rows = ["[playlist]"]
    number = 0
    for title, payload in items:
        location = item_path((title, payload))
        if not location or "\n" in location or "\r" in location:
            continue
        number += 1
        rows += [
            f"File{number}={location}",
            f"Title{number}={' '.join(title.split())}",
            f"Length{number}=-1",
        ]
    return "\n".join([*rows, f"NumberOfEntries={number}", "Version=2", ""])


def playlist_file_text(
    items: list[Item],
    path: Path,
    *,
    selected: int = 0,
    choice: SoundChoice | None = None,
    state: ListeningChoices | None = None,
) -> tuple[Path, str]:
    """An explicit playlist suffix wins. Otherwise use the file picker's choice."""
    if path.suffix.lower() not in SAVE_TYPES:
        path = path.with_suffix(
            SAVE_TYPES[selected] if 0 <= selected < len(SAVE_TYPES) else ".m3u8"
        )
    writers = {".xspf": write_xspf, ".pls": write_pls}
    if writer := writers.get(path.suffix.lower()):
        return path, writer(items)
    return path, write_m3u8(items, choice=choice, state=state)
