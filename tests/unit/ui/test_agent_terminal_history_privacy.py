"""Real owner-bound native Terminal history entry paths with no provider."""

from __future__ import annotations

import os
import sys

import pytest
import wx

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.agent_terminal_commands import PromptHistory
from quill.core.ai.conversation_model import EventKind, ModelEvent
from quill.ui import dialog_contract
from quill.ui.agent_terminal_panel import AgentTerminalPanel
from quill.ui.agent_views_host import unregister_live_agent_view
from tests.unit.ui.test_agent_direct_publication_privacy import Composer, transition
from tests.unit.ui.test_bound_read_review_scope import Box, _native


class NativeWindow(Box):
    def __init__(self, identity, **fields):
        super().__init__(**fields)
        self._id = identity
        self.handlers = []
        self.dead = False

    def GetId(self):
        return self._id

    def IsBeingDeleted(self):
        return self.dead

    def Bind(self, _event, handler):
        self.handlers.append(handler)

    def Unbind(self, _event, *, handler):
        self.handlers.remove(handler)


class FakeTimer:
    def Stop(self):
        pass


class FakeList:
    def __init__(self, rows):
        self.rows = list(rows)

    def GetChildren(self):
        return []

    def Clear(self):
        self.rows.clear()


class FakeDialog(NativeWindow):
    def __init__(self, identity, *, rows=()):
        super().__init__(identity)
        self.value = "first"
        self.listbox = FakeList(rows)
        self.modal = False
        self.result = wx.ID_OK
        self.hidden = False

    def GetChildren(self):
        return [self.listbox]

    def SetHelpText(self, _text):
        pass

    def GetValue(self):
        return self.value

    def SetValue(self, text):
        self.value = text

    def GetSelection(self):
        return 0

    def IsModal(self):
        return self.modal

    def EndModal(self, result):
        self.result = result
        self.modal = False

    def Hide(self):
        self.hidden = True

    def Destroy(self):
        self.dead = True


def event(key, *, control=False):
    return Box(
        GetKeyCode=lambda: key,
        AltDown=lambda: False,
        ShiftDown=lambda: False,
        ControlDown=lambda: control,
    )


@pytest.fixture(params=["quill", "lite"])
def opened(request, monkeypatch):
    window, view, _owner, service = _native(request.param, NativeWindow(10), frame=NativeWindow(11))
    model = view.model
    model.start_turn("first private instruction")
    model.start_turn("second private instruction")
    composer = Composer("unsent draft")
    composer.SetInsertionPoint(3)
    history = PromptHistory()
    history.remember("first private instruction")
    history.remember("second private instruction")
    notices, dialogs = [], []
    panel = Box(
        GetParent=lambda: window,
        _model=model,
        _composer=lambda: composer,
        _history=history,
        _draft_selection=(0, 0),
        _announce=notices.append,
    )
    panel._search = lambda control: AgentTerminalPanel._search(panel, control)
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: composer)
    monkeypatch.setattr(wx, "CallLater", lambda *_args: FakeTimer())
    monkeypatch.setattr(wx, "ListBox", FakeList)
    monkeypatch.setattr(dialog_contract, "apply_modal_ids", lambda *_a, **_kw: None)

    def query(*_args):
        dialog = FakeDialog(20)
        dialogs.append(dialog)
        return dialog

    def choose(_p, _prompt, _title, rows):
        dialog = FakeDialog(21, rows=rows)
        dialogs.append(dialog)
        return dialog

    monkeypatch.setattr(wx, "TextEntryDialog", query)
    monkeypatch.setattr(wx, "SingleChoiceDialog", choose)
    try:
        yield Box(
            panel=panel,
            composer=composer,
            service=service,
            model=model,
            notices=notices,
            dialogs=dialogs,
        )
    finally:
        unregister_live_agent_view(view)


def test_ordinary_arrow_history_restores_draft_and_protected_arrows_do_not_recall(opened):
    panel, composer, service = opened.panel, opened.composer, opened.service
    service.set_presentation_protection(Presenting(True))
    assert not AgentTerminalPanel.handle_prompt_key(panel, event(wx.WXK_UP))
    assert not AgentTerminalPanel.handle_prompt_key(panel, event(wx.WXK_DOWN))
    assert AgentTerminalPanel.handle_prompt_key(panel, event(ord("R"), control=True))
    assert composer.GetValue() == "unsent draft" and composer.GetSelection() == (3, 3)
    assert not opened.dialogs and not panel._history.navigating
    service.set_presentation_protection(None)
    assert AgentTerminalPanel.handle_prompt_key(panel, event(wx.WXK_UP))
    assert composer.GetValue() == "second private instruction"
    assert panel._history.navigating
    assert AgentTerminalPanel.handle_prompt_key(panel, event(wx.WXK_DOWN))
    assert composer.GetValue() == "unsent draft" and composer.GetSelection() == (3, 3)
    assert not panel._history.navigating


def test_arrow_recall_never_replaces_draft_after_owner_epoch_change(opened, monkeypatch):
    panel, composer = opened.panel, opened.composer
    prior = panel._history.navigation_snapshot()
    original = PromptHistory.previous

    def previous(history, draft):
        text = original(history, draft)
        transition(opened.service)
        return text

    monkeypatch.setattr(PromptHistory, "previous", previous)
    assert AgentTerminalPanel.handle_prompt_key(panel, event(wx.WXK_UP))
    assert composer.GetValue() == "unsent draft" and composer.GetSelection() == (3, 3)
    assert panel._history.navigation_snapshot() == prior


@pytest.mark.parametrize("stage", ["query", "results"])
def test_actual_bound_query_and_choice_retire_raw_controls_on_owner_epoch(
    opened, monkeypatch, stage
):
    def show(dialog, title):
        dialog.modal = True
        if (stage == "query" and title == "Search instructions") or (
            stage == "results" and title == "Instruction history"
        ):
            transition(opened.service)
            assert dialog.result == wx.ID_CANCEL
            assert not dialog.modal and not dialog.value and not dialog.listbox.rows
        dialog.modal = False
        return dialog.result

    monkeypatch.setattr(dialog_contract, "show_modal_dialog", show)
    AgentTerminalPanel.handle_prompt_key(opened.panel, event(ord("R"), control=True))
    assert len(opened.dialogs) == (1 if stage == "query" else 2)
    assert opened.composer.GetValue() == "unsent draft"
    assert opened.composer.GetSelection() == (3, 3)
    assert not opened.panel._history.navigating
    assert not opened.service._presentation_transitions._listeners


@pytest.mark.parametrize("mutation", ["draft", "model", "none"])
def test_history_search_keeps_current_draft_or_recalls_exact_chosen_result(
    opened, monkeypatch, mutation
):
    def show(_dialog, title):
        if title == "Instruction history":
            if mutation == "draft":
                opened.composer.ChangeValue("Newer draft")
            elif mutation == "model":
                opened.model.start_turn("New instruction")
        return wx.ID_OK

    monkeypatch.setattr(dialog_contract, "show_modal_dialog", show)
    AgentTerminalPanel.handle_prompt_key(opened.panel, event(ord("R"), control=True))
    assert len(opened.dialogs) == 2
    assert (
        opened.composer.GetValue()
        == {
            "draft": "Newer draft",
            "model": "unsent draft",
            "none": "first private instruction",
        }[mutation]
    )
    if mutation == "model":
        assert opened.composer.GetSelection() == (3, 3)
    assert not opened.service._presentation_transitions._listeners


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx display"
)
def test_native_choice_dialog_retires_actual_history_rows(wx_session_app, monkeypatch):
    parent = wx.Frame(None)
    window, view, _owner, service = _native("lite", window=parent)
    composer = wx.TextCtrl(parent, value="unsent draft")
    panel = AgentTerminalPanel(
        parent,
        view.model,
        composer=lambda: composer,
        announce=lambda _: None,
        available=lambda: set(),
    )
    model = view.model
    row = model.start_turn("private instruction")
    panel.on_model_event(ModelEvent(EventKind.APPENDED, (row.id,)))
    composer.SetSelection(1, 4)
    retired = []

    def show(dialog, title):
        if title == "Search instructions":
            dialog.SetValue("private")
            return wx.ID_OK

        # Use the actual public wxPython child controls, as the production
        # retirement traversal does. wxWidgets' internal wxID_LISTBOX is not
        # exported as wx.ID_LISTBOX in the Windows Python binding.
        children = list(dialog.GetChildren())
        lists = []
        while children:
            child = children.pop()
            children.extend(child.GetChildren())
            if isinstance(child, wx.ListBox):
                lists.append(child)
        assert len(lists) == 1
        choices = lists[0]
        assert choices.GetCount() == 1
        assert choices.GetString(0) == "private instruction"

        def enter_exit():
            transition(service)
            # wxMSW keeps its modal-loop object until ShowModal unwinds,
            # even after EndModal synchronously hides the dialog. Verify
            # immediate invisibility, erased native rows and cancellation.
            retired.append(
                not dialog.IsShown()
                and choices.GetCount() == 0
                and dialog.GetReturnCode() == wx.ID_CANCEL
            )

        wx.CallAfter(enter_exit)
        result = dialog.ShowModal()
        # Verify actual modal-loop termination separately, not inside its
        # still-running callback. No selected instruction may be recalled.
        assert result == wx.ID_CANCEL
        assert not dialog.IsModal()
        return result

    monkeypatch.setattr(dialog_contract, "show_modal_dialog", show)
    try:
        panel._search(composer)
        assert retired == [True]
        assert composer.GetValue() == "unsent draft"
        assert composer.GetSelection() == (1, 4)
        assert not service._presentation_transitions._listeners
    finally:
        unregister_live_agent_view(view)
        parent.Destroy()
