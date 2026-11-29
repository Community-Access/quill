"""The Chapter List's rows and verbs, without a window (Podcast PR 5)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.podcasts import chapter_list as cl


def _chapters() -> list[SimpleNamespace]:
    return [
        SimpleNamespace(title="Intro", start_ms=0),
        SimpleNamespace(title="Listener mail", start_ms=754_000, source="publisher"),
        SimpleNamespace(title="Interview", start_ms=1_144_000, url="https://x.example/i"),
    ]


def test_rows_end_where_the_next_starts_and_the_last_at_the_length() -> None:
    rows = cl.chapter_bounds(_chapters(), 2_000_000)
    assert [(r.start_ms, r.end_ms) for r in rows] == [
        (0, 754_000),
        (754_000, 1_144_000),
        (1_144_000, 2_000_000),
    ]
    unknown = cl.chapter_bounds(_chapters(), 0)
    assert unknown[-1].length_ms == 0


def test_a_row_reads_title_first_then_time_length_place_and_marks() -> None:
    rows = cl.chapter_bounds(_chapters(), 2_000_000)
    assert cl.row_text(rows[1]) == "Listener mail, 12:34, 6 minutes 30 seconds, 2 of 3"
    assert cl.row_text(rows[1], playing=True, heard=True).endswith("2 of 3, playing, heard")
    assert cl.row_text(cl.chapter_bounds(_chapters())[2]) == "Interview, 19:04, 3 of 3"


def test_type_to_jump_wraps_and_ignores_case() -> None:
    rows = cl.chapter_bounds(_chapters(), 2_000_000)
    assert cl.find_by_prefix(rows, "inter") == 2
    assert cl.find_by_prefix(rows, "in", after=0) == 2
    assert cl.find_by_prefix(rows, "in", after=2) == 0
    assert cl.find_by_prefix(rows, "zzz") == -1


def test_link_prefers_the_chapters_own_then_the_episode_at_the_time() -> None:
    rows = cl.chapter_bounds(_chapters(), 2_000_000)
    ch = _chapters()
    assert cl.chapter_link("https://e.example/ep#old", rows[1], ch[1]) == (
        "https://e.example/ep#t=754"
    )
    assert cl.chapter_link("https://e.example/ep", rows[2], ch[2]) == "https://x.example/i"
    assert cl.chapter_link("", rows[1], ch[1]) == ""


def test_details_name_source_and_say_when_the_length_is_unknown() -> None:
    rows = cl.chapter_bounds(_chapters(), 2_000_000)
    text = cl.details_text(rows[1], _chapters()[1])
    assert "Start: 12:34" in text and "Source: published by the podcast" in text
    assert "End and length: not known" in cl.details_text(cl.chapter_bounds(_chapters())[2])


def test_a_bounded_play_stops_or_loops_at_the_end() -> None:
    rows = cl.chapter_bounds(_chapters(), 2_000_000)
    once = cl.ChapterSession()
    assert once.play_only(rows[1]) == 754_000
    assert once.tick(800_000) == ""
    assert once.tick(1_144_000) == "stop" and once.range is None
    again = cl.ChapterSession()
    again.play_only(rows[1], loop=True)
    assert again.tick(1_200_000) == "loop" and again.range is not None


def test_playing_past_a_chapter_marks_it_heard_and_replay_clamps() -> None:
    rows = cl.chapter_bounds(_chapters(), 2_000_000)
    session = cl.ChapterSession()
    session.note_position(rows, 800_000)
    assert session.heard == {0}
    session.mark_heard([0], False)
    assert session.heard == set()
    assert session.replay_target(10_000) == 0 and session.replay_target(100_000) == 70_000
