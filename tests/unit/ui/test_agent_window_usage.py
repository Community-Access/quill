"""What a turn used, in the task window (#2564): written, said on request, never zero."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai.events import AgentEvent, AgentEventKind  # noqa: E402
from quill.core.ai.harness import TurnUsage  # noqa: E402
from quill.core.ai.task_usage import TaskUsage  # noqa: E402


def _outcome(**kw: Any) -> Any:
    fields = {"answer": "", "summary": "Done.", "error": "", "status": "completed", "changes": ()}
    return SimpleNamespace(**(fields | kw))


class _Runner:
    """A document-task runner as the window sees it: an ``on_usage`` slot, nothing more."""

    on_usage: Any = None
    emit: Any = None


@pytest.fixture
def window(wx_session_app: Any):
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow

    said: list[str] = []
    hooks = AgentTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _h: None,
        make_host=lambda _b, _n: None,
    )
    win = AgentWindow(None, hooks)
    win.said = said
    yield win
    win._running = False
    win.Destroy()


def _step(window: Any) -> None:
    window._stream_event(AgentEvent(AgentEventKind.TOOL_CALL_COMPLETED, "s"))


def test_the_usage_line_is_written_and_not_announced(window: Any) -> None:
    runner = _Runner()
    window._watch_usage(runner)
    window._stream_begin("Make it bold.")
    _step(window)
    _step(window)
    runner.on_usage(TurnUsage("copilot", "gpt-6", 900, 80))

    window._write_usage()

    line = (
        "This turn: 2 steps, counted on this computer. "
        "1 request, 900 tokens sent and 80 received, as GitHub Copilot reported them."
    )
    assert line in window.transcript.GetValue()
    assert window.said == []  # the summary is the one announcement; this is not spoken
    assert line in window.turn_status()  # and Turn Status says it on request


def test_an_engine_that_reports_nothing_is_said_to_report_nothing(window: Any) -> None:
    window._watch_usage(_Runner())
    window._stream_begin("Make it bold.")
    _step(window)

    line = window.usage_line()

    assert line.endswith("did not report its requests or tokens.")
    assert " 0 requests" not in line and " 0 tokens" not in line


def test_a_new_turn_counts_again_and_a_project_runners_own_counts_are_used(window: Any) -> None:
    runner = _Runner()
    window._watch_usage(runner)
    window._stream_begin("One.")
    _step(window)
    window._watch_usage(runner)
    window._stream_begin("Two.")
    assert window.usage_line().startswith("This turn: 0 steps")

    project = SimpleNamespace(task_usage=TaskUsage(), on_usage=None)
    project.task_usage.begin_turn()
    window._runner = project
    window._watch_usage(project)
    _step(window)
    window._count_command()
    assert (project.task_usage.steps, project.task_usage.commands) == (1, 1)
    assert window.usage_line().startswith("This turn: 1 step, 1 command, counted")


def test_a_budget_notice_is_a_count_so_it_is_spoken_once_even_in_quiet(window: Any) -> None:
    window.set_narration("quiet")
    window.said.clear()
    window._speech_budget = window._new_budget()
    sentence = "8 of 10 steps used: 80 percent of this task's step budget."

    window.budget_notice(sentence)
    window.budget_notice(sentence)

    assert window.said == [sentence]
    assert sentence in window.transcript.GetValue()
