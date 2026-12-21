"""Run the two app entry points without a real model, installer, or download."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import paths, read_aloud
from quill.core.speech import engine_install
from quill.ui import ai_transcribe_dialog, main_frame_speech_downloads, model_transfer_progress
from quill.ui.main_frame_speech_hub import SpeechHubMixin


@pytest.mark.parametrize(
    "entry",
    [
        SpeechHubMixin._download_kokoro_models,
        main_frame_speech_downloads.SpeechDownloadsMixin._download_kokoro_models,
    ],
    ids=["quill-speech-hub", "studio-shared-downloads"],
)
@pytest.mark.parametrize(
    ("result", "expected"),
    [("installed", True), ("success", True), ("failure", False), ("cancel", False)],
)
def test_kokoro_completion_returns_once(entry, result, expected, monkeypatch, tmp_path):
    calls = []
    host, progress, transfer = _setup(result, monkeypatch, tmp_path)
    entry(host, on_done=calls.append)
    assert calls == [expected]
    assert transfer.call_count == (0 if result == "installed" else 1)
    progress.switch_to_ok.assert_not_called()


@pytest.mark.parametrize(
    "entry",
    [
        SpeechHubMixin._download_kokoro_models,
        main_frame_speech_downloads.SpeechDownloadsMixin._download_kokoro_models,
    ],
    ids=["quill-speech-hub", "studio-shared-downloads"],
)
def test_safe_mode_stops_each_kokoro_entry_before_install(entry, monkeypatch, tmp_path):
    calls = []
    host, _, transfer = _setup("success", monkeypatch, tmp_path)
    host._safe_mode = True
    entry(host, on_done=calls.append)
    assert calls == [False]
    host._announce.assert_called_once_with("Downloading components is disabled in Safe Mode.")
    host._show_message_box.assert_not_called()
    transfer.assert_not_called()
    assert not (tmp_path / "kokoro-models").exists()


def test_safe_mode_stops_kokoro_engine_package_install(monkeypatch, tmp_path):
    host, _, _ = _setup("success", monkeypatch, tmp_path)
    host._safe_mode = True
    install = Mock()
    monkeypatch.setattr(engine_install, "install_kokoro_onnx", install)
    main_frame_speech_downloads.SpeechDownloadsMixin.download_kokoro_engine(host, skip_confirm=True)
    host._announce.assert_called_once_with("Downloading components is disabled in Safe Mode.")
    host._show_message_box.assert_not_called()
    install.assert_not_called()


def test_quill_kokoro_cancellation_between_worker_and_delivery(monkeypatch, tmp_path):
    calls, pending, cancel = [], [], []
    host, progress, _ = _setup("success", monkeypatch, tmp_path)

    def make_progress(*_args, on_cancel, **_kwargs):
        cancel.append(on_cancel)
        return progress

    monkeypatch.setattr(ai_transcribe_dialog, "AIProgressDialog", make_progress)
    host._wx.CallAfter = lambda fn, *args: pending.append((fn, args))
    SpeechHubMixin._download_kokoro_models(host, on_done=calls.append)
    assert calls == []
    ((deliver, args),) = pending
    cancel[0]()
    deliver(*args)
    assert calls == [False]
    progress.close.assert_called_once_with()


def _setup(result, monkeypatch, tmp_path):
    """Synthetic worker/display dispatch; keep the actual completion logic."""
    import threading

    class InlineThread:
        def __init__(self, *, target, daemon):
            self.target = target

        def start(self):
            self.target()

    monkeypatch.setattr(threading, "Thread", InlineThread)
    target = tmp_path / "kokoro-models"
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(read_aloud, "default_kokoro_model_dir", lambda: target)
    installed = result == "installed"
    monkeypatch.setattr(read_aloud, "kokoro_onnx_ready", lambda *_args: installed)
    monkeypatch.setattr(read_aloud, "kokoro_engine_ready", lambda *_args: installed)
    monkeypatch.setattr(engine_install, "is_kokoro_onnx_available", lambda: installed)
    if installed:
        target.mkdir()
        (target / read_aloud.KOKORO_ONNX_MODEL_FILENAME).touch()
        (target / read_aloud.KOKORO_ONNX_VOICES_FILENAME).touch()

    def fake_transfer(*_args, cancel, **_kwargs):
        if result == "failure":
            raise OSError("fake install failure")
        if result == "cancel":
            cancel.set()
            raise OSError("fake cancelled install")

    transfer = Mock(side_effect=fake_transfer)
    monkeypatch.setattr(main_frame_speech_downloads, "kokoro_transfer", transfer)
    monkeypatch.setattr(model_transfer_progress, "kokoro_transfer", transfer)
    progress = Mock()
    monkeypatch.setattr(ai_transcribe_dialog, "AIProgressDialog", lambda *_a, **_kw: progress)
    host = SimpleNamespace(
        _wx=SimpleNamespace(ICON_QUESTION=1, YES_NO=2, ICON_INFORMATION=4, OK=8, YES=16),
        _safe_mode=False,
        frame=Mock(),
        _announce=Mock(),
        _set_status=Mock(),
        _set_status_quiet=Mock(),
        choose_read_aloud_configuration=Mock(),
        _show_message_box=Mock(return_value=0 if installed else 16),
    )
    host._wx.CallAfter = lambda fn, *args: fn(*args)
    host._run_background_task = lambda _label, work, done: done(work(Mock()))
    return host, progress, transfer
