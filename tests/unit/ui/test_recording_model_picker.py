"""Recording recovery in the native speech dialogs and their real button handlers."""

from __future__ import annotations

from unittest.mock import Mock

import pytest
import wx

from quill.core import net_metered
from quill.core.release_assets import DownloadCancelled
from quill.core.windows_dictation import model_store
from quill.core.windows_dictation import recording_models as local
from quill.ui import dictation_models_dialog as models
from quill.ui import transcribe_local_models, transcription_notify
from quill.ui.dictation_model_advice import RecordingOffer
from quill.ui.dictation_transcribe_dialog import TranscribeFileDialog
from tests.recording_models import bundled_speech as bundled_speech
from tests.recording_models import speech_files as speech_files
from tests.recording_models import wait_for_models


def _offer(*, safe=False, title="Episode"):
    found = local.inventory()
    return RecordingOffer(
        models=found.catalogue("es"),
        recommended=found.download("es"),
        title=title,
        subject="episode",
        language="Spanish",
        preferred=False,
        safe_mode=lambda: safe,
        translating=False,
    )


def _press(button):
    event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
    event.SetEventObject(button)
    button.GetEventHandler().ProcessEvent(event)


@pytest.mark.parametrize("safe", [True, False])
def test_browse_from_the_recording_with_a_local_default(
    wx_session_app, bundled_speech, monkeypatch, tmp_path, safe
):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()
    audio = tmp_path / "clip.wav"
    audio.write_bytes(b"synthetic")
    monkeypatch.setattr(models, "downloading", lambda _: False)
    called = []

    def modal(picker, title):
        assert title == "Speech Models"
        assert picker.GetWindowStyleFlag() & wx.MINIMIZE_BOX
        assert picker.models.GetHelpText() and picker.download.GetHelpText()
        assert picker._recording.start_button.GetHelpText()
        assert (
            "Hugging Face" in picker.details.GetValue() and "Licence:" in picker.details.GetValue()
        )
        assert picker.selected().id == "whisper_base"
        assert len(picker._rows) > 1
        assert all("es" in row.languages for row in picker._rows)
        assert not picker.remove.IsShown()
        assert picker.download.IsEnabled() == (not safe)
        assert picker._recording.start_button.IsEnabled() == (not safe)
        picker.models.SetSelection(0)
        picker._show_details()
        assert owner.selected_model().id == "whisper"
        called.append(True)
        return wx.ID_CANCEL

    monkeypatch.setattr(transcribe_local_models, "show_modal_dialog", modal)
    owner = TranscribeFileDialog(
        None,
        paths=[audio],
        language="es",
        weak=True,
        load_openai=False,
        saved_model="whisper_base",
        safe_mode=lambda: safe,
    )
    try:
        wait_for_models(owner)
        assert owner.selected_model().id == "whisper"
        assert "missing" in owner.about.GetValue()
        assert "&d" in owner.local.button.GetLabel().lower()
        assert owner.local.button.IsEnabled() and owner.local.button.GetHelpText()
        owner.translate.SetValue(True)
        owner.timestamps.SetValue(True)
        before = owner.current_choice()
        _press(owner.local.button)
        assert called and owner.choice() is None and owner.current_choice() == before
    finally:
        owner.Destroy()


def test_missing_files_do_not_advertise_local_or_select_cloud(wx_session_app, speech_files):
    from quill.core.windows_dictation.cloud_files import GEMINI_MODEL

    owner = TranscribeFileDialog(None, weak=True, load_openai=False, setup_cloud=lambda _: None)
    try:
        wait_for_models(owner)
        owner.show_cloud([(GEMINI_MODEL, "Gemini", "Test only")])
        assert [row.id for row in owner._models] == [GEMINI_MODEL]
        assert owner.selected_model() is None
        assert "Get More Models" in owner.about.GetValue()
        assert "Add a Cloud Service" in owner.about.GetValue()
        owner.model.SetSelection(0)
        owner._on_model_choice(None)
        assert owner.selected_model().cloud
        owner._on_add_cloud()
        assert owner.selected_model() is None and owner.choice() is None
    finally:
        owner.Destroy()


@pytest.mark.parametrize("failure", ["error", "cancel", "cancel_race"])
def test_retry_without_implicit_start_and_without_percent_speech(
    wx_session_app, speech_files, monkeypatch, failure
):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()
    monkeypatch.setattr(models, "downloading", lambda _: False)
    monkeypatch.setattr(model_store, "free_space_problem", lambda _: "")
    monkeypatch.setattr(net_metered, "connection_cost", lambda: "unmetered")
    transfer = Mock()
    monkeypatch.setattr(transcription_notify, "finish_dialog_download", transfer)
    offer = _offer()
    speech = []
    picker = models.SpeechModelsDialog(None, speech.append, recording=offer)
    try:
        prompts = []

        def begin(model):
            picker._busy = model
            picker._cancel.clear()
            picker._show_details()

        def ask(text):
            prompts.append(text)
            return len(prompts) > 1

        monkeypatch.setattr(picker, "_ask", ask)
        monkeypatch.setattr(picker, "_begin", begin)
        _press(offer.start_button)
        assert not picker._busy and not picker.chosen and not offer.start
        assert "Episode" in prompts[0] and "never sent" in prompts[0]
        _press(offer.start_button)
        model = picker._busy
        assert model and offer.start
        for fraction in (0.25, 0.5, 0.75):
            picker._on_progress(fraction)
        assert picker.gauge.GetValue() == 75 and speech == []
        if failure == "error":
            error = model_store.ModelDownloadError("Download interrupted.")
        else:
            _press(picker.cancel_download)
            error = DownloadCancelled() if failure == "cancel" else None
        picker._finished(model, error, "test-transfer")
        assert not picker.chosen and not offer.start
        if failure == "error":
            transfer.assert_called_once()
            assert "Your episode is still selected" in transfer.call_args.args[3]
            assert "Retry Download or Use Another Model" in transfer.call_args.args[3]
            assert picker.download.GetLabel().startswith("Retry")
        else:
            transfer.assert_not_called()
            assert len(speech) == 1 and "stopped" in speech[0]
            assert "Your episode is still selected." in speech[0]
            assert "Retry Download or Use Another Model" in speech[0]
            assert picker.download.GetLabel().startswith("Retry")
        _press(picker.download)
        assert picker._busy == model and not offer.start
        assert "Transcription will not start" in prompts[-1]
    finally:
        picker.Destroy()
