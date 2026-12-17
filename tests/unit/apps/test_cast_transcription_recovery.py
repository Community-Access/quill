"""Cast and shared dialog commands. No provider, user files or native decoder."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.core.podcasts import chapter_list
from quill.core.windows_dictation import cloud_files, file_transcribe, model_store
from quill.core.windows_dictation import recording_models as local
from quill.core.windows_dictation.file_queue import TranscriptionQueue
from quill.core.windows_dictation.file_transcript import FileTranscript
from quill.ui import (
    dialog_contract,
    dictation_transcribe_dialog,
    transcribe_local_models,
    transcription_notify,
    transcription_queue_runtime,
)
from quill.ui.dictation_transcribe_dialog import TranscribeFileDialog
from quill.ui.podcasts import recording
from tests.recording_models import bundle
from tests.recording_models import speech_files as speech_files
from tests.unit.apps.test_cast_recording import cast as cast


class Choice:
    """Simulate a native list that initially picks its first option on Set."""

    def __init__(self):
        self.index = -1
        self.SetFocus = Mock()

    def Set(self, labels):
        self.index = 0 if labels else -1

    def SetSelection(self, value):
        self.index = value

    def GetSelection(self):
        return self.index


class Picker:
    """Use the production selection, validation and job builder with inert controls."""

    selected_model = TranscribeFileDialog.selected_model
    current_choice = TranscribeFileDialog.current_choice
    _on_model_choice = TranscribeFileDialog._on_model_choice
    _on_ok = TranscribeFileDialog._on_ok
    _problem = TranscribeFileDialog._problem
    _can_translate = TranscribeFileDialog._can_translate
    _on_add_cloud = TranscribeFileDialog._on_add_cloud
    _init_cloud = TranscribeFileDialog._init_cloud
    _fill_models = TranscribeFileDialog._fill_models
    show_cloud = TranscribeFileDialog.show_cloud
    choice = TranscribeFileDialog.choice

    def __init__(self, parent, **options):
        self._paths = options["paths"]
        from quill.core.windows_dictation.cloud_file_consent import source_identity

        self._durations = {path: (True, 3600.0) for path in self._paths}
        self._sources = {path: source_identity(path) for path in self._paths}
        self._measure = Mock()
        self._selected_model_id = None
        self._model_scan_pending = False
        self._model_scan_error = ""
        self._openai = []
        self._safe = options["safe_mode"]
        self._init_cloud(options["setup_cloud"], False, self._safe)
        self.purpose = options["purpose"]
        self.result = options["result"]
        self.model = Choice()
        self.file = Mock()
        self.about = Mock()
        self.speakers = SimpleNamespace(value=True, speaker_count=options["speaker_count"])
        self.timestamps = Mock()
        self.timestamps.GetValue.return_value = True
        self.translate = Mock()
        self.translate.GetValue.return_value = False
        self.obey = Mock()
        self.obey.GetValue.return_value = False
        self._language = lambda: options["language"]
        self._warn = Mock()
        self._describe = Mock()
        self.EndModal = Mock()
        self.IsModal = lambda: True
        self.Destroy = Mock()
        self.chosen = None
        self.local = transcribe_local_models.RecordingModels(
            self, options["saved_model"], options["announce"], self._safe
        )
        self.local.button = Mock()
        self.local.inventory = local.inventory()
        self._fill_models()


@pytest.fixture
def session(monkeypatch, cast, speech_files):
    host, show, episode, _ = cast
    installed = set()
    monkeypatch.setattr(model_store, "installed", lambda m: m.id in installed)
    monkeypatch.setattr(dictation_transcribe_dialog, "TranscribeFileDialog", Picker)
    monkeypatch.setattr(transcription_notify, "finish_dialog_download", Mock())
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    monkeypatch.setattr(cloud_files, "_key_for", lambda provider: pytest.fail("account access"))
    monkeypatch.setattr(
        file_transcribe.FileTranscriber, "_recording", lambda *_args: FileTranscript((), 0.1, 0.1)
    )
    return host, show, episode, installed


def drive(host, action):
    def modal(dialog, title):
        assert title == "Transcribe a Recording"
        action(dialog)
        return wx.ID_OK if dialog.choice() else wx.ID_CANCEL

    host._show_modal_dialog.side_effect = modal


@pytest.mark.parametrize("action", ["download", "choose", "cancel", "changed", "start"])
def test_make_transcript_with_a_working_local_model(
    session, speech_files, monkeypatch, tmp_path, action
):
    host, _show, _episode, installed = session
    bundle(speech_files, "whisper", "en")

    def browse(parent, offer, announce):
        assert offer.subject == "episode" and offer.title == "Blueberries"
        assert offer.recommended in offer.models
        assert "smallest available download for English" in offer.explanation()
        assert not offer.start and not offer.use
        assert len(offer.models) > 1
        if action == "cancel":
            return None
        selected = next(row for row in offer.models if row.id == "whisper_small")
        installed.add(selected.id)
        offer.use = action == "choose"
        offer.start = action in ("start", "changed")
        if action == "changed":
            parent.timestamps.GetValue.return_value = False
        return selected

    def interact(dialog):
        assert dialog.selected_model().id == "whisper"
        assert dialog.local.button.Enable.call_args.args == (True,)
        initial = dialog.current_choice()
        dialog.local.download()
        assert dialog.current_choice().output == initial.output
        assert dialog.current_choice().paths == initial.paths
        assert dialog.current_choice().speaker_count == 2
        assert dialog.selected_model().id == (
            "whisper_small" if action in ("start", "choose") else "whisper"
        )
        if action == "cancel":
            dialog.local.button.SetFocus.assert_called_once()
        else:
            assert "whisper_small" in {row.id for row in dialog._models}
            dialog.model.SetFocus.assert_called_once()
        if action == "start":
            dialog._on_ok(None)
            dialog.EndModal.assert_called_once_with(wx.ID_OK)

    monkeypatch.setattr(transcribe_local_models, "_speech_models", browse)
    drive(host, interact)
    host.podcast_make_transcript()
    jobs = TranscriptionQueue(tmp_path).jobs()
    if action == "start":
        assert len(jobs) == 1 and jobs[0].model == "whisper_small"
        assert jobs[0].timestamps and jobs[0].destination == "episode"
        spoken = [call.args[0] for call in host._announce.call_args_list]
        assert spoken.count("Model ready. Transcribing your episode.") == 1
        assert not any("Added to the queue" in s for s in spoken)
        assert transcription_notify.finish_dialog_download.call_args.kwargs["quiet"]
    else:
        assert jobs == []
        if action == "download":
            notify = transcription_notify.finish_dialog_download
            notify.assert_called_once()
            assert "Model ready. Your episode is still selected." in notify.call_args.args[3]
            assert not notify.call_args.kwargs["quiet"]


@pytest.mark.parametrize("action", ["plain", "start", "fail", "changed_file"])
def test_missing_bundle_chapter_and_exact_once(session, monkeypatch, tmp_path, action):
    host, show, episode, installed = session
    row = chapter_list.ChapterRow(1, "Second", 60000, 120000, 2)
    queued = []

    def browse(parent, offer, announce):
        assert parent.selected_model() is None
        assert "No local speech model" in parent.local.message
        assert "chapter Second" in offer.title
        if action == "fail":
            return None
        model = offer.recommended
        installed.add(model.id)
        offer.start = action != "plain"
        if action == "changed_file":
            parent._paths[0].write_bytes(b"another recording")
        return model

    def enqueue(jobs, host, *args, **kwargs):
        queued.extend(jobs)
        return [SimpleNamespace(operation="")]

    def interact(dialog):
        dialog.local.download()
        if action == "plain":
            assert dialog.selected_model() is None and dialog._models
            dialog.model.SetSelection(0)
            dialog._on_model_choice(None)
            assert dialog.selected_model() is not None and not dialog.choice()
        if action == "start":
            dialog.local.download()
            dialog.EndModal.assert_called_once_with(wx.ID_OK)

    monkeypatch.setattr(transcribe_local_models, "_speech_models", browse)
    monkeypatch.setattr(transcription_queue_runtime, "enqueue_many", enqueue)
    drive(host, interact)
    recording.make_transcript(host, show, episode, row)
    if action == "start":
        [job] = queued
        assert job.destination == "chapter"
        target = job.output.episode
        assert (target.guid, target.start_ms, target.end_ms) == ("berries", 60000, 120000)
        spoken = [call.args[0] for call in host._announce.call_args_list]
        assert spoken.count("Model ready. Your chapter is queued.") == 1
        assert "Model ready. Transcribing your chapter." not in spoken
    else:
        assert not queued


@pytest.mark.parametrize("setup", ["cancel", "failed", "saved", "declined", "safe"])
def test_cloud_setup_never_starts_a_recording(session, monkeypatch, setup):
    host, show, episode, _ = session
    host._safe_mode = setup == "safe"
    queued = Mock()
    monkeypatch.setattr(transcription_queue_runtime, "enqueue_many", queued)
    monkeypatch.setattr(cloud_files, "_switched_off", lambda: set())
    monkeypatch.setattr(cloud_files, "_key_for", lambda _provider: "temporary test account")
    prompt = Mock(return_value=wx.NO)
    monkeypatch.setattr(dialog_contract, "show_message_box", prompt)

    def configure(parent):
        if setup in ("declined", "saved"):
            parent.show_cloud([(cloud_files.GEMINI_MODEL, "Google Gemini", "description")])

    host.cmd_cloud_transcription_setup = Mock(side_effect=configure)

    def interact(dialog):
        initial = dialog.result
        dialog._on_add_cloud()
        assert dialog.result == initial and dialog._paths[0].name == "blueberry.test"
        assert dialog.selected_model() is None and not dialog.chosen
        if setup == "safe":
            host.cmd_cloud_transcription_setup.assert_not_called()
            assert "Safe Mode" in dialog.local.message
        else:
            host.cmd_cloud_transcription_setup.assert_called_once_with(parent=dialog)
            dialog.model.SetFocus.assert_called_once()
        if setup == "declined":
            dialog.model.SetSelection(0)
            dialog._on_model_choice(None)
            dialog._on_ok(Mock())
        assert not queued.called and not prompt.called

    drive(host, interact)
    row = chapter_list.ChapterRow(1, "Second", 1800000, 2700000, 2)
    recording.make_transcript(host, show, episode, row)
    queued.assert_not_called()
    if setup == "declined":
        prompt.assert_called_once()
        assert "Only the chapter" in prompt.call_args.args[0]
        assert "about 5 cents" in prompt.call_args.args[0]
    else:
        prompt.assert_not_called()


def test_insufficient_space_stays_in_the_picker_with_a_named_retry(session, monkeypatch):
    from quill.ui import dictation_models_dialog as models

    host, _, _, _ = session
    monkeypatch.setattr(models, "downloading", lambda _: False)
    monkeypatch.setattr(model_store, "free_space_problem", lambda _: "Not enough free space.")

    def browse(parent, offer, announce):
        model = offer.recommended
        picker = SimpleNamespace(
            _busy=None,
            selected=lambda: model,
            _recording=offer,
            download=Mock(),
            _show_details=Mock(),
            _tell=Mock(),
            _begin=Mock(),
        )
        models.SpeechModelsDialog._on_download(picker, None, start=True)
        assert offer.failed == model.id and not offer.start
        picker._tell.assert_called_once()
        said = picker._tell.call_args.args[0]
        assert "Not enough free space. Your episode is still selected." in said
        assert "Retry Download or Use Another Model" in said
        picker.download.SetFocus.assert_called_once()
        picker._begin.assert_not_called()
        return None

    def interact(dialog):
        previous = dialog.result
        dialog.local.download()
        assert dialog.result == previous and not dialog.chosen

    monkeypatch.setattr(transcribe_local_models, "_speech_models", browse)
    drive(host, interact)
    host.podcast_make_transcript()
    transcription_notify.finish_dialog_download.assert_not_called()


def test_no_voice_detector_keeps_only_explicit_whole_file_cloud(session, monkeypatch):
    host, _, _, _ = session
    issue = "The voice detector is missing. Repair or reinstall this app."
    monkeypatch.setattr(local, "inventory", lambda: local.Inventory({}, (), issue))

    def interact(dialog):
        assert dialog.local.offer is None and issue in dialog.local.message
        dialog._openai = ["gpt-transcribe"]
        dialog.show_cloud([(cloud_files.GEMINI_MODEL, "Google Gemini", "test")])
        assert [model.id for model in dialog._models] == [cloud_files.GEMINI_MODEL]
        assert dialog.selected_model() is None
        dialog._language = lambda: ""
        dialog._fill_models()
        assert "Unsupported recording language" in dialog.local.message
        assert not dialog._models and not dialog.chosen

    drive(host, interact)
    host.podcast_make_transcript()
