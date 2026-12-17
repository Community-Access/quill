"""Voice input for the chat companion: microphone capture + speech-to-text.

A thin, wx-free executor over the existing speech stack (``core.speech.capture`` +
an injected speech-to-text provider). It is constructed by the UI with
already-resolved dependencies (provider, model, mic device), so availability is
decided by the caller and this object just runs the capture / transcribe steps
on whatever thread the caller uses.

It used to speak answers too, through OpenAI's read-aloud voices. OpenAI shuts
those down on 2027-01-06 with no replacement on that endpoint
(:mod:`quill.core.ai.tts`), so :meth:`VoiceServices.output_available` is False
and answers reach the person through their screen reader.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

__all__ = ["VoiceServices"]


class VoiceServices:
    """Capture spoken questions to text and speak answers aloud."""

    def __init__(
        self,
        *,
        stt_provider: Any = None,
        stt_model_id: str = "",
        device_index: int | None = None,
    ) -> None:
        self._stt_provider = stt_provider
        self._stt_model_id = stt_model_id
        self._device_index = device_index
        self._recorder: Any = None

    # -- availability ------------------------------------------------------

    def input_available(self) -> bool:
        """True when capture and a speech provider are available.

        Installed models are resolved during worker-side transcription so
        opening the voice UI never enumerates model files synchronously.
        """
        try:
            from quill.core.speech.capture import capture_available
        except Exception:  # noqa: BLE001
            return False
        return bool(capture_available() and self._stt_provider is not None)

    def output_available(self) -> bool:
        """Whether answers can be spoken with a synthesized voice: no longer.

        OpenAI's read-aloud voices were the only ones this used; see the module
        docstring. Callers already fall back to screen-reader announcements.
        """
        return False

    # -- speech to text ----------------------------------------------------

    @property
    def is_recording(self) -> bool:
        return self._recorder is not None and bool(getattr(self._recorder, "is_recording", False))

    def start_recording(self) -> None:
        from quill.core.speech.capture import MicRecorder

        self._recorder = MicRecorder()
        self._recorder.start(self._device_index)

    def stop_and_transcribe(self) -> str:
        """Stop recording, transcribe the audio, and return the recognized text.

        Applies the user's dictation profile (:mod:`quill.core.speech`
        ``dictation_profile``): the vocabulary biases recognition via Whisper's
        ``initial_prompt``, and the spoken->written replacements are applied to
        the result. Both are no-ops when the user has no profile.
        """
        recorder = self._recorder
        self._recorder = None
        if recorder is None:
            return ""
        wav_path = recorder.stop()
        try:
            provider = self._stt_provider
            if provider is None:
                raise RuntimeError("No speech-to-text provider is available.")
            from quill.core.speech.dictation_profile import load_profile
            from quill.core.speech.provider import TranscriptionRequest

            model_id = self._stt_model_id
            if not model_id:
                installed = provider.list_installed_models()
                if not installed:
                    raise RuntimeError("No offline speech model is installed.")
                first = installed[0]
                model_id = getattr(first, "model_id", "") or getattr(first, "id", "")
                if not model_id:
                    raise RuntimeError("The installed speech model has no usable identifier.")
                self._stt_model_id = model_id

            profile = load_profile()
            request = TranscriptionRequest(
                source_path=Path(wav_path),
                model_id=model_id,
                initial_prompt=profile.initial_prompt() or None,
            )
            from quill.core.transcription.service import transcribe_provider

            result = transcribe_provider(provider, request)
            text = (getattr(result, "full_text", "") or "").strip()
            return profile.apply_replacements(text)
        finally:
            try:
                Path(wav_path).unlink()
            except OSError:
                pass
