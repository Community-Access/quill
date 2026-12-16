"""Player's marks and a per-source index. Saved audio is independent of this list."""

from __future__ import annotations

import hashlib
import math
import os
import re
from dataclasses import dataclass, field, fields, replace
from pathlib import Path

from quill.core.audio.sections import Section
from quill.core.file_lock import guarded_write
from quill.core.media.clips import (
    MIN_CLIP_MS,
    Clip,
    ClipMarks,
    ClipRender,
    ClipStore,
    new_id,
    nudge,
)
from quill.core.media.player_chapters import time_words
from quill.core.storage import StoreUnreadableError, read_json_strict


def source_id(path: Path) -> str:
    return hashlib.sha256(os.fsencode(os.path.normcase(path.absolute()))).hexdigest()


def _title(name: str) -> str:
    value = name.strip()
    if not value or len(value) > 255 or not value.isprintable():
        raise ValueError("Use a single line of up to 255 characters for the clip name.")
    return value


@dataclass(slots=True)
class PlayerMarks:
    path: Path
    duration: int
    marks: ClipMarks = field(default_factory=ClipMarks)

    def __post_init__(self) -> None:
        if self.duration < MIN_CLIP_MS:
            raise ValueError("Open a local recording at least half a second long.")

    def mark(self, edge: str, position: int) -> str:
        if edge == "start":
            self.marks.mark_start(min(position, self.duration - MIN_CLIP_MS), self.duration)
            value = self.marks.start_ms
        elif edge == "end":
            if self.marks.start_ms is None:
                self.marks.mark_start(0, self.duration)
            self.marks.mark_end(position, self.duration)
            value = self.marks.end_ms
        else:
            raise ValueError("Choose start or end.")
        return f"{edge.title()}, {time_words(value or 0)}."

    def move(self, edge: str, delta: int) -> str:
        if edge not in ("start", "end"):
            raise ValueError("Choose start or end.")
        value = self.marks.start_ms if edge == "start" else self.marks.end_ms
        if value is None:
            raise ValueError(f"Mark the clip {edge} first.")
        clip = Clip("", "", "", "", self.marks.start_ms or 0, self.marks.end_ms or self.duration)
        adjusted, _ = nudge(clip, edge, delta, self.duration)
        if adjusted == clip:
            return f"{edge.title()} cannot move further, {time_words(value)}."
        return self.mark(edge, adjusted.start_ms if edge == "start" else adjusted.end_ms)

    def selection(self, name: str = "Clip") -> Clip:
        if not self.marks.complete:
            raise ValueError("Mark a start and end with the left and right brackets first.")
        return Clip(
            new_id(),
            "player",
            source_id(self.path),
            _title(name),
            self.marks.start_ms or 0,
            self.marks.end_ms or 0,
        )

    def range_for(self, clip: Clip) -> Section:
        if clip.show_id != "player" or clip.episode_guid != source_id(self.path):
            raise ValueError("This clip belongs to another recording.")
        bounds = ClipRender.of(clip, duration_ms=self.duration)
        section = Section(self.path, bounds.start_ms, bounds.end_ms, clip.title)
        if (
            not section.is_usable
            or clip.length_ms < MIN_CLIP_MS
            or bounds.start_ms != clip.start_ms
            or bounds.end_ms != clip.end_ms
        ):
            raise ValueError("This clip no longer fits the recording.")
        return section


def _validate(item: Clip) -> None:
    if (
        item.show_id != "player"
        or not re.fullmatch("[0-9a-f]{64}", item.episode_guid)
        or not re.fullmatch("[0-9a-f]{12}", item.id)
        or type(item.start_ms) is not int
        or type(item.end_ms) is not int
        or not 0 <= item.start_ms < item.end_ms
        or item.length_ms < MIN_CLIP_MS
        or not isinstance(item.title, str)
        or _title(item.title) != item.title
        or type(item.created) not in (float, int)
        or not math.isfinite(item.created)
    ):
        raise ValueError("The clip name or times are invalid.")


class _PlayerStore(ClipStore):
    """Refuse to replace an unknown schema or a partially readable index."""

    def load(self) -> None:
        try:
            raw = read_json_strict(self._path, {"schema_version": 1, "clips": []})
            if (
                not isinstance(raw, dict)
                or set(raw) != {"schema_version", "clips"}
                or type(raw["schema_version"]) is not int
                or raw["schema_version"] != 1
                or not isinstance(raw["clips"], list)
            ):
                raise ValueError
            ids: set[str] = set()
            checked = []
            for row in raw["clips"]:
                if not isinstance(row, dict) or set(row) != {f.name for f in fields(Clip)}:
                    raise ValueError
                item = Clip(**row)
                _validate(item)
                if item.id in ids:
                    raise ValueError
                ids.add(item.id)
                checked.append(item)
            self.clips = checked
        except (ValueError, TypeError, OverflowError, StoreUnreadableError) as exc:
            raise OSError("Could not read Player's clip list. It was left untouched.") from exc


class PlayerClips:
    """Cast store semantics, with separate hashed local identities. Never delete exports."""

    def __init__(self, data: Path):
        self.path = data / "Player" / "clips.json"

    def for_file(self, path: Path) -> list[Clip]:
        return _PlayerStore(self.path).for_episode("player", source_id(path))

    def remember(self, clip: Clip) -> None:
        _validate(clip)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with guarded_write(self.path, require_lock=True):
            store = _PlayerStore(self.path)
            if any(row.id == clip.id for row in store.clips):
                raise ValueError("This clip is already in the list.")
            store.add(clip)

    def revise(self, clip: Clip, title: str | None) -> None:
        """None removes the marker pair. The title is a display name, never a path."""
        with guarded_write(self.path, require_lock=True):
            store = _PlayerStore(self.path)
            if clip not in store.clips:
                raise ValueError("The clip list changed. Reopen Clips first.")
            if title is None:
                store.remove(clip.id)
            else:
                store.update(replace(clip, title=_title(title)))
