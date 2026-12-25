"""The sounds of a task window (#2587): named events, one gate, the app's own player."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai import agent_cues as cues  # noqa: E402
from quill.core.sound_flood import CueGate  # noqa: E402
from quill.ui.agent_window_activity import REVIEW_REQUEST  # noqa: E402


class _Clock:
    def __init__(self) -> None:
        self.now = 50.0

    def __call__(self) -> float:
        return self.now


def _outcome(**kw: Any) -> Any:
    fields = {"answer": "", "summary": "Done.", "error": "", "status": "completed", "changes": ()}
    return SimpleNamespace(**(fields | kw))


@pytest.fixture
def make(wx_session_app: Any, monkeypatch: pytest.MonkeyPatch):
    built: list[Any] = []

    def build(*, project: bool = False) -> tuple[Any, list[str], _Clock]:
        from quill.ui.agent_window import AgentTaskHooks, AgentWindow
        from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

        clips: list[str] = []
        common: dict[str, Any] = {
            "announce": lambda _text: None,
            "connection": "copilot",
            "make_runner": lambda _a, _h: None,
            "make_host": lambda _b, _n: None,
        }
        if project:
            hooks = ProjectTaskHooks(project="proj", cue=clips.append, **common)
            window = ProjectTaskWindow(None, hooks)
        else:
            insight = SimpleNamespace(cue=clips.append)
            window = AgentWindow(None, AgentTaskHooks(insight=insight, **common))
        clock = _Clock()
        window.__dict__["_agent_cue_gate"] = CueGate(cues.PRIORITY, clock)
        monkeypatch.setattr(window, "_schedule_cues", lambda: None)  # the test is the timer
        built.append(window)
        return window, clips, clock

    yield build
    for window in built:
        if window:
            window._running = False
            window.Destroy()


def test_a_turn_plays_start_then_done_and_a_failed_turn_the_ai_error(make) -> None:
    window, clips, clock = make()

    window._stream_begin("Make it bold.")
    clock.now += 2.0
    window._stream_outcome(_outcome())
    assert clips == ["ai_thinking_started", "task_complete"]

    clock.now += 2.0
    window._stream_begin("Again.")
    clock.now += 2.0
    window._stream_outcome(_outcome(error="The connection was lost.", status="error"))
    assert clips[-1] == "ai_error"


def test_a_stopped_turn_plays_no_done_cue_and_a_held_turn_asks_for_you(make) -> None:
    window, clips, clock = make()

    window._stream_begin("Make it bold.")
    clock.now += 2.0
    window._stream_outcome(_outcome(status="cancelled", summary="Stopped."))
    assert clips == ["ai_thinking_started"]

    clock.now += 2.0
    window._stream_outcome(_outcome(status="paused", summary="Paused at the limit."))
    assert clips[-1] == "question"


def test_a_request_right_after_the_start_waits_its_turn_and_outranks_the_plan(make) -> None:
    window, clips, clock = make()

    window._stream_begin("Add a flag.")
    window._stream_plan(["Read cli.py"])  # inside the gap: waits
    window._pending_add("Run pytest -q in proj?")  # waits too, and goes first
    assert clips == ["ai_thinking_started"]

    clock.now += 0.25
    window._release_cues()
    clock.now += 0.25
    window._release_cues()

    assert clips == ["ai_thinking_started", "question", "information"]


def test_a_review_is_the_changes_ready_event_and_plays_the_needs_you_clip(make) -> None:
    window, clips, _clock = make()

    window._pending_add(REVIEW_REQUEST)

    assert clips == ["question"]
    assert cues.clip_for(cues.CHANGES_READY) == cues.clip_for(cues.NEEDS_YOU)


def test_a_run_of_failed_commands_is_one_cue_a_second_and_each_is_still_spoken(
    make, tmp_path: Path
) -> None:
    window, clips, clock = make(project=True)
    said: list[str] = []
    window._hooks.announce = said.append
    window._speech_budget = window._new_budget()

    for index in range(10):
        clock.now += 0.05
        window.command_finished(f"Command {index} failed.", tmp_path, False)
        window.command_finished(f"Command {index} passed.", tmp_path, True)  # no clip yet

    assert clips == ["warning"]  # ten failures in half a second: one cue
    assert len(said) == 10  # and every distinct failure is still spoken


def test_stop_forgets_the_cues_that_were_waiting(make) -> None:
    window, clips, clock = make()
    window._stream_begin("Add a flag.")
    window._stream_plan(["Read cli.py"])

    window._forget_cues()
    clock.now += 1.0
    window._release_cues()

    assert clips == ["ai_thinking_started"]


def test_the_app_plays_one_sound_when_a_window_and_its_notification_mark_one_moment() -> None:
    from quill.ui.project_task_commands import ProjectTaskMixin

    played: list[str] = []
    owner = ProjectTaskMixin.__new__(ProjectTaskMixin)
    owner.cue = played.append  # type: ignore[attr-defined]

    owner._ai_cue("question")
    owner._ai_cue("question")  # the notification, an instant later
    owner._ai_cue("task_complete")

    assert played == ["question", "task_complete"]
