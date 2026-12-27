"""The existing oldest-request command is application-wide, but never cross-app."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

from quill.core.ai.activity_stream import NOTHING_WAITING, PendingQueue
from quill.core.ai.conversation_model import ConversationModel
from quill.ui.agent_insight_commands import AgentInsightCommandsMixin, TaskInsight
from quill.ui.agent_views_host import (
    live_agent_windows,
    register_live_agent_view,
    unregister_live_agent_view,
)


class Controller(AgentInsightCommandsMixin):
    def __init__(self, app):
        self.app = app
        self._ai_windows = {}
        self.opened = []
        self.said = []

    def _ai_host(self):
        return self.app

    def _ai_safe_mode(self):
        return False

    def _announce(self, text):
        self.said.append(text)

    def _open_agent_activity(self, window, focus, came_from):
        self.opened.append((window, focus, came_from))


class Task:
    def __init__(self, owner, *, closed=False, deleting=False, insight=True):
        self._hooks = SimpleNamespace(insight=TaskInsight(owner) if insight else None)
        self.pending = PendingQueue()
        self._views = View(self, closed=closed)
        self.deleting = deleting

    def IsBeingDeleted(self):
        return self.deleting


class View:
    def __init__(self, window, *, closed):
        self.window = window
        self._closed = closed
        self.model = ConversationModel()


@pytest.fixture
def registered():
    views = []

    def add(window):
        view = window._views
        register_live_agent_view(view)
        views.append(view)
        return view

    yield add
    for view in reversed(views):
        unregister_live_agent_view(view)


def test_replaced_reader_cannot_unregister_current_reader(registered):
    owner = Controller(object())
    original, replacement = Task(owner), Task(owner)
    replacement._views.model = original._views.model
    old_view = registered(original)
    new_view = registered(replacement)
    unregister_live_agent_view(old_view)
    assert replacement in live_agent_windows()
    assert original not in live_agent_windows()
    unregister_live_agent_view(new_view)
    assert replacement not in live_agent_windows()


def test_app_scope_uses_existing_registry_and_never_answers(monkeypatch, registered):
    import wx

    from quill.core.ai.agent_presenting import Presenting

    # Equal values are deliberately not the same app: never route by name.
    app = SimpleNamespace(name="QUILL Lite")
    other_app = SimpleNamespace(name="QUILL Lite")
    assert app == other_app and app is not other_app
    first, second, foreign = Controller(app), Controller(app), Controller(other_app)
    focus = object()
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: focus))

    hidden_foreign = Task(foreign)
    hidden_foreign.pending.add("Foreign, oldest in process")
    closed = Task(second, closed=True)
    closed.pending.add("Closed task")
    dying = Task(second, deleting=True)
    dying.pending.add("Task being destroyed")
    stale = Task(first)
    stale.pending.add("No longer registered")
    older = Task(second)
    oldest = older.pending.add("Other document's request")
    local = Task(first)
    newer = local.pending.add("Current document's request")
    chat = Task(second, insight=False)
    chat.pending.add("Not an actual task")
    # Every real registry row except stale; an editor dictionary can lag a
    # close event, and a wrongly attached foreign task must be refused.
    for window in (hidden_foreign, closed, dying, older, local, chat):
        registered(window)
    first._ai_windows = {
        "task": local,
        "task:stale": stale,
        "task:closed": closed,
        "task:foreign": hidden_foreign,
    }
    second._ai_windows = {"task": older, "task:dying": dying}
    assert first._ai_task_windows()[0] is local  # ordinary status/Activity stay local
    assert first._ai_waiting_task_windows() == [local, older]

    first.cmd_ai_answer_waiting()
    assert first.opened == [(older, "waiting", focus)]
    assert oldest.waiting and newer.waiting
    assert hidden_foreign.pending.waiting() and closed.pending.waiting()

    # A protected oldest request isn't bypassed, answered or disclosed.
    older._presentation_policy = Presenting(True)
    first.cmd_ai_answer_waiting()
    assert len(first.opened) == 1
    assert "Exit Presenting" in first.said[-1]
    assert oldest.waiting
    older._presentation_policy = Presenting(False)
    older.pending.resolve(oldest, withdrawn=True)
    first.cmd_ai_answer_waiting()
    assert first.opened[-1] == (local, "waiting", focus)
    assert newer.waiting
    local.pending.resolve(newer, withdrawn=True)
    first.cmd_ai_answer_waiting()
    assert first.said[-1] == NOTHING_WAITING
    assert len(first.opened) == 2


def test_unscoped_legacy_local_task_remains_local(monkeypatch, registered):
    import wx

    first, second = Controller(object()), Controller(object())
    legacy = Task(first, insight=False)
    legacy.pending.add("Legacy local request")
    foreign = Task(second, insight=False)
    foreign.pending.add("Not local")
    registered(legacy)
    registered(foreign)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: None))
    first._ai_windows = {"task": legacy}
    first.cmd_ai_answer_waiting()
    assert first.opened == [(legacy, "waiting", None)]


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="Actual editor instances and native task frames require a wx display",
)
@pytest.mark.parametrize("product", ("quill", "lite"))
def test_actual_editors_open_tasks_and_route_oldest_same_app_request(
    product, wx_session_app, tmp_path, monkeypatch
):
    import wx

    from quill.apps.lite_shell import QuillLiteShell
    from quill.apps.lite_window import DocumentFrame
    from quill.core.ai.app_task import AppTaskSpec
    from quill.core.announce.service import AnnouncementService
    from quill.core.lite.settings import Settings as LiteSettings
    from quill.core.settings import Settings
    from quill.ui import native_agent_views
    from quill.ui.agent_window import AgentWindow
    from quill.ui.document_task_target import replace_lite_document
    from quill.ui.main_frame import MainFrame

    monkeypatch.setattr(native_agent_views, "running_app_data_dir", lambda: tmp_path)
    if product == "lite":
        app = SimpleNamespace(
            settings=LiteSettings(agent_first_run_seen=True),
            voice=SimpleNamespace(braille=lambda _text: None),
            save_settings=lambda: True,
            frames=[],
            active_frame=None,
        )
        # Actual native shell installs the MDI placeholder menu before any
        # document, and documents use the production no-system-menu style.
        outer = QuillLiteShell(app, (900, 700))
        app.shell = outer
        editors = []
        for title in ("First document", "Second document"):
            editor = DocumentFrame.__new__(DocumentFrame)
            wx.MDIChildFrame.__init__(
                editor,
                app.shell,
                wx.ID_ANY,
                title=title,
                style=wx.DEFAULT_FRAME_STYLE & ~wx.SYSTEM_MENU,
            )
            editor.control = wx.TextCtrl(editor, value=title)
            editor.path = None
            editor._loading = False
            replace_lite_document(editor)
            editor.app = app
            app.frames.append(editor)
            app.active_frame = editor
            editors.append(editor)
    else:
        outer = wx.Frame(None)
        editor = object.__new__(MainFrame)
        editor.frame = outer
        editor.editor = wx.TextCtrl(outer, value="Original document")
        editor.document = object()
        editor._document_tabs = [SimpleNamespace(document=editor.document, editor=editor.editor)]
        editor.settings = Settings(agent_first_run_seen=True)
        editor._announce_service = lambda: AnnouncementService([])
        editors = [editor]
    opened = []
    for editor in editors:
        editor._announce = lambda _text: None
        editor._ai_task_engine = lambda: ("codex", object())
        editor._ai_task_notifier = lambda: None
        editor._ai_chat_tools = lambda: None
        editor._ai_chord = lambda _command: ""
        editor._ai_safe_mode = lambda: False
        editor._open_agent_activity = lambda window, focus, came_from: opened.append((
            window,
            focus,
        ))
    outer.Show()
    if product == "lite":
        for editor in editors:
            editor.Show()
    tasks = []
    try:
        for editor in editors:
            if product == "lite":
                # The user invokes each command from its active MDI document.
                app.active_frame = editor
            editor.cmd_ai_task()
            task = editor._ai_windows["task"]
            assert isinstance(task, AgentWindow)
            assert isinstance(task._hooks.insight, TaskInsight)
            assert task.GetParent() is editor._ai_parent()
            assert task._hooks.document_target.current()
            tasks.append(task)
        if product == "quill":
            # Full has one editor controller; its shared app-task route uses
            # another native task frame on that same app's live registry.
            editor = editors[0]
            editor._open_app_task(
                AppTaskSpec(
                    app="quill",
                    agent_id="synthetic",
                    title="Second task",
                    instructions="Synthetic task; no work is sent.",
                ),
                lambda _context: [],
                instruction_help="Synthetic task; no work is sent.",
            )
            tasks.append(editor._ai_windows["task:synthetic"])
        first, second = tasks
        assert first is not second
        assert first in live_agent_windows() and second in live_agent_windows()
        assert first._hooks.insight.belongs_to_app(editors[0]._ai_host())
        assert second._hooks.insight.belongs_to_app(editors[0]._ai_host())
        wx.Yield()
        older = second.pending.add("Other task, first request")
        newer = first.pending.add("Current task, later request")
        editors[0].cmd_ai_answer_waiting()
        assert opened == [(second, "waiting")]
        assert older.waiting and newer.waiting
        second.pending.resolve(older, withdrawn=True)
        editors[0].cmd_ai_answer_waiting()
        assert opened[-1] == (first, "waiting")
        assert newer.waiting
        assert all(task._runner is None for task in tasks)
    finally:
        for task in tasks:
            if task:
                task.Destroy()
        wx.Yield()
        assert all(window is not task for task in tasks for window in live_agent_windows())
        outer.Destroy()
        wx.Yield()
