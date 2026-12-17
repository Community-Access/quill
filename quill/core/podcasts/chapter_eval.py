"""How closely do inferred chapters match the chapters a publisher wrote?

The measurement behind R-CHAPTERS ("measured first"): podcasts that publish
their own chapters are the test set. Hide the published list, let a finder
guess, and compare the guess with what the publisher wrote. A clue that does
not move these numbers is not kept.

Three families of number, because each one answers a different question:

* **Boundary precision, recall and F1 within a tolerance** -- "of the breaks
  we proposed, how many were real; of the real breaks, how many did we find".
  Matching is one-to-one and greedy by nearest distance, so one guess can
  never claim two real breaks. Reported at 15, 30 and 60 seconds, because a
  break thirty seconds early is a usable chapter and one five minutes early is
  not, and the gap between the three says which of those a finder produces.
* **Pk and WindowDiff** -- the standard text-segmentation error rates (lower
  is better, 0.0 is perfect). They give partial credit for a near miss that
  the tolerance-based numbers count as a plain miss, and they punish a finder
  that proposes far too many or far too few sections even when some of its
  breaks land.
* **Title overlap** -- the share of content words a proposed title shares
  with the matched published title. Reported for later work on naming, never
  as the headline: the published title is one person's wording, and a good
  inferred title can share none of its words.

The first chapter of a list nearly always starts at the opening of the
episode, and an opening is not a break somebody found, so starts inside
:data:`OPENING_MS` are left out of the boundary counts on both sides.

Pure and wx-free, strict-typed. It never reads a file or the network; the
corpus and the harness live in :mod:`quill.core.podcasts.chapter_eval_cases`
and :mod:`quill.tools.chapter_eval`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Protocol

__all__ = [
    "DEFAULT_TOLERANCE_MS",
    "OPENING_MS",
    "REPORTED_TOLERANCES_MS",
    "Aggregate",
    "BoundaryScore",
    "CaseScore",
    "Mark",
    "ToleranceSummary",
    "aggregate",
    "boundaries",
    "match_boundaries",
    "pk",
    "score_boundaries",
    "score_case",
    "title_overlap",
    "window_diff",
]

#: The headline tolerance: a break within thirty seconds of a published one is
#: one a listener would accept as the same break.
DEFAULT_TOLERANCE_MS = 30_000

#: Every tolerance a report carries, headline included.
REPORTED_TOLERANCES_MS: tuple[int, ...] = (15_000, 30_000, 60_000)

#: A start this close to zero is the episode's opening, not a break.
OPENING_MS = 1_000

#: Pk and WindowDiff are computed over the timeline in steps of this size.
#: One second is far finer than any tolerance anybody would accept, and keeps
#: an hour-long episode to 3,600 positions.
_STEP_MS = 1_000


class _Timed(Protocol):
    @property
    def start_ms(self) -> int: ...

    @property
    def title(self) -> str: ...


@dataclass(frozen=True, slots=True)
class Mark:
    """One chapter start, with its title when there is one."""

    start_ms: int
    title: str = ""


def _as_marks(items: Iterable[_Timed | int]) -> list[Mark]:
    marks: list[Mark] = []
    for item in items:
        if isinstance(item, int):
            marks.append(Mark(item))
        else:
            marks.append(Mark(int(item.start_ms), str(item.title)))
    return marks


def boundaries(items: Iterable[_Timed | int], *, opening_ms: int = OPENING_MS) -> list[Mark]:
    """The real breaks in a chapter list: sorted, de-duplicated, opening dropped."""
    seen: set[int] = set()
    kept: list[Mark] = []
    for mark in sorted(_as_marks(items), key=lambda m: m.start_ms):
        if mark.start_ms < opening_ms or mark.start_ms in seen:
            continue
        seen.add(mark.start_ms)
        kept.append(mark)
    return kept


def match_boundaries(
    reference: Sequence[int], predicted: Sequence[int], tolerance_ms: int
) -> list[tuple[int, int]]:
    """One-to-one greedy matching by nearest distance, within *tolerance_ms*.

    Returns ``(reference index, predicted index)`` pairs. Every candidate pair
    inside the tolerance is ranked by distance (ties: earlier reference, then
    earlier prediction, so the result is deterministic) and taken when neither
    side has been used yet.
    """
    pairs: list[tuple[int, int, int]] = []
    for ri, ref in enumerate(reference):
        for pi, pred in enumerate(predicted):
            distance = abs(ref - pred)
            if distance <= tolerance_ms:
                pairs.append((distance, ri, pi))
    pairs.sort()
    used_ref: set[int] = set()
    used_pred: set[int] = set()
    matches: list[tuple[int, int]] = []
    for _, ri, pi in pairs:
        if ri in used_ref or pi in used_pred:
            continue
        used_ref.add(ri)
        used_pred.add(pi)
        matches.append((ri, pi))
    matches.sort()
    return matches


def _prf(matched: int, predicted: int, reference: int) -> tuple[float, float, float]:
    """Precision, recall and F1. Two empty lists agree perfectly."""
    if predicted == 0 and reference == 0:
        return 1.0, 1.0, 1.0
    precision = matched / predicted if predicted else 0.0
    recall = matched / reference if reference else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


@dataclass(frozen=True, slots=True)
class BoundaryScore:
    """Boundary agreement at one tolerance."""

    tolerance_ms: int
    matched: int
    predicted_count: int
    reference_count: int
    precision: float
    recall: float
    f1: float
    #: Mean distance between matched breaks, in ms; 0.0 when nothing matched.
    mean_offset_ms: float
    #: The sum behind the mean, so an aggregate can weight by matches.
    total_offset_ms: int
    #: ``(reference index, predicted index)`` into the boundary lists.
    pairs: tuple[tuple[int, int], ...] = ()


def score_boundaries(
    reference: Iterable[_Timed | int],
    predicted: Iterable[_Timed | int],
    *,
    tolerance_ms: int = DEFAULT_TOLERANCE_MS,
    opening_ms: int = OPENING_MS,
) -> BoundaryScore:
    """Precision, recall, F1 and mean offset of *predicted* against *reference*."""
    ref = [m.start_ms for m in boundaries(reference, opening_ms=opening_ms)]
    pred = [m.start_ms for m in boundaries(predicted, opening_ms=opening_ms)]
    pairs = match_boundaries(ref, pred, tolerance_ms)
    total_offset = sum(abs(ref[ri] - pred[pi]) for ri, pi in pairs)
    precision, recall, f1 = _prf(len(pairs), len(pred), len(ref))
    return BoundaryScore(
        tolerance_ms=tolerance_ms,
        matched=len(pairs),
        predicted_count=len(pred),
        reference_count=len(ref),
        precision=precision,
        recall=recall,
        f1=f1,
        mean_offset_ms=total_offset / len(pairs) if pairs else 0.0,
        total_offset_ms=total_offset,
        pairs=tuple(pairs),
    )


# -- Pk and WindowDiff -----------------------------------------------------------


def _segment_ids(starts: Sequence[int], positions: int) -> list[int]:
    """Which segment each one-step position falls in."""
    cuts = sorted({s // _STEP_MS for s in starts if 0 < s // _STEP_MS < positions})
    ids: list[int] = []
    segment = 0
    cut_index = 0
    for position in range(positions):
        while cut_index < len(cuts) and cuts[cut_index] <= position:
            segment += 1
            cut_index += 1
        ids.append(segment)
    return ids


def _window_k(reference: Sequence[int], total_ms: int) -> int:
    """Half the mean reference segment length, in steps (at least one)."""
    positions = max(1, total_ms // _STEP_MS)
    segments = len({s // _STEP_MS for s in reference if 0 < s // _STEP_MS < positions}) + 1
    return max(1, round(positions / segments / 2))


def _prepare(
    reference: Iterable[_Timed | int], predicted: Iterable[_Timed | int], total_ms: int
) -> tuple[list[int], list[int], int]:
    ref = [m.start_ms for m in boundaries(reference, opening_ms=1)]
    pred = [m.start_ms for m in boundaries(predicted, opening_ms=1)]
    end = max([total_ms, *(s + _STEP_MS for s in ref), *(s + _STEP_MS for s in pred)])
    return ref, pred, max(1, end // _STEP_MS)


def pk(
    reference: Iterable[_Timed | int],
    predicted: Iterable[_Timed | int],
    total_ms: int,
    *,
    k: int | None = None,
) -> float:
    """Beeferman's Pk: how often a probe of width *k* disagrees about "same section".

    *k* is in one-second steps and defaults to the convention, half the mean
    reference segment length. 0.0 is perfect; a finder that proposes nothing
    or everything scores somewhere near 0.5.
    """
    ref, pred, positions = _prepare(reference, predicted, total_ms)
    width = k if k is not None else _window_k(ref, positions * _STEP_MS)
    if positions <= width:
        return 0.0
    ref_ids = _segment_ids(ref, positions)
    pred_ids = _segment_ids(pred, positions)
    probes = positions - width
    errors = sum(
        1
        for i in range(probes)
        if (ref_ids[i] == ref_ids[i + width]) != (pred_ids[i] == pred_ids[i + width])
    )
    return errors / probes


def window_diff(
    reference: Iterable[_Timed | int],
    predicted: Iterable[_Timed | int],
    total_ms: int,
    *,
    k: int | None = None,
) -> float:
    """Pevzner and Hearst's WindowDiff: does each window hold as many breaks?

    Stricter than :func:`pk` about a finder that puts two breaks where there is
    one. Same *k* convention; 0.0 is perfect.
    """
    ref, pred, positions = _prepare(reference, predicted, total_ms)
    width = k if k is not None else _window_k(ref, positions * _STEP_MS)
    if positions <= width:
        return 0.0
    ref_ids = _segment_ids(ref, positions)
    pred_ids = _segment_ids(pred, positions)
    probes = positions - width
    # Segment ids grow by one per break, so the breaks inside a window are the
    # difference of the ids at its two ends.
    errors = sum(
        1
        for i in range(probes)
        if (ref_ids[i + width] - ref_ids[i]) != (pred_ids[i + width] - pred_ids[i])
    )
    return errors / probes


# -- title overlap ---------------------------------------------------------------

_WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)*")

#: Function words carry nothing about what a section is about. Short on purpose.
_TITLE_STOPWORDS: frozenset[str] = frozenset(
    """a an and are as at be but by for from has have how i in is it its of on or
    our so that the their this to was we what when where who why with you your
    part section chapter episode""".split()
)


def _title_words(title: str) -> set[str]:
    return {
        w for w in _WORD.findall(title.casefold()) if w not in _TITLE_STOPWORDS and not w.isdigit()
    }


def title_overlap(predicted: str, reference: str) -> float:
    """Dice overlap of the two titles' content words, 0.0 to 1.0.

    Case-folded, function words and bare numbers dropped. Two titles with no
    content words at all score 0.0 rather than a vacuous 1.0: "Part 2" against
    "Section 2" says nothing about naming.
    """
    left = _title_words(predicted)
    right = _title_words(reference)
    if not left or not right:
        return 0.0
    return 2 * len(left & right) / (len(left) + len(right))


# -- one case, and a set ---------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CaseScore:
    """Everything measured for one episode."""

    case_id: str
    show: str
    total_ms: int
    by_tolerance: dict[int, BoundaryScore]
    pk: float
    window_diff: float
    #: Mean title overlap over the breaks matched at the headline tolerance, or
    #: ``None`` when nothing matched (no titles to compare).
    title_overlap: float | None = None

    def at(self, tolerance_ms: int = DEFAULT_TOLERANCE_MS) -> BoundaryScore:
        return self.by_tolerance[tolerance_ms]


def score_case(
    reference: Sequence[_Timed | int],
    predicted: Sequence[_Timed | int],
    total_ms: int,
    *,
    case_id: str = "",
    show: str = "",
    tolerances_ms: Sequence[int] = REPORTED_TOLERANCES_MS,
) -> CaseScore:
    """Score one episode's predicted chapters against its published ones."""
    tolerances = sorted({*tolerances_ms, DEFAULT_TOLERANCE_MS})
    by_tolerance = {
        tol: score_boundaries(reference, predicted, tolerance_ms=tol) for tol in tolerances
    }
    ref_marks = boundaries(reference)
    pred_marks = boundaries(predicted)
    headline = by_tolerance[DEFAULT_TOLERANCE_MS]
    overlaps = [
        title_overlap(pred_marks[pi].title, ref_marks[ri].title) for ri, pi in headline.pairs
    ]
    return CaseScore(
        case_id=case_id,
        show=show,
        total_ms=total_ms,
        by_tolerance=by_tolerance,
        pk=pk(reference, predicted, total_ms),
        window_diff=window_diff(reference, predicted, total_ms),
        title_overlap=sum(overlaps) / len(overlaps) if overlaps else None,
    )


@dataclass(frozen=True, slots=True)
class ToleranceSummary:
    """Micro and macro boundary agreement at one tolerance, over a set."""

    tolerance_ms: int
    matched: int
    predicted_count: int
    reference_count: int
    micro_precision: float
    micro_recall: float
    micro_f1: float
    macro_precision: float
    macro_recall: float
    macro_f1: float
    #: Mean offset over every matched break in the set (micro).
    mean_offset_ms: float


@dataclass(frozen=True, slots=True)
class Aggregate:
    """A set of cases, summarised. Micro pools the counts; macro averages cases."""

    cases: int
    by_tolerance: dict[int, ToleranceSummary] = field(default_factory=dict)
    pk: float = 0.0
    window_diff: float = 0.0
    title_overlap: float | None = None

    def at(self, tolerance_ms: int = DEFAULT_TOLERANCE_MS) -> ToleranceSummary:
        return self.by_tolerance[tolerance_ms]


def aggregate(scores: Sequence[CaseScore]) -> Aggregate:
    """Micro and macro averages over *scores*."""
    if not scores:
        return Aggregate(cases=0)
    tolerances = sorted(set.intersection(*(set(s.by_tolerance) for s in scores)))
    summaries: dict[int, ToleranceSummary] = {}
    for tol in tolerances:
        rows = [s.by_tolerance[tol] for s in scores]
        matched = sum(r.matched for r in rows)
        predicted = sum(r.predicted_count for r in rows)
        reference = sum(r.reference_count for r in rows)
        precision, recall, f1 = _prf(matched, predicted, reference)
        offset = sum(r.total_offset_ms for r in rows)
        summaries[tol] = ToleranceSummary(
            tolerance_ms=tol,
            matched=matched,
            predicted_count=predicted,
            reference_count=reference,
            micro_precision=precision,
            micro_recall=recall,
            micro_f1=f1,
            macro_precision=sum(r.precision for r in rows) / len(rows),
            macro_recall=sum(r.recall for r in rows) / len(rows),
            macro_f1=sum(r.f1 for r in rows) / len(rows),
            mean_offset_ms=offset / matched if matched else 0.0,
        )
    overlaps = [s.title_overlap for s in scores if s.title_overlap is not None]
    return Aggregate(
        cases=len(scores),
        by_tolerance=summaries,
        pk=sum(s.pk for s in scores) / len(scores),
        window_diff=sum(s.window_diff for s in scores) / len(scores),
        title_overlap=sum(overlaps) / len(overlaps) if overlaps else None,
    )
