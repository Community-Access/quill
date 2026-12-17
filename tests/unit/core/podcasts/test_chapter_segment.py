"""Tier 3's segmenter: depth-ordered thinning and the pause clue (#4464)."""

from __future__ import annotations

from quill.core.podcasts import chapter_segment
from quill.core.podcasts.chapter_inference import (
    PAUSE_MS,
    TimedCue,
    parse_timed_cues,
    segment_transcript,
    segment_with_evidence,
)
from quill.core.podcasts.chapter_segment import pause_clues

# -- end times are kept, because the pause clue reads them ---------------------


def test_webvtt_keeps_each_cue_s_end() -> None:
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:04.500\nhello\n\n00:05.000 --> 00:07.250\nthere\n"
    cues = parse_timed_cues(vtt)
    assert [(c.start_ms, c.end_ms) for c in cues] == [(1_000, 4_500), (5_000, 7_250)]


def test_srt_keeps_each_cue_s_end() -> None:
    srt = "1\n00:00:01,000 --> 00:00:04,000\none\n\n2\n00:00:09,000 --> 00:00:10,000\ntwo\n"
    cues = parse_timed_cues(srt)
    assert [(c.start_ms, c.end_ms) for c in cues] == [(1_000, 4_000), (9_000, 10_000)]


def test_json_keeps_end_time() -> None:
    raw = '{"segments": [{"startTime": 1.5, "endTime": 3.25, "body": "hi"}]}'
    assert [(c.start_ms, c.end_ms) for c in parse_timed_cues(raw)] == [(1_500, 3_250)]


def test_a_timing_line_without_an_end_still_gives_the_start() -> None:
    cues = parse_timed_cues("WEBVTT\n\n00:00:02.000 -->\nhello\n")
    assert [(c.start_ms, c.end_ms) for c in cues] == [(2_000, 0)]


def test_the_end_time_is_not_part_of_a_cue_s_identity() -> None:
    assert TimedCue(1_000, "hello", 4_000) == TimedCue(1_000, "hello")


# -- the pause clue --------------------------------------------------------------


def test_a_pause_of_two_seconds_is_a_clue() -> None:
    rows = [
        TimedCue(0, "one", 4_000),
        TimedCue(5_000, "two", 9_000),
        TimedCue(9_000 + PAUSE_MS, "three", 12_000),
    ]
    assert pause_clues(rows) == [0.0, 0.0, 1.0]


def test_an_unknown_end_is_never_a_pause() -> None:
    rows = [TimedCue(0, "one"), TimedCue(60_000, "two"), TimedCue(120_000, "three")]
    assert pause_clues(rows) == [0.0, 0.0, 0.0]


def _soft_handover(*, pause_at: int | None) -> list[TimedCue]:
    """Two topics that blur into each other for 80 s around 600 s."""
    bees = "bees hive honey queen pollen nectar swarm colony".split()
    soil = "soil clay loam drainage lime humus texture tilth".split()
    cues: list[TimedCue] = []
    for i in range(240):
        start = i * 5_000
        words = bees if start < 600_000 else soil
        if 560_000 <= start < 640_000:
            words = bees[:4] + soil[:4]
        text = " ".join(words[(i + k) % len(words)] for k in range(5))
        # Lines run to 4.8 s, leaving a 0.2 s breath; the pause is 3 s of quiet.
        end = start + 4_800
        if pause_at is not None and start + 5_000 == pause_at:
            end = start + 2_000
        cues.append(TimedCue(start, text, end))
    return cues


def test_a_pause_pulls_the_break_onto_itself() -> None:
    found = segment_transcript(_soft_handover(pause_at=600_000), total_ms=1_200_000)
    assert [c.start_ms for c in found] == [0, 600_000]


def test_without_end_times_the_finder_still_finds_the_change() -> None:
    plain = [TimedCue(c.start_ms, c.text) for c in _soft_handover(pause_at=600_000)]
    found = segment_transcript(plain, total_ms=1_200_000)
    assert len(found) == 2
    assert abs(found[1].start_ms - 600_000) <= 60_000


def test_a_pause_alone_does_not_invent_a_chapter() -> None:
    # One subject for twenty minutes, with long pauses everywhere: flat
    # cohesion still means no chapters.
    cues = [
        TimedCue(i * 15_000, "compost soil garden seedling water", i * 15_000 + 5_000)
        for i in range(80)
    ]
    assert segment_transcript(cues, total_ms=80 * 15_000) == []


def test_the_margin_stays_in_range_with_pauses() -> None:
    found = segment_with_evidence(_soft_handover(pause_at=600_000), total_ms=1_200_000)
    assert 0.0 < found.cohesion_margin <= 0.5


# -- depth-ordered thinning ------------------------------------------------------


def _rows_at(*starts: int) -> list[TimedCue]:
    return [TimedCue(s, "x") for s in starts]


def test_depth_thinning_keeps_the_deeper_of_two_close_breaks() -> None:
    rows = _rows_at(0, 300_000, 360_000, 900_000)
    # A shallow wobble at 300 s, the real break a minute later.
    candidates = [(1, 0.05), (2, 0.40)]
    deep = chapter_segment._thin_by_depth(rows, candidates, 1_200_000, 180_000, 60)
    early = chapter_segment._thin_in_order(rows, candidates, 1_200_000, 180_000, 60)
    assert deep.starts == [0, 360_000]
    assert deep.depths == [0.40]
    assert early.starts == [0, 300_000]


def test_depth_thinning_keeps_clear_of_the_opening_and_the_end() -> None:
    rows = _rows_at(0, 60_000, 600_000, 1_150_000)
    candidates = [(1, 0.9), (2, 0.1), (3, 0.9)]
    kept = chapter_segment._thin_by_depth(rows, candidates, 1_200_000, 180_000, 60)
    assert kept.starts == [0, 600_000]


def test_depth_thinning_respects_the_chapter_cap() -> None:
    rows = _rows_at(*(i * 200_000 for i in range(10)))
    candidates = [(i, 0.1 * i) for i in range(1, 10)]
    kept = chapter_segment._thin_by_depth(rows, candidates, 0, 180_000, 4)
    assert len(kept.starts) == 4
    assert kept.starts == sorted(kept.starts)


def test_malformed_json_times_do_not_lose_valid_speech_or_make_pauses() -> None:
    # An overflow, a boolean, or a backwards end must not invent a gap. A bad
    # start has no position at all, so skip that line and keep the rest.
    raw = """{"segments": [
        {"start": 0, "end": NaN, "text": "a"},
        {"start": 5, "end": Infinity, "text": "b"},
        {"start": 10, "end": 1e308, "text": "c"},
        {"start": 15, "end": true, "text": "d"},
        {"start": 20, "end": 19, "text": "e"},
        {"start": true, "end": 25, "text": "f"},
        {"start": Infinity, "end": 30, "text": "g"},
        {"start": 31, "end": 32, "text": null},
        {"start": 35, "end": 37, "text": "h"}
    ]}"""
    rows = parse_timed_cues(raw)
    assert [(c.start_ms, c.text, c.end_ms) for c in rows] == [
        (0, "a", 0),
        (5_000, "b", 0),
        (10_000, "c", 0),
        (15_000, "d", 0),
        (20_000, "e", 0),
        (35_000, "h", 37_000),
    ]
    assert not any(pause_clues(rows))


def test_bad_end_token_does_not_hide_the_start_or_supply_a_pause() -> None:
    for bad_end in ("00:02.500oops", "00:02.5001", "00:65.000", "00:00.500"):
        rows = parse_timed_cues(
            f"00:01.000 --> {bad_end}\nfirst\n\n00:08.000 --> 00:09.000 align:start\nlast"
        )
        assert [(c.start_ms, c.end_ms) for c in rows] == [(1_000, 0), (8_000, 9_000)]
        assert not any(pause_clues(rows))


def test_a_limit_below_two_does_not_offer_an_unusable_list() -> None:
    for limit in (0, 1):
        assert not segment_transcript(_soft_handover(pause_at=600_000), max_chapters=limit)
