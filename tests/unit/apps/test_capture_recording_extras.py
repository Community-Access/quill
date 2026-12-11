"""Mark this moment, the sound format and picture health, through QUILL Capture (drop.md).

G5 marks, G9 the sound-only format, G6 the live picture watch: each driven
through Capture's own window and the shared recorder.
"""

from __future__ import annotations

import os
import sys
import threading
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)


@pytest.fixture
def capture(wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors):
    from quill.apps.capture import CaptureFrame

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    window.said = []
    monkeypatch.setattr(window, "_announce", lambda text, **_k: window.said.append(text))
    yield window
    window._session = None
    window.frame.Close()


def _recorder():
    from quill.core.demo_recording import MarkerLog
    from quill.platform.windows.quick_capture import QuickCaptureSession
    from quill.platform.windows.screen_recorder import DemoRecorder

    recorder = DemoRecorder.__new__(DemoRecorder)
    recorder._lock = threading.RLock()
    recorder.state = "recording"
    recorder.session = SimpleNamespace(state="recording", markers=[])
    recorder.markers = MarkerLog()
    recorder._segment = None
    recorder._closed_seconds = 724.25
    recorder._save = Mock()
    session = QuickCaptureSession.__new__(QuickCaptureSession)
    session._recorder = recorder
    return session, recorder


def test_mark_this_moment_is_in_the_recording_menu_on_studios_key(capture):
    bar = capture.frame.GetMenuBar()
    menu = bar.GetMenu(bar.FindMenu("Recording"))
    labels = [item.GetItemLabel() for item in menu.GetMenuItems()]
    assert "Mar&k this moment\tCtrl+Alt+Shift+B" in labels
    assert capture.commands.get("capture.mark") is not None


def test_marking_with_nothing_recording_is_refused_plainly(capture):
    capture._mark()
    assert capture.said[-1].startswith("Nothing marked.")


def test_a_mark_is_said_state_first_and_kept_as_the_persons_own(capture):
    session, recorder = _recorder()
    capture._session = session
    capture._mark()
    assert capture.said[-1] == "Marker 1 at 12 minutes 4 seconds."
    assert recorder.session.markers[-1]["user"] is True
    capture._mark()
    assert capture.said[-1].startswith("Marker 2 at ")
    assert [m.label for m in recorder.markers.user_marks] == ["Marker 1", "Marker 2"]


def test_while_paused_the_mark_is_the_point_where_recording_resumes(capture):
    session, recorder = _recorder()
    recorder.state = "paused"
    capture._session = session
    capture._mark()
    assert capture.said[-1] == "Marker 1 at 12 minutes 4 seconds, where recording resumes."


def test_a_rehearsal_takes_no_marks(capture, tmp_path):
    session, _recorder_ = _recorder()
    capture._session, capture._active_rehearsal = session, tmp_path
    try:
        capture._mark()
        assert capture.said[-1].startswith("Nothing marked.")
    finally:
        capture._active_rehearsal = None


def test_mark_this_moment_can_have_a_global_key():
    from quill.core.capture_preferences import CAPTURE_HOTKEY_NAMES, MARK_COMMAND

    assert CAPTURE_HOTKEY_NAMES[MARK_COMMAND] == "Mark this moment"


def test_the_chosen_sound_format_goes_into_the_request(capture):
    capture._capture_sound_format = "flac"
    assert capture._request().sound_format == "flac"


def test_a_picture_fault_is_said_and_marked_but_is_not_a_failure_marker():
    _session, recorder = _recorder()
    said = []
    recorder.on_event = lambda sentence, fault: said.append((sentence, fault))
    recorder._health = {}
    recorder._pointer = None
    feed = recorder._watch_picture("camera")
    health = recorder._health["camera"]
    assert feed == health.feed
    recorder._picture_changed("The camera picture has frozen.", True)
    assert said == [("The camera picture has frozen.", True)]
    marker = recorder.markers.markers[-1]
    assert marker.label == "The camera picture has frozen" and not marker.failure


def test_the_screen_is_expected_to_move_only_with_a_drawn_pointer_in_the_area(monkeypatch):
    _session, recorder = _recorder()
    recorder._pointer = None
    recorder.plan = SimpleNamespace(pointer=False, bounds=(0, 0, 100, 100))
    assert recorder._pointer_moving() is False
    recorder.plan = SimpleNamespace(pointer=True, bounds=(0, 0, 100, 100))
    spots = iter([(10, 10), (20, 20), (500, 500)])

    def cursor(point_ref):
        point = point_ref._obj
        point.x, point.y = next(spots)
        return 1

    import ctypes

    monkeypatch.setattr(ctypes.windll.user32, "GetCursorPos", cursor)
    assert recorder._pointer_moving() is False  # the first reading has nothing to compare
    assert recorder._pointer_moving() is True
    assert recorder._pointer_moving() is False  # moved, but outside the recorded area


def test_keyboard_focus_or_caret_moving_in_the_area_also_expects_a_changing_screen(
    monkeypatch,
):
    """Review finding 8: a keyboard-only presenter never moves the pointer."""
    from quill.platform.windows import screen_recorder_health

    _session, recorder = _recorder()
    recorder._pointer = None
    recorder.plan = SimpleNamespace(pointer=False, bounds=(0, 0, 100, 100))
    spots = iter([(1, (10, 10)), (1, (10, 10)), (1, (40, 10)), (2, (500, 500)), None])
    monkeypatch.setattr(screen_recorder_health, "_focus_and_caret", lambda: next(spots))
    assert recorder._screen_expected_to_move() is False  # first reading
    assert recorder._screen_expected_to_move() is False  # nothing moved
    assert recorder._screen_expected_to_move() is True  # the caret moved, inside
    assert recorder._screen_expected_to_move() is False  # focus moved, outside
    assert recorder._screen_expected_to_move() is False  # could not ask: never motion
