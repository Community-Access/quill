from __future__ import annotations

from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")


def test_export_speech_command_uses_selected_markdown_and_existing_worker(tmp_path, monkeypatch):
    from quill.apps import lite_speech_export_dialog as ui
    from quill.apps.lite_window_speech_export import DocumentSpeechExportMixin
    from quill.core.speech import editor_audio_export
    from quill.core.speech.document_speech import SynthesisSpec
    from quill.ui import dialog_contract, editor_audio_progress

    output = tmp_path / "speech.wav"
    messages = []
    captured = []

    class Host(DocumentSpeechExportMixin):
        path = tmp_path / "source.md"
        editor = SimpleNamespace(mode="plain")
        control = SimpleNamespace(
            GetStringSelection=lambda: "## Heading\n**Selected**",
            GetValue=lambda: "Do not export the rest",
            SetFocus=lambda: None,
        )

        def document_language(self):
            return "markdown"

        def _announce(self, message):
            messages.append(message)

    class Settings:
        go = SimpleNamespace(IsEnabled=lambda: True)
        format = SimpleNamespace(GetStringSelection=lambda: "WAV")

        def __init__(self, _owner, text, _label):
            captured.append(text)
            self.text = text

        def spec(self):
            return SynthesisSpec("sapi5", "voice")

        def spoken_text(self):
            return self.text

        def remember_settings(self):
            pass

        def approve_cloud(self, _text, _spec):
            return True

        def Destroy(self):
            pass

    class Save:
        def __init__(self, *_args, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def GetPath(self):
            return str(output)

    def fake_export(text, path, spec, **kwargs):
        assert text == "Heading\nSelected"
        assert path == output
        assert spec.voice == "voice"
        assert not kwargs["cloud_approved"]
        path.write_bytes(b"test audio")
        return path

    monkeypatch.setattr(ui, "SpeechExportDialog", Settings)
    monkeypatch.setattr(dialog_contract, "show_modal_dialog", lambda *_a, **_k: wx.ID_OK)
    monkeypatch.setattr(wx, "FileDialog", Save)
    monkeypatch.setattr(
        editor_audio_progress, "run_audio_job", lambda _a, _b, work: work(None, None)
    )
    monkeypatch.setattr(editor_audio_export, "export_editor_audio", fake_export)
    host = Host()
    host.cmd_export_speech_audio()
    assert captured == ["Heading\nSelected"]
    assert output.is_file()
    assert messages == [f"Speech audio saved to {output}."]


def test_empty_document_does_not_open_voice_dialog(monkeypatch):
    from quill.apps import lite_speech_export_dialog as ui
    from quill.apps.lite_window_speech_export import DocumentSpeechExportMixin

    class Host(DocumentSpeechExportMixin):
        editor = SimpleNamespace(mode="plain")
        control = SimpleNamespace(GetStringSelection=lambda: "", GetValue=lambda: " ")
        messages = []

        def document_language(self):
            return "plain"

        def _announce(self, message):
            self.messages.append(message)

    monkeypatch.setattr(ui, "SpeechExportDialog", lambda *_a: pytest.fail("empty export"))
    host = Host()
    host.cmd_export_speech_audio()
    assert host.messages == ["There is no readable text to export."]


def test_native_voice_dialog_switches_local_and_cloud_without_sending_document(monkeypatch):
    from quill.apps import lite_speech_export_dialog as ui
    from quill.core.read_aloud import VoiceOption
    from tests.wx_session import shared_wx_app

    try:
        shared_wx_app()
    except SystemExit:
        pytest.skip("Native wx display unavailable.")

    monkeypatch.setattr(ui.voices, "voice_options", lambda *_a, **_k: [VoiceOption("v", "Voice")])
    monkeypatch.setattr(ui.voices, "component_ready", lambda *_a, **_k: True)
    monkeypatch.setattr(ui.voices, "account_key", lambda _engine: "")
    monkeypatch.setattr(ui, "safe_mode", lambda _owner: False)
    parent = wx.Frame(None)
    dialog = ui.SpeechExportDialog(parent, "Private document", "Document")
    try:
        assert dialog.go.IsEnabled()
        assert dialog.voice.GetName() == "Voice"
        assert dialog.voice.GetHelpText()
        dialog.engine.SetSelection(7)  # ElevenLabs
        dialog._change_engine()
        assert not dialog.go.IsEnabled()  # no account secret
        assert dialog.account.IsEnabled()
        assert dialog.load.IsEnabled()
        assert dialog.model.GetCount() > 0
        assert dialog.format.GetCount() > 0
        dialog.key = "example-key"
        dialog._update_voice()
        assert dialog.go.IsEnabled()
        monkeypatch.setattr(dialog, "_message", lambda *_a, **_k: wx.NO)
        assert not dialog.approve_cloud("Private document", dialog.spec())
    finally:
        dialog.Destroy()
        parent.Destroy()
