"""Conversational skip phrases in the media player's voice commands (#4697 row 26).

"Fast forward 45 seconds" and "skip forward a minute" both used to skip the
default 30 seconds: the first never reached the amount, and "a" was not a number.
"""

from __future__ import annotations

import pytest

from quill.core.media.voice import VoiceIntent, parse_voice_command


@pytest.mark.parametrize(
    ("phrase", "milliseconds"),
    [
        ("fast forward 45 seconds", 45_000),
        ("skip forward a minute", 60_000),
        ("fast forward an hour", 3_600_000),
        ("rewind a minute", -60_000),
        ("go back a minute", -60_000),
        ("forward 45", 45_000),
    ],
)
def test_the_spoken_amount_is_the_skip(phrase: str, milliseconds: int) -> None:
    assert parse_voice_command(phrase) == VoiceIntent("skip", milliseconds)


@pytest.mark.parametrize(
    ("phrase", "intent"),
    [
        ("fast forward", VoiceIntent("skip", 30_000)),
        ("skip ahead a bit", VoiceIntent("skip", 30_000)),
        ("skip back 10 seconds", VoiceIntent("skip", -10_000)),
        ("sleep in a minute", VoiceIntent("sleep", 1)),
        ("sleep in 20", VoiceIntent("sleep", 20)),
    ],
)
def test_the_original_meanings_are_unchanged(phrase: str, intent: VoiceIntent) -> None:
    assert parse_voice_command(phrase) == intent
