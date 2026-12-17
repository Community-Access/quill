"""The chapter-finding scorer, on hand-built cases whose answers are worked out by hand."""

from __future__ import annotations

import pytest

from quill.core.podcasts.chapter_eval import (
    DEFAULT_TOLERANCE_MS,
    Mark,
    aggregate,
    boundaries,
    match_boundaries,
    pk,
    score_boundaries,
    score_case,
    title_overlap,
    window_diff,
)
from quill.core.podcasts.chapters import PodcastChapter

MIN = 60_000


# -- boundaries ------------------------------------------------------------------


def test_boundaries_drop_the_opening_sort_and_deduplicate() -> None:
    marks = boundaries([Mark(300_000, "b"), Mark(0, "open"), Mark(120_000, "a"), 300_000])
    assert [m.start_ms for m in marks] == [120_000, 300_000]
    assert marks[1].title == "b"  # the first of a duplicated start keeps its title


def test_a_start_inside_the_first_second_is_the_opening() -> None:
    assert boundaries([500, 1_000]) == [Mark(1_000)]


def test_boundaries_accept_podcast_chapters() -> None:
    marks = boundaries([PodcastChapter(0, "Intro"), PodcastChapter(90_000, "Topic")])
    assert marks == [Mark(90_000, "Topic")]


# -- matching --------------------------------------------------------------------


def test_matching_is_one_to_one_by_nearest_distance() -> None:
    # Two predictions near one reference: only the nearer one claims it.
    assert match_boundaries([100_000], [90_000, 105_000], 30_000) == [(0, 1)]


def test_matching_is_greedy_globally_not_left_to_right() -> None:
    # Left to right, the reference at 100 s would claim the guess at 118 s.
    # The reference at 130 s is nearer to it, so globally it is theirs.
    assert match_boundaries([100_000, 130_000], [118_000], 30_000) == [(1, 0)]


def test_matching_respects_the_tolerance_edge() -> None:
    assert match_boundaries([100_000], [130_000], 30_000) == [(0, 0)]
    assert match_boundaries([100_000], [130_001], 30_000) == []


# -- precision, recall, F1 -------------------------------------------------------


def test_perfect_prediction() -> None:
    ref = [0, 5 * MIN, 12 * MIN, 20 * MIN]
    s = score_boundaries(ref, ref)
    assert (s.precision, s.recall, s.f1) == (1.0, 1.0, 1.0)
    assert s.mean_offset_ms == 0.0
    assert (s.predicted_count, s.reference_count) == (3, 3)


def test_half_right_with_an_offset() -> None:
    ref = [0, 5 * MIN, 12 * MIN, 20 * MIN]
    pred = [0, 5 * MIN + 10_000, 15 * MIN]
    s = score_boundaries(ref, pred, tolerance_ms=30_000)
    assert s.matched == 1
    assert s.precision == pytest.approx(1 / 2)
    assert s.recall == pytest.approx(1 / 3)
    assert s.f1 == pytest.approx(2 * (1 / 2) * (1 / 3) / (1 / 2 + 1 / 3))
    assert s.mean_offset_ms == 10_000


def test_tolerance_widens_what_counts() -> None:
    ref = [0, 10 * MIN]
    pred = [0, 10 * MIN + 45_000]
    assert score_boundaries(ref, pred, tolerance_ms=30_000).f1 == 0.0
    assert score_boundaries(ref, pred, tolerance_ms=60_000).f1 == 1.0


def test_no_prediction_scores_zero_not_an_error() -> None:
    s = score_boundaries([0, 5 * MIN, 10 * MIN], [])
    assert (s.precision, s.recall, s.f1) == (0.0, 0.0, 0.0)


def test_two_empty_lists_agree() -> None:
    s = score_boundaries([0], [0])
    assert s.f1 == 1.0


# -- Pk and WindowDiff -----------------------------------------------------------


def test_pk_and_window_diff_are_zero_for_a_perfect_answer() -> None:
    ref = [0, 10 * MIN, 20 * MIN]
    assert pk(ref, ref, 30 * MIN) == 0.0
    assert window_diff(ref, ref, 30 * MIN) == 0.0


def test_pk_counts_probes_that_disagree() -> None:
    # 100 s episode, one true break at 50 s, none predicted; k = 2 steps given.
    # Probes i in [0, 98): the reference says "different section" for i = 48, 49.
    assert pk([0, 50_000], [0], 100_000, k=2) == pytest.approx(2 / 98)
    assert window_diff([0, 50_000], [0], 100_000, k=2) == pytest.approx(2 / 98)


def test_window_diff_punishes_a_doubled_break_more_than_pk() -> None:
    # Truth: one break at 50 s. Prediction: breaks at 50 s and 51 s; k = 4.
    # Pk only asks "same section or not", so it errs once (the probe from 50 s,
    # which crosses only the extra break). WindowDiff counts breaks, so it also
    # errs on the three probes that cross both.
    ref = [0, 50_000]
    pred = [0, 50_000, 51_000]
    assert pk(ref, pred, 100_000, k=4) == pytest.approx(1 / 96)
    assert window_diff(ref, pred, 100_000, k=4) == pytest.approx(4 / 96)


def test_default_k_is_half_the_mean_reference_segment() -> None:
    # Two 50 s segments: k = 25 steps. A break 10 s late leaves 10 bad probes.
    value = pk([0, 50_000], [0, 60_000], 100_000)
    assert value == pytest.approx(20 / 75)


def test_a_prediction_with_no_breaks_is_far_from_perfect() -> None:
    ref = [0, 10 * MIN, 20 * MIN, 30 * MIN]
    assert pk(ref, [0], 40 * MIN) > 0.3


# -- titles ----------------------------------------------------------------------


def test_title_overlap_is_case_folded_content_words() -> None:
    assert title_overlap("Keeping BEES in the city", "City bees") == pytest.approx(2 * 2 / (3 + 2))


def test_title_overlap_ignores_function_words_and_numbers() -> None:
    assert title_overlap("Part 2", "Section 2") == 0.0
    assert title_overlap("the and of", "the") == 0.0


def test_title_overlap_of_unrelated_titles_is_zero() -> None:
    assert title_overlap("Battery care", "Mesh routers") == 0.0


# -- one case and a set ----------------------------------------------------------


def test_score_case_reports_every_tolerance_and_title_overlap() -> None:
    ref = [Mark(0, "Intro"), Mark(5 * MIN, "Garden bees"), Mark(12 * MIN, "Compost")]
    pred = [Mark(0, "so"), Mark(5 * MIN + 20_000, "bees and honey"), Mark(16 * MIN, "x")]
    s = score_case(ref, pred, 20 * MIN, case_id="c", show="Show")
    assert set(s.by_tolerance) == {15_000, 30_000, 60_000}
    assert s.at(15_000).matched == 0
    assert s.at(30_000).matched == 1
    assert s.title_overlap == pytest.approx(2 * 1 / (2 + 2))
    assert 0.0 < s.pk < 1.0


def test_score_case_without_a_match_has_no_title_score() -> None:
    s = score_case([0, 5 * MIN, 10 * MIN], [0], 15 * MIN)
    assert s.title_overlap is None


def test_aggregate_micro_pools_counts_and_macro_averages_cases() -> None:
    # Case A: 2 published breaks, both found. Case B: 2 published, 4 proposed, 0 found.
    a = score_case([0, 5 * MIN, 10 * MIN], [0, 5 * MIN, 10 * MIN], 15 * MIN, show="A")
    b = score_case([0, 5 * MIN, 10 * MIN], [0, 2 * MIN, 3 * MIN, 7 * MIN, 13 * MIN], 15 * MIN)
    agg = aggregate([a, b])
    t = agg.at(DEFAULT_TOLERANCE_MS)
    assert (t.matched, t.predicted_count, t.reference_count) == (2, 6, 4)
    assert t.micro_precision == pytest.approx(2 / 6)
    assert t.micro_recall == pytest.approx(2 / 4)
    assert t.macro_f1 == pytest.approx((1.0 + 0.0) / 2)
    assert t.macro_precision == pytest.approx(0.5)
    assert agg.pk == pytest.approx((a.pk + b.pk) / 2)
    assert agg.cases == 2


def test_aggregate_of_nothing_is_empty() -> None:
    agg = aggregate([])
    assert agg.cases == 0 and agg.by_tolerance == {}


def test_aggregate_offset_is_weighted_by_matches() -> None:
    a = score_case([0, 5 * MIN], [0, 5 * MIN + 10_000], 10 * MIN)
    b = score_case([0, 5 * MIN, 8 * MIN], [0, 5 * MIN, 8 * MIN + 20_000], 10 * MIN)
    agg = aggregate([a, b])
    assert agg.at().mean_offset_ms == pytest.approx((10_000 + 0 + 20_000) / 3)
