import wave

import pytest

from quill.core import read_aloud
from quill.core.ai import agent_learning_preview as preview
from quill.core.ai.agent_local_voice_runtime import local_voice_renderer
from quill.core.ai.agent_recap_export import save_recap_wav
from quill.core.ai.agent_voice_reply import LocalVoice
from quill.core.ai.agent_voice_scope import VoiceScope, set_voice_choice
from quill.core.lite.settings import Settings as LiteSettings
from quill.core.settings import Settings


class Player(read_aloud.ReadAloudController):
    def __init__(self):
        self.calls = []

    def start(self, *args, **kwargs):
        self.calls.append((args, kwargs))

    def stop(self):
        pass


@pytest.mark.parametrize("kind", [Settings, LiteSettings])
def test_explicit_preview_can_use_installed_non_system_voice(kind, monkeypatch):
    settings = kind()
    settings.agent_local_voice_choices = set_voice_choice(
        settings.agent_local_voice_choices,
        VoiceScope("by_role", "agent"),
        {"engine": "phonon", "voice_id": "selected"},
    )
    local = {"phonon": [read_aloud.VoiceOption("selected", "Selected")]}
    monkeypatch.setattr(preview, "installed_agent_voices", lambda _: local)
    player = Player()
    sample = preview.available_agent_preview(settings, controller_factory=lambda: player)
    assert sample is not None and not player.calls
    states = []
    sample.play("Illustrative sample", states.append)
    assert states == ["playing"]
    assert player.calls[0][1]["phonon_voice"] == "selected"
    callback = player.calls[0][1]["on_state_change"]
    sample.stop()
    callback("idle")
    assert states == ["playing"]
    assert not settings.agent_voice_input_enabled and not settings.agent_voice_output_enabled


def write_wave(path):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(8000)
        out.writeframes(b"\x01\x00" * 100)


def test_local_kokoro_recap_exact_voice_no_torch_fallback(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(read_aloud, "default_kokoro_model_dir", lambda: tmp_path)
    monkeypatch.setattr(read_aloud, "kokoro_engine_ready", lambda _: True)

    def onnx(text, path, directory, *, voice, speed):
        calls.append((text, directory, voice, speed))
        write_wave(path)

    monkeypatch.setattr(read_aloud, "_synthesize_with_kokoro_onnx", onnx)
    monkeypatch.setattr(
        read_aloud,
        "synthesize_with_kokoro",
        lambda *_a, **_k: pytest.fail("Must never invoke torch fallback"),
    )
    settings = Settings(read_aloud_kokoro_speed=1.1)
    render = local_voice_renderer(LocalVoice("kokoro", "af_heart"), settings)
    target = tmp_path / "local.wav"
    save_recap_wav("Safe recap", target, voice="af_heart", synthesize=render)
    assert calls == [("Safe recap", tmp_path, "af_heart", 1.1)]
    assert target.read_bytes().startswith(b"RIFF")
    with pytest.raises(FileExistsError):
        save_recap_wav("Other", target, voice="af_heart", synthesize=render)
    with pytest.raises(ValueError):
        local_voice_renderer(LocalVoice("elevenlabs", "cloud"), settings)
