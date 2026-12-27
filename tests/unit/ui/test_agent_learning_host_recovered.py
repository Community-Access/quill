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


def test_record_explanation_uses_exact_selected_step_and_never_makes_up_reason(monkeypatch):
    import wx

    from quill.core.ai.conversation_model import ConversationModel, RecordKind, Session
    from quill.ui import ai_conversation_tools
    from quill.ui.agent_views_host import ViewPosition

    model = ConversationModel(Session(title="Sample"))
    model.start_turn("Do work")
    step = model.append(
        RecordKind.STEP, "Checked headings.\nReason: The requested headings differ."
    )
    other = model.append(RecordKind.COMMAND, "Checked spelling.")
    selected = [step.id]
    notes, shown = [], []
    host = SimpleNamespace(
        model=model,
        window=object(),
        active_panel=object(),
        _capture_active=lambda _: ViewPosition(selected[0], "messages"),
        _announce=notes.append,
    )
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: None)
    monkeypatch.setattr(
        ai_conversation_tools, "read_message_as_text", lambda _, message: shown.append(message)
    )
    learning.explain_selected_record(host)
    assert "The recorded reason was: The requested headings differ." in shown[-1].text
    selected[0] = other.id
    learning.explain_selected_record(host)
    assert (
        "No separate reason was recorded." in shown[-1].text
        and "Checked spelling." in shown[-1].text
    )
    selected[0] = "missing"
    learning.explain_selected_record(host)
    assert len(shown) == 2 and "Select a recorded" in notes[-1]
