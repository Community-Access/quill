"""Explicit review of the real selected record before creating a fresh draft."""

import os
import sys
from types import SimpleNamespace

import pytest

from quill.core.ai.agent_fork import prepare_fork
from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.connection_choice import ConnectionFacts
from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.core.ai.fork_text_draft import fork_draft_text, new_fork_conversation
from quill.ui.agent_fork_draft_owner import begin_fork_draft, bind_fork_draft

pytestmark = pytest.mark.usefixtures("preview_agent_features")


class FakeService:
    def __init__(self):
        self.calls = []
        self.model = "configured"

    def release_facts(self):
        pass

    def connection_facts(self):
        return ConnectionFacts(stored="own_key", own_key_ready=True)

    def can_do(self, feature, connection):
        return feature == "text" and connection == "own_key"

    def connection_model(self, connection):
        return self.model

    def route_names(self, connection):
        return "your own OpenAI key", "OpenAI"

    def converse(self, *args, **kwargs):
        from threading import Event

        self.calls.append((args, kwargs))
        return Event()

    def cancel(self, request):
        request.set()


class Window:
    _running = False
    _held = ""
    _runtime_key = "origin-task"

    def _plan_review_waiting(self):
        return False

    def IsBeingDeleted(self):
        return False


def owner():
    model = ConversationModel()
    model.start_turn("Original question")
    row = model.append(RecordKind.ANSWER, "Original answer")
    model.finish("completed")
    preview = prepare_fork(model, 1)
    window = Window()
    window._model = model
    window._runtime_owner = object()
    announcements = []
    window._hooks = SimpleNamespace(announce=announcements.append)
    return window, preview, row.id, announcements


def test_reviewed_context_only_opens_new_empty_draft_and_never_sends():
    window, preview, record, _ = owner()
    service = FakeService()
    source = (window._model.session, window._model.turns)
    opened = []

    def review(draft, choices, context):
        assert context == preview and draft == fork_draft_text(preview)
        assert not service.calls
        return choices[0]

    def open_draft(choice, draft, reviewed):
        assert reviewed is not None and reviewed.record_id == record
        opened.append((new_fork_conversation(choice), draft))

    assert begin_fork_draft(
        window,
        preview,
        record,
        lambda: True,
        scope=lambda: True,
        service=service,
        consent=lambda: True,
        review=review,
        open_draft=open_draft,
    )
    conversation, draft = opened[0]
    assert conversation.is_empty and not conversation.excerpts
    assert conversation.model.session.id != source[0].id
    assert "Original answer" in draft and "My new request:" in draft
    assert source == (window._model.session, window._model.turns)
    assert not service.calls


@pytest.mark.parametrize(
    "change", ["model", "selection", "scope", "permission", "presenting", "model_choice", "cancel"]
)
def test_cancel_and_stale_owner_model_selection_permission_or_provider_never_open(change):
    window, preview, record, _ = owner()
    service = FakeService()
    state = {"selected": True, "scope": True, "consent": True}
    opened = []

    def review(_draft, choices, _context):
        if change == "model":
            window._model.start_turn("Different later turn")
        elif change == "selection":
            state["selected"] = False
        elif change == "scope":
            state["scope"] = False
        elif change == "permission":
            state["consent"] = False
        elif change == "presenting":
            window._presentation_policy = Presenting(enabled=True)
        elif change == "model_choice":
            service.model = "different"
        elif change == "cancel":
            return None
        return choices[0]

    assert begin_fork_draft(
        window,
        preview,
        record,
        lambda: state["selected"],
        scope=lambda: state["scope"],
        service=service,
        consent=lambda: state["consent"],
        review=review,
        open_draft=lambda *_args: opened.append(True),
    )
    assert not opened and not service.calls


def test_actual_owner_binding_requires_exact_project_or_document_origin():
    window, preview, record, _ = owner()
    app = SimpleNamespace(ai_service=FakeService(), feature_enabled=lambda _name: True)
    project = object()
    actual = [project]
    parent = object()
    callbacks = []
    window._views = SimpleNamespace(answer=SimpleNamespace(set_fork_draft=callbacks.append))
    window._runner = SimpleNamespace(project=project)
    editor = SimpleNamespace(
        _ai_host=lambda: app,
        _ai_parent=lambda: parent,
        _ai_safe_mode=lambda: False,
        _ai_project=lambda: actual[0],
        _ai_project_window=lambda: window,
    )
    bind_fork_draft(window, editor)  # no actual document origin
    assert not callbacks
    bind_fork_draft(window, editor, project=project)
    assert len(callbacks) == 1
    actual[0] = object()
    assert callbacks[0](preview, record, lambda: True)  # refused before opening native review
    assert not app.ai_service.calls
    window._hooks.editor_origin = SimpleNamespace(
        valid=lambda: True, current=lambda: False, owner=lambda: editor
    )
    bind_fork_draft(window, editor)
    assert len(callbacks) == 2
    assert callbacks[1](preview, record, lambda: True)  # stale origin refused
    assert not app.ai_service.calls


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
def test_native_fork_creation_has_no_send_until_explicit_send(wx_session_app, monkeypatch):
    import wx

    from quill.core.ai.agent_voice_turns import automatic_voice_released
    from quill.core.ai.fork_text_draft import ready_fork_connections
    from quill.ui.agent_fork_draft_dialog import ForkDraftReviewDialog
    from quill.ui.agent_fork_draft_frame import ForkDraftFrame

    def forbidden_setup(*_args):
        pytest.fail("Explicit fork send must not dispatch a local setup action.")

    monkeypatch.setattr("quill.ui.cloud_transcription_setup.offer_setup_in_ask", forbidden_setup)
    assert not automatic_voice_released()
    _window, preview, _record, _announcements = owner()
    service = FakeService()
    choices = ready_fork_connections(service)
    draft = fork_draft_text(preview)
    parent = wx.Frame(None)
    dialog = ForkDraftReviewDialog(parent, draft, choices, preview)
    frame = None
    try:
        assert dialog.chosen() is None
        assert not dialog.FindWindow(wx.ID_OK).IsEnabled()
        assert not service.calls
        dialog.choice.SetSelection(0)
        dialog.choice.ProcessWindowEvent(
            wx.CommandEvent(wx.EVT_LISTBOX.typeId, dialog.choice.GetId())
        )
        assert dialog.chosen() == choices[0]
        assert dialog.FindWindow(wx.ID_OK).IsEnabled()
        frame = ForkDraftFrame(
            parent, service, choices[0], draft, consent=lambda: True, announce=lambda _: None
        )
        frame.Show()
        wx.Yield()
        assert frame.message_box.GetValue() == draft
        assert frame._conversation.is_empty and not frame._conversation.excerpts
        assert frame._store is None and frame._context is None and frame._tools is None
        assert not service.calls
        frame._send(continuous=True)
        assert not service.calls and frame.message_box.GetValue() == draft
        frame._send()
        assert len(service.calls) == 1
        args, kwargs = service.calls[0]
        assert args == (draft.strip(), None, [])
        assert kwargs["connection"] == "own_key" and kwargs["requires"] == ("text",)
    finally:
        dialog.Destroy()
        if frame is not None:
            frame.Close()
        parent.Destroy()
        wx.Yield()
