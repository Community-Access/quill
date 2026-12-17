"""UX-013 in QUILL Capture: a menu command's sentence waits for the menu to close.

The screen reader says where focus landed when a menu closes; a sentence
spoken at the same moment is cut off. Capture's ``_announce`` now goes through
the shared PostMenuSpeech, so it waits then, and only then.
"""

from __future__ import annotations

import os
import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)


@pytest.fixture
def capture(wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors):
    from quill.apps.capture import CaptureFrame
    from quill.ui.app_shell import AppShellFrame

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    spoken = []
    monkeypatch.setattr(
        AppShellFrame, "_speak_announcement", lambda self, message, **_k: spoken.append(message)
    )
    window = CaptureFrame(safe_mode=True)
    window.spoken = spoken
    yield window
    window.frame.Close()


def test_with_no_menu_open_a_sentence_is_spoken_at_once(capture):
    capture._announce("Recording started.")
    assert capture.spoken[-1] == "Recording started."


def test_a_sentence_from_a_menu_waits_until_it_has_closed(capture, monkeypatch):
    speech = capture._post_menu_speech_for()
    scheduled = []
    monkeypatch.setattr(speech, "_arm", lambda wait: scheduled.append(wait))
    speech.menu_opened()
    capture.spoken.clear()
    capture._announce("Marker 1 at 1 minute 4 seconds.")
    assert capture.spoken == [] and scheduled  # held, not lost
    # The status bar is written at once; only the words wait.
    assert capture.frame.GetStatusBar().GetStatusText().startswith("Marker 1 at")
    speech.menu_closed()
    for speak in speech._held:
        speak()
    assert capture.spoken == ["Marker 1 at 1 minute 4 seconds."]


def test_a_status_written_while_speech_waits_is_never_overwritten(capture, monkeypatch):
    """Review finding 2: the held sentence speaks; it does not rewrite the status bar."""
    speech = capture._post_menu_speech_for()
    monkeypatch.setattr(speech, "_arm", lambda wait: None)
    speech.menu_opened()
    capture._announce("The save folder Lessons does not exist yet.")
    capture._set_status("The save folder does not exist yet: C:/Lessons")
    speech.menu_closed()
    for speak in speech._held:
        speak()
    assert capture.spoken[-1] == "The save folder Lessons does not exist yet."
    assert capture.frame.GetStatusBar().GetStatusText().endswith("C:/Lessons")
