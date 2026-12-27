"""Local agent capture: generation-bound previews and a final draft candidate.

The existing offline recorder/transcriber adapters feed this contract. It
doesn't access a microphone, provider, storage or composer. Capture callbacks
are delivered on the owning UI thread. Nothing here submits a command.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from quill.core.ai.voice_commands import (
    APPROVAL_COMMANDS,
    VoiceCommand,
    VoiceIntent,
    parse_voice_command,
)


class CaptureState(StrEnum):
    IDLE = "idle"
    RECORDING = "recording"
    FINALIZING = "finalizing"


class CaptureRoute(StrEnum):
    DRAFT = "draft"
    REVIEW = "review"
    SEND = "send"
    COMMAND = "command"


@dataclass(frozen=True, slots=True)
class ComposerTarget:
    identity: object
    revision: int
    pending_approval: object | None = None

    def same_as(self, other: ComposerTarget) -> bool:
        return (
            self.identity is other.identity
            and self.revision == other.revision
            and self.pending_approval is other.pending_approval
        )


@dataclass(frozen=True, slots=True)
class CaptureResult:
    route: CaptureRoute
    text: str
    intent: VoiceIntent | None = None


def local_engine_candidates(language: str) -> tuple[str, ...]:
    """English Nemotron streams locally; multilingual dictation uses Whisper."""
    code = language.casefold().replace("_", "-")
    if code == "en" or code.startswith("en-"):
        return ("nemotron", "whispercpp")
    return ("whispercpp",)


class VoiceCapture:
    """One explicit capture; cancellation invalidates all older callbacks."""

    def __init__(self) -> None:
        self.state = CaptureState.IDLE
        self.generation = 0
        self.target: ComposerTarget | None = None
        self.partial = ""
        self.voice_mode = False
        self._send_on_release = False
        self._released = False
        self._aliases: Mapping[str, VoiceCommand] = {}

    def start(
        self,
        target: ComposerTarget,
        *,
        voice_mode: bool = False,
        send_on_release: bool = False,
        aliases: Mapping[str, VoiceCommand] | None = None,
    ) -> int | None:
        if self.state is not CaptureState.IDLE:
            return None
        self.generation += 1
        self.target = target
        self.voice_mode = voice_mode
        self._send_on_release = send_on_release
        self._released = False
        self._aliases = dict(aliases or {})
        self.partial = ""
        self.state = CaptureState.RECORDING
        return self.generation

    def preview(self, number: int, text: str, *, target: ComposerTarget) -> str | None:
        if (
            number != self.generation
            or self.state is not CaptureState.RECORDING
            or self.target is None
            or not self.target.same_as(target)
        ):
            return None
        self.partial = text
        return text

    def finish(self, number: int, *, released: bool = False) -> bool:
        if number != self.generation or self.state is not CaptureState.RECORDING:
            return False
        self.state = CaptureState.FINALIZING
        self._released = released
        return True

    def cancel(self) -> None:
        self.generation += 1
        self.target = None
        self.partial = ""
        self._aliases = {}
        self.state = CaptureState.IDLE

    def final(self, number: int, text: str, *, target: ComposerTarget) -> CaptureResult | None:
        if (
            number != self.generation
            or self.state is not CaptureState.FINALIZING
            or self.target is None
        ):
            return None
        same = self.target.same_as(target)
        intent = parse_voice_command(text, voice_mode=self.voice_mode, aliases=self._aliases)
        if (
            not same
            or (
                self.target.pending_approval is not None
                and intent.command is not VoiceCommand.NEXT_QUESTION
            )
            or intent.command in APPROVAL_COMMANDS
            or intent.command in (VoiceCommand.SEND, VoiceCommand.STEER, VoiceCommand.UNDO_TURN)
        ):
            route = CaptureRoute.REVIEW
        elif intent.command is not VoiceCommand.DICTATE:
            route = CaptureRoute.COMMAND
        elif self._send_on_release and self._released:
            route = CaptureRoute.SEND
        else:
            route = CaptureRoute.DRAFT
        self.cancel()
        return CaptureResult(route, text, intent) if text.strip() else None
