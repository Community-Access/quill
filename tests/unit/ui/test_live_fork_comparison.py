"""Same actual owner/source lease and local redacted comparison only."""

import os
import sys
from types import SimpleNamespace

import pytest

from quill.core.ai.agent_fork import prepare_fork
from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.conversation_model import ConversationModel, RecordKind, Session
from quill.core.ai.fork_comparison import ForkLineage, capture_reviewed_source
from quill.core.ai.fork_text_draft import ForkConnection, fork_draft_text, new_fork_conversation
from quill.ui.agent_runtime_owner import AgentRuntimeOwner
from quill.ui.live_fork_comparison import LiveForkSource, review_related_fork


class Object:
    pass


class Window:
    _running = False
    _held = ""
    _busy = False
    deleted = False

    def __init__(self, parent):
        self.parent = parent

    def GetParent(self):
        return self.parent

    def IsBeingDeleted(self):
        return self.deleted

    def _plan_review_waiting(self):
        return False


def fixture():
    owner = AgentRuntimeOwner(lambda _fn: None)
    parent = Object()
    parent._quill_agent_runtime_owner = owner
    source = Window(parent)
    source._model = ConversationModel(Session(engine="Source"))
    source._runtime_owner = owner
    source._runtime_key = owner.register(
        source._model, close_idle=lambda: None, request_stop=lambda: None
    )
    project = Object()
    runner = Object()
    runner.project = project
    source._runner = runner
    source._model.start_turn("Original request")
    selected = source._model.append(RecordKind.ANSWER, "Original answer")
    source._model.finish("completed")
    preview = prepare_fork(source._model, 1)
    draft = fork_draft_text(preview)
    reviewed = capture_reviewed_source(source._model, selected.id, preview, draft)
    editor = Object()
    editor._ai_parent = lambda: parent
    editor._ai_project = lambda: project
    editor._ai_project_window = lambda: source
    lease = LiveForkSource.capture(
        source, editor, parent, project=project, origin=None, reviewed=reviewed
    )
    assert lease is not None
    fork_window = Window(parent)
    conversation = new_fork_conversation(ForkConnection("own_key", "Other", "Provider", "model"))
    model = conversation.model
    lineage = ForkLineage.bind_fresh(reviewed, model)
    model.start_turn(draft + "New request")
    model.append(RecordKind.ANSWER, "Fork answer")
    model.finish("completed")
    fork_window._conversation = conversation
    return owner, parent, editor, project, source, lease, fork_window, model, lineage


def test_exact_same_owner_and_first_actual_response_only_redacted_view():
    owner, _parent, _editor, _project, source, lease, fork_window, model, lineage = fixture()
    before = (source._model.turns, model.turns)
    opened, notices = [], []
    try:
        review_related_fork(
            fork_window, lease, lineage, model, announce=notices.append, show=opened.append
        )
        assert len(opened) == 1 and not notices
        assert "Original answer" in opened[0] and "Fork answer" in opened[0]
        assert "No winner" in opened[0]
        assert before == (source._model.turns, model.turns)
    finally:
        owner.close()


@pytest.mark.parametrize(
    "change",
    [
        "foreign",
        "source_closed",
        "owner_release",
        "source_changed",
        "runner_changed",
        "project_changed",
        "source_presenting",
        "fork_presenting",
        "fork_busy",
        "fork_model",
        "pending",
    ],
)
def test_changed_identity_or_pending_never_displays_comparison(change):
    owner, _parent, editor, _project, source, lease, fork_window, model, lineage = fixture()
    opened, notices = [], []
    try:
        if change == "foreign":
            fork_window.parent = Object()
        elif change == "source_closed":
            source.deleted = True
        elif change == "owner_release":
            owner.release(source._runtime_key)
        elif change == "source_changed":
            source._model.start_turn("Later")
            source._model.finish("completed")
        elif change == "runner_changed":
            source._runner = Object()
        elif change == "project_changed":
            editor._ai_project = lambda: Object()
        elif change == "source_presenting":
            source._presentation_policy = Presenting(enabled=True)
        elif change == "fork_presenting":
            fork_window._presentation_policy = Presenting(enabled=True)
        elif change == "fork_busy":
            fork_window._busy = True
        elif change == "fork_model":
            fork_window._conversation = SimpleNamespace(model=ConversationModel())
        else:
            source._pending_model_ids = {"exact": "pending"}
        review_related_fork(
            fork_window, lease, lineage, model, announce=notices.append, show=opened.append
        )
        assert not opened and notices
    finally:
        owner.close()


def test_actual_owner_registration_required_not_merely_matching_model_id():
    owner, parent, editor, project, source, lease, _fork_window, _model, _lineage = fixture()
    try:
        owner.release(source._runtime_key)
        assert (
            LiveForkSource.capture(
                source, editor, parent, project=project, origin=None, reviewed=lease.reviewed
            )
            is None
        )
    finally:
        owner.close()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
@pytest.mark.usefixtures("preview_agent_features")
def test_native_compare_button_after_actual_explicit_fake_reply(wx_session_app, monkeypatch):
    """Full native frame route; skipped by the display guard in conftest on headless CI."""
    from threading import Event

    import wx

    from quill.core.ai.connection_choice import ConnectionFacts
    from quill.ui import ai_conversation_tools
    from quill.ui.agent_fork_draft_frame import ForkDraftFrame

    owner = AgentRuntimeOwner(wx.CallAfter)
    parent = wx.Frame(None)
    parent._quill_agent_runtime_owner = owner
    source = Window(parent)
    source._model = ConversationModel(Session(engine="Source"))
    source._runtime_owner = owner
    source._runtime_key = owner.register(
        source._model, close_idle=lambda: None, request_stop=lambda: None
    )
    project = Object()
    source._runner = Object()
    source._runner.project = project
    source._model.start_turn("Original question")
    row = source._model.append(RecordKind.ANSWER, "Original answer")
    source._model.finish("completed")
    preview = prepare_fork(source._model, 1)
    draft = fork_draft_text(preview)
    reviewed = capture_reviewed_source(source._model, row.id, preview, draft)
    editor = Object()
    editor._ai_parent = lambda: parent
    editor._ai_project = lambda: project
    editor._ai_project_window = lambda: source
    lease = LiveForkSource.capture(
        source, editor, parent, project=project, origin=None, reviewed=reviewed
    )
    assert lease is not None

    class Service:
        calls = []

        def release_facts(self):
            pass

        def connection_facts(self):
            return ConnectionFacts(stored="own_key", own_key_ready=True)

        def can_do(self, feature, connection):
            return feature == "text" and connection == "own_key"

        def route_names(self, connection):
            return "Own", "Provider"

        def connection_model(self, connection):
            return "model"

        def converse(self, *args, **kwargs):
            self.calls.append((args, kwargs))
            return Event()

        def cancel(self, request):
            request.set()

    service = Service()
    opened = []
    monkeypatch.setattr(
        ai_conversation_tools,
        "read_message_as_text",
        lambda _parent, message: opened.append(message.text),
    )
    frame = None
    try:
        frame = ForkDraftFrame(
            parent,
            service,
            ForkConnection("own_key", "Own", "Provider", "model"),
            draft,
            consent=lambda: True,
            announce=lambda _s: None,
            source=lease,
        )
        assert frame._compare_button is not None
        frame.Show()
        wx.Yield()
        assert not service.calls
        frame.message_box.ChangeValue(draft + "New request")
        frame._send()
        assert len(service.calls) == 1
        service.calls[0][1]["on_done"]("Actual first fork response", None, 0)
        frame._compare_button.ProcessWindowEvent(
            wx.CommandEvent(wx.EVT_BUTTON.typeId, frame._compare_button.GetId())
        )
        assert len(service.calls) == 1
        assert "Original answer" in opened[0] and "Actual first fork response" in opened[0]
    finally:
        if frame is not None:
            frame.Close()
        owner.close()
        parent.Destroy()
        wx.Yield()
