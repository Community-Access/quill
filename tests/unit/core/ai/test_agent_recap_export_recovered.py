import wave

import pytest

from quill.core.ai.agent_recap_export import save_recap_wav


def synthetic_voice(_text, path, *, voice):
    assert voice == "installed"
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(8000)
        out.writeframes(b"\0\0" * 100)


def test_recap_stages_valid_audio_and_never_overwrites(tmp_path):
    target = tmp_path / "recap.wav"
    save_recap_wav("Real sample summary", target, voice="installed", synthesize=synthetic_voice)
    data = target.read_bytes()
    assert data.startswith(b"RIFF")
    with pytest.raises(FileExistsError):
        save_recap_wav("Different", target, voice="installed", synthesize=synthetic_voice)
    assert target.read_bytes() == data
    assert list(tmp_path.iterdir()) == [target]


def test_failed_or_raced_synthesis_cannot_replace_file(tmp_path):
    target = tmp_path / "recap.wav"

    def failed(_text, path, **_):
        path.write_bytes(b"partial")
        raise RuntimeError("fail")

    with pytest.raises(RuntimeError):
        save_recap_wav("Summary", target, voice="installed", synthesize=failed)
    assert not list(tmp_path.iterdir())

    def collision(text, path, *, voice):
        synthetic_voice(text, path, voice=voice)
        target.write_bytes(b"another user's file")

    with pytest.raises(FileExistsError):
        save_recap_wav("Summary", target, voice="installed", synthesize=collision)
    assert target.read_bytes() == b"another user's file"
    assert list(tmp_path.iterdir()) == [target]
