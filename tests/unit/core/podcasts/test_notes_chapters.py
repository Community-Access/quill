"""Chapter headers in show notes (Podcast PR 4)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.podcasts.notes_chapters import (
    apply_chapter_headers,
    chapter_header,
    chapter_signature,
)
from quill.core.podcasts.notes_render import render_notes


def _ch(ms: int, title: str) -> SimpleNamespace:
    return SimpleNamespace(start_ms=ms, title=title)


def test_header_is_title_first_then_time() -> None:
    assert chapter_header("Listener mail", 754_000) == "Listener mail, 12:34"
    assert chapter_header("", 0) == "Untitled, 0:00"
    assert chapter_header("Long", 3_725_000) == "Long, 1:02:05"


def test_rows_become_headers_and_the_publishers_row_is_dropped() -> None:
    doc = render_notes("<p>Welcome.</p><p>12:34 - Listener mail</p><p>Mail text.</p>")
    out = apply_chapter_headers(doc, [_ch(754_000, "Listener mail")])
    assert out.text == "Welcome.\nListener mail, 12:34\nMail text."
    assert [h.text for h in out.headings] == ["Listener mail, 12:34"]
    assert out.timestamps and out.timestamps[0].ms == 754_000


def test_a_row_saying_more_than_the_title_keeps_the_rest() -> None:
    doc = render_notes("<p>[5:00] Interview: Jane on her new book</p>")
    out = apply_chapter_headers(doc, [_ch(300_000, "Interview")])
    assert out.text == "Interview, 5:00\nInterview: Jane on her new book"


def test_a_row_with_a_link_is_kept_whole_under_its_header() -> None:
    doc = render_notes('<p>5:00 <a href="https://e.example/x">Interview</a></p>')
    out = apply_chapter_headers(doc, [_ch(300_000, "Interview")])
    assert out.text == "Interview, 5:00\n5:00 Interview"
    assert out.link_count == 1


def test_rows_that_match_no_chapter_and_no_chapters_change_nothing() -> None:
    doc = render_notes("<p>9:00 Elsewhere</p>")
    assert apply_chapter_headers(doc, [_ch(300_000, "Interview")]) is doc
    assert apply_chapter_headers(doc, []) is doc


def test_a_chapter_is_claimed_once_and_times_match_within_two_seconds() -> None:
    doc = render_notes("<p>5:01 Interview</p><p>5:00 Interview again</p>")
    out = apply_chapter_headers(doc, [_ch(300_000, "Interview")])
    assert out.text.count("Interview, 5:00") == 1
    assert "5:00 Interview again" in out.text


def test_signature_ignores_duplicates_and_order() -> None:
    a = chapter_signature([_ch(2, "b"), _ch(1, "a"), _ch(1, "dup")])
    assert a == ((1, "a"), (2, "b"))
