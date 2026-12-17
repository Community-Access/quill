"""Exercise the checkbox and the status command without opening an audio device."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.apps.capture_app_audio import CaptureAppAudio, CaptureWhatsRecorded
from quill.core.quick_capture import QuickCaptureRequest


@pytest.mark.parametrize("answer, enabled", [(wx.NO, False), (wx.CANCEL, False), (wx.YES, True)])
def test_only_explicit_confirmation_allows_system_recording(answer, enabled):
    box = Mock()
    box.GetValue.return_value = True
    host = SimpleNamespace(
        system_audio=box,
        _included_apps=lambda: (),
        _included_reader=lambda: None,
        _show_message_box=Mock(return_value=answer),
        _enable_controls=Mock(),
        _show_selection=Mock(),
    )
    CaptureAppAudio._choose_system_audio(host, None)
    message, _, style = host._show_message_box.call_args.args
    assert "screen reader" in message and "notifications" in message
    assert style & wx.NO_DEFAULT
    box.SetValue.assert_called_with(enabled)
    host._show_selection.assert_called_once()


def test_whats_recorded_does_not_claim_private_speech(tmp_path):
    host = CaptureWhatsRecorded()
    host._request = lambda: QuickCaptureRequest("audio", tmp_path, system_audio=True)
    host._announce = Mock()
    host._whats_recorded()
    spoken = host._announce.call_args.args[0]
    assert "All system audio" in spoken and "speech and notifications may be recorded" in spoken
    assert "screen reader out" not in spoken


@pytest.mark.parametrize("saved", ['{"system_audio": true}', "[]", "not json"])
def test_loading_even_an_invalid_preset_always_clears_system_audio(tmp_path, saved):
    from quill.apps.capture_sources import CaptureSources

    host = Mock()
    host._preset = tmp_path / "capture-preset.json"
    host._preset.write_text(saved, encoding="utf-8")
    CaptureSources._load_preset(host)
    host.system_audio.SetValue.assert_called_once_with(False)


@pytest.mark.parametrize("apps,reader", [((object(),), 0), ((), 1)])
def test_existing_individual_selection_blocks_the_system_choice(apps, reader):
    host = Mock()
    host.system_audio.GetValue.return_value = True
    host._included_apps.return_value = apps
    host._included_reader.return_value = object() if reader else None
    CaptureAppAudio._choose_system_audio(host, None)
    host.system_audio.SetValue.assert_called_once_with(False)
    host._show_message_box.assert_not_called()


def test_only_explicit_system_audio_routes_to_exclude_mode(tmp_path):
    from quill.core.demo_recording import SoundSource
    from quill.core.quick_capture import build_plan
    from quill.platform.windows.demo_audio import make_source

    request = QuickCaptureRequest("audio", tmp_path)
    assert not request.system_audio
    with pytest.raises(ValueError, match="Choose a microphone"):
        build_plan(request, recorder_pid=91)
    app = SoundSource(
        "application",
        "Player",
        "app",
        True,
        process_id=51,
        process_name="example.exe",
        process_created=1,
    )
    request = QuickCaptureRequest("audio", tmp_path, application_audio=(app,))
    one = build_plan(request, recorder_pid=91)
    assert one.source("system") is None
    source = make_source(one.enabled_sources()[0], Mock(), studio_pid=91)
    assert source._target() == (51, False)
    assert source._watched_name() == ""

    request = QuickCaptureRequest("audio", tmp_path, system_audio=True)
    all_playback = build_plan(request, recorder_pid=91)
    source = make_source(all_playback.enabled_sources()[0], Mock(), studio_pid=91)
    assert source._target() == (91, True)
