"""Actual document task tool lease: tab, lifetime, broker and editable queue."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest
import wx

from quill.core.ai.activity_log import ActivityLog
from quill.core.ai.approvals import ApprovalChoice, UiThreadBridge
from quill.core.ai.document_task import build_document_tools
from quill.core.ai.permissions import PermissionBroker, RiskLevel
from quill.core.ai.tool_gateway import AgentIdentity, ToolError
from quill.ui.agent_origin_navigation import EditorOrigin
from quill.ui.document_task_target import (
    DOCUMENT_COMMANDS,
    DocumentTaskTarget,
)
from quill.ui.hosted_ai_task_commands import AgentTaskMixin


class Control:
    def __init__(self, text):
        self.text = text
        self.selection = (0, 1)
        self.dead = False

    def GetValue(self):
        return self.text

    def GetSelection(self):
        return self.selection

    def GetInsertionPoint(self):
        return self.selection[1]

    def GetLastPosition(self):
        return len(self.text)

    def GetRange(self, start, end):
        return self.text[start:end]

    def ChangeValue(self, text):
        self.text = text

    def IsBeingDeleted(self):
        return self.dead


class Frame:
    pass


class FullOwner(AgentTaskMixin):
    def __init__(self):
        self.frame = Frame()
        self._document_tabs = [
            SimpleNamespace(document=object(), editor=Control("original only")),
            SimpleNamespace(document=object(), editor=Control("other private document")),
        ]
        self.commands_run = []
        self.select(0)

    def select(self, index):
        tab = self._document_tabs[index]
        self.document, self.editor = tab.document, tab.editor

    def _ai_parent(self):
        return self.frame

    def _ai_control(self):
        return self.editor

    def _ai_document_title(self):
        return "example.txt" if self.editor is self._document_tabs[0].editor else "private.md"

    def _ai_run_command(self, name):
        self.commands_run.append((name, self.editor))
        self.editor.selection = (0, len(self.editor.text))


class LiteOwner(AgentTaskMixin):
    def __init__(self):
        self.control = Control("original only")
        self.path = None
        self._loading = False
        self.app = SimpleNamespace(frames=[self], active_frame=self)

    def _ai_parent(self):
        return self

    def _ai_control(self):
        return self.control


class Approver:
    def __init__(self, choice=ApprovalChoice.ONCE):
        self.choice = choice
        self.calls = []

    def ask(self, tool, summary):
        self.calls.append((tool.name, summary))
        return self.choice


def scope(owner):
    control = owner._ai_control()
    tabs = getattr(owner, "_document_tabs", ())
    return DocumentTaskTarget(
        EditorOrigin(owner, control, owner._ai_parent(), tabs[0] if tabs else None),
        control,
        native=True,
    )


def test_actual_tool_registry_never_reads_or_commands_the_new_active_tab(tmp_path):
    owner = FullOwner()
    original = owner.editor
    target = scope(owner)
    host = owner._ai_task_host(UiThreadBridge(lambda run: run()), lambda _text: None, target=target)
    registry, _gateway = build_document_tools(
        host,
        PermissionBroker(),
        ActivityLog(tmp_path / "activity.json"),
        AgentIdentity("doc", RiskLevel.LOW),
    )
    approver = Approver()
    registry.gate.begin_task(approver)
    assert registry.call("doc.read_document", {}).ok
    assert registry.call("doc.read_document", {}).text == "original only"
    owner.select(1)
    second = owner.editor
    read = registry.call("doc.read_document", {})
    assert not read.ok and "other private document" not in read.text
    assert "original editor" in read.text
    assert not registry.call("doc.run_command", {"command_id": "edit.select_all"}).ok
    assert not owner.commands_run and second.selection == (0, 1)
    with pytest.raises(ToolError, match="original editor"):
        host.get_file_type()
    owner.select(0)
    approver.choice = ApprovalChoice.DENY
    assert not registry.call("doc.run_command", {"command_id": "edit.select_all"}).ok
    assert not owner.commands_run
    approver.choice = ApprovalChoice.ONCE
    assert registry.call("doc.run_command", {"command_id": "edit.select_all"}).ok
    assert owner.commands_run == [("edit.select_all", original)]
    assert original.selection == (0, len(original.text))
    assert approver.calls
    schema = registry.get("doc.run_command").parameters
    assert set(schema["properties"]["command_id"]["enum"]) == DOCUMENT_COMMANDS
    from quill.core.ai.agent import SAFE_TOOL_IDS

    assert DOCUMENT_COMMANDS <= set(SAFE_TOOL_IDS)
    for unsafe in set(SAFE_TOOL_IDS) - DOCUMENT_COMMANDS:
        assert not registry.call("doc.run_command", {"command_id": unsafe}).ok
    assert owner.commands_run == [("edit.select_all", original)]
    assert second.text == "other private document" and second.selection == (0, 1)

    class ChangedWhileAsked(Approver):
        def ask(self, tool, summary):
            original.selection = (1, 2)
            return ApprovalChoice.ONCE

    original.selection = (0, 1)
    registry.gate.begin_task(ChangedWhileAsked())
    result = registry.call("doc.run_command", {"command_id": "edit.select_all"})
    assert not result.ok and "selection changed" in result.text
    assert owner.commands_run == [("edit.select_all", original)]
    owner._document_tabs[0].document = object()
    owner.select(0)
    assert not registry.call("doc.read_document", {}).ok


def test_lite_reused_untitled_control_has_a_new_lifetime():
    owner = LiteOwner()
    target = scope(owner)
    assert target.require() is owner.control
    owner.control.text = "edited document"
    assert target.current()  # ordinary edits stay with the same document
    owner.path = "saved-as.txt"
    assert target.current()  # saving the same document under a name is not a new document
    owner.path = None
    assert target.origin.valid()
    owner.app.active_frame = object()
    assert not target.current()
    owner.app.active_frame = owner
    assert target.current()
    from quill.apps.lite_window_file_commit import DocumentFileCommitMixin
    from quill.core.lite.open_prepare import PreparedDocument

    owner._set_mode_internal = lambda _mode: None
    DocumentFileCommitMixin._commit_plain(
        owner, PreparedDocument(mode="plain", text="replacement opened into the same control")
    )
    assert not target.current() and not target.origin.valid()
    with pytest.raises(ToolError):
        target.require()
    replacement = scope(owner)
    assert replacement.current()
    owner.control.dead = True
    assert not replacement.current()


def test_stale_target_leaves_explicit_draft_and_queued_worker_message_intact():
    from quill.core.ai.task_messages import QueuedMessages
    from quill.ui.agent_window import AgentWindow
    from quill.ui.agent_window_queue import AgentQueueMixin

    owner = FullOwner()
    target = scope(owner)
    notices = []
    queued = QueuedMessages()
    item = queued.add("unsent queued instruction")
    session = SimpleNamespace(follow_up_source=None, steer_listener=None)
    actor = SimpleNamespace(
        _hooks=SimpleNamespace(document_target=target, announce=notices.append),
        _queue=queued,
        _queue_feeds_engine=lambda: True,
        _plan_review_waiting=lambda: False,
        _steer_outcome=lambda *_args: None,
        _host_bridge=UiThreadBridge(lambda run: run()),
    )
    AgentQueueMixin._attach_queue(actor, session)
    owner.select(1)
    actor.instruction = SimpleNamespace(GetValue=lambda: "unsent draft")
    from tests.unit.ui.agent_native_draft_fixtures import bind_draft

    bind_draft(actor)
    AgentWindow.send(actor)  # stale returns before reading or clearing composer
    assert actor.instruction.GetValue() == "unsent draft" and notices
    assert session.follow_up_source() is None
    assert queued.items() == [item]
    owner.select(0)
    assert session.follow_up_source() == "unsent queued instruction"


def test_scoped_review_refuses_stale_origin_or_selection_and_applies_once(monkeypatch):
    from quill.core.ai.diff_review import build_diff_review
    from quill.ui import agent_task_host, ai_diff_review_dialog

    owner = FullOwner()
    original = owner.editor
    target = scope(owner)
    host = owner._ai_task_host(UiThreadBridge(lambda run: run()), lambda _text: None, target=target)
    writes = []
    callback_changes = []

    class Dialog:
        def __init__(self, parent, *, on_apply, **_kwargs):
            self.apply = on_apply

        def show_modal(self):
            if callback_changes:
                callback_changes.pop()()
            return self.apply("approved text")

    monkeypatch.setattr(ai_diff_review_dialog, "DiffReviewDialog", Dialog)
    monkeypatch.setattr(agent_task_host, "replace_as_one_undo", lambda *args: writes.append(args))
    host.set_review_presenter(lambda show, future: future.set_result(show()))
    review = build_diff_review(original.text, "approved text")
    with pytest.raises(ToolError, match="reviewed document change"):
        host.apply_document_text("unreviewed")
    owner.select(1)
    assert not host.preview_diff(review) and not writes
    owner.select(0)
    original.selection = (0, 1)
    callback_changes.append(lambda: setattr(original, "selection", (1, 2)))
    assert not host.preview_diff(review) and not writes
    original.selection = (0, 1)
    assert host.preview_diff(review)
    host.apply_document_text("approved text")
    assert writes == [(original, 0, len(original.text), "approved text")]


def test_plan_dialog_does_not_issue_token_for_changed_document(monkeypatch):
    from quill.core.ai.plan_first import PlanChoice, PlanFirst
    from quill.ui import agent_plan_review

    owner = FullOwner()
    target = scope(owner)
    plan = PlanFirst()
    plan.begin("Inspect")
    snapshot = plan.settle(completed=True, text="1. Read")
    revision = target.snapshot()

    class Dialog:
        choice = PlanChoice.APPROVE_START
        plan = SimpleNamespace(GetValue=lambda: snapshot.text)
        note = SimpleNamespace(GetValue=lambda: "")

        def Destroy(self):
            pass

    monkeypatch.setattr(agent_plan_review, "AgentPlanReviewDialog", lambda *_args: Dialog())

    def select(_dialog, _title):
        owner.editor.selection = (1, 2)
        return wx.ID_OK

    monkeypatch.setattr(agent_plan_review, "show_modal_dialog", select)
    result = agent_plan_review.show_agent_plan_review(
        None,
        plan,
        snapshot,
        lambda _text: None,
        still_current=lambda: target.unchanged(revision),
    )
    assert result is None and plan.review is snapshot


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="Native Full tab and structured editor controls require a display",
)
@pytest.mark.parametrize("surface", ("text", "csv", "word"))
def test_native_full_tab_switch_never_retargets_the_original_scope(wx_session_app, surface):
    from quill.core.document import Document
    from quill.ui.csv_grid import CsvGridSurface
    from quill.ui.main_frame import MainFrame
    from quill.ui.word_view import WordDocumentSurface

    frame = wx.Frame(None)
    owner = object.__new__(MainFrame)
    owner.frame = frame
    owner.notebook = wx.Notebook(frame)
    owner._document_tabs = []
    owner._announce = lambda _text: None
    doc = Document(text="original only")
    if surface == "csv":
        wrapper = CsvGridSurface(wx, owner.notebook, doc, lambda: None)
    elif surface == "word":
        wrapper = WordDocumentSurface(wx, owner.notebook, doc, lambda: None)
    else:
        wrapper = wx.TextCtrl(owner.notebook, value=doc.text)
    other = wx.TextCtrl(owner.notebook, value="other private document")
    panel = getattr(wrapper, "panel", wrapper)
    owner.notebook.AddPage(panel, "Original")
    owner.notebook.AddPage(other, "Other")
    owner._document_tabs = [
        SimpleNamespace(document=doc, editor=wrapper),
        SimpleNamespace(document=Document(text="other private document"), editor=other),
    ]

    def activate(index):
        tab = owner._document_tabs[index]
        owner.document, owner.editor = tab.document, tab.editor

    owner._activate_tab = activate
    try:
        owner._select_tab(0)
        target = DocumentTaskTarget.capture(owner)
        assert target is not None and target.require() is wrapper
        owner._select_tab(1)
        assert not target.current()
        with pytest.raises(ToolError):
            target.require()
        owner._select_tab(0)
        assert target.require() is wrapper
        assert other.GetValue() == "other private document"
        owner._document_tabs.pop(0)
        assert not target.current()
    finally:
        frame.Destroy()
        wx.Yield()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="Native Lite MDI navigation requires a display",
)
def test_native_lite_switch_preserves_original_control_and_refuses_reuse(wx_session_app):
    from quill.apps.lite import QuillLiteApp
    from quill.apps.lite_shell import QuillLiteShell
    from quill.apps.lite_window import DocumentFrame
    from quill.core.lite.open_prepare import PreparedDocument
    from quill.core.lite.settings import Settings

    app = SimpleNamespace(
        settings=Settings(agent_first_run_seen=True),
        voice=SimpleNamespace(braille=lambda _text: None),
        save_settings=lambda: True,
        frames=[],
        active_frame=None,
    )
    shell = QuillLiteShell(app, (900, 700))
    app.shell = shell
    frames = []
    try:
        for content in ("original document", "other document"):
            frame = DocumentFrame.__new__(DocumentFrame)
            wx.MDIChildFrame.__init__(
                frame,
                shell,
                wx.ID_ANY,
                title=content,
                style=wx.DEFAULT_FRAME_STYLE & ~wx.SYSTEM_MENU,
            )
            frame.control = wx.TextCtrl(frame, value=content)
            frame.path = None
            frame._loading = False
            frame.app = app
            frames.append(frame)
            app.frames.append(frame)
            frame.Show()
        shell.Show()
        first, second = frames
        # Invoke the real existing MDI focus route; it publishes active_frame.
        QuillLiteApp.focus_frame(app, first)
        assert app.active_frame is first
        target = DocumentTaskTarget.capture(first)
        assert target is not None and target.require() is first.control
        QuillLiteApp.focus_frame(app, second)
        assert app.active_frame is second
        assert not target.current()
        QuillLiteApp.focus_frame(app, first)
        assert target.current()
        first._set_mode_internal = lambda _mode: None  # unrelated RichEdit setup
        first._commit_plain(
            PreparedDocument(mode="plain", text="replacement in the same untitled frame")
        )
        assert not target.current()
        assert second.control.GetValue() == "other document"
    finally:
        for frame in frames:
            frame.Destroy()
        shell.Destroy()
        wx.Yield()
