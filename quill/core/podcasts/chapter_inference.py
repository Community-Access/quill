"""Chapters inferred from an episode when no free, authored source has any.

:mod:`chapter_sources` owns the cheap tiers -- the feed's chapters document, ID3
frames, timestamps in the show notes -- and every one of those carries titles a
person wrote. This module owns the two tiers below them, for the episodes where
all of that came up empty:

* **Tier 3, transcript.** If a transcript was cached, sections can be found in
  the words themselves. :func:`segment_transcript` is a lexical-cohesion pass
  (the TextTiling shape): score how much vocabulary adjacent windows share, and
  cut where that score bottoms out, because a topic change is exactly where the
  words stop overlapping. Pure Python, no model, no network, deterministic, and
  fast enough to be imperceptible on an hour-long episode. Since 15 December
  2026 it also favours natural pauses and settles close breaks by depth; the
  segmenter lives in :mod:`chapter_segment` and is re-exported here.
* **Tier 4, audio.** :mod:`quill.core.speech.silence` already scans for silences
  and turns them into chapters; what it lacked was podcast-shaped parameters.
  Its five-second default is right for an audiobook and would cut a chatty
  podcast into hundreds of fragments, so :data:`PODCAST_SILENCE` supplies the
  ninety-second floor and longer minimum silence that suit spoken programmes.

Both tiers are **explicit**, never automatic: they cost real time (tier 4 shells
out to ffmpeg over the whole file), and they produce titles nobody wrote, so the
listener asks for them and the result is always labelled with its source.

Two rules the whole module obeys:

* **An inferred chapter list never overwrites a published one.** Callers hold
  that invariant, and :func:`infer_chapters` refuses to run at all on an episode
  whose free tiers already answered.
* **Titles are honest about being inferred.** A section is named from its own
  opening words, so it reads as "what this part is about" rather than passing
  itself off as an authored chapter title.

wx-free, strict-typed. The segmentation and the parsing are pure; only the
sidecar cache touches disk.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from quill.core.podcasts.chapter_segment import (
    DEFAULT_MIN_CHAPTER_MS,
    DEFAULT_WINDOW_SECONDS,
    PAUSE_MS,
    Segmentation,
    TimedCue,
    segment_transcript,
    segment_with_evidence,
)

# note_anchors shares the tokeniser, so a word means the same thing to both.
from quill.core.podcasts.chapter_segment import _content_words as _content_words
from quill.core.podcasts.chapters import PodcastChapter
from quill.core.podcasts.transcript_speakers import cue_line_text
from quill.core.speech.reuse_core import is_cue_index

__all__ = [
    "DEFAULT_MIN_CHAPTER_MS",
    "DEFAULT_WINDOW_SECONDS",
    "PAUSE_MS",
    "TimedCue",
    "PODCAST_SILENCE",
    "Segmentation",
    "parse_timed_cues",
    "segment_transcript",
    "segment_with_evidence",
    "silence_chapters_for_podcast",
    "load_cached_inference",
    "save_cached_inference",
    "clear_cached_inference",
]

# -- tier 4 parameters ---------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SilenceParams:
    """ffmpeg silencedetect settings shaped for spoken programmes."""

    #: Below this level counts as silence. Podcast beds and room tone sit well
    #: above an audiobook's near-digital-silence, so -35 dB rather than -50.
    noise_db: float = -35.0
    #: A pause must last this long to be a candidate boundary. Sentence gaps in
    #: speech are a few hundred ms; a real section break is a beat longer.
    min_silence_s: float = 1.6
    #: No section shorter than this. The five-second default that suits an
    #: audiobook's tracks would slice an hour of conversation into hundreds of
    #: fragments, which is worse than no chapters at all.
    min_chapter_ms: int = 90 * 1000


#: The podcast-tuned parameter set (x.md: "ninety seconds and a longer minimum
#: silence are the right order").
PODCAST_SILENCE = SilenceParams()


# -- tier 3: timed transcript cues ---------------------------------------------

# The hours are optional: WebVTT allows ``mm:ss.mmm`` and many tools write it.
# The end time is optional too, so a malformed end never costs the start.
_VTT_TIMING = re.compile(
    r"^(?:(?P<h1>\d{1,2}):)?(?P<m1>\d{1,2}):(?P<s1>\d{2})[.,](?P<ms1>\d{1,3})\s*-->"
    r"(?:\s*(?:(?P<h2>\d{1,2}):)?(?P<m2>\d{1,2}):(?P<s2>\d{2})[.,](?P<ms2>\d{1,3})(?=\s|$))?"
)


def _cue_start_ms(match: re.Match[str]) -> int:
    return (
        int(match.group("h1") or 0) * 3_600_000
        + int(match.group("m1")) * 60_000
        + int(match.group("s1")) * 1000
        + int(match.group("ms1").ljust(3, "0"))
    )


def _cue_end_ms(match: re.Match[str]) -> int:
    """The cue's end, or 0 when the timing line did not say (pauses need it)."""
    if match.group("m2") is None or int(match.group("m2")) > 59 or int(match.group("s2")) > 59:
        return 0
    return (
        int(match.group("h2") or 0) * 3_600_000
        + int(match.group("m2")) * 60_000
        + int(match.group("s2")) * 1000
        + int(match.group("ms2").ljust(3, "0"))
    )


def parse_timed_cues(text: str, transcript_type: str = "") -> list[TimedCue]:
    """Transcript text -> cues that keep their timings.

    :func:`quill.core.podcasts.transcripts.parse_transcript` deliberately throws
    the timings away -- it exists to make a transcript *searchable*, and timing
    lines are noise for that. Chapters need the opposite, so this is a second,
    narrower parser rather than a change to the first: a cue without a position
    is useless here, and a word without a position is useless there.

    Handles WebVTT, SRT, and Podcasting 2.0 JSON (whose segments carry
    ``startTime`` and ``endTime`` in seconds). End times are kept when the
    transcript gives them, because the segmenter reads a pause from them.
    Anything unrecognised yields no cues, which the caller reads as "this tier
    has no answer" rather than as an error.
    """
    stripped = text.strip()
    if not stripped:
        return []

    if stripped.startswith("{") or "json" in transcript_type.lower():
        json_cues = _parse_json_cues(stripped)
        if json_cues:
            return json_cues

    cues: list[TimedCue] = []
    pending_ms: int | None = None
    pending_end = 0
    pending: list[str] = []
    lines = stripped.splitlines()
    for index, raw_line in enumerate(lines):
        line = raw_line.strip()
        if not line or is_cue_index(lines, index):
            continue
        timing = _VTT_TIMING.match(line)
        if timing is not None:
            if pending_ms is not None and pending:
                cues.append(TimedCue(pending_ms, cue_line_text(" ".join(pending)), pending_end))
            pending_ms = _cue_start_ms(timing)
            end = _cue_end_ms(timing)
            pending_end = end if end > pending_ms else 0
            pending = []
            continue
        if pending_ms is not None:
            pending.append(line)
    if pending_ms is not None and pending:
        cues.append(TimedCue(pending_ms, cue_line_text(" ".join(pending)), pending_end))
    return [cue for cue in cues if cue.text]


def _seconds_ms(value: object) -> int | None:
    """A finite, nonnegative JSON time. Booleans are not timestamps."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        return None
    try:
        return round(float(value) * 1000)
    except (OverflowError, ValueError):
        # Python's JSON reader accepts NaN, infinity and very large integers.
        return None


def _parse_json_cues(raw: str) -> list[TimedCue]:
    try:
        data = json.loads(raw)
    except ValueError:
        return []
    segments = data.get("segments") if isinstance(data, dict) else None
    if not isinstance(segments, list):
        return []
    cues: list[TimedCue] = []
    for segment in segments:
        if not isinstance(segment, dict):
            continue
        start = _seconds_ms(segment.get("startTime", segment.get("start")))
        body = segment.get("body", segment.get("text"))
        if start is None or not isinstance(body, str) or not body.strip():
            continue
        end = _seconds_ms(segment.get("endTime", segment.get("end")))
        cues.append(TimedCue(start, body.strip(), end if end is not None and end > start else 0))
    return cues


# -- tier 4: silence, with podcast parameters ----------------------------------


def silence_chapters_for_podcast(
    silences: list[tuple[float, float]],
    total_ms: int,
    *,
    params: SilenceParams = PODCAST_SILENCE,
) -> list[PodcastChapter]:
    """Silence pairs -> podcast-shaped chapters.

    Thin wrapper over
    :func:`quill.core.speech.silence.propose_chapters_from_silences` that
    supplies the podcast floor and converts to :class:`PodcastChapter`.
    Returns nothing when the scan found only one section: "the whole episode" is
    not a chapter list, and offering it as one wastes the listener's time.
    """
    from quill.core.speech.silence import propose_chapters_from_silences

    sections = propose_chapters_from_silences(
        silences,
        total_ms,
        min_chapter_ms=params.min_chapter_ms,
        title_prefix="Section",
    )
    if len(sections) < 2:
        return []
    return [
        PodcastChapter(start_ms=int(section.start_ms), title=str(section.title))
        for section in sections
    ]


# -- sidecar cache -------------------------------------------------------------
#
# Inference is expensive enough that it must be computed once. The key includes
# the audio file's size and mtime, so a re-downloaded or replaced episode
# recomputes instead of showing chapters for a file it no longer has.

_CACHE_DIRNAME = "podcast-chapter-inference"


def _cache_path(show_id: str, episode_guid: str) -> Path:
    import hashlib

    from quill.core.paths import app_data_dir

    digest = hashlib.sha256(f"{show_id}\n{episode_guid}".encode()).hexdigest()[:32]
    return app_data_dir() / _CACHE_DIRNAME / f"{digest}.json"


def _stamp(audio_path: Path | None) -> str:
    if audio_path is None:
        return ""
    try:
        stat = audio_path.stat()
    except OSError:
        return ""
    return f"{stat.st_size}:{int(stat.st_mtime)}"


def save_cached_inference(
    show_id: str,
    episode_guid: str,
    chapters: list[PodcastChapter],
    source: str,
    *,
    audio_path: Path | None = None,
) -> None:
    """Persist an inferred chapter list. Best effort: never raises."""
    try:
        path = _cache_path(show_id, episode_guid)
        path.parent.mkdir(parents=True, exist_ok=True)
        from quill.core.storage import write_json_atomic

        write_json_atomic(
            path,
            {
                "source": source,
                "stamp": _stamp(audio_path),
                "chapters": [{"start_ms": c.start_ms, "title": c.title} for c in chapters],
            },
        )
    except Exception:  # noqa: BLE001 - a cache that cannot be written is not an error
        return


def load_cached_inference(
    show_id: str, episode_guid: str, *, audio_path: Path | None = None
) -> tuple[list[PodcastChapter], str]:
    """The cached inference as ``(chapters, source)``, or ``([], "")``.

    A cache whose stamp no longer matches the audio file on disk is ignored, so
    replacing the file silently recomputes rather than showing chapters that
    belong to different audio.
    """
    try:
        raw = json.loads(_cache_path(show_id, episode_guid).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [], ""
    if not isinstance(raw, dict):
        return [], ""
    expected = _stamp(audio_path)
    if expected and str(raw.get("stamp", "")) != expected:
        return [], ""
    entries = raw.get("chapters")
    chapters: list[PodcastChapter] = []
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        title = str(entry.get("title", "")).strip()
        start = entry.get("start_ms")
        if title and isinstance(start, int) and start >= 0:
            chapters.append(PodcastChapter(start_ms=start, title=title))
    chapters.sort(key=lambda c: c.start_ms)
    return chapters, str(raw.get("source", ""))


def clear_cached_inference(show_id: str, episode_guid: str) -> None:
    """Forget an episode's inferred chapters (best effort)."""
    try:
        _cache_path(show_id, episode_guid).unlink(missing_ok=True)
    except OSError:
        return
