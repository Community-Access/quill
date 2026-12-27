"""Explicit agent voice capture using the existing local dictation and mic lock."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Protocol

from quill.core.ai.agent_voice_turns import valid_silence_seconds
from quill.core.ai.voice_capture import (
    CaptureResult,
    CaptureRoute,
    CaptureState,
    ComposerTarget,
    VoiceCapture,
    local_engine_candidates,
)
from quill.core.ai.voice_commands import APPROVAL_COMMANDS, VoiceCommand
from quill.core.windows_dictation.local_recognizer import LocalDictationRecognizer, Poster
from quill.core.windows_dictation.microphone_owner import MicrophoneGate
from quill.core.windows_dictation.parser import RecognizedPhrase


class Recognizer(Protocol):
    def start(self, microphone: str) -> None: ...
    def finish(self) -> None: ...
    def discard(self) -> None: ...
    def stop(self) -> None: ...


class _Listener:
    def __init__(self, owner: AgentLocalCapture, number: int) -> None:
        self.owner = owner
        self.number = number
        self.phrases: list[str] = []

    def active(self) -> bool:
        return self.owner.is_current(self.number) and self.owner.listener_is(self)

    def on_speech_started(self) -> None:
        pass

    def on_phrase(self, phrase: RecognizedPhrase) -> None:
        if not self.active():
            return
        if phrase.previous_mark and self.phrases:
            self.phrases[-1] = self.phrases[-1].rstrip(".,!?;:") + phrase.previous_mark
        if phrase.text.strip():
            self.phrases.append(phrase.text.strip())
        self.owner.preview(self.number, " ".join(self.phrases))
        if phrase.text.strip() and phrase.endpoint_silence:
            self.owner.phrase_ended(self.number)

    def on_partial(self, text: str) -> None:
        if self.active():
            self.owner.preview(self.number, " ".join([*self.phrases, text]))

    def on_finished(self) -> None:
        if self.active():
            self.owner.finished(self.number, " ".join(self.phrases))
        self.phrases.clear()

    def on_failure(self, _message: str) -> None:
        if self.active():
            self.phrases.clear()
            self.owner.fail("Local voice recognition stopped. Your draft is unchanged.")

    def on_microphone_lost(self) -> None:
        self.on_failure("")

    def on_microphone_back(self) -> None:
        pass

    def on_engine_notice(self, _message: str) -> None:
        if self.active():
            self.owner.notice("Local speech engine changed. Voice input is still on this device.")


def native_local_engines(language: str) -> tuple[str, ...]:
    """Translate the voice policy's Whisper family name to the installed host engine."""
    return tuple(
        "whisper" if engine == "whispercpp" else engine
        for engine in local_engine_candidates(language)
    )


def installed_local_engines(language: str) -> tuple[str, ...]:
    """Inspect installed model files without loading or downloading anything."""
    from quill.core.windows_dictation.engines import model_dir

    return tuple(
        engine
        for engine in native_local_engines(language)
        if model_dir(engine, language) is not None
    )


def _recognizer(listener: _Listener, engine: str, post: Poster, language: str) -> Recognizer:
    pause = listener.owner.silence_seconds
    if pause is not None:
        return LocalDictationRecognizer(
            listener, engine, post=post, language=language, pause_seconds=pause
        )
    return LocalDictationRecognizer(listener, engine, post=post, language=language)


class AgentLocalCapture:
    """No wake word, direct send, approval action, stored audio or network provider."""

    def __init__(
        self,
        *,
        microphone_lock: MicrophoneGate,
        post: Poster,
        target: Callable[[], ComposerTarget],
        preview: Callable[[str], None],
        result: Callable[[CaptureResult], None],
        status: Callable[[str], None],
        factory: Callable[[_Listener, str, Poster, str], Recognizer] = _recognizer,
        candidates: Callable[[str], tuple[str, ...]] = installed_local_engines,
    ) -> None:
        self._lock = microphone_lock
        self._post = post
        self._target = target
        self._preview = preview
        self._result = result
        self._status = status
        self._factory = factory
        self._candidates = candidates
        self._capture = VoiceCapture()
        self._number: int | None = None
        self._recognizer: Recognizer | None = None
        self._listener: _Listener | None = None
        self._owns_lock = False
        self.silence_seconds: float | None = None
        self._on_silence: Callable[[], None] | None = None
        self.on_incomplete: Callable[[], None] = lambda: None
        self.on_listening: Callable[[bool], None] = lambda _: None
        self._listening_cue = False

    def is_current(self, number: int) -> bool:
        return self._number == number

    def listener_is(self, listener: _Listener) -> bool:
        return self._listener is listener

    @property
    def active(self) -> bool:
        return self._number is not None

    def notice(self, message: str) -> None:
        self._status(message)

    def _listening(self, active: bool) -> None:
        if self._listening_cue != active:
            self._listening_cue = active
            try:
                self.on_listening(active)
            except Exception:  # noqa: BLE001 - optional feedback never owns capture
                pass

    def start(
        self,
        *,
        enabled: bool,
        microphone: str = "",
        language: str = "en",
        voice_mode: bool = False,
        send_on_release: bool = False,
        pending_read_only: bool = False,
        aliases: Mapping[str, VoiceCommand] | None = None,
        silence_seconds: float | None = None,
        on_silence: Callable[[], None] | None = None,
    ) -> bool:
        if not enabled or self.active:
            return False
        continuous = silence_seconds is not None or on_silence is not None
        if continuous and (
            not valid_silence_seconds(silence_seconds)
            or not callable(on_silence)
            or not voice_mode
            or send_on_release
            or pending_read_only
        ):
            self.notice("Choose a valid pause in an explicit text-only voice conversation first.")
            return False
        try:
            target = self._target()
            candidates = self._candidates(language)
            if target.pending_approval is not None and not (
                pending_read_only and voice_mode and not send_on_release and on_silence is None
            ):
                self.notice("Answer the waiting question before starting voice input.")
                return False
            if not candidates:
                self.notice("Install a local speech model before using agent voice input.")
                return False
            refusal = self._lock.take()
        except Exception:  # noqa: BLE001
            self.notice("Local voice input could not start.")
            return False
        if refusal:
            self.notice(refusal)
            return False
        self._owns_lock = True
        self.silence_seconds = silence_seconds
        self._on_silence = on_silence
        number = self._capture.start(
            target,
            voice_mode=voice_mode or send_on_release,
            send_on_release=send_on_release,
            aliases=aliases,
        )
        self._number = number
        if number is not None:
            for engine in candidates:
                if engine not in ("nemotron", "whisper"):
                    continue
                try:
                    self._listener = _Listener(self, number)
                    self._recognizer = self._factory(self._listener, engine, self._post, language)
                    self._recognizer.start(microphone)
                except Exception:  # noqa: BLE001
                    self._stop_recognizer()
                else:
                    if not self.is_current(number):
                        return False
                    self._listening(True)
                    self.notice(
                        "Listening locally. Ordinary requests send after silence in this session."
                        if self.silence_seconds is not None
                        else "Listening locally. Hold and release Ctrl F9 to send ordinary text."
                        if send_on_release
                        else "Listening locally. Stop to review what you said."
                    )
                    return True
        self.fail("Local voice input could not start. Your draft is unchanged.")
        return False

    def phrase_ended(self, number: int) -> None:
        if (
            self.is_current(number)
            and self._capture.state is CaptureState.RECORDING
            and self._on_silence is not None
        ):
            self._on_silence()

    def finish(self, *, released: bool = False) -> bool:
        number = self._number
        if number is None or not self._capture.finish(number, released=released):
            return False
        try:
            if self._recognizer is None:
                raise RuntimeError("Recognizer unavailable")
            self._recognizer.finish()
        except Exception:  # noqa: BLE001
            self.fail("Local recognition could not finish. Your draft is unchanged.")
            return False
        return True

    def preview(self, number: int, text: str) -> None:
        if (provisional := self._capture.preview(number, text, target=self._target())) is not None:
            self._preview(provisional)

    def finished(self, number: int, text: str) -> None:
        if not self.is_current(number):
            return
        result = self._capture.final(number, text, target=self._target())
        self.cancel()
        if result is not None:
            if result.intent is not None and result.intent.command in APPROVAL_COMMANDS:
                result = CaptureResult(CaptureRoute.REVIEW, result.text)
            self._result(result)
        else:
            self.notice("No voice input to review.")
            self.on_incomplete()

    def _stop_recognizer(self) -> None:
        listener, self._listener = self._listener, None
        if listener is not None:
            listener.phrases.clear()
        recognizer, self._recognizer = self._recognizer, None
        if recognizer is not None:
            try:
                recognizer.discard()
            finally:
                recognizer.stop()

    def cancel(self) -> None:
        self._number = None
        self._on_silence = None
        self.silence_seconds = None
        self._capture.cancel()
        try:
            self._stop_recognizer()
        finally:
            if self._owns_lock:
                self._owns_lock = False
                self._lock.release()
            self._listening(False)
            self._preview("")

    def fail(self, message: str) -> None:
        self.cancel()
        self.notice(message)
        self.on_incomplete()
