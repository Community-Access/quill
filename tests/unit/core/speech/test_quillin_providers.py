"""Tests for Quillin-contributed cloud transcription providers (host adapters)."""

from __future__ import annotations

from pathlib import Path

import pytest

# These tests build real TranscriptionProviderContribution dataclass instances
# from quill.core.quillins.model and exercise the Quillin provider wiring, so they
# require Quillins. The standalone Audio Studio ships without Quillins, where the
# host adapter module still imports (its type reference is guarded) but there is no
# contribution dataclass to construct.
pytest.importorskip("quill.core.quillins")

from quill.core.quillins.model import TranscriptionProviderContribution
from quill.core.speech import quillin_providers as qp
from quill.core.speech.provider import SpeechError, TranscriptionRequest
from quill.core.speech.registry import SpeechProviderRegistry


def _contribution(**kw) -> TranscriptionProviderContribution:
    base = dict(
        id="ext.acme.openai-whisper",
        display_name="Acme Whisper",
        kind="openai_whisper",
    )
    base.update(kw)
    return TranscriptionProviderContribution(**base)  # type: ignore[arg-type]


@pytest.fixture(autouse=True)
def _clear_active():
    qp.clear_quillin_transcription_providers()
    yield
    qp.clear_quillin_transcription_providers()


def test_build_provider_known_and_unknown_kind() -> None:
    assert isinstance(qp.build_provider(_contribution()), qp.OpenAiWhisperProvider)
    assert qp.build_provider(_contribution(kind="nope")) is None


def test_set_and_clear_active_set() -> None:
    qp.set_quillin_transcription_providers([_contribution(), _contribution(id="ext.b.x")])
    assert len(qp.quillin_transcription_providers()) == 2
    qp.clear_quillin_transcription_providers()
    assert qp.quillin_transcription_providers() == []


def test_unknown_kind_is_skipped_in_active_set() -> None:
    qp.set_quillin_transcription_providers([_contribution(kind="nope")])
    assert qp.quillin_transcription_providers() == []


def test_provider_is_network_backed() -> None:
    assert qp.OpenAiWhisperProvider(_contribution()).requires_network is True


def test_is_available_requires_key_and_not_safe_mode(monkeypatch) -> None:
    provider = qp.OpenAiWhisperProvider(_contribution())
    monkeypatch.setattr(qp, "_safe_mode_active", lambda: False)

    monkeypatch.setattr(qp, "_resolve_api_key", lambda _label: None)
    assert provider.is_available() is False
    assert provider.list_installed_models() == []

    monkeypatch.setattr(qp, "_resolve_api_key", lambda _label: "sk-test")
    assert provider.is_available() is True
    models = provider.list_installed_models()
    assert len(models) == 1 and models[0].provider_id == "ext.acme.openai-whisper"


def test_is_available_false_in_safe_mode(monkeypatch) -> None:
    monkeypatch.setattr(qp, "_safe_mode_active", lambda: True)
    monkeypatch.setattr(qp, "_resolve_api_key", lambda _label: "sk-test")
    assert qp.OpenAiWhisperProvider(_contribution()).is_available() is False


def test_transcribe_file_routes_to_shared_recording_engine(monkeypatch, tmp_path: Path) -> None:
    audio = tmp_path / "clip.mp3"
    audio.write_bytes(b"x")
    seen: dict[str, object] = {}

    def fake_transcribe(path, api_key, *, language=None, **options):  # noqa: ANN001, ANN202
        seen["path"] = path
        seen["api_key"] = api_key
        seen["language"] = language
        from quill.core.windows_dictation.file_transcript import FileTranscript, Paragraph

        assert options["approved"]() and not options["cancelled"]()
        return FileTranscript((Paragraph(0, "cloud transcript"),), 1.0, 2.0)

    monkeypatch.setattr("quill.core.transcription.openai_file.transcribe_file", fake_transcribe)
    monkeypatch.setattr(qp, "_resolve_api_key", lambda _label: "sk-test")

    provider = qp.OpenAiWhisperProvider(_contribution())
    result = provider.transcribe_file(
        TranscriptionRequest(
            source_path=audio, model_id="cloud", cloud_approved=True, language="es"
        )
    )
    assert result.full_text == "cloud transcript"
    assert seen["api_key"] == "sk-test"
    assert seen["language"] == "es"


def test_rest_cloud_provider_routes_to_transcribe_rest(monkeypatch, tmp_path: Path) -> None:
    audio = tmp_path / "clip.wav"
    audio.write_bytes(b"x")
    seen: dict[str, object] = {}

    def fake_transcribe_rest(spec, path, api_key, *, language=None, diarize=False):  # noqa: ANN001, ANN202
        seen["spec"] = spec
        seen["path"] = path
        seen["api_key"] = api_key
        seen["language"] = language
        seen["diarize"] = diarize
        return "groq transcript"

    monkeypatch.setattr(
        "quill.core.speech.cloud_transcribers.transcribe_rest", fake_transcribe_rest
    )
    monkeypatch.setattr(qp, "_resolve_api_key", lambda _label: "gk-test")

    provider = qp.build_provider(_contribution(id="ext.acme.groq", kind="groq"))
    assert isinstance(provider, qp.RestCloudProvider)
    result = provider.transcribe_file(
        TranscriptionRequest(
            source_path=audio, model_id="cloud", cloud_approved=True, language="en", diarize=True
        )
    )
    assert result.full_text == "groq transcript"
    assert seen["api_key"] == "gk-test"
    assert seen["language"] == "en"
    assert seen["diarize"] is True
    assert seen["spec"] is provider._spec  # the groq endpoint spec


def test_transcribe_file_without_key_raises(monkeypatch, tmp_path: Path) -> None:
    audio = tmp_path / "clip.mp3"
    audio.write_bytes(b"x")
    monkeypatch.setattr(qp, "_resolve_api_key", lambda _label: None)
    provider = qp.OpenAiWhisperProvider(_contribution())
    with pytest.raises(SpeechError, match="No API key"):
        provider.transcribe_file(
            TranscriptionRequest(source_path=audio, model_id="cloud", cloud_approved=True)
        )


def test_transcribe_file_over_size_limit_raises(monkeypatch, tmp_path: Path) -> None:
    audio = tmp_path / "big.mp3"
    audio.write_bytes(b"x" * 2048)
    monkeypatch.setattr(qp, "_resolve_api_key", lambda _label: "sk-test")
    provider = qp.OpenAiWhisperProvider(_contribution(max_file_mb=0.001))  # ~1 KB ceiling
    with pytest.raises(SpeechError, match="over the"):
        provider.transcribe_file(
            TranscriptionRequest(source_path=audio, model_id="cloud", cloud_approved=True)
        )


# ---------------------------------------------------------------------------
# Offline-safety: the offline path must never pick a network provider.
# ---------------------------------------------------------------------------


class _FakeNetworkProvider:
    requires_network = True
    id = "ext.cloud.x"
    display_name = "Cloud X"
    description = ""

    def is_available(self) -> bool:
        return True

    def list_installed_models(self):  # noqa: ANN201
        from quill.core.speech.provider import InstalledSpeechModel

        return [
            InstalledSpeechModel(
                id="cloud", display_name="Cloud", path=Path("x"), size_mb=0, provider_id=self.id
            )
        ]


def test_offline_transcribe_skips_network_provider() -> None:
    from quill.core.speech.transcribe import (
        has_installed_offline_model,
        transcribe_audio_file,
    )

    registry = SpeechProviderRegistry()
    registry.register(_FakeNetworkProvider())  # type: ignore[arg-type]

    # A network provider with an "installed" model must NOT satisfy the offline path.
    assert has_installed_offline_model(registry) is False
    with pytest.raises(SpeechError, match="No offline speech model"):
        transcribe_audio_file(Path("a.mp3"), registry=registry)


def test_default_registry_includes_active_quillin_providers(monkeypatch) -> None:
    monkeypatch.setattr(qp, "_resolve_api_key", lambda _label: "sk-test")
    qp.set_quillin_transcription_providers([_contribution()])
    from quill.core.speech.service import default_registry

    registry = default_registry()
    assert registry.get("ext.acme.openai-whisper") is not None


class _StubContributes:
    def __init__(self, providers):
        self.transcription_providers = tuple(providers)


class _StubManifest:
    def __init__(self, providers):
        self.contributes = _StubContributes(providers)


def test_register_from_manifests_collects_all_providers() -> None:
    manifests = [
        _StubManifest([_contribution(id="ext.a.w")]),
        _StubManifest([]),
        _StubManifest([_contribution(id="ext.b.w")]),
    ]
    qp.register_quillin_transcription_providers(manifests)
    assert len(qp.quillin_transcription_providers()) == 2


def test_register_from_empty_manifests_clears() -> None:
    qp.register_quillin_transcription_providers([_StubManifest([_contribution()])])
    assert qp.quillin_transcription_providers()
    qp.register_quillin_transcription_providers([])
    assert qp.quillin_transcription_providers() == []


@pytest.mark.parametrize("kind", ["openai_whisper", "groq"])
@pytest.mark.parametrize("safe", [False, True])
def test_host_refuses_without_permission_or_in_safe_mode(monkeypatch, tmp_path, kind, safe):
    path = tmp_path / "clip.mp3"
    path.write_bytes(b"x")
    monkeypatch.setattr(qp, "_safe_mode_active", lambda: safe)
    monkeypatch.setattr(qp, "_resolve_api_key", lambda _: pytest.fail("looked for key"))
    provider = qp.build_provider(_contribution(kind=kind))
    with pytest.raises(SpeechError, match="permission|off"):
        provider.transcribe_file(TranscriptionRequest(path, "cloud", cloud_approved=safe))


def test_manifest_cannot_raise_service_limit(monkeypatch, tmp_path):
    path = tmp_path / "clip.mp3"
    with path.open("wb") as target:
        target.truncate(25 * 1024 * 1024 + 1)
    monkeypatch.setattr(qp, "_resolve_api_key", lambda _: pytest.fail("over-size file"))
    provider = qp.OpenAiWhisperProvider(_contribution(max_file_mb=125))
    with pytest.raises(SpeechError, match="25 MB"):
        provider.transcribe_file(TranscriptionRequest(path, "cloud", cloud_approved=True))


@pytest.mark.parametrize(
    ("kind", "label"),
    [
        ("groq", "Groq API key"),
        ("elevenlabs", "ElevenLabs API key"),
        ("openai_whisper", ""),
    ],
)
def test_missing_manifest_label_selects_only_its_own_service(monkeypatch, kind, label):
    seen = []
    monkeypatch.setattr(qp, "_safe_mode_active", lambda: False)
    monkeypatch.setattr(qp, "_resolve_api_key", lambda key: seen.append(key) or None)
    provider = qp.build_provider(_contribution(kind=kind))
    assert provider is not None and not provider.is_available()
    assert seen == [label]
    assert qp.build_provider(_contribution(kind=kind, credential=label)) is not None


@pytest.mark.parametrize(
    ("kind", "label"),
    [
        ("groq", "ElevenLabs API key"),
        ("openai_whisper", "Groq API key"),
        ("elevenlabs", "unrelated"),
        ("azure_mai", ""),
        ("azure_fast", ""),
        ("gemini", ""),
    ],
)
def test_wrong_credentials_and_host_only_kinds_are_rejected_before_lookup(monkeypatch, kind, label):
    monkeypatch.setattr(qp, "_resolve_api_key", lambda _: pytest.fail("credential read"))
    assert qp.build_provider(_contribution(kind=kind, credential=label)) is None
