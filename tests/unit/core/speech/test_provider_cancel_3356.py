"""#3356: Cancel must actually stop whisper.cpp, Faster Whisper, Vosk and Moonshine."""

from __future__ import annotations

import struct
import sys
import threading
import time
import wave
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.speech.provider import SpeechCancelledError, TranscriptionRequest
from quill.core.speech.providers import fasterwhisper as fw
from quill.core.speech.providers import moonshine_tiny as ms
from quill.core.speech.providers import vosk as vk
from quill.core.speech.providers import whispercpp as wc


def _wav(path: Path, seconds: int = 1) -> Path:
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(struct.pack("<h", 0) * 16000 * seconds)
    return path


def test_whispercpp_run_kills_child_on_cancel() -> None:
    cancel = threading.Event()
    args = [sys.executable, "-c", "import time; time.sleep(60)"]
    threading.Timer(0.5, cancel.set).start()
    started = time.monotonic()
    with pytest.raises(SpeechCancelledError):
        wc._run_cancellable(args, cancel, timeout_seconds=60.0)
    assert time.monotonic() - started < 15


def test_whispercpp_run_returns_output_when_not_cancelled() -> None:
    args = [sys.executable, "-c", "print('hi')"]
    done = wc._run_cancellable(args, threading.Event(), timeout_seconds=30.0)
    assert done.returncode == 0
    assert done.stdout.strip() == "hi"


def test_whispercpp_cancel_sets_event() -> None:
    provider = wc.WhisperCppProvider()
    provider.cancel()
    assert provider._cancel.is_set()


def test_fasterwhisper_cancel_stops_segment_loop(tmp_path: Path) -> None:
    provider = fw.FasterWhisperProvider()
    seen: list[int] = []

    def segments():  # type: ignore[no-untyped-def]
        for i in range(100):
            seen.append(i)
            if i == 2:
                provider.cancel()
            yield SimpleNamespace(start=0.0, end=1.0, text="x")

    model = SimpleNamespace(
        transcribe=lambda path, **kw: (segments(), SimpleNamespace(duration=10.0, language="en"))
    )
    provider._ensure_model = lambda model_id: model  # type: ignore[method-assign]
    audio = tmp_path / "a.wav"
    audio.write_bytes(b"x")
    with pytest.raises(SpeechCancelledError):
        provider.transcribe_file(TranscriptionRequest(source_path=audio, model_id="m"))
    assert len(seen) < 100


def test_vosk_cancel_stops_chunk_loop(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    audio = _wav(tmp_path / "a.wav", seconds=5)
    calls = {"n": 0}

    class Recognizer:
        def __init__(self, model: object, rate: int) -> None:
            pass

        def SetWords(self, flag: bool) -> None:  # noqa: N802
            pass

        def AcceptWaveform(self, data: bytes) -> bool:  # noqa: N802
            calls["n"] += 1
            return False

        def FinalResult(self) -> str:  # noqa: N802
            return "{}"

    monkeypatch.setitem(sys.modules, "vosk", SimpleNamespace(KaldiRecognizer=Recognizer))

    def is_cancelled() -> bool:
        return calls["n"] >= 2

    with pytest.raises(SpeechCancelledError):
        vk._recognize(object(), audio, None, is_cancelled)
    assert calls["n"] < 20


def test_vosk_provider_cancel_is_wired_to_recognize(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    audio = tmp_path / "a.wav"
    audio.write_bytes(b"x")
    provider = vk.VoskProvider()
    provider._ensure_model = lambda model_id: object()  # type: ignore[method-assign]
    provider._prepare_audio = lambda source, tmp_dir, progress: source  # type: ignore[method-assign]

    def fake_recognize(model, path, progress, cancelled):  # type: ignore[no-untyped-def]
        provider.cancel()
        if cancelled():
            raise SpeechCancelledError("Transcription cancelled.")
        return []

    monkeypatch.setattr(vk, "_recognize", fake_recognize)
    with pytest.raises(SpeechCancelledError):
        provider.transcribe_file(TranscriptionRequest(source_path=audio, model_id="m"))


def test_moonshine_cancel_stops_between_pieces(tmp_path: Path) -> None:
    audio = _wav(tmp_path / "a.wav", seconds=60)
    pieces: list[int] = []
    holder: dict[str, ms.MoonshineTinyProvider] = {}

    def transcriber(chunk: object) -> str:
        pieces.append(1)
        holder["p"].cancel()
        return "word"

    provider = ms.MoonshineTinyProvider(transcriber=transcriber, folder=lambda: tmp_path)
    holder["p"] = provider
    with pytest.raises(SpeechCancelledError):
        provider.transcribe_file(TranscriptionRequest(source_path=audio, model_id="m"))
    assert len(pieces) == 1
