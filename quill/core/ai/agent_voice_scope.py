"""Individual machine-local voice overrides without changing unrelated scopes."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from quill.core.ai.agent_preferences import VoiceRef, read_local_voices, write_local_voices

VoiceScopeKind = Literal["default", "by_engine", "by_role"]
AGENT_ANSWER_ROLE = "agent"
LOCAL_NARRATOR_ROLE = "narrator"


@dataclass(frozen=True, slots=True)
class VoiceScope:
    kind: VoiceScopeKind = "default"
    key: str = ""

    def __post_init__(self) -> None:
        if self.kind == "default":
            if self.key:
                raise ValueError("Default voice has no scope key.")
        elif (
            self.kind not in ("by_engine", "by_role") or not self.key.strip() or len(self.key) > 256
        ):
            raise ValueError("Unknown voice scope.")
        if any(ord(char) < 32 or ord(char) == 127 for char in self.key):
            raise ValueError("Voice scope contains unsupported characters.")


def voice_choice(raw: str, scope: VoiceScope) -> VoiceRef | None:
    choices = read_local_voices(raw)
    if scope.kind == "default":
        return choices.get("default")
    return choices.get(scope.kind, {}).get(scope.key)


def set_voice_choice(raw: str, scope: VoiceScope, choice: VoiceRef | None) -> str:
    choices = read_local_voices(raw)
    if scope.kind == "default":
        if choice is None:
            choices.pop("default", None)
        else:
            choices["default"] = choice
    elif scope.kind == "by_engine":
        engines = choices.setdefault("by_engine", {})
        if choice is None:
            engines.pop(scope.key, None)
        else:
            engines[scope.key] = choice
    else:
        roles = choices.setdefault("by_role", {})
        if choice is None:
            roles.pop(scope.key, None)
        else:
            roles[scope.key] = choice
    return write_local_voices(choices)


def deliver_narration(
    deliver: Callable[[Callable[[str], None]], bool],
    fallback_announce: Callable[[str], None],
) -> bool:
    """Track real delivery, including synchronous screen-reader fallback.

    The narrator is not a conversation turn. If local readback refuses to
    start AND has not spoken the fallback, the caller may announce the brief
    once. A local voice merely selected in settings does not count as delivery.
    """
    announced = False

    def fallback(message: str) -> None:
        nonlocal announced
        if not announced:
            fallback_announce(message)
            announced = True

    started = deliver(fallback)
    return started or announced
