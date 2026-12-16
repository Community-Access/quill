"""A saved Player queue entry and how listening updates earlier snapshots."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from quill.core.media.player_sources import valid_web_source
from quill.core.media.speed_scale import SPEED_LIMIT, SPEED_MIN

__all__ = ["UpNextEntry", "after_playback"]


@dataclass(frozen=True, slots=True)
class UpNextEntry:
    """One queued item: what plays, its title, and what it remembers.

    *path* is a file on this computer or an https address. *position_ms* is
    where a book resumes; *speed* and *effects* are this item's own, when it
    has them (player.md 7 and 8.3). *in_progress* marks a book that has
    started and stays in Up Next until it is finished (10.2).
    """

    path: str
    title: str
    position_ms: int = 0
    speed: float | None = None
    effects: str = ""
    in_progress: bool = False

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {"path": self.path, "title": self.title}
        if self.position_ms:
            data["position_ms"] = int(self.position_ms)
        if self.speed is not None:
            data["speed"] = float(self.speed)
        if self.effects:
            data["effects"] = self.effects
        if self.in_progress:
            data["in_progress"] = True
        return data

    @staticmethod
    def from_dict(data: object) -> UpNextEntry | None:
        if not isinstance(data, dict):
            return None
        path = data.get("path")
        if not isinstance(path, str) or not path.strip() or any(ord(c) < 32 for c in path):
            return None
        if "://" in path and not valid_web_source(path):
            return None
        speed_raw = data.get("speed")
        try:
            speed = float(speed_raw) if speed_raw is not None else None
            if speed is not None and not SPEED_MIN <= speed <= SPEED_LIMIT:
                speed = None
        except (TypeError, ValueError, OverflowError):
            speed = None
        try:
            position = max(0, int(data.get("position_ms", 0) or 0))
        except (TypeError, ValueError, OverflowError):
            position = 0
        title, effects = data.get("title"), data.get("effects")
        return UpNextEntry(
            path=path,
            title=title if isinstance(title, str) and title else Path(path).stem or path,
            position_ms=position,
            speed=speed,
            effects=effects if isinstance(effects, str) else "",
            in_progress=data.get("in_progress") is True,
        )


def after_playback(
    rows: tuple[UpNextEntry, ...], current: UpNextEntry | None, path: str
) -> tuple[UpNextEntry, ...]:
    """Edits may be undone, playing a song or advancing a book cannot."""
    for i, item in enumerate(rows):
        if item.path == path:
            if current is None:
                return rows[:i] + rows[i + 1 :]
            updated = replace(item, in_progress=True, position_ms=current.position_ms)
            return rows[:i] + (updated,) + rows[i + 1 :]
    return rows
