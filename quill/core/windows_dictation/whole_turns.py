"""Whole speaker turns for Whisper with names (issue #4614, PRD 9 and 9a).

With speakers found first, every phrase the voice detector hands over belongs
to one speaker. Whisper hears more than a phrase at a time (its window is 30
seconds) and writes better words with the sentence around them, so a model
that takes names hears one speaker's whole turn: the turn's phrases joined,
cut into pieces of at most :data:`PIECE_SECONDS` at the widest pause.

The words still need the voice detector's times, phrase by phrase (cues,
Reveal Codes, playback from a paragraph). :func:`share_words` gives each
phrase of a piece its share of the piece's words, in proportion to how long
it speaks; where a paragraph starts at a phrase, the cut moves to the nearest
sentence end, so a paragraph does not begin half way through a sentence.

Only :mod:`~quill.core.windows_dictation.file_transcribe` uses this. wx-free,
numpy-free.
"""

from __future__ import annotations

from collections.abc import Sequence

from quill.core.windows_dictation.audio_file import RATE
from quill.core.windows_dictation.file_segments import Segment

__all__ = ["JOIN_GAP_SECONDS", "PIECE_SECONDS", "cut_point", "heard_seconds", "share_words"]

#: The most sound one recognition hears: Whisper's window is 30 s.
PIECE_SECONDS = 28.0
#: Between joined phrases, at most this much quiet (``file_transcribe._joined``).
JOIN_GAP_SECONDS = 0.3
#: How many words a cut may move to land on a sentence end.
_SNAP_WORDS = 6
_ENDS = (".", "?", "!")


def _gap(before: Segment, after: Segment) -> float:
    return max(0.0, (after.start - before.end) / RATE)


def heard_seconds(segments: Sequence[Segment]) -> float:
    """How long *segments* sound once joined, pauses kept short."""
    total = sum(len(segment.samples) for segment in segments) / RATE
    pairs = zip(segments, segments[1:], strict=False)
    return total + sum(min(JOIN_GAP_SECONDS, _gap(a, b)) for a, b in pairs)


def cut_point(segments: Sequence[Segment], limit: float = PIECE_SECONDS) -> int:
    """How many of *segments* go in the next piece: all of them when they fit
    in *limit* seconds; otherwise the cut is at the widest pause in the second
    half of what fits (anywhere in it if the second half has none), and at
    least one phrase goes, however long."""
    if heard_seconds(segments) <= limit:
        return len(segments)
    fits = [count for count in range(1, len(segments)) if heard_seconds(segments[:count]) <= limit]
    if not fits:
        return 1
    late = [count for count in fits if heard_seconds(segments[:count]) >= limit / 2] or fits
    return max(late, key=lambda count: (_gap(segments[count - 1], segments[count]), count))


def share_words(
    text: str, lengths: Sequence[int], paragraph_starts: Sequence[bool] = ()
) -> list[str]:
    """*text* shared out over phrases of *lengths* samples, in proportion.

    Word *i* of *n* goes to the phrase that is speaking at ``(i + 0.5) / n``
    of the piece. Where ``paragraph_starts[k]`` is true, the cut before phrase
    *k* moves to the nearest sentence end within a few words, if there is one.
    The shares joined with spaces are always *text*'s words in order."""
    words = text.split()
    if not lengths:
        return []
    total = sum(max(0, length) for length in lengths)
    cuts: list[int] = []  # cuts[k]: the first word of phrase k + 1
    spoken = 0
    for length in lengths[:-1]:
        spoken += max(0, length)
        share = spoken / total if total else 0.0
        cuts.append(sum(1 for i in range(len(words)) if (i + 0.5) / len(words) < share))
    for k, cut in enumerate(cuts):
        starts = k + 1 < len(paragraph_starts) and paragraph_starts[k + 1]
        if starts:
            low = cuts[k - 1] if k else 0
            high = cuts[k + 1] if k + 1 < len(cuts) else len(words)
            ends = [
                at
                for at in range(max(low, cut - _SNAP_WORDS), min(high, cut + _SNAP_WORDS) + 1)
                if at == 0 or words[at - 1].endswith(_ENDS)
            ]
            if ends:
                cuts[k] = min(ends, key=lambda at: (abs(at - cut), at))
    bounds = [0, *cuts, len(words)]
    return [" ".join(words[a:b]) for a, b in zip(bounds, bounds[1:], strict=False)]
