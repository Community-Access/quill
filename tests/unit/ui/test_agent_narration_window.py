"""Spoken progress and Turn Status in the task windows (#2607)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core import activity  # noqa: E402
from quill.core.ai import agent_narration as narration  # noqa: E402
from quill.core.ai.events import AgentEvent, AgentEventKind  # noqa: E402


class _Insight:
    """The app half a task window asks: the mode, where it is saved, the chords."""

    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.saved: list[str] = []
        self.repeated = 0

    def narration(self) -> str:
        return self.mode

    def set_narration(self, mode: str) -> None:
        self.mode = mode
        self.saved.append(mode)

    def repeat_last(self) -> None:
        self.repeated += 1

    def chord_for(self, command_id: str) -> str:
        return {"tools.ai_turn_status": "Alt+Shift+8", "app.repeat_last_result": "F9"}.get(
            command_id, ""
        )


def _outcome(summary: str = "Done.", **kw: Any) -> Any:
    fields = {
        "answer": "",
        "summary": summary,
        "error": "",
        "detail": "",
        "status": "",
        "status_text": "",
        "changes": (),
        "declined": 0,
    }
    return SimpleNamespace(**(fields | kw))


@pytest.fixture
def make(wx_session_app: Any):
    built: list[Any] = []

    def build(mode: str, *, project: bool = False) -> tuple[Any, list[str], _Insight]:
        from quill.ui.agent_window import AgentTaskHooks, AgentWindow
        from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

        said: list[str] = []
        insight = _Insight(mode)
        common: dict[str, Any] = {
            "announce": said.append,
            "connection": "copilot",
            "make_runner": lambda _a, _h: None,
            "make_host": lambda _b, _n: None,
            "insight": insight,
        }
        if project:
            window = ProjectTaskWindow(None, ProjectTaskHooks(project="proj", **common))
        else:
            window = AgentWindow(None, AgentTaskHooks(**common))
        built.append(window)
        return window, said, insight

    yield build
    for window in built:
        if window:
            window._running = False
            window.Destroy()


def _turn(window: Any, text: str = "Make it bold.") -> None:
    window._running = True
    window._stream_begin(text)
    window._speech_budget = window._new_budget()


def test_quiet_says_nothing_for_a_plain_success_and_f9_still_has_it(make) -> None:
    activity.LOG.clear()
    window, said, _insight = make(narration.QUIET)
    _turn(window)

    window._on_event(AgentEvent(AgentEventKind.TOOL_CALL_COMPLETED, "Bolded the heading."))
    window._finished(_outcome("Done. The heading is bold."))

    assert said == []
    latest = activity.LOG.latest_important()
    assert latest is not None and latest.spoken() == "Done. The heading is bold."


def test_quiet_still_says_a_failure_and_an_outcome_with_a_count(make) -> None:
    window, said, _insight = make(narration.QUIET)
    _turn(window)
    window._finished(_outcome("The task stopped.", error="The connection was lost."))
    assert said == ["The task stopped. The connection was lost."]

    window, said, _insight = make(narration.QUIET)
    _turn(window)
    window._finished(_outcome("Done. 2 files changed.", changes=("a.py", "b.py")))
    assert said == ["Done. 2 files changed."]


def test_outcomes_says_the_outcome_and_steps_also_says_each_finished_step(make) -> None:
    step = AgentEvent(AgentEventKind.TOOL_CALL_COMPLETED, "Bolded the heading.")

    window, said, _insight = make(narration.OUTCOMES)
    _turn(window)
    window._on_event(step)
    window._finished(_outcome())
    assert said == ["Done."]

    window, said, _insight = make(narration.STEPS)
    _turn(window)
    window._on_event(step)
    window._on_event(step)  # an engine that repeats itself is said once
    window._finished(_outcome())
    assert said == ["Bolded the heading.", "Done."]


def test_the_choice_changes_the_running_turn_and_is_saved_and_says_nothing(make) -> None:
    window, said, insight = make(narration.OUTCOMES)
    _turn(window)
    assert window.narration_choice.GetStringSelection() == "Outcomes"

    window.narration_choice.SetSelection(narration.MODES.index(narration.STEPS))
    window._on_narration_choice(None)
    window._on_event(AgentEvent(AgentEventKind.TOOL_CALL_COMPLETED, "Bolded the heading."))

    assert insight.saved == [narration.STEPS]
    assert said == ["Bolded the heading."]  # the step; the choice itself said nothing


def test_turn_status_is_said_only_when_asked(make) -> None:
    window, said, insight = make(narration.OUTCOMES)
    _turn(window)
    window._on_event(AgentEvent(AgentEventKind.TOOL_CALL_COMPLETED, "Bolded the heading."))
    assert said == []

    window.say_turn_status()
    assert len(said) == 1 and said[0].startswith("Working on turn 1")
    assert "Last step: Bolded the heading." in said[0]

    window.repeat_last()
    assert insight.repeated == 1


def test_the_new_controls_have_help_and_unique_access_keys(make) -> None:
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()
    window, _said, _insight = make(narration.OUTCOMES)

    assert window.status_button.GetLabel() == "Turn Status"  # no free letter (GATE-14)
    assert window._narration_label.GetLabel() == "Spoken pro&gress"
    assert window.narration_choice.GetHelpText() == narration.NARRATION_HELP
    assert "until you ask" in window.status_button.GetHelpText()
    assert window.narration_choice.GetCount() == len(narration.MODES)


def test_a_project_task_says_the_plan_and_an_edit_as_the_mode_allows(make, tmp_path: Path) -> None:
    window, said, _insight = make(narration.QUIET, project=True)
    _turn(window)
    window.show_plan(["Read cli.py", "Add the flag"])
    window.command_finished("Ran pytest. It passed.", tmp_path, True)
    window.edit_applied("Changed cli.py: 1 line added.")
    assert said == []
    window.command_finished("Ran pytest. 2 tests failed.", tmp_path, False)
    assert said == ["Ran pytest. 2 tests failed."]  # a failure, in Quiet too

    window, said, _insight = make(narration.STEPS, project=True)
    _turn(window)
    window.show_plan(["Read cli.py"])
    window.command_finished("Ran pytest. It passed.", tmp_path, True)
    window.edit_applied("Changed cli.py: 1 line added.")
    assert said == [
        "The plan is ready. 1 step.",
        "Ran pytest. It passed.",
        "Changed cli.py: 1 line added.",
    ]
    assert any("Changed cli.py: 1 line added." in row for row in window.stream.rows())


def test_the_mode_is_kept_in_the_settings_field_or_the_apps_own_row(
    monkeypatch, tmp_path: Path
) -> None:
    from quill.ui import agent_window_narration as module

    saved: list[str] = []
    settings = SimpleNamespace(agent_narration="outcomes")
    editor = SimpleNamespace(settings=settings, save_settings=lambda: saved.append("saved"))
    module.set_mode(editor, "steps")
    assert settings.agent_narration == "steps" and saved == ["saved"]
    assert module.mode_for(editor) == "steps"

    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    radio = SimpleNamespace(ai_agent_name="Quill Radio")
    assert module.mode_for(radio) == narration.OUTCOMES
    module.set_mode(radio, "quiet")
    assert module.mode_for(radio) == narration.QUIET


def test_a_leader_chord_is_left_to_the_editor_and_never_parsed(make, monkeypatch) -> None:
    """QUILL's insight keys are leader chords; an accelerator holds one press.

    Parsing ``Ctrl+Shift+Grave, Shift+W`` failed anyway, but wx logged
    "Unknown accel modifier" for each one every time a task window opened.
    """
    parsed: list[str] = []
    original = wx.AcceleratorEntry.FromString

    def spy(entry: Any, text: str) -> bool:
        parsed.append(text)
        return original(entry, text)

    monkeypatch.setattr(wx.AcceleratorEntry, "FromString", spy)
    monkeypatch.setattr(
        _Insight,
        "chord_for",
        lambda _self, command_id: {
            "tools.ai_turn_status": "Ctrl+Shift+Grave, Shift+U",
            "app.repeat_last_result": "F9",
        }.get(command_id, ""),
    )
    make(narration.OUTCOMES)

    assert "F9" in parsed
    assert not any("," in text for text in parsed)
