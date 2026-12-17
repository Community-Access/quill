"""Verify Shift+F5 and Cast's Make a Transcript through the four actual hosts."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
import wx

from quill.apps.lite_window import DocumentFrame
from quill.apps.transcribe import QuillTranscribeFrame
from quill.core.lite.commands_dictation import DICTATION_ROWS
from quill.core.transcribe.parity import SHARED_COMMANDS, menu_key
from quill.core.windows_dictation import cloud_files
from quill.core.windows_dictation.cloud_file_consent import source_identity
from quill.core.windows_dictation.preferences import DictationPreferences
from quill.ui import (
    dialog_contract,
    dictation_transcribe_dialog,
    transcribe_local_models,
    transcription_queue_runtime,
)
from quill.ui.dictation_transcribe_dialog import TranscribeFileDialog as NativeRecordingDialog
from quill.ui.main_frame import MainFrame
from tests.recording_models import bundle
from tests.recording_models import speech_files as speech_files
from tests.unit.apps.test_cast_recording import cast as cast
from tests.unit.apps.test_cast_transcription_recovery import Picker
from tests.unit.apps.test_cast_transcription_recovery import session as session

_COMMAND = "tools.windows_dictation_transcribe_file"
_HOSTS = ("QUILL Transcribe", "QUILL", "QUILL Lite", "QUILL Cast")


def _command(name, cast_host):
    """Use each shipped menu dispatch. Don't initialize a desktop or user profile."""
    if name == "QUILL Cast":
        return cast_host, cast_host.podcast_make_transcript
    if name == "QUILL":
        host = MainFrame.__new__(MainFrame)
        host.commands = Mock()
        host._binding_for = Mock(return_value="Shift+F5")
        host._register_windows_dictation_commands()
        [start] = [
            call.args[2]
            for call in host.commands.try_register.call_args_list
            if call.args[0] == _COMMAND
        ]
    elif name == "QUILL Lite":
        host = DocumentFrame.__new__(DocumentFrame)
        host.app = SimpleNamespace(frames=[host])
        [method] = [row[3] for row in DICTATION_ROWS if row[2] == "Shift+F5"]
        start = getattr(host, method)
    else:
        host = QuillTranscribeFrame.__new__(QuillTranscribeFrame)
        assert menu_key(_COMMAND) == "Shift+F5"
        start = getattr(host, SHARED_COMMANDS[_COMMAND])
    assert host._dictation_app_name() == name
    host._dictation_preferences = DictationPreferences
    host._dictation_parent = lambda: None
    host._dictation_say = Mock()
    return host, start


class FilePicker(Picker):
    """Keep the real Browse and file selection handlers. Simulate the duration worker."""

    _on_browse = dictation_transcribe_dialog.TranscribeFileDialog._on_browse
    set_paths = dictation_transcribe_dialog.TranscribeFileDialog.set_paths
    _show_paths = dictation_transcribe_dialog.TranscribeFileDialog._show_paths
    _fixed = False


@pytest.mark.parametrize("name", _HOSTS)
@pytest.mark.parametrize("action", ["missing", "installed", "start", "cloud", "changed", "safe"])
def test_recording_command(name, action, session, speech_files, monkeypatch, tmp_path):
    cast_host, _, episode, installed = session
    host, invoke = _command(name, cast_host)
    host._safe_mode = action == "safe"
    host._transcribe_keywords = lambda: ()
    host._transcribe_remember_speakers = Mock()
    if action == "installed":
        bundle(speech_files, "whisper", "en")
    monkeypatch.setattr(dictation_transcribe_dialog, "TranscribeFileDialog", FilePicker)
    recording = tmp_path / "Shared Recording.wav"
    recording.write_bytes(b"synthetic")
    file_dialog = MagicMock()
    file_dialog.__enter__.return_value.GetPaths.return_value = [str(recording)]
    monkeypatch.setattr(wx, "FileDialog", Mock(return_value=file_dialog))
    monkeypatch.setattr(dictation_transcribe_dialog, "show_modal_dialog", lambda *_: wx.ID_OK)
    monkeypatch.setattr(transcription_queue_runtime, "queue_text", lambda *_: "")
    queue = Mock(return_value=[SimpleNamespace(operation="queued")])
    monkeypatch.setattr(transcription_queue_runtime, "enqueue_many", queue)
    monkeypatch.setattr(cloud_files, "_switched_off", lambda: set())
    account = ["synthetic one"]
    monkeypatch.setattr(cloud_files, "_key_for", lambda _: account[0])

    def confirm(text, title, flags, parent):
        assert flags & wx.NO_DEFAULT and "USD" in text and "at list price" in text
        assert selected.name in text and "actual charges may differ" in text
        queue.assert_not_called()
        if action == "changed":
            account[0] = "synthetic two"
            return wx.YES
        return wx.NO

    prompt = Mock(side_effect=confirm)
    monkeypatch.setattr(dialog_contract, "show_message_box", prompt)

    def setup(parent):
        parent.show_cloud([(cloud_files.GEMINI_MODEL, "Google Gemini", "offline test")])

    host.cmd_cloud_transcription_setup = Mock(side_effect=setup)
    selected = tmp_path / "blueberry.test" if name == "QUILL Cast" else recording

    def browse(parent, offer, announce):
        assert offer.title == (episode.title if name == "QUILL Cast" else selected.name)
        assert offer.subject == ("episode" if name == "QUILL Cast" else "recording")
        assert offer.recommended in offer.models
        if action == "missing":
            return None
        model = offer.recommended
        installed.add(model.id)
        offer.start = action == "start"
        return model

    monkeypatch.setattr(transcribe_local_models, "_speech_models", browse)

    def interact(dialog, title):
        assert title == "Transcribe a Recording"
        if name != "QUILL Cast":
            assert not dialog._paths
            dialog._on_browse(None)
            dialog.file.SetFocus.assert_called_once()
            dialog._durations[selected] = (True, 3600.0)
            dialog._sources[selected] = source_identity(selected)
        assert list(dialog._paths) == [selected]
        before = dialog.result
        if action == "installed":
            assert dialog.selected_model().id == "whisper"
        else:
            assert dialog.selected_model() is None
        if action in ("cloud", "changed", "safe"):
            dialog._on_add_cloud()
            assert dialog.selected_model() is None and dialog.choice() is None
            if action == "safe":
                host.cmd_cloud_transcription_setup.assert_not_called()
                assert "Safe Mode" in dialog.local.message
            else:
                host.cmd_cloud_transcription_setup.assert_called_once_with(parent=dialog)
                dialog.model.SetFocus.assert_called_once()
                dialog.model.SetSelection(0)
                dialog._on_model_choice(None)
                dialog._on_ok(Mock())
                assert dialog.choice().model.cloud
        else:
            dialog.local.button.Enable.assert_called_with(True)
            dialog.local.download()
            if action == "missing":
                dialog.local.button.SetFocus.assert_called_once()
                assert dialog.selected_model() is None
            else:
                dialog.model.SetFocus.assert_called_once()
                assert installed.issubset({row.id for row in dialog._models})
                if action == "installed":
                    assert dialog.selected_model().id == "whisper"
                else:
                    dialog.EndModal.assert_called_once_with(wx.ID_OK)
                    assert dialog.choice().model.id in installed
        assert dialog.result == before and list(dialog._paths) == [selected]
        queue.assert_not_called()
        prompt.assert_not_called()
        return wx.ID_OK if dialog.choice() else wx.ID_CANCEL

    host._dictation_run_modal = Mock(side_effect=interact)
    invoke()
    host._dictation_run_modal.assert_called_once()
    host._dictation_run_modal.call_args.args[0].Destroy.assert_called_once()
    if action == "start":
        queue.assert_called_once()
        [job] = queue.call_args.args[0]
        assert job.path == selected and job.model in installed
        assert not queue.call_args.kwargs["cloud_approved"]
    else:
        queue.assert_not_called()
    assert prompt.call_count == int(action in ("cloud", "changed"))


@pytest.mark.parametrize("name", _HOSTS)
def test_native_more_models_from_each_host(
    name, session, speech_files, wx_session_app, monkeypatch, tmp_path
):
    """Exercise the actual wx button + nested picker without a download or account lookup."""
    from quill.core.windows_dictation import audio_file
    from quill.ui import dictation_models_dialog
    from quill.ui.app_context_help import ensure_help_provider
    from tests.recording_models import wait_for_models

    ensure_help_provider()
    cast_host, _, _, _ = session
    bundle(speech_files, "whisper", "en")
    host, invoke = _command(name, cast_host)
    host._safe_mode = False
    host._dictation_parent = lambda: None
    host._dictation_say = Mock()
    monkeypatch.setattr(transcription_queue_runtime, "queue_text", lambda *_: "")
    queue = Mock()
    monkeypatch.setattr(transcription_queue_runtime, "enqueue_many", queue)
    monkeypatch.setattr(audio_file, "duration_of", lambda *_: 30)
    monkeypatch.setattr(dictation_models_dialog, "downloading", lambda _: False)

    def create(parent, **options):
        options["load_openai"] = False
        return NativeRecordingDialog(parent, weak=True, **options)

    monkeypatch.setattr(dictation_transcribe_dialog, "TranscribeFileDialog", create)
    seen = []

    def browse(picker, title):
        assert title == "Speech Models" and picker._recording.title
        assert picker._recording.start_button.GetHelpText()
        assert picker.models.GetName() and picker.details.GetName()
        assert picker.download.IsEnabled()
        seen.append(title)
        return wx.ID_CANCEL

    monkeypatch.setattr(transcribe_local_models, "show_modal_dialog", browse)

    def interact(dialog, title):
        assert title == "Transcribe a Recording"
        if name != "QUILL Cast":
            recording = tmp_path / "Shared Recording.wav"
            recording.write_bytes(b"synthetic")
            dialog.set_paths([recording])
        wait_for_models(dialog)
        assert dialog.selected_model().id == "whisper"
        assert dialog.add_cloud.IsEnabled()
        before = dialog.current_choice()
        button = dialog.local.button
        assert button.IsEnabled() and button.GetHelpText()
        event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
        event.SetEventObject(button)
        button.GetEventHandler().ProcessEvent(event)
        assert seen == ["Speech Models"]
        assert dialog.current_choice() == before and dialog.choice() is None
        return wx.ID_CANCEL

    host._dictation_run_modal = Mock(side_effect=interact)
    invoke()
    host._dictation_run_modal.assert_called_once()
    queue.assert_not_called()
