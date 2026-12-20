"""Google Gemini Text-to-Speech integration for QUILL.

The AI Voice feature's read-aloud provider. Each chunk is one request to
Google's **Interactions API** (``POST /v1beta/interactions``), the only way
Google's speech-generation guide documents for the 3.8 TTS models
(aistudio.google.com/docs/speech-generation, read 2026-12-15): its examples
are all Interactions requests, and its only word on ``generateContent`` is a
one-line migration note. The ``generateContent`` request the retired 2.5
previews took is therefore not relied on for 3.8.

The reply is 24 kHz, 16-bit, mono audio, base64 in the last ``audio`` item of
the ``model_output`` steps. QUILL asks for headerless ``audio/l16`` at 24 kHz
(the guide's output-format example); a one-shot reply is a WAV file by
default, so :func:`_pcm_from_audio` still takes the samples out of either
before this module wraps them into one WAV. Long text is split on sentence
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
from urllib.error import HTTPError, URLError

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
_ENDPOINT = _HOST + "/v1beta/interactions"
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


def build_speech_body(text: str, model: str, voice: str) -> dict[str, object]:
    """The Interactions request for one chunk, in the guide's shape (pure).

    ``input`` is one ``user_input`` item holding one ``text`` part;
    ``response_format`` asks for audio as headerless 16-bit PCM at 24 kHz; the
    single-speaker ``speech_config`` is a list of one ``{"voice": ...}``.
    """
    return {
        "model": gemini_model_id(current_model(model) or DEFAULT_MODEL),
        "input": [{"type": "user_input", "content": [{"type": "text", "text": text}]}],
        "response_format": {
            "type": "audio",
            "mime_type": "audio/l16",
            "sample_rate": _SAMPLE_RATE,
        },
        "generation_config": {"speech_config": [{"voice": voice or DEFAULT_VOICE}]},
    }


def audio_from_reply(data: object) -> bytes:
    """The audio in an Interactions reply: the last ``audio`` item of its
    ``model_output`` steps, base64-decoded (the guide's own jq path)."""
    found = ""
    steps = data.get("steps") if isinstance(data, dict) else None
    for step in steps if isinstance(steps, list) else []:
        if not isinstance(step, dict) or step.get("type") != "model_output":
            continue
        content = step.get("content")
        for item in content if isinstance(content, list) else []:
            if isinstance(item, dict) and item.get("type") == "audio" and item.get("data"):
                found = str(item["data"])
    if not found:
        raise TTSError("Gemini TTS returned no audio data.")
    try:
        return base64.b64decode(found, validate=True)
    except (ValueError, TypeError) as exc:
        raise TTSError("Gemini TTS returned audio QUILL could not read.") from exc


def request_speech_pcm(text: str, api_key: str, model: str, voice: str) -> bytes:
    """POST one chunk to the Gemini Interactions API; return raw 16-bit PCM bytes.

    Raises :class:`TTSAuthError` on 401/403, :class:`TTSQuotaError` on 429, and
    :class:`TTSError` otherwise.
    """
    body = json.dumps(build_speech_body(text, model, voice)).encode()
    req = Request(
        _ENDPOINT,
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
    except URLError as exc:  # DNS, refused connection, TLS failure
        raise TTSError(f"Gemini TTS: could not reach the service ({exc.reason}).") from exc
    except OSError as exc:  # timeout, reset connection mid-read
        raise TTSError(f"Gemini TTS: the connection failed ({exc}).") from exc
    except ValueError as exc:  # a reply that is not JSON (or not UTF-8)
        raise TTSError("Gemini TTS returned a reply QUILL could not read.") from exc
    return _pcm_from_audio(audio_from_reply(data))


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
    """Synthesize *text* and play it; *stop_event* cuts the current chunk short.

    Raises :class:`TTSCancelledError` once *stop_event* is set, whether it was
    set between chunks, while a chunk was being fetched or while one played.
    """
    chunks = chunk_text(text, TTS_CHUNK_CHARS)
    if not chunks:
        return
    total = len(chunks)
    for index, chunk in enumerate(chunks):
        if stop_event is not None and stop_event.is_set():
            raise TTSCancelledError("Playback stopped by user.")
        pcm = request_speech_pcm(chunk, api_key, model, voice)
        if stop_event is not None and stop_event.is_set():
            raise TTSCancelledError("Playback stopped by user.")
        _play_wav_bytes(_pcm_to_wav_bytes(pcm), stop_event=stop_event)
        if stop_event is not None and stop_event.is_set():
            raise TTSCancelledError("Playback stopped by user.")
        if on_chunk_complete is not None:
            on_chunk_complete(index + 1, total)


#: Margin past a clip's length before the Windows fallback's temp file is removed.
_PLAYBACK_MARGIN_S = 0.1


def _wav_seconds(wav_bytes: bytes) -> float:
    with wave.open(io.BytesIO(wav_bytes), "rb") as handle:
        rate = handle.getframerate() or _SAMPLE_RATE
        return handle.getnframes() / float(rate)


def _stopped_within(seconds: float, stop_event: threading.Event | None) -> bool:
    """Wait *seconds* of playback; True the moment *stop_event* is set."""
    return (stop_event or threading.Event()).wait(max(0.0, seconds))


def _play_wav_bytes(wav_bytes: bytes, stop_event: threading.Event | None = None) -> None:
    """Play WAV *wav_bytes* through the system audio output.

    Playback is asynchronous and waits on *stop_event*, so Stop ends the sound
    within the chunk rather than after it (#2925). The Windows fallback plays
    the same 16-bit PCM WAV through ``winsound``; a sound Windows refuses, or a
    system with no player at all, is a :class:`TTSError` rather than silence.
    """
    try:
        import sounddevice as sd  # type: ignore[import-not-found,import-untyped]
        import soundfile as sf  # type: ignore[import-not-found,import-untyped]

        have_sounddevice = True
    except ImportError:
        have_sounddevice = False
    if have_sounddevice:
        data, samplerate = sf.read(io.BytesIO(wav_bytes), dtype="float32")
        sd.play(data, samplerate)
        if _stopped_within(len(data) / float(samplerate or _SAMPLE_RATE), stop_event):
            sd.stop()
            return
        sd.wait()
        return
    import os
    import sys
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(wav_bytes)
        tmp_path = tmp.name
    try:
        if sys.platform == "win32":
            import winsound

            flags = winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
            try:
                winsound.PlaySound(tmp_path, flags)
            except RuntimeError as exc:
                raise TTSError("Windows could not play the AI voice audio.") from exc
            seconds = _wav_seconds(wav_bytes) + _PLAYBACK_MARGIN_S
            if _stopped_within(seconds, stop_event):
                winsound.PlaySound(None, 0)  # None stops the sound now playing
        elif sys.platform == "darwin":
            import subprocess

            subprocess.run(["afplay", tmp_path], check=False, timeout=300)
        else:
            raise TTSError("No audio player is available for the AI voice on this system.")
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
