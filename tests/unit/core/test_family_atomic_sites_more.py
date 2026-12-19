"""The remaining #3844 writers keep the old file whole when a run fails.

ElevenLabs and Gemini exports (#2339), SAPI file synthesis (#2383) and the
protected cloud-dictation file (#2710 item 4) used to open the destination
first, so a provider error or a failed Speak left a truncated file or
destroyed the good one.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.ai import elevenlabs_tts, gemini_tts
from quill.core.ai.tts import TTSError


def test_elevenlabs_error_mid_export_keeps_the_existing_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "book.mp3"
    out.write_bytes(b"old audio")
    calls = {"n": 0}

    def flaky(_client: object, _text: str, **_k: object) -> bytes:
        calls["n"] += 1
        if calls["n"] == 2:
            raise TTSError("429 too many requests")
        return b"chunk"

    monkeypatch.setattr(elevenlabs_tts, "_client", lambda _key: object())
    monkeypatch.setattr(elevenlabs_tts, "_synthesize_chunk", flaky)
    monkeypatch.setattr(elevenlabs_tts, "chunk_text", lambda _t: ["a", "b", "c"])
    with pytest.raises(TTSError):
        elevenlabs_tts.export_audio("x", out, "key")
    assert out.read_bytes() == b"old audio"
    assert [p.name for p in tmp_path.iterdir()] == ["book.mp3"]


def test_elevenlabs_success_replaces_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "book.mp3"
    out.write_bytes(b"old audio")
    monkeypatch.setattr(elevenlabs_tts, "_client", lambda _key: object())
    monkeypatch.setattr(elevenlabs_tts, "_synthesize_chunk", lambda *_a, **_k: b"ab")
    monkeypatch.setattr(elevenlabs_tts, "chunk_text", lambda _t: ["a", "b"])
    assert elevenlabs_tts.export_audio("x", out, "key") == out
    assert out.read_bytes() == b"abab"
    assert [p.name for p in tmp_path.iterdir()] == ["book.mp3"]


def test_gemini_empty_result_keeps_the_existing_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "book.wav"
    out.write_bytes(b"old audio, a good deal longer than a bare WAV header" * 2)
    before = out.read_bytes()
    monkeypatch.setattr(gemini_tts, "synthesize_wav_bytes", lambda *_a, **_k: b"RIFF")
    with pytest.raises(TTSError):
        gemini_tts.export_to_wav("x", out, "key")
    assert out.read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == ["book.wav"]


class _FakeStream:
    def __init__(self) -> None:
        self.Format: object = None
        self.path: Path | None = None

    def Open(self, path: str, _mode: int, _events: bool) -> None:  # noqa: N802
        self.path = Path(path)
        self.path.write_bytes(b"RIFF partial")

    def Close(self) -> None:  # noqa: N802
        pass


class _FakeVoice:
    AudioOutputStream: object = None

    def Speak(self, _text: str, _flags: int) -> None:  # noqa: N802
        raise OSError("the voice was removed")


class _FakeComtypes:
    def CreateObject(self, name: str) -> object:  # noqa: N802
        if name == "SAPI.SpVoice":
            return _FakeVoice()
        if name == "SAPI.SpFileStream":
            return _FakeStream()
        return type("Fmt", (), {"Type": 0})()


def test_sapi_failed_speak_leaves_no_partial_and_keeps_the_old_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.platform.windows import sapi5

    out = tmp_path / "chapter.wav"
    out.write_bytes(b"good old render")
    monkeypatch.setattr(sapi5, "_cc", _FakeComtypes())
    monkeypatch.setattr(sapi5, "apply_settings", lambda *_a, **_k: None)
    with pytest.raises(RuntimeError):
        sapi5.synthesize_to_wav("Hello.", out)
    assert out.read_bytes() == b"good old render"
    assert [p.name for p in tmp_path.iterdir()] == ["chapter.wav"]


def test_sapi_failed_speak_on_a_new_path_leaves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.platform.windows import sapi5

    monkeypatch.setattr(sapi5, "_cc", _FakeComtypes())
    monkeypatch.setattr(sapi5, "apply_settings", lambda *_a, **_k: None)
    with pytest.raises(RuntimeError):
        sapi5.synthesize_to_wav("Hello.", tmp_path / "new.wav")
    assert list(tmp_path.iterdir()) == []


def test_protected_dictation_file_is_written_atomically(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.windows_dictation.cloud import credentials

    target = tmp_path / "protected" / "svc.json.dpapi"
    target.parent.mkdir()
    target.write_text("old sealed copy", encoding="utf-8")
    source = tmp_path / "service-account.json"
    source.write_text('{"k": 1}', encoding="utf-8")
    seen: list[Path] = []

    def fake_atomic(path: Path, text: str, **_k: object) -> None:
        seen.append(Path(path))
        raise OSError("disk full")

    monkeypatch.setattr(credentials, "protected_file", lambda *_a: target)
    monkeypatch.setattr(credentials, "_remember", lambda _t: None)
    monkeypatch.setattr(credentials.backend, "protect", lambda text: f"sealed:{text}")
    monkeypatch.setattr(credentials, "write_text_atomic", fake_atomic)
    provider = type("P", (), {"id": "google"})()
    with pytest.raises(OSError):
        text = credentials._read_chosen(provider, "file", "Service account", str(source))
        credentials._save_file(provider, "file", text)
    assert seen == [target]
    assert target.read_text(encoding="utf-8") == "old sealed copy"
