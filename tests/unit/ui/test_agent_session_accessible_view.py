"""Sessions-focused read-only review, shared by Answer List and Workbench."""

from __future__ import annotations

import os
import sys

import pytest
import wx

from quill.core.ai.agent_session_projection import SessionListProjection
from quill.core.ai.conversation_model import (
    ConversationModel,
    RecordKind,
    Session,
    SessionState,
)
from quill.ui import agent_answer_list_panel as answer
from quill.ui.agent_views_host import ViewPosition
from quill.ui.agent_workbench_panel import AgentWorkbenchPanel


class RowSelection:
    def __init__(self, identity):
        self.identity = identity
        self.selections = []

    def selected(self):
        return self.identity

    def select(self, identity):
        self.selections.append(identity)
        self.identity = identity
        return True


class Control:
    def __init__(self):
        self.focus_calls = 0

    def IsShownOnScreen(self):
        return True

    def SetFocus(self):
        self.focus_calls += 1


@pytest.fixture(params=[answer.AgentAnswerListPanel, AgentWorkbenchPanel])
def panel(request, monkeypatch):
    class HeadlessPanel(request.param):
        def __init__(self):
            self._model = ConversationModel(Session(id="live", title="My conversation"))
            self._model.append(RecordKind.ANSWER, "Unrelated answer")
            self.other = ConversationModel(Session(id="other", title="Other open task"))
            self.saved = [Session(id="saved", title="Saved chat")]
            self.open_models = [self._model, self.other]
            self._sessions = lambda: tuple(self.open_models)
            self._saved_sessions = lambda: tuple(self.saved)
            self._session_projection = SessionListProjection()
            self._session_projection.refresh(self._sessions(), saved=self._saved_sessions())
            self.sessions = Control()
            self.messages = Control()
            self.review = Control()
            self.changes = Control()
            self.problems = Control()
            self._session_rows = RowSelection("other")
            self._messages = RowSelection(self._model.records[0].id)
            self.announcements = []
            self._announce = self.announcements.append
            self._open_session = lambda _identity: pytest.fail("Must not activate a session")
            self._composer = lambda: pytest.fail("Must not access the draft")
            self.read = []

        def __bool__(self):
            return True

    instance = HeadlessPanel()
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: instance.sessions)
    monkeypatch.setattr(
        answer, "read_message_as_text", lambda _owner, msg: instance.read.append(msg) or True
    )
    return instance


def test_session_focus_reviews_exact_current_row_not_selected_message(panel):
    panel.other.set_state(SessionState.NEEDS_YOU)
    before = panel._session_projection.rows
    panel.accessible_view()
    assert len(panel.read) == 1
    assert "Other open task" in panel.read[0].text
    assert "Needs you" in panel.read[0].text
    assert "Unrelated answer" not in panel.read[0].text
    assert panel._session_projection.rows == before
    assert panel._session_rows.selected() == "other"
    assert panel.sessions.focus_calls == 1
    assert not panel._messages.selections

    panel._session_rows.identity = "saved"
    panel.accessible_view()
    assert "Saved chat" in panel.read[-1].text
    assert "Other open task" not in panel.read[-1].text


def test_stale_or_duplicate_session_never_opens_view(panel):
    panel.open_models.remove(panel.other)
    panel.accessible_view()
    assert not panel.read
    assert panel.announcements[-1] == "No current session selected."

    panel.open_models.append(panel.other)
    panel.saved.append(Session(id="other", title="Not the same task"))
    panel.accessible_view()
    assert not panel.read
    panel.saved.pop()


def test_session_capture_restore_does_not_select_message_or_retarget(panel):
    position = panel.capture(panel.sessions)
    assert position == ViewPosition("other", "sessions")
    panel._session_rows.identity = "saved"
    panel.restore(position)
    assert panel._session_rows.selected() == "other"
    assert not panel._messages.selections

    panel.open_models.remove(panel.other)
    panel._session_rows.identity = "saved"
    panel.restore(position)
    assert panel._session_rows.selected() == "saved"
    assert not panel._messages.selections


def test_message_focused_review_still_reads_selected_message(panel, monkeypatch):
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: panel.messages)
    monkeypatch.setattr(wx, "GetTopLevelParent", lambda _control: panel)
    panel.accessible_view()
    assert "Unrelated answer" in panel.read[-1].text
    assert panel.messages.focus_calls == 1
    assert not panel._session_rows.selections


def test_changed_owner_after_read_does_not_restore_stale_selection(panel, monkeypatch):
    def read_then_change(_owner, msg):
        panel.read.append(msg)
        panel._model = ConversationModel()
        panel._session_rows.identity = "saved"
        return True

    monkeypatch.setattr(answer, "read_message_as_text", read_then_change)
    panel.accessible_view()
    assert panel._session_rows.selected() == "saved"
    assert not panel._session_rows.selections
    assert panel.sessions.focus_calls == 0


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native wx test needs display",
)
@pytest.mark.parametrize("panel_type", [answer.AgentAnswerListPanel, AgentWorkbenchPanel])
def test_native_session_review_preserves_actual_selection_and_composer(
    wx_session_app, monkeypatch, panel_type
):
    frame = wx.Frame(None)
    box = wx.BoxSizer(wx.VERTICAL)
    model = ConversationModel(Session(id="live", title="First task"))
    other = ConversationModel(Session(id="other", title="Second task"))
    composer = wx.TextCtrl(frame, value="unsent draft")
    read = []
    panel = panel_type(
        frame,
        model,
        composer=lambda: composer,
        announce=lambda _text: None,
        sessions=lambda: [model, other],
        open_session=lambda _identity: pytest.fail("Must not activate a session"),
    )
    box.Add(panel, 1, wx.EXPAND)
    box.Add(composer)
    frame.SetSizer(box)
    frame.SetSize((1000, 800))
    monkeypatch.setattr(
        answer, "read_message_as_text", lambda _owner, msg: read.append(msg) or True
    )
    try:
        frame.Show()
        panel.refresh_sessions()
        panel._session_rows.select("other")
        composer.SetSelection(1, 4)
        panel.sessions.SetFocus()
        wx.Yield()
        panel.accessible_view()
        assert "Second task" in read[-1].text
        assert panel.capture(panel.sessions) == ViewPosition("other", "sessions")
        assert panel._session_rows.selected() == "other"
        assert composer.GetValue() == "unsent draft"
        assert composer.GetSelection() == (1, 4)
        assert wx.Window.FindFocus() is panel.sessions
    finally:
        frame.Destroy()


def test_retired_session_modal_never_restores_focus_even_with_same_model(panel, monkeypatch):
    monkeypatch.setattr(answer, "read_message_as_text", lambda *_: False)
    panel.accessible_view()
    assert not panel._session_rows.selections
    assert panel.sessions.focus_calls == 0
