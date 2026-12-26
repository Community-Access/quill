"""Explicit, finite local voice-conversation turn taking (no microphone access).

Silence proposes the end of the captured utterance. A final transcript still
requires the existing review/submit route. The controller never starts a mic,
submits text, or reopens the microphone after leaving the session.
"""

from __future__ import annotations

from enum import StrEnum
from math import isfinite


class VoiceTurnState(StrEnum):
    OFF = "off"
    READY = "ready"
    LISTENING = "listening"
    REVIEW = "review"
    WAITING = "waiting"
    SPEAKING = "speaking"
    PAUSED = "paused"


class VoiceTurns:
    def __init__(self, silence_seconds: float = 1.2) -> None:
        if not isfinite(silence_seconds) or not 0.2 <= silence_seconds <= 10:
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
