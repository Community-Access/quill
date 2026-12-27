"""Native review panel boundaries using deliberate synthetic recognizer results."""

from types import SimpleNamespace

import pytest
import wx

from quill.core.ai.voice_capture import CaptureResult, CaptureRoute
from quill.core.ai.voice_commands import parse_voice_command
from quill.core.announce.service import AnnouncementService
from quill.core.transcription_settings import EditorDictationSettings
from quill.ui.agent_voice_controls import AgentVoiceControls


@pytest.mark.parametrize("changed", ["model", "runner", "turn", "owner", "settings"])
@pytest.mark.parametrize("when", ["before", "during"])
def test_native_old_review_is_copy_only(wx_session_app, monkeypatch, changed, when):
    frame = wx.Frame(None)
    composer = wx.TextCtrl(frame, value="Existing draft")
    notes = []
    context = SimpleNamespace(
        owner=object(), model=object(), runner=object(), turn=1, settings=object()
    )
    settings = EditorDictationSettings(
        agent_voice_input_enabled=True, agent_voice_review_corrections=True
    )
    panel = AgentVoiceControls(
        frame,
        composer=lambda: composer,
        pending=lambda: None,
        settings=settings,
        save_settings=lambda: None,
        announcements=AnnouncementService([]),
        announce=notes.append,
        app="quill",
    )
    panel.command_context = lambda: tuple(vars(context).values())
    try:
        monkeypatch.setattr(panel.capture, "start", lambda **_: True)
        monkeypatch.setattr(panel.readback, "ready_to_listen", lambda: True)
        panel.command_mode.SetValue(True)
        assert panel.start_listening()
        panel._completed(CaptureResult(CaptureRoute.DRAFT, "Original review."))
        if when == "before":
            setattr(context, changed, 2 if changed == "turn" else object())
        assert panel.start_listening()
        if when == "during":
            setattr(context, changed, 2 if changed == "turn" else object())
        words = "Read it back."
        panel._completed(
            CaptureResult(CaptureRoute.COMMAND, words, parse_voice_command(words, voice_mode=True))
        )
        assert panel._result.route is CaptureRoute.REVIEW
        assert panel._expected is None
        assert "Original review." in panel.review.GetValue()
        assert words in panel.review.GetValue()
        assert "Original review." not in notes
        assert not panel.insert.IsEnabled()
        assert not panel.insert_selection.IsEnabled()
        assert composer.GetValue() == "Existing draft"
    finally:
        frame.Destroy()
