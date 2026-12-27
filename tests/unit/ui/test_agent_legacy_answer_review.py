"""Legacy Ask retains its own native or embedded composer during review."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest
import wx

from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.ui.assistant_conversation_tools import AssistantConversationToolsMixin


@pytest.mark.parametrize("webview", [None, object()])
def test_legacy_review_routes_exact_model_without_touching_composer(monkeypatch, webview):
    from quill.ui import agent_legacy_review

    model = ConversationModel()
    dialog = object()

    def announce(_message):
        pass

    host = SimpleNamespace(
        _model=model,
        dialog=dialog,
        _announce=announce,
        _webview=webview,
        input=object(),
    )
    captured = []
    monkeypatch.setattr(
        agent_legacy_review, "show_legacy_answer_review", lambda *args: captured.append(args)
    )
    AssistantConversationToolsMixin._on_answer_list_review(host)
    assert captured == [(dialog, model, announce)]
    assert host._webview is webview


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx needs display"
)
def test_actual_review_panel_is_read_only_and_preserves_original_draft(wx_session_app, monkeypatch):
    from quill.ui import agent_legacy_review

    parent = wx.Frame(None)
    original = wx.TextCtrl(parent, value="Unsent draft")
    model = ConversationModel()
    first = model.start_turn("Question")
    model.append(RecordKind.ANSWER, "Answer")
    parent.Show()
    original.SetFocus()
    wx.Yield()
    original.SetSelection(2, 5)
    assert original.GetSelection() == (2, 5)

    def inspect(dialog, _title):
        panel = next(
            item
            for item in dialog.GetChildren()
            if isinstance(item, agent_legacy_review.AgentAnswerListPanel)
        )
        assert not panel.sessions.IsShown()
        assert not panel.review.IsEditable()
        assert panel.select_message(first.id)
        assert panel.review.GetValue() == "Question"
        model.append(RecordKind.ANSWER, "Late answer")
        assert panel.review.GetValue() == "Question"
        panel.quote_message()
        # Exercise MSW focus restoration even when the native edit control
        # selects all as focus returns.
        original.SelectAll()
        return wx.ID_CANCEL

    monkeypatch.setattr(agent_legacy_review, "show_modal_dialog", inspect)
    try:
        agent_legacy_review.show_legacy_answer_review(parent, model, lambda _message: None)
        assert original.GetValue() == "Unsent draft"
        assert original.GetSelection() == (2, 5)
    finally:
        parent.Destroy()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx needs display"
)
def test_legacy_review_switches_native_readers_without_touching_ask(wx_session_app, monkeypatch):
    from quill.ui import agent_legacy_review

    parent = wx.Frame(None)
    original = wx.TextCtrl(parent, value="Unsent original draft")
    model = ConversationModel()
    first = model.start_turn("Unique original question")
    model.append(RecordKind.ANSWER, "Original answer")
    parent.Show()
    original.SetFocus()
    wx.Yield()
    original.SetSelection(2, 8)
    notices = []
    before_subscribers = len(model._subscribers)

    def inspect(dialog, _title):
        dialog.Show()
        wx.Yield()
        chooser = next(item for item in dialog.GetChildren() if isinstance(item, wx.Choice))
        apply = next(
            item
            for item in dialog.GetChildren()
            if isinstance(item, wx.Button) and item.GetLabelText() == "Apply Look"
        )
        assert tuple(chooser.GetStrings()) == (
            "Answer List",
            "Outline",
            "Document",
            "Braille-first",
        )

        def reader(kind):
            return next(item for item in dialog.GetChildren() if isinstance(item, kind))

        def switch(index, old):
            chooser.SetFocus()
            chooser.SetSelection(index)
            # Merely choosing a row must not change the active view.
            assert old.IsShown()
            assert len(model._subscribers) == before_subscribers + 1
            apply.SetFocus()
            event = wx.CommandEvent(wx.wxEVT_BUTTON, apply.GetId())
            apply.GetEventHandler().ProcessEvent(event)
            wx.Yield()
            assert len(model._subscribers) == before_subscribers + 1

        answer = reader(agent_legacy_review.AgentAnswerListPanel)
        answer.select_message(first.id)
        answer.focus_review()
        wx.Yield()
        answer.review.SetSelection(2, 8)
        saved = answer.review.GetSelection()
        switch(1, answer)
        outline = reader(agent_legacy_review.AgentOutlinePanel)
        assert outline.IsShown() and not answer.IsShown()
        assert outline.tree.GetItemData(outline.tree.GetSelection()) == first.id
        model.append(RecordKind.ANSWER, "New background answer")
        assert outline.tree.GetItemData(outline.tree.GetSelection()) == first.id
        switch(2, outline)
        document = reader(agent_legacy_review.AgentDocumentPanel)
        assert document.IsShown() and not outline.IsShown()
        assert not document.text.IsEditable()
        assert document.capture(document.text).record_id == first.id
        assert "New background answer" in document.text.GetValue()
        switch(3, document)
        braille = reader(agent_legacy_review.AgentBraillePanel)
        assert braille.IsShown() and not document.IsShown()
        assert braille.capture(braille.rows).record_id == first.id
        switch(0, braille)
        assert answer.IsShown() and not braille.IsShown()
        assert answer.capture(answer.review).record_id == first.id
        assert answer.review.GetSelection() == saved
        answer.quote_message()
        assert original.GetValue() == "Unsent original draft"
        assert "Close this read-only review" in notices[-1]
        original.SelectAll()
        return wx.ID_CANCEL

    monkeypatch.setattr(agent_legacy_review, "show_modal_dialog", inspect)
    try:
        agent_legacy_review.show_legacy_answer_review(parent, model, notices.append)
        assert original.GetValue() == "Unsent original draft"
        assert original.GetSelection() == (2, 8)
        assert len(model._subscribers) == before_subscribers
    finally:
        parent.Destroy()
        wx.Yield()


def test_legacy_look_selection_replays_only_one_owned_model_and_restores_exact_position(
    monkeypatch,
):
    from quill.ui.agent_legacy_review import LegacyReviewViews
    from quill.ui.agent_views_host import ViewPosition

    model = ConversationModel()
    first = model.start_turn("Question")
    model.append(RecordKind.ANSWER, "Answer")
    notices = []
    visibility = []
    dialog = SimpleNamespace(SetTitle=lambda _title: None, Layout=lambda: None)
    sizer = SimpleNamespace(Show=lambda panel, shown: visibility.append((panel, shown)))
    views = LegacyReviewViews(dialog, model, sizer, object(), notices.append)

    class Reader:
        def __init__(self, look):
            self.look = look
            self.events = []
            self.positions = []
            self.position = ViewPosition(first.id, "messages")

        def on_model_event(self, event):
            self.events.append(event)

        def capture(self, _focus):
            return self.position

        def restore(self, position):
            self.position = position
            self.positions.append(position)

        def focus_messages(self):
            self.positions.append(self.position)

    def make(look):
        panel = Reader(look)
        views.panels[look] = panel
        views._last_focus[look] = object()
        return panel

    monkeypatch.setattr(views, "_make_panel", make)
    try:
        views.use("Answer List")
        answer = views.active
        assert len(model._subscribers) == 1
        answer.position = ViewPosition(first.id, "review", 4, (1, 4))
        count = len(answer.events)
        views.use("not a real look")
        assert views.active is answer and len(answer.events) == count
        views.use("Outline")
        outline = views.active
        assert outline.positions == [ViewPosition(first.id, "messages")]
        assert len(model._subscribers) == 1
        later = model.append(RecordKind.ANSWER, "Background answer")
        assert outline.events[-1].record_ids == (later.id,)
        assert len(answer.events) == count
        views.use("Document")
        document = views.active
        assert document.positions == [ViewPosition(first.id, "messages")]
        views.use("Braille-first")
        assert views.active.positions == [ViewPosition(first.id, "messages")]
        # Restore after native focus using a fake control with real range semantics.
        # The Answer List position includes the original character selection.
        answer.review = SimpleNamespace(
            GetLastPosition=lambda: 8,
            GetRange=lambda start, end: "Question"[start:end],
            SetSelection=lambda start, end: answer.positions.append((start, end)),
        )
        views.use("Answer List")
        assert views.active is answer
        assert answer.position == ViewPosition(first.id, "review", 4, (1, 4))
        assert answer.positions[-1] == (1, 4)
        assert len(model._subscribers) == 1
        assert visibility[-1] == (answer, True)
    finally:
        views.close()
    assert not model._subscribers
    views.use("Answer List")  # retired review cannot reattach after closing
    assert not model._subscribers


def test_generic_agent_help_keeps_control_specific_accessible_view_wording(monkeypatch):
    from quill.ui.native_agent_views import NativeAgentViews

    messages = []
    focus = SimpleNamespace(GetHelpText=lambda: "Alt F2 reads the selected session status.")
    fake = SimpleNamespace(
        window=SimpleNamespace(IsDescendant=lambda control: control is focus),
        _look_key=True,
        _announce=messages.append,
    )
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: focus)
    NativeAgentViews.accessibility_help(fake)
    assert "selected session status" in messages[-1]
    assert "Alt F2 opens Accessible View for the current reading area." in messages[-1]
    assert "selected message as text" not in messages[-1]


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native wx needs display",
)
def test_actual_legacy_ask_destruction_retires_raw_reader(wx_session_app, monkeypatch):
    from quill.ui.assistant_panel import AskQuillChatDialog

    # Actual fallback dialog; no provider, profile, microphone or remote access.
    monkeypatch.setitem(sys.modules, "quill.ui.accessible_webview", None)
    monkeypatch.setattr(AskQuillChatDialog, "_prefill_setup_from_settings", lambda self: None)
    monkeypatch.setattr(AskQuillChatDialog, "_refresh_active_status", lambda self: None)
    monkeypatch.setattr(AskQuillChatDialog, "_hold_updates_back", lambda self: None)
    parent = wx.Frame(None)
    chat = AskQuillChatDialog(
        parent,
        SimpleNamespace(),
        get_document=lambda: "",
        get_selection=lambda: "",
        insert_text=lambda _text: None,
        replace_selection=lambda _text: None,
        run_command=lambda _name: None,
        tool_catalog=[],
        conversation=object(),
    )
    model = chat._model
    try:
        chat._append("You", "Before destruction")
        assert len(model._subscribers) == 1
        chat.dialog.Destroy()
        wx.Yield()
        assert chat._closed
        assert not model._subscribers
        model.append(RecordKind.ANSWER, "Late completion", classic_text="Late completion")
        # Availability worker may have posted before native destruction.
        chat._on_availability_checked(True, None)
        assert not model._subscribers
    finally:
        parent.Destroy()
        wx.Yield()
