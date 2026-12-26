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

    def begin(
        self,
        current: ComposerTarget,
        previous: ComposerTarget | None,
        result: CaptureResult | None,
        *,
        enabled: bool,
    ) -> None:
        self.target = None
        self.text = ""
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

    def _take(self) -> tuple[ComposerTarget | None, str]:
        target, text = self.target, self.text
        self.target = None
        self.text = ""
        return target, text

    def cancel(self, current: ComposerTarget) -> VoiceReviewUpdate | None:
        target, text = self._take()
        if target is None:
            return None
        if not target.same_as(current) or current.pending_approval is not None:
            return VoiceReviewUpdate(
                CaptureResult(CaptureRoute.REVIEW, text),
                None,
                "Draft or waiting request changed. Copy the previous review if needed.",
            )
        return VoiceReviewUpdate(
            CaptureResult(CaptureRoute.DRAFT, text),
            target,
            "Previous review retained. Nothing sent.",
        )

    def finish(self, current: ComposerTarget, result: CaptureResult) -> VoiceReviewUpdate | None:
        target, text = self._take()
        if target is None:
            return None
        if not target.same_as(current) or current.pending_approval is not None:
            return VoiceReviewUpdate(
                CaptureResult(
                    CaptureRoute.REVIEW, text + "\n\nLatest recognized text:\n" + result.text
                ),
                None,
                "Draft or waiting request changed. Both recognized passages are available to copy.",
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
