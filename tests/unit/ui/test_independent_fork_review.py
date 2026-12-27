"""Actual model, owner lease, native registry and named transport; no live provider."""

import os
import sys
from threading import Event
from types import SimpleNamespace

import pytest

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.connection_choice import ConnectionFacts
from quill.core.ai.fork_comparison import ForkLineage
from quill.core.ai.fork_text_draft import (
    ForkTextService,
    new_fork_conversation,
    ready_fork_connections,
)
from quill.ui import agent_fork_draft_frame, independent_fork_review
from quill.ui.agent_views_host import register_live_agent_view, unregister_live_agent_view
from tests.unit.ui.test_live_fork_comparison import Window, fixture

pytestmark = pytest.mark.usefixtures("preview_agent_features")


class FakeService:
    def __init__(self):
        self.calls = []
        self.ready = True

    def release_facts(self):
        pass

    def connection_facts(self):
        return ConnectionFacts(
            stored="own_key",
            own_key_ready=True,
            copilot_signed_in=self.ready,
            copilot_available=True,
        )

    def can_do(self, feature, connection):
        return feature == "text"

    def route_names(self, connection):
        return ("Own", "Provider") if connection == "own_key" else ("Copilot", "GitHub")

    def connection_model(self, connection):
        return "configured"

    def converse(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return Event()

    def cancel(self, request):
        request.set()


class View:
    _closed = False

    def __init__(self, window, model):
        self.window = window
        self.model = model


class FakeFrame(Window):
    def __init__(self, parent, service, choice, lease, instruction):
        super().__init__(parent)
        self._conversation = conversation = new_fork_conversation(choice)
        self._comparison_model = model = conversation.model
        self._fork_source = lease
        self._lineage = ForkLineage.bind_fresh(lease.reviewed, model)
        self._relay_choice = choice
        self._relay_route = service
        self._relay_consent = lambda: True
        self._service = self._fork_service = ForkTextService(service, choice, self._relay_consent)
        conversation.add("user", instruction)
        conversation.add("assistant", f"Reply from {choice.name}")
        model.finish("completed")
        self.message_box = SimpleNamespace(GetValue=lambda: "")
        self._views = View(self, model)
        register_live_agent_view(self._views)


@pytest.mark.parametrize(
    "change",
    ["none", "cancel", "closed", "foreign", "presenting", "source", "route", "draft", "duplicate"],
)
def test_actual_registry_and_source_rechecked_when_choose_returns(monkeypatch, change):
    owner, parent, editor, project, source, lease, old, model, lineage = fixture()
    service = FakeService()
    monkeypatch.setattr(agent_fork_draft_frame, "ForkDraftFrame", FakeFrame)
    monkeypatch.setattr("quill.ui.external_change_timer.modal_window_open", lambda _window: False)
    choices = ready_fork_connections(service)
    assert len(choices) == 2
    first, second = [
        FakeFrame(parent, service, choice, lease, model.turns[0].instruction) for choice in choices
    ]
    opened, notices = [], []

    def choose(window, labels):
        assert window is first and len(labels) == 1 and "Copilot" in labels[0]
        if change == "cancel":
            return None
        if change == "closed":
            second.deleted = True
        elif change == "foreign":
            second.parent = object()
        elif change == "presenting":
            second._presentation_policy = Presenting(enabled=True)
        elif change == "source":
            source._model.start_turn("Later edit")
            source._model.finish("completed")
        elif change == "route":
            service.ready = False
        elif change == "draft":
            second.message_box = SimpleNamespace(GetValue=lambda: "Unsent")
        elif change == "duplicate":
            second._relay_choice = first._relay_choice
        return 0

    try:
        independent_fork_review.compare_live_forks(
            first, announce=notices.append, choose=choose, show=opened.append
        )
        if change == "none":
            assert len(opened) == 1 and not notices
            assert "Reply from Own" in opened[0] and "Reply from Copilot" in opened[0]
        else:
            assert not opened
            assert bool(notices) == (change != "cancel")
        assert not service.calls
    finally:
        unregister_live_agent_view(first._views)
        unregister_live_agent_view(second._views)
        owner.close()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
def test_native_two_explicit_sends_then_actual_compare_button(wx_session_app, monkeypatch):
    import wx

    from quill.ui import ai_conversation_tools, dialog_contract
    from quill.ui.agent_fork_draft_frame import ForkDraftFrame

    owner, old_parent, editor, project, source, lease, old, model, lineage = fixture()
    # Bind the actual existing owner to a real native parent; the original source
    # lease must be freshly captured for that exact parent.
    from quill.ui.live_fork_comparison import LiveForkSource

    parent = wx.Frame(None)
    parent._quill_agent_runtime_owner = owner
    editor._ai_parent = lambda: parent
    source.parent = parent
    lease = LiveForkSource.capture(
        source, editor, parent, project=project, origin=None, reviewed=lease.reviewed
    )
    assert lease is not None
    service = FakeService()
    frames = []
    opened = []
    monkeypatch.setattr(
        ai_conversation_tools,
        "read_message_as_text",
        lambda _parent, message: opened.append(message.text),
    )

    def select(dialog, label):
        assert label == independent_fork_review.TITLE
        dialog.SetSelection(0)
        return wx.ID_OK

    monkeypatch.setattr(dialog_contract, "show_modal_dialog", select)
    try:
        for choice in ready_fork_connections(service):
            frame = ForkDraftFrame(
                parent,
                service,
                choice,
                model.turns[0].instruction,
                consent=lambda: True,
                announce=lambda _text: None,
                source=lease,
            )
            frames.append(frame)
            frame.Show()
            wx.Yield()
            assert len(service.calls) == len(frames) - 1
            frame._send()
            service.calls[-1][1]["on_done"](f"Actual {choice.name} reply", None, 0)
        button = next(
            child
            for child in frames[0].message_box.GetParent().GetChildren()
            if isinstance(child, wx.Button)
            and child.GetLabelText() == "Compare Two Independent Fork Replies..."
        )
        assert button.GetLabel() == "Compare T&wo Independent Fork Replies..."
        button.ProcessWindowEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId()))
        assert len(service.calls) == 2
        assert all(call[0][1:] == (None, []) for call in service.calls)
        assert {call[1]["connection"] for call in service.calls} == {"own_key", "copilot"}
        assert (
            len(opened) == 1
            and "Actual Own reply" in opened[0]
            and "Actual Copilot reply" in opened[0]
        )
    finally:
        for frame in frames:
            frame.Close()
        owner.close()
        parent.Destroy()
        wx.Yield()
