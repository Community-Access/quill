"""Explicit local conversation loop; no UI, microphone, authorization, or provider logic."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from quill.core.ai.agent_voice_turns import VoiceTurns, VoiceTurnState
from quill.core.ai.conversation_model import (
    ConversationModel,
    RecordKind,
    RecordState,
    SessionState,
)
from quill.core.ai.voice_capture import CaptureResult, CaptureRoute
from quill.core.ai.voice_commands import VoiceCommand


@dataclass(frozen=True, slots=True)
class ReplyReceipt:
    session_id: str
    turn: int
    user_record_id: str
    answer_record_id: str


@dataclass(frozen=True, slots=True)
class ExpectedReply:
    model: ConversationModel
    prior_turn: int
    request: str

    @classmethod
    def before_send(cls, model: ConversationModel, text: str) -> ExpectedReply:
        return cls(model, model.turns[-1].number if model.turns else 0, text)

    def receipt(self, model: ConversationModel, answer: str) -> ReplyReceipt | None:
        if self.model is not model or model.session.state is not SessionState.DONE:
            return None
        new = tuple(turn for turn in model.turns if turn.number > self.prior_turn)
        if len(new) != 1 or new[0].instruction != self.request:
            return None
        turn = new[0]
        users = [
            row for row in turn.records if row.speaker == "You" and row.full_text == self.request
        ]
        answers = [
            row
            for row in turn.records
            if row.kind is RecordKind.ANSWER
            and row.state is RecordState.DONE
            and row.full_text == answer.strip()
        ]
        if (
            turn.number != self.prior_turn + 1
            or len(users) != 1
            or len(answers) != 1
            or any(row.state is RecordState.PENDING for row in model.records)
        ):
            return None
        return ReplyReceipt(model.session.id, turn.number, users[0].id, answers[0].id)


class LocalVoiceConversation:
    """Correlate an explicit text-only chat request with its actual final reply.

    The host supplies the real draft, native send, recorder, and playback.
    It must not attach this loop to a tool/action-capable runner.
    """

    def __init__(
        self,
        *,
        model: Callable[[], ConversationModel],
        idle: Callable[[], bool],
        capture: Callable[[float, Callable[[], None]], bool],
        finish_capture: Callable[[], bool],
        cancel_capture: Callable[[], None],
        submit: Callable[[str], bool],
        play: Callable[[str, Callable[[bool], None]], bool],
        stop_playback: Callable[[], None],
        report: Callable[[str], None],
        silence_seconds: float = 1.2,
        context_current: Callable[[], bool] = lambda: True,
    ) -> None:
        self.turns = VoiceTurns(silence_seconds)
        self._model = model
        self._idle = idle
        self._capture = capture
        self._finish_capture = finish_capture
        self._cancel_capture = cancel_capture
        self._submit = submit
        self._play = play
        self._stop_playback = stop_playback
        self._report = report
        self._context_current = context_current
        self._session_model: ConversationModel | None = None
        self._revoked = False
        self.expected: ExpectedReply | None = None
        self.last_receipt: ReplyReceipt | None = None
        self.submitting = False

    @property
    def active(self) -> bool:
        return self.turns.state is not VoiceTurnState.OFF

    @property
    def consent_revoked(self) -> bool:
        return self._revoked

    def start(self) -> bool:
        if self.active or not self._idle() or not self._context_current():
            return False
        self._session_model = self._model()
        self._revoked = False
        self.turns.enable()
        return self._next()

    def _guard(self, *, cancel: bool = True) -> bool:
        try:
            valid = (
                not self._revoked
                and self._session_model is self._model()
                and self._context_current()
            )
        except (AttributeError, RuntimeError):
            valid = False
        if not valid:
            self._revoked = True
            self.pause(
                "Voice conversation context changed. End and start again explicitly.",
                cancel=cancel,
            )
        return valid

    def _next(self) -> bool:
        if not self._guard():
            return False
        if not self._idle():
            self.pause("Voice conversation paused. Review the draft or waiting turn.")
            return False
        generation = self.turns.start_listening()
        if generation is None:
            return False

        def silence() -> None:
            if generation != self.turns.generation or not self._guard():
                return
            self.turns.speech_heard(generation)
            if self.turns.silence(generation, self.turns.silence_seconds):
                if not self._finish_capture():
                    self.pause("Local recognition could not finish. Voice conversation paused.")

        if not self._capture(self.turns.silence_seconds, silence):
            self.pause("Local listening was unavailable. Voice conversation paused.")
            return False
        return True

    def finish_now(self) -> bool:
        if not self._guard() or not self.turns.end_turn(self.turns.generation):
            return False
        if self._finish_capture():
            return True
        self.pause("Local recognition could not finish. Voice conversation paused.")
        return False

    def captured(self, result: CaptureResult, *, unchanged: bool) -> bool:
        """True means the result is handled; False leaves it in native review."""
        if self.turns.state is not VoiceTurnState.REVIEW or not self._guard(cancel=False):
            return False
        intent = result.intent
        if intent is not None and result.route is CaptureRoute.COMMAND:
            if intent.command is VoiceCommand.END:
                self.end()
                return True
            if intent.command is VoiceCommand.HOLD:
                self.pause("Voice conversation paused. Resume explicitly.")
                return True
        if (
            not unchanged
            or result.route is not CaptureRoute.DRAFT
            or intent is None
            or intent.command is not VoiceCommand.DICTATE
            or not result.text.strip()
            or not self._idle()
        ):
            self.pause("Review the recognized text. Voice conversation paused.", cancel=False)
            return False
        text = result.text.strip()
        if not self._guard(cancel=False):
            return False
        self.expected = ExpectedReply.before_send(self._model(), text)
        if not self.turns.submitted():
            self.expected = None
            return False
        self.submitting = True
        try:
            accepted = self._submit(text)
        except Exception:  # noqa: BLE001
            accepted = False
        finally:
            self.submitting = False
        if not accepted:
            self.pause(
                "The automatic request could not be verified. Check the draft or status.",
                cancel=False,
            )
        return accepted

    def reply(self, answer: str) -> bool:
        expected = self.expected
        if self.turns.state is not VoiceTurnState.WAITING or expected is None or not self._guard():
            return False
        receipt = expected.receipt(self._model(), answer)
        if receipt is None:
            self.pause("The expected reply changed. Voice conversation paused.")
            return False
        self.last_receipt = receipt
        generation = self.turns.generation
        if not self.turns.begin_reply(generation):
            return False

        def ended(success: bool) -> None:
            if generation != self.turns.generation or not self._guard():
                return
            if not success:
                self.pause("Local playback did not finish. Resume explicitly.")
                return
            if expected.receipt(self._model(), answer) != receipt:
                self.pause("The completed reply changed. Resume explicitly.")
                return
            if self.turns.reply_done(generation):
                self.expected = None
                self._next()

        if not self._play(answer, ended):
            self.pause("Local playback was unavailable. Resume explicitly.")
            return False
        return True

    def model_changed(self) -> None:
        if not self.active or not self._guard():
            return
        model = self._model()
        if (
            self.expected is not None
            and self.expected.model is not model
            or any(row.state is RecordState.PENDING for row in model.records)
            or (
                self.expected is not None
                and any(
                    row.turn > self.expected.prior_turn and row.state is RecordState.DECLINED
                    for row in model.records
                )
            )
            or model.session.state
            in (SessionState.STOPPED, SessionState.AT_LIMIT, SessionState.NEEDS_YOU)
            or (
                self.turns.state is VoiceTurnState.LISTENING
                and model.session.state is SessionState.WORKING
            )
        ):
            self.pause(
                "Voice conversation paused. Review the waiting task or changed conversation."
            )

    def pause(self, message: str = "Voice conversation paused.", *, cancel: bool = True) -> None:
        if self.turns.state in (VoiceTurnState.OFF, VoiceTurnState.PAUSED):
            return
        self.turns.hold()
        self.expected = None
        if cancel:
            self._cancel_capture()
        self._stop_playback()
        self._report(message)

    def resume(self) -> bool:
        if not self._guard() or not self._idle() or not self.turns.resume():
            return False
        return self._next()

    def end(self, *, notify: bool = True) -> None:
        if not self.active:
            return
        self.turns.end()
        self._session_model = None
        self.expected = None
        self._cancel_capture()
        self._stop_playback()
        if notify:
            self._report("Voice conversation ended. No microphone is listening.")
