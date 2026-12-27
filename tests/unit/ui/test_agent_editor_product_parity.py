"""Real editor command ownership and native agent-window entry parity.

The editor startup/wizard, account lookup and unrelated host services are not
under test here. Each product keeps its actual class, parent and command
dispatch, and constructs the real shared native task window. No task is sent.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_both_editor_guides_describe_the_same_agent_workflow():
    root = Path(__file__).resolve().parents[3]
    sections = []
    for path in (
        "docs/user guide/quill-guide/quill-guide-10-ai-when-you-want-it.md",
        "standalone/quilllite/docs/guide/lite-guide-10-ai-help.md",
    ):
        text = (root / path).read_text(encoding="utf-8")
        sections.append(
            text.split("## Choose how you work with an agent", 1)[1].split(
                "## What you learned, and where to go next", 1
            )[0]
        )
    assert sections[0] == sections[1]
    for label in (
        "Agent Look...",
        "Approve and Start",
        "Approve, Don't Start",
        "Keep Planning",
        "Answer Later",
        "Agent voice controls...",
        "Practice an Agent Look",
        "Alt+F2",
        "selected session's current status",
        "Enter opens a separate formatted read-only review",
        "A waiting approval still uses the task's actual native review controls.",
        "Guided does not permit a grant for the whole task.",
        "no conversation is sent to another AI",
        "A comparison between engines, a relay",
    ):
        assert label in sections[0]


def test_actual_editor_classes_share_agent_commands():
    from quill.apps.lite_window import DocumentFrame
    from quill.ui.agent_origin_navigation import AgentOriginNavigationMixin
    from quill.ui.hosted_ai_answers import AiAnswersMixin
    from quill.ui.hosted_ai_commands import HostedAiMixin
    from quill.ui.hosted_ai_conversation_tools import AiConversationToolsMixin
    from quill.ui.hosted_ai_task_commands import AgentTaskMixin
    from quill.ui.main_frame import MainFrame
    from quill.ui.project_task_commands import ProjectTaskMixin

    for cls in (MainFrame, DocumentFrame):
        assert cls.cmd_ai_return_to_agent is AgentOriginNavigationMixin.cmd_ai_return_to_agent
        assert cls.cmd_ai_task is ProjectTaskMixin.cmd_ai_task
        assert cls._open_document_task is AgentTaskMixin._open_document_task
        assert cls._ai_task_runner is AgentTaskMixin._ai_task_runner
        assert cls.cmd_project_task is ProjectTaskMixin.cmd_project_task
        assert cls._open_project_task is ProjectTaskMixin._open_project_task
        assert cls.cmd_ai_chat_key is AiAnswersMixin.cmd_ai_chat_key
        assert cls._open_ai_chat is HostedAiMixin._open_ai_chat
        assert cls.cmd_ai_find_conversations is AiConversationToolsMixin.cmd_ai_find_conversations


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="Real Full/Lite native agent entry requires a wx display",
)
@pytest.mark.parametrize("product", ("quill", "lite"))
def test_editor_command_opens_real_agent_window_on_its_native_parent(
    product, wx_session_app, tmp_path, monkeypatch
):
    import wx

    from quill.apps.lite_shell import QuillLiteShell
    from quill.apps.lite_window import DocumentFrame
    from quill.core.ai.agent_look_preferences import LookPreference
    from quill.core.ai.conversation_model import RecordKind
    from quill.core.announce.service import AnnouncementService
    from quill.core.lite.settings import Settings as LiteSettings
    from quill.core.settings import Settings
    from quill.ui import native_agent_views
    from quill.ui.agent_window import AgentWindow
    from quill.ui.main_frame import MainFrame

    monkeypatch.setattr(native_agent_views, "running_app_data_dir", lambda: tmp_path)
    # Only the application startup shell is substituted. Both actual editor
    # classes still supply _ai_parent/_ai_host and use the real command.
    if product == "quill":
        outer = wx.Frame(None)
        editor = object.__new__(MainFrame)
        editor.frame = outer
        editor.settings = Settings(agent_first_run_seen=True)
        editor.notebook = wx.Notebook(outer)
        editor._document_tabs = []
        for title in ("Original document", "Other document"):
            tab_panel = wx.Panel(editor.notebook)
            control = wx.TextCtrl(tab_panel, value=title)
            tab_sizer = wx.BoxSizer(wx.VERTICAL)
            tab_sizer.Add(control, 1, wx.EXPAND)
            tab_panel.SetSizer(tab_sizer)
            editor.notebook.AddPage(tab_panel, title)
            editor._document_tabs.append(SimpleNamespace(editor=control, document=object()))

        def activate(index):
            tab = editor._document_tabs[index]
            editor.editor, editor.document = tab.editor, tab.document

        editor._activate_tab = activate
        editor._select_tab(0)
        editor._announce_service = lambda: AnnouncementService([])
    else:
        app = SimpleNamespace(
            settings=LiteSettings(agent_first_run_seen=True),
            voice=SimpleNamespace(braille=lambda _text: None),
            save_settings=lambda: True,
            frames=[],
            active_frame=None,
        )
        # Use the actual Lite shell: it installs its placeholder menu before
        # disabling wx's automatic Window menu. The real document constructor
        # then creates the MDI child without a system menu (wxMSW).
        outer = QuillLiteShell(app, (900, 700))
        app.shell = outer
        editor = DocumentFrame.__new__(DocumentFrame)
        wx.MDIChildFrame.__init__(
            editor,
            app.shell,
            wx.ID_ANY,
            title="QUILL Lite test document",
            style=wx.DEFAULT_FRAME_STYLE & ~wx.SYSTEM_MENU,
        )
        editor.control = wx.TextCtrl(editor, value="Original document")
        editor.path = None
        editor._loading = False
        editor.app = app
        app.frames.append(editor)
        app.active_frame = editor
    notices = []
    editor._announce = notices.append
    # Crossing the provider permission/account boundary is out of scope. The
    # harness sentinel must never be run and the original document is untouched.
    editor._ai_task_engine = lambda: ("codex", object())
    editor._ai_task_notifier = lambda: None
    editor._ai_task_insight_for_window = lambda: None
    editor._ai_chat_tools = lambda: None
    outer.Show()
    if product == "lite":
        editor.Show()
    task = None
    parent = editor._ai_parent()
    try:
        editor.cmd_ai_task()
        task = editor._ai_windows["task"]
        assert isinstance(task, AgentWindow)
        assert task.GetParent() is parent
        assert task._runtime_owner is parent._quill_agent_runtime_owner
        assert task._draft_lease.current()
        assert task._runtime_owner.owns_draft(task._runtime_key, task._model, task._draft_lease)
        assert task._runtime_key
        assert task._hooks.editor_origin is not None
        assert task._hooks.editor_origin.valid()
        assert task._hooks.editor_origin.current()
        assert task._hooks.editor_origin.control() is editor._ai_control()
        assert task._hooks.voice is not None
        assert task._hooks.voice.settings is editor._ai_host().settings
        assert task._hooks.voice.app == product
        assert not task._views._voice.hooks.settings.agent_voice_input_enabled
        assert not task._views._voice.hooks.settings.agent_voice_output_enabled
        assert task._plan_checkbox is not None
        assert task._hooks.guided_available and "guided" in task._views._panels
        assert task._runner is None
        model = task._model
        assert task._views.model is model
        wx.Yield()  # settle the deferred focus from the real command
        task.instruction.SetValue("Unsent instruction")
        task.instruction.SetFocus()
        wx.Yield()
        task.instruction.SetSelection(1, 5)
        for look in (
            "answer_list",
            "terminal",
            "workbench",
            "outline",
            "document",
            "changes",
            "braille_first",
            "guided",
            "classic",
        ):
            task._views.use(LookPreference(look), remember=False, origin=task.instruction)
            assert task._views.look.look == look
            assert task.instruction.GetValue() == "Unsent instruction"
            assert task.instruction.GetSelection() == (1, 5)
            assert task._model is model
        model.append(RecordKind.ANSWER, "Synthetic answer", classic_text="Synthetic answer")
        for i in range(48):
            model.append(RecordKind.STEP, f"Synthetic step {i}")
        assert task.instruction.GetValue() == "Unsent instruction"
        assert task.instruction.GetSelection() == (1, 5)
        assert task._runner is None
        assert editor._ai_control().GetValue() == "Original document"
    finally:
        if task:
            task.Destroy()
            wx.Yield()
        outer.Destroy()
        wx.Yield()
