"""Unsigned Windows portable smoke: real SAPI export and native voice chooser.

Run with the packaged portable python.exe, not the checkout's interpreter.
No user document, API key, network generation, or paid account is used.
"""

from __future__ import annotations

import os
import tempfile
import threading
import wave
from pathlib import Path

import wx

import quill
from quill.apps.lite_speech_export_dialog import SpeechExportDialog
from quill.core.ai.elevenlabs_tts import available
from quill.core.read_aloud import list_voices
from quill.core.speech.document_speech import SynthesisSpec
from quill.core.speech.editor_audio_export import export_editor_audio, prepare_editor_text


def main() -> None:
    portable = Path(os.environ["QUILL_APP_ROOT"]).resolve()
    assert Path(quill.__file__).resolve().is_relative_to(portable), "Not using the portable app"
    assert available(), "The bundled ElevenLabs gateway cannot import its SDK"
    rows = list_voices()
    assert rows, "No SAPI system voice discovered in the Windows test runner"
    app = wx.App(False)
    wx.HelpProvider.Set(wx.SimpleHelpProvider())
    frame = wx.Frame(None)
    dialog = SpeechExportDialog(frame, "Test document", "Current document: 13 characters")
    try:
        assert dialog.voice.GetCount() > 0
        assert dialog.go.IsEnabled()
        assert dialog.voice.GetHelpText()
        assert dialog.voice.GetName() == "Voice"
        with tempfile.TemporaryDirectory(prefix="quill-lite-speech-smoke-") as directory:
            audio = Path(directory) / "test.wav"
            text = prepare_editor_text("# Test\n**Speech export**", "markdown")
            assert text == "Test\nSpeech export"
            export_editor_audio(
                text,
                audio,
                SynthesisSpec("sapi5", voice=rows[0].id),
                cancel=threading.Event(),
            )
            with wave.open(str(audio), "rb") as wav:
                assert wav.getnframes() > 0
    finally:
        dialog.Destroy()
        frame.Destroy()
        app.Yield()
    print("QUILL Lite portable speech export smoke passed.")


if __name__ == "__main__":
    main()
