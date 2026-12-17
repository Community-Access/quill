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

from quill.core.capture_app_identity import is_waiting_app, pin_app, waiting_app
from quill.core.demo_recording import SoundSource

__all__ = [
    "APP_FILTERS",
    "LEVEL_PERCENT",
    "db_to_percent",
    "percent_to_db",
    "AppRow",
    "included_sources",
    "is_waiting_app",
    "pin_app",
    "waiting_app",
    "merge_rows",
    "next_track",
    "row_cells",
    "source_name",
    "visible_rows",
    "FILTER_WORDS",
    "recorded_position",
    "move_recorded",
    "describe_position",
    "describe_neighbours",
    "describe_order",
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
    def key(self) -> tuple[int, float | str | None]:
        """The exact process instance, or an explicitly chosen file."""
        if self.source.process_path:
            return (0, self.source.source_id)
        return (self.source.process_id, self.source.process_created)


def merge_rows(
    rows: Sequence[AppRow], sources: Sequence[SoundSource], playing: Collection[int]
) -> list[AppRow]:
    """The list after a refresh: same order, updated states, new apps last.

    A process selection disappears on exit. Explicit file selections stay
    in place while waiting for the app, even across process restarts.
    """
    fresh = {AppRow(s).key: s for s in sources}
    # A file selection is independent of the last WASAPI sessions. A running
    # namesake must never inherit its consent, mute, level or routing.
    for row in rows:
        if is_waiting_app(row.source):
            fresh[row.key] = row.source
    merged = [
        replace(
            row,
            # The person's level and track stay; the session list knows neither.
            source=replace(
                fresh[row.key],
                level_db=row.source.level_db,
                track=row.source.track,
                pan=row.source.pan,
            ),
            playing=row.source.process_id > 0 and row.source.process_id in playing,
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


#: Filter words that mean a state rather than a name (typed in Filter apps).
FILTER_WORDS = {"recorded": 2, "included": 2, "playing": 1}


def visible_rows(rows: Sequence[AppRow], app_filter: int, text: str = "") -> list[int]:
    """Indexes into *rows* that *app_filter* (an index into APP_FILTERS) shows.

    *text* is the Filter apps box: a name to look for, case ignored, or one of
    :data:`FILTER_WORDS` ("recorded" shows only what will be recorded).
    """
    words = text.strip().casefold()
    app_filter = FILTER_WORDS.get(words, app_filter)
    if words in FILTER_WORDS:
        words = ""
    if app_filter == 1:
        shown = [i for i, row in enumerate(rows) if row.playing]
    elif app_filter == 2:
        shown = [i for i, row in enumerate(rows) if row.included]
    else:
        shown = list(range(len(rows)))
    return [i for i in shown if words in source_name(rows[i].source).casefold()]


def recorded_position(rows: Sequence[AppRow], index: int) -> tuple[int, int] | None:
    """Where the app at *index* is in the recorded order: (position, of how many)."""
    order = [i for i, row in enumerate(rows) if row.included]
    return (order.index(index) + 1, len(order)) if index in order else None


def source_name(source: SoundSource) -> str:
    """A row's first cell: the app, or "JAWS, screen reader"."""
    return f"{source.label}, screen reader" if source.kind == "screen_reader" else source.label


def row_cells(
    row: AppRow,
    *,
    muted: bool = False,
    tracks: bool = False,
    position: tuple[int, int] | None = None,
    muted_at_start: bool = False,
) -> tuple[str, str, str, str, str]:
    """What a row reads: the app, whether it is recorded (and where in the order,
    or muted in this take), its level, its track (only with separate tracks),
    whether it plays now. The row carries its own state, so arrowing to it says
    everything; nothing about a row is ever announced separately."""
    if not row.included:
        state = "Not recorded"
    elif muted:
        state = "Muted"
    else:
        state = "Recorded"
        if position is not None:
            state += f", {position[0]} of {position[1]}"
        if muted_at_start:
            state += ", muted at start"
    return (
        source_name(row.source),
        state,
        f"{db_to_percent(row.source.level_db)}%",
        f"Track {row.source.track}" if tracks and row.included and row.source.track else "",
        "Waiting" if row.source.process_path else "Playing" if row.playing else "Quiet",
    )


def move_recorded(rows: Sequence[AppRow], index: int, where: str) -> tuple[list[AppRow], int]:
    """Move the recorded app at *index* "up", "down", to the "top" or "bottom"
    of the recorded order. Only recorded apps have an order; the others keep
    their places. Returns the new rows and the moved app's new index."""
    rows = list(rows)
    order = [i for i, row in enumerate(rows) if row.included]
    if index not in order:
        raise ValueError("Only a recorded app has a position.")
    here = order.index(index)
    there = {
        "up": max(0, here - 1),
        "down": min(len(order) - 1, here + 1),
        "top": 0,
        "bottom": len(order) - 1,
    }[where]
    moved = [rows[i] for i in order]
    moved.insert(there, moved.pop(here))
    for slot, row in zip(order, moved, strict=True):
        rows[slot] = row
    return rows, order[there]


def describe_position(rows: Sequence[AppRow], index: int) -> str:
    """Spoken after a move: "Zoom, 2 of 4, after Chrome, before NVDA"."""
    order = [i for i, row in enumerate(rows) if row.included]
    here = order.index(index)
    words = [rows[index].source.label, f"{here + 1} of {len(order)}"]
    if here > 0:
        words.append(f"after {rows[order[here - 1]].source.label}")
    if here < len(order) - 1:
        words.append(f"before {rows[order[here + 1]].source.label}")
    return ", ".join(words)


def describe_neighbours(rows: Sequence[AppRow], index: int) -> str:
    """Spoken after a move that changed the row: "after Chrome, before NVDA".

    The reader already reads the moved row ("Zoom, Recorded, 2 of 4") when the
    selection lands on it, so only what the row cannot say is announced.
    """
    order = [i for i, row in enumerate(rows) if row.included]
    here = order.index(index)
    words = []
    if here > 0:
        words.append(f"after {rows[order[here - 1]].source.label}")
    if here < len(order) - 1:
        words.append(f"before {rows[order[here + 1]].source.label}")
    return ", ".join(words) if words else f"{here + 1} of {len(order)}"


def describe_order(rows: Sequence[AppRow], also: Sequence[str] = ()) -> str:
    """The whole recorded order, on demand: "Recording order: 1 Chrome, 2 Zoom"."""
    names = [row.source.label for row in rows if row.included]
    if not names:
        text = "No app is recorded yet"
    else:
        text = "Recording order: " + ", ".join(f"{n} {name}" for n, name in enumerate(names, 1))
    if also:
        text += ". Also recorded: " + ", ".join(also)
    return text + "."


def next_track(rows: Sequence[AppRow], microphone_track: int) -> int:
    """The track an app gets when it is included: after every track in use."""
    used = [row.source.track for row in rows if row.included] + [microphone_track]
    return min(max(used, default=0) + 1, 16)


def included_sources(rows: Sequence[AppRow]) -> tuple[SoundSource, ...]:
    """The apps to record, in list order."""
    return tuple(row.source for row in rows if row.included)
