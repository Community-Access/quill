"""Only eSpeak's owning UI callback may change the live settings."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import read_aloud, settings
from quill.core.speech import espeak_install
from quill.ui import ai_transcribe_dialog
from quill.ui.main_frame_speech_downloads import SpeechDownloadsMixin


@pytest.mark.parametrize("outcome", ["ok", "save-failed", "cancelled", "newer-path"])
def test_espeak_install_preserves_live_settings(monkeypatch, tmp_path, outcome):
    import threading

    class InlineThread:
        def __init__(self, *, target, daemon):
            self.target = target

        def start(self):
            self.target()

    pending = []
    cancelled = []
    progress = Mock()
    calls = []

    def progress_factory(*_args, on_cancel, **_kwargs):
        cancelled.append(on_cancel)
        return progress

    path = tmp_path / "eSpeak-NG.exe"
    settings_file = tmp_path / "settings.json"
    monkeypatch.setattr(threading, "Thread", InlineThread)
    monkeypatch.setattr(espeak_install, "espeak_install_supported", lambda: True)
    monkeypatch.setattr(espeak_install, "install_espeak", lambda _progress: path)
    monkeypatch.setattr(read_aloud, "discover_espeak_executable", lambda _configured: None)
    monkeypatch.setattr(ai_transcribe_dialog, "AIProgressDialog", progress_factory)
    monkeypatch.setattr(settings, "settings_path", lambda: settings_file)
    if outcome == "save-failed":
        monkeypatch.setattr(settings, "save_settings", Mock(side_effect=OSError("disk full")))

    host = SimpleNamespace(
        _wx=SimpleNamespace(
            YES=1,
            YES_NO=2,
            ICON_QUESTION=4,
            CallAfter=lambda fn, *args: pending.append((fn, args)),
        ),
        settings=settings.Settings(),
        frame=object(),
        choose_read_aloud_configuration=Mock(),
        _show_message_box=Mock(return_value=1),
        _set_status=Mock(),
        _announce=Mock(),
    )
    SpeechDownloadsMixin.download_espeak_exe(host, on_done=calls.append)
    assert host.settings.read_aloud_espeak_executable == ""
    assert not settings_file.exists()
    assert not calls
    ((apply, args),) = pending
    # A later settings edit occurs between the worker and its UI delivery.
    host.settings.read_aloud_espeak_rate = 213
    if outcome == "cancelled":
        cancelled[0]()
    if outcome == "newer-path":
        host.settings.read_aloud_espeak_executable = "keep this newer path"
    apply(*args)
    assert host.settings.read_aloud_espeak_rate == 213

    if outcome == "ok":
        assert host.settings.read_aloud_espeak_executable == str(path)
        saved = settings.load_settings()
        assert saved.read_aloud_espeak_executable == str(path)
        assert saved.read_aloud_espeak_rate == 213
        assert host._set_status.call_args.args == ("eSpeak-NG ready.",)
        progress.switch_to_ok.call_args.kwargs["on_ok"]()
        assert calls == [True]
    else:
        assert host.settings.read_aloud_espeak_executable == (
            "keep this newer path" if outcome == "newer-path" else ""
        )
        assert not settings_file.exists()
        progress.switch_to_ok.assert_not_called()
        assert "eSpeak-NG ready." not in host._set_status.call_args.args
        assert calls == [False]
