"""Explicit, finite local voice-conversation turn taking (no microphone access).

Silence proposes the end of the captured utterance. A final transcript still
requires the existing review/submit route. The controller never starts a mic,
submits text, or reopens the microphone after leaving the session.
"""

from __future__ import annotations

from enum import StrEnum
from math import isfinite

DEFAULT_SILENCE_TENTHS = 12
MIN_SILENCE_TENTHS = 2
MAX_SILENCE_TENTHS = 100

# Release scope: keep automatic microphone-to-send flows implemented but
# unavailable until Windows microphone, playback and assistive-technology
# acceptance. This is deliberately not a saved user preference.
AUTOMATIC_VOICE_RELEASED = False


def automatic_voice_released() -> bool:
    return AUTOMATIC_VOICE_RELEASED


def valid_silence_tenths(value: object) -> bool:
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and MIN_SILENCE_TENTHS <= value <= MAX_SILENCE_TENTHS
    )


def normalize_silence_tenths(value: object) -> int:
    if isinstance(value, int) and valid_silence_tenths(value):
        return value
    return DEFAULT_SILENCE_TENTHS


def valid_silence_seconds(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and MIN_SILENCE_TENTHS / 10 <= value <= MAX_SILENCE_TENTHS / 10
        and isfinite(value)
    )


class VoiceTurnState(StrEnum):
    OFF = "off"
    READY = "ready"
    LISTENING = "listening"
    REVIEW = "review"
    WAITING = "waiting"
    SPEAKING = "speaking"
    PAUSED = "paused"


class VoiceTurns:
    def __init__(self, silence_seconds: float = DEFAULT_SILENCE_TENTHS / 10) -> None:
        if not valid_silence_seconds(silence_seconds):
            raise ValueError("Silence must be within the supported range.")
        self.silence_seconds = silence_seconds
        self.state = VoiceTurnState.OFF
        self.generation = 0
        self._heard = False

    def enable(self) -> None:
        if self.state is VoiceTurnState.OFF:
            self.state = VoiceTurnState.READY
            self.generation += 1

    def start_listening(self) -> int | None:
        if self.state is not VoiceTurnState.READY:
            return None
        self.generation += 1
        self.state = VoiceTurnState.LISTENING
        self._heard = False
        return self.generation

    def speech_heard(self, generation: int) -> None:
        if generation == self.generation and self.state is VoiceTurnState.LISTENING:
            self._heard = True

    def silence(self, generation: int, seconds: float) -> bool:
        if not self._heard or not isfinite(seconds) or seconds < self.silence_seconds:
            return False
        return self.end_turn(generation)

    def end_turn(self, generation: int) -> bool:
        if generation != self.generation or self.state is not VoiceTurnState.LISTENING:
            return False
        self.state = VoiceTurnState.REVIEW
        return True

    def submitted(self) -> bool:
        if self.state is not VoiceTurnState.REVIEW:
            return False
        self.state = VoiceTurnState.WAITING
        return True

    def begin_reply(self, generation: int) -> bool:
        if generation != self.generation or self.state is not VoiceTurnState.WAITING:
            return False
        self.state = VoiceTurnState.SPEAKING
        return True

    def reply_done(self, generation: int) -> bool:
        if generation != self.generation or self.state is not VoiceTurnState.SPEAKING:
            return False
        self.state = VoiceTurnState.READY
        return True

    def hold(self) -> bool:
        """True means the delivery adapter must stop active playback/capture."""
        if self.state is VoiceTurnState.OFF:
            return False
        interrupt = self.state in (VoiceTurnState.SPEAKING, VoiceTurnState.LISTENING)
        self.generation += 1
        self.state = VoiceTurnState.PAUSED
        return interrupt

    def resume(self) -> bool:
        if self.state is not VoiceTurnState.PAUSED:
            return False
        self.state = VoiceTurnState.READY
        return True

    def end(self) -> None:
        self.generation += 1
        self.state = VoiceTurnState.OFF
        self._heard = False
