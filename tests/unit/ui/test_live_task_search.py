"""Live task search uses exact owner and selected recorded identity, never task authority."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest
import wx

from quill.core.ai.activity_stream import PendingQueue
from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.conversation_model import (
    ConversationModel,
    EventKind,
    ModelEvent,
    RecordKind,
    RecordState,
    Session,
)
from quill.core.ai.live_task_search import MAX_FINGERPRINT_TEXT, search_model
from quill.ui import agent_live_task_search as search
from quill.ui.agent_insight_commands import AgentInsightCommandsMixin, TaskInsight
from quill.ui.agent_views_host import register_live_agent_view, unregister_live_agent_view


class View:
    pass


class Owner:
    def __init__(self):
        self.scope = object()
        self.parent = SimpleNamespace(IsDescendant=lambda _: True)
        self.said = []

    def _ai_host(self):
        return self.scope

    def _ai_parent(self):
        return self.parent

    def _announce(self, text):
        self.said.append(text)


@pytest.fixture
def registered():
    views = []
    yield views
    for view in views:
        unregister_live_agent_view(view)


def _task(owner, registered, text="Needle in this answer."):
    view = View()
    model = ConversationModel(Session(title="Exact live task", folder_or_document="Project North"))
    model.start_turn("Instruction")
    row = model.append(RecordKind.ANSWER, text, speaker="AI")
    model.finish("done")
    view.model = model
    view.look = SimpleNamespace(look="answer_list")
    view._closed = False
    calls = []
    view.active_panel = SimpleNamespace(
        _messages=SimpleNamespace(ids=(row.id,)),
        select_message=lambda identity: calls.append(identity) or True,
        focus_review=lambda: calls.append("review"),
    )
    view.window = SimpleNamespace(
        _views=view,
        _model=model,
        _hooks=SimpleNamespace(insight=TaskInsight(owner)),
        pending=PendingQueue(),
        IsShown=lambda: True,
        IsIconized=lambda: False,
        Raise=lambda: calls.append("raise"),
    )
    register_live_agent_view(view)
    registered.append(view)
    return view, row, calls


def test_bounded_record_and_project_search_hides_recognizable_secrets():
    model = ConversationModel(Session(title="Heading review", folder_or_document="Project North"))
    model.start_turn("Initial question")
    secret = "sk-" + "abcdef1234567890" * 3
    answer = model.append(RecordKind.ANSWER, f"Needle and a credential {secret}")
    match = search_model(model, "needle", task_number=1)
    assert match.matches[0].record_id == answer.id
    assert "Needle" in match.matches[0].label and secret not in match.matches[0].label
    metadata = search_model(model, "project north", task_number=1)
    assert len(metadata.matches) == 1 and metadata.matches[0].record_id == answer.id
    assert "Project North" in metadata.matches[0].label
    assert search_model(model, "needle", task_number=1, record_limit=1).limited
    model.append(RecordKind.ANSWER, "Needle " + "x" * MAX_FINGERPRINT_TEXT)
    capped = search_model(model, "needle", task_number=1)
    assert capped.limited and len(capped.matches) == 1


def test_search_only_exact_registered_same_owner_open_tasks(registered):
    owner, foreign = Owner(), Owner()
    view, row, calls = _task(owner, registered)
    _task(foreign, registered)
    hidden, _, _ = _task(owner, registered)
    hidden.window.IsShown = lambda: False
    masked, _, _ = _task(owner, registered)
    masked.window._presentation_policy = Presenting(enabled=True)
    unscoped, _, _ = _task(owner, registered)
    unscoped.window._hooks.insight = None
    hits, limited = search.search_open_tasks(owner, "needle")
    assert not limited and len(hits) == 1
    assert hits[0].view() is view and hits[0].record.record_id == row.id
    assert not calls
    assert search.search_open_tasks(owner, "needle", expected_scope=foreign.scope) == ((), False)
    owner._presentation_policy = Presenting(enabled=True)
    assert search.search_open_tasks(owner, "needle") == ((), False)


def test_selected_current_look_review_and_stale_refusal(monkeypatch, registered):
    owner = Owner()
    view, row, calls = _task(owner, registered)
    monkeypatch.setattr(search, "_modal_open", lambda: False)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: owner.parent))
    hit = search.search_open_tasks(owner, "needle")[0][0]
    before = view.model.turns
    assert search.navigate_task_match(owner, owner.scope, owner.parent, hit)
    assert calls == ["raise", row.id, "review"]
    assert view.model.turns == before and view.look.look == "answer_list"
    calls.clear()
    view.model.update(row.id, state=RecordState.DECLINED)
    assert not search.navigate_task_match(owner, owner.scope, owner.parent, hit)
    assert "changed" in owner.said[-1] and not calls


def test_no_focus_or_approval_for_busy_pending_foreign_masked_or_unsupported(
    monkeypatch, registered
):
    owner = Owner()
    view, _, calls = _task(owner, registered)
    hit = search.search_open_tasks(owner, "needle")[0][0]
    monkeypatch.setattr(search, "_modal_open", lambda: False)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: owner.parent))
    view.window._running = True
    assert not search.navigate_task_match(owner, owner.scope, owner.parent, hit)
    view.window._running = False
    waiting = view.window.pending.add("Private waiting decision")
    assert not search.navigate_task_match(owner, owner.scope, owner.parent, hit)
    view.window.pending.resolve(waiting)
    view.window._presentation_policy = Presenting(enabled=True)
    assert not search.navigate_task_match(owner, owner.scope, owner.parent, hit)
    view.window._presentation_policy = Presenting()
    view.look.look = "changes"
    assert not search.navigate_task_match(owner, owner.scope, owner.parent, hit)
    assert "No look was changed" in owner.said[-1]
    view.look.look = "answer_list"
    monkeypatch.setattr(search, "_modal_open", lambda: True)
    assert not search.navigate_task_match(owner, owner.scope, owner.parent, hit)
    monkeypatch.setattr(search, "_modal_open", lambda: False)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: None))
    assert not search.navigate_task_match(owner, owner.scope, owner.parent, hit)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: owner.parent))
    old_scope = owner.scope
    owner.scope = object()
    assert not search.navigate_task_match(owner, old_scope, owner.parent, hit)
    assert not calls


def test_pending_request_arriving_on_activation_cannot_move_review(monkeypatch, registered):
    owner = Owner()
    view, _, calls = _task(owner, registered)
    monkeypatch.setattr(search, "_modal_open", lambda: False)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: owner.parent))
    hit = search.search_open_tasks(owner, "needle")[0][0]
    view.window.Raise = lambda: view.window.pending.add("Actually waiting")
    assert not search.navigate_task_match(owner, owner.scope, owner.parent, hit)
    assert not calls and len(view.window.pending.waiting()) == 1


def test_one_menu_palette_command_with_unclaimed_lite_mnemonic():
    from quill.core.lite.commands_ai import AI_MENU_ROWS
    from quill.core.lite.commands_insight import INSIGHT_EQUIVALENTS
    from quill.ui.main_frame_agent_insight import INSIGHT_ROWS

    handler, command = "cmd_ai_find_open_tasks", "tools.ai_find_open_tasks"
    row = next(row for row in AI_MENU_ROWS if row[3] == handler)
    assert row[2] == "" and "&M" in row[1]
    assert (
        sum("&m" in label.casefold() for menu, label, _, _, _ in AI_MENU_ROWS if menu == row[0])
        == 1
    )
    assert INSIGHT_EQUIVALENTS[handler] == command
    assert (command, "Find Messages in Open Agent Tasks...", handler) in INSIGHT_ROWS


def test_explicit_native_query_and_selection_defers_navigation(
    monkeypatch, registered, wx_call_after
):
    owner = Owner()
    view, row, calls = _task(owner, registered)
    monkeypatch.setattr(search, "_modal_open", lambda: False)
    deferred = []
    closed = []
    help_texts = []
    text = SimpleNamespace(SetMaxLength=lambda _: None, SetHelpText=lambda _: None)
    query = SimpleNamespace(
        GetValue=lambda: "needle",
        SetHelpText=help_texts.append,
        Destroy=lambda: closed.append("query"),
    )
    choice = SimpleNamespace(
        GetSelection=lambda: 0,
        SetHelpText=help_texts.append,
        Destroy=lambda: closed.append("choice"),
    )
    monkeypatch.setattr(wx, "TextEntryDialog", lambda *_: query)
    monkeypatch.setattr(search, "text_entry_field", lambda _dialog: text)
    monkeypatch.setattr(wx, "SingleChoiceDialog", lambda *_: choice)
    monkeypatch.setattr(search, "apply_modal_ids", lambda *_a, **_k: None)
    monkeypatch.setattr(search, "show_modal_dialog", lambda *_: wx.ID_OK)
    wx_call_after(lambda callback, *args: deferred.append((callback, args)))
    AgentInsightCommandsMixin.cmd_ai_find_open_tasks(owner)
    assert closed == ["query", "choice"] and not calls and len(deferred) == 1
    assert len(help_texts) == 2 and all(help_texts)
    callback, args = deferred[0]
    assert callback is search.navigate_task_match
    assert args[-1].view() is view and args[-1].record.record_id == row.id


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native wx test needs display",
)
def test_native_selected_open_task_review_retains_actual_draft(wx_session_app, registered):
    from quill.ui.agent_answer_list_panel import AgentAnswerListPanel

    owner = Owner()
    editor = wx.Frame(None, title="Editor")
    owner.parent = editor
    document = wx.TextCtrl(editor, value="Editor document")
    view, row, _calls = _task(owner, registered)
    model = view.model
    frame = wx.Frame(editor, title="Actual open task")
    view.window = frame
    frame._views = view
    frame._model = model
    frame._hooks = SimpleNamespace(insight=TaskInsight(owner))
    frame.pending = PendingQueue()
    panel = wx.Panel(frame)
    layout = wx.BoxSizer(wx.VERTICAL)
    panel.SetSizer(layout)
    prompt = wx.TextCtrl(panel, value="Unsent draft")
    reader = AgentAnswerListPanel(
        panel,
        model,
        composer=lambda: prompt,
        announce=owner._announce,
        sessions=lambda: (model,),
        open_session=lambda _: None,
    )
    view.active_panel = reader
    layout.Add(reader, 1, wx.EXPAND)
    layout.Add(prompt, 0, wx.EXPAND)
    frame.SetSize((700, 650))
    editor.SetSize((700, 650))
    frame.Show()
    editor.Show()
    try:
        reader.on_model_event(ModelEvent(EventKind.APPENDED, tuple(r.id for r in model.records)))
        prompt.SetSelection(1, 6)
        selection = prompt.GetSelection()
        editor.Raise()
        document.SetFocus()
        wx.Yield()
        hits, _ = search.search_open_tasks(owner, "needle")
        assert len(hits) == 1 and hits[0].record.record_id == row.id
        assert search.navigate_task_match(owner, owner.scope, editor, hits[0])
        wx.Yield()
        assert wx.Window.FindFocus() is reader.review
        assert reader.review.GetValue() == row.full_text
        assert prompt.GetValue() == "Unsent draft" and prompt.GetSelection() == selection
    finally:
        frame.Destroy()
        editor.Destroy()
        wx.Yield()
