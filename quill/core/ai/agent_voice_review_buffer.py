"""Review-only follow-up capture; prior draft and broker identity never mutated."""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.ai.agent_voice_aliases import CorrectionAction, correct_review
from quill.core.ai.voice_capture import CaptureResult, CaptureRoute, ComposerTarget
from quill.core.ai.voice_commands import VoiceCommand, VoiceIntent


@dataclass(frozen=True, slots=True)
class VoiceReviewUpdate:
    result: CaptureResult | None
    expected: ComposerTarget | None
    message: str
    read_text: str = ""
    command: VoiceIntent | None = None


class PriorVoiceReview:
    def __init__(self) -> None:
        self.target: ComposerTarget | None = None
        self.text = ""
        self._context_current = False

    def begin(
        self,
        current: ComposerTarget,
        previous: ComposerTarget | None,
        result: CaptureResult | None,
        *,
        enabled: bool,
        context_current: bool = True,
    ) -> None:
        self.target = None
        self.text = ""
        self._context_current = context_current
        if (
            enabled
            and previous is not None
            and current.pending_approval is None
            and result is not None
            and result.route is CaptureRoute.DRAFT
            and result.text.strip()
        ):
            self.target = previous
            self.text = result.text

    def _take(self) -> tuple[ComposerTarget | None, str, bool]:
        target, text, context_current = self.target, self.text, self._context_current
        self.target = None
        self.text = ""
        self._context_current = False
        return target, text, context_current

    def cancel(
        self, current: ComposerTarget, *, context_current: bool = True
    ) -> VoiceReviewUpdate | None:
        target, text, prior_context_current = self._take()
        if target is None:
            return None
        if (
            not prior_context_current
            or not context_current
            or not target.same_as(current)
            or current.pending_approval is not None
        ):
            return VoiceReviewUpdate(
                CaptureResult(CaptureRoute.REVIEW, text),
                None,
                "Conversation or draft changed. Copy the previous review if needed.",
            )
        return VoiceReviewUpdate(
            CaptureResult(CaptureRoute.DRAFT, text),
            target,
            "Previous review retained. Nothing sent.",
        )

    def finish(
        self, current: ComposerTarget, result: CaptureResult, *, context_current: bool = True
    ) -> VoiceReviewUpdate | None:
        target, text, prior_context_current = self._take()
        if target is None:
            return None
        if (
            not prior_context_current
            or not context_current
            or not target.same_as(current)
            or current.pending_approval is not None
        ):
            return VoiceReviewUpdate(
                CaptureResult(
                    CaptureRoute.REVIEW, text + "\n\nLatest recognized text:\n" + result.text
                ),
                None,
                "Conversation or draft changed. Both passages are available to copy.",
            )
        if result.route is CaptureRoute.DRAFT:
            return VoiceReviewUpdate(
                CaptureResult(CaptureRoute.DRAFT, text + " " + result.text.strip()),
                target,
                "Additional speech added to the review. Nothing sent.",
            )
        if result.route is CaptureRoute.COMMAND and result.intent is not None:
            if result.intent.command in (
                VoiceCommand.CHANGE_WORDS,
                VoiceCommand.SCRATCH,
                VoiceCommand.READ_BACK,
            ):
                corrected = correct_review(text, result.intent)
                return VoiceReviewUpdate(
                    CaptureResult(CaptureRoute.DRAFT, corrected.text) if corrected.text else None,
                    target if corrected.text else None,
                    corrected.message,
                    corrected.text if corrected.action is CorrectionAction.READ else "",
                )
            # Other local commands may be deliberately requested, but preserve
            # the earlier review and do not infer authorization from this phrase.
            return VoiceReviewUpdate(
                CaptureResult(CaptureRoute.DRAFT, text),
                target,
                "Previous review retained. No command sent.",
                command=result.intent,
            )
        return VoiceReviewUpdate(
            CaptureResult(
                CaptureRoute.REVIEW, text + "\n\nRecognized command (not executed):\n" + result.text
            ),
            None,
            "Command not executed. Previous review remains available to copy. Nothing sent.",
        )
