"""Speaker finding reuses Speech Models, its consent and Progress retry. No network."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.core.windows_dictation import model_store, post_passes
from quill.core.windows_dictation.model_catalog_speakers import (
    EARLIER_SPEAKER_FINDING,
    SPEAKER_FINDING_NEMOTRON,
)
from quill.core.work_progress import FAILED, KIND_MODEL_DOWNLOAD
from quill.ui import dialog_contract, dictation_model_text, transcribe_find_speakers


def test_size_mismatch_and_missing_licence_both_prevent_loading(tmp_path, monkeypatch):
    from quill.core.speech import onnxruntime_pack

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    monkeypatch.setattr(onnxruntime_pack, "onnxruntime_available", lambda: True)
    folder = model_store.model_folder(SPEAKER_FINDING_NEMOTRON)
    for item in SPEAKER_FINDING_NEMOTRON.files:
        (folder / item.name).parent.mkdir(parents=True, exist_ok=True)
        with (folder / item.name).open("wb") as file:
            file.truncate(item.size)
    assert post_passes.speakers_ready()
    (folder / "README.md").unlink()
    assert not post_passes.speakers_ready()
    (folder / "README.md").write_bytes(b"truncated")
    assert not post_passes.speakers_ready()


def test_the_earlier_pair_whole_on_disk_never_makes_speakers_ready(tmp_path, monkeypatch):
    """Regression (T11): the retired pair's files are never a way to run."""
    from quill.core.speech import onnxruntime_pack

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    monkeypatch.setattr(onnxruntime_pack, "onnxruntime_available", lambda: True)
    folder = model_store.model_folder(EARLIER_SPEAKER_FINDING)
    folder.mkdir(parents=True)
    for item in EARLIER_SPEAKER_FINDING.files:
        with (folder / item.name).open("wb") as file:
            file.truncate(item.size)
    assert model_store.installed(EARLIER_SPEAKER_FINDING)
    assert not post_passes.speakers_ready()
    assert not transcribe_find_speakers._ready()


def test_consent_has_both_sources_and_is_separate_from_opening_speech_models(tmp_path, monkeypatch):
    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    prompt = Mock(return_value=wx.NO)
    monkeypatch.setattr(dialog_contract, "show_message_box", prompt)
    opened = Mock()
    result = transcribe_find_speakers.offer_speaker_models(None, open_models=opened)
    assert result == "declined"
    opened.assert_not_called()
    text, _, style, _ = prompt.call_args.args
    assert "121 MB" in text and "Hugging Face" in text and style & wx.NO_DEFAULT
    assert "needs a model" in text and "download it?" in text
    for text in (
        dictation_model_text.confirmation(SPEAKER_FINDING_NEMOTRON, None),
        dictation_model_text.details_text(SPEAKER_FINDING_NEMOTRON, None),
    ):
        for part in ("OpenMDW-1.1", "openmdw.ai", "121 MB", str(tmp_path)):
            assert part in text
        assert "Tier:" not in text


def test_safe_mode_declines_both_the_offer_and_retry(tmp_path, monkeypatch):
    from quill.ui.model_download_retry import retry_download

    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    prompt = Mock(return_value=wx.YES)
    monkeypatch.setattr(dialog_contract, "show_message_box", prompt)
    opened = Mock()
    assert transcribe_find_speakers.offer_speaker_models(None, open_models=opened) == "declined"
    opened.assert_not_called()
    assert "Safe Mode" in prompt.call_args.args[0]
    model_id = SPEAKER_FINDING_NEMOTRON.id
    assert "Safe Mode" in retry_download(None, None, {"model_id": model_id})


def test_retry_belongs_to_speaker_models_not_a_speech_engine(tmp_path, monkeypatch, wx_call_after):
    from quill.core import model_download_work
    from quill.ui import model_download_retry, transcription_notify, work_progress_commands
    from quill.ui.work_progress_sources import WorkSource

    host = SimpleNamespace(_dictation_data_dir=lambda: tmp_path)
    source = WorkSource(host)
    reporter = source.store.begin(
        KIND_MODEL_DOWNLOAD,
        SPEAKER_FINDING_NEMOTRON.name,
        extra={"model_id": SPEAKER_FINDING_NEMOTRON.id},
    )
    reporter.finish(FAILED, failure="Synthetic interruption")
    [row] = source.store.items()
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setattr(model_download_retry, "_refusal", lambda _: "")
    seen = []

    def restart(model, *, on_start):
        seen.append(model)
        on_start(SimpleNamespace(item_id="another-attempt"))

    monkeypatch.setattr(model_download_work, "download_with_progress", restart)
    monkeypatch.setattr(
        model_download_retry,
        "threading",
        SimpleNamespace(Thread=lambda target, **_: SimpleNamespace(start=target)),
    )
    opened, told = Mock(), Mock()
    monkeypatch.setattr(work_progress_commands, "open_when_work_starts", opened)
    monkeypatch.setattr(transcription_notify, "model_download_ended", told)
    wx_call_after()
    assert source.can_retry(row)
    assert "again" in source.retry(row)
    assert seen == [SPEAKER_FINDING_NEMOTRON]
    opened.assert_called_once_with(host, "another-attempt")
    told.assert_called_once_with(
        SPEAKER_FINDING_NEMOTRON.id,
        SPEAKER_FINDING_NEMOTRON.name,
        "",
        host=host,
        item_id="another-attempt",
    )


@pytest.mark.parametrize("selected, expected", [(-1, 0), (0, 0), (1, 2), (2, 3), (7, 8), (8, 0)])
def test_count_choice_applies_only_while_checked(selected, expected, monkeypatch):
    from quill.core.windows_dictation.cloud_files_catalog import GEMINI_MODEL

    # Build the actual option so its initial local and service choices agree
    # with the recording window, even when the saved local value is on.
    box, count = Mock(), Mock()
    box.SetValue.side_effect = lambda value: setattr(box.GetValue, "return_value", value)
    monkeypatch.setattr(wx, "CheckBox", Mock(return_value=box))
    monkeypatch.setattr(wx, "StaticText", Mock())
    monkeypatch.setattr(wx, "Choice", Mock(return_value=count))
    option = transcribe_find_speakers.FindSpeakersOption(
        Mock(), Mock(), value=True, ready=lambda: True
    )
    count.GetSelection.return_value = selected
    assert option.speaker_count == expected
    option.for_model(GEMINI_MODEL)
    count.Enable.assert_called_with(False)
    box.SetValue(True)
    assert option.speaker_count == 0
    option.for_model("moonshine")
    count.Enable.assert_called_with(True)
    assert option.speaker_count == expected
    box.SetValue(False)
    assert option.speaker_count == 0
