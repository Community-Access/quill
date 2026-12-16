"""Google Gemini Text-to-Speech integration for QUILL.

The AI Voice feature's read-aloud provider. Gemini's TTS models return 24 kHz,
16-bit, mono audio (base64 in the response): raw PCM from the retired 2.5
previews, and a WAV file by default from the 3.8 models, so
:func:`_pcm_from_audio` takes the samples out of either before this module wraps
them into one WAV. Long text is split on sentence
boundaries by the shared :mod:`quill.core.ai.tts_chunk` splitter so no request
ends mid-sentence, and concatenated chunks get a small inter-chunk gap plus a
short trailing tail so sentence endings are never clipped.

All network calls use urllib (tracked by the GATE-9 egress audit) and run only on
an explicit user action with a configured key; blocked in Safe Mode by the UI.
"""

from __future__ import annotations

import base64
import io
import json
import ssl
import threading
import wave
from collections.abc import Callable
from pathlib import Path
from urllib.error import HTTPError

from quill.core.ai.tts import (
    TTSAuthError,
    TTSCancelledError,
    TTSError,
    TTSQuotaError,
)
from quill.core.ai.tts_chunk import chunk_text
from quill.core.assistant_ai import gemini_model_id
from quill.core.atomic_io import atomic_output
from quill.core.net import verified_ssl_context
from quill.core.safe_redirect import Request, urlopen

_HOST = "https://generativelanguage.googleapis.com"
_ENDPOINT = _HOST + "/v1beta/models/{model}:generateContent"
# Gemini TTS accepts large inputs; keep chunks well under the request cap so a
# single round-trip stays responsive and ends on a sentence boundary.
TTS_CHUNK_CHARS = 3000
_SAMPLE_RATE = 24000  # Gemini TTS native output
_INTER_CHUNK_GAP_S = 0.18
_FINAL_TAIL_S = 0.35

#: Google's stable TTS models (aistudio.google.com/docs/deprecations, read
#: 2026-12-15: both "Stable", released 2026-09-22, no shutdown date). Flash speaks
#: more languages; Flash-Lite costs less for its audio.
DEFAULT_MODEL = "gemini-3.8-flash-tts"
LITE_MODEL = "gemini-3.8-flash-lite-tts"
DEFAULT_VOICE = "Kore"

#: Gemini TTS models Google has shut down, and what QUILL asks for instead. The
#: same page lists the two 2.5 previews and gemini-3.1-flash-tts-preview as shut
#: down on 2026-12-18, replaced by "gemini-3.8-flash-tts or
#: gemini-3.8-flash-lite-tts"; a saved one becomes Flash, the closer in quality
#: and the one that speaks every language the previews did.
RETIRED: dict[str, str] = {
    "gemini-2.5-flash-preview-tts": DEFAULT_MODEL,
    "gemini-2.5-pro-preview-tts": DEFAULT_MODEL,
    "gemini-3.1-flash-tts-preview": DEFAULT_MODEL,
}


def current_model(model: str) -> str:
    """*model*, or its replacement when Google has shut it down; "" stays ""."""
    name = gemini_model_id(str(model or "").strip())
    return RETIRED.get(name, name)


# The 30 prebuilt Gemini TTS voices.
VOICES: list[tuple[str, str]] = [
    ("Achernar", "Achernar"),
    ("Achird", "Achird"),
    ("Algenib", "Algenib"),
    ("Algieba", "Algieba"),
    ("Alnilam", "Alnilam"),
    ("Aoede", "Aoede"),
    ("Autonoe", "Autonoe"),
    ("Callirrhoe", "Callirrhoe"),
    ("Charon", "Charon"),
    ("Despina", "Despina"),
    ("Enceladus", "Enceladus"),
    ("Erinome", "Erinome"),
    ("Fenrir", "Fenrir"),
    ("Gacrux", "Gacrux"),
    ("Iapetus", "Iapetus"),
    ("Kore", "Kore"),
    ("Laomedeia", "Laomedeia"),
    ("Leda", "Leda"),
    ("Orus", "Orus"),
    ("Puck", "Puck"),
    ("Pulcherrima", "Pulcherrima"),
    ("Rasalgethi", "Rasalgethi"),
    ("Sadachbia", "Sadachbia"),
    ("Sadaltager", "Sadaltager"),
    ("Schedar", "Schedar"),
    ("Sulafat", "Sulafat"),
    ("Umbriel", "Umbriel"),
    ("Vindemiatrix", "Vindemiatrix"),
    ("Zephyr", "Zephyr"),
    ("Zubenelgenubi", "Zubenelgenubi"),
]
VOICE_IDS: list[str] = [v for v, _ in VOICES]


def _tls_context() -> ssl.SSLContext:
    return verified_ssl_context()


def request_speech_pcm(text: str, api_key: str, model: str, voice: str) -> bytes:
    """POST one chunk to the Gemini TTS endpoint; return raw 16-bit PCM bytes.

    Raises :class:`TTSAuthError` on 401/403, :class:`TTSQuotaError` on 429, and
    :class:`TTSError` otherwise.
    """
    model = current_model(model) or DEFAULT_MODEL
    body = json.dumps({
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
        },
    }).encode()
    req = Request(
        _ENDPOINT.format(model=gemini_model_id(model)),
        data=body,
        headers={
            "x-goog-api-key": api_key,  # header, so the key never lands in a URL/log
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(req, context=_tls_context(), timeout=120) as resp:
            data = json.loads(resp.read().decode())
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise TTSAuthError("Gemini TTS: authentication failed.") from exc
        if exc.code == 429:
            raise TTSQuotaError("Gemini TTS: rate limited (429).") from exc
        detail = ""
        try:
            detail = exc.read().decode(errors="replace")
        except Exception:  # noqa: BLE001
            pass
        raise TTSError(f"Gemini TTS HTTP {exc.code}: {detail[:200]}") from exc
    try:
        b64 = data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
    except (KeyError, IndexError, TypeError) as exc:
        raise TTSError("Gemini TTS returned no audio data.") from exc
    return _pcm_from_audio(base64.b64decode(b64))


def _pcm_from_audio(audio: bytes) -> bytes:
    """The 16-bit samples in *audio*, whether it came as raw PCM or as a WAV file.

    Google's speech-generation guide (read 2026-12-15) says the 3.8 models answer
    a one-shot request with a WAV file (a RIFF header) where the previews sent
    headerless PCM. Joining WAV files as if they were samples would put each
    header in the middle of the speech as a click, so the header is taken off.
    """
    if not audio.startswith(b"RIFF"):
        return audio
    try:
        with wave.open(io.BytesIO(audio), "rb") as handle:
            return handle.readframes(handle.getnframes())
    except (wave.Error, EOFError) as exc:
        raise TTSError("Gemini TTS returned audio QUILL could not read.") from exc


def _silence_pcm(seconds: float) -> bytes:
    return b"\x00\x00" * int(_SAMPLE_RATE * max(0.0, seconds))


def _pcm_to_wav_bytes(pcm: bytes) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(_SAMPLE_RATE)
        handle.writeframes(pcm)
    return buffer.getvalue()


def synthesize_wav_bytes(
    text: str,
    api_key: str,
    model: str = DEFAULT_MODEL,
    voice: str = DEFAULT_VOICE,
    cancel_event: threading.Event | None = None,
    on_progress: Callable[[int, int], None] | None = None,
) -> bytes:
    """Synthesize *text* to a single in-memory WAV (bytes).

    Chunks are joined with a short silence gap, and a trailing tail is appended so
    the final sentence ending is not clipped.
    """
    chunks = chunk_text(text, TTS_CHUNK_CHARS)
    if not chunks:
        raise TTSError("No text to synthesize.")
    total = len(chunks)
    parts: list[bytes] = []
    for index, chunk in enumerate(chunks):
        if cancel_event is not None and cancel_event.is_set():
            raise TTSCancelledError("Synthesis cancelled by user.")
        if index:
            parts.append(_silence_pcm(_INTER_CHUNK_GAP_S))
        parts.append(request_speech_pcm(chunk, api_key, model, voice))
        if on_progress is not None:
            on_progress(index + 1, total)
    parts.append(_silence_pcm(_FINAL_TAIL_S))
    return _pcm_to_wav_bytes(b"".join(parts))


def export_to_wav(
    text: str,
    output_path: str | Path,
    api_key: str,
    model: str = DEFAULT_MODEL,
    voice: str = DEFAULT_VOICE,
    cancel_event: threading.Event | None = None,
    on_progress: Callable[[int, int], None] | None = None,
) -> None:
    """Synthesize *text* and write a WAV file at *output_path*."""
    wav = synthesize_wav_bytes(
        text, api_key, model=model, voice=voice, cancel_event=cancel_event, on_progress=on_progress
    )
    if len(wav) <= 44:  # a bare WAV header: no audio, so never replace a good file
        raise TTSError("Export produced an empty file.")
    # Staged beside the target and moved into place whole (#2339).
    with atomic_output(Path(output_path)) as temp:
        temp.write_bytes(wav)


def speak_text(
    text: str,
    api_key: str,
    model: str = DEFAULT_MODEL,
    voice: str = DEFAULT_VOICE,
    on_chunk_complete: Callable[[int, int], None] | None = None,
    stop_event: threading.Event | None = None,
) -> None:
    """Synthesize *text* and play it, checking *stop_event* between chunks."""
    chunks = chunk_text(text, TTS_CHUNK_CHARS)
    if not chunks:
        return
    total = len(chunks)
    for index, chunk in enumerate(chunks):
        if stop_event is not None and stop_event.is_set():
            raise TTSCancelledError("Playback stopped by user.")
        pcm = request_speech_pcm(chunk, api_key, model, voice)
        _play_wav_bytes(_pcm_to_wav_bytes(pcm), stop_event=stop_event)
        if on_chunk_complete is not None:
            on_chunk_complete(index + 1, total)


def _play_wav_bytes(wav_bytes: bytes, stop_event: threading.Event | None = None) -> None:
    """Play WAV *wav_bytes* through the system audio output (best effort)."""
    try:
        import sounddevice as sd  # type: ignore[import-not-found,import-untyped]
        import soundfile as sf  # type: ignore[import-not-found,import-untyped]

        data, samplerate = sf.read(io.BytesIO(wav_bytes), dtype="float32")
        sd.play(data, samplerate)
        sd.wait()
        return
    except ImportError:
        pass
    import os
    import sys
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(wav_bytes)
        tmp_path = tmp.name
    try:
        if sys.platform == "win32":
            import winsound

            winsound.PlaySound(tmp_path, winsound.SND_FILENAME)
        elif sys.platform == "darwin":
            import subprocess

            subprocess.run(["afplay", tmp_path], check=False, timeout=300)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
