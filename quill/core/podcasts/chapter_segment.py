"""Tier 3 of chapter finding: cut a timed transcript where the subject changes.

Split out of :mod:`quill.core.podcasts.chapter_inference`, which re-exports
everything here, so callers keep importing from there.

The segmenter is the TextTiling shape -- score how much vocabulary adjacent
windows share and cut where that score bottoms out -- with two changes that
the measurement tool (``python -m quill.tools.chapter_eval``, see
``docs/design/chapter-eval.md``) showed are worth having, 15 December 2026:

* **Depth-ordered thinning.** When two candidate breaks are closer than the
  shortest allowed section, the *deeper* one is kept, not the earlier one. The
  old earliest-wins rule let a shallow wobble just before a real break shut the
  real break out. On its own: +2.8 F1 at 30 s on 27 published episodes.
* **The pause clue.** A gap of :data:`PAUSE_MS` or more between one line's end
  and the next line's start pulls the cohesion score down at that point, so a
  natural pause is favoured as a break. On top of depth thinning: +6.4 F1 at
  30 s against the old finder, and Pk and WindowDiff both lower. It needs end
  times; a transcript without them simply gets no pause clue.

Spoken signposts ("welcome back") were measured too, and dropped: the gain was
within noise, and worse combined with pauses.

wx-free, strict-typed, pure.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Literal

from quill.core.podcasts.chapters import PodcastChapter

__all__ = [
    "PAUSE_MS",
    "DEFAULT_MIN_CHAPTER_MS",
    "DEFAULT_WINDOW_SECONDS",
    "Segmentation",
    "Thinning",
    "TimedCue",
    "chapters_from_starts",
    "find_breaks",
    "pause_clues",
    "segment_transcript",
    "segment_with_evidence",
]


@dataclass(frozen=True, slots=True)
class TimedCue:
    """One transcript line with the position it is spoken at.

    ``end_ms`` is 0 when the transcript did not say where the line ends. It is
    left out of equality on purpose: two cues are the same line when they start
    at the same place with the same words.
    """

    start_ms: int
    text: str
    end_ms: int = field(default=0, compare=False)


#: A silence between two lines at least this long is a pause clue.
PAUSE_MS = 2_000

#: How hard a pause pulls the cohesion score down, in units of its spread.
PAUSE_WEIGHT = 1.0

#: How candidate breaks closer than the shortest section are settled.
#: ``"depth"`` keeps the deepest (shipped); ``"order"`` keeps the earliest (the
#: finder before 15 December 2026, kept for measurement).
Thinning = Literal["depth", "order"]


#: Words too common to say anything about what a section is *about*. Kept short
#: and English-only on purpose: this is a similarity heuristic, not linguistics,
#: and an over-long list starts discarding real topic words.
_STOPWORDS: frozenset[str] = frozenset(
    """a an and are as at be been but by can could did do does for from had has
    have he her his how i if in is it its just like me my no not of on or our out
    so such than that the their them then there these they this to too up us was
    we were what when where which who will with would you your yeah okay right
    know think really going get got one two now well said says say im ive dont
    thats its were theyre""".split()
)

_WORD = re.compile(r"[a-z0-9']+")

#: Cohesion this flat, relative to its own average, is an episode with no
#: sections in it rather than an episode whose sections are subtle.
_FLAT_COHESION = 0.02

#: How much speech is compared either side of a candidate boundary.
#:
#: Two and a half minutes, and the number is measured rather than chosen. Against
#: hand-built reference chapter lists for four Main Menu episodes, the previous
#: 45 seconds scored an F1 of 0.165 where cutting the episode into **equal
#: slices with no knowledge of it at all** scored 0.151 -- so it was, within
#: noise, no better than dividing by n. At 150 seconds the same code scores
#: 0.311 and proposes 14 sections instead of 35 where the truth is 7.
#:
#: The reason is what 45 seconds *is*. It is about the length of one caller's
#: question. When somebody rings a talk programme and asks about braille
#: displays, the vocabulary either side of them changes completely and then
#: changes back, and a narrow window reads that blip as a chapter. A chapter is a
#: section of a programme, and sections are minutes long -- so the window has to
#: be long enough to ask "did the subject change *and stay changed*".
DEFAULT_WINDOW_SECONDS = 150.0

#: No section shorter than three minutes. Measured alongside the window above:
#: at a 90-second floor the same settings return nearly twice as many sections,
#: and the extra ones are wrong. A chapter list somebody arrows through with a
#: screen reader is worth having only if nearly every row in it is real.
DEFAULT_MIN_CHAPTER_MS = 180_000

#: The fewest cues a comparison window may hold on each side, whatever the
#: window's duration works out to. A duration is the right *unit* -- see
#: :func:`_windowed_cohesion` -- but it cannot conjure resolution a transcript
#: does not have: a voice-activity detector emits cues of twenty-odd seconds, so
#: forty-five seconds of them is barely two, and two bags of words is not enough
#: to say anything about vocabulary. Where the transcript is coarser than the
#: window, the window widens to fit rather than the tier returning nothing.
_MIN_WINDOW_CUES = 4


def _content_words(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if len(w) > 2 and w not in _STOPWORDS]


def _cosine(left: dict[str, int], right: dict[str, int]) -> float:
    """Cosine similarity of two word-count bags (0.0 when either is empty)."""
    if not left or not right:
        return 0.0
    shared = set(left) & set(right)
    if not shared:
        return 0.0
    dot = sum(left[w] * right[w] for w in shared)
    left_norm = math.sqrt(sum(v * v for v in left.values()))
    right_norm = math.sqrt(sum(v * v for v in right.values()))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


def _title_from(text: str, *, max_chars: int = 60) -> str:
    """A section's opening words, as its name.

    Deliberately the literal opening rather than anything cleverer: it is
    obviously a quotation from the episode, so it cannot be mistaken for a title
    the publisher wrote.
    """
    flat = " ".join(text.split())
    if len(flat) <= max_chars:
        return flat
    cut = flat[:max_chars].rsplit(" ", 1)[0]
    return f"{cut}..." if cut else flat[:max_chars]


@dataclass(frozen=True, slots=True)
class Segmentation:
    """Boundaries, plus the evidence the segmenter has about its own quality."""

    chapters: list[PodcastChapter]
    #: How far below its own threshold the accepted boundaries sat, 0.0-0.5.
    #: :func:`quill.core.podcasts.chapter_scoring.score` has always asked for
    #: this and nothing used to compute it, so its ``confidence *= 1.0 + margin``
    #: term multiplied by one and every inferred answer scored the same whether
    #: its boundaries were obvious or marginal.
    cohesion_margin: float = 0.0


def _typical_cue_ms(rows: list[TimedCue]) -> int:
    """The median gap between cues -- how much speech one cue is worth.

    Median rather than mean: one long pause between two cues would otherwise
    make a fine-grained transcript look coarse and widen every window.
    """
    if len(rows) < 2:
        return 0
    gaps = sorted(
        b.start_ms - a.start_ms
        for a, b in zip(rows, rows[1:], strict=False)
        if b.start_ms > a.start_ms
    )
    return gaps[len(gaps) // 2] if gaps else 0


def _windowed_cohesion(
    rows: list[TimedCue], bags: list[dict[str, int]], window_ms: int
) -> list[tuple[int, float]]:
    """Cohesion at every gap, comparing a fixed *duration* either side.

    **The window is seconds of speech, not a count of cues**, and that is the
    whole point of this function. Cue length is a property of whoever produced
    the transcript, not of the episode: eight cues is about thirty seconds of a
    Whisper transcript, two minutes of a Vosk one, three minutes of a
    speech-recogniser fed through a voice-activity detector, and **three
    seconds** of a publisher's word-level transcript. The old count-based window
    therefore compared wildly different amounts of speech depending on the file
    it was handed, and answered a question about the *episode* using a fact about
    the *file*. A word-level transcript -- the best input this tier can ever
    receive -- was the input it handled worst.

    Two pointers rather than a slice per gap, so a word-level transcript with
    tens of thousands of cues costs the same per cue as a coarse one.
    """
    window_ms = max(window_ms, _MIN_WINDOW_CUES * _typical_cue_ms(rows))
    left: dict[str, int] = {}
    right: dict[str, int] = {}

    def _add(target: dict[str, int], bag: dict[str, int]) -> None:
        for word, count in bag.items():
            target[word] = target.get(word, 0) + count

    def _remove(target: dict[str, int], bag: dict[str, int]) -> None:
        for word, count in bag.items():
            remaining = target.get(word, 0) - count
            if remaining > 0:
                target[word] = remaining
            else:
                target.pop(word, None)

    low = 0  # first cue still inside the left window
    high = 0  # first cue beyond the right window
    scores: list[tuple[int, float]] = []
    for index in range(len(rows)):
        if index:
            _add(left, bags[index - 1])
            _remove(right, bags[index - 1])
        boundary_ms = rows[index].start_ms
        while low < index and rows[low].start_ms < boundary_ms - window_ms:
            _remove(left, bags[low])
            low += 1
        while high < len(rows) and rows[high].start_ms <= boundary_ms + window_ms:
            if high >= index:
                _add(right, bags[high])
            high += 1
        # A window that never filled is a window at the edge of the episode, and
        # an edge is not a topic change.
        if index - low < 2 or high - index < 2:
            continue
        scores.append((index, _cosine(left, right)))
    return scores


def pause_clues(rows: Sequence[TimedCue], *, pause_ms: int = PAUSE_MS) -> list[float]:
    """1.0 at a line preceded by a pause of *pause_ms* or more, else 0.0.

    A line whose predecessor carries no end time gets no clue: an unknown end is
    not a pause.
    """
    clues = [0.0] * len(rows)
    for index in range(1, len(rows)):
        previous = rows[index - 1]
        if previous.end_ms <= previous.start_ms:
            continue
        if rows[index].start_ms - previous.end_ms >= pause_ms:
            clues[index] = 1.0
    return clues


@dataclass(frozen=True, slots=True)
class _Breaks:
    starts: list[int]
    depths: list[float]


def find_breaks(
    rows: Sequence[TimedCue],
    clues: Sequence[float],
    *,
    total_ms: int = 0,
    weight: float = PAUSE_WEIGHT,
    min_chapter_ms: int = DEFAULT_MIN_CHAPTER_MS,
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
    max_chapters: int = 60,
    thin: Thinning = "depth",
) -> tuple[list[int], list[float]]:
    """Section starts (the first is 0) and the depth of each later break.

    *rows* are the non-empty lines; *clues* holds one value per row, 0.0 to
    1.0, and lowers the cohesion score by ``weight * clue`` spreads where it
    fires. The threshold and the flat-episode refusal come from the raw
    cohesion, so a clue only changes which gaps count as local minima and how
    deep they are. Returns ``([], [])`` when there is nothing to find.
    """
    if len(rows) < 6 or max_chapters < 2:
        return [], []
    bags = [dict(_counts(_content_words(c.text))) for c in rows]
    scores = _windowed_cohesion(list(rows), bags, int(window_seconds * 1000))
    if len(scores) < 3:
        return [], []

    # A gap is a candidate when it is a local minimum and meaningfully below the
    # average cohesion -- an episode that never changes subject should produce
    # no chapters rather than arbitrary ones.
    mean = sum(value for _, value in scores) / len(scores)
    spread = math.sqrt(sum((value - mean) ** 2 for _, value in scores) / len(scores))

    # Flat cohesion means there is nothing to find, and the threshold below
    # cannot say so: with no spread it collapses onto the mean, every gap sits
    # at exactly the threshold, and "meaningfully below average" silently
    # becomes "every local wobble". A programme that keeps to one subject for an
    # hour then gets a full set of invented boundaries -- confidently wrong,
    # which is the one output this tier must never produce.
    if spread < _FLAT_COHESION * max(mean, _FLAT_COHESION):
        return [], []

    threshold = mean - spread / 2.0
    adjusted = [
        (index, value - weight * spread * (clues[index] if index < len(clues) else 0.0))
        for index, value in scores
    ]
    candidates: list[tuple[int, float]] = []
    for position, (index, value) in enumerate(adjusted):
        if value > threshold:
            continue
        before = adjusted[position - 1][1] if position else math.inf
        after = adjusted[position + 1][1] if position + 1 < len(adjusted) else math.inf
        if value <= before and value <= after:
            candidates.append((index, threshold - value))

    found = (
        _thin_by_depth(rows, candidates, total_ms, min_chapter_ms, max_chapters)
        if thin == "depth"
        else _thin_in_order(rows, candidates, total_ms, min_chapter_ms, max_chapters)
    )
    if len(found.starts) < 2:
        return [], []
    return found.starts, found.depths


def _thin_in_order(
    rows: Sequence[TimedCue],
    candidates: Sequence[tuple[int, float]],
    total_ms: int,
    min_chapter_ms: int,
    max_chapters: int,
) -> _Breaks:
    """The rule before 15 December 2026: in time order, keep a break far enough from the last."""
    starts = [0]
    depths: list[float] = []
    for index, depth in candidates:
        start_ms = rows[index].start_ms
        if start_ms - starts[-1] >= min_chapter_ms:
            starts.append(start_ms)
            depths.append(depth)
        if len(starts) >= max_chapters:
            break
    if total_ms and total_ms - starts[-1] < min_chapter_ms and len(starts) > 1:
        starts.pop()
        if depths:
            depths.pop()
    return _Breaks(starts, depths)


def _thin_by_depth(
    rows: Sequence[TimedCue],
    candidates: Sequence[tuple[int, float]],
    total_ms: int,
    min_chapter_ms: int,
    max_chapters: int,
) -> _Breaks:
    """Deepest first: keep a break far enough from the opening, the end and every kept one."""
    kept: list[tuple[int, float]] = [(0, 0.0)]
    for index, depth in sorted(candidates, key=lambda c: (-c[1], c[0])):
        start_ms = rows[index].start_ms
        if total_ms and total_ms - start_ms < min_chapter_ms:
            continue
        if all(abs(start_ms - other) >= min_chapter_ms for other, _ in kept):
            kept.append((start_ms, depth))
        if len(kept) >= max_chapters:
            break
    kept.sort()
    return _Breaks([start for start, _ in kept], [depth for _, depth in kept[1:]])


def segment_with_evidence(
    cues: Iterable[TimedCue],
    *,
    total_ms: int = 0,
    min_chapter_ms: int = DEFAULT_MIN_CHAPTER_MS,
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
    max_chapters: int = 60,
    pause_ms: int = PAUSE_MS,
) -> Segmentation:
    """Cut a timed transcript into sections where the vocabulary changes.

    The TextTiling shape: slide a pair of adjacent windows over the transcript,
    score how much vocabulary they share, and cut at the *local minima* of that
    score -- the points where the conversation stopped using the words it had
    been using. A pause of *pause_ms* or more deepens the minimum it falls on.
    Breaks are then thinned, deepest first, so no section is shorter than
    ``min_chapter_ms``.

    Deterministic and offline. Returns no chapters when the transcript is too
    short, or too uniform, to say anything useful -- which the caller reads as
    "no answer" rather than forcing a meaningless partition.
    """
    rows = [c for c in cues if c.text.strip()]
    starts, depths = find_breaks(
        rows,
        pause_clues(rows, pause_ms=pause_ms),
        total_ms=total_ms,
        min_chapter_ms=min_chapter_ms,
        window_seconds=window_seconds,
        max_chapters=max_chapters,
    )
    if not starts:
        return Segmentation([])
    chapters = chapters_from_starts(rows, starts, total_ms)
    margin = sum(depths) / len(depths) if depths else 0.0
    return Segmentation(chapters, round(min(0.5, max(0.0, margin)), 4))


def chapters_from_starts(
    rows: Sequence[TimedCue], starts: Sequence[int], total_ms: int
) -> list[PodcastChapter]:
    """Name each section from its own opening words."""
    chapters: list[PodcastChapter] = []
    for position, start_ms in enumerate(starts):
        end_ms = starts[position + 1] if position + 1 < len(starts) else (total_ms or None)
        body = " ".join(
            c.text
            for c in rows
            if c.start_ms >= start_ms and (end_ms is None or c.start_ms < end_ms)
        )
        chapters.append(PodcastChapter(start_ms=start_ms, title=_title_from(body)))
    return chapters


def segment_transcript(
    cues: Iterable[TimedCue],
    *,
    total_ms: int = 0,
    min_chapter_ms: int = DEFAULT_MIN_CHAPTER_MS,
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
    max_chapters: int = 60,
) -> list[PodcastChapter]:
    """:func:`segment_with_evidence`, for callers that only want the chapters."""
    return segment_with_evidence(
        cues,
        total_ms=total_ms,
        min_chapter_ms=min_chapter_ms,
        window_seconds=window_seconds,
        max_chapters=max_chapters,
    ).chapters


def _counts(words: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for word in words:
        counts[word] = counts.get(word, 0) + 1
    return counts
