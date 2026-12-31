"""Validated Explorer selection batches. No shell, network fetch, or source mutation."""

from __future__ import annotations

import json
import os
import re
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from quill.core.error_codes import CodedError
from quill.core.media.player_playlist import Item, track_item
from quill.core.radio.natural_order import natural_key
from quill.core.safe_xml import ParseError, UnsafeXMLError, fromstring
from quill.core.windows_media import PLAYER_AUDIO_TYPES, PLAYER_PLAYLIST_TYPES

ACTIONS = ("play", "next", "queue", "play-tree", "queue-tree", "playlist")
FLAG = "--player-explorer"
IPC_ACTION = "player-explorer-batch"
MAX_TARGETS = 128
MAX_PATH = 4096
MAX_ROWS = 2000
MAX_SCAN = 12000
MAX_PLAYLIST_BYTES = 1_000_000
MAX_DEPTH = 12


class SelectionLimitError(CodedError, ValueError):
    """The bounded selection exceeded a known local limit."""

    code = "QUILL-PLAYER-EXPLORER-LIMIT"
    user_hint = "Choose fewer files, smaller folders, or a shorter playlist and try again."


@dataclass(frozen=True, slots=True)
class Request:
    action: str
    targets: tuple[str, ...]


def parse_args(args: list[str]) -> Request | None:
    if not args or args[0] != FLAG:
        return None
    if (
        len(args) < 4
        or args[1] not in ACTIONS
        or args[2] != "--"
        or not 0 < len(args[3:]) <= MAX_TARGETS
        or any(not raw or len(raw) > MAX_PATH or "\x00" in raw for raw in args[3:])
    ):
        raise ValueError("Invalid Explorer request")
    return Request(args[1], tuple(args[3:]))


def encode(request: Request) -> Path:
    return Path(json.dumps([request.action, *request.targets], ensure_ascii=False).encode().hex())


def decode(path: Path) -> Request:
    if len(str(path)) > MAX_TARGETS * MAX_PATH * 8:
        raise ValueError("Explorer request is too large")
    raw = json.loads(bytes.fromhex(path.name).decode())
    if not isinstance(raw, list) or not all(isinstance(x, str) for x in raw):
        raise ValueError("Invalid Explorer request")
    request = parse_args([FLAG, raw[0], "--", *raw[1:]]) if raw else None
    if request is None:
        raise ValueError("Invalid Explorer request")
    return request


def local_path(raw: str) -> Path | None:
    """Reject network, alternate streams, device names and reparse traversal before use."""
    if (
        not raw
        or len(raw) > MAX_PATH
        or raw.startswith(("//", "\\\\"))
        or "://" in raw
        or "\x00" in raw
    ):
        return None
    path = Path(raw)
    if not path.is_absolute() or ".." in path.parts:
        return None
    if os.name == "nt":
        import ctypes

        if len(path.drive) != 2 or path.drive[1] != ":":
            return None
        if ctypes.windll.kernel32.GetDriveTypeW(str(path.anchor)) not in (2, 3, 5):
            return None
        if any(
            ":" in component or component.endswith((".", " ")) or Path(component).is_reserved()
            for component in path.parts[1:]
        ):
            return None
    try:
        for component in reversed((path, *path.parents)):
            info = component.lstat()
            attrs = getattr(info, "st_file_attributes", 0)
            if stat.S_ISLNK(info.st_mode) or attrs & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
                return None
        attrs = getattr(info, "st_file_attributes", 0)
        if path.name.startswith(".") or attrs & 0x6:  # hidden/system
            return None
    except OSError:
        return None
    return path


@dataclass(slots=True)
class Group:
    folder: Path
    audio: list[Item] = field(default_factory=list)
    playlists: list[Path] = field(default_factory=list)
    skipped: int = 0
    scanned: int = 0


@dataclass(slots=True)
class Plan:
    # Caller preserves requested item order and explicit folder choices.
    selections: list[Item | Path | Group] = field(default_factory=list)
    skipped: int = 0


def inspect_folder(
    path: Path, *, recursive: bool, cancelled: Any, scan_budget: int = MAX_SCAN
) -> Group:
    result = Group(path)
    visited = 0
    pending = [(path, 0)]
    while pending:
        if cancelled():
            raise InterruptedError
        directory, depth = pending.pop()
        safe = local_path(str(directory))
        if safe is None:
            result.skipped += 1
            continue
        try:
            with os.scandir(safe) as stream:
                children = []
                for entry in stream:
                    visited += 1
                    if visited > scan_budget:
                        raise SelectionLimitError("Folder exceeds the scan limit")
                    if cancelled():
                        raise InterruptedError
                    children.append(Path(entry.path))
        except OSError as exc:
            if isinstance(exc, InterruptedError):
                raise
            result.skipped += 1
            continue

        def key(p: Path) -> tuple:
            return natural_key(p.name), p.name.casefold(), p.name

        for child in sorted(children, key=key):
            if cancelled():
                raise InterruptedError
            safe = local_path(str(child))
            if safe is None:
                result.skipped += 1
            elif safe.is_dir():
                if recursive and depth < MAX_DEPTH:
                    pending.append((safe, depth + 1))
                elif recursive:
                    result.skipped += 1
            elif safe.is_file() and safe.suffix.lower() in PLAYER_AUDIO_TYPES:
                result.audio.append(track_item(safe))
            elif safe.is_file() and safe.suffix.lower() in PLAYER_PLAYLIST_TYPES:
                result.playlists.append(safe)
            else:
                result.skipped += 1
            if len(result.audio) + len(result.playlists) > MAX_ROWS:
                raise SelectionLimitError("Folder exceeds the item limit")

    def item_key(item: Item) -> tuple:
        from quill.core.media.player_playlist import item_path

        name = str(Path(item_path(item)).relative_to(path))
        return natural_key(name), name.casefold(), name

    result.scanned = visited
    result.audio.sort(key=item_key)
    result.playlists.sort(key=lambda p: (natural_key(str(p.relative_to(path))), str(p)))
    return result


def inspect(request: Request, cancelled: Any) -> Plan:
    result = Plan()
    visited = 0
    count = 0
    for raw in request.targets:
        if cancelled():
            raise InterruptedError
        path = local_path(raw)
        if path is None:
            result.skipped += 1
        elif path.is_dir():
            group = inspect_folder(
                path,
                recursive=request.action.endswith("-tree"),
                cancelled=cancelled,
                scan_budget=MAX_SCAN - visited,
            )
            visited += group.scanned
            count += len(group.audio) + len(group.playlists)
            result.selections.append(group)
        elif path.is_file() and path.suffix.lower() in PLAYER_AUDIO_TYPES:
            result.selections.append(track_item(path))
            count += 1
        elif path.is_file() and path.suffix.lower() in PLAYER_PLAYLIST_TYPES:
            result.selections.append(path)
            count += 1
        else:
            result.skipped += 1
        if count > MAX_ROWS:
            raise SelectionLimitError("Selection exceeds the item limit")
    return result


def _references(text: str, suffix: str) -> list[tuple[str, str]]:
    """Read local references without an existence/network probe or deduplicating."""
    if suffix in (".m3u", ".m3u8"):
        result = []
        title = ""
        for raw in text.splitlines():
            line = raw.strip().lstrip("\ufeff")
            if line.startswith("#EXTINF:"):
                title = line.partition(",")[2].strip()
            elif line and not line.startswith("#"):
                result.append((line, title))
                title = ""
        return result
    if suffix == ".pls":
        files: dict[int, str] = {}
        titles: dict[int, str] = {}
        for raw in text.splitlines():
            match = re.fullmatch(r"(File|Title)(\d+)\s*=\s*(.*)", raw.strip(), re.I)
            if match:
                kind, number, value = match.groups()
                (files if kind.lower() == "file" else titles)[int(number)] = value
        return [(files[index], titles.get(index, "")) for index in sorted(files)]
    if suffix == ".xspf":
        root = fromstring(text)
        result = []
        for track in root.findall(".//{http://xspf.org/ns/0/}track"):
            locations = track.findall("{http://xspf.org/ns/0/}location")
            title = track.findtext("{http://xspf.org/ns/0/}title", "")
            if locations:
                result.append((locations[0].text or "", title))
        return result
    return []


def playlist(path: Path, cancelled: Any) -> tuple[list[Item], int]:
    safe = local_path(str(path))
    if safe is None or safe.suffix.lower() not in PLAYER_PLAYLIST_TYPES:
        return [], 1
    try:
        with safe.open("rb") as source:
            data = source.read(MAX_PLAYLIST_BYTES + 1)
        if len(data) > MAX_PLAYLIST_BYTES:
            return [], 1
        text = data.decode("utf-8-sig", errors="strict")
        references = _references(text, safe.suffix.lower())
    except (OSError, UnicodeError, ValueError, ParseError, UnsafeXMLError):
        return [], 1
    items, skipped = [], 0
    if len(references) > MAX_ROWS:
        raise SelectionLimitError("Playlist exceeds the item limit")
    for raw, title in references:
        if cancelled():
            raise InterruptedError
        if safe.suffix.lower() == ".xspf":
            # XSPF permits local file URIs and relative URI syntax. No host or scheme.
            parts = urlsplit(raw)
            if (
                parts.scheme == "file"
                and not parts.netloc
                and not parts.query
                and not parts.fragment
            ):
                raw = unquote(parts.path)
                if os.name == "nt" and re.match(r"^/[A-Za-z]:/", raw):
                    raw = raw[1:]
            elif parts.scheme or parts.netloc or parts.query or parts.fragment:
                skipped += 1
                continue
            else:
                raw = unquote(parts.path)
        if not raw or "://" in raw or raw.startswith(("//", "\\\\")):
            skipped += 1
            continue
        target = Path(raw)
        if not target.is_absolute():
            # Leading parent references are common in playlists. Move up only
            # from the already verified playlist parent; reject embedded parent
            # components that could otherwise normalize through a link.
            parent = safe.parent
            components = list(target.parts)
            while components and components[0] == "..":
                parent = parent.parent
                components.pop(0)
            target = parent.joinpath(*components)
        # Reject nested playlists, unsupported audio and every remote or unsafe local path.
        verified_target = local_path(str(target))
        if (
            verified_target is None
            or verified_target.suffix.lower() not in PLAYER_AUDIO_TYPES
            or not verified_target.is_file()
        ):
            skipped += 1
            continue
        item = track_item(verified_target)
        items.append((title or item[0], item[1]))
    return items, skipped
