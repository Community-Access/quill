"""Exact selected Guided turn: recorded outcomes, never executable actions."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest
import wx

from quill.core.ai.change_set import ChangeSet
from quill.core.ai.conversation_changes import add_review, settle_review
from quill.core.ai.conversation_model import ConversationModel, RecordKind, SessionState
from quill.core.ai.guided_turn_review import guided_turn_review


def test_historical_review_is_bound_to_selected_record_not_latest_answer():
    model = ConversationModel()
    model.start_turn("Make a new heading.")
    old = model.append(RecordKind.ANSWER, "First reply.")
    model.finish("done")
    model.start_turn("A different question")
    model.set_state(SessionState.WORKING)
    model.append(RecordKind.ANSWER, "Second reply.")
    review = guided_turn_review(model, session_id=model.session.id, record_id=old.id)
    assert review is not None and review.turn == old.turn
    assert "Make a new heading." in review.text and "First reply." in review.text
    assert "earlier turn" in review.text
    assert "Second reply" not in review.text and "Working" not in review.text
    assert guided_turn_review(model, session_id="foreign", record_id=old.id) is None
    assert guided_turn_review(model, session_id=model.session.id, record_id="missing") is None


def test_review_explains_decisions_without_inventing_changes_or_tool_outcomes(tmp_path):
    target = tmp_path / "doc.md"
    target.write_text("before", encoding="utf-8")
    model = ConversationModel()
    model.start_turn("Review this.")
    request = model.open_request(RecordKind.APPROVAL, "Change the heading?")
    changes = ChangeSet()
    changes.propose_edit("doc.md", "before", "after")
    ids = add_review(model, changes)
    model.resolve_request(request.id, accepted=True)
    settle_review(model, changes, ids, approved=True)
    answer = model.append(RecordKind.ANSWER, "Review recorded.")
    model.finish("done")
    before = model.records
    review = guided_turn_review(model, session_id=model.session.id, record_id=answer.id)
    assert review is not None
    assert "Current task status: Done" in review.text
    assert "1 settled" in review.text and "1 accepted in full or part" in review.text
    assert "not confirmation that a file was written" in review.text
    assert target.read_text(encoding="utf-8") == "before"
    assert model.records == before


def test_review_refuses_wrong_record_kind_and_reports_problem_or_limit():
    model = ConversationModel()
    question = model.start_turn("Test")
    issue = model.append(RecordKind.ERROR, "Unable to proceed.")
    model.finish("error", error=True)
    assert guided_turn_review(model, session_id=model.session.id, record_id=question.id) is None
    review = guided_turn_review(model, session_id=model.session.id, record_id=issue.id)
    assert review is not None and "Recorded problem: Unable to proceed." in review.text
    assert "No file review decision is recorded" in review.text
    assert "Current task status: Stopped" in review.text


def test_actual_guided_handler_rejects_stale_and_presenting_and_keeps_selection(monkeypatch):
    from quill.core.ai.agent_presenting import Presenting
    from quill.core.ai.conversation_compact_views import guided_answer
    from quill.ui import agent_guided_panel
    from quill.ui.agent_guided_panel import AgentGuidedPanel

    model = ConversationModel()
    model.start_turn("First question.")
    first = model.append(RecordKind.ANSWER, "First answer.")
    said, messages, restored, captions = [], [], [], []
    owner = SimpleNamespace(IsActive=lambda: True)
    answer = SimpleNamespace(
        HasFocus=lambda: False,
        GetSelection=lambda: (1, 5),
        SetSelection=lambda *selection: restored.append(selection),
    )
    button = SimpleNamespace(
        HasFocus=lambda: True,
        IsShownOnScreen=lambda: True,
        SetFocus=lambda: restored.append("button"),
    )
    panel = SimpleNamespace(
        _model=model,
        _shown=guided_answer(model),
        _shown_session=model.session.id,
        _reviewing=False,
        answer=answer,
        outcome_button=button,
        ask_button=SimpleNamespace(HasFocus=lambda: False),
        _announce=said.append,
        IsShownOnScreen=lambda: True,
        _display=lambda _: pytest.fail("A new answer must not replace the selected answer."),
        caption=SimpleNamespace(GetLabel=lambda: "", SetLabel=captions.append),
    )
    monkeypatch.setattr(wx, "GetTopLevelParent", lambda _: owner)

    def read(_parent, message):
        messages.append(message)
        model.start_turn("Later question")
        model.append(RecordKind.ANSWER, "Later reply.")
        AgentGuidedPanel._refresh(panel)

    monkeypatch.setattr(agent_guided_panel, "read_message_as_text", read)
    AgentGuidedPanel.what_happened(panel)
    assert len(messages) == 1 and "First answer." in messages[0].text
    assert "Later reply." not in messages[0].text
    assert panel._shown.record_id == first.id
    assert restored == [(1, 5), "button"]
    assert captions == ["New answer available when you leave this reader."]

    owner._presentation_policy = Presenting(enabled=True)
    AgentGuidedPanel.what_happened(panel)
    assert len(messages) == 1 and "Exit Presenting" in said[-1]
    owner._presentation_policy = Presenting()
    panel._shown_session = "different-session"
    AgentGuidedPanel.what_happened(panel)
    assert len(messages) == 1 and "no longer belongs" in said[-1]


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native wx test needs display",
)
def test_native_guided_review_keeps_shown_answer_and_draft_during_append(
    wx_session_app, monkeypatch
):
    from quill.core.ai.agent_presenting import Presenting
    from quill.ui import agent_guided_panel
    from quill.ui.agent_guided_panel import AgentGuidedPanel

    model = ConversationModel()
    model.start_turn("First question.")
    first = model.append(RecordKind.ANSWER, "First answer.")
    frame = wx.Frame(None, title="Guided")
    parent = wx.Panel(frame)
    layout = wx.BoxSizer(wx.VERTICAL)
    parent.SetSizer(layout)
    composer = wx.TextCtrl(parent, value="Unsent draft")
    said = []
    panel = AgentGuidedPanel(parent, model, composer=lambda: composer, announce=said.append)
    layout.Add(panel, 1, wx.EXPAND)
    layout.Add(composer, 0, wx.EXPAND)
    frame.SetSize((800, 600))
    frame.Show()
    frame.Raise()
    reviews = []
    unsubscribe = model.subscribe(panel.on_model_event)
    try:
        panel.focus_messages()
        wx.Yield()
        panel.answer.SetSelection(0, 5)
        selection = panel.answer.GetSelection()
        panel.outcome_button.SetFocus()
        wx.Yield()
        assert panel._shown.record_id == first.id

        def read(_parent, message):
            reviews.append(message)
            model.start_turn("Second question.")
            model.append(RecordKind.ANSWER, "Second reply.")
            assert panel._shown.record_id == first.id

        monkeypatch.setattr(agent_guided_panel, "read_message_as_text", read)
        event = wx.CommandEvent(wx.EVT_BUTTON.typeId, panel.outcome_button.GetId())
        event.SetEventObject(panel.outcome_button)
        panel.outcome_button.GetEventHandler().ProcessEvent(event)
        assert len(reviews) == 1
        assert "First answer." in reviews[0].text
        assert "Second reply." not in reviews[0].text
        assert panel.answer.GetSelection() == selection
        assert composer.GetValue() == "Unsent draft"
        frame._presentation_policy = Presenting(enabled=True)
        panel.outcome_button.GetEventHandler().ProcessEvent(event)
        assert len(reviews) == 1 and any("Exit Presenting" in line for line in said)
    finally:
        unsubscribe()
        frame.Destroy()
        wx.Yield()


def _next_question_fixture(monkeypatch):
    from quill.ui.agent_guided_panel import AgentGuidedPanel

    model = ConversationModel()
    model.start_turn("First question")
    model.append(RecordKind.ANSWER, "Reply")
    model.finish("done")
    focused, said = [], []
    composer = SimpleNamespace(
        IsShownOnScreen=lambda: True,
        IsEnabled=lambda: True,
        SetFocus=lambda: focused.append("composer"),
    )
    panel = SimpleNamespace(
        _model=model,
        _shown_session=model.session.id,
        _reviewing=False,
        IsShownOnScreen=lambda: True,
        _composer=lambda: composer,
        _announce=said.append,
    )
    owner = SimpleNamespace(_model=model, instruction=composer, IsActive=lambda: True)
    owner._views = SimpleNamespace(window=owner, model=model, active_panel=panel, _closed=False)
    # Real callback and model; pretend controls are exactly the native widgets
    # bound to this owner. The only permitted mutation is this focus callback.
    monkeypatch.setattr(wx, "GetTopLevelParent", lambda _: owner)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: panel))
    monkeypatch.setattr(wx, "GetTopLevelWindows", lambda: [])
    return model, owner, panel, composer, focused, said, AgentGuidedPanel.ask_something_else


def test_ask_something_else_focus_only_in_exact_idle_task_and_chat(monkeypatch):
    model, owner, panel, composer, focused, _, ask = _next_question_fixture(monkeypatch)
    before = model.turns
    ask(panel)
    assert focused == ["composer"] and model.turns == before
    del owner._model
    del owner.instruction
    owner._conversation = SimpleNamespace(model=model)
    owner._message = composer
    ask(panel)
    assert focused == ["composer", "composer"] and model.turns == before


def test_ask_something_else_refuses_busy_stale_masked_or_pending(monkeypatch):
    from quill.core.ai.agent_presenting import Presenting

    model, owner, panel, _, focused, said, ask = _next_question_fixture(monkeypatch)
    for flag in ("_running", "_busy", "_held"):
        setattr(owner, flag, True)
        ask(panel)
        setattr(owner, flag, False)
    owner._plan_review_waiting = lambda: True
    ask(panel)
    owner._plan_review_waiting = lambda: False
    model.set_state(SessionState.WORKING)
    ask(panel)
    model.set_state(SessionState.DONE)
    owner._presentation_policy = Presenting(enabled=True)
    ask(panel)
    owner._presentation_policy = Presenting()
    panel._shown_session = "foreign"
    ask(panel)
    panel._shown_session = model.session.id
    owner._views.active_panel = object()
    ask(panel)
    owner._views.active_panel = panel
    owner._views.model = ConversationModel()
    ask(panel)
    owner._views.model = model
    model.open_request(RecordKind.APPROVAL, "Waiting for your answer")
    ask(panel)
    assert not focused and len(said) == 10


def test_ask_something_else_refuses_foreign_composer_window_and_modal(monkeypatch):
    model, owner, panel, composer, focused, _, ask = _next_question_fixture(monkeypatch)
    owner.IsActive = lambda: False
    ask(panel)
    owner.IsActive = lambda: True
    owner.instruction = object()
    ask(panel)
    owner.instruction = composer
    composer.IsEnabled = lambda: False
    ask(panel)
    composer.IsEnabled = lambda: True
    dialog = SimpleNamespace(IsModal=lambda: True)
    monkeypatch.setattr(wx, "Dialog", type(dialog))
    monkeypatch.setattr(wx, "GetTopLevelWindows", lambda: [dialog])
    ask(panel)
    monkeypatch.setattr(wx, "GetTopLevelWindows", lambda: [])
    foreign = object()
    monkeypatch.setattr(
        wx, "GetTopLevelParent", lambda value: foreign if value is composer else owner
    )
    ask(panel)
    assert not focused and model.session.state is SessionState.DONE


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native wx test needs display",
)
def test_native_ask_something_else_keeps_actual_composer_draft(wx_session_app):
    from quill.ui.agent_guided_panel import AgentGuidedPanel

    model = ConversationModel()
    model.start_turn("First question")
    model.append(RecordKind.ANSWER, "First answer.")
    model.finish("done")
    before = model.turns
    frame = wx.Frame(None, title="Guided task")
    parent = wx.Panel(frame)
    layout = wx.BoxSizer(wx.VERTICAL)
    parent.SetSizer(layout)
    composer = wx.TextCtrl(parent, value="Unsent draft", style=wx.TE_MULTILINE)
    panel = AgentGuidedPanel(parent, model, composer=lambda: composer, announce=lambda _: None)
    frame._model = model
    frame.instruction = composer
    frame._views = SimpleNamespace(window=frame, model=model, active_panel=panel, _closed=False)
    layout.Add(panel, 1, wx.EXPAND)
    layout.Add(composer, 0, wx.EXPAND)
    frame.SetSize((800, 600))
    frame.Show()
    frame.Raise()
    try:
        composer.SetFocus()
        composer.SetSelection(2, 7)
        selection = composer.GetSelection()
        panel.ask_button.SetFocus()
        wx.Yield()
        event = wx.CommandEvent(wx.EVT_BUTTON.typeId, panel.ask_button.GetId())
        event.SetEventObject(panel.ask_button)
        panel.ask_button.GetEventHandler().ProcessEvent(event)
        wx.Yield()
        assert wx.Window.FindFocus() is composer
        assert composer.GetValue() == "Unsent draft"
        assert composer.GetSelection() == selection and model.turns == before
    finally:
        frame.Destroy()
        wx.Yield()
