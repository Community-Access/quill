"""Cloud setup handlers without a display, a provider account or an HTTP client."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import wx

from quill.core.windows_dictation import cloud_files as cloud
from quill.core.windows_dictation import cloud_files_run
from quill.ui import (
    dialog_contract,
    hosted_ai_chat,
    hosted_ai_choose_commands,
    transcription_queue_state,
    update_download,
)
from quill.ui.cloud_transcription_setup import CloudTranscriptionSetupDialog as Setup
from quill.ui.dictation_transcribe_cloud import TranscribeCloudRows
from quill.ui.transcribe_find_speakers import FindSpeakersOption
from quill.ui.work_progress_actions import ProgressActions


def _dialog():
    d = SimpleNamespace(_testing=False, _announce=MagicMock(), _say=MagicMock())
    for name in (
        "service",
        "key",
        "paste_key",
        "location",
        "get_key",
        "test",
        "save",
        "remove",
        "about",
    ):
        setattr(d, name, MagicMock())
    d.service.GetSelection.return_value = 0
    d.service_id = lambda: cloud.GEMINI
    d.key.GetValue.return_value = "mock-input"
    d.location.IsShown.return_value = False
    d.IsBeingDeleted = lambda: False
    d._inputs = lambda: Setup._inputs(d)
    d._tested = lambda text: Setup._tested(d, text)
    d._submit = MagicMock()
    return d


def test_setup_test_no_and_remove_no_leave_everything_alone(monkeypatch):
    d = _dialog()
    messages = []

    def answer(text, title, style, parent):
        assert style & wx.NO_DEFAULT and parent is d
        assert "mock-input" not in text
        messages.append(text)
        return wx.NO

    monkeypatch.setattr(dialog_contract, "show_message_box", answer)
    monkeypatch.setattr(cloud, "remove_service", lambda *_: pytest.fail("removed"))
    Setup._on_test(d)
    Setup._on_remove(d)
    d._submit.assert_not_called()
    assert "three seconds of generated silence" in messages[0]
    assert "Google Gemini" in messages[1]


def test_test_freezes_account_without_leaving_focus_on_disabled_control(monkeypatch):
    d = _dialog()
    d.test.HasFocus.return_value = True
    d.remove.IsEnabled.return_value = False
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *a: wx.YES)
    monkeypatch.setattr(wx, "CallAfter", lambda func, *args: func(*args))
    monkeypatch.setattr(cloud_files_run, "check_service", lambda *a: "Mock answer.")
    Setup._on_test(d)
    assert d._testing
    d.about.SetFocus.assert_called_once()
    for control in d._inputs():
        control.Enable.assert_called_with(False)
    Setup._on_test(d)
    d._submit.assert_called_once()
    args, callbacks = d._submit.call_args
    callbacks["on_success"](args[0], args[1]())
    assert not d._testing
    d.test.Enable.assert_called_with(True)
    d.remove.Enable.assert_called_with(False)
    d._say.assert_called_once_with("Mock answer.")


def test_closed_setup_ignores_late_result_and_unknown_errors_are_private(monkeypatch):
    d = _dialog()
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *a: wx.YES)
    monkeypatch.setattr(wx, "CallAfter", lambda func, *args: func(*args))
    Setup._on_test(d)
    failed = d._submit.call_args.kwargs["on_failure"]
    d.IsBeingDeleted = lambda: True
    failed("", RuntimeError("mock-input"))
    d._say.assert_not_called()
    d.IsBeingDeleted = lambda: False
    failed("", RuntimeError("mock-input"))
    assert "mock-input" not in d._say.call_args.args[0]


def test_paste_uses_only_the_masked_control(monkeypatch):
    d = _dialog()
    Setup._on_paste_key(d)
    d.key.SelectAll.assert_called_once()
    d.key.Paste.assert_called_once()
    d.key.GetValue.assert_not_called()
    d._submit.assert_not_called()


@pytest.mark.parametrize("selection", [0, 1, -1])
def test_progress_keeps_settings_and_offers_account_setup(monkeypatch, selection):
    picker = MagicMock()
    picker.__enter__.return_value = picker
    modal = MagicMock(return_value=wx.ID_OK if selection != -1 else wx.ID_CANCEL)
    picker.GetSelection.return_value = selection
    monkeypatch.setattr(wx, "SingleChoiceDialog", lambda *args: picker)
    host = SimpleNamespace(
        cmd_cloud_transcription_setup=MagicMock(),
        cmd_dictation_settings=MagicMock(),
        _show_modal_dialog=modal,
    )
    frame = SimpleNamespace(_host=host)
    ProgressActions._settings(frame)
    modal.assert_called_once_with(picker, "Progress Settings")
    picker.ShowModal.assert_not_called()
    assert host.cmd_dictation_settings.call_count == (selection == 0)
    assert host.cmd_cloud_transcription_setup.call_count == (selection == 1)
    if selection == 1:
        host.cmd_cloud_transcription_setup.assert_called_once_with(parent=frame)


@pytest.mark.parametrize(
    ("question", "provider"),
    [
        ("How do I get speaker labels from Microsoft?", "azure"),
        ("Set up transcription with Google Gemini", "gemini"),
        ("Set up cloud transcription for OpenAI", "openai"),
    ],
)
@pytest.mark.parametrize("yes", [False, True])
def test_ask_answers_locally_before_sending_a_prompt(monkeypatch, question, provider, yes):
    def answer(text, title, style, parent):
        assert style & wx.NO_DEFAULT
        assert "never in Ask" in text
        return wx.YES if yes else wx.NO

    monkeypatch.setattr(dialog_contract, "show_message_box", answer)
    frame = SimpleNamespace(
        _busy=False, _message=MagicMock(), _status=MagicMock(), _service=MagicMock()
    )
    frame._message.GetValue.return_value = question
    host = SimpleNamespace(cmd_cloud_transcription_setup=MagicMock())
    hosted_ai_chat._talk_to_it(frame, host)
    hosted_ai_chat.AiChatFrame._send(frame)
    assert not frame._service.mock_calls
    if yes:
        host.cmd_cloud_transcription_setup.assert_called_once_with(
            parent=frame, service_id=provider
        )
    else:
        host.cmd_cloud_transcription_setup.assert_not_called()


def test_which_ai_names_current_engine_when_a_different_one_was_last(monkeypatch):
    service = SimpleNamespace(which_ai=lambda: "My chat connection.")
    host = SimpleNamespace(
        cmd_transcribe_audio_file=lambda: None,
        _announce=MagicMock(),
        _ai_switched_on=lambda: True,
        _ai_service=lambda: service,
    )
    job = SimpleNamespace(model=cloud.AZURE_MAI_MODEL)
    active = SimpleNamespace(current=SimpleNamespace(job=job))
    monkeypatch.setattr(transcription_queue_state, "runtime_queue", lambda: active)
    monkeypatch.setattr(cloud, "_LAST", {"model": cloud.GEMINI_MODEL})
    hosted_ai_choose_commands.ChooseAiMixin.cmd_ai_which(host)
    line = host._announce.call_args.args[0]
    assert "MAI-Transcribe-2" in line and "Microsoft" in line and "Gemini" not in line


def test_service_speakers_skip_local_download_and_restore_local_choices():
    option = FindSpeakersOption.__new__(FindSpeakersOption)
    option.box = MagicMock()
    state = [True]
    option.box.SetValue.side_effect = lambda value: state.__setitem__(0, value)
    option.box.GetValue.side_effect = lambda: state[0]
    option.count = MagicMock()
    option.count.GetSelection.return_value = 2
    option._ready = lambda: pytest.fail("asked for downloads")
    option._on_change = None
    option._remote_labels = option._service_choice = False
    option._local_help = "local help"
    option.for_model(cloud.GEMINI_MODEL)
    assert not option.value
    option.box.SetValue(True)
    option._on_tick(MagicMock())
    assert option.value and option.speaker_count == 0
    assert option.estimate_lines(3600) == []
    option.count.Enable.assert_called_with(False)
    option.for_model("moonshine")
    assert option.value and option.speaker_count == 3
    option.count.Enable.assert_called_with(True)
    option.box.SetHelpText.assert_called_with("local help")


def test_old_model_discovery_cannot_restore_removed_service(monkeypatch):
    rows = TranscribeCloudRows()
    rows._init_cloud(lambda _: None, True)
    rows.model = MagicMock()
    rows._fill_models = MagicMock()
    pending = []
    monkeypatch.setattr(wx, "CallAfter", lambda fn, *args: fn(*args))
    monkeypatch.setattr(
        update_download,
        "thread_submit",
        lambda _, work, on_success: pending.append((work, on_success)),
    )
    rows._load_cloud()
    pending[0][1]("", ([], False))
    rows._on_add_cloud()
    pending[2][1]("", ([], True))
    pending[1][1]("", ["gpt-transcribe"])
    assert rows._openai == [] and rows._openai_off
