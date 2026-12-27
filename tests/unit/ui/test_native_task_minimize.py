"""Real owner/operation/parked identity, with fake display and native display checks."""

from __future__ import annotations

import os
import sys
from concurrent.futures import Future
from threading import Event
from types import SimpleNamespace

import pytest

from quill.core.ai.activity_stream import PendingQueue
from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.conversation_model import ConversationModel, RecordKind, SessionState
from quill.core.ai.parked_presentations import ParkedPresentation, ParkedPresentations
from quill.ui.agent_runtime_owner import AgentRuntimeOwner
from quill.ui.agent_views_host import register_live_agent_view, unregister_live_agent_view
from quill.ui.native_task_minimize import NativeTaskMinimize, return_minimized_task


class Parent:
    pass


class View:
    _closed = False

    def __init__(self, window):
        self.window = window
        self.model = window._model
        self._voice = None


class Control:
    def __init__(self, window):
        self.window = window
        self.text = "unsent draft"
        self.caret = 5
        self.selection = (1, 5)
        self.focus = 0
        self.visible = True

    def IsShownOnScreen(self):
        return self.visible and not self.window.IsIconized()

    def IsEnabled(self):
        return True

    def SetFocus(self):
        self.focus += 1


class Window:
    def __init__(self, owner, parent):
        self.parent = parent
        self._model = ConversationModel()
        self._runtime_owner = owner
        self.stops = []
        self._runtime_key = owner.register(
            self._model, close_idle=lambda: None, request_stop=lambda: self.stops.append(True)
        )
        self._views = View(self)
        register_live_agent_view(self._views)
        self._hooks = SimpleNamespace(announce=lambda _text: None)
        self.instruction = Control(self)
        self.reading = Control(self)
        self.iconized = False
        self.iconize_calls = []
        self.raised = 0
        self.modal = False
        self.deleted = False
        self.shown = True
        self.after_iconize = lambda _value: None
        self._native_task_minimize = NativeTaskMinimize(
            self,
            owner,
            modal_open=lambda win: win.modal,
            belongs=lambda child, win: child.window is win,
        )

    def GetParent(self):
        return self.parent

    def IsBeingDeleted(self):
        return self.deleted

    def IsShown(self):
        return self.shown

    def IsEnabled(self):
        return True

    def IsActive(self):
        return not self.iconized

    def IsIconized(self):
        return self.iconized

    def Iconize(self, value):
        self.iconize_calls.append(value)
        self.iconized = value
        self.after_iconize(value)

    def Raise(self):
        self.raised += 1


@pytest.fixture
def task():
    owner = AgentRuntimeOwner(lambda _fn: None)
    parent = Parent()
    parent._quill_agent_runtime_owner = owner
    window = Window(owner, parent)
    yield owner, parent, window, window._native_task_minimize
    unregister_live_agent_view(window._views)
    owner.close()


def test_real_submitted_worker_and_exact_parked_future_survive_minimize_and_return(task):
    owner, parent, window, lease = task
    model = window._model
    started = Event()
    future = Future()
    pending = PendingQueue()
    item = pending.add("Review this approved request")
    parked = ParkedPresentations()
    asks = []
    entry = ParkedPresentation(item, lambda: asks.append(item), future.done)
    parked.park(entry)
    owner.retain_presentations(window._runtime_key, parked)
    model.start_turn("Existing ordinary task")
    model.set_state(SessionState.WORKING)

    def work():
        started.set()
        return future.result(timeout=5)

    owner.submit(
        window._runtime_key,
        "test-existing-worker",
        work,
        on_success=lambda _v: None,
        on_failure=lambda _err: None,
    )
    assert started.wait(2)
    record = model.open_request(RecordKind.APPROVAL, "Review this approved request")
    lease.remember(window.reading)
    draft = window.instruction.text, window.instruction.selection, window.instruction.caret
    reading = window.reading.text, window.reading.selection, window.reading.caret
    try:
        assert lease.minimize() and window.IsIconized()
        assert not window.stops and not asks and not future.done() and pending.waiting() == [item]
        assert window._model is model and model.record(record.id) is record
        assert lease.restore(parent) and not window.IsIconized()
        assert window.iconize_calls == [True, False] and window.raised == 1
        assert window.reading.focus == 1 and window.instruction.focus == 0
        assert draft == (
            window.instruction.text,
            window.instruction.selection,
            window.instruction.caret,
        )
        assert reading == (window.reading.text, window.reading.selection, window.reading.caret)
        assert parked.take(item) is entry  # no implicit presenter, no second request
        assert not future.done() and pending.waiting() == [item] and not window.stops
    finally:
        if not future.done():
            future.set_result(False)


@pytest.mark.parametrize(
    "changed",
    [
        "foreign",
        "modal",
        "presenting",
        "released",
        "model",
        "destroyed",
        "hidden",
        "voice",
        "project",
    ],
)
def test_minimize_refuses_actual_stale_or_unsafe_scope(task, changed):
    owner, parent, window, lease = task
    if changed == "foreign":
        parent._quill_agent_runtime_owner = object()
    elif changed == "modal":
        window.modal = True
    elif changed == "presenting":
        window._presentation_policy = Presenting(enabled=True)
    elif changed == "released":
        owner.release(window._runtime_key)
    elif changed == "model":
        window._model = ConversationModel()
    elif changed == "destroyed":
        window.deleted = True
    elif changed == "hidden":
        window.shown = False
    elif changed == "voice":
        window._views._voice = SimpleNamespace(
            panel=SimpleNamespace(capture=SimpleNamespace(active=True)), continuous=None
        )
    else:
        window._project_hooks = SimpleNamespace(
            current_project=lambda: object(), context_project=object()
        )
    assert not lease.minimize() and window.iconize_calls == []
    assert not window.stops


def test_return_refuses_foreign_owner_and_never_raises_after_activation_invalidates(task):
    _owner, parent, window, lease = task
    assert lease.minimize()
    notices = []
    assert return_minimized_task(window, Parent(), notices.append)
    assert window.IsIconized() and window.raised == 0 and notices
    window.after_iconize = lambda value: setattr(window, "modal", not value)
    assert not lease.restore(parent)
    assert not window.IsIconized() and window.raised == 0 and window.instruction.focus == 0


def test_structured_pinned_document_return_never_retargets_or_revives_closed_tab(task):
    from quill.ui.agent_origin_navigation import EditorOrigin
    from quill.ui.document_task_target import DocumentTaskTarget
    from tests.unit.ui.test_document_task_target import FullOwner

    _runtime, parent, window, lease = task
    editor = FullOwner()
    editor.frame = parent
    original = editor.editor
    target = DocumentTaskTarget(
        EditorOrigin(editor, original, parent, editor._document_tabs[0]),
        original,
        native=False,
    )
    window._hooks.document_target = target
    assert lease.minimize()
    editor.select(1)
    # Return only shows the existing task; original pinned tool target is not
    # current until the user switches back. No work is sent or retargeted.
    assert lease.restore(parent)
    assert not target.current() and window._hooks.document_target is target
    assert lease.minimize()
    editor._document_tabs.pop(0)
    assert not lease.restore(parent)
    assert window.IsIconized() and window.raised == 1 and not window.stops


def test_return_does_not_guess_a_hidden_last_control(task):
    _owner, parent, window, lease = task
    lease.remember(window.reading)
    assert lease.minimize()
    window.reading.visible = False
    assert lease.restore(parent)
    assert window.reading.focus == 0 and window.instruction.focus == 0 and window.raised == 1


def _bind_document_return(editor, owner, window):
    from quill.ui.agent_native_draft import NativeDraftLease
    from tests.unit.ui.test_document_task_target import scope

    editor._ai_windows = {"task": window, "task:app": window}
    notices = []
    editor._announce = notices.append
    editor._ai_task_engine = lambda: pytest.fail(
        "Return to an existing task must not request an engine or harness."
    )
    window._hooks.document_target = scope(editor)
    window._draft_lease = NativeDraftLease(window)
    owner.retain_draft(window._runtime_key, window._model, window._draft_lease)
    return notices


def test_named_document_and_app_reopen_before_any_engine_selection(task):
    from tests.unit.ui.test_document_task_target import FullOwner

    owner, parent, window, lease = task
    editor = FullOwner()
    editor.frame = parent
    notices = _bind_document_return(editor, owner, window)
    assert lease.minimize()
    editor.cmd_ai_task()
    assert not window.IsIconized()
    assert lease.minimize()
    editor._open_app_task(SimpleNamespace(agent_id="app"), None, instruction_help="")
    assert not window.IsIconized() and not notices


@pytest.mark.parametrize("minimized", [False, True])
def test_document_task_key_refuses_other_full_tab_but_returns_exact_original(task, minimized):
    from tests.unit.ui.test_document_task_target import FullOwner

    owner, parent, window, lease = task
    editor = FullOwner()
    editor.frame = parent
    notices = _bind_document_return(editor, owner, window)
    lease.remember(window.reading)
    if minimized:
        assert lease.minimize()
    editor.select(1)
    editor.cmd_ai_task()
    assert window.IsIconized() is minimized and not window.raised and not window.reading.focus
    assert "originating document" in notices[-1]
    editor.select(0)
    editor.cmd_ai_task()
    assert not window.IsIconized() and window.raised == 1 and window.reading.focus == 1
    assert window.instruction.text == "unsent draft"
    assert window.instruction.selection == (1, 5) and not window.stops


def test_document_return_rechecks_origin_after_deiconize_and_keeps_pending(task):
    from tests.unit.ui.test_document_task_target import FullOwner

    owner, parent, window, lease = task
    editor = FullOwner()
    editor.frame = parent
    notices = _bind_document_return(editor, owner, window)
    pending = Future()
    window.pending = PendingQueue()
    item = window.pending.add("Keep waiting")
    parked = ParkedPresentations()
    asks = []
    parked.park(ParkedPresentation(item, lambda: asks.append(item), pending.done))
    owner.retain_presentations(window._runtime_key, parked)
    assert lease.minimize()
    window.after_iconize = lambda value: editor.select(1) if not value else None
    editor.cmd_ai_task()
    assert not window.raised and not window.instruction.focus and not pending.done()
    assert not asks and window.pending.waiting() == [item]
    assert notices and not window.stops and window.instruction.text == "unsent draft"


def test_lite_document_return_checks_frame_generation_and_explicit_modal_policy():
    from quill.ui.document_task_target import replace_lite_document
    from tests.unit.ui.test_document_task_target import LiteOwner

    owner = AgentRuntimeOwner(lambda _fn: None)
    editor = LiteOwner()
    editor._quill_agent_runtime_owner = owner
    window = Window(owner, editor)
    notices = _bind_document_return(editor, owner, window)
    try:
        window.modal = True
        editor.cmd_ai_task()
        assert not window.raised and notices
        window.modal = False
        window._presentation_policy = Presenting(enabled=True)
        editor.cmd_ai_task()
        assert not window.raised
        window._presentation_policy = Presenting()
        other = LiteOwner()
        editor.app.frames.append(other)
        editor.app.active_frame = other
        editor.cmd_ai_task()
        assert not window.raised
        editor.app.active_frame = editor
        editor.cmd_ai_task()
        assert window.raised == 1
        replace_lite_document(editor)
        editor.cmd_ai_task()
        assert window.raised == 1 and "originating document" in notices[-1]
        assert not window.stops
    finally:
        unregister_live_agent_view(window._views)
        owner.close()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
def test_actual_agent_window_menu_iconize_and_return_existing_control(wx_session_app):
    import wx

    from quill.ui.agent_runtime_owner import runtime_for
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow
    from quill.ui.native_task_minimize import LABEL
    from tests.unit.ui.test_document_task_target import FullOwner, scope

    parent = wx.Frame(None)
    editor = FullOwner()
    editor.frame = parent
    parent.Show()
    owner = runtime_for(parent)
    assert owner is not None

    def forbidden(*_args):
        pytest.fail("Minimize and return must never start a runner.")

    window = AgentWindow(
        parent,
        AgentTaskHooks(
            announce=lambda _text: None,
            connection="copilot",
            make_runner=forbidden,
            make_host=forbidden,
            runtime_owner=owner,
            document_target=scope(editor),
        ),
    )
    editor._ai_windows = {"task": window}
    editor._announce = lambda _text: None
    editor._ai_task_engine = forbidden
    try:
        window.Show()
        window.Raise()
        window.instruction.SetFocus()
        window.instruction.ChangeValue("unsent draft")
        window.instruction.SetSelection(1, 5)
        wx.Yield()
        item = window.GetMenuBar().FindMenuItem("View", LABEL)
        assert item != wx.NOT_FOUND
        lease = window._native_task_minimize
        lease.remember(window.instruction)
        event = wx.CommandEvent(wx.EVT_MENU.typeId, item)
        window.ProcessEvent(event)
        wx.Yield()
        assert window.IsIconized()
        editor.select(1)
        editor.cmd_ai_task()
        assert window.IsIconized()
        editor.select(0)
        editor.cmd_ai_task()
        wx.Yield()
        assert not window.IsIconized() and window.instruction.GetValue() == "unsent draft"
        assert window.instruction.GetSelection() == (1, 5)
        assert owner.host.owns_registered_model(window._runtime_key, window._model)
        assert not window._model.turns
    finally:
        window.Destroy()
        parent.Destroy()
        wx.Yield()


def test_actual_sessions_and_project_named_return_never_launch_an_engine(task):
    from quill.ui.native_agent_views import _open_session
    from quill.ui.project_task_commands import ProjectTaskMixin

    owner, parent, window, lease = task
    source = Window(owner, parent)
    notices = []
    source._views._announce = notices.append
    try:
        assert lease.minimize()
        source._presentation_policy = Presenting(True)
        _open_session(window._runtime_key, source._views)
        assert window.IsIconized() and notices and window.raised == 0
        source._presentation_policy = Presenting()
        _open_session(window._runtime_key, source._views)
        assert not window.IsIconized() and window.raised == 1
        assert lease.minimize()
        project = object()
        window._project_hooks = SimpleNamespace(
            current_project=lambda: project, context_project=project
        )

        class Editor(ProjectTaskMixin):
            def _developer_ready(self):
                return True

            def _ai_parent(self):
                return parent

            def _ai_project(self):
                return project

            def _ai_project_window(self):
                return window

            def _announce(self, text):
                notices.append(text)

            def _ai_task_engine(self):
                pytest.fail(
                    "An existing minimized project must return without requesting an engine."
                )

        Editor().cmd_project_task()
        assert not window.IsIconized() and window.raised == 2
    finally:
        unregister_live_agent_view(source._views)


@pytest.mark.parametrize("closing", ["window", "parent"])
def test_scheduled_destroy_refuses_minimized_return_without_focus(task, closing, monkeypatch):
    import wx

    _owner, parent, window, lease = task
    assert lease.minimize()
    deleting = window if closing == "window" else parent
    monkeypatch.setattr(
        wx,
        "GetApp",
        lambda: SimpleNamespace(IsScheduledForDestruction=lambda candidate: candidate is deleting),
    )
    notices = []
    assert return_minimized_task(window, parent, notices.append)
    assert window.IsIconized() and not window.raised and not window.instruction.focus
    assert notices


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx display"
)
def test_actual_deferred_destroy_refuses_old_draft_and_retires_only_owned_frame(wx_session_app):
    import wx

    from quill.ui.agent_runtime_owner import runtime_for
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow

    app = wx.GetApp()
    loop = wx.GUIEventLoop()
    previous = wx.EventLoop.GetActive()
    wx.EventLoop.SetActive(loop)
    parent = wx.Frame(None)
    owner = runtime_for(parent)

    def forbidden(*_args):
        pytest.fail("Scheduled destruction cannot start a task.")

    window = AgentWindow(
        parent,
        AgentTaskHooks(
            announce=lambda _text: None,
            connection="copilot",
            make_runner=forbidden,
            make_host=forbidden,
            runtime_owner=owner,
        ),
    )
    key, model = window._runtime_key, window._model
    draft, minimize = window._draft_lease, window._native_task_minimize
    try:
        parent.Show()
        window.Show()
        window.instruction.ChangeValue("unsent draft")
        receipt = draft.capture()
        assert receipt is not None
        child = wx.Panel(window)
        child.Destroy()
        app.ProcessPendingEvents()
        loop.ProcessIdle()
        assert owner.host.owns_registered_model(key, model) and draft.current()
        window.Destroy()
        assert not draft.current() and not draft.consume(receipt)
        assert not minimize.restore(parent)
        app.ProcessPendingEvents()
        loop.ProcessIdle()
        assert not owner.host.owns_registered_model(key, model) and not draft.current()
        assert not owner._closed
        parent.Destroy()
        app.ProcessPendingEvents()
        loop.ProcessIdle()
        assert owner._closed
    finally:
        if window:
            window.Destroy()
        if parent:
            parent.Destroy()
        app.ProcessPendingEvents()
        loop.ProcessIdle()
        wx.EventLoop.SetActive(previous)
