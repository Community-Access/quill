"""Real app/project presentation paths; no real UI needed for owner policy tests."""

from __future__ import annotations

import threading
from queue import SimpleQueue
from types import SimpleNamespace

from quill.core.ai.approvals import ApprovalChoice, ApprovalRequest, UiThreadBridge
from quill.core.ai.family_tools import FamilyTool
from quill.ui import app_agent_task, project_task_window
from quill.ui.project_task_ui import ProjectWindowUi
from tests.unit.ui.test_agent_owner_parked_requests import Controller


class ProjectController(Controller):
    present = project_task_window.ProjectTaskWindow.present
    _ask_now = project_task_window.ProjectTaskWindow._ask_now
    _on_activate = project_task_window.ProjectTaskWindow._on_activate
    _tell_waiting = project_task_window.ProjectTaskWindow._tell_waiting

    def __init__(self):
        super().__init__()
        self._present_next = []
        self._told_waiting = False
        self.active = False

    def IsActive(self):
        return self.active


def test_real_project_bridge_waits_for_explicit_identity_on_activation(monkeypatch):
    from quill.ui import project_command_dialog

    actor = ProjectController()
    posts = SimpleQueue()
    shown, answers = [], []
    monkeypatch.setattr(
        project_task_window.wx, "CallAfter", lambda fn, *args: posts.put(lambda: fn(*args))
    )
    monkeypatch.setattr(project_task_window, "_app_in_front", lambda: False)
    monkeypatch.setattr(
        project_command_dialog, "ask_command", lambda _w, _a, q: (shown.append(q), "once")[1]
    )
    ui = ProjectWindowUi(actor)

    def request(question):
        answers.append((question, ui.approve_command(None, question)))

    first = threading.Thread(target=request, args=("First",))
    second = threading.Thread(target=request, args=("Second",))
    first.start()
    posts.get(timeout=5)()
    second.start()
    posts.get(timeout=5)()
    a, b = actor.pending.waiting()
    actor.active = True
    actor._on_activate(SimpleNamespace(GetActive=lambda: True, Skip=lambda: None))
    assert posts.empty() and not shown
    actor.answer_pending(b)
    second.join(5)
    assert shown == ["Second"] and answers == [("Second", "once")]
    assert first.is_alive()
    actor.answer_pending(b)
    assert shown == ["Second"]
    ui.cancel()
    actor._pending_withdraw_all()
    actor._forget_questions()
    first.join(5)
    actor.answer_pending(a)
    assert not first.is_alive() and answers[-1] == ("First", "deny") and shown == ["Second"]


def test_app_preview_uses_bound_parent_and_stop_releases_real_future(monkeypatch):
    actor = Controller()
    posts = SimpleQueue()
    notes, outcomes, shown = [], [], []
    bridge = UiThreadBridge(posts.put)
    app, task = object(), object()
    host = app_agent_task.AppTaskContext(bridge, notes.append, lambda: app)
    host.set_review_presenter(actor._present_document_review, parent=lambda: task)
    monkeypatch.setattr(app_agent_task, "preview_text", lambda *args: (shown.append(args), True)[1])
    monkeypatch.setattr(app_agent_task.wx, "GetActiveWindow", lambda: object())

    def preview():
        outcomes.append(host.preview("Title", "Text"))

    worker = threading.Thread(target=preview)
    worker.start()
    posts.get(timeout=5)()
    item = actor.pending.waiting()[0]
    assert worker.is_alive() and not shown
    actor.answer_pending(item)
    worker.join(5)
    assert outcomes == [True] and shown == [(task, "Title", "Text")]
    worker = threading.Thread(target=preview)
    worker.start()
    posts.get(timeout=5)()
    item = actor.pending.waiting()[0]
    bridge.cancel()
    actor._pending_withdraw_all()
    actor._forget_questions()
    worker.join(5)
    actor.answer_pending(item)
    assert outcomes == [True, False] and len(shown) == 1


def test_explicit_permission_scope_does_not_open_nested_unrelated_request(monkeypatch):
    from quill.ui import agent_window

    actor = Controller()
    tool = FamilyTool("doc.test", "Test", lambda _args: "never called")
    first, second = ApprovalRequest(tool, "First"), ApprovalRequest(tool, "Second")
    shown = []

    def ask(_parent, summary):
        shown.append(summary)
        if summary == "First":
            actor._present(second)  # real event arrival within modal loop
            assert not second.answered
        return ApprovalChoice.ONCE

    monkeypatch.setattr(agent_window, "ask_approval", ask)
    actor._present(first)
    actor.answer_pending(actor.pending.waiting()[0])
    assert shown == ["First"] and first.answered and not second.answered
    actor.answer_question()
    assert shown == ["First", "Second"] and second.answered


def test_active_project_prompt_stop_during_modal_keeps_denial(monkeypatch):
    from quill.ui import project_command_dialog

    actor = ProjectController()
    actor.active = True
    posts = SimpleQueue()
    outcomes = []
    ui = ProjectWindowUi(actor)
    monkeypatch.setattr(
        project_task_window.wx, "CallAfter", lambda fn, *args: posts.put(lambda: fn(*args))
    )

    def ask(_window, _assessment, _question):
        # Nested wx event loop delivers explicit Stop while dialog is open.
        ui.cancel()
        actor._pending_withdraw_all()
        actor._forget_questions()
        return "once"  # late native response is NOT authoritative

    monkeypatch.setattr(project_command_dialog, "ask_command", ask)
    worker = threading.Thread(target=lambda: outcomes.append(ui.approve_command(None, "Run?")))
    worker.start()
    posts.get(timeout=5)()
    worker.join(5)
    assert not worker.is_alive() and outcomes == ["deny"]
    assert not actor.pending.waiting() and not actor._parked
