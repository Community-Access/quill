"""Clips: marks, typed times, nudges, snapping, render range, sharing, store (PR 8)."""

from __future__ import annotations

from quill.core.podcasts import clips as c
from quill.core.podcasts.transcripts import TranscriptCue


def _clip(start: int = 1_110_000, end: int = 1_155_000) -> c.Clip:
    return c.Clip("id1", "show", "guid", "A clip", start, end)


def test_marking_says_where_and_the_length_once_both_edges_are_set() -> None:
    marks = c.ClipMarks()
    assert marks.mark_start(1_110_000) == "Clip start, 18:30"
    assert not marks.complete
    assert marks.mark_end(1_155_000) == "Clip end, 19:15, clip 45 seconds"
    assert marks.complete
    assert marks.mark_start(1_120_000).endswith("clip 35 seconds")


def test_the_start_cannot_pass_the_end_and_edges_stay_in_the_episode() -> None:
    marks = c.ClipMarks()
    marks.mark_end(10_000)
    marks.mark_start(20_000)
    assert marks.start_ms == 10_000 - c.MIN_CLIP_MS
    assert c.ClipMarks().mark_end(99_000, duration_ms=60_000) == "Clip end, 1:00"


def test_typed_times_are_places_or_relative_to_a_base() -> None:
    assert c.parse_time("18:30") == 1_110_000
    assert c.parse_time("1:02:15") == 3_735_000
    assert c.parse_time("+45s", base_ms=10_000) == 55_000
    assert c.parse_time("-10s", base_ms=5_000) == 0
    assert c.parse_time("+2m", base_ms=0) == 120_000
    assert c.parse_time("1:75") is None and c.parse_time("soon") is None


def test_nudging_speaks_the_change_and_never_crosses_edges() -> None:
    moved, said = c.nudge(_clip(), "start", -100)
    assert moved.start_ms == 1_109_900
    assert said == "Start 18:29.9, 0.1 earlier, clip 45.1 seconds"
    stuck, said = c.nudge(_clip(0, 5_000), "start", -100)
    assert stuck.start_ms == 0 and "cannot go further" in said
    crossed, _ = c.nudge(_clip(1_000, 2_000), "start", 60_000)
    assert crossed.start_ms == 2_000 - c.MIN_CLIP_MS
    capped, _ = c.nudge(_clip(0, 9_000), "end", 5_000, duration_ms=10_000)
    assert capped.end_ms == 10_000


def test_snapping_and_word_cut_checks_use_the_transcript() -> None:
    cues = [TranscriptCue(1_000, 2_000, "one two three"), TranscriptCue(3_000, 4_000, "four")]
    assert c.snap_to_word(cues, 2_400) == 2_000
    assert c.cut_into_word(cues, 1_500) and not c.cut_into_word(cues, 2_500)
    assert c.edge_words(cues, _clip(1_000, 4_000)) == ("one two three", "four")


def test_preview_save_and_post_share_one_range_and_one_filter_chain() -> None:
    render = c.ClipRender.of(_clip(10_000, 20_000), pad_ms=500, fade_ms=300, duration_ms=20_200)
    assert (render.start_ms, render.end_ms) == (9_500, 20_200)
    assert "afade=t=in" in render.audio_filter() and "afade=t=out" in render.audio_filter()
    assert c.ClipRender.of(_clip(), fade_ms=0).audio_filter() == ""
    # A fade can never be longer than half the clip.
    assert c.ClipRender.of(_clip(0, 1_000), fade_ms=5_000).fade_ms == 500


def test_the_quote_carries_credit_and_the_link_carries_the_time() -> None:
    assert c.clip_quote(_clip(), "Pod", "Ep 1", "  hello   there ") == (
        "“hello there” (Pod, Ep 1, 18:30)"
    )
    assert c.clip_link("https://e.example/ep#old", _clip()) == "https://e.example/ep#t=1110"
    assert c.clip_link("", _clip()) == ""


def test_the_store_round_trips_and_ignores_damage(tmp_path) -> None:
    path = tmp_path / "clips.json"
    store = c.ClipStore(path)
    first = store.add(_clip())
    store.add(c.Clip("id2", "show", "other", "x", 0, 1_000))
    again = c.ClipStore(path)
    assert [x.id for x in again.for_episode("show", "guid")] == [first.id]
    again.remove("id1")
    assert c.ClipStore(path).for_episode("show", "guid") == []
    path.write_text("{not json", encoding="utf-8")
    assert c.ClipStore(path).clips == []
