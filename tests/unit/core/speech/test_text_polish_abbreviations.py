"""TTS polish keeps sentence-final words that look like abbreviations (#2627)."""

from __future__ import annotations

import pytest

from quill.core.speech.text_polish import polish_for_tts


def test_a_sentence_ending_in_no_keeps_its_word_and_its_stop() -> None:
    text = "She asked if he agreed. He said no. Then he left. Wait a min. Set it to the max."
    assert polish_for_tts(text) == text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Table no. 4 is wrong.", "Table number 4 is wrong."),
        ("See fig. 3.", "See figure 3."),
        ("Read vol. 2 first.", "Read volume 2 first."),
        ("Dr. Smith met Mr. Jones.", "Doctor Smith met Mister Jones."),
    ],
)
def test_real_abbreviations_still_expand(text: str, expected: str) -> None:
    assert polish_for_tts(text) == expected


def test_milliseconds_are_not_read_as_miss_and_etc_keeps_its_stop() -> None:
    """#3377: titles are case-sensitive and a sentence-ending 'etc.' keeps its stop."""
    out = polish_for_tts("It took 20 ms. Then Dr. Who. See etc. Next")
    assert "20 ms." in out and "Doctor Who" in out
    assert "et cetera. Next" in out
    assert polish_for_tts("Ms. Lee spoke.") == "Miss Lee spoke."
    assert polish_for_tts("red, blue etc. and more") == "red, blue et cetera and more"


def test_a_bare_br_breaks_the_line_in_html_text() -> None:
    """#3374: <br> is a void tag with no end tag, so the break comes at the start tag."""
    from quill.core.speech.text_polish import _sections_from_html, _TextCollector

    collector = _TextCollector()
    collector.feed("<p>Line one<br>line two<br/>line three</p>")
    assert collector.result() == "Line one\nline two\nline three\n"
    assert _sections_from_html("<h1>T</h1><p>a<br>b<br/>c</p>")[0].text == "a\nb\nc"
