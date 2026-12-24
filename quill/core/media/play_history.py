"""QUILL Player's play history: what you played, newest first, to reopen.

Winamp kept this behind Ctrl+H, and the Window-Eyes scripts logged titles as
they changed. Here it is a short list -- the last :data:`LIMIT` items, one row
each, the same item played twice moving back to the top rather than appearing
twice -- kept as one JSON string in the Player's own prefs file, so it adds no
file and no saved shape of its own. Pure: the Player reads and writes the
string, and this turns it into rows and back.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

#: How many items the history keeps.
LIMIT = 50

#: The Player's prefs key for the history string.
HISTORY_KEY = "media_play_history"


@dataclass(frozen=True, slots=True)
class Played:
    """One item played: its title, where it is (a file path or an address),
    and when it started, as an ISO date and time."""

    title: str
    location: str
    when: str

    def row(self) -> str:
        """How the history list reads it: "Title, played 2026-12-23 at 21:40"."""
        date, _, time = self.when.partition("T")
        stamp = f"{date} at {time[:5]}" if time else date
        return f"{self.title}, played {stamp}" if stamp else self.title


def loads(text: str) -> list[Played]:
    """The history from its saved string; anything unreadable is no history."""
    try:
        raw = json.loads(text or "[]")
    except (TypeError, ValueError):
        return []
    if not isinstance(raw, list):
        return []
    rows: list[Played] = []
    for item in raw:
        if isinstance(item, dict) and item.get("location"):
            rows.append(
                Played(
                    title=str(item.get("title") or item["location"]),
                    location=str(item["location"]),
                    when=str(item.get("when") or ""),
                )
            )
    return rows[:LIMIT]


def dumps(rows: list[Played]) -> str:
    return json.dumps(
        [{"title": r.title, "location": r.location, "when": r.when} for r in rows[:LIMIT]],
        ensure_ascii=False,
    )


def record(rows: list[Played], title: str, location: str, when: str) -> list[Played]:
    """*rows* with this item on top, once, and the oldest dropped past the limit."""
    if not location:
        return list(rows)
    kept = [row for row in rows if row.location != location]
    return [Played(title=title or location, location=location, when=when), *kept][:LIMIT]


def remove(rows: list[Played], index: int) -> list[Played]:
    return [row for position, row in enumerate(rows) if position != index]


__all__ = ["HISTORY_KEY", "LIMIT", "Played", "dumps", "loads", "record", "remove"]
