"""A dictation or voice-command recording is deleted when no model can hear it."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from quill.ui.main_frame_speech_models import SpeechModelsMixin


def test_recording_is_deleted_when_no_speech_model_is_installed(tmp_path: Path) -> None:
    wav = tmp_path / "recording.wav"
    wav.write_bytes(b"RIFF")
    other = tmp_path / "keep.wav"
    other.write_bytes(b"RIFF")
    provider = SimpleNamespace(list_installed_models=lambda: [])

    result = SpeechModelsMixin()._transcribe_recording(provider, wav, lambda *_a: None)

    assert result is None
    assert not wav.exists()
    assert other.exists()
