"""Unit tests for quill.core.ai.transcription."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.ai.transcription import (
    MAX_FILE_SIZE_BYTES,
    SUPPORTED_AUDIO_EXTENSIONS,
    SUPPORTED_LANGUAGES,
    TranscriptionAuthError,
    TranscriptionError,
    TranscriptionFileTooLargeError,
    TranscriptionFormatError,
    _validate_file,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------


def test_max_file_size_is_25mb() -> None:
    assert MAX_FILE_SIZE_BYTES == 25 * 1024 * 1024


def test_supported_extensions_nonempty() -> None:
    assert len(SUPPORTED_AUDIO_EXTENSIONS) > 0


def test_mp3_supported() -> None:
    assert ".mp3" in SUPPORTED_AUDIO_EXTENSIONS


def test_wav_supported() -> None:
    assert ".wav" in SUPPORTED_AUDIO_EXTENSIONS


def test_mp4_supported() -> None:
    assert ".mp4" in SUPPORTED_AUDIO_EXTENSIONS


def test_auto_detect_in_languages() -> None:
    assert "Auto-detect" in SUPPORTED_LANGUAGES
    assert SUPPORTED_LANGUAGES["Auto-detect"] == ""


def test_english_in_languages() -> None:
    assert "English" in SUPPORTED_LANGUAGES
    assert SUPPORTED_LANGUAGES["English"] == "en"


# ---------------------------------------------------------------------------
# _validate_file
# ---------------------------------------------------------------------------


def test_validate_file_not_found_raises(tmp_path: Path) -> None:
    with pytest.raises(TranscriptionError, match="not found"):
        _validate_file(tmp_path / "ghost.mp3")


def test_validate_file_too_large_raises(tmp_path: Path) -> None:
    f = tmp_path / "big.mp3"
    # Write a file that is slightly above the limit
    f.write_bytes(b"\x00" * (MAX_FILE_SIZE_BYTES + 1))
    with pytest.raises(TranscriptionFileTooLargeError):
        _validate_file(f)


def test_validate_file_at_limit_passes(tmp_path: Path) -> None:
    f = tmp_path / "ok.mp3"
    f.write_bytes(b"\x00" * MAX_FILE_SIZE_BYTES)
    _validate_file(f)  # should not raise


def test_validate_file_unsupported_extension_raises(tmp_path: Path) -> None:
    f = tmp_path / "audio.xyz"
    f.write_bytes(b"\x00" * 100)
    with pytest.raises(TranscriptionFormatError, match="Unsupported"):
        _validate_file(f)


def test_validate_file_supported_extension_passes(tmp_path: Path) -> None:
    for ext in (".mp3", ".wav", ".m4a"):
        f = tmp_path / f"audio{ext}"
        f.write_bytes(b"\x00" * 100)
        _validate_file(f)  # should not raise


def test_validate_file_case_insensitive_extension(tmp_path: Path) -> None:
    f = tmp_path / "audio.MP3"
    f.write_bytes(b"\x00" * 100)
    _validate_file(f)  # .MP3 should be accepted


# ---------------------------------------------------------------------------
# Error hierarchy
# ---------------------------------------------------------------------------


def test_file_too_large_is_transcription_error() -> None:
    assert issubclass(TranscriptionFileTooLargeError, TranscriptionError)


def test_format_error_is_transcription_error() -> None:
    assert issubclass(TranscriptionFormatError, TranscriptionError)


def test_auth_error_is_transcription_error() -> None:
    assert issubclass(TranscriptionAuthError, TranscriptionError)


# ---------------------------------------------------------------------------
# gpt-transcribe, not whisper-1 (Jeff, 2026-12-15)
# ---------------------------------------------------------------------------


class _Answer:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def __enter__(self) -> _Answer:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self._body


def _capture(monkeypatch: pytest.MonkeyPatch, body: bytes = b"Hello there.") -> list[object]:
    import quill.core.ai.transcription as transcription

    sent: list[object] = []

    def fake(request: object, **_kwargs: object) -> _Answer:
        sent.append(request)
        return _Answer(body)

    monkeypatch.setattr(transcription, "urlopen", fake)
    return sent


def _audio(tmp_path: Path) -> Path:
    f = tmp_path / "talk.mp3"
    f.write_bytes(b"\x00" * 64)
    return f


def test_whisper_1_is_named_nowhere_in_stack_c() -> None:
    import inspect

    import quill.core.ai.transcription as transcription

    assert transcription.DEFAULT_MODEL == "gpt-transcribe"
    assert 'whisper-1"' not in inspect.getsource(transcription.transcribe_file)
    assert not hasattr(transcription, "TRANSLATION_ENDPOINT")


def test_transcribe_sends_gpt_transcribe_with_its_languages_field(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.ai.transcription import transcribe_file

    sent = _capture(monkeypatch)
    assert transcribe_file(_audio(tmp_path), "sk-test", language="fr") == "Hello there."
    body = sent[0].data  # type: ignore[attr-defined]
    assert b'name="model"\r\n\r\ngpt-transcribe\r\n' in body
    assert b'name="languages[]"\r\n\r\nfr\r\n' in body
    assert b'name="language"' not in body and b"temperature" not in body
    assert sent[0].full_url.endswith("/v1/audio/transcriptions")  # type: ignore[attr-defined]


@pytest.mark.parametrize("old", ["whisper-1", "gpt-4o-transcribe", "gpt-4o-mini-transcribe"])
def test_a_retired_model_asked_for_is_sent_as_gpt_transcribe(
    old: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.ai.transcription import transcribe_file

    sent = _capture(monkeypatch)
    transcribe_file(_audio(tmp_path), "sk-test", model=old)
    body = sent[0].data  # type: ignore[attr-defined]
    assert old.encode() not in body and b"gpt-transcribe" in body


def test_a_timestamped_format_degrades_to_plain_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.ai.transcription import transcribe_file

    sent = _capture(monkeypatch)
    assert transcribe_file(_audio(tmp_path), "sk-test", response_format="srt") == "Hello there."
    body = sent[0].data  # type: ignore[attr-defined]
    assert b'name="response_format"\r\n\r\ntext\r\n' in body and b"srt" not in body


def test_translate_transcribes_then_translates_the_words_into_english(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.ai.translation as translation
    from quill.core.ai.transcription import translate_file

    sent = _capture(monkeypatch, b"Bonjour tout le monde.")
    asked: list[tuple[str, str, str]] = []

    def fake_translate(text, target, connection, api_key, *_a, **_kw):  # noqa: ANN001, ANN202
        asked.append((text, target, connection.provider))
        return "Hello, everyone.", "fr"

    monkeypatch.setattr(translation, "translate_text", fake_translate)
    assert translate_file(_audio(tmp_path), "sk-test") == "Hello, everyone."
    assert asked == [("Bonjour tout le monde.", "English", "openai")]
    assert b"gpt-transcribe" in sent[0].data  # type: ignore[attr-defined]
    assert len(sent) == 1  # the audio is sent once, to the transcription endpoint


def test_a_translation_that_fails_says_the_words_were_heard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.ai.translation as translation
    from quill.core.ai.transcription import translate_file

    _capture(monkeypatch, b"Bonjour.")

    def refuse(*_a: object, **_kw: object) -> tuple[str, str]:
        raise translation.TranslationError("AI returned no response.")

    monkeypatch.setattr(translation, "translate_text", refuse)
    with pytest.raises(TranscriptionError, match="heard but not translated"):
        translate_file(_audio(tmp_path), "sk-test")
