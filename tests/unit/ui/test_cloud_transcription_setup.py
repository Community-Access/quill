"""Set Up Cloud Transcription, and the cloud rows it adds to Transcribe a Recording.

The windows are built for real; the key store is a dictionary and every request
is replaced, so nothing here reaches the network or Credential Manager.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.windows_dictation import cloud_files, cloud_files_run
from quill.core.windows_dictation.cloud_files import AZURE, GEMINI, GEMINI_MODEL, KeyStore
from tests.recording_models import bundled_speech as bundled_speech
from tests.recording_models import speech_files as speech_files
from tests.recording_models import wait_for_models
from tests.wx_session import patch_call_after, shared_wx_app

wx = pytest.importorskip("wx")

GEMINI_KEY = "AIzaFAKEgeminiKEY0123456789"


@pytest.fixture
def keys(tmp_path, monkeypatch):
    shared_wx_app()
    saved: dict[str, str] = {}

    def save_ai(provider: str, key: str) -> str:
        saved[provider] = key
        return ""

    def save_azure(key: str) -> str:
        saved[AZURE] = key
        return ""

    monkeypatch.setattr(
        cloud_files,
        "store",
        KeyStore(
            ai_key=lambda provider: saved.get(provider, ""),
            save_ai_key=save_ai,
            azure_key=lambda: saved.get(AZURE, ""),
            save_azure_key=save_azure,
            delete_azure_key=lambda: saved.pop(AZURE, None) and None,
            folder=lambda: tmp_path / "speech-providers",
        ),
    )
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    monkeypatch.setattr(cloud_files_run, "safe_mode_on", lambda: False)
    monkeypatch.setattr(cloud_files_run, "seams", cloud_files_run._Seams())
    return saved


@pytest.fixture
def inline(monkeypatch):
    """The Test answer delivered at once. Only for windows that start no worker
    of their own: Transcribe a Recording's workers must not touch wx."""
    patch_call_after(monkeypatch)


def _now(name: str, work: Any, *, on_success: Any, on_failure: Any) -> None:
    """A submit that runs the job at once, on this thread."""
    try:
        result = work()
    except Exception as error:  # noqa: BLE001 - delivered like the real one
        on_failure(name, error)
        return
    on_success(name, result)


def _setup(**kwargs: Any) -> tuple[Any, list[str]]:
    from quill.ui.cloud_transcription_setup import CloudTranscriptionSetupDialog

    said: list[str] = []
    dialog = CloudTranscriptionSetupDialog(None, announce=said.append, submit=_now, **kwargs)
    return dialog, said


def test_every_control_has_f1_help_and_a_unique_access_key(keys):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # SetHelpText stores nothing without one
    dialog, _said = _setup()
    try:
        controls = [
            dialog.service,
            dialog.about,
            dialog.privacy,
            dialog.key,
            dialog.paste_key,
            dialog.location,
            dialog.get_key,
            dialog.test,
            dialog.save,
            dialog.remove,
        ]
        assert all(control.GetHelpText() for control in controls)
        labels = [
            window.GetLabel()
            for window in dialog.GetChildren()
            if isinstance(window, (wx.StaticText, wx.Button))
        ]
        letters = [label.split("&", 1)[1][0].lower() for label in labels if "&" in label]
        assert len(letters) == len(set(letters)), labels
        assert dialog.FindWindowById(wx.ID_CANCEL).GetLabel() == "Close"
    finally:
        dialog.Destroy()


def test_the_window_shows_price_speakers_and_the_privacy_sentence(keys):
    dialog, _said = _setup(service_id=GEMINI)
    try:
        about = dialog.about.GetValue()
        assert "Google Gemini is not set up" in about
        assert "check google's current price" in about.lower()
        assert dialog.privacy.GetValue().startswith("Audio leaves this computer")
        assert "Google" in dialog.privacy.GetValue()
        assert not dialog.location.IsShown()
    finally:
        dialog.Destroy()


def test_azure_asks_for_its_region(keys):
    dialog, _said = _setup(service_id=AZURE)
    try:
        assert dialog.location.IsShown()
        assert "Microsoft" in dialog.privacy.GetValue()
    finally:
        dialog.Destroy()


def test_save_keeps_the_key_speaks_the_outcome_and_clears_the_box(keys):
    dialog, said = _setup(service_id=GEMINI)
    try:
        dialog.key.SetValue(GEMINI_KEY)
        dialog._on_save()
        assert keys[GEMINI] == GEMINI_KEY
        assert dialog.changed
        assert said[-1].startswith("Google Gemini is set up for transcription")
        assert dialog.key.GetValue() == ""
        assert said[-1] in dialog.about.GetValue()
        assert dialog.remove.IsEnabled()
    finally:
        dialog.Destroy()


def test_a_bad_region_is_said_and_nothing_is_saved(keys):
    dialog, said = _setup(service_id=AZURE)
    try:
        dialog.key.SetValue("azurekey")
        dialog.location.SetValue("not a region!")
        dialog._on_save()
        assert AZURE not in keys
        assert "region of your Speech resource" in said[-1]
    finally:
        dialog.Destroy()


def test_test_runs_off_the_ui_thread_and_speaks_the_answer(keys, inline, monkeypatch):
    sent: list[str] = []
    times = iter([1.0, 2.5])
    monkeypatch.setattr(
        cloud_files_run,
        "seams",
        cloud_files_run._Seams(
            gemini=lambda key, audio: sent.append(key), clock=lambda: next(times)
        ),
    )
    dialog, said = _setup(service_id=GEMINI)
    try:
        dialog.key.SetValue(GEMINI_KEY)
        monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", lambda *a: wx.YES)
        dialog._on_test()
        assert sent == [GEMINI_KEY]
        assert said == [
            "Testing Google Gemini.",
            "Google Gemini answered in 1.5 seconds. Your key works for transcription.",
        ]
        assert dialog.test.IsEnabled()
        assert GEMINI not in keys  # Test never saves
    finally:
        dialog.Destroy()


def test_a_failed_test_says_why(keys, inline):
    dialog, said = _setup(service_id=GEMINI)
    try:
        dialog._on_test()
        assert said[-1] == "Paste your Google Gemini key first, then test it."
    finally:
        dialog.Destroy()


def test_remove_turns_the_service_off_and_says_so(keys, monkeypatch):
    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", lambda *a: wx.YES)
    cloud_files.save_service(GEMINI, GEMINI_KEY)
    dialog, said = _setup(service_id=GEMINI)
    try:
        assert dialog.remove.IsEnabled()
        dialog._on_remove()
        assert "removed from transcription" in said[-1]
        assert not dialog.remove.IsEnabled()
        assert cloud_files.offered_models() == []
    finally:
        dialog.Destroy()


def test_get_a_key_opens_the_company_page(keys):
    opened: list[str] = []
    dialog, _said = _setup(service_id=AZURE, open_url=opened.append)
    try:
        dialog._on_get_key()
        assert opened and opened[0].startswith("https://portal.azure.com/")
    finally:
        dialog.Destroy()


# -- Transcribe a Recording's side -------------------------------------------------


def test_transcribe_dialog_lists_set_up_services_and_reaches_setup(
    keys, monkeypatch, tmp_path, bundled_speech
):
    from quill.core.windows_dictation import model_store, openai_models
    from quill.ui.dictation_transcribe_dialog import TranscribeFileDialog

    monkeypatch.setattr(model_store, "installed_models", lambda: [])
    monkeypatch.setattr(openai_models, "cloud_problem", lambda **_k: "No key.")
    opened: list[Any] = []

    def setup(parent: Any) -> None:
        opened.append(parent)
        cloud_files.save_service(GEMINI, GEMINI_KEY)

    dialog = TranscribeFileDialog(None, load_openai=False, weak=True, setup_cloud=setup)
    try:
        wait_for_models(dialog)
        assert dialog.add_cloud.GetHelpText()
        assert "&" in dialog.add_cloud.GetLabel()
        assert GEMINI_MODEL not in [model.id for model in dialog._models]
        dialog._on_add_cloud()
        assert opened == [dialog]
        dialog.show_cloud(cloud_files.offered_models())
        ids = [model.id for model in dialog._models]
        assert ids[-1] == GEMINI_MODEL
        selected = dialog.selected_model()
        assert selected is not None and not selected.cloud  # never chosen for you
        dialog.set_paths([Path(tmp_path / "x.mp3")])
    finally:
        dialog.Destroy()


def test_removing_openai_hides_its_rows(keys, monkeypatch, bundled_speech):
    from quill.core.windows_dictation import model_store, openai_models
    from quill.ui.dictation_transcribe_dialog import TranscribeFileDialog

    monkeypatch.setattr(model_store, "installed_models", lambda: [])
    monkeypatch.setattr(openai_models, "cloud_problem", lambda **_k: "")
    dialog = TranscribeFileDialog(None, load_openai=False, weak=True)
    try:
        wait_for_models(dialog)
        dialog.show_openai(["gpt-transcribe"])
        assert "openai:gpt-transcribe" in [model.id for model in dialog._models]
        dialog.show_cloud([], openai_off=True)
        assert "openai:gpt-transcribe" not in [model.id for model in dialog._models]
        assert getattr(dialog, "add_cloud", None) is None  # no host, no button
    finally:
        dialog.Destroy()
