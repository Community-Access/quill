"""#3353: the shared transcript reader keeps timing, tags and markup out of the text."""

from __future__ import annotations

from quill.core.speech.reuse_core import parse_transcript

_VTT = """WEBVTT

NOTE this block is a comment
and so is this line

STYLE
::cue { color: red }

00:04.000 --> 00:08.000 align:start
<v Alice>Hello <i>there</i>

1
00:00:09.000 --> 00:00:12.500
Second cue
"""


def test_short_form_timing_notes_styles_and_inline_tags_are_removed() -> None:
    text = parse_transcript(_VTT.encode(), "text/vtt")
    assert text == "Hello there\nSecond cue"


def test_a_webvtt_body_is_read_whatever_the_declared_type() -> None:
    assert parse_transcript(_VTT.encode(), "text/plain") == "Hello there\nSecond cue"


def test_webvtt_in_a_longer_mime_type_is_read_as_cues() -> None:
    assert parse_transcript(_VTT.encode(), "text/webvtt; charset=utf-8").startswith("Hello")


def test_html_transcripts_lose_their_markup() -> None:
    html = b"<html><body><p>First &amp; second</p><p>Third</p></body></html>"
    assert parse_transcript(html, "text/html") == "First & second\nThird"


def test_a_cue_that_merely_starts_with_note_is_kept() -> None:
    vtt = b"WEBVTT\n\n00:01.000 --> 00:02.000\nNOTE the date\n"
    assert parse_transcript(vtt, "text/vtt") == "NOTE the date"
