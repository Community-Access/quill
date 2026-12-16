"""Portable, declarative M3U effects. Scope imported folder settings to this list."""

from __future__ import annotations

import json

from quill.core.media.player_effects import Chain
from quill.core.media.player_sound import ListeningChoices, SoundChoice, folder_key

PREFIX = "#EXTQUILL:effects="
MAX_HEADER = 65_536


def header(paths: list[str], choice: SoundChoice, state: ListeningChoices | None) -> str:
    seen: set[str] = set()
    folders: list[list[object]] = []
    imported = dict(choice.imports)
    for index, path in enumerate(paths):
        key = folder_key(path)
        if not key or key in seen:
            continue
        seen.add(key)
        chain = state.folder(path).effects if state else None
        chain = chain or imported.get(key)
        if chain is not None:
            # A track number, not an absolute folder name, follows a relocated file.
            folders.append([index, chain.data()])
    if not folders and choice.effects is None:
        return ""
    content = {
        "v": 1,
        "list": choice.effects.data() if choice.effects is not None else None,
        "folders": folders,
    }
    line = PREFIX + json.dumps(content, separators=(",", ":"))
    if len(line) > MAX_HEADER:
        raise ValueError("Too many folder effects for one playlist. Split the playlist first.")
    return line


def read_header(text: str, paths: list[str]) -> SoundChoice:
    """Reject bad metadata as a unit. Keep the underlying tracks playable."""
    line = next((row for row in text.splitlines() if row.startswith(PREFIX)), "")
    if not line:
        return SoundChoice()
    if len(line) > MAX_HEADER:
        raise ValueError("The effects header is too long.")
    try:
        raw = json.loads(line[len(PREFIX) :])
    except RecursionError as exc:
        raise ValueError("Bad effects header.") from exc
    if (
        not isinstance(raw, dict)
        or type(raw.get("v")) is not int
        or raw["v"] != 1
        or not isinstance(raw.get("folders"), list)
    ):
        raise ValueError("Unknown effects header.")
    chain = Chain.read(raw["list"]) if raw.get("list") is not None else None
    folders: dict[str, Chain] = {}
    for pair in raw["folders"]:
        if (
            not isinstance(pair, list)
            or len(pair) != 2
            or type(pair[0]) is not int
            or not 0 <= pair[0] < len(paths)
        ):
            raise ValueError("Invalid folder effects.")
        preset = Chain.read(pair[1])
        if key := folder_key(paths[pair[0]]):
            folders[key] = preset
    return SoundChoice(effects=chain, imports=tuple(folders.items()))
