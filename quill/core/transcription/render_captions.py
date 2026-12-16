"""Timed exports using Cast's caption encoders."""

from __future__ import annotations

import re
import textwrap
from math import ceil

from quill.core.podcasts.transcripts import (
    TranscriptCue,
    cues_to_podcast_json,
    cues_to_srt,
    cues_to_vtt,
)
from quill.core.transcription.document import TranscriptDocument
from quill.core.transcription.options import TranscriptRenderOptions

# Plan C.4 and issue #4461 follow the timed text style guide's maximum
# duration and English line limits (https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617).
MAX_CUE_MS = 7000
MAX_LINES = 2
LINE_WIDTH = 42
#: For a paragraph with no known end: about 150 words a minute, and never less
#: than a second on screen.
MS_PER_WORD = 400
MIN_UNKNOWN_MS = 1000


def _cards(text: str, duration: int, prefix: str) -> list[str]:
    """Prefer sentence boundaries. Split a long sentence at a word when possible."""
    text = " ".join(text.split())
    if not text:
        return []
    # A cue with only a few words may span a long silence. Never repeat words.
    count = min(len(text.split()), max(1, ceil(duration / MAX_CUE_MS)))
    width = max(1, LINE_WIDTH - len(prefix)) if prefix else LINE_WIDTH
    lines = textwrap.wrap(text, width, break_on_hyphens=False)
    if count == 1 and len(lines) <= MAX_LINES:
        return ["\n".join(lines)]
    chunks: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        lines = textwrap.wrap(sentence, width, break_on_hyphens=False)
        chunks.extend("\n".join(lines[i : i + MAX_LINES]) for i in range(0, len(lines), MAX_LINES))
    while len(chunks) < count:
        index = max(range(len(chunks)), key=lambda i: len(chunks[i].split()))
        words = chunks[index].split()
        if len(words) < 2:
            break
        middle = len(words) // 2
        chunks[index : index + 1] = [
            textwrap.fill(" ".join(part), width) for part in (words[:middle], words[middle:])
        ]
    return chunks


def _unknown_duration(phrase: TranscriptCue, starts: list[int]) -> int:
    """A paragraph whose end is unknown (``end_ms`` 0) still needs cards a reader can see.

    Without this every card of such a paragraph would start and end at the same
    moment, and a player shows a zero-length cue for no time at all. Estimate a
    reading pace, and stop at the next phrase so cards never run into it.
    """
    estimate = max(MIN_UNKNOWN_MS, len(phrase.text.split()) * MS_PER_WORD)
    later = [start for start in starts if start > phrase.start_ms]
    return min(estimate, later[0] - phrase.start_ms) if later else estimate


def render_captions(doc: TranscriptDocument, fmt: str, options: TranscriptRenderOptions) -> str:
    """Keep each timed paragraph or aside. The model doesn't retain subparagraph timings."""
    phrases: list[TranscriptCue] = []
    for turn in doc.turns:
        for para in turn.paragraphs:
            phrases.append(TranscriptCue(para.start_ms, para.end_ms, para.text, turn.speaker_id))
            if options.verbatim == "full":
                phrases.extend(
                    TranscriptCue(a.start_ms, a.end_ms, a.text, a.speaker_id) for a in para.asides
                )
    starts = sorted({phrase.start_ms for phrase in phrases})
    cues: list[TranscriptCue] = []
    for phrase in phrases:
        speaker = doc.display_name(phrase.speaker) if options.show_speakers else ""
        duration = max(0, phrase.end_ms - phrase.start_ms) or _unknown_duration(phrase, starts)
        prefix = (
            f"{speaker}: "
            if fmt == "srt" and speaker and (not cues or cues[-1].speaker != speaker)
            else ""
        )
        cards = _cards(phrase.text, duration, prefix)
        for i, card in enumerate(cards):
            start = phrase.start_ms + duration * i // len(cards)
            end = min(start + MAX_CUE_MS, phrase.start_ms + duration * (i + 1) // len(cards))
            cues.append(
                TranscriptCue(
                    start, end, card.replace("\n", " ") if fmt == "json" else card, speaker
                )
            )
    cues.sort(key=lambda cue: cue.start_ms)
    return {"vtt": cues_to_vtt, "srt": cues_to_srt, "json": cues_to_podcast_json}[fmt](cues)
