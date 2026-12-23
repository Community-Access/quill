"""Timing for an Auphonic multitrack production: the "too short to line up"
warning before sending, and the sync report after it finishes (#2200 PR 4).

Pure and wx-free: no network, no files. Two halves.

**Before sending.** Sync Tracks asks Auphonic to line the tracks up, and it
needs about a minute of sound the tracks share. Auphonic's pages say tracks
under about 70 seconds cannot be aligned (``too_short``). :func:`length_warning`
turns a list of track lengths into one plain sentence for the confirmation; it
warns and never blocks, because the number is Auphonic's to decide.

**After it finishes.** The finished production's statistics say, per track,
whether it was the reference, was shifted (and by how much), or could not be
aligned, and may carry a ``sync_tracks_suggestion`` warning when Auphonic found
tracks that look out of step although Sync Tracks was off.
:func:`parse_sync` reads those forgivingly (a malformed or absent block is an
empty report, never an error) and :meth:`SyncReport.words` says them in plain
words: which tracks moved and by how much, and when it could not align.

UNVERIFIED: the shapes read here (``statistics.tracks[].sync_tracks`` as a
status word or a small object, an offset beside it, ``sync_tracks_suggestion``
as a top-level statistics key or a warning) come from Auphonic's multitrack
page through a summarising reader on 2026-12-21, never from a live production.
The parser therefore accepts several spellings and ignores what it does not
know; ``FIELD_STATUS`` in :mod:`quill.core.publish.auphonic_tracks` records
each name as unverified.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

#: Tracks shorter than this cannot be lined up by Sync Tracks (UNVERIFIED:
#: "about 70 seconds" on Auphonic's multitrack page).
SYNC_MIN_SECONDS = 70.0

REFERENCE = "reference"
SYNCED = "synced"
NOT_SYNCED = "not_synced"
TOO_SHORT = "too_short"
UNKNOWN = "unknown"

_STATUS_WORDS = {
    "reference": REFERENCE,
    "synced": SYNCED,
    "synchronized": SYNCED,
    "synchronised": SYNCED,
    "not_synced": NOT_SYNCED,
    "notsynced": NOT_SYNCED,
    "unsynced": NOT_SYNCED,
    "failed": NOT_SYNCED,
    "too_short": TOO_SHORT,
    "short": TOO_SHORT,
}
#: "identifier" is the key a live multitrack production used (2026-12-22, #2200).
_NAME_KEYS = ("identifier", "id", "track_id", "name", "input_id", "track")
_STATUS_KEYS = ("sync_tracks", "sync", "sync_status", "status", "result", "state")
#: "shift_s" is what a live production reported, inside its ``sync_tracks`` object
#: beside ``status`` and ``reason`` (2026-12-22, #2200).
_SHIFT_KEYS = (
    "shift_s",
    "offset",
    "sync_offset",
    "shift",
    "delay",
    "offset_seconds",
    "time_offset",
)


def _seconds_words(value: float) -> str:
    whole = abs(value)
    if whole < 1:
        return f"{whole:.2f}".rstrip("0").rstrip(".") + " seconds" if whole else "no time"
    if whole < 120:
        text = f"{whole:.1f}".rstrip("0").rstrip(".")
        return f"{text} second" + ("" if text == "1" else "s")
    minutes, rest = divmod(round(whole), 60)
    return f"{minutes} minute{'s' if minutes != 1 else ''}" + (f" {rest} seconds" if rest else "")


# -- before sending ----------------------------------------------------------------------


def short_tracks(
    names: Sequence[str],
    lengths: Sequence[float | None],
    *,
    minimum: float = SYNC_MIN_SECONDS,
) -> list[tuple[str, float]]:
    """``(name, seconds)`` of every track with a known length under *minimum*."""
    return [
        (name, float(length))
        for name, length in zip(names, lengths, strict=False)
        if length is not None and 0 < length < minimum
    ]


def length_warning(
    sync_tracks: bool | None,
    names: Sequence[str],
    lengths: Sequence[float | None],
) -> str:
    """The "too short to line up" sentence; ``""`` when there is nothing to say.

    Only a production that asks Auphonic to line the tracks up can be warned,
    and only about tracks whose length is known: an unreadable length is never
    reported as short.
    """
    if not sync_tracks:
        return ""
    found = short_tracks(names, lengths)
    if not found:
        return ""
    shown = ", ".join(f"{name} ({_seconds_words(length)})" for name, length in found)
    noun = "track is" if len(found) == 1 else "tracks are"
    return (
        f"Sync Tracks needs about a minute of sound the tracks share, and Auphonic's own "
        f"limit is about {SYNC_MIN_SECONDS:g} seconds. This {noun} shorter: {shown}. "
        "Auphonic may not be able to line it up and would then leave it where it is. You "
        "can still send, or go back to Final Mix Settings and choose that the tracks "
        "already start together."
    )


def measure_tracks(
    files: Iterable[Path], measure: Callable[[Path], float | None]
) -> list[float | None]:
    """Every file's length, ``None`` where it cannot be read."""
    lengths: list[float | None] = []
    for path in files:
        try:
            lengths.append(measure(path))
        except Exception:  # noqa: BLE001 - an unreadable file simply has no length
            lengths.append(None)
    return lengths


def speaker_line(track_ids: Sequence[str]) -> str:
    """How the transcript will name its speakers, from the tracks' names.

    UNVERIFIED: Auphonic's pages read on 2026-12-21 do not say whether a
    multitrack transcript labels speakers by track. The sentence therefore
    promises only what QUILL controls (the names it sends), and says the labels
    are Auphonic's to choose.
    """
    names = [name for name in track_ids if name.strip()]
    if len(names) < 2:
        return ""
    return (
        "Transcript speakers: each track is one voice, and its name is the name Auphonic "
        f"has to label it with ({', '.join(names)}). Name tracks after the people on them "
        "before sending; Auphonic decides how the labels appear."
    )


# -- after it finishes ---------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class TrackSync:
    """What Auphonic reported for one track."""

    track: str
    status: str
    shift_seconds: float | None = None


@dataclass(frozen=True, slots=True)
class SyncReport:
    """The per-track timing of a finished production, and whether Auphonic
    suggested Sync Tracks."""

    tracks: tuple[TrackSync, ...] = ()
    suggestion: bool = False

    def __bool__(self) -> bool:
        return bool(self.tracks) or self.suggestion

    @property
    def not_aligned(self) -> list[TrackSync]:
        return [t for t in self.tracks if t.status in (NOT_SYNCED, TOO_SHORT)]

    def words(self) -> str:
        """The report as plain sentences (``""`` when Auphonic said nothing)."""
        parts: list[str] = []
        moved = [t for t in self.tracks if t.status == SYNCED]
        stayed = [t for t in self.tracks if t.status == REFERENCE]
        if moved or stayed or self.not_aligned:
            if moved:
                shifts = ", ".join(
                    f"{t.track} by {_seconds_words(t.shift_seconds)}"
                    if t.shift_seconds is not None
                    else f"{t.track} by an amount Auphonic did not say"
                    for t in moved
                )
                parts.append(f"Auphonic lined up the tracks. It shifted {shifts}.")
            if stayed:
                names = ", ".join(t.track for t in stayed)
                parts.append(f"{names} was the reference and did not move.")
            short = [t.track for t in self.tracks if t.status == TOO_SHORT]
            lost = [t.track for t in self.tracks if t.status == NOT_SYNCED]
            if short:
                parts.append(
                    f"Auphonic could not line up {', '.join(short)}: too short to find the "
                    "sound it shares with the other tracks, so it was left where it is."
                )
            if lost:
                parts.append(
                    f"Auphonic could not line up {', '.join(lost)}: it found no sound in "
                    "common with the other tracks, so it was left where it is."
                )
            other = [t for t in self.tracks if t.status == UNKNOWN]
            if other:
                parts.append(
                    f"Auphonic reported an unfamiliar timing result for "
                    f"{', '.join(t.track for t in other)}."
                )
        if self.suggestion:
            parts.append(
                "Auphonic suggests Sync Tracks: its analysis found that the tracks may not "
                "start together. Send the production again with Ask Auphonic to line the "
                "tracks up chosen in Final Mix Settings."
            )
        return " ".join(parts)


def production_notices(production: dict[str, object]) -> list[object]:
    """A production's warnings as one list: its ``warnings`` and any ``warning_message``."""
    warned = production.get("warnings")
    found: list[object] = list(warned) if isinstance(warned, list) else []
    if isinstance(warned, dict):
        found.append(warned)
    message = production.get("warning_message")
    if isinstance(message, str) and message.strip():
        found.append(message)
    return found


def _status_of(value: object) -> str:
    if isinstance(value, bool) or not isinstance(value, str):
        return UNKNOWN
    word = value.strip().lower().replace("-", "_").replace(" ", "_")
    return _STATUS_WORDS.get(word, UNKNOWN)


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None


def _first(entry: dict[str, object], keys: tuple[str, ...]) -> object:
    for key in keys:
        if key in entry and entry[key] not in (None, ""):
            return entry[key]
    return None


def _track_entry(fallback: str, entry: object) -> TrackSync | None:
    if not isinstance(entry, dict):
        return None
    name = _first(entry, _NAME_KEYS)
    track = str(name).strip() if name is not None else fallback
    if not track:
        return None
    raw = _first(entry, _STATUS_KEYS)
    shift: float | None = None
    if isinstance(raw, dict):
        shift = _number(_first(raw, _SHIFT_KEYS))
        raw = _first(raw, _STATUS_KEYS)
    else:
        shift = _number(_first(entry, _SHIFT_KEYS))
    if raw is None:
        return None  # this entry says nothing about timing
    return TrackSync(track, _status_of(raw), shift)


def _mentions_suggestion(item: object) -> bool:
    if isinstance(item, str):
        return "sync_tracks_suggestion" in item.lower()
    if isinstance(item, dict):
        return any(_mentions_suggestion(v) for v in item.values() if isinstance(v, str | dict))
    return False


def parse_sync(statistics: object, warnings: object = None) -> SyncReport:
    """The sync report in a production's *statistics* (and its *warnings*).

    Never raises: anything that is not the expected shape is ignored.
    """
    tracks: list[TrackSync] = []
    suggestion = False
    stats = statistics if isinstance(statistics, dict) else {}
    raw_tracks = stats.get("tracks")
    if isinstance(raw_tracks, dict):
        entries: list[tuple[str, object]] = [(str(k), v) for k, v in raw_tracks.items()]
    elif isinstance(raw_tracks, list):
        entries = [("", v) for v in raw_tracks]
    else:
        entries = []
    for fallback, entry in entries:
        found = _track_entry(fallback, entry)
        if found is not None:
            tracks.append(found)
    if stats.get("sync_tracks_suggestion"):
        suggestion = True
    for pool in (stats.get("warnings"), warnings):
        if isinstance(pool, list) and any(_mentions_suggestion(item) for item in pool):
            suggestion = True
        elif isinstance(pool, dict) and (
            pool.get("sync_tracks_suggestion") or _mentions_suggestion(pool)
        ):
            suggestion = True
        elif isinstance(pool, str) and _mentions_suggestion(pool):
            suggestion = True
    return SyncReport(tuple(tracks), suggestion)
