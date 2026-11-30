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
