"""Headless host policy tests. Native dialogs are additionally guarded in source."""

import inspect
from types import SimpleNamespace

import pytest

from quill.core.ai.conversation_model import ConversationModel, SessionState
from quill.core.ai.project import Project
from quill.ui.agent_guided_host import can_switch_guided, configure_supervision
from quill.ui.agent_window import AgentWindow
from quill.ui.project_task_window import ProjectTaskWindow
from tests.unit.core.ai.test_project_task_runner import _runner, _Ui


def test_entering_or_leaving_guided_only_when_idle():
    model = ConversationModel()
    voice = SimpleNamespace(look="classic")
    window = SimpleNamespace(_running=False, _busy=False, _held=None)
    view = SimpleNamespace(look=voice, window=window, model=model)
    assert can_switch_guided(view, "guided")
    model.set_state(SessionState.WORKING)
    assert not can_switch_guided(view, "guided")
    assert can_switch_guided(view, "terminal")
    model.set_state(SessionState.IDLE)
    voice.look = "guided"
    assert can_switch_guided(view, "classic")
    for state in (SessionState.WORKING, SessionState.NEEDS_YOU, SessionState.AT_LIMIT):
        model.set_state(state)
        assert not can_switch_guided(view, "classic")
    model.set_state(SessionState.IDLE)
    window._held = "Resume me"
    assert not can_switch_guided(view, "classic")


def test_configure_real_runner_before_session_and_block_unknown(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    runner, _ = _runner(Project(root), [], _Ui(), tmp_path)
    window = SimpleNamespace(_views=SimpleNamespace(look=SimpleNamespace(look="guided")))
    configure_supervision(window, runner)
    assert runner.supervised
    with pytest.raises(RuntimeError, match="unavailable"):
        configure_supervision(window, SimpleNamespace())
    window._views.look.look = "classic"
    configure_supervision(window, runner)
    assert not runner.supervised


def test_actual_document_and_project_start_configure_before_harness():
    for kind in (AgentWindow, ProjectTaskWindow):
        source = inspect.getsource(kind._start)
        assert source.index("configure_supervision(self") < source.index(".start(instruction")
