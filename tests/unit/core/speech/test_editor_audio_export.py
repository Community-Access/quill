from __future__ import annotations

import threading
import wave
from pathlib import Path

import pytest

from quill.core.ai.tts import TTSCancelledError
from quill.core.speech import editor_audio_export as export
from quill.core.speech.document_speech import CLOUD_ENGINES, SUPPORTED_ENGINES, SynthesisSpec


def test_markdown_and_html_are_cleaned_without_treating_plain_text_as_markdown():
    assert export.prepare_editor_text(
        "# Title\n**bold** [link](https://example.com)", "markdown"
    ) == ("Title\nbold link")
    assert (
        export.prepare_editor_text(
            "<h1>Title</h1><p>One &amp; <a href='https://example.com'>two</a></p>"
            "<script>hidden</script>",
            "html",
        )
        == "Title\nOne & two"
    )
    assert export.prepare_editor_text("# literal", "plain") == "# literal"


def test_voice_format_capabilities():
    for engine in SUPPORTED_ENGINES + CLOUD_ENGINES:
        assert export.available_formats(engine, ffmpeg=True) == export.FORMATS
        assert export.available_formats(engine, ffmpeg=False) == (
            ("mp3",) if engine == "elevenlabs" else ("wav",)
        )
    assert export.available_formats("openai", ffmpeg=True) == ()


def _wav(path: Path) -> None:
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(bytes(320))


def test_local_document_and_failure_preserve_previous_file(tmp_path, monkeypatch):
    out = tmp_path / "out.wav"
    calls = []

    def synth(text, path):
        calls.append(text)
        _wav(path)

    monkeypatch.setattr(export, "make_synthesizer", lambda _spec: synth)
    spec = SynthesisSpec("sapi5")
    cancel = threading.Event()
    assert export.export_editor_audio("Hello world.", out, spec, cancel=cancel) == out
    assert calls == ["Hello world."]
    before = out.read_bytes()
    with pytest.raises(FileExistsError):
        export.export_editor_audio("New text", out, spec, cancel=cancel)

    def cancelled(_text, path):
        _wav(path)
        cancel.set()

    monkeypatch.setattr(export, "make_synthesizer", lambda _spec: cancelled)
    with pytest.raises(TTSCancelledError):
        export.export_editor_audio("New text", out, spec, cancel=cancel, overwrite=True)
    assert out.read_bytes() == before


@pytest.mark.parametrize("engine", CLOUD_ENGINES)
def test_cloud_requires_explicit_approval_and_key(tmp_path, monkeypatch, engine):
    from quill.core.ai import cloud_tts

    def forbidden(*args, **kwargs):
        pytest.fail("Cloud dispatch without consent")

    monkeypatch.setattr(cloud_tts, "export_audio", forbidden)
    output = tmp_path / ("out.mp3" if engine == "elevenlabs" else "out.wav")
    with pytest.raises(PermissionError):
        export.export_editor_audio(
            "Private document",
            output,
            SynthesisSpec(engine, api_key="test"),
            cancel=threading.Event(),
        )
    with pytest.raises(PermissionError):
        export.export_editor_audio(
            "Private document",
            output,
            SynthesisSpec(engine),
            cancel=threading.Event(),
            cloud_approved=True,
        )
    assert not output.exists()


def test_approved_online_export_dispatches_exact_prepared_text_and_credentials(
    tmp_path, monkeypatch
):
    from quill.core.ai import cloud_tts
    from quill.core.windows_dictation import cloud_files

    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    calls = []

    def gemini(provider, text, path, key, **opts):
        calls.append((provider, text, key, opts["voice"], opts["model"]))
        _wav(path)
        return path

    monkeypatch.setattr(cloud_tts, "export_audio", gemini)
    output = tmp_path / "out.wav"
    spec = SynthesisSpec("gemini", "Voice", api_key="fixture", model="Model")
    text = export.prepare_editor_text("<h1>Heading</h1><script>hidden</script>", "html")
    export.export_editor_audio(text, output, spec, cancel=threading.Event(), cloud_approved=True)
    assert calls == [("gemini", "Heading", "fixture", "Voice", "Model")]
    assert output.is_file()
    assert "fixture" not in repr(spec)

    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: True)
    with pytest.raises(PermissionError):
        export.export_editor_audio(
            text, tmp_path / "safe.wav", spec, cancel=threading.Event(), cloud_approved=True
        )
    assert len(calls) == 1


def test_new_destination_is_not_overwritten_when_created_during_synthesis(tmp_path, monkeypatch):
    output = tmp_path / "out.wav"

    def synth(_text, path):
        output.write_bytes(b"another process owns this file")
        _wav(path)

    monkeypatch.setattr(export, "make_synthesizer", lambda _spec: synth)
    with pytest.raises(FileExistsError):
        export.export_editor_audio(
            "hello", output, SynthesisSpec("sapi5"), cancel=threading.Event()
        )
    assert output.read_bytes() == b"another process owns this file"


def test_preview_is_a_bounded_prepared_passage():
    text = "First sentence. " * 100
    sample = export.document_preview_text(text)
    assert text.startswith(sample)
    assert len(sample) <= export.PREVIEW_MAX_CHARS
    assert sample.endswith((".", "sentence", "First"))
    assert export.document_preview_text("  small selection  ") == "small selection"
    assert len(export.document_preview_text("a" * 1000)) == export.PREVIEW_MAX_CHARS
