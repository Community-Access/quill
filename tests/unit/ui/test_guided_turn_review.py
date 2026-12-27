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
        restore_button=SimpleNamespace(HasFocus=lambda: False, Enable=lambda _: None),
        _restore_review=None,
        ask_button=SimpleNamespace(HasFocus=lambda: False),
        _announce=said.append,
        IsShownOnScreen=lambda: True,
        _display=lambda _: pytest.fail("A new answer must not replace the selected answer."),
        caption=SimpleNamespace(GetLabel=lambda: "", SetLabel=captions.append),
    )
    panel._refresh_restore_button = lambda: AgentGuidedPanel._refresh_restore_button(panel)
    monkeypatch.setattr(wx, "GetTopLevelParent", lambda _: owner)

    def read(_parent, message):
        messages.append(message)
        model.start_turn("Later question")
        model.append(RecordKind.ANSWER, "Later reply.")
        AgentGuidedPanel._refresh(panel)
        return True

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
            return True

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


@pytest.mark.usefixtures("preview_agent_features")
def test_actual_guided_restore_review_uses_real_project_evidence_and_rechecks_selection(
    tmp_path, monkeypatch, wx_call_after
):
    from quill.core.ai.agent_presenting import Presenting
    from quill.core.ai.conversation_compact_views import guided_answer
    from quill.core.ai.project import Project
    from quill.core.ai.restore_identity import TurnAnchor
    from quill.ui import ai_conversation_tools
    from quill.ui.agent_guided_panel import AgentGuidedPanel
    from quill.ui.agent_runtime_owner import AgentRuntimeOwner
    from quill.ui.agent_views_host import register_live_agent_view, unregister_live_agent_view
    from quill.ui.project_restore_window import ProjectRestoreWindowMixin
    from tests.unit.core.ai.test_project_task_runner import _runner, _Ui

    root = tmp_path / "project"
    root.mkdir()
    path = root / "cli.py"
    path.write_text("def main(): pass", encoding="utf-8")
    project = Project(root)
    model = ConversationModel()
    instruction = model.start_turn("Rename main")
    anchor = TurnAnchor(model.session.id, instruction.id)
    runner, _harness = _runner(
        project,
        [("project_edit", {"path": "cli.py", "edits": [{"old": "main", "new": "start"}]})],
        _Ui(),
        tmp_path,
    )
    runner.finish(runner.start("Rename main", restore_anchor=anchor).run())
    answer = model.append(RecordKind.ANSWER, "Edited the function.")
    model.finish("done")
    assert runner.restore_evidence[0].complete

    class Owner(ProjectRestoreWindowMixin):
        _running = False
        _held = ""
        _runtime_key = model.session.id

        def IsActive(self):
            return True

        def IsBeingDeleted(self):
            return False

        def _plan_review_waiting(self):
            return False

    pending, posted, shown, said = [], [], [], []

    def submit(_name, work, *, on_success, on_failure):
        pending.append((work, on_success, on_failure))

    owner = Owner()
    owner._model = model
    owner._runner = runner
    runtime = AgentRuntimeOwner(lambda _fn: None)
    owner._runtime_owner = runtime
    owner._runtime_key = runtime.register(model, close_idle=lambda: None, request_stop=lambda: None)
    owner._project_hooks = SimpleNamespace(current_project=lambda: project)
    owner._hooks = SimpleNamespace(announce=said.append, submit=submit)
    panel = SimpleNamespace(
        _model=model,
        _shown=guided_answer(model),
        _shown_session=model.session.id,
        _reviewing=False,
        _restore_review=owner._review_restore_readiness,
        _restore_available=owner._guided_restore_available,
        _announce=said.append,
        IsShownOnScreen=lambda: True,
    )
    panel._restore_selection_current = lambda *args: AgentGuidedPanel._restore_selection_current(
        panel, *args
    )

    class View:
        _closed = False

    view = View()
    view.window, view.model, view.active_panel = owner, model, panel
    owner._views = view
    monkeypatch.setattr(wx, "GetTopLevelParent", lambda _: owner)
    monkeypatch.setattr(wx, "GetTopLevelWindows", lambda: [])
    wx_call_after(lambda callback, *args: posted.append((callback, args)))
    monkeypatch.setattr(
        ai_conversation_tools, "read_message_as_text", lambda _owner, message: shown.append(message)
    )

    def finish_scan():
        work, success, _failure = pending.pop()
        result = work()
        success("readonly", result)
        callback, args = posted.pop()
        callback(*args)
        return result

    register_live_agent_view(view)
    try:
        before = path.read_bytes(), model.records
        assert owner._guided_restore_available(model, model.session.id, answer.id)
        assert not owner._guided_restore_available(model, "foreign", answer.id)
        assert not owner._guided_restore_available(model, model.session.id, instruction.id)
        AgentGuidedPanel.review_restore(panel)
        assert len(pending) == 1 and not shown
        result = finish_scan()
        assert result.ok and not result.can_execute
        assert "Restore is not available" in shown[0].text
        assert (path.read_bytes(), model.records) == before

        AgentGuidedPanel.review_restore(panel)
        view.active_panel = object()
        assert finish_scan().ok and len(shown) == 1
        view.active_panel = panel
        AgentGuidedPanel.review_restore(panel)
        owner._presentation_policy = Presenting(enabled=True)
        assert finish_scan().ok and len(shown) == 1
        owner._presentation_policy = Presenting()
        AgentGuidedPanel.review_restore(panel)
        old_key = owner._runtime_key
        owner._runtime_key = "other"
        assert finish_scan().ok and len(shown) == 1
        owner._runtime_key = old_key
        owner.pending = SimpleNamespace(waiting=lambda: [object()])
        AgentGuidedPanel.review_restore(panel)
        assert not pending and "not available" in said[-1]
        owner.pending = SimpleNamespace(waiting=lambda: [])
        AgentGuidedPanel.review_restore(panel)
        other = type("Modal", (), {"IsModal": lambda self: True})()
        monkeypatch.setattr(wx, "Dialog", type(other))
        monkeypatch.setattr(wx, "GetTopLevelWindows", lambda: [other])
        assert finish_scan().ok and len(shown) == 1
        AgentGuidedPanel.review_restore(panel)
        assert not pending and "not available" in said[-1]
        assert (path.read_bytes(), model.records) == before
    finally:
        unregister_live_agent_view(view)
        runtime.close()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native wx test needs display",
)
@pytest.mark.usefixtures("preview_agent_features")
def test_native_guided_restore_is_stable_disabled_and_real_tab_route(
    wx_session_app, tmp_path, request
):
    from quill.core.ai.project import Project
    from quill.core.ai.restore_identity import TurnAnchor
    from quill.ui.agent_guided_panel import AgentGuidedPanel
    from quill.ui.agent_runtime_owner import AgentRuntimeOwner
    from quill.ui.agent_views_host import register_live_agent_view, unregister_live_agent_view
    from quill.ui.project_restore_window import ProjectRestoreWindowMixin
    from tests.unit.core.ai.test_project_task_runner import _runner, _Ui

    root = tmp_path / "project"
    root.mkdir()
    path = root / "cli.py"
    path.write_text("def main(): pass", encoding="utf-8")
    project = Project(root)
    model = ConversationModel()
    instruction = model.start_turn("Rename main")
    anchor = TurnAnchor(model.session.id, instruction.id)
    runner, _harness = _runner(
        project,
        [("project_edit", {"path": "cli.py", "edits": [{"old": "main", "new": "start"}]})],
        _Ui(),
        tmp_path,
    )
    runner.finish(runner.start("Rename main", restore_anchor=anchor).run())
    answer = model.append(RecordKind.ANSWER, "Edited the function.")
    model.finish("done")

    # Full and Lite install this quiet provider during application startup.
    # This native fixture starts a bare frame, so reproduce that actual setup.
    from quill.ui.app_context_help import ensure_help_provider

    previous_provider = wx.HelpProvider.Get()
    request.addfinalizer(lambda: wx.HelpProvider.Set(previous_provider))
    ensure_help_provider(wx)

    frame = wx.Frame(None, title="Guided project")
    parent = wx.Panel(frame)
    layout = wx.BoxSizer(wx.VERTICAL)
    parent.SetSizer(layout)
    composer = wx.TextCtrl(parent, value="Unsent instruction")
    said, scans = [], []

    def submit(_name, work, *, on_success, on_failure):
        scans.append((work, on_success, on_failure))

    panel = AgentGuidedPanel(parent, model, composer=lambda: composer, announce=said.append)
    layout.Add(panel, 1, wx.EXPAND)
    layout.Add(composer, 0, wx.EXPAND)
    frame.SetSize((800, 600))
    frame._model = model
    frame._runner = runner
    frame._running = False
    frame._held = ""
    runtime = AgentRuntimeOwner(lambda _fn: None)
    frame._runtime_owner = runtime
    frame._runtime_key = runtime.register(model, close_idle=lambda: None, request_stop=lambda: None)
    frame._plan_review_waiting = lambda: False
    frame._project_hooks = SimpleNamespace(current_project=lambda: project)
    frame._hooks = SimpleNamespace(announce=said.append, submit=submit)

    class View:
        _closed = False

    view = View()
    view.window, view.model, view.active_panel = frame, model, panel
    frame._views = view
    register_live_agent_view(view)
    try:
        frame.Show()
        frame.Raise()
        panel.focus_messages()
        wx.Yield()
        assert not panel.restore_button.IsEnabled()
        assert panel.restore_button.GetLabel() == "Review restore readiness (read-onl&y)"
        assert "not Undo" in panel.restore_button.GetHelpText()
        panel.install_restore_review(
            lambda identity, selected: ProjectRestoreWindowMixin._review_restore_readiness(
                frame, identity, selected
            ),
            lambda current, session, identity: ProjectRestoreWindowMixin._guided_restore_available(
                frame, current, session, identity
            ),
        )
        wx.Yield()
        assert panel.restore_button.IsEnabled()
        panel.outcome_button.SetFocus()
        wx.Yield()
        flags = wx.NavigationKeyEvent.IsForward | wx.NavigationKeyEvent.FromTab
        panel.outcome_button.Navigate(flags)
        wx.Yield()
        assert wx.Window.FindFocus() is panel.restore_button
        pos = panel.capture()
        assert pos.record_id == answer.id and pos.pane == "guided_restore"
        panel.restore_button.Navigate(flags)
        wx.Yield()
        assert wx.Window.FindFocus() is panel.ask_button
        panel.restore(pos)
        wx.Yield()
        assert wx.Window.FindFocus() is panel.restore_button

        before = path.read_bytes(), model.records, composer.GetValue()
        event = wx.CommandEvent(wx.EVT_BUTTON.typeId, panel.restore_button.GetId())
        event.SetEventObject(panel.restore_button)
        panel.restore_button.GetEventHandler().ProcessEvent(event)
        assert len(scans) == 1
        assert (path.read_bytes(), model.records, composer.GetValue()) == before
    finally:
        unregister_live_agent_view(view)
        runtime.close()
        frame.Destroy()
        wx.Yield()
