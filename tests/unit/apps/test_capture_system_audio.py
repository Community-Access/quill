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
        reader_audio=Mock(GetSelection=lambda: 0),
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
