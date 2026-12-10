"""Use the actual recording state machine with simulated capture devices."""

import threading
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.demo_recording import DemoRecordingError
from quill.platform.windows.quick_capture import QuickCaptureSession
from quill.platform.windows.screen_recorder import DemoRecorder


def _recorder():
    recorder = DemoRecorder.__new__(DemoRecorder)
    recorder._lock = threading.RLock()
    recorder.state = "recording"
    recorder.session = SimpleNamespace(state="recording")
    recorder.plan = SimpleNamespace(screen=True, isolated_group=False)
    recorder.picture_hidden = False
    recorder._segment = None
    recorder._displays_unchanged = Mock(return_value=True)
    recorder._close_segment = Mock()
    recorder._check_target_still_there = Mock()
    recorder._start_segment = Mock()
    recorder._save = Mock()
    capture = QuickCaptureSession.__new__(QuickCaptureSession)
    capture._recorder = recorder
    return capture, recorder


def test_pause_closes_picture_and_resume_does_not_lose_the_privacy_state():
    capture, recorder = _recorder()
    recorder.picture_hidden = True
    capture.pause()
    assert capture.paused
    recorder._close_segment.assert_called_once_with(
        require_screen_closed=True, require_camera_closed=True
    )
    capture.resume()
    assert not capture.paused and capture.picture_hidden
    recorder._start_segment.assert_called_once_with(strict=True)


def test_pause_refuses_to_claim_privacy_if_camera_shutdown_is_unconfirmed():
    capture, recorder = _recorder()
    recorder._close_segment.side_effect = DemoRecordingError("Camera capture has not stopped.")
    with pytest.raises(DemoRecordingError, match="Camera capture has not stopped"):
        capture.pause()
    assert not capture.paused


def test_resume_rejects_changed_displays_and_leaves_the_take_paused():
    capture, recorder = _recorder()
    capture.pause()
    recorder._displays_unchanged.return_value = False
    with pytest.raises(DemoRecordingError, match="display layout changed"):
        capture.resume()
    recorder._displays_unchanged.assert_called_once_with(strict=True)
    recorder._start_segment.assert_not_called()
    assert capture.paused


def test_failed_screen_restore_keeps_hidden_picture_on_later_resume():
    capture, recorder = _recorder()
    recorder.picture_hidden = True
    recorder._start_segment.side_effect = OSError("No next segment can be opened")
    with pytest.raises(OSError, match="No next segment"):
        capture.set_picture_hidden(False)
    assert capture.paused and capture.picture_hidden
