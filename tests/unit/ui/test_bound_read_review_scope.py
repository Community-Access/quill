"""Real owner epochs and native read-review lifetime; no provider or device."""

import os
import sys
import time

import pytest

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.chat_navigation import ChatMessage
from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.core.announce.service import AnnouncementService
from quill.ui.agent_views_host import (
    register_live_agent_view,
    unregister_live_agent_view,
)
from quill.ui.conversation_read_privacy import (
    ReadReviewScope,
    owner_protected,
    register_legacy_read_owner,
)


class Box:
    def __init__(self, **fields):
        self.__dict__.update(fields)


def _native(app, window=None, frame=None):
    service = AnnouncementService()
    model = ConversationModel()
    owner = Box(settings=object())
    if window is None:
        window = Box()
    if app == "quill":
        owner._frame = Box(frame=frame or Box(), _announcement_service=service)
    hooks = Box(owner=owner, settings=owner.settings, announcements=service, app=app)
    view = Box(window=window, model=model, _voice=Box(hooks=hooks, closed=False))
    window._views, window._model = view, model
    register_live_agent_view(view)
    return window, view, owner, service


@pytest.mark.parametrize("app", ["quill", "lite"])
def test_actual_registered_scope_tracks_owner_epoch_not_normal_append(app):
    window, view, owner, service = _native(app)
    outer = ReadReviewScope(window)
    inner = ReadReviewScope(Box(GetParent=lambda: window))
    foreign = AnnouncementService()
    retired = []
    try:
        outer.bind(lambda: retired.append("outer"))
        inner.bind(lambda: retired.append("inner"))
        assert outer.valid and inner.valid and not owner_protected(window)
        view.model.append(RecordKind.ANSWER, "Ordinary new text")
        foreign.set_presentation_protection(Presenting(True))
        assert outer.valid and inner.valid and not retired
        service.set_presentation_protection(Presenting(True))
        service.set_presentation_protection(None)
        assert retired == ["outer", "inner"]
        assert not outer.valid and not inner.valid
        assert ReadReviewScope(window).valid
        assert not service._presentation_transitions._listeners
    finally:
        outer.close()
        inner.close()
        unregister_live_agent_view(view)


@pytest.mark.parametrize("app", ["quill", "lite"])
@pytest.mark.parametrize("change", ["model", "owner", "settings", "binding", "destroyed"])
def test_bound_scope_cannot_replay_after_replacement(app, change):
    window, view, owner, service = _native(app)
    retired = []
    scope = ReadReviewScope(window)
    try:
        scope.bind(lambda: retired.append(True))
        assert scope.valid
        if change == "model":
            window._model = ConversationModel()
        elif change == "owner":
            view._voice.hooks.owner = Box(settings=owner.settings)
        elif change == "settings":
            owner.settings = object()
        elif change == "binding":
            view._voice = object()
        else:
            view._closed = True
        assert not scope.check()
        assert retired == [True] and not scope.valid
        assert not service._presentation_transitions._listeners
    finally:
        scope.close()
        unregister_live_agent_view(view)


def _legacy(dialog=None, frame=None):
    service = AnnouncementService()
    owner = Box(frame=frame or Box(), settings=object(), _announcement_service=service)
    owner._announce_service = lambda: service
    chat = Box(dialog=dialog or Box(), _presentation_owner=owner, _model=ConversationModel())
    owner._ask_quill_dialog = chat
    register_legacy_read_owner(chat.dialog, chat)
    return chat, owner, service


def test_legacy_nested_dialog_has_exact_explicit_controller():
    chat, owner, service = _legacy()
    scope = ReadReviewScope(Box(GetParent=lambda: chat.dialog))
    retired = []
    scope.bind(lambda: retired.append(True))
    assert scope.valid
    chat._model.append(RecordKind.ANSWER, "New answer")
    assert scope.valid
    owner._ask_quill_dialog = object()
    assert not scope.check() and retired == [True]
    assert not service._presentation_transitions._listeners
    assert owner_protected(chat.dialog)


def test_ordinary_standalone_scope_and_foreign_ancestor_service_are_unchanged():
    standalone = Box(_views=Box(_voice=None))
    scope = ReadReviewScope(standalone)
    assert scope.valid and not scope.protected
    scope.close()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native review requires wx display",
)
def test_actual_text_modal_preserves_append_position_then_retires_on_owner_epoch(
    wx_session_app,
    monkeypatch,
):
    import wx

    from quill.ui import ai_conversation_tools as tools

    window, view, _, service = _native("lite", wx.Frame(None))
    message = ChatMessage(1, 1, "AI", "Private review text")
    try:

        def normal(dialog, _title):
            dialog.text.SetSelection(1, 5)
            view.model.append(RecordKind.ANSWER, "New response while reading")
            wx_session_app.Yield()
            assert dialog.text.GetValue() == message.text
            assert dialog.text.GetSelection() == (1, 5)

        monkeypatch.setattr(tools, "show_modal_dialog", normal)
        assert tools.read_message_as_text(window, message)

        def retired(dialog, _title):
            service.set_presentation_protection(Presenting(True))
            service.set_presentation_protection(None)
            assert dialog.text.GetValue() == ""
            assert dialog.label.GetLabel() == "Message hidden"

        monkeypatch.setattr(tools, "show_modal_dialog", retired)
        assert not tools.read_message_as_text(window, message)
        assert not service._presentation_transitions._listeners
    finally:
        unregister_live_agent_view(view)
        window.Destroy()
        wx_session_app.Yield()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native review requires wx display",
)
def test_actual_native_owner_poll_and_child_destroy(wx_session_app):
    import wx

    window, view, _, service = _native("lite", wx.Frame(None))
    dialog = wx.Dialog(window)
    child = wx.Panel(window)
    text = wx.TextCtrl(dialog, value="Old raw text")
    scope = ReadReviewScope(window)
    retired = []

    def retire():
        text.ChangeValue("")
        retired.append(True)

    # Unit tests do not enter MainLoop. As in the actual voice-preview and
    # Cast lifecycle tests, wx.Timer/CallLater need an active GUI event loop
    # for Yield to dispatch their native callbacks (especially on wxMSW).
    previous_loop = wx.EventLoop.GetActive()
    loop = wx.GUIEventLoop()
    wx.EventLoop.SetActive(loop)
    try:
        window.Show()
        dialog.Show()
        scope.bind_native(dialog, retire)
        child.Destroy()
        wx_session_app.Yield()
        assert scope.valid and not retired
        window._model = ConversationModel()
        deadline = time.monotonic() + 5
        while not retired and time.monotonic() < deadline:
            wx_session_app.Yield(True)
            time.sleep(0.01)
        assert retired == [True] and text.GetValue() == ""
        assert not scope.valid and not service._presentation_transitions._listeners
    finally:
        try:
            scope.close()
            unregister_live_agent_view(view)
            dialog.Destroy()
            window.Destroy()
            wx_session_app.Yield(True)
        finally:
            wx.EventLoop.SetActive(previous_loop)


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native review requires wx display",
)
def test_actual_legacy_review_retires_all_native_panels_and_dispatch(wx_session_app, monkeypatch):
    import wx

    from quill.ui import agent_legacy_review as legacy

    frame = wx.Frame(None)
    parent = wx.Dialog(frame)
    chat, _, service = _legacy(parent, frame)
    chat._model.start_turn("Private question")
    chat._model.append(RecordKind.ANSWER, "Private answer")
    try:

        def inspect(dialog, _title):
            assert len(chat._model._subscribers) == 1
            panels = [c for c in dialog.GetChildren() if isinstance(c, legacy.AgentAnswerListPanel)]
            assert panels
            service.set_presentation_protection(Presenting(True))
            service.set_presentation_protection(None)
            assert not chat._model._subscribers
            assert not any(panel and panel.IsShown() for panel in panels)
            chat._model.append(RecordKind.ANSWER, "Late raw answer")
            assert not chat._model._subscribers

        monkeypatch.setattr(legacy, "show_modal_dialog", inspect)
        legacy.show_legacy_answer_review(parent, chat._model, lambda _text: None)
        assert not service._presentation_transitions._listeners
    finally:
        parent.Destroy()
        frame.Destroy()
        wx_session_app.Yield()


def test_bound_native_lifetime_retires_exact_owner_event_and_stops_poll(monkeypatch):
    import wx

    class Window(Box):
        def __init__(self, identity):
            super().__init__()
            self.identity = identity
            self.handlers = []

        def GetId(self):
            return self.identity

        def Bind(self, _event, handler):
            self.handlers.append(handler)

        def Unbind(self, _event, *, handler):
            self.handlers.remove(handler)

    class Timer:
        def __init__(self, callback):
            self.callback = callback
            self.stopped = False

        def Stop(self):
            self.stopped = True

    window, view, _, service = _native("lite", Window(4))
    dialog = Window(5)
    timers, retired = [], []

    def later(_delay, callback):
        timers.append(Timer(callback))
        return timers[-1]

    monkeypatch.setattr(wx, "CallLater", later)
    scope = ReadReviewScope(window)
    try:
        scope.bind_native(dialog, lambda: retired.append(True))
        assert scope.valid and len(timers) == 1

        def event(identity):
            return Box(GetId=lambda: identity, Skip=lambda: None)

        window.handlers[0](event(6))
        assert not retired
        window.handlers[0](event(4))
        assert retired == [True] and not scope.valid
        assert not service._presentation_transitions._listeners
        assert timers[0].stopped and not window.handlers and not dialog.handlers
        timers[0].callback()
        assert len(timers) == 1
    finally:
        scope.close()
        unregister_live_agent_view(view)


@pytest.mark.parametrize("completed", [True, False])
def test_actual_additional_native_look_text_routes_restore_only_normal_return(
    monkeypatch, completed
):
    import wx

    from quill.ui import (
        agent_changes_panel,
        agent_document_panel,
        agent_guided_panel,
        agent_outline_panel,
        agent_terminal_panel,
        agent_workbench_panel,
        native_agent_views,
    )
    from quill.ui.agent_views_host import ViewPosition

    model = ConversationModel()
    record = model.append(RecordKind.ANSWER, "Answer", speaker="AI", classic_text="Answer")
    restored = []
    focus = Box(
        IsShownOnScreen=lambda: True,
        SetFocus=lambda: restored.append("focus"),
        GetSelection=lambda: (1, 2),
        SetSelection=lambda *_: restored.append("selection"),
        GetValue=lambda: "Answer",
    )
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: focus)

    def review(_parent, _message):
        return completed

    cases = [
        (
            agent_outline_panel,
            agent_outline_panel.AgentOutlinePanel.accessible_view,
            Box(
                _projection=Box(rows=[Box(id="row", record_id=record.id)]),
                _selected=lambda: "row",
                _model=model,
                tree=focus,
                select_message=lambda _id: restored.append("row"),
            ),
            (),
        ),
        (
            agent_changes_panel,
            agent_changes_panel.AgentChangesPanel._read,
            Box(_model=model),
            ("Change", "Details", focus),
        ),
        (
            agent_terminal_panel,
            agent_terminal_panel.AgentTerminalPanel.accessible_view,
            Box(
                _model=model,
                output=focus,
                capture=lambda _: ViewPosition(record.id, "messages"),
            ),
            (),
        ),
        (
            agent_workbench_panel,
            agent_workbench_panel.AgentWorkbenchPanel.accessible_view,
            Box(
                _model=model,
                changes=object(),
                problems=focus,
                _problem_list=Box(selected=lambda: "row"),
                _problem_rows=[Box(id="row", label="Problem")],
            ),
            (),
        ),
        (
            agent_document_panel,
            agent_document_panel.AgentDocumentPanel.accessible_view,
            Box(
                _model=model,
                text=focus,
                focus_messages=lambda: restored.append("focus"),
                _show_view=lambda **_: None,
            ),
            (),
        ),
        (
            agent_guided_panel,
            agent_guided_panel.AgentGuidedPanel.accessible_view,
            Box(_model=model, answer=focus, _shown=Box(record_id=record.id)),
            (),
        ),
        (
            native_agent_views,
            native_agent_views.NativeAgentViews.accessible_view,
            Box(
                active_panel=None,
                model=model,
                classic=object(),
                window=Box(IsDescendant=lambda _: True),
            ),
            (),
        ),
    ]
    monkeypatch.setattr(
        native_agent_views,
        "classic_capture",
        lambda *_args, **_kwargs: ViewPosition(record.id, "messages"),
    )
    document = cases[4][2]
    document._show_view = lambda **kw: agent_document_panel.AgentDocumentPanel._show_view(
        document, **kw
    )
    for module, method, instance, args in cases:
        restored.clear()
        monkeypatch.setattr(module, "read_message_as_text", review)
        method(instance, *args)
        assert bool(restored) is completed, module.__name__


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="nested native review requires wx display",
)
def test_actual_nested_message_list_and_text_clear_on_exact_owner_epoch(
    wx_session_app, monkeypatch
):
    import wx

    from quill.ui import ai_conversation_tools as tools

    window, view, _, service = _native("lite", wx.Frame(None))
    cleared = []

    def inspect(dialog, _title):
        if isinstance(dialog, tools.MessageListDialog):
            assert dialog.list.GetCount() == 2
            dialog.read_current()
            assert not dialog._messages and dialog.list.GetCount() == 0
            assert cleared == [True]
        else:
            assert "private" in dialog.text.GetValue()
            service.set_presentation_protection(Presenting(True))
            service.set_presentation_protection(None)
            assert dialog.text.GetValue() == ""
            cleared.append(True)

    try:
        monkeypatch.setattr(tools, "show_modal_dialog", inspect)
        assert (
            tools.show_message_list(
                window, [("You", "first"), ("AI", "private")], lambda _: None, start=1
            )
            == 1
        )
        assert not service._presentation_transitions._listeners
    finally:
        unregister_live_agent_view(view)
        window.Destroy()
        wx_session_app.Yield()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native review requires wx display",
)
def test_actual_bound_owner_destroy_unsubscribes_modal(wx_session_app):
    import wx

    window, view, _, service = _native("lite", wx.Frame(None))
    dialog = wx.Dialog(window)
    scope = ReadReviewScope(window)
    try:
        scope.bind_native(dialog, lambda: dialog.Hide() if dialog else None)
        assert scope.valid and len(service._presentation_transitions._listeners) == 1
        window.Destroy()
        assert not scope.valid  # pending native destruction is already stale
        deadline = time.monotonic() + 5
        while service._presentation_transitions._listeners and time.monotonic() < deadline:
            wx_session_app.Yield(True)
            time.sleep(0.01)
        assert not service._presentation_transitions._listeners
    finally:
        scope.close()
        unregister_live_agent_view(view)
        if dialog:
            dialog.Destroy()
        if window:
            window.Destroy()
        wx_session_app.Yield()
