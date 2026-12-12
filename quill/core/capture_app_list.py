"""QUILL Capture's application audio list (Capture PRD, Audio Sources).

Several apps can be recorded at once. The list keeps its rows still: a refresh
updates what each row says in place, leaves the rows in the order they first
appeared, and adds new apps at the end, so playback starting or stopping never
moves the row someone is on. Which rows a filter shows is decided when the
filter is chosen or the list refreshed, never when Space includes or leaves
out the focused row -- leaving an app out under **Included** keeps its row
until the view is next rebuilt.

wx-free: this decides what the list holds; ``quill.apps.capture_app_audio``
shows it.
"""

from __future__ import annotations

import math
from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace

from quill.core.demo_recording import SoundSource

__all__ = [
    "APP_FILTERS",
    "LEVEL_PERCENT",
    "db_to_percent",
    "percent_to_db",
    "AppRow",
    "included_sources",
    "merge_rows",
    "next_track",
    "row_cells",
    "visible_rows",
]

#: The filter choices, in order: everything, what makes sound now, what is in.
APP_FILTERS: tuple[str, ...] = ("All apps", "Playing now", "Included")

#: A recording level in percent: lowest, highest, arrow step, Page Up/Down step.
#: 100 is as it plays; 0 is the engine's floor (-60 dB, still present in the file).
LEVEL_PERCENT = (0, 200, 5, 10)


def percent_to_db(percent: float) -> float:
    """A level in percent as the decibels the mix applies (100 percent is 0 dB)."""
    if percent <= 0.1:
        return -60.0
    return round(max(-60.0, min(12.0, 20 * math.log10(percent / 100))), 1)


def db_to_percent(level_db: float) -> int:
    """The decibels a source is mixed at, as the percent the person chose."""
    return 0 if level_db <= -60.0 else round(100 * 10 ** (level_db / 20))


@dataclass(frozen=True)
class AppRow:
    """One app in the list: its verified sound source, and its two states."""

    source: SoundSource
    playing: bool = False
    included: bool = False

    @property
    def key(self) -> tuple[int, float | None]:
        """The exact process instance; a restarted app is a new row."""
        return (self.source.process_id, self.source.process_created)


def merge_rows(
    rows: Sequence[AppRow], sources: Sequence[SoundSource], playing: Collection[int]
) -> list[AppRow]:
    """The list after a refresh: same order, updated states, new apps last.

    An app that has quit leaves the list (its process cannot be recorded); one
    still running keeps its row, its place and whether it is included.
    """
    fresh = {(s.process_id, s.process_created): s for s in sources}
    merged = [
        replace(
            row,
            # The person's level and track stay; the session list knows neither.
            source=replace(fresh[row.key], level_db=row.source.level_db, track=row.source.track),
            playing=row.source.process_id in playing,
        )
        for row in rows
        if row.key in fresh
    ]
    known = {row.key for row in merged}
    merged.extend(
        AppRow(source, playing=source.process_id in playing)
        for key, source in fresh.items()
        if key not in known
    )
    return merged


def visible_rows(rows: Sequence[AppRow], app_filter: int) -> list[int]:
    """Indexes into *rows* that *app_filter* (an index into APP_FILTERS) shows."""
    if app_filter == 1:
        return [i for i, row in enumerate(rows) if row.playing]
    if app_filter == 2:
        return [i for i, row in enumerate(rows) if row.included]
    return list(range(len(rows)))


def row_cells(
    row: AppRow, *, muted: bool = False, tracks: bool = False
) -> tuple[str, str, str, str, str]:
    """What a row reads: the app, whether it is recorded (or muted in this take),
    its level, its track (only with separate tracks), whether it plays now."""
    return (
        row.source.label,
        ("Muted" if muted else "Recorded") if row.included else "Not recorded",
        f"{db_to_percent(row.source.level_db)}%",
        f"Track {row.source.track}" if tracks and row.included and row.source.track else "",
        "Playing" if row.playing else "Quiet",
    )


def next_track(rows: Sequence[AppRow], microphone_track: int) -> int:
    """The track an app gets when it is included: after every track in use."""
    used = [row.source.track for row in rows if row.included] + [microphone_track]
    return min(max(used, default=0) + 1, 16)


def included_sources(rows: Sequence[AppRow]) -> tuple[SoundSource, ...]:
    """The apps to record, in list order."""
    return tuple(row.source for row in rows if row.included)
