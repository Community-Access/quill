"""Explicit return from an idle task never guesses an editor or sends a draft."""

from __future__ import annotations

import os
import sys
from importlib import import_module
from types import MethodType, SimpleNamespace

import pytest
import wx

from quill.core.ai.conversation_model import ConversationModel, RecordKind, RecordState
from quill.ui import agent_origin_navigation as navigation
from quill.ui.agent_views_host import ViewPosition


class Control:
    def __init__(self, value="Unsent draft"):
        self.value = value
        self.selection = (2, 6)
        self.focused = False

    def SetFocus(self):
        self.focused = True

    def GetValue(self):
        return self.value

    def GetSelection(self):
        return self.selection

    def SetSelection(self, *selection):
        self.selection = selection


class Frame:
    def Raise(self):
        pass

    def IsIconized(self):
        return False

    def Show(self):
        pass

    def SetFocus(self):
        pass


class Owner:
    def __init__(self):
        self.frame = Frame()
        self.notes = []
        self._document_tabs = [
            SimpleNamespace(document=object(), editor=Control("First document")),
            SimpleNamespace(document=object(), editor=Control("Second document")),
        ]
        self._select_tab(0)

    def _select_tab(self, index):
        tab = self._document_tabs[index]
        self.document, self.editor = tab.document, tab.editor

    def _ai_parent(self):
        return self.frame

    def _ai_control(self):
        return self.editor

    def _announce(self, note):
        self.notes.append(note)


class Views:
    def __init__(self):
        self.window = Frame()
        self.model = ConversationModel()
        self.look = SimpleNamespace(look="workbench")
        self.prompt = Control()
        self._composer = lambda: self.prompt
        self.restored = []
        self.active_panel = SimpleNamespace(
            capture=lambda focus: ViewPosition(),
            restore=self.restored.append,
            focus_messages=lambda: self.restored.append("focus"),
        )
        self._announce = lambda _text: None


def test_idle_origin_return_uses_exact_tab_and_untouched_draft(monkeypatch):
    owner, views = Owner(), Views()
    origin = navigation.EditorOrigin(owner, owner.editor, owner.frame, owner._document_tabs[0])
    first = owner.editor
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: views.prompt))
    owner._select_tab(1)
    assert origin.go(views)
    assert owner.editor is first and first.focused
    assert views.prompt.GetValue() == "Unsent draft"
    owner._select_tab(1)
    assert not navigation.return_to_agent(owner)
    assert getattr(owner, navigation._TOKEN) is not None
    owner._select_tab(0)
    views.prompt.selection = (0, 0)
    assert navigation.return_to_agent(owner)
    assert views.prompt.GetSelection() == (2, 6)
    assert views.prompt.GetValue() == "Unsent draft"
    assert not navigation.return_to_agent(owner)
    origin.close()


def test_origin_refuses_busy_pending_presenting_and_stale_document(monkeypatch):
    owner, views = Owner(), Views()
    tab = owner._document_tabs[0]
    origin = navigation.EditorOrigin(owner, owner.editor, owner.frame, tab)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: views.prompt))
    views.window._running = True
    assert not origin.go(views)
    views.window._running = False
    views.window.pending = SimpleNamespace(waiting=lambda: ["actual broker request"])
    assert not origin.go(views)
    views.window.pending = SimpleNamespace(waiting=list)
    pending = views.model.append(RecordKind.APPROVAL, "Review", state=RecordState.PENDING)
    assert not origin.go(views)
    views.model.update(pending.id, state=RecordState.DONE)
    views.window._presentation_policy = SimpleNamespace(enabled=True)
    assert not origin.go(views)
    views.window._presentation_policy.enabled = False
    monkeypatch.setattr(navigation, "_modal_open", lambda: True)
    assert not origin.go(views)
    monkeypatch.setattr(navigation, "_modal_open", lambda: False)
    assert origin.go(views)
    tab.document = object()
    assert not navigation.return_to_agent(owner)
    assert getattr(owner, navigation._TOKEN) is None
    assert not origin.go(views)


def test_origin_return_does_not_replace_draft_or_restore_stale_view(monkeypatch):
    owner, views = Owner(), Views()
    origin = navigation.EditorOrigin(owner, owner.editor, owner.frame, owner._document_tabs[0])
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: views.prompt))
    assert origin.go(views)
    views.prompt.value = "A new draft"
    views.prompt.selection = (1, 2)
    assert navigation.return_to_agent(owner)
    assert views.prompt.value == "A new draft"
    assert views.prompt.selection == (1, 2)
    assert origin.go(views)
    views.look.look = "classic"
    assert not navigation.return_to_agent(owner)
    assert views.prompt.value == "A new draft"
    views.look.look = "workbench"
    marker = ViewPosition(views.model.start_turn("Question").id, "messages")
    views.model.finish("completed")
    views.active_panel.capture = lambda _focus: marker
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: None))
    assert origin.go(views)
    assert navigation.return_to_agent(owner)
    assert views.restored == [marker]
    assert origin.go(views)
    views.model = ConversationModel(views.model.session)
    assert not navigation.return_to_agent(owner)
    assert origin.go(views)
    origin.close()
    assert getattr(owner, navigation._TOKEN) is None


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx needs display"
)
@pytest.mark.parametrize("product", ("quill", "lite"))
def test_native_task_origin_action_and_exact_return(product, wx_session_app, tmp_path, monkeypatch):
    from quill.apps.lite import QuillLiteApp
    from quill.apps.lite_shell import QuillLiteShell
    from quill.apps.lite_window import DocumentFrame
    from quill.core.ai.agent_look_preferences import LookPreference
    from quill.core.announce.service import AnnouncementService
    from quill.core.lite.settings import Settings as LiteSettings
    from quill.core.settings import Settings
    from quill.ui.main_frame import MainFrame

    native_agent_views = import_module("quill.ui.native_agent_views")
    monkeypatch.setattr(native_agent_views, "running_app_data_dir", lambda: tmp_path)
    if product == "quill":
        outer = wx.Frame(None)
        editor = object.__new__(MainFrame)
        editor.frame = outer
        editor.settings = Settings()
        if hasattr(editor.settings, "agent_first_run_seen"):
            editor.settings.agent_first_run_seen = True
        editor._announce_service = lambda: AnnouncementService([])
        editor.notebook = wx.Notebook(outer)
        editor._document_tabs = []
        for name in ("Original", "Other"):
            panel = wx.Panel(editor.notebook)
            control = wx.TextCtrl(panel, value=name)
            layout = wx.BoxSizer(wx.VERTICAL)
            layout.Add(control, 1, wx.EXPAND)
            panel.SetSizer(layout)
            editor.notebook.AddPage(panel, name)
            editor._document_tabs.append(SimpleNamespace(editor=control, document=object()))

        def activate(index):
            tab = editor._document_tabs[index]
            editor.editor, editor.document = tab.editor, tab.document

        editor._activate_tab = activate
        editor._select_tab(0)
    else:
        app = SimpleNamespace(
            settings=LiteSettings(),
            voice=SimpleNamespace(braille=lambda _text: None),
            save_settings=lambda: True,
            frames=[],
            active_frame=None,
        )
        if hasattr(app.settings, "agent_first_run_seen"):
            app.settings.agent_first_run_seen = True
        outer = QuillLiteShell(app, (900, 700))
        app.shell = outer
        app.focus_frame = MethodType(QuillLiteApp.focus_frame, app)
        editor = DocumentFrame.__new__(DocumentFrame)
        wx.MDIChildFrame.__init__(
            editor,
            outer,
            wx.ID_ANY,
            title="Native Lite source",
            style=wx.DEFAULT_FRAME_STYLE & ~wx.SYSTEM_MENU,
        )
        editor.control = wx.TextCtrl(editor, value="Original")
        editor.path = None
        editor._loading = False
        editor.app = app
        app.frames.append(editor)
        app.active_frame = editor
    notices = []
    editor._announce = notices.append
    editor._ai_task_engine = lambda: ("codex", object())
    editor._ai_task_notifier = lambda: None
    editor._ai_task_insight_for_window = lambda: None
    editor._ai_chat_tools = lambda: None
    outer.Show()
    if product == "lite":
        editor.Show()
    task = None
    try:
        original = editor._ai_control()
        editor.cmd_ai_task()
        task = editor._ai_windows["task"]
        assert task._runner is None
        wx.Yield()
        task._views.use(LookPreference("workbench"), remember=False)
        task.instruction.SetValue("Do not send me")
        task.instruction.SetFocus()
        wx.Yield()
        task.instruction.SetSelection(1, 5)
        if product == "quill":
            editor._select_tab(1)
            task.Raise()
            task.instruction.SetFocus()
            wx.Yield()
            task.instruction.SetSelection(1, 5)
        menu = task.GetMenuBar().GetMenu(task.GetMenuBar().FindMenu("View"))
        item_id = menu.FindItem("Go to Originating Editor")
        assert item_id != wx.NOT_FOUND
        update = wx.UpdateUIEvent(item_id)
        task.GetEventHandler().ProcessEvent(update)
        assert update.GetEnabled()
        event = wx.CommandEvent(wx.wxEVT_MENU, item_id)
        task.GetEventHandler().ProcessEvent(event)
        wx.Yield()
        assert editor._ai_control() is original
        assert getattr(editor, navigation._TOKEN) is not None
        assert task.instruction.GetValue() == "Do not send me"
        editor.cmd_ai_return_to_agent()
        wx.Yield()
        assert getattr(editor, navigation._TOKEN) is None
        assert task.instruction.GetValue() == "Do not send me"
        assert task.instruction.GetSelection() == (1, 5)
        assert task._runner is None
        assert original.GetValue() == "Original"
    finally:
        if task:
            task.Destroy()
            wx.Yield()
        outer.Destroy()
        wx.Yield()
