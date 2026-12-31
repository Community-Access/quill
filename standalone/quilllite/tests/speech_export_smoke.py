"""Unsigned Windows portable smoke: real SAPI export and native voice chooser.

Run with the packaged portable python.exe, not the checkout's interpreter.
No user document, API key, network generation, or paid account is used.
"""

from __future__ import annotations

import os
import tempfile
import wave
from pathlib import Path

import wx

import quill
from quill.apps.lite_speech_export_dialog import SpeechExportDialog
from quill.core.ai.elevenlabs_tts import available
from quill.core.read_aloud import list_voices


def exercise_editor_menu(source: Path, audio: Path) -> None:
    """Open a real Lite document and dispatch the real File-menu command.

    Automation only supplies the two modal choices and suppresses unrelated
    startup network services; native editor, menu, speech dialog, progress,
    worker, and WAV output all come from the packaged application.
    """
    from unittest.mock import patch

    from quill.apps.lite import QuillLiteApp
    from quill.core.lite.paths import confine_quill_data_if_portable, local_dir
    from quill.core.paths import use_running_app_data_dir
    from quill.ui import dialog_contract

    use_running_app_data_dir(local_dir)
    confine_quill_data_if_portable()

    class SmokeApp(QuillLiteApp):
        def _finish_startup(self) -> None:
            # No unrelated update, cloud services, or resume work on the CI host.
            pass

    real_modal = dialog_contract.show_modal_dialog

    def modal(dialog, title, *args, **kwargs):
        if isinstance(dialog, SpeechExportDialog):
            assert dialog.document_preview.IsEnabled()
            dialog.engine.SetSelection(0)
            dialog._change_engine()
            assert dialog.go.IsEnabled()
            wx.CallAfter(dialog.EndModal, wx.ID_OK)
        elif isinstance(dialog, wx.FileDialog) and title == "Save speech audio":
            dialog.SetPath(str(audio))
            return wx.ID_OK
        return real_modal(dialog, title, *args, **kwargs)

    app = SmokeApp([source], None)
    try:
        frame = app.active_frame
        assert frame is not None and frame.path == source
        bar = frame.GetMenuBar()
        item_id = bar.FindMenuItem("File", "Export to Speech Audio...")
        if item_id == wx.NOT_FOUND:
            file_menu = bar.GetMenu(0)
            item_id = next(
                item.GetId()
                for item in file_menu.GetMenuItems()
                if "Export to Speech Audio" in item.GetItemLabelText()
            )
        event = wx.CommandEvent(wx.EVT_MENU.typeId, item_id)
        with patch.object(dialog_contract, "show_modal_dialog", modal):
            assert frame.GetEventHandler().ProcessEvent(event), "Packaged menu is not bound"
        with wave.open(str(audio), "rb") as wav:
            assert wav.getnframes() > 0
    finally:
        app.shutting_down = True
        if app.shell is not None:
            app.shell.Destroy()
        app.Yield()


def main() -> None:
    portable = Path(os.environ["QUILL_APP_ROOT"]).resolve()
    assert Path(quill.__file__).resolve().is_relative_to(portable), "Not using the portable app"
    assert available(), "The bundled ElevenLabs gateway cannot import its SDK"
    assert list_voices(), "No SAPI system voice discovered in the Windows test runner"
    import ptts  # noqa: F401 -- verify the bundled offline voice package imports

    with tempfile.TemporaryDirectory(prefix="quill-lite-speech-smoke-") as directory:
        source = Path(directory) / "test.md"
        audio = Path(directory) / "test.wav"
        source.write_text("# Test\n**Speech export**", encoding="utf-8")
        exercise_editor_menu(source, audio)
    print("QUILL Lite packaged File-menu speech export passed.")


if __name__ == "__main__":
    main()
