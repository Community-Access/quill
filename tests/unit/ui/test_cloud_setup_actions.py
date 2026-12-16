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


def test_test_freezes_account_without_leaving_focus_on_disabled_control(monkeypatch, wx_call_after):
    d = _dialog()
    d.test.HasFocus.return_value = True
    d.remove.IsEnabled.return_value = False
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *a: wx.YES)
    wx_call_after()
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


def test_closed_setup_ignores_late_result_and_unknown_errors_are_private(
    monkeypatch, wx_call_after
):
    d = _dialog()
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *a: wx.YES)
    wx_call_after()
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


def test_old_model_discovery_cannot_restore_removed_service(monkeypatch, wx_call_after):
    rows = TranscribeCloudRows()
    rows._init_cloud(lambda _: None, True)
    rows.model = MagicMock()
    rows._fill_models = MagicMock()
    pending = []
    wx_call_after()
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


def test_confirming_remove_moves_focus_before_disabling_the_button(monkeypatch):
    """The active control stays valid during a complete reset of the service."""
    d = _dialog()
    order = []
    d.service.SetFocus.side_effect = lambda: order.append("service")
    d.remove.Enable.side_effect = lambda enabled: order.append(("remove", enabled))
    d.location_label = MagicMock()
    d.Layout = MagicMock()
    d.privacy = MagicMock()
    d._fill_about = MagicMock()
    d._show_service = lambda: Setup._show_service(d)
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *a: wx.YES)
    monkeypatch.setattr(cloud, "remove_service", lambda *_: "Recordings switched off.")
    monkeypatch.setattr(cloud, "service_state", lambda *_: cloud.ServiceState(True, True))
    Setup._on_remove(d)
    assert order == ["service", ("remove", False)]
    assert d.changed
    d._say.assert_called_once_with("Recordings switched off.")


@pytest.mark.parametrize(
    "origin", ["service", "key", "paste_key", "location", "test", "remove", "about"]
)
def test_test_mnemonic_protects_focused_input_and_preserves_the_readers_place(monkeypatch, origin):
    d = _dialog()
    events = []
    for control in d._inputs():
        control.HasFocus.return_value = control is getattr(d, origin)
        control.Enable.side_effect = lambda enabled: events.append(("enabled", enabled))
    d.about.SetFocus.side_effect = lambda: events.append("about")
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *a: wx.YES)
    Setup._on_test(d)
    assert events == ([] if origin == "about" else ["about"]) + [("enabled", False)] * len(
        d._inputs()
    )
    d._submit.assert_called_once()


@pytest.mark.parametrize(
    "model_id",
    ["openai:gpt-transcribe", cloud.GEMINI_MODEL, cloud.AZURE_MAI_MODEL, cloud.AZURE_FAST_MODEL],
)
def test_first_minute_explains_the_local_choice_for_each_cloud_model(
    monkeypatch, tmp_path, model_id
):
    from quill.core.windows_dictation import file_models, openai_models
    from quill.ui.dictation_transcribe_dialog import TranscribeFileDialog
    from quill.ui.transcribe_first_minute import FirstMinute

    monkeypatch.setattr(openai_models, "cloud_problem", lambda **_k: "")
    models = file_models.file_models(
        "en",
        ["gpt-transcribe"],
        installed=(),
        cloud=[
            (cloud.GEMINI_MODEL, "Gemini", "Test"),
            (cloud.AZURE_FAST_MODEL, "Fast", "Test"),
            (cloud.AZURE_MAI_MODEL, "MAI", "Test"),
        ],
    )
    selected = next(row for row in models if row.id == model_id)
    recording = tmp_path / "example.wav"
    recording.write_bytes(b"not audio")
    dialog = SimpleNamespace(_paths=[recording], selected_model=lambda: selected)
    dialog._problem = lambda: TranscribeFileDialog._problem(dialog)
    dialog.sample_problem = lambda: TranscribeFileDialog.sample_problem(dialog)
    notices = []
    preview = SimpleNamespace(
        running=False, _dialog=dialog, _make_job=MagicMock(), _say=notices.append
    )
    FirstMinute.press(preview)
    assert len(notices) == 1
    assert "Choose a model on this computer" in notices[0]
    assert "No audio was sent" in notices[0]
    preview._make_job.assert_not_called()


def test_recording_uia_fixture_cannot_read_or_change_any_live_key(tmp_path):
    from quill.core.windows_dictation import openai_models
    from quill.platform.windows import credential_manager
    from tests.uia.recording_host import isolated_recordings

    original = cloud.store
    with isolated_recordings(tmp_path):
        assert cloud.store is not original
        assert cloud.store.folder() == tmp_path
        assert not cloud.offered_models()
        assert not openai_models.load_key()
        assert not credential_manager.load_generic_credential("synthetic")
        for guarded in (
            cloud.store.save_ai_key,
            cloud.store.save_azure_key,
            cloud.store.delete_azure_key,
            credential_manager.save_generic_credential,
            credential_manager.delete_generic_credential,
            openai_models.list_transcription_models,
            cloud_files_run.check_service,
        ):
            with pytest.raises(AssertionError, match="recording UIA test"):
                guarded()
    assert cloud.store is original


@pytest.mark.parametrize("safe", [False, True])
def test_progress_account_route_uses_the_progress_owner_and_obeys_safe_mode(monkeypatch, safe):
    """Follow the actual two-step dispatch. No settings, credentials or network."""
    from quill.ui import cloud_transcription_setup
    from quill.ui.windows_dictation_transcribe import DictationTranscribeMixin

    class Host(DictationTranscribeMixin):
        _safe_mode = safe
        _dictation_say = MagicMock()
        cmd_dictation_settings = MagicMock()
        _dictation_run_modal = MagicMock(return_value=wx.ID_CANCEL)
        _show_modal_dialog = MagicMock(return_value=wx.ID_OK)

    host = Host()
    progress = SimpleNamespace(_host=host)
    picker = MagicMock()
    picker.__enter__.return_value = picker
    picker.GetSelection.return_value = 1
    construct = MagicMock(return_value=picker)
    setup = MagicMock()
    monkeypatch.setattr(wx, "SingleChoiceDialog", construct)
    monkeypatch.setattr(cloud, "safe_mode_on", lambda: False)
    monkeypatch.setattr(cloud_transcription_setup, "CloudTranscriptionSetupDialog", setup)
    ProgressActions._settings(progress)
    parent, prompt, title, options = construct.call_args.args
    assert parent is progress and prompt == "Which settings do you want to open?"
    assert title == "Progress Settings" and options == [
        "App settings",
        "Set Up Cloud Transcription",
    ]
    host._show_modal_dialog.assert_called_once_with(picker, title)
    help_text = picker.SetHelpText.call_args.args[0]
    assert all(option in help_text for option in options)
    picker.__exit__.assert_called_once()
    host.cmd_dictation_settings.assert_not_called()
    if safe:
        setup.assert_not_called()
        host._dictation_run_modal.assert_not_called()
        host._dictation_say.assert_called_once_with(cloud.SAFE_MODE_SENTENCE)
    else:
        setup.assert_called_once_with(progress, service_id="", announce=host._dictation_say)
        host._dictation_run_modal.assert_called_once_with(
            setup.return_value, "Set Up Cloud Transcription"
        )
        setup.return_value.Destroy.assert_called_once_with()
        host._dictation_say.assert_not_called()
