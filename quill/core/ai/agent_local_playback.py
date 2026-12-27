"""Private cancellable agent speech playback over the existing local TTS synthesizers."""

from __future__ import annotations

import importlib.util
import tempfile
import wave
from collections.abc import Callable
from pathlib import Path
from threading import Lock
from typing import Any, Protocol, cast

from quill.core import read_aloud
from quill.core.punctuation_speech import verbalize_punctuation
from quill.core.sentence_split import SentenceSpan
from quill.core.speech.text_polish import clean_markdown_text


class RawStream(Protocol):
    def start(self) -> Any: ...
    def write(self, data: bytes) -> Any: ...
    def stop(self) -> Any: ...
    def abort(self) -> Any: ...
    def close(self) -> Any: ...


def local_audio_stack_available() -> bool:
    try:
        return importlib.util.find_spec("sounddevice") is not None
    except (ImportError, ValueError):
        return False


def _open_stream(**kwargs: Any) -> RawStream:
    import sounddevice as sd

    return cast(RawStream, sd.RawOutputStream(**kwargs))


class PrivateWavPlayback:
    """Own one raw output stream; never interrupt anyone else's process or audio."""

    def __init__(self, factory: Callable[..., RawStream] = _open_stream) -> None:
        self._factory = factory
        self._stream: RawStream | None = None
        self._lock = Lock()

    def play(self, path: Path, stopped: Callable[[], bool]) -> None:
        if stopped():
            return
        with wave.open(str(path), "rb") as source:
            width = source.getsampwidth()
            dtype = {1: "uint8", 2: "int16", 3: "int24", 4: "int32"}.get(width)
            if not dtype or source.getnframes() <= 0:
                raise ValueError("The local voice did not produce valid PCM audio.")
            stream = self._factory(
                samplerate=source.getframerate(), channels=source.getnchannels(), dtype=dtype
            )
            with self._lock:
                self._stream = stream
            try:
                if stopped():
                    return
                stream.start()
                while not stopped():
                    data = source.readframes(1024)
                    if not data:
                        break
                    stream.write(data)
                if stopped():
                    stream.abort()
                else:
                    # Block until queued device output has actually drained.
                    stream.stop()
            finally:
                try:
                    stream.close()
                finally:
                    with self._lock:
                        if self._stream is stream:
                            self._stream = None

    def stop(self) -> None:
        with self._lock:
            stream = self._stream
        if stream is not None:
            try:
                stream.abort()
            except Exception:  # noqa: BLE001 - an already-closed stream is safe
                pass


class AgentLocalPlaybackController(read_aloud.ReadAloudController):
    """Use local synthesis but never shared winsound, persistent cache or cloud fallback."""

    def __init__(self, *, player: PrivateWavPlayback | None = None) -> None:
        super().__init__()
        self._private_player = player or PrivateWavPlayback()

    def _interrupt_wav(self) -> None:
        self._private_player.stop()

    def _run_wav_sentences(
        self,
        spans: list[SentenceSpan],
        text: str,
        *,
        on_progress: Callable[[int, int], None] | None,
        generate_sentence_wav: Callable[[str, Path], None],
    ) -> None:
        def stopped() -> bool:
            return self._stop_event.is_set() or self._pause_event.is_set()

        with tempfile.TemporaryDirectory(prefix="quill-agent-speech-") as folder:
            wav = Path(folder) / "sentence.wav"
            for index, span in enumerate(spans):
                if stopped():
                    break
                sentence = self._apply_pronunciation(
                    clean_markdown_text(text[span.start : span.end]).strip()
                )
                if not sentence:
                    continue
                if not sentence.lstrip().startswith("<speak"):
                    sentence = verbalize_punctuation(sentence, self._punctuation_level)
                if index:
                    self._inter_sentence_pause()
                if stopped():
                    break
                if on_progress is not None:
                    on_progress(span.start, span.end)
                wav.unlink(missing_ok=True)
                generate_sentence_wav(sentence, wav)
                if not stopped():
                    self._private_player.play(wav, stopped)
                with self._lock:
                    self._cursor = span.start if stopped() else span.end

    def _run_kokoro_live(
        self,
        spans: list[SentenceSpan],
        text: str,
        *,
        voice: str,
        speed: float,
        on_progress: Callable[[int, int], None] | None,
    ) -> None:
        # The general Read Aloud adapter can fall back to a torch KPipeline.
        # An agent's local-only mode may not trigger that model's remote lookup.
        directory = read_aloud.default_kokoro_model_dir()
        if not read_aloud.kokoro_engine_ready(directory):
            raise read_aloud.ReadAloudUnavailableError("Installed local Kokoro is unavailable.")

        def generate(sentence: str, path: Path) -> None:
            read_aloud._synthesize_with_kokoro_onnx(
                sentence, path, directory, voice=voice, speed=speed
            )

        self._run_wav_sentences(
            spans, text, on_progress=on_progress, generate_sentence_wav=generate
        )
