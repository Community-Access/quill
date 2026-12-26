"""One opted-in release candidate bound to the exact text-only session and draft."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from quill.core.ai.conversation_model import ConversationModel
from quill.core.ai.voice_capture import CaptureResult, CaptureRoute, ComposerTarget
from quill.core.ai.voice_commands import VoiceCommand


@dataclass(frozen=True, slots=True)
class ReleaseTarget:
    model: ConversationModel
    draft: ComposerTarget
    service: object
    connection: str


class ReleaseSend:
    """No permission, local command, action-capable runner or provider route here."""

    def __init__(
        self,
        *,
        current: Callable[[], ReleaseTarget | None],
        submit_text: Callable[[str], bool],
    ) -> None:
        self._current = current
        self._submit_text = submit_text
        self._consented_model: ConversationModel | None = None
        self._armed: ReleaseTarget | None = None
        self._unsubscribe: Callable[[], None] | None = None

    @property
    def enabled(self) -> bool:
        return self._consented_model is not None

    def enabled_for(self, model: ConversationModel) -> bool:
        return self._consented_model is model

    def enable(self, model: ConversationModel) -> None:
        self.clear()
        self._consented_model = model

    def disable(self) -> None:
        self.clear()
        self._consented_model = None

    @property
    def armed(self) -> bool:
        return self._armed is not None

    def clear(self) -> None:
        unsubscribe, self._unsubscribe = self._unsubscribe, None
        if unsubscribe is not None:
            unsubscribe()
        self._armed = None

    def arm(self) -> bool:
        self.clear()
        if not self.enabled:
            return False
        try:
            target = self._current()
        except Exception:  # noqa: BLE001 - inaccessible or destroyed native target
            return False
        if target is None or not self.enabled_for(target.model):
            return False
        if target.draft.pending_approval is not None:
            return False
        self._armed = target
        # Any model change, including idle -> working -> idle or a brief
        # pending approval, invalidates the captured request.
        self._unsubscribe = target.model.subscribe(lambda _: self.clear())
        return True

    def submit(self, result: CaptureResult) -> bool:
        expected = self._armed
        self.clear()  # consume regardless of outcome, before possible reentry
        if (
            not self.enabled
            or expected is None
            or result.route is not CaptureRoute.SEND
            or result.intent is None
            or result.intent.command is not VoiceCommand.DICTATE
            or result.intent.text != result.text
            or not result.text.strip()
            or _looks_like_action(result.text)
        ):
            return False
        try:
            now = self._current()
        except Exception:  # noqa: BLE001
            return False
        if (
            now is None
            or now.model is not expected.model
            or not self.enabled_for(now.model)
            or now.service is not expected.service
            or now.connection != expected.connection
            or not expected.draft.same_as(now.draft)
        ):
            return False
        try:
            return self._submit_text(result.text.strip())
        except Exception:  # noqa: BLE001 - preserve review, never retry automatically
            return False


def _looks_like_action(text: str) -> bool:
    """Ambiguous assent, command-like starts, or slash text must stay in review."""
    words = text.lstrip().casefold()
    return words.startswith(("/", "\\")) or bool(
        re.match(
            r"^(?:yes|no|yep|nope|ok|okay|sure|do it|i approve|approve|allow|confirm|deny|"
            r"send|stop|cancel|publish|push|remove|erase|post|upload|download|"
            r"steer|undo|run|execute|delete|scratch|switch|change|hold|resume|"
            r"go on|that's all|slash|read it back)\b",
            words,
        )
    )
