"""Stereo positioning shared by recording, preview and monitoring."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.demo_recording import SoundSource


@dataclass(frozen=True)
class PanSettings:
    """Keep both sets of choices so a mode switch can be undone."""

    by_track: bool = False
    sources: dict[str, int] = field(default_factory=dict)
    tracks: dict[int, int] = field(default_factory=dict)


def valid_pan(value: object) -> bool:
    return type(value) is int and -100 <= value <= 100


def pan_label(value: int) -> str:
    if not value:
        return "Center"
    return f"{abs(value)}% {'left' if value < 0 else 'right'}"


def apply_pan(
    sources: Sequence[SoundSource], settings: PanSettings | None
) -> tuple[SoundSource, ...]:
    """Resolve the selected mode without changing routing, order or approval."""
    if settings is None:
        return tuple(sources)
    if settings.by_track:
        from quill.core.demo_tracks import assign_tracks

        positions = {
            source.source_id: settings.tracks.get(number, 0)
            for number, members in assign_tracks([s for s in sources if s.enabled])
            for source in members
        }
    else:
        positions = settings.sources
    return tuple(
        replace(source, pan=positions.get(source.source_id, source.pan)) for source in sources
    )


def pan_matrix(value: int) -> tuple[float, float, float, float]:
    """Return LL, LR, RL, RR coefficients for a stereo input.

    Interpolate between unchanged stereo and the average of both channels
    on the chosen side. Hard pan retains content from either channel and
    never amplifies a duplicated mono signal.
    """
    if not valid_pan(value):
        raise ValueError("Stereo position must be a whole number from -100 to 100.")
    amount = abs(value) / 100
    cross = amount / 2
    if value < 0:
        return 1 - cross, cross, 0.0, 1 - amount
    return 1 - amount, 0.0, cross, 1 - cross


def pan_gains(value: int) -> tuple[float, float]:
    """Return left and right gains for a mono input."""
    ll, lr, rl, rr = pan_matrix(value)
    return ll + lr, rl + rr


def pan_filter(value: int) -> str:
    """FFmpeg equivalent of pan_matrix after conversion to stereo."""
    ll, lr, rl, rr = pan_matrix(value)
    if value == 0:
        return ""
    return f"pan=stereo|c0={ll:.3f}*c0+{lr:.3f}*c1|c1={rl:.3f}*c0+{rr:.3f}*c1"
