"""Player listening choices. Keep explicit item, playlist, folder and default scopes."""

from __future__ import annotations

import hashlib
import math
import os
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from quill.core.media.player_effects import Chain
from quill.core.media.speed_scale import SPEED_LIMIT, SPEED_MIN, clamp_speed


def _key(path: str) -> str:
    if not path:
        return ""
    if "://" not in path:
        path = os.path.normcase(os.path.abspath(path))
    # A stream can have a sensitive address. Settings never need the address back.
    return hashlib.sha256(path.encode("utf-8", errors="surrogatepass")).hexdigest()


def folder_key(path: str) -> str:
    return _key(str(Path(path).parent)) if path and "://" not in path else ""


def supported_speed(engine: Any, fastest: float) -> float:
    """Respect the actual engine when it reports a lower top speed."""
    ceiling = getattr(engine, "max_speed", None)
    if ceiling is None:
        return fastest
    try:
        limit = float(ceiling() if callable(ceiling) else ceiling)
    except (TypeError, ValueError, OverflowError, RuntimeError):
        return fastest
    return min(fastest, limit) if math.isfinite(limit) and limit >= 1 else fastest


def pitch_filter(semitones: int) -> str:
    if not -12 <= semitones <= 12:
        raise ValueError("Pitch must be within one octave.")
    if not semitones:
        return ""
    # FFmpeg's rubberband filter accepts a frequency ratio. Tempo stays at 1.
    return f"lavfi=[rubberband=pitch={2 ** (semitones / 12):.8f}]"


@dataclass(frozen=True, slots=True)
class SoundChoice:
    speed: float | None = None
    volume: int | None = None
    ignore_legacy_volume: bool = False
    effects: Chain | None = None
    imports: tuple[tuple[str, Chain], ...] = ()

    def data(self) -> dict[str, object]:
        out: dict[str, object] = {}
        if self.speed is not None:
            out["speed"] = self.speed
        if self.volume is not None:
            out["volume"] = self.volume
        if self.ignore_legacy_volume:
            out["ignore_legacy_volume"] = True
        if self.effects is not None:
            out["effects"] = self.effects.data()
        if self.imports:
            out["imported_folders"] = {k: v.data() for k, v in self.imports}
        return out

    @classmethod
    def read(cls, data: object) -> SoundChoice:
        if not isinstance(data, dict):
            return cls()
        speed = data.get("speed")
        if (
            not isinstance(speed, (int, float))
            or isinstance(speed, bool)
            or not SPEED_MIN <= speed <= SPEED_LIMIT
        ):
            speed = None
        volume = data.get("volume")
        if type(volume) is not int or not 0 <= volume <= 100:
            volume = None
        raw = data.get("imported_folders")
        imports = (
            tuple(
                (k, chain)
                for k, v in raw.items()
                if isinstance(k, str) and len(k) == 64 and (chain := Chain.optional(v)) is not None
            )
            if isinstance(raw, dict)
            else ()
        )
        return cls(
            speed,
            volume,
            data.get("ignore_legacy_volume") is True,
            Chain.optional(data.get("effects")),
            imports,
        )


@dataclass(frozen=True, slots=True)
class AppliedSound:
    speed: float | None = None
    source: str = ""
    volume: int | None = None

    effects: Chain | None = None
    effect_source: str = ""

    def status(self) -> str:
        words = []
        if self.speed is not None:
            words.append(f"{self.speed:g}x ({self.source})")
        if self.volume is not None:
            words.append(f"volume {self.volume}")
        if self.effects is not None:
            words.append(f"Effects {self.effects.describe()} ({self.effect_source})")
        return ", ".join(words)


class ListeningChoices:
    """Serialised inside the Player library. Playlists own their own choice."""

    def __init__(self, data: object = None) -> None:
        raw = data if isinstance(data, dict) else {}
        self.items = self._mapping(raw.get("items"))
        self.folders = self._mapping(raw.get("folders"))
        self.default = SoundChoice.read(raw.get("default"))
        self.tracks: dict[str, str] = {}
        tracks = raw.get("tracks")
        if isinstance(tracks, dict):
            for key, token in tracks.items():
                if all(
                    isinstance(part, str) and re.fullmatch("[0-9a-f]{64}", part)
                    for part in (key, token)
                ):
                    self.tracks[key] = token
        self.presets: dict[str, Chain] = {}
        presets = raw.get("presets")
        if isinstance(presets, list):
            for entry in presets:
                if (chain := Chain.optional(entry)) and chain.name:
                    self.presets[chain.name] = chain

    @staticmethod
    def _mapping(raw: object) -> dict[str, SoundChoice]:
        if not isinstance(raw, dict):
            return {}
        return {
            key: SoundChoice.read(val)
            for key, val in raw.items()
            if isinstance(key, str) and len(key) == 64
        }

    def data(self) -> dict[str, object]:
        return {
            "items": {key: row.data() for key, row in self.items.items()},
            "folders": {key: row.data() for key, row in self.folders.items()},
            "default": self.default.data(),
            "tracks": dict(self.tracks),
            "presets": [p.data() for p in self.presets.values()],
        }

    def track_for(self, path: str) -> str:
        return self.tracks.get(_key(path), "") if path and "://" not in path else ""

    def set_track(self, path: str, token: str) -> None:
        if not path or "://" in path:
            raise ValueError("Select a local file before choosing an audio track.")
        key = _key(path)
        if token == "":
            self.tracks.pop(key, None)
        elif re.fullmatch("[0-9a-f]{64}", token):
            self.tracks[key] = token
        else:
            raise ValueError("Invalid audio track choice.")

    def item(self, path: str) -> SoundChoice:
        return self.items.get(_key(path), SoundChoice())

    def folder(self, path: str) -> SoundChoice:
        return self.folders.get(folder_key(path), SoundChoice())

    def put(self, path: str, scope: str, choice: SoundChoice) -> None:
        if scope == "everything":
            self.default = choice
            return
        if scope not in ("item", "folder"):
            raise ValueError("Choose an item, a folder or everything.")
        store, key = (
            (self.items, _key(path)) if scope == "item" else (self.folders, folder_key(path))
        )
        if not key:
            raise ValueError("Choose a local file for a folder setting.")
        if choice == SoundChoice():
            store.pop(key, None)
        else:
            store[key] = choice

    def set_volume(self, path: str, volume: int | None) -> None:
        self.put(
            path,
            "item",
            replace(
                self.item(path),
                volume=None if volume is None else max(0, min(100, volume)),
                ignore_legacy_volume=volume is None,
            ),
        )

    def resolve(
        self, path: str, playlist: SoundChoice | None = None, *, legacy: int = -1
    ) -> AppliedSound:
        item = self.item(path)
        volume = item.volume
        if volume is None and not item.ignore_legacy_volume and 0 <= legacy <= 100:
            volume = legacy
        folder = self.folder(path)
        if playlist and playlist.imports and folder.effects is None:
            folder = replace(folder, effects=dict(playlist.imports).get(folder_key(path)))
        speed: float | None = None
        effects: Chain | None = None
        source = effect_source = ""
        for scope, row in (
            ("item", item),
            ("playlist", playlist),
            ("folder", folder),
            ("everything", self.default),
        ):
            if row is None:
                continue
            if speed is None and row.speed is not None:
                speed, source = clamp_speed(row.speed), scope
            if effects is None and row.effects is not None:
                effects, effect_source = row.effects, scope
        return AppliedSound(speed, source, volume, effects, effect_source)
