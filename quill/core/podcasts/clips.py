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

from collections.abc import Sequence

from quill.core.media.clips import (
    MIN_CLIP_MS,
    Clip,
    ClipMarks,
    ClipRender,
    ClipStore,
    _clock,
    from_chapter,
    nudge,
    parse_time,
    precise,
    spoken_length,
)
from quill.core.media.clips import new_id as new_id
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
