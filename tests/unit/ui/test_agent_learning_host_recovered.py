import os
import sys
from types import SimpleNamespace

import pytest

from quill.core.ai.agent_learning_chooser import LearningCapabilities, LearningResult
from quill.core.ai.agent_look_preferences import LookPreference, load_preference
from quill.core.ai.conversation_model import ConversationModel, Session, SessionState
from quill.core.settings import Settings
from quill.ui import agent_learning_host as learning


def test_preset_commits_actual_settings_only_when_idle(tmp_path, monkeypatch):
    settings = Settings()
    settings.agent_narration = "quiet"
    model = ConversationModel(Session(title="Synthetic"))
    notes, saved, selected = [], [], []
    view = SimpleNamespace(
        model=model,
        window=SimpleNamespace(_running=True),
        look=LookPreference(),
        _root=tmp_path,
        _kind="agent_task",
        _announce=notes.append,
        _voice=SimpleNamespace(
            closed=False,
            continuous=None,
            panel=SimpleNamespace(
                capture=SimpleNamespace(active=False), sync_preferences=lambda: None
            ),
        ),
        use=lambda choice, **_: selected.append(choice),
    )
    owner = SimpleNamespace(settings=settings)
    hooks = SimpleNamespace(
        owner=owner, settings=settings, save=lambda: saved.append(settings.agent_narration)
    )
    view.window._views = view
    view._voice.hooks = hooks
    monkeypatch.setattr(
        learning,
        "capabilities_for",
        lambda _: LearningCapabilities(frozenset(("classic", "guided"))),
    )

    def choose(*_, **__):
        settings.agent_narration = "outcomes"
        return LearningResult("guided", ("look", "narration"))

    monkeypatch.setattr(learning, "choose_learning_preset", choose)
    original = settings.agent_narration
    model.set_state(SessionState.WORKING)
    assert not learning.open_learning(view, hooks)
    assert settings.agent_narration == original and not saved and not selected
    view.window._running = False
    model.set_state(SessionState.IDLE)
    assert learning.open_learning(view, hooks)
    assert selected == [LookPreference("guided", True)]
    assert load_preference(tmp_path, "agent_task") == selected[0]
    owner.settings = Settings()
    assert not learning.open_learning(view, hooks)
    assert len(saved) == len(selected) == 1


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="Native practice requires a wx display",
)
def test_native_practice_runs_and_undoes_sample_only(wx_session_app):
    import wx

    from quill.ui.agent_practice_dialog import AgentPracticeDialog

    parent = wx.Frame(None)
    dialog = AgentPracticeDialog(
        parent, look="guided", supported={"classic", "guided"}, announce=lambda _: None
    )
    try:
        assert dialog._run()
        assert dialog._review()
        dialog._refresh()
        assert dialog._decide(True)
        dialog.hunks.SetSelection(1)
        assert dialog._decide(False)
        assert dialog.session.undo()
        assert dialog.session.document == dialog.session.tutorial.sample_document
    finally:
        dialog.close_sample()
        dialog.Destroy()
        parent.Destroy()
        wx_session_app.Yield()


@pytest.fixture(params=["quill", "lite"])
def recorded_explanation_host(monkeypatch, request):
    import wx

    from quill.core.ai.agent_presenting import Presenting
    from quill.core.ai.conversation_event_adapter import record_event
    from quill.core.ai.conversation_model import RecordKind
    from quill.core.ai.events import AgentEvent, RefusalReason
    from quill.core.announce import AnnouncementService
    from quill.ui import ai_conversation_tools, external_change_timer
    from quill.ui.agent_views_host import (
        ViewPosition,
        register_live_agent_view,
        unregister_live_agent_view,
    )

    model = ConversationModel(Session(title="Sample"))
    model.start_turn("Do work")
    step = model.append(
        RecordKind.STEP, "Checked headings.\nReason: The requested headings differ."
    )
    record_event(
        model,
        AgentEvent.denied("Denied: studio.record.", RefusalReason.PERMISSION_RULE),
        visible=True,
    )
    denied = model.records[-1]
    model.start_turn("Other work")
    other = model.append(RecordKind.COMMAND, "Checked spelling.")
    selected = [step.id]
    notes, shown, focused = [], [], []
    settings = object()
    owner = SimpleNamespace(settings=settings)
    service = AnnouncementService()
    hooks = SimpleNamespace(
        owner=owner, settings=settings, app=request.param, announcements=service
    )
    previous = SimpleNamespace(
        IsShownOnScreen=lambda: True, SetFocus=lambda: focused.append("restored")
    )

    class Window:
        _presentation_policy = Presenting()
        _announcement_service = service

        def __init__(self):
            self.visible = True
            self.deleting = False

        def IsBeingDeleted(self):
            return self.deleting

        def IsShownOnScreen(self):
            return self.visible

        def IsActive(self):
            return True

        def IsDescendant(self, child):
            return child is previous

        def GetParent(self):
            return None

    class View:
        pass

    host = View()
    host.model = model
    host.window = Window()
    host.window._views = host
    host.window._model = model
    if request.param == "quill":
        # Full's installed native binding also verifies its actual app-shell
        # frame and the same announcement service. Lite owns it directly.
        owner._frame = SimpleNamespace(
            frame=Window(),
            _announcement_service=service,
        )
    host.active_panel = SimpleNamespace(IsShownOnScreen=lambda: True)
    host.look = LookPreference()
    host._voice = SimpleNamespace(closed=False, hooks=hooks)
    host._closed = False
    host._capture_active = lambda _: ViewPosition(selected[0], "messages")
    host._announce = notes.append

    monkeypatch.setattr(wx.Window, "FindFocus", lambda: previous)
    monkeypatch.setattr(external_change_timer, "modal_window_open", lambda _: False)

    def read(_, message):
        shown.append(message)
        return True

    monkeypatch.setattr(ai_conversation_tools, "read_message_as_text", read)
    register_live_agent_view(host)
    try:
        yield SimpleNamespace(
            host=host,
            selected=selected,
            step=step,
            denied=denied,
            other=other,
            shown=shown,
            notes=notes,
            focused=focused,
        )
    finally:
        # Test cases may swap the model or owner. Remove the exact original
        # registry identity without touching a foreign replacement.
        host.model = model
        unregister_live_agent_view(host)


def test_record_explanation_uses_exact_selected_step_and_never_makes_up_reason(
    recorded_explanation_host,
):
    data = recorded_explanation_host
    learning.explain_selected_record(data.host)
    assert "Recorded Step, turn 1, status done." in data.shown[-1].text
    assert "No separate permission-decision reason was recorded." in data.shown[-1].text
    assert "The requested headings differ" not in data.shown[-1].text
    assert "stated explanation is not proof" in data.shown[-1].text
    data.selected[0] = data.denied.id
    learning.explain_selected_record(data.host)
    assert "Recorded ToolCall, turn 1, status declined." in data.shown[-1].text
    assert "An applicable permission rule refused the request." in data.shown[-1].text
    assert "studio.record" not in data.shown[-1].text
    data.selected[0] = data.other.id
    learning.explain_selected_record(data.host)
    assert "Recorded Command, turn 2, status done." in data.shown[-1].text
    assert "No separate permission-decision reason was recorded." in data.shown[-1].text
    assert "Checked spelling" not in data.shown[-1].text
    data.selected[0] = "missing"
    learning.explain_selected_record(data.host)
    assert len(data.shown) == 3 and "Select a recorded" in data.notes[-1]
    assert data.focused == ["restored"] * 3


@pytest.mark.parametrize("case", ["hidden", "deleted", "foreign_view", "presenting", "owner"])
def test_record_explanation_refuses_noncurrent_or_protected_native_owner(
    recorded_explanation_host,
    case,
):
    from quill.core.ai.agent_presenting import Presenting

    data = recorded_explanation_host
    host = data.host
    data.selected[0] = data.denied.id
    if case == "hidden":
        host.window.visible = False
    elif case == "deleted":
        host.window.deleting = True
    elif case == "foreign_view":
        host.window._views = object()
    elif case == "presenting":
        host.window._presentation_policy = Presenting(True)
    else:
        host._voice.hooks.owner.settings = object()
    learning.explain_selected_record(host)
    assert not data.shown and not data.focused


@pytest.mark.parametrize("case", ["selection", "model", "owner", "transition", "modal_refused"])
def test_record_explanation_does_not_restore_stale_focus_after_real_owner_change(
    recorded_explanation_host,
    case,
    monkeypatch,
):
    from quill.core.ai.agent_presenting import Presenting
    from quill.ui import ai_conversation_tools

    data = recorded_explanation_host
    host = data.host
    data.selected[0] = data.denied.id

    def read(_, message):
        data.shown.append(message)
        if case == "selection":
            data.selected[0] = data.other.id
        elif case == "model":
            host.model = ConversationModel()
        elif case == "owner":
            host._voice.hooks.owner.settings = object()
        elif case == "transition":
            host.window._announcement_service.set_presentation_protection(Presenting(True))
            host.window._announcement_service.set_presentation_protection(None)
        return case != "modal_refused"

    monkeypatch.setattr(ai_conversation_tools, "read_message_as_text", read)
    learning.explain_selected_record(host)
    assert len(data.shown) == 1
    assert "An applicable permission rule refused the request." in data.shown[0].text
    assert not data.focused
