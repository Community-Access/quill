"""A Changes row can reopen only its exact live project review, never apply it."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest
import wx

from quill.core.ai.activity_stream import PendingQueue
from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.change_set import ChangeSet
from quill.core.ai.conversation_changes import add_review
from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.ui.project_task_ui import ProjectWindowUi, _Waiting


def _owner():
    calls = []
    model = ConversationModel()
    model.start_turn("Change two files.")
    window = SimpleNamespace(
        _model=model,
        _running=True,
        _views=SimpleNamespace(look=SimpleNamespace(look="changes")),
        pending=PendingQueue(),
        IsActive=lambda: True,
        answer_pending=calls.append,
    )
    return window, ProjectWindowUi(window), calls


def _waiting(window, ui, path="same.py"):
    changes = ChangeSet()
    changes.propose_edit(path, "old", "new")
    waiting = _Waiting(
        lambda: pytest.fail("The reader must not call the broker directly"), False, changes=changes
    )
    waiting.item = window.pending.add("Review the changes.")
    window._model.open_request(RecordKind.APPROVAL, "Review changes.")
    waiting.model_change_ids = list(add_review(window._model, changes))
    ui._waiting.append(waiting)
    ui.bind_review(waiting, window._model)
    return waiting


def test_selected_exact_file_requests_only_its_live_review(monkeypatch):
    window, ui, calls = _owner()
    monkeypatch.setattr(wx, "GetTopLevelWindows", lambda: [])
    first = _waiting(window, ui)
    second = _waiting(window, ui)
    before = first.changes.files[0].hunks[0].accepted, second.changes.files[0].hunks[0].accepted
    assert ui.review_selected(window._model, second.model_change_ids[0])
    assert len(calls) == 1 and calls[0] is second.item
    assert not first.future.done() and not second.future.done()
    assert before == (
        first.changes.files[0].hunks[0].accepted,
        second.changes.files[0].hunks[0].accepted,
    )


def test_stale_foreign_changed_or_ambiguous_review_refused(monkeypatch):
    window, ui, calls = _owner()
    monkeypatch.setattr(wx, "GetTopLevelWindows", lambda: [])
    first = _waiting(window, ui)
    record_id = first.model_change_ids[0]
    assert not ui.review_selected(ConversationModel(window._model.session), record_id)
    assert not ui.review_selected(window._model, "foreign-id")
    first.changes.files[0].hunks[0].new[:] = ["changed after capture"]
    assert not ui.review_selected(window._model, record_id)
    first.changes.files[0].hunks[0].new[:] = ["new"]
    other = _waiting(window, ui)
    other.model_change_ids = [record_id]
    ui.bind_review(other, window._model)
    assert not ui.review_selected(window._model, record_id)
    other.answer(False)
    first.answer(False)
    assert not ui.review_selected(window._model, record_id)
    assert calls == []


def test_review_refused_in_presenting_modal_background_or_other_look(monkeypatch):
    window, ui, calls = _owner()
    monkeypatch.setattr(wx, "GetTopLevelWindows", lambda: [])
    waiting = _waiting(window, ui)
    record_id = waiting.model_change_ids[0]
    window._presentation_policy = Presenting(enabled=True)
    assert not ui.review_selected(window._model, record_id)
    window._presentation_policy = Presenting()
    window.IsActive = lambda: False
    assert not ui.review_selected(window._model, record_id)
    window.IsActive = lambda: True
    window._views.look.look = "guided"
    assert not ui.review_selected(window._model, record_id)
    window._views.look.look = "changes"
    window._explicit_presenting = waiting.item
    assert not ui.review_selected(window._model, record_id)
    window._explicit_presenting = None
    dialog = SimpleNamespace(IsModal=lambda: True)
    monkeypatch.setattr(wx, "Dialog", type(dialog))
    monkeypatch.setattr(wx, "GetTopLevelWindows", lambda: [dialog])
    assert not ui.review_selected(window._model, record_id)
    assert calls == [] and not waiting.future.done()


def test_declined_or_detached_activity_item_refused(monkeypatch):
    window, ui, calls = _owner()
    monkeypatch.setattr(wx, "GetTopLevelWindows", lambda: [])
    waiting = _waiting(window, ui)
    record_id = waiting.model_change_ids[0]
    window.pending.resolve(waiting.item, withdrawn=True)
    assert not ui.review_selected(window._model, record_id)
    waiting.item = window.pending.add("Different review")
    assert not ui.review_selected(window._model, record_id)
    assert not calls and not waiting.future.done()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
def test_native_changes_button_uses_selected_file_identity_and_keeps_draft(wx_session_app):
    from quill.core.ai.conversation_model import EventKind, ModelEvent
    from quill.ui.agent_changes_panel import AgentChangesPanel

    window, ui, calls = _owner()
    first = _waiting(window, ui)
    second = _waiting(window, ui)
    model = window._model
    frame = wx.Frame(None, title="Review selected changes")
    parent = wx.Panel(frame)
    layout = wx.BoxSizer(wx.VERTICAL)
    parent.SetSizer(layout)
    composer = wx.TextCtrl(parent, value="Unsent draft")
    panel = AgentChangesPanel(parent, model, composer=lambda: composer, announce=lambda _: None)
    panel.install_pending_review(ui.review_selected)
    layout.Add(panel, 1, wx.EXPAND)
    layout.Add(composer, 0, wx.EXPAND)
    frame.SetSize((800, 700))
    frame.Show()
    try:
        panel.on_model_event(ModelEvent(EventKind.APPENDED, tuple(r.id for r in model.records)))
        assert panel._file_rows.select(second.model_change_ids[0])
        panel._refresh_hunks()
        wx.Yield()
        button = panel._review_button
        assert button is not None and button.GetHelpText()
        event = wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId())
        event.SetEventObject(button)
        button.GetEventHandler().ProcessEvent(event)
        assert len(calls) == 1 and calls[0] is second.item
        assert panel._file_rows.selected() == second.model_change_ids[0]
        assert composer.GetValue() == "Unsent draft"
        assert not first.future.done() and not second.future.done()
    finally:
        frame.Destroy()
        wx.Yield()
