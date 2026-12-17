"""What's Being Recorded? in QUILL Capture (Capture PRD, Audio Sources).

One sentence that names the microphone, the sources whose sound is reaching
the recording now, and the included sources that are quiet, muted,
disconnected or not running. "Contributing" means an unmuted signal actually
entering the recording in the last moment or two, not a name on a list.

Before a take the same command says what *would* be recorded, and which of
the included apps are playing, quiet or not running.

wx-free and platform-free: the recorder or the window gathers the states,
this module only says them.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

__all__ = ["SourceState", "State", "describe"]

State = Literal["contributing", "quiet", "muted", "lost", "not running", "playing", "included"]

_SPOKEN: dict[str, str] = {
    "contributing": "contributing",
    "playing": "playing now",
    "quiet": "quiet",
    "muted": "muted in the recording",
    "lost": "disconnected, recording silence",
    "not running": "not running",
    "included": "included",
}


@dataclass(frozen=True)
class SourceState:
    """One included source and where its sound stands."""

    label: str
    state: State


def describe(
    states: Sequence[SourceState],
    *,
    recording: bool,
    reader_included: bool = False,
    system_audio: bool = False,
) -> str:
    """The answer, contributing sources first, then the rest in list order."""
    if not states:
        return "Nothing is being recorded." if recording else "No sound source is chosen to record."
    first = [s for s in states if s.state in ("contributing", "playing")]
    rest = [s for s in states if s not in first]
    parts = [f"{s.label}, {_SPOKEN[s.state]}" for s in (*first, *rest)]
    lead = "Recording" if recording else "Not recording. When you record"
    reader = "screen reader in" if reader_included else "screen reader out"
    if system_audio:
        reader = "screen-reader speech and notifications may be recorded"
    return f"{lead}: {'; '.join(parts)}; {reader}."
