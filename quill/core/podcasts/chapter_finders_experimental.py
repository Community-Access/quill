"""Chapter finders under measurement. **Experimental: nothing in the app calls this.**

R-CHAPTERS says a clue is kept only if it improves the score. This module is
where a clue waits for that verdict: every finder here takes one corpus case
and returns the chapter starts it would propose, and
``python -m quill.tools.chapter_eval run --candidate NAME`` scores it beside
the shipped baseline.

**Adding a finder** is one function and one line in :data:`FINDERS`. A finder
may read a case's cues, duration and audio path -- never its chapters, which
are the answer. Returning ``None`` means "this finder cannot run on this case"
(the silence finder without an audio file), and the harness then leaves the
case out of that finder's numbers rather than scoring it as a miss.

The finders:

* ``transcript`` -- the shipped tier 3, :func:`chapter_inference.segment_transcript`,
  with the shipped defaults. **The baseline.** Since 15 December 2026 it is
  depth thinning plus the pause clue, which is what ``pause`` measured.
* ``transcript-old`` -- tier 3 as it shipped before 15 December 2026: no clue,
  earliest-wins thinning. Kept so the comparison can still be run.
* ``silence`` -- the shipped tier 4, over the case's audio. Needs ffmpeg and
  an audio file.
* ``cascade`` -- the shipped cascade over those two tiers, picking the better
  scored answer.
* ``even`` -- equal slices, as many as the publisher wrote. It knows the
  *count* and nothing else, which makes it the floor a real finder has to
  beat: a finder below ``even`` knows less about the episode than its length.
* ``depth`` -- ``transcript-old`` with one change: when two candidate
  breaks are closer than the three-minute floor, keep the *deeper* rather than
  the *earlier*. No clue at all; it is the control for the two below.
* ``pause`` and ``signposts`` -- ``depth``, with a clue pulling the cohesion
  score down where the clue fires (a gap of 2 s or more between one cue's end
  and the next one's start; a cue opening with "welcome back", "moving on" and
  the like). ``pause+signposts`` uses both. ``pause-order`` and
  ``signposts-order`` are the same clues with the old earliest-wins
  thinning, which can let a shallow wobble before a clue shut the clue out.
* ``pause-snap`` and ``signposts-snap`` -- the baseline's boundaries, each
  moved to the nearest clue within :data:`SNAP_MS`. The other way to use a
  clue: not to find breaks, only to place the ones found more exactly.
* ``title-<idea>`` -- the shipped breaks, named by one idea from
  :mod:`quill.core.podcasts.chapter_titles_experimental`. Only the title
  overlap moves; every boundary number equals ``transcript``.

wx-free, strict-typed. Every variant runs the shipped
:func:`quill.core.podcasts.chapter_segment.find_breaks` with its own clues and
thinning, so ``pause`` is the shipped finder exactly (a test holds that) rather
than a copy that drifts.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence

from quill.core.podcasts.chapter_eval import Mark
from quill.core.podcasts.chapter_eval_cases import EvalCase
from quill.core.podcasts.chapter_inference import (
    DEFAULT_MIN_CHAPTER_MS,
    DEFAULT_WINDOW_SECONDS,
    PAUSE_MS,
    TimedCue,
    segment_transcript,
)
from quill.core.podcasts.chapter_segment import (
    PAUSE_WEIGHT,
    Thinning,
    chapters_from_starts,
    find_breaks,
)
from quill.core.podcasts.chapter_segment import pause_clues as _shipped_pause_clues
from quill.core.podcasts.chapter_titles_experimental import TITLERS, sections_of
from quill.core.podcasts.transcripts import TranscriptCue

__all__ = [
    "FINDERS",
    "PAUSE_MS",
    "SIGNPOSTS",
    "SNAP_MS",
    "Finder",
    "pause_clues",
    "segment_with_clues",
    "signpost_clues",
    "snap_to_clues",
]

#: A finder: one case in, the chapter starts it proposes out (``None``: cannot run).
Finder = Callable[[EvalCase], list[Mark] | None]

#: How far a snap may move a boundary to reach a clue.
SNAP_MS = 45_000

#: How hard a firing clue pulls the cohesion score down, in units of its spread.
CLUE_WEIGHT = PAUSE_WEIGHT

#: Spoken signposts: the phrases hosts use to change the subject.
SIGNPOSTS: tuple[str, ...] = (
    "welcome back",
    "after the break",
    "let's move on",
    "lets move on",
    "moving on",
    "next up",
    "our next",
    "first up",
    "to wrap up",
    "before we go",
)

_SIGNPOST_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(p).replace(r"\ ", r"\s+") for p in SIGNPOSTS) + r")\b"
)

#: A signpost is looked for in this much speech from a cue's start, so a
#: phrase split across word-level cues is still found at the cue it starts in.
_SIGNPOST_LOOKAHEAD_MS = 4_000


def _timed(cues: Sequence[TranscriptCue]) -> list[TimedCue]:
    return [TimedCue(c.start_ms, c.text, c.end_ms) for c in cues]


def _rows(cues: Sequence[TranscriptCue]) -> list[TranscriptCue]:
    """The cues the segmenter keeps -- the same filter it applies itself."""
    return [c for c in cues if c.text.strip()]


def pause_clues(cues: Sequence[TranscriptCue], *, pause_ms: int = PAUSE_MS) -> list[float]:
    """1.0 at a cue preceded by a pause of *pause_ms* or more, else 0.0 (the shipped clue)."""
    return _shipped_pause_clues(_timed(_rows(cues)), pause_ms=pause_ms)


def signpost_clues(cues: Sequence[TranscriptCue]) -> list[float]:
    """1.0 at a cue where a signpost phrase starts, else 0.0."""
    rows = _rows(cues)
    clues = [0.0] * len(rows)
    for index, cue in enumerate(rows):
        own = cue.text.lower()
        parts = [own]
        ahead = index + 1
        while ahead < len(rows) and rows[ahead].start_ms - cue.start_ms < _SIGNPOST_LOOKAHEAD_MS:
            parts.append(rows[ahead].text.lower())
            ahead += 1
        match = _SIGNPOST_RE.search(" ".join(parts))
        if match is not None and match.start() < len(own):
            clues[index] = 1.0
    return clues


def segment_with_clues(
    cues: Sequence[TranscriptCue],
    clues: Sequence[float],
    *,
    total_ms: int = 0,
    weight: float = CLUE_WEIGHT,
    min_chapter_ms: int = DEFAULT_MIN_CHAPTER_MS,
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
    max_chapters: int = 60,
    thin: Thinning = "order",
) -> list[Mark]:
    """The shipped segmenter, with *clues* (one per kept cue) lowering cohesion.

    The threshold and the flat-episode refusal are computed from the raw
    cohesion, as shipped; a clue only changes which gaps count as local minima
    and how deep they are. With every clue at 0.0 and ``thin="order"`` this
    returns what tier 3 returned before 15 December 2026; with the pause clues
    and ``thin="depth"`` it returns what :func:`segment_transcript` returns now.

    *thin* is how candidates closer than *min_chapter_ms* are settled.
    ``"order"`` keeps the earliest, which lets a shallow wobble just before a
    real break shut the real break out; ``"depth"`` (shipped) keeps the deepest.
    """
    rows = _timed(_rows(cues))
    starts, _depths = find_breaks(
        rows,
        clues,
        total_ms=total_ms,
        weight=weight,
        min_chapter_ms=min_chapter_ms,
        window_seconds=window_seconds,
        max_chapters=max_chapters,
        thin=thin,
    )
    if not starts:
        return []
    return [Mark(c.start_ms, c.title) for c in chapters_from_starts(rows, starts, total_ms)]


def snap_to_clues(
    marks: Sequence[Mark],
    cues: Sequence[TranscriptCue],
    clues: Sequence[float],
    *,
    snap_ms: int = SNAP_MS,
) -> list[Mark]:
    """Move each boundary after the opening to the nearest firing clue within *snap_ms*."""
    rows = _rows(cues)
    clue_starts = [rows[i].start_ms for i, v in enumerate(clues) if v > 0 and i < len(rows)]
    moved: list[Mark] = []
    for mark in marks:
        if mark.start_ms <= 0 or not clue_starts:
            moved.append(mark)
            continue
        nearest = min(clue_starts, key=lambda s: (abs(s - mark.start_ms), s))
        if abs(nearest - mark.start_ms) <= snap_ms:
            moved.append(Mark(nearest, mark.title))
        else:
            moved.append(mark)
    # Two boundaries snapped onto one clue are one boundary.
    unique: dict[int, Mark] = {}
    for mark in moved:
        unique.setdefault(mark.start_ms, mark)
    return sorted(unique.values(), key=lambda m: m.start_ms)


# -- the registry ----------------------------------------------------------------


def _transcript(case: EvalCase) -> list[Mark] | None:
    chapters = segment_transcript(_timed(case.cues), total_ms=case.duration_ms)
    return [Mark(c.start_ms, c.title) for c in chapters]


def _transcript_old(case: EvalCase) -> list[Mark] | None:
    """Tier 3 before 15 December 2026: no clue, earliest-wins thinning."""
    rows = _rows(case.cues)
    return segment_with_clues(rows, [0.0] * len(rows), total_ms=case.duration_ms, thin="order")


def _even(case: EvalCase) -> list[Mark] | None:
    count = max(1, len(case.chapters))
    step = case.duration_ms / count
    return [Mark(int(round(i * step)), f"Part {i + 1}") for i in range(count)]


def _boosted(*kinds: str, thin: Thinning = "depth") -> Finder:
    def _find(case: EvalCase) -> list[Mark] | None:
        rows = _rows(case.cues)
        clues = [0.0] * len(rows)
        for kind in kinds:
            more = pause_clues(rows) if kind == "pause" else signpost_clues(rows)
            clues = [max(a, b) for a, b in zip(clues, more, strict=True)]
        return segment_with_clues(rows, clues, total_ms=case.duration_ms, thin=thin)

    return _find


def _snapped(kind: str) -> Finder:
    def _find(case: EvalCase) -> list[Mark] | None:
        rows = _rows(case.cues)
        base = _transcript(case) or []
        clues = pause_clues(rows) if kind == "pause" else signpost_clues(rows)
        return snap_to_clues(base, rows, clues)

    return _find


def _titled(name: str) -> Finder:
    """The shipped breaks, named by one title idea (#4465): only the titles differ."""
    titler = TITLERS[name]

    def _find(case: EvalCase) -> list[Mark] | None:
        cues = _rows(case.cues)
        rows = _timed(cues)
        hosts = [
            row
            for row, cue in zip(rows, cues, strict=True)
            if cue.speaker.strip().casefold() in {"host", "co-host", "cohost"}
        ]
        chapters = segment_transcript(rows, total_ms=case.duration_ms)
        sections = sections_of(rows, [c.start_ms for c in chapters], host_rows=hosts)
        # Returning the raw quotation on failure would let the experiment
        # score a title longer than six words or made entirely of filler.
        return [
            Mark(section.start_ms, titler(section) or f"Section {index}")
            for index, section in enumerate(sections, 1)
        ]

    return _find


def _silence_marks(case: EvalCase) -> list[Mark] | None:
    """Tier 4 over the case's audio, with the shipped podcast parameters."""
    audio = case.audio_path
    if audio is None or not audio.is_file():
        return None
    from quill.core.media.ffmpeg_run import FfmpegRunError, run_ffmpeg
    from quill.core.podcasts.chapter_inference import (
        PODCAST_SILENCE,
        silence_chapters_for_podcast,
    )
    from quill.core.speech.ffmpeg import find_ffmpeg
    from quill.core.speech.silence import build_silence_detect_command, parse_silence_log

    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        return None
    try:
        completed = run_ffmpeg(
            build_silence_detect_command(
                ffmpeg,
                audio,
                noise_db=PODCAST_SILENCE.noise_db,
                min_silence_s=PODCAST_SILENCE.min_silence_s,
            ),
            timeout_seconds=900.0,
            stderr_limit=32 * 1024 * 1024,
        )
    except FfmpegRunError:
        return None
    chapters = silence_chapters_for_podcast(
        parse_silence_log(completed.stderr or ""), case.duration_ms
    )
    return [Mark(c.start_ms, c.title) for c in chapters]


def _cascade(case: EvalCase) -> list[Mark] | None:
    """The shipped cascade over tiers 3 and 4, keeping the better scored answer."""
    from quill.core.podcasts.chapter_cascade import CascadeInputs, run
    from quill.core.podcasts.chapter_inference import segment_with_evidence
    from quill.core.podcasts.chapters import PodcastChapter
    from quill.core.podcasts.inference_budget import DEEP, THOROUGH, for_budget

    evidence = segment_with_evidence(_timed(case.cues), total_ms=case.duration_ms)
    has_audio = case.audio_path is not None and case.audio_path.is_file()

    def _silence() -> list[PodcastChapter]:
        return [PodcastChapter(m.start_ms, m.title) for m in _silence_marks(case) or []]

    answer = run(
        CascadeInputs(
            transcript=lambda: list(evidence.chapters),
            silence_scan=_silence if has_audio else None,
            total_ms=case.duration_ms,
            cohesion_margin=evidence.cohesion_margin,
        ),
        for_budget(DEEP if has_audio else THOROUGH),
    )
    return [Mark(c.start_ms, c.title) for c in answer.chapters]


#: Every finder the harness can name. The first is the default baseline.
FINDERS: dict[str, Finder] = {
    "transcript": _transcript,
    "transcript-old": _transcript_old,
    "silence": _silence_marks,
    "cascade": _cascade,
    "even": _even,
    "depth": _boosted(),
    "pause": _boosted("pause"),
    "pause-order": _boosted("pause", thin="order"),
    "signposts-order": _boosted("signposts", thin="order"),
    "signposts": _boosted("signposts"),
    "pause+signposts": _boosted("pause", "signposts"),
    "pause-snap": _snapped("pause"),
    "signposts-snap": _snapped("signposts"),
    **{f"title-{name}": _titled(name) for name in TITLERS},
}
