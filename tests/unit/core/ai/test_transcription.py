"""Unit tests for quill.core.transcription.openai_file."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.transcription.openai_file import (
    MAX_FILE_SIZE_BYTES,
    SUPPORTED_AUDIO_EXTENSIONS,
    TranscriptionAuthError,
    TranscriptionError,
    TranscriptionFileTooLargeError,
    TranscriptionFormatError,
    _validate_file,
    transcribe_file,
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


# The recording engine owns the multipart request and streaming response.
# Exercise its caller with a synthetic phrase. No recording, model or key is read.


@pytest.fixture
def recording(monkeypatch, tmp_path):
    from quill.core.windows_dictation import (
        cloud_files,
        file_transcribe,
        openai_models,
        openai_transcribe,
    )
    from quill.core.windows_dictation.file_transcript import FileTranscript, Paragraph, Phrase

    path = tmp_path / "clip.mp3"
    path.write_bytes(b"synthetic placeholder")
    events = []

    def one_phrase(worker, progress, cancelled, stage):
        events.append(worker.job)
        recognize, _ = worker.engine(worker.job)
        result = recognize(object())
        if progress:
            progress(1.0, 2.25)
        label = "Speaker 2" if worker.job.find_speakers else ""
        para = Paragraph(0.125, result, (Phrase(0.125, 2.25, result),), speaker=label)
        return FileTranscript((para,), 2.25, 1.5)

    def reply(key, model, _block, **options):
        events.append((key, model, options))
        return "synthetic words"

    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    monkeypatch.setattr(cloud_files, "openai_switched_off", lambda: False)
    monkeypatch.setattr(openai_models, "load_key", lambda: pytest.fail("wrong credential store"))
    monkeypatch.setattr(openai_transcribe, "transcribe_phrase", reply)
    monkeypatch.setattr(file_transcribe.FileTranscriber, "_recording", one_phrase)
    return path, events


@pytest.mark.parametrize("speakers", [False, True])
@pytest.mark.parametrize("translate", [False, True])
def test_approved_recording_is_single_pass_in_its_own_language(recording, speakers, translate):
    path, events = recording

    def run():
        return transcribe_file(
            path,
            "host-only",
            language="it",
            approved=lambda: True,
            find_speakers=speakers,
            translate=translate,
        )

    if translate:
        with pytest.raises(TranscriptionError, match="multilingual offline Whisper"):
            run()
        assert not events
        return
    result = run()
    job, (key, model, fields) = events
    assert job.find_speakers is speakers and job.language == "it"
    assert model == "gpt-transcribe" and key == "host-only" and fields["language"] == "it"
    assert not fields.get("keywords") and not fields.get("prompt")
    assert key not in repr(job)
    assert result.cues()[0].start_ms == 125
    assert result.cues()[0].end_ms == 2250
    assert ("Speaker 2" in result.text()) is speakers


@pytest.mark.parametrize(
    "reason", ["no-key", "no-permission", "string", "safe", "removed", "stopped"]
)
def test_missing_authority_prevents_recognition(monkeypatch, recording, reason):
    from quill.core.windows_dictation import cloud_files

    path, events = recording
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: reason == "safe")
    monkeypatch.setattr(cloud_files, "openai_switched_off", lambda: reason == "removed")
    with pytest.raises(TranscriptionError):
        transcribe_file(
            path,
            "  " if reason == "no-key" else "test",
            approved=None
            if reason == "no-permission"
            else lambda: "yes" if reason == "string" else True,
            cancelled=lambda: reason == "stopped",
        )
    assert not events


@pytest.mark.parametrize(
    "reason", ["permission", "stop", "file", "safe", "removed", "transient", "refused"]
)
def test_retry_rechecks_every_boundary(monkeypatch, recording, reason):
    from quill.core.windows_dictation import cloud_files, file_transcribe, openai_transcribe

    path, events = recording
    sent = []
    monkeypatch.setattr(file_transcribe, "_pause", lambda _seconds: None)

    def reply(*args, **kwargs):
        sent.append(1)
        if len(sent) == 1:
            if reason == "file":
                path.write_bytes(b"replacement")
            if reason == "refused":
                raise openai_transcribe.KeyRefusedError("Key rejected: PRIVATE")
            raise openai_transcribe.OpenAIDictationError("Interrupted: PRIVATE")
        return "second try"

    def revoked(kind):
        return reason == kind and bool(sent)

    monkeypatch.setattr(openai_transcribe, "transcribe_phrase", reply)
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: revoked("safe"))
    monkeypatch.setattr(cloud_files, "openai_switched_off", lambda: revoked("removed"))

    def run():
        return transcribe_file(
            path,
            "host-only",
            approved=lambda: not revoked("permission"),
            cancelled=lambda: revoked("stop"),
        )

    if reason == "transient":
        assert run().text() == "second try"
        assert len(sent) == 2
    else:
        with pytest.raises(TranscriptionError) as caught:
            run()
        assert "PRIVATE" not in str(caught.value) and "host-only" not in str(caught.value)
        assert len(sent) == 1
    assert len(events) == 1


@pytest.fixture
def watch(monkeypatch, recording):
    from quill.core import assistant_ai, watch_actions
    from quill.core.ai import model_manager
    from quill.core.watch_transcribe import CloudTranscribeAction

    path, events = recording
    keys = []

    def key(provider):
        keys.append(provider)
        return "watch-only"

    monkeypatch.setattr(assistant_ai, "load_keyed_provider_api_key", key)
    monkeypatch.setattr(model_manager, "load_ai_enabled", lambda: True)
    registry = watch_actions.WatchActionRegistry()
    registry.register(CloudTranscribeAction())
    item = watch_actions.WatchItem(path, "my-profile")
    return lambda **options: registry.run("cloud_transcribe", item, options), keys, events, path


@pytest.mark.parametrize("reason", ["no", "text", "ai", "safe", "removed", "no-key", "locked"])
def test_watch_registry_fails_closed(monkeypatch, watch, reason):
    from quill.core import assistant_ai
    from quill.core.ai import model_manager
    from quill.core.windows_dictation import cloud_files

    run, keys, events, path = watch
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: reason == "safe")
    monkeypatch.setattr(cloud_files, "openai_switched_off", lambda: reason == "removed")
    monkeypatch.setattr(model_manager, "load_ai_enabled", lambda: reason != "ai")

    def unavailable(_provider):
        if reason == "locked":
            raise RuntimeError("PRIVATE")
        return ""

    if reason in ("no-key", "locked"):
        monkeypatch.setattr(assistant_ai, "load_keyed_provider_api_key", unavailable)
    result = run(consent={"text": "true", "no": False}.get(reason, True))
    assert not result.ok and "PRIVATE" not in result.message
    assert not keys and not events and not path.with_suffix(".txt").exists()


def test_watch_writes_new_sibling_and_does_not_overwrite(watch):
    run, keys, events, path = watch
    old = path.with_suffix(".txt")
    old.write_text("original", encoding="utf-8")
    result = run(consent=True, language="es")
    assert result.ok and result.result_path == path.with_name("clip (2).txt")
    assert result.result_path.read_text(encoding="utf-8") == "synthetic words\n"
    assert old.read_text(encoding="utf-8") == "original"
    job, (key, model, fields) = events
    assert keys and set(keys) == {"openai"}
    assert key == "watch-only" and fields["language"] == "es"
    assert "watch-only" not in result.message and job.model == "openai:" + model


def test_watch_does_not_substitute_a_provider_or_write_on_failure(monkeypatch, watch):
    from quill.core.windows_dictation import openai_transcribe

    run, _keys, events, path = watch

    def fail(*args, **kwargs):
        raise RuntimeError("PRIVATE")

    monkeypatch.setattr(openai_transcribe, "transcribe_phrase", fail)
    result = run(consent=True)
    assert not result.ok and "PRIVATE" not in result.message
    assert len(events) == 1 and not path.with_suffix(".txt").exists()
