"""Gemini Read Aloud: Stop inside a chunk, the Windows fallback, and network failures.

#2925 / tracker 4714 row 4: Stop used to be checked only between chunks, so a
3,000-character chunk played to its end after the user pressed Stop. Tracker
4706 row 2: a refused connection escaped ``request_speech_pcm`` as a bare
``URLError``, the Read Aloud worker caught only ``TTSError``, and the status bar
said "AI reading..." for ever. No real audio device and no network are used:
``sounddevice``/``soundfile``/``winsound`` and ``urlopen`` are all fakes.
"""

from __future__ import annotations

import io
import sys
import threading
import time
import types
import wave
from typing import Any
from urllib.error import URLError

import pytest

from quill.core.ai import gemini_tts
from quill.core.ai.tts import TTSCancelledError, TTSError

#: A 5-second clip: long enough that "returned promptly" can only mean Stop worked.
_LONG_WAV = gemini_tts._pcm_to_wav_bytes(b"\x01\x00" * (24000 * 5))


class _FakeSoundDevice(types.ModuleType):
    def __init__(self) -> None:
        super().__init__("sounddevice")
        self.calls: list[str] = []

    def play(self, data: Any, samplerate: int) -> None:
        self.calls.append("play")

    def stop(self) -> None:
        self.calls.append("stop")

    def wait(self) -> None:
        self.calls.append("wait")


class _FakeSoundFile(types.ModuleType):
    def __init__(self) -> None:
        super().__init__("soundfile")

    def read(self, source: io.BytesIO, dtype: str = "float32") -> tuple[list[float], int]:
        with wave.open(source, "rb") as handle:
            return [0.0] * handle.getnframes(), handle.getframerate()


@pytest.fixture
def fake_sounddevice(monkeypatch: pytest.MonkeyPatch) -> _FakeSoundDevice:
    sd = _FakeSoundDevice()
    monkeypatch.setitem(sys.modules, "sounddevice", sd)
    monkeypatch.setitem(sys.modules, "soundfile", _FakeSoundFile())
    return sd


def _set_soon(event: threading.Event, delay: float = 0.05) -> threading.Timer:
    timer = threading.Timer(delay, event.set)
    timer.start()
    return timer


# ---------------------------------------------------------------------------
# Stop interrupts the chunk now playing (sounddevice)
# ---------------------------------------------------------------------------


def test_stop_cuts_the_playing_chunk_short(fake_sounddevice: _FakeSoundDevice) -> None:
    stop = threading.Event()
    _set_soon(stop)
    started = time.monotonic()
    gemini_tts._play_wav_bytes(_LONG_WAV, stop_event=stop)
    assert time.monotonic() - started < 2.0  # the clip is 5 s long
    assert fake_sounddevice.calls == ["play", "stop"]


def test_unstopped_playback_waits_for_the_end(fake_sounddevice: _FakeSoundDevice) -> None:
    waited: list[float] = []

    class _Event(threading.Event):
        def wait(self, timeout: float | None = None) -> bool:
            waited.append(timeout or 0.0)
            return False

    gemini_tts._play_wav_bytes(_LONG_WAV, stop_event=_Event())
    assert waited and waited[0] == pytest.approx(5.0, abs=0.01)
    assert fake_sounddevice.calls == ["play", "wait"]


def test_speak_text_stops_mid_chunk_and_fetches_no_more(
    fake_sounddevice: _FakeSoundDevice, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gemini_tts, "TTS_CHUNK_CHARS", 20)
    requested: list[str] = []

    def fake_request(text: str, key: str, model: str, voice: str) -> bytes:
        requested.append(text)
        return b"\x01\x00" * (24000 * 5)

    monkeypatch.setattr(gemini_tts, "request_speech_pcm", fake_request)
    completed: list[tuple[int, int]] = []
    stop = threading.Event()
    _set_soon(stop)
    started = time.monotonic()
    with pytest.raises(TTSCancelledError):
        gemini_tts.speak_text(
            "First sentence here. Second sentence here.",
            "key",
            on_chunk_complete=lambda i, n: completed.append((i, n)),
            stop_event=stop,
        )
    assert time.monotonic() - started < 2.0
    assert requested == ["First sentence here."]
    assert completed == []  # a stopped chunk is not reported as finished


def test_stop_pressed_while_a_chunk_is_fetched_plays_nothing(
    fake_sounddevice: _FakeSoundDevice, monkeypatch: pytest.MonkeyPatch
) -> None:
    stop = threading.Event()

    def fake_request(text: str, key: str, model: str, voice: str) -> bytes:
        stop.set()  # the user pressed Stop during the round trip
        return b"\x01\x00" * 10

    monkeypatch.setattr(gemini_tts, "request_speech_pcm", fake_request)
    with pytest.raises(TTSCancelledError):
        gemini_tts.speak_text("Hello.", "key", stop_event=stop)
    assert fake_sounddevice.calls == []


# ---------------------------------------------------------------------------
# The Windows fallback (no sounddevice): format support, Stop, and refusal
# ---------------------------------------------------------------------------


class _FakeWinsound(types.ModuleType):
    SND_FILENAME = 0x20000
    SND_ASYNC = 0x1
    SND_NODEFAULT = 0x2

    def __init__(self, refuse: bool = False) -> None:
        super().__init__("winsound")
        self.refuse = refuse
        self.calls: list[tuple[str | None, int]] = []
        self.formats: list[tuple[int, int, int, str]] = []

    def PlaySound(self, sound: str | None, flags: int) -> None:  # noqa: N802 - winsound's name
        self.calls.append((sound, flags))
        if sound is None:
            return
        with wave.open(sound, "rb") as handle:  # what Windows would be handed
            self.formats.append((
                handle.getnchannels(),
                handle.getsampwidth(),
                handle.getframerate(),
                handle.getcomptype(),
            ))
        if self.refuse:
            raise RuntimeError("Failed to play sound")


@pytest.fixture
def windows_fallback(monkeypatch: pytest.MonkeyPatch) -> _FakeWinsound:
    monkeypatch.setitem(sys.modules, "sounddevice", None)  # import raises ImportError
    monkeypatch.setattr(sys, "platform", "win32")
    fake = _FakeWinsound()
    monkeypatch.setitem(sys.modules, "winsound", fake)
    return fake


def test_windows_fallback_hands_windows_plain_pcm_wav(windows_fallback: _FakeWinsound) -> None:
    stop = threading.Event()
    stop.set()  # end at once; this test is about the format
    gemini_tts._play_wav_bytes(_LONG_WAV, stop_event=stop)
    # 16-bit mono uncompressed PCM is a format PlaySound plays on every Windows.
    assert windows_fallback.formats == [(1, 2, 24000, "NONE")]
    sound, flags = windows_fallback.calls[0]
    assert flags & _FakeWinsound.SND_ASYNC, "a blocking PlaySound cannot be stopped"
    assert flags & _FakeWinsound.SND_NODEFAULT, "a refused file must not ding instead"


def test_windows_fallback_stop_silences_the_chunk(windows_fallback: _FakeWinsound) -> None:
    stop = threading.Event()
    _set_soon(stop)
    started = time.monotonic()
    gemini_tts._play_wav_bytes(_LONG_WAV, stop_event=stop)
    assert time.monotonic() - started < 2.0
    assert windows_fallback.calls[-1] == (None, 0)  # PlaySound(None) stops the sound


def test_windows_fallback_refusal_is_an_error_not_silence(
    windows_fallback: _FakeWinsound,
) -> None:
    windows_fallback.refuse = True
    with pytest.raises(TTSError, match="Windows could not play"):
        gemini_tts._play_wav_bytes(_LONG_WAV, stop_event=threading.Event())


def test_no_player_at_all_is_an_explicit_refusal(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "sounddevice", None)
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(TTSError, match="No audio player"):
        gemini_tts._play_wav_bytes(_LONG_WAV)


# ---------------------------------------------------------------------------
# Transport and response failures are TTSError, never a bare OSError
# ---------------------------------------------------------------------------


class _Reply:
    def __init__(self, body: bytes) -> None:
        self.body = body

    def __enter__(self) -> _Reply:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


@pytest.mark.parametrize(
    ("failure", "words"),
    [
        (URLError("Name or service not known"), "could not reach"),
        (TimeoutError("timed out"), "connection failed"),
        (ConnectionResetError("reset by peer"), "connection failed"),
    ],
)
def test_transport_failures_are_tts_errors(
    monkeypatch: pytest.MonkeyPatch, failure: Exception, words: str
) -> None:
    def fail(*_a: object, **_k: object) -> Any:
        raise failure

    monkeypatch.setattr(gemini_tts, "urlopen", fail)
    with pytest.raises(TTSError, match=words):
        gemini_tts.request_speech_pcm("hi", "key", gemini_tts.DEFAULT_MODEL, "Kore")


@pytest.mark.parametrize("body", [b"<html>502 Bad Gateway</html>", b"\xff\xfe\x00"])
def test_an_unreadable_reply_is_a_tts_error(monkeypatch: pytest.MonkeyPatch, body: bytes) -> None:
    monkeypatch.setattr(gemini_tts, "urlopen", lambda *_a, **_k: _Reply(body))
    with pytest.raises(TTSError, match="could not read"):
        gemini_tts.request_speech_pcm("hi", "key", gemini_tts.DEFAULT_MODEL, "Kore")
