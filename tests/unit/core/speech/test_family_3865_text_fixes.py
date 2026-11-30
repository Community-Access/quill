"""Text-handling fixes from family #3865 (#2881, #2875, #3335, #2444)."""

from __future__ import annotations

from quill.core.speech.fillers import remove_filler_words
from quill.core.speech.pronunciation import (
    PronunciationDictionary,
    PronunciationEntry,
    apply_pronunciations,
)
from quill.core.speech.text_polish import clean_markdown_text
from quill.core.speech.vocabulary import apply_custom_vocabulary


def test_comparison_operators_are_not_tags() -> None:
    out = clean_markdown_text("If x < 10 and y > 3 then go.")
    assert "10 and y" in out


def test_real_tags_and_comments_are_still_removed() -> None:
    out = clean_markdown_text("Hello <b>bold</b> world <!-- note --> end")
    assert "<" not in out and "bold" in out and "note" not in out


def test_snake_case_identifiers_survive() -> None:
    assert "my_var_name" in clean_markdown_text("Set my_var_name and other_thing to 5.")


def test_underscore_emphasis_still_strips() -> None:
    assert clean_markdown_text("this is _quite_ nice") == "this is quite nice"


def test_vocabulary_keeps_leading_quote_and_bracket() -> None:
    out = apply_custom_vocabulary('She said "quill in" loudly and (quill in) too', ["Quillin"])
    assert out == 'She said "Quillin" loudly and (Quillin) too'


def test_millimetres_and_portuguese_is_are_kept() -> None:
    assert remove_filler_words("The bolt is 5 mm long", language="en", enabled=True) == (
        "The bolt is 5 mm long"
    )
    assert "é" in remove_filler_words("Ele é medico", language="pt", enabled=True)


def test_symbol_terms_match_in_pronunciation_dictionaries() -> None:
    dictionary = PronunciationDictionary(
        id="d",
        entries=[
            PronunciationEntry(term="C++", replacement="see plus plus"),
            PronunciationEntry(term="C#", replacement="see sharp"),
            PronunciationEntry(term=".NET", replacement="dot net"),
        ],
    )
    result = apply_pronunciations("I write C++ and C# and .NET code", "piper", [dictionary])
    assert result.text == "I write see plus plus and see sharp and dot net code"


def test_whole_word_still_refuses_partial_matches() -> None:
    dictionary = PronunciationDictionary(
        id="d", entries=[PronunciationEntry(term="NATO", replacement="nay toe")]
    )
    assert apply_pronunciations("DONATOR NATO", "piper", [dictionary]).text == "DONATOR nay toe"


def test_a_network_or_disk_failure_does_not_blacklist_a_voice() -> None:
    """#3318: one DNS blip must not silently drop a paid cloud voice from later runs."""
    from pathlib import Path

    import pytest

    from quill.core.speech import document_speech as ds
    from quill.core.speech.voice_blacklist import VoiceBlacklist

    blacklist = VoiceBlacklist()

    def offline(text: str, out: Path) -> None:
        raise TimeoutError("the cloud did not answer")

    wrapped = ds._wrap_with_failure_recording(offline, "openai", "alloy", blacklist)
    with pytest.raises(TimeoutError):
        wrapped("hi", Path("ignored.wav"))
    assert not blacklist.is_blacklisted("openai", "alloy")
