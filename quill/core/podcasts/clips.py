"""Clips: a marked stretch of an episode (Podcast PR 8). Pure, wx-free.

A clip is a start and an end in one episode. This module is everything about
clips that needs no window:

* :class:`ClipMarks` -- the ``[`` and ``]`` keys: what pressing them does and
  says ("Clip start, 18:30" / "Clip end, 19:15, clip 45 seconds").
* :func:`parse_time` -- typed times: ``18:30``, ``1:02:15``, ``+45s``, ``-10s``.
* :func:`nudge`, :func:`snap_to_word` -- the Clip Editor's moves; an edge never
  passes the other (0.5 s apart) and never leaves the episode.
* :class:`ClipRender` -- **the one range and filter chain** that Save, Post and
  Preview all use, so what you hear in the preview is what is written. A test
  holds the two to it.
* quote and link text, and the per-library :class:`ClipStore`.

House rule: the title comes first, then the time.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from quill.core.media.timecode import format_spoken, format_timecode
from quill.core.podcasts.transcripts import TranscriptCue

__all__ = [
    "MIN_CLIP_MS",
    "Clip",
    "ClipMarks",
    "ClipRender",
    "ClipStore",
    "clip_link",
    "clip_quote",
    "from_chapter",
    "nudge",
    "precise",
    "parse_time",
    "snap_to_word",
    "spoken_length",
]

#: The start can never pass the end: they stay at least this far apart.
MIN_CLIP_MS = 500
_TIME = re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d{2})(?:\.(\d{1,3}))?$")
_RELATIVE = re.compile(r"^([+-])\s*(\d+(?:\.\d+)?)\s*(s|sec|secs|seconds?|m|min|mins|minutes?)?$")


@dataclass(slots=True)
class Clip:
    """One clip. ``end_ms`` is always after ``start_ms``."""

    id: str
    show_id: str
    episode_guid: str
    title: str
    start_ms: int
    end_ms: int
    created: float = field(default_factory=time.time)

    @property
    def length_ms(self) -> int:
        return max(0, self.end_ms - self.start_ms)


def spoken_length(ms: int) -> str:
    """ "45 seconds" or "1 minute 5 seconds" for a clip's length."""
    return format_spoken(max(0, ms))


def _clock(ms: int) -> str:
    return format_timecode(max(0, ms))


# -- typed times ------------------------------------------------------------------


def parse_time(text: str, *, base_ms: int = 0) -> int | None:
    """A typed time as milliseconds, or ``None`` if it is not one.

    ``18:30`` and ``1:02:15`` are places in the episode. ``+45s`` and ``-10s``
    (also minutes) are relative to *base_ms*, so "end: +45s" means 45 seconds
    after the start. A bare number is seconds.
    """
    raw = text.strip().lower()
    if not raw:
        return None
    try:
        match = _TIME.match(raw)
        if match:
            hours, minutes, seconds, frac = match.groups()
            if int(seconds) >= 60 or (hours is not None and int(minutes) >= 60):
                return None
            total = (int(hours or 0) * 60 + int(minutes)) * 60 + int(seconds)
            return total * 1000 + int((frac or "0").ljust(3, "0"))
        rel = _RELATIVE.match(raw)
        if rel:
            sign, number, unit = rel.groups()
            scale = 60 if unit and unit.startswith("m") else 1
            delta = int(round(float(number) * scale * 1000))
            return max(0, base_ms + (delta if sign == "+" else -delta))
        return max(0, int(round(float(raw) * 1000)))
    except (ValueError, OverflowError):
        return None


# -- marking ------------------------------------------------------------------------


@dataclass(slots=True)
class ClipMarks:
    """The edges being marked with ``[`` and ``]`` in the episode that is playing."""

    start_ms: int | None = None
    end_ms: int | None = None

    def mark_start(self, position_ms: int, duration_ms: int = 0) -> str:
        """``[``: set (or move) the start. Says where, and the length if an end is set."""
        at = _within(position_ms, duration_ms)
        if self.end_ms is not None and at > self.end_ms - MIN_CLIP_MS:
            at = max(0, self.end_ms - MIN_CLIP_MS)
        self.start_ms = at
        return self._say("Clip start", at)

    def mark_end(self, position_ms: int, duration_ms: int = 0) -> str:
        """``]``: set (or move) the end. With no start, the clip starts at the beginning."""
        at = _within(position_ms, duration_ms)
        if self.start_ms is not None and at < self.start_ms + MIN_CLIP_MS:
            at = self.start_ms + MIN_CLIP_MS
        self.end_ms = at
        return self._say("Clip end", at)

    def _say(self, label: str, at: int) -> str:
        said = f"{label}, {_clock(at)}"
        if self.start_ms is not None and self.end_ms is not None:
            said += f", clip {spoken_length(self.end_ms - self.start_ms)}"
        return said

    @property
    def complete(self) -> bool:
        return (
            self.start_ms is not None
            and self.end_ms is not None
            and self.end_ms - self.start_ms >= MIN_CLIP_MS
        )

    def clear(self) -> None:
        self.start_ms = self.end_ms = None


def _within(ms: int, duration_ms: int) -> int:
    at = max(0, int(ms))
    return min(at, duration_ms) if duration_ms > 0 else at


# -- the Clip Editor's moves --------------------------------------------------------


def nudge(clip: Clip, edge: str, delta_ms: int, duration_ms: int = 0) -> tuple[Clip, str]:
    """Move one edge (``"start"`` or ``"end"``) by *delta_ms*; returns the clip and a sentence.

    The start cannot pass the end (kept 0.5 s apart) and an edge stays inside
    the episode. The sentence names the result, as the editor speaks it:
    ``Start 18:30.3, 0.1 earlier, clip 45.2 seconds``.
    """
    start, end = clip.start_ms, clip.end_ms
    if edge == "start":
        wanted = _within(start + delta_ms, duration_ms)
        start = min(wanted, end - MIN_CLIP_MS) if wanted > end - MIN_CLIP_MS else max(0, wanted)
    else:
        wanted = _within(end + delta_ms, duration_ms)
        end = max(wanted, start + MIN_CLIP_MS)
        if duration_ms > 0:
            end = min(end, duration_ms)
    moved = replace(clip, start_ms=start, end_ms=end)
    shifted = (start - clip.start_ms) if edge == "start" else (end - clip.end_ms)
    if shifted == 0:
        return moved, f"{edge.title()} cannot go further, clip {_seconds(moved.length_ms)} seconds"
    way = "later" if shifted > 0 else "earlier"
    at = moved.start_ms if edge == "start" else moved.end_ms
    return moved, (
        f"{edge.title()} {precise(at)}, {_seconds(abs(shifted))} {way}, "
        f"clip {_seconds(moved.length_ms)} seconds"
    )


def _seconds(ms: int) -> str:
    return f"{ms / 1000:.1f}"


def precise(ms: int) -> str:
    """``18:30.3``: the clock with one decimal."""
    whole, tenth = divmod(max(0, ms), 1000)
    return f"{_clock(whole * 1000)}.{tenth // 100}"


def snap_to_word(cues: Sequence[TranscriptCue], ms: int) -> int:
    """The nearest cue edge (where a spoken phrase starts or ends) to *ms*."""
    edges = [e for cue in cues for e in (cue.start_ms, cue.end_ms)]
    return min(edges, key=lambda e: abs(e - ms)) if edges else ms


def cut_into_word(cues: Sequence[TranscriptCue], ms: int) -> bool:
    """True when *ms* falls inside a spoken cue: an edge there cuts a word in half."""
    return any(c.start_ms < ms < c.end_ms for c in cues)


def edge_words(cues: Sequence[TranscriptCue], clip: Clip) -> tuple[str, str]:
    """The first and last few words inside the clip, for the editor to read."""
    inside = [c for c in cues if c.start_ms >= clip.start_ms and c.end_ms <= clip.end_ms]
    if not inside:
        return "", ""
    first = " ".join(inside[0].text.split()[:6])
    last = " ".join(inside[-1].text.split()[-6:])
    return first, last


def from_chapter(show_id: str, guid: str, title: str, start_ms: int, end_ms: int) -> Clip:
    """A clip that is a whole chapter."""
    return Clip(new_id(), show_id, guid, title, start_ms, max(end_ms, start_ms + MIN_CLIP_MS))


def new_id() -> str:
    return uuid.uuid4().hex[:12]


# -- one range and one filter chain, for Preview, Save and Post -------------------------


@dataclass(frozen=True, slots=True)
class ClipRender:
    """Exactly what a clip becomes: padded range, and fade in and out.

    Save, Post and Preview all ask this, never compute their own, so they cannot
    disagree about where the clip starts or what is done to its edges.
    """

    start_ms: int
    end_ms: int
    fade_ms: int

    @classmethod
    def of(
        cls, clip: Clip, *, pad_ms: int = 0, fade_ms: int = 0, duration_ms: int = 0
    ) -> ClipRender:
        start = max(0, clip.start_ms - max(0, pad_ms))
        end = clip.end_ms + max(0, pad_ms)
        if duration_ms > 0:
            end = min(end, duration_ms)
        length = max(0, end - start)
        return cls(start, end, min(max(0, fade_ms), length // 2))

    @property
    def length_ms(self) -> int:
        return self.end_ms - self.start_ms

    def audio_filter(self) -> str:
        """The ffmpeg ``-af`` chain for the fades, or "" when there are none."""
        if self.fade_ms <= 0:
            return ""
        fade = self.fade_ms / 1000
        out_at = max(0.0, (self.length_ms - self.fade_ms) / 1000)
        return f"afade=t=in:st=0:d={fade:.3f},afade=t=out:st={out_at:.3f}:d={fade:.3f}"


# -- sharing ---------------------------------------------------------------------------


def clip_quote(clip: Clip, podcast: str, episode: str, text: str = "") -> str:
    """``'...quote...' (Podcast, Episode, 18:30)``; with no words, just the credit."""
    credit = f"{podcast}, {episode}, {_clock(clip.start_ms)}"
    quote = " ".join(text.split())
    return f"“{quote}” ({credit})" if quote else f"{clip.title} ({credit})"


def clip_link(episode_url: str, clip: Clip) -> str:
    """The episode's link at the clip's start (``#t=`` seconds), or "" with no link."""
    if not episode_url:
        return ""
    base = episode_url.split("#", 1)[0]
    return f"{base}#t={clip.start_ms // 1000}"


# -- the store ---------------------------------------------------------------------------


class ClipStore:
    """Every clip in the library, in one small JSON file (``<data>/podcast-clips.json``)."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self.clips: list[Clip] = []
        self.load()

    def load(self) -> None:
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.clips = []
            return
        items = data.get("clips") if isinstance(data, dict) else None
        found: list[Clip] = []
        for item in items if isinstance(items, list) else []:
            try:
                clip = Clip(
                    str(item["id"]),
                    str(item["show_id"]),
                    str(item["episode_guid"]),
                    str(item.get("title", "")),
                    int(item["start_ms"]),
                    int(item["end_ms"]),
                    float(item.get("created", 0.0)),
                )
            except (KeyError, TypeError, ValueError):
                continue
            if clip.end_ms > clip.start_ms:
                found.append(clip)
        self.clips = found

    def save(self) -> None:
        from quill.core.storage import write_json_atomic

        self._path.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(
            self._path, {"schema_version": 1, "clips": [asdict(c) for c in self.clips]}
        )

    def add(self, clip: Clip) -> Clip:
        self.clips.append(clip)
        self.save()
        return clip

    def update(self, clip: Clip) -> None:
        self.clips = [clip if c.id == clip.id else c for c in self.clips]
        self.save()

    def remove(self, clip_id: str) -> None:
        self.clips = [c for c in self.clips if c.id != clip_id]
        self.save()

    def for_episode(self, show_id: str, guid: str) -> list[Clip]:
        return sorted(
            (c for c in self.clips if c.show_id == show_id and c.episode_guid == guid),
            key=lambda c: c.start_ms,
        )
