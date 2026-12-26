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
    model = ConversationModel(Session(title="Synthetic"))
    notes, saved, selected = [], [], []
    view = SimpleNamespace(
        model=model,
        window=SimpleNamespace(_running=True),
        look=LookPreference(),
        _root=tmp_path,
        _kind="agent_task",
        _announce=notes.append,
        _voice=SimpleNamespace(panel=SimpleNamespace(sync_preferences=lambda: None)),
        use=lambda choice, **_: selected.append(choice),
    )
    hooks = SimpleNamespace(settings=settings, save=lambda: saved.append(settings.agent_narration))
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


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="Native practice requires a wx display",
)
def test_native_practice_runs_and_undoes_sample_only():
    import wx

    from quill.ui.agent_practice_dialog import AgentPracticeDialog

    app = wx.App.Get() or wx.App(False)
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
        app.Yield()
